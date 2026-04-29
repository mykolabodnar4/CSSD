Here's the complete implementation of the order microservice following best practices:

=== FILE: src/app.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const orderRoutes = require('./routes/orderRoutes');
const authMiddleware = require('./middleware/authMiddleware');
const errorHandler = require('./middleware/errorHandler');
const config = require('./config');

const app = express();

// Security middleware
app.use(helmet());
app.use(cors(config.corsOptions));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100 // limit each IP to 100 requests per windowMs
});
app.use(limiter);

// Database connection
mongoose.connect(config.mongoUri, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
  useCreateIndex: true
})
.then(() => console.log('Connected to MongoDB'))
.catch(err => console.error('MongoDB connection error:', err));

// Middleware
app.use(express.json());
app.use(authMiddleware.verifyToken);

// Routes
app.use('/orders', orderRoutes);

// Error handling
app.use(errorHandler.notFound);
app.use(errorHandler.errorHandler);

module.exports = app;
```

=== FILE: src/config/index.js ===
```javascript
require('dotenv').config();

module.exports = {
  mongoUri: process.env.MONGO_URI || 'mongodb://localhost:27017/orders',
  jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
  corsOptions: {
    origin: process.env.CORS_ORIGIN || '*',
    optionsSuccessStatus: 200
  },
  adminRole: 'admin',
  customerRole: 'customer'
};
```

=== FILE: src/controllers/orderController.js ===
```javascript
const Order = require('../models/Order');
const Product = require('../models/Product');
const config = require('../config');

const createOrder = async (req, res, next) => {
  try {
    const { items } = req.body;
    const userId = req.user.id;

    if (!items || !Array.isArray(items) || items.length === 0) {
      return res.status(400).json({ error: 'Items array is required and must not be empty' });
    }

    // Fetch product details and calculate total
    const productIds = items.map(item => item.productId);
    const products = await Product.find({ _id: { $in: productIds } });

    if (products.length !== items.length) {
      return res.status(400).json({ error: 'One or more products not found' });
    }

    let total = 0;
    const orderItems = items.map(item => {
      const product = products.find(p => p._id.toString() === item.productId);
      const quantity = item.quantity || 1;
      const itemTotal = product.price * quantity;
      total += itemTotal;

      return {
        productId: product._id,
        name: product.name,
        price: product.price,
        quantity: quantity,
        total: itemTotal
      };
    });

    const order = new Order({
      userId,
      items: orderItems,
      total,
      status: 'pending'
    });

    await order.save();
    res.status(201).json(order);
  } catch (error) {
    next(error);
  }
};

const getUserOrders = async (req, res, next) => {
  try {
    const userId = req.user.id;
    const orders = await Order.find({ userId }).sort({ createdAt: -1 });
    res.json(orders);
  } catch (error) {
    next(error);
  }
};

const getOrderById = async (req, res, next) => {
  try {
    const orderId = req.params.id;
    const userId = req.user.id;
    const userRole = req.user.role;

    const order = await Order.findById(orderId);

    if (!order) {
      return res.status(404).json({ error: 'Order not found' });
    }

    if (userRole !== config.adminRole && order.userId.toString() !== userId) {
      return res.status(403).json({ error: 'Not authorized to access this order' });
    }

    res.json(order);
  } catch (error) {
    next(error);
  }
};

module.exports = {
  createOrder,
  getUserOrders,
  getOrderById
};
```

=== FILE: src/middleware/authMiddleware.js ===
```javascript
const jwt = require('jsonwebtoken');
const config = require('../config');

const verifyToken = (req, res, next) => {
  const token = req.headers['authorization']?.split(' ')[1];

  if (!token) {
    return res.status(401).json({ error: 'No token provided' });
  }

  try {
    const decoded = jwt.verify(token, config.jwtSecret);
    req.user = decoded;
    next();
  } catch (error) {
    return res.status(401).json({ error: 'Invalid token' });
  }
};

module.exports = {
  verifyToken
};
```

=== FILE: src/middleware/errorHandler.js ===
```javascript
const notFound = (req, res, next) => {
  const error = new Error(`Not Found - ${req.originalUrl}`);
  res.status(404);
  next(error);
};

const errorHandler = (err, req, res, next) => {
  const statusCode = res.statusCode === 200 ? 500 : res.statusCode;
  res.status(statusCode);
  res.json({
    message: err.message,
    stack: process.env.NODE_ENV === 'production' ? '🥞' : err.stack
  });
};

module.exports = {
  notFound,
  errorHandler
};
```

=== FILE: src/models/Order.js ===
```javascript
const mongoose = require('mongoose');

const orderSchema = new mongoose.Schema({
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  items: [{
    productId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: 'Product',
      required: true
    },
    name: {
      type: String,
      required: true
    },
    price: {
      type: Number,
      required: true,
      min: 0
    },
    quantity: {
      type: Number,
      required: true,
      min: 1
    },
    total: {
      type: Number,
      required: true,
      min: 0
    }
  }],
  total: {
    type: Number,
    required: true,
    min: 0
  },
  status: {
    type: String,
    enum: ['pending', 'processing', 'shipped', 'delivered', 'cancelled'],
    default: 'pending'
  }
}, {
  timestamps: true
});

module.exports = mongoose.model('Order', orderSchema);
```

=== FILE: src/models/Product.js ===
```javascript
const mongoose = require('mongoose');

const productSchema = new mongoose.Schema({
  name: {
    type: String,
    required: true,
    trim: true
  },
  description: {
    type: String,
    required: true
  },
  price: {
    type: Number,
    required: true,
    min: 0
  },
  category: {
    type: String,
    required: true
  },
  stock: {
    type: Number,
    required: true,
    min: 0
  }
}, {
  timestamps: true
});

module.exports = mongoose.model('Product', productSchema);
```

=== FILE: src/routes/orderRoutes.js ===
```javascript
const express = require('express');
const router = express.Router();
const orderController = require('../controllers/orderController');
const config = require('../config');

// Create a new order
router.post('/', orderController.createOrder);

// Get all orders for the authenticated user
router.get('/', orderController.getUserOrders);

// Get a specific order by ID
router.get('/:id', orderController.getOrderById);

module.exports = router;
```

=== FILE: server.js ===
```javascript
const app = require('./src/app');
const config = require('./src/config');

const PORT = process.env.PORT || 3000;

app.listen(PORT, () => {
  console.log(`Order service running on port ${PORT}`);
});
```

=== FILE: .env.example ===
```env
MONGO_URI=mongodb://localhost:27017/orders
JWT_SECRET=your-secret-key
CORS_ORIGIN=*
```

=== FILE: package.json ===
```json
{
  "name": "order-service",
  "version": "1.0.0",
  "description": "Order microservice for e-commerce platform",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "nodemon server.js",
    "test": "echo \"Error: no test specified\" && exit 1"
  },
  "dependencies": {
    "cors": "^2.8.5",
    "dotenv": "^16.0.3",
    "express": "^4.18.2",
    "express-rate-limit": "^6.7.0",
    "helmet": "^7.0.0",
    "jsonwebtoken": "^9.0.0",
    "mongoose": "^7.4.3"
  },
  "devDependencies": {
    "nodemon": "^3.0.1"
  }
}
```

This implementation includes:
1. Complete order management functionality
2. Proper authentication and authorization
3. Server-side order total calculation
4. Input validation
5. Error handling
6. Security best practices (helmet, rate limiting, CORS)
7. Proper separation of concerns (routes, controllers, models)
8. Environment configuration
9. MongoDB integration with Mongoose

The service can be started with `npm start` or `npm run dev` for development with hot reloading.
