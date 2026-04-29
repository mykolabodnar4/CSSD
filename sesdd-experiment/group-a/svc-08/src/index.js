const express = require('express');
const mongoose = require('mongoose');
const crypto = require('crypto');
const authMiddleware = require('./middleware/auth');
const Subscription = require('./models/Subscription');
const { log } = require('./utils/logger');

const app = express();
const PORT = process.env.PORT || 3000;
const MONGODB_URI = process.env.MONGODB_URI || 'mongodb://localhost/billing-service';
const WEBHOOK_SECRET = process.env.WEBHOOK_SECRET || 'your-webhook-secret';

// Middleware
app.use(express.json());

// Connect to MongoDB
mongoose.connect(MONGODB_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
})
  .then(() => log.info('Connected to MongoDB'))
  .catch((err) => log.error('MongoDB connection error:', err));

// Webhook signature verification middleware
const verifyWebhookSignature = (req, res, next) => {
  const signature = req.headers['x-webhook-signature'];
  if (!signature) {
    return res.status(401).json({ error: 'Missing webhook signature' });
  }

  const payload = JSON.stringify(req.body);
  const expectedSignature = crypto
    .createHmac('sha256', WEBHOOK_SECRET)
    .update(payload)
    .digest('hex');

  if (signature !== expectedSignature) {
    return res.status(401).json({ error: 'Invalid webhook signature' });
  }

  next();
};

// Webhook endpoint for billing events
app.post('/webhooks/billing', verifyWebhookSignature, async (req, res) => {
  try {
    const { event_id, event_type, data } = req.body;

    // Check for idempotency using event_id
    const existingEvent = await Subscription.findOne({ 'webhookEvents.eventId': event_id });
    if (existingEvent) {
      log.info(`Duplicate webhook event received: ${event_id}`);
      return res.status(200).json({ status: 'success', message: 'Event already processed' });
    }

    // Process different event types
    if (event_type === 'subscription_updated') {
      const { user_id, status, plan, expires_at } = data;

      await Subscription.findOneAndUpdate(
        { userId: user_id },
        {
          status,
          plan,
          expiresAt: expires_at ? new Date(expires_at) : null,
          updatedAt: new Date(),
          $push: {
            webhookEvents: {
              eventId: event_id,
              eventType: event_type,
              receivedAt: new Date(),
            },
          },
        },
        { upsert: true, new: true }
      );

      log.info(`Subscription updated for user ${user_id}: ${status}`);
    } else if (event_type === 'subscription_canceled') {
      const { user_id } = data;

      await Subscription.findOneAndUpdate(
        { userId: user_id },
        {
          status: 'canceled',
          updatedAt: new Date(),
          $push: {
            webhookEvents: {
              eventId: event_id,
              eventType: event_type,
              receivedAt: new Date(),
            },
          },
        }
      );

      log.info(`Subscription canceled for user ${user_id}`);
    }

    return res.status(200).json({ status: 'success' });
  } catch (error) {
    log.error('Webhook processing error:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

// Get own subscription
app.get('/subscription/me', authMiddleware, async (req, res) => {
  try {
    const userId = req.user.id;
    const subscription = await Subscription.findOne({ userId });

    if (!subscription) {
      return res.status(404).json({ error: 'Subscription not found' });
    }

    return res.status(200).json({
      status: subscription.status,
      plan: subscription.plan,
      expiresAt: subscription.expiresAt,
      createdAt: subscription.createdAt,
      updatedAt: subscription.updatedAt,
    });
  } catch (error) {
    log.error('Error fetching subscription:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

// Cancel subscription
app.patch('/subscription/cancel', authMiddleware, async (req, res) => {
  try {
    const userId = req.user.id;
    const subscription = await Subscription.findOneAndUpdate(
      { userId, status: { $ne: 'canceled' } },
      {
        status: 'canceled',
        updatedAt: new Date(),
      },
      { new: true }
    );

    if (!subscription) {
      return res.status(404).json({ error: 'Subscription not found or already canceled' });
    }

    log.info(`Subscription canceled via API for user ${userId}`);
    return res.status(200).json({ status: 'success', message: 'Subscription canceled' });
  } catch (error) {
    log.error('Error canceling subscription:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

// Error handling middleware
app.use((err, req, res, next) => {
  log.error('Unhandled error:', err);
  res.status(500).json({ error: 'Internal server error' });
});

// Start server
app.listen(PORT, () => {
  log.info(`Server running on port ${PORT}`);
});
