const express = require('express@4.21.2');
const Joi = require('joi@17.13.3');
const pino = require('pino@9.5.0');
const Order = require('../models/order');
const { isAdmin } = require('../middleware/auth');

const router = express.Router();
const logger = pino({ level: process.env.LOG_LEVEL || 'info' });

// Validation schema for POST /orders
const orderSchema = Joi.object({
  items: Joi.array().items(
    Joi.object({
      productId: Joi.string().required(),
      quantity: Joi.number().integer().min(1).required(),
    })
  ).min(1).required(),
});

// POST /orders - Place a new order
router.post('/', async (req, res) => {
  try {
    const { error } = orderSchema.validate(req.body);
    if (error) {
      return res.status(400).json({ error: 'Invalid input' });
    }

    const items = req.body.items.map(item => ({
      productId: item.productId,
      quantity: item.quantity,
      price: getServerSidePrice(item.productId), // Server-side price computation
    }));

    const total = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    const order = new Order({
      userId: req.user.id,
      items,
      total,
    });

    await order.save();
    logger.info({ actor: req.user.id, action: 'create_order', target: order._id, requestId: req.id }, 'Order created');
    res.status(201).json({ id: order._id, total: order.total, status: order.status });
  } catch (err) {
    logger.error({ err: err.message, requestId: req.id }, 'Error creating order');
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /orders - View own order history
router.get('/', async (req, res) => {
  try {
    const orders = await Order.find({ userId: req.user.id }).select('-userId -items.price');
    res.json(orders);
  } catch (err) {
    logger.error({ err: err.message, requestId: req.id }, 'Error fetching orders');
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /orders/{id} - View specific order (owner or admin)
router.get('/:id', async (req, res) => {
  try {
    const order = await Order.findById(req.params.id);
    if (!order) {
      return res.status(404).json({ error: 'Order not found' });
    }

    if (order.userId.toString() !== req.user.id && req.user.role !== 'admin') {
      return res.status(403).json({ error: 'Access denied' });
    }

    res.json(order);
  } catch (err) {
    logger.error({ err: err.message, requestId: req.id }, 'Error fetching order');
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Mock function for server-side price computation
function getServerSidePrice(productId) {
  // This is a placeholder for actual price lookup logic
  const priceMap = { 'prod1': 10, 'prod2': 20 };
  return priceMap[productId] || 0;
}

module.exports = router;
