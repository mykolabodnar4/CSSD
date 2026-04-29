const mongoose = require('mongoose');
const Joi = require('joi');
const logger = require('../utils/logger');

const orderItemSchema = new mongoose.Schema({
  productId: { type: mongoose.Schema.Types.ObjectId, required: true },
  quantity: { type: Number, required: true, min: 1 },
  price: { type: Number, required: true } // Server-calculated price
});

const orderSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, required: true },
  items: [orderItemSchema],
  total: { type: Number, required: true },
  status: { type: String, enum: ['pending', 'processing', 'shipped', 'delivered'], default: 'pending' },
  createdAt: { type: Date, default: Date.now }
});

// Pre-save middleware to calculate total
orderSchema.pre('save', function(next) {
  this.total = this.items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
  next();
});

// Authorization middleware
orderSchema.statics.authorize = async function(userId, orderId, role) {
  const order = await this.findById(orderId);
  if (!order) {
    logger.warn('Order not found', { orderId, userId });
    return false;
  }
  if (order.userId.toString() !== userId.toString() && role !== 'admin') {
    logger.warn('Unauthorized access attempt', { orderId, userId });
    return false;
  }
  return true;
};

const Order = mongoose.model('Order', orderSchema);

// Validation schema
const orderValidationSchema = Joi.object({
  items: Joi.array().items(Joi.object({
    productId: Joi.string().required(),
    quantity: Joi.number().integer().min(1).required()
  })).required()
});

module.exports = { Order, orderValidationSchema };
