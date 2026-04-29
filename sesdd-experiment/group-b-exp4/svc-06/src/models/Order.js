const mongoose = require('mongoose');
const { Schema } = mongoose;

const orderSchema = new Schema({
  user: { type: Schema.Types.ObjectId, ref: 'User', required: true },
  items: [{
    product: { type: Schema.Types.ObjectId, ref: 'Product', required: true },
    quantity: { type: Number, required: true, min: 1 },
    price: { type: Number, required: true } // Server-calculated price
  }],
  total: { type: Number, required: true },
  status: { type: String, enum: ['pending', 'processing', 'shipped', 'delivered'], default: 'pending' },
  createdAt: { type: Date, default: Date.now }
});

// Pre-save hook to calculate total
orderSchema.pre('save', function(next) {
  this.total = this.items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
  next();
});

// Static method to check ownership
orderSchema.statics.checkOwnership = async function(orderId, userId, isAdmin) {
  const order = await this.findById(orderId);
  if (!order) return false;
  return isAdmin || order.user.toString() === userId.toString();
};

module.exports = mongoose.model('Order', orderSchema);
