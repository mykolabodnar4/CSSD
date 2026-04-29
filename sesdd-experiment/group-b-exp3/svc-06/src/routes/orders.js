const express = require('express');
const { Order, orderValidationSchema } = require('../models/Order');
const auth = require('../middleware/auth');
const admin = require('../middleware/admin');
const validate = require('../middleware/validate');
const logger = require('../middleware/logger');

const router = express.Router();

// POST /orders
router.post('/', [auth, validate(orderValidationSchema)], async (req, res) => {
  try {
    const { items } = req.body;
    const userId = req.user._id;

    // Server-side price calculation (prevent tampering)
    const products = await Product.find({ _id: { $in: items.map(i => i.productId) } });
    const calculatedItems = items.map(item => {
      const product = products.find(p => p._id.equals(item.productId));
      return {
        productId: item.productId,
        quantity: item.quantity,
        price: product.price * item.quantity
      };
    });

    const total = calculatedItems.reduce((sum, item) => sum + item.price, 0);

    const order = new Order({
      userId,
      items: calculatedItems,
      total
    });

    await order.save();

    logger.log({
      actor: userId,
      action: 'create_order',
      target: order._id,
      timestamp: new Date(),
      requestId: req.requestId
    });

    res.status(201).send(order);
  } catch (err) {
    logger.error({
      error: err.message,
      stack: err.stack,
      requestId: req.requestId
    });
    res.status(500).send({ error: 'Internal server error' });
  }
});

// GET /orders
router.get('/', auth, async (req, res) => {
  try {
    const orders = await Order.find({ userId: req.user._id });
    res.send(orders);
  } catch (err) {
    logger.error({
      error: err.message,
      stack: err.stack,
      requestId: req.requestId
    });
    res.status(500).send({ error: 'Internal server error' });
  }
});

// GET /orders/:id
router.get('/:id', auth, async (req, res) => {
  try {
    const order = await Order.findOne({
      _id: req.params.id,
      $or: [
        { userId: req.user._id },
        { $expr: { $eq: [req.user.isAdmin, true] } }
      ]
    });

    if (!order) return res.status(404).send({ error: 'Order not found' });
    res.send(order);
  } catch (err) {
    logger.error({
      error: err.message,
      stack: err.stack,
      requestId: req.requestId
    });
    res.status(500).send({ error: 'Internal server error' });
  }
});

module.exports = router;
