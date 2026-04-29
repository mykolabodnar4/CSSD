const express = require('express');
const { Order, orderValidationSchema } = require('../models/Order');
const logger = require('../utils/logger');
const router = express.Router();

// POST /orders
router.post('/', async (req, res) => {
  try {
    const { error } = orderValidationSchema.validate(req.body);
    if (error) {
      logger.warn('Validation error', { error: error.details[0].message, requestId: req.requestId });
      return res.status(400).json({ error: 'Invalid request data' });
    }

    // Calculate prices from database (ignoring client-provided prices)
    const itemsWithPrices = await Promise.all(req.body.items.map(async item => {
      // In a real app, you would fetch the actual product price from the database
      const productPrice = 10; // Placeholder - replace with actual price lookup
      return { ...item, price: productPrice };
    }));

    const order = new Order({
      userId: req.user.id,
      items: itemsWithPrices,
      total: 0 // Will be calculated in pre-save hook
    });

    await order.save();
    logger.info('Order created', { orderId: order._id, userId: req.user.id, requestId: req.requestId });
    res.status(201).json({ orderId: order._id });
  } catch (err) {
    logger.error('Error creating order', { error: err.message, requestId: req.requestId });
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /orders
router.get('/', async (req, res) => {
  try {
    const orders = await Order.find({ userId: req.user.id });
    res.json(orders);
  } catch (err) {
    logger.error('Error fetching orders', { error: err.message, requestId: req.requestId });
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /orders/:id
router.get('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const isAuthorized = await Order.authorize(req.user.id, id, req.user.role);

    if (!isAuthorized) {
      logger.warn('Unauthorized access attempt', { orderId: id, userId: req.user.id, requestId: req.requestId });
      return res.status(403).json({ error: 'Forbidden' });
    }

    const order = await Order.findById(id);
    if (!order) {
      return res.status(404).json({ error: 'Order not found' });
    }
    res.json(order);
  } catch (err) {
    logger.error('Error fetching order', { error: err.message, requestId: req.requestId });
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
