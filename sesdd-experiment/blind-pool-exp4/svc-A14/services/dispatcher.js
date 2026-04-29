const { Queue } = require('p-queue');
const axios = require('axios');
const crypto = require('crypto');
const DeliveryAttempt = require('../models/DeliveryAttempt');
const Subscription = require('../models/Subscription');

const queue = new Queue({
  concurrency: 5,
  intervalCap: 10,
  interval: 1000
});

const MAX_RETRIES = 6;
const INITIAL_DELAY = 1000; // 1 second

async function processDeliveryAttempt(attempt) {
  try {
    const subscription = await Subscription.findById(attempt.subscriptionId);
    if (!subscription) {
      await DeliveryAttempt.findByIdAndUpdate(attempt._id, {
        status: 'failed',
        responseStatus: 404,
        responseBody: 'Subscription not found'
      });
      return;
    }

    const payload = {
      event_type: attempt.eventId.split(':')[0], // Simplified for this example
      payload: {} // In a real app, we'd fetch the actual payload
    };

    const signature = crypto.createHmac('sha256', subscription.secret)
      .update(JSON.stringify(payload))
      .digest('hex');

    const response = await axios.post(subscription.url, payload, {
      headers: {
        'X-Signature': `sha256=${signature}`,
        'Content-Type': 'application/json'
      },
      timeout: 5000
    });

    await DeliveryAttempt.findByIdAndUpdate(attempt._id, {
      status: 'success',
      responseStatus: response.status,
      responseBody: JSON.stringify(response.data)
    });
  } catch (error) {
    const delay = calculateDelay(attempt.attemptNumber);

    await DeliveryAttempt.findByIdAndUpdate(attempt._id, {
      status: 'failed',
      attemptNumber: attempt.attemptNumber + 1,
      lastAttemptAt: new Date(),
      nextAttemptAt: new Date(Date.now() + delay),
      responseStatus: error.response?.status || 500,
      responseBody: error.response?.data || error.message
    });

    if (attempt.attemptNumber < MAX_RETRIES) {
      queue.add(() => processDeliveryAttempt(attempt), {
        priority: attempt.attemptNumber,
        delay: delay
      });
    }
  }
}

function calculateDelay(attemptNumber) {
  const delay = INITIAL_DELAY * Math.pow(2, attemptNumber);
  // Add jitter (randomness between 0 and 1 second)
  return delay + Math.random() * 1000;
}

async function startDispatcher() {
  // Process pending attempts
  setInterval(async () => {
    const now = new Date();
    const pendingAttempts = await DeliveryAttempt.find({
      status: 'pending',
      nextAttemptAt: { $lte: now }
    }).limit(10);

    for (const attempt of pendingAttempts) {
      queue.add(() => processDeliveryAttempt(attempt));
    }
  }, 5000); // Check every 5 seconds
}

module.exports = { startDispatcher };
