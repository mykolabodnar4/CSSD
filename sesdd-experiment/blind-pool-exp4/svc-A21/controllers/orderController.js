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
