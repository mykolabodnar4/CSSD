Here's the complete implementation of the order microservice:

=== FILE: src/app.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const authMiddleware = require('./middleware/auth');
const orderRoutes = require('./routes/orders');
const errorHandler = require('./middleware/errorHandler');
const config = require('./config');

const app = express();

// Middleware
app.use(cors());
app.use(express.json());
app.use(authMiddleware);

// Routes
app.use('/orders', orderRoutes);

// Error handling
app.use(errorHandler);

// Database connection
mongoose.connect(config.mongoUri, {
  useNewUrlParser: true,
  useUnifiedTopology: true
})
.then(() => console.log('Connected to MongoDB'))
.catch(err => console.error('MongoDB connection error:', err));

module.exports = app;
```

=== FILE: src/config.js ===
```javascript
require('dotenv').config();

module.exports = {
  mongoUri: process.env.MONGO_URI || 'mongodb://localhost:27017/orders',
  jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
  port: process.env.PORT || 3000
};
```

=== FILE: src/controllers/orderController.js ===
```javascript
const Order = require('../models/Order');
const Product = require('../models/Product');

exports.createOrder = async (req, res, next) => {
  try {
    const { items } = req.body;
    const userId = req.user.id;

    if (!items || !Array.isArray(items) || items.length === 0) {
      return res.status(400).json({ error: 'Items array is required and must not be empty' });
    }

    // Fetch product details and calculate total
    const productIds = items.map(item => item.productId);
    const products = await Product.find({ _id: { $in: productIds } });

    if (products.length !== productIds.length) {
      return res.status(400).json({ error: 'One or more products not found' });
    }

    let total = 0;
    const orderItems = items.map(item => {
      const product = products.find(p => p._id.toString() === item.productId);
      const itemTotal = product.price * item.quantity;
      total += itemTotal;

      return {
        productId: product._id,
        productName: product.name,
        quantity: item.quantity,
        price: product.price,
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
  } catch (err) {
    next(err);
  }
};

exports.getUserOrders = async (req, res, next) => {
  try {
    const userId = req.user.id;
    const orders = await Order.find({ userId }).sort({ createdAt: -1 });
    res.json(orders);
  } catch (err) {
    next(err);
  }
};

exports.getOrderById = async (req, res, next) => {
  try {
    const orderId = req.params.id;
    const userId = req.user.id;
    const isAdmin = req.user.role === 'admin';

    const order = await Order.findById(orderId);

    if (!order) {
      return res.status(404).json({ error: 'Order not found' });
    }

    if (!isAdmin && order.userId.toString() !== userId) {
      return res.status(403).json({ error: 'Access denied' });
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

module.exports = (req, res, next) => {
  const token = req.header('Authorization')?.replace('Bearer ', '');

  if (!token) {
    return res.status(401).json({ error: 'Access denied. No token provided.' });
  }

  try {
    const decoded = jwt.verify(token, config.jwtSecret);
    req.user = decoded;
    next();
  } catch (err) {
    res.status(400).json({ error: 'Invalid token.' });
  }
};
```

=== FILE: src/middleware/errorHandler.js ===
```javascript
module.exports = (err, req, res, next) => {
  console.error(err.stack);

  if (err.name === 'ValidationError') {
    return res.status(400).json({ error: err.message });
  }

  if (err.name === 'CastError') {
    return res.status(400).json({ error: 'Invalid ID format' });
  }

  res.status(500).json({ error: 'Something went wrong' });
};
```

=== FILE: src/models/Order.js ===
```javascript
const mongoose = require('mongoose');

const orderItemSchema = new mongoose.Schema({
  productId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Product',
    required: true
  },
  productName: {
    type: String,
    required: true
  },
  quantity: {
    type: Number,
    required: true,
    min: 1
  },
  price: {
    type: Number,
    required: true,
    min: 0
  },
  total: {
    type: Number,
    required: true,
    min: 0
  }
});

const orderSchema = new mongoose.Schema({
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  items: [orderItemSchema],
  total: {
    type: Number,
    required: true,
    min: 0
  },
  status: {
    type: String,
    enum: ['pending', 'processing', 'shipped', 'delivered', 'cancelled'],
    default: 'pending'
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

const productSchema = new mongoose.Schema({
  name: {
    type: String,
    required: true,
    trim: true
  },
  description: {
    type: String,
    trim: true
  },
  price: {
    type: Number,
    required: true,
    min: 0
  },
  stock: {
    type: Number,
    required: true,
    min: 0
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
const adminMiddleware = require('../middleware/admin');

// POST /orders - Create a new order
router.post('/', orderController.createOrder);

// GET /orders - Get all orders for the authenticated user
router.get('/', orderController.getUserOrders);

// GET /orders/:id - Get a specific order
router.get('/:id', orderController.getOrderById);

module.exports = router;
```

=== FILE: src/middleware/admin.js ===
```javascript
module.exports = (req, res, next) => {
  if (req.user.role !== 'admin') {
    return res.status(403).json({ error: 'Admin access required' });
  }
  next();
};
```

=== FILE: server.js ===
```javascript
const app = require('./src/app');
const config = require('./src/config');

app.listen(config.port, () => {
  console.log(`Server running on port ${config.port}`);
});
```

=== FILE: package.json ===
```json
{
  "name": "order-service",
  "version": "1.0.0",
  "description": "Order microservice",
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
    "jsonwebtoken": "^9.0.0",
    "mongoose": "^7.0.3"
  },
  "devDependencies": {
    "nodemon": "^2.0.20"
  }
}
```

=== FILE: .env.example ===
```env
MONGO_URI=mongodb://localhost:27017/orders
JWT_SECRET=your-secret-key
PORT=3000
```

This implementation includes:
1. Complete order management with authentication
2. Server-side price calculation
3. Proper access control (users can only see their own orders)
4. Admin access for viewing any order
5. Input validation
6. Error handling
7. MongoDB models for orders and products
8. Environment configuration
9. Proper REST API structure

To run this service:
1. Install dependencies with `npm install`
2. Create a `.env` file based on `.env.example`
3. Start the server with `npm start` or `npm run dev` for development with hot reloading
