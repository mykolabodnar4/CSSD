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
