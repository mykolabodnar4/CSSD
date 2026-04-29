const mongoose = require('mongoose');

const deliveryAttemptSchema = new mongoose.Schema({
  eventId: {
    type: String,
    required: true
  },
  subscriptionId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Subscription',
    required: true
  },
  status: {
    type: String,
    enum: ['pending', 'success', 'failed'],
    default: 'pending'
  },
  attemptNumber: {
    type: Number,
    default: 0
  },
  lastAttemptAt: {
    type: Date
  },
  nextAttemptAt: {
    type: Date
  },
  responseStatus: {
    type: Number
  },
  responseBody: {
    type: String
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('DeliveryAttempt', deliveryAttemptSchema);
