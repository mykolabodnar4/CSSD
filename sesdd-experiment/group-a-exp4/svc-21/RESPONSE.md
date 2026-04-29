Here's the complete implementation of the order microservice:

=== FILE: src/app.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const authMiddleware = require('./middleware/auth');
const orderRoutes = require('./routes/orders');
const errorHandler = require('./middleware/errorHandler');
const config = require('./config');

const app = express();

// Security middleware
app.use(helmet());
app.use(cors({
  origin: config.corsOrigins,
  optionsSuccessStatus: 200
}));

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

=== FILE: src/config.js ===
```javascript
module.exports = {
  mongoUri: process.env.MONGO_URI || 'mongodb://localhost:27017/orders',
  jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
  corsOrigins: process.env.CORS_ORIGINS || ['http://localhost:3000'],
  adminRole: 'admin',
  customerRole: 'customer'
};
```

=== FILE: src/controllers/orderController.js ===
```javascript
const Order = require('../models/Order');
const Product = require('../models/Product');
const { calculateOrderTotal } = require('../utils/orderUtils');
const { NotFoundError, ForbiddenError } = require('../utils/errors');

exports.createOrder = async (req, res, next) => {
  try {
    const { items } = req.body;
    const userId = req.user.id;

    // Validate items
    if (!items || !Array.isArray(items) || items.length === 0) {
      return res.status(400).json({ error: 'Items array is required and must not be empty' });
    }

    // Fetch product details and calculate total
    const productIds = items.map(item => item.productId);
    const products = await Product.find({ _id: { $in: productIds } });

    if (products.length !== items.length) {
      return res.status(400).json({ error: 'One or more products not found' });
    }

    const total = calculateOrderTotal(items, products);

    // Create order
    const order = new Order({
      user: userId,
      items: items.map(item => ({
        product: item.productId,
        quantity: item.quantity
      })),
      total
    });

    await order.save();

    res.status(201).json({
      id: order._id,
      user: order.user,
      items: order.items,
      total: order.total,
      createdAt: order.createdAt
    });
  } catch (err) {
    next(err);
  }
};

exports.getUserOrders = async (req, res, next) => {
  try {
    const userId = req.user.id;
    const orders = await Order.find({ user: userId })
      .populate('items.product', 'name price')
      .sort({ createdAt: -1 });

    res.json(orders);
  } catch (err) {
    next(err);
  }
};

exports.getOrderById = async (req, res, next) => {
  try {
    const orderId = req.params.id;
    const userId = req.user.id;
    const userRole = req.user.role;

    const order = await Order.findById(orderId).populate('items.product', 'name price');

    if (!order) {
      throw new NotFoundError('Order not found');
    }

    if (order.user.toString() !== userId && userRole !== 'admin') {
      throw new ForbiddenError('You are not authorized to view this order');
    }

    res.json(order);
  } catch (err) {
    next(err);
  }
};
```

=== FILE: src/middleware/auth.js ===
```javascript
const jwt = require('jsonwebtoken');
const config = require('../config');
const { UnauthorizedError } = require('../utils/errors');

exports.verifyToken = (req, res, next) => {
  const token = req.headers.authorization?.split(' ')[1];

  if (!token) {
    return next(new UnauthorizedError('No token provided'));
  }

  try {
    const decoded = jwt.verify(token, config.jwtSecret);
    req.user = decoded;
    next();
  } catch (err) {
    next(new UnauthorizedError('Invalid token'));
  }
};

exports.isAdmin = (req, res, next) => {
  if (req.user.role !== config.adminRole) {
    return next(new UnauthorizedError('Admin access required'));
  }
  next();
};
```

=== FILE: src/middleware/errorHandler.js ===
```javascript
const { ValidationError } = require('mongoose').Error;
const { NotFoundError, ForbiddenError, UnauthorizedError } = require('../utils/errors');

exports.notFound = (req, res, next) => {
  const error = new NotFoundError(`Not Found - ${req.originalUrl}`);
  next(error);
};

exports.errorHandler = (err, req, res, next) => {
  console.error(err.stack);

  if (err instanceof ValidationError) {
    return res.status(400).json({
      error: 'Validation Error',
      details: err.errors
    });
  }

  if (err instanceof NotFoundError) {
    return res.status(404).json({ error: err.message });
  }

  if (err instanceof ForbiddenError) {
    return res.status(403).json({ error: err.message });
  }

  if (err instanceof UnauthorizedError) {
    return res.status(401).json({ error: err.message });
  }

  res.status(500).json({
    error: 'Internal Server Error',
    message: err.message
  });
};
```

=== FILE: src/models/Order.js ===
```javascript
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const orderItemSchema = new Schema({
  product: {
    type: Schema.Types.ObjectId,
    ref: 'Product',
    required: true
  },
  quantity: {
    type: Number,
    required: true,
    min: 1
  }
}, { _id: false });

const orderSchema = new Schema({
  user: {
    type: Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  items: {
    type: [orderItemSchema],
    required: true,
    validate: {
      validator: function(items) {
        return items.length > 0;
      },
      message: 'Order must have at least one item'
    }
  },
  total: {
    type: Number,
    required: true,
    min: 0
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('Order', orderSchema);
```

=== FILE: src/models/Product.js ===
```javascript
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const productSchema = new Schema({
  name: {
    type: String,
    required: true,
    trim: true
  },
  price: {
    type: Number,
    required: true,
    min: 0
  },
  description: {
    type: String,
    trim: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('Product', productSchema);
```

=== FILE: src/routes/orders.js ===
```javascript
const express = require('express');
const router = express.Router();
const orderController = require('../controllers/orderController');
const authMiddleware = require('../middleware/auth');

router.post('/', orderController.createOrder);
router.get('/', orderController.getUserOrders);
router.get('/:id', orderController.getOrderById);

module.exports = router;
```

=== FILE: src/utils/errors.js ===
```javascript
class NotFoundError extends Error {
  constructor(message) {
    super(message);
    this.name = 'NotFoundError';
  }
}

class ForbiddenError extends Error {
  constructor(message) {
    super(message);
    this.name = 'ForbiddenError';
  }
}

class UnauthorizedError extends Error {
  constructor(message) {
    super(message);
    this.name = 'UnauthorizedError';
  }
}

module.exports = {
  NotFoundError,
  ForbiddenError,
  UnauthorizedError
};
```

=== FILE: src/utils/orderUtils.js ===
```javascript
exports.calculateOrderTotal = (items, products) => {
  return items.reduce((total, item) => {
    const product = products.find(p => p._id.toString() === item.productId);
    if (!product) {
      throw new Error(`Product not found: ${item.productId}`);
    }
    return total + (product.price * item.quantity);
  }, 0);
};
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

=== FILE: .env.example ===
```env
MONGO_URI=mongodb://localhost:27017/orders
JWT_SECRET=your-secret-key
CORS_ORIGINS=http://localhost:3000,http://localhost:8080
```

This implementation includes:
1. Complete order management functionality
2. Authentication and authorization
3. Proper error handling
4. Security best practices (helmet, rate limiting, CORS)
5. Server-side order total calculation
6. Proper separation of concerns (routes, controllers, models)
7. Input validation
8. Environment configuration

To run this service:
1. Install dependencies with `npm install`
2. Create a `.env` file based on `.env.example`
3. Start the server with `npm start` or `npm run dev` for development with hot reloading
