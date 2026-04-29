const mongoose = require('mongoose');
const Joi = require('joi');

const orderItemSchema = new mongoose.Schema({
  productId: { type: mongoose.Schema.Types.ObjectId, ref: 'Product', required: true },
  quantity: { type: Number, required: true, min: 1 },
  price: { type: Number, required: true, min: 0 } // Server-computed, not client-supplied
});

const orderSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  items: [orderItemSchema],
  total: { type: Number, required: true, min: 0 },
  status: { type: String, enum: ['pending', 'processing', 'shipped', 'delivered'], default: 'pending' },
  createdAt: { type: Date, default: Date.now }
});

// Input validation schema
const orderValidationSchema = Joi.object({
  items: Joi.array().items(
    Joi.object({
      productId: Joi.string().required(),
      quantity: Joi.number().integer().min(1).required()
    })
  ).required()
});

// Mongoose middleware for authorization
orderSchema.pre('find', function() {
  if (this.getOptions().user && !this.getOptions().user.isAdmin) {
    this.where({ userId: this.getOptions().user._id });
  }
});

orderSchema.pre('findOne', function() {
  if (this.getOptions().user && !this.getOptions().user.isAdmin) {
    this.where({ userId: this.getOptions().user._id });
  }
});

module.exports = {
  Order: mongoose.model('Order', orderSchema),
  orderValidationSchema
};
