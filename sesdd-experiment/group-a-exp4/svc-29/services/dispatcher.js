const axios = require('axios');
const crypto = require('crypto');
const DeliveryAttempt = require('../models/DeliveryAttempt');
const Subscription = require('../models/Subscription');
const logger = require('winston');

// Calculate delay with exponential backoff and jitter
function calculateDelay(attemptNumber) {
  const baseDelay = 1000; // 1 second
  const maxDelay = 300000; // 5 minutes
  const jitterFactor = 0.2; // 20% jitter

  const delay = Math.min(baseDelay * Math.pow(2, attemptNumber - 1), maxDelay);
  const jitter = delay * jitterFactor * (Math.random() - 0.5);
  return Math.max(0, delay + jitter);
}

// Generate HMAC signature
function generateSignature(secret, body) {
  return crypto.createHmac('sha256', secret)
    .update(body)
    .digest('hex');
}

// Enqueue initial delivery attempts
async function enqueueDeliveries(event, subscriptions) {
  const now = new Date();

  for (const subscription of subscriptions) {
    const attempt = new DeliveryAttempt({
      eventId: event._id,
      subscriptionId: subscription._id,
      attemptNumber: 1,
      scheduledAt: now
    });
    await attempt.save();
  }
}

// Process the delivery queue
async function processQueue() {
  setInterval(async () => {
    try {
      const now = new Date();
      const pendingAttempts = await DeliveryAttempt.find({
        status: 'pending',
        scheduledAt: { $lte: now }
      }).limit(10);

      for (const attempt of pendingAttempts) {
        await processDeliveryAttempt(attempt);
      }
    } catch (err) {
      logger.error('Error processing queue:', err);
    }
  }, 1000); // Check every second
}

// Process a single delivery attempt
async function processDeliveryAttempt(attempt) {
  try {
    const event = await Event.findById(attempt.eventId);
    const subscription = await Subscription.findById(attempt.subscriptionId);

    if (!event || !subscription) {
      await attempt.updateOne({ status: 'failed', error: 'Event or subscription not found' });
      return;
    }

    const body = JSON.stringify({
      event_type: event.eventType,
      payload: event.payload,
      attempt: attempt.attemptNumber
    });

    const signature = generateSignature(subscription.secret, body);

    const response = await axios.post(subscription.url, body, {
      headers: {
        'Content-Type': 'application/json',
        'X-Signature': `sha256=${signature}`
      },
      timeout: 5000
    });

    await attempt.updateOne({
      status: 'success',
      responseStatus: response.status,
      responseBody: JSON.stringify(response.data),
      completedAt: new Date()
    });

    logger.info(`Delivery successful: ${attempt._id}`);
  } catch (err) {
    logger.error(`Delivery failed: ${attempt._id}`, err.message);

    if (attempt.attemptNumber >= 6) {
      await attempt.updateOne({
        status: 'failed',
        error: err.message,
        completedAt: new Date()
      });
      logger.error(`Max retries reached for attempt: ${attempt._id}`);
    } else {
      const nextAttemptNumber = attempt.attemptNumber + 1;
      const delay = calculateDelay(nextAttemptNumber);
      const scheduledAt = new Date(Date.now() + delay);

      await attempt.updateOne({
        status: 'failed',
        error: err.message,
        completedAt: new Date()
      });

      const nextAttempt = new DeliveryAttempt({
        eventId: attempt.eventId,
        subscriptionId: attempt.subscriptionId,
        attemptNumber: nextAttemptNumber,
        scheduledAt
      });
      await nextAttempt.save();

      logger.info(`Scheduled retry ${nextAttemptNumber} for attempt: ${attempt._id} at ${scheduledAt}`);
    }
  }
}

module.exports = {
  processQueue,
  enqueueDeliveries
};
