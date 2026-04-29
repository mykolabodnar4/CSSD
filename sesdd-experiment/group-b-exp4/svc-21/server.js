const express = require('express');
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const bcrypt = require('bcrypt');
const cookieParser = require('cookie-parser');
const helmet = require('helmet');
const { pinoHttp } = require('pino-http');
const Ajv = require('ajv');

const app = express();
const logger = pinoHttp();
const ajv = new Ajv();

// SEC-010: Security headers
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", "'unsafe-inline'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:"]
    }
  }
}));

// SEC-007: Structured logging
app.use(logger);

// SEC-002: JWT auth middleware
const authenticate = (req, res, next) => {
  const token = req.cookies.access_token;
  if (!token) return res.status(401).json({ error: 'Unauthorized' });

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    res.status(401).json({ error: 'Invalid token' });
  }
};

// SEC-001: Order schema validation
const orderSchema = {
  type: 'object',
  properties: {
    items: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          productId: { type: 'string' },
          quantity: { type: 'integer', minimum: 1 }
        },
        required: ['productId', 'quantity']
      }
    }
  },
  required: ['items']
};

// SEC-004: Mongoose model with ownership checks
const orderSchemaMongoose = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, required: true },
  items: [{
    productId: { type: mongoose.Schema.Types.ObjectId, required: true },
    quantity: { type: Number, required: true }
  }],
  total: { type: Number, required: true }
});

// SEC-003: Pre-find middleware for ownership
orderSchemaMongoose.pre('find', function() {
  if (this.getOptions()._authUser && !this.getOptions()._authUser.isAdmin) {
    this.where({ userId: this.getOptions()._authUser.id });
  }
});

const Order = mongoose.model('Order', orderSchemaMongoose);

// SEC-006: Generic error handler
app.use((err, req, res, next) => {
  logger(req, { error: err.message });
  res.status(500).json({ error: 'Internal server error' });
});

// Routes
app.post('/orders', authenticate, async (req, res) => {
  const validate = ajv.compile(orderSchema);
  if (!validate(req.body)) {
    return res.status(400).json({ error: 'Invalid input' });
  }

  // SEC-003: Compute total server-side
  const total = req.body.items.reduce((sum, item) => {
    return sum + (item.quantity * 10); // Mock price logic
  }, 0);

  const order = new Order({
    userId: req.user.id,
    items: req.body.items,
    total
  });

  await order.save();
  res.status(201).json(order);
});

app.get('/orders', authenticate, async (req, res) => {
  const orders = await Order.find({ userId: req.user.id });
  res.json(orders);
});

app.get('/orders/:id', authenticate, async (req, res) => {
  const order = await Order.findById(req.params.id).orFail();
  if (!req.user.isAdmin && order.userId.toString() !== req.user.id) {
    return res.status(403).json({ error: 'Forbidden' });
  }
  res.json(order);
});

mongoose.connect(process.env.MONGODB_URI).then(() => {
  app.listen(3000, () => console.log('Server running'));
});
