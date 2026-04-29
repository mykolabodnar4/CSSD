I'll implement a billing webhook microservice with Express, Mongoose, and MongoDB integration. The implementation includes webhook verification, idempotency, and subscription management endpoints.

=== FILE: src/index.js ===
```javascript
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
```

=== FILE: src/models/Subscription.js ===
```javascript
const mongoose = require('mongoose');

const webhookEventSchema = new mongoose.Schema({
  eventId: {
    type: String,
    required: true,
    unique: true,
  },
  eventType: {
    type: String,
    required: true,
  },
  receivedAt: {
    type: Date,
    default: Date.now,
  },
});

const subscriptionSchema = new mongoose.Schema({
  userId: {
    type: String,
    required: true,
    unique: true,
    index: true,
  },
  status: {
    type: String,
    required: true,
    enum: ['active', 'inactive', 'canceled', 'trial'],
    default: 'inactive',
  },
  plan: {
    type: String,
    default: 'free',
  },
  expiresAt: {
    type: Date,
    default: null,
  },
  webhookEvents: [webhookEventSchema],
  createdAt: {
    type: Date,
    default: Date.now,
  },
  updatedAt: {
    type: Date,
    default: Date.now,
  },
});

module.exports = mongoose.model('Subscription', subscriptionSchema);
```

=== FILE: src/middleware/auth.js ===
```javascript
const log = require('../utils/logger').log;

// Mock authentication middleware
// In a real application, this would validate JWT tokens or use another auth mechanism
const authMiddleware = (req, res, next) => {
  try {
    // Extract user ID from authorization header or token
    // This is a simplified example assuming the user ID is passed in headers
    const userId = req.headers['x-user-id'];
    if (!userId) {
      return res.status(401).json({ error: 'Unauthorized: Missing user ID' });
    }

    // Attach user to request object
    req.user = { id: userId };
    next();
  } catch (error) {
    log.error('Authentication error:', error);
    return res.status(401).json({ error: 'Unauthorized' });
  }
};

module.exports = authMiddleware;
```

=== FILE: src/utils/logger.js ===
```javascript
const winston = require('winston');

// Configure logger
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
    new winston.transports.File({ filename: 'logs/error.log', level: 'error' }),
    new winston.transports.File({ filename: 'logs/combined.log' }),
  ],
});

module.exports = {
  log: logger,
};
```

=== FILE: package.json ===
```json
{
  "name": "billing-service",
  "version": "1.0.0",
  "description": "Microservice for handling billing webhooks and subscription management",
  "main": "src/index.js",
  "scripts": {
    "start": "node src/index.js",
    "dev": "nodemon src/index.js"
  },
  "dependencies": {
    "express": "^4.17.1",
    "mongoose": "^6.0.0",
    "winston": "^3.3.3"
  },
  "devDependencies": {
    "nodemon": "^2.0.15"
  }
}
```

=== FILE: .env ===
```
PORT=3000
MONGODB_URI=mongodb://localhost/billing-service
WEBHOOK_SECRET=your-webhook-secret
```

=== FILE: README.md ===
```markdown
# Billing Service

A microservice for handling billing webhooks and managing user subscriptions.

## Features
- Receives and verifies billing webhooks
- Ensures idempotency using event IDs
- Provides endpoints for subscription management
- Stores subscription data in MongoDB

## Setup
1. Install dependencies:
   ```
   npm install
   ```
2. Configure environment variables in `.env` file
3. Start MongoDB locally or provide a connection URI
4. Run the service:
   ```
   npm start
   ```

## Endpoints
- `POST /webhooks/billing` - Handle billing webhooks (signature verified)
- `GET /subscription/me` - Get current user's subscription
- `PATCH /subscription/cancel` - Cancel current user's subscription

## Environment Variables
- `PORT`: Server port (default: 3000)
- `MONGODB_URI`: MongoDB connection string
- `WEBHOOK_SECRET`: Secret for verifying webhook signatures
```

This implementation includes:

1. Webhook handling with signature verification using HMAC-SHA256
2. Idempotency check using event IDs to prevent duplicate processing
3. Subscription management endpoints with authentication middleware
4. MongoDB integration using Mongoose for data persistence
5. Proper error handling and logging using Winston
6. Environment variable configuration
7. Documentation and setup instructions

To run the service:
1. Ensure MongoDB is running locally or provide a connection URI
2. Install dependencies with `npm install`
3. Start the server with `npm start`

The authentication middleware is simplified for demonstration. In a production environment, you should integrate with a proper authentication system (e.g., JWT validation).
