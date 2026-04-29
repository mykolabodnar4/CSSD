const mongoose = require('mongoose');

const deliveryAttemptSchema = new mongoose.Schema({
  eventId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Event',
    required: true
  },
  subscriptionId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Subscription',
    required: true
  },
  attemptNumber: {
    type: Number,
    required: true,
    min: 1,
    max: 6
  },
  status: {
    type: String,
    enum: ['pending', 'success', 'failed'],
    default: 'pending'
  },
  responseStatus: Number,
  responseBody: String,
  scheduledAt: {
    type: Date,
    required: true
  },
  completedAt: Date,
  error: String
}, {
  timestamps: true
});

module.exports = mongoose.model('DeliveryAttempt', deliveryAttemptSchema);
