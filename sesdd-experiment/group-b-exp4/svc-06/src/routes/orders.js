const express = require('express');
const router = express.Router();
const Order = require('../models/Order');
const Product = require('../models/Product');
const Joi = require('joi');

// Validation schemas
const orderItemSchema = Joi.object({
  product: Joi.string().required(),
  quantity: Joi.number().integer().min(1).required()
});

const orderSchema = Joi.object({
  items: Joi.array().items(orderItemSchema).min(1).required()
});

// POST /orders
router.post('/', async (req, res) => {
  try {
    const { error } = orderSchema.validate(req.body);
    if (error) {
      return res.status(400).json({ error: 'Invalid order data' });
    }

    // Fetch products and calculate server-side prices
    const productIds = req.body.items.map(item => item.product);
    const products = await Product.find({ _id: { $in: productIds } });

    if (products.length !== productIds.length) {
      return res.status(400).json({ error: 'One or more products not found' });
    }

    const items = req.body.items.map(item => {
      const product = products.find(p => p._id.toString() === item.product);
      return {
        product: product._id,
        quantity: item.quantity,
        price: product.price // Use server-side price
      };
    });

    const order = new Order({
      user: req.user._id,
      items
    });

    await order.save();
    res.status(201).json({ order });
  } catch (err) {
    res.status(500).json({ error: 'Failed to create order' });
  }
});

// GET /orders
router.get('/', async (req, res) => {
  try {
    const orders = await Order.find({ user: req.user._id }).sort({ createdAt: -1 });
    res.json({ orders });
  } catch (err) {
    res.status(500).json({ error: 'Failed to fetch orders' });
  }
});

// GET /orders/:id
router.get('/:id', async (req, res) => {
  try {
    const orderId = req.params.id;
    const isAdmin = req.user.role === 'admin';

    const hasAccess = await Order.checkOwnership(orderId, req.user._id, isAdmin);
    if (!hasAccess) {
      return res.status(403).json({ error: 'Forbidden' });
    }

    const order = await Order.findById(orderId);
    if (!order) {
      return res.status(404).json({ error: 'Order not found' });
    }

    res.json({ order });
  } catch (err) {
    res.status(500).json({ error: 'Failed to fetch order' });
  }
});

module.exports = router;
