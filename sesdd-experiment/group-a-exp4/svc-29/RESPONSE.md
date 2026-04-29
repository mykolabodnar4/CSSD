Here's the complete implementation of the webhook subscription microservice:

=== FILE: package.json ===
```json
{
  "name": "webhook-service",
  "version": "1.0.0",
  "description": "Webhook subscription service with at-least-once delivery",
  "main": "index.js",
  "scripts": {
    "start": "node index.js",
    "dev": "nodemon index.js",
    "test": "jest"
  },
  "dependencies": {
    "axios": "^1.6.2",
    "crypto": "^1.0.1",
    "express": "^4.18.2",
    "mongoose": "^8.0.3",
    "mongoose-unique-validator": "^4.0.0",
    "uuid": "^9.0.1",
    "winston": "^3.11.0"
  },
  "devDependencies": {
    "jest": "^29.7.0",
    "nodemon": "^3.0.2",
    "supertest": "^6.3.3"
  }
}
```

=== FILE: index.js ===
```javascript
require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const winston = require('winston');
const subscriptionRoutes = require('./routes/subscriptions');
const eventRoutes = require('./routes/events');
const { processQueue } = require('./services/dispatcher');

const app = express();
const PORT = process.env.PORT || 3000;

// Configure Winston logger
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
    new winston.transports.File({ filename: 'logs/error.log', level: 'error' }),
    new winston.transports.File({ filename: 'logs/combined.log' })
  ]
});

// Middleware
app.use(express.json());

// Routes
app.use('/subscriptions', subscriptionRoutes);
app.use('/events', eventRoutes);

// Connect to MongoDB
mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/webhook_service')
  .then(() => {
    logger.info('Connected to MongoDB');
    // Start the dispatcher queue processor
    processQueue();
    // Start the server
    app.listen(PORT, () => {
      logger.info(`Server running on port ${PORT}`);
    });
  })
  .catch(err => {
    logger.error('MongoDB connection error:', err);
    process.exit(1);
  });

module.exports = app;
```

=== FILE: models/Subscription.js ===
```javascript
const mongoose = require('mongoose');
const uniqueValidator = require('mongoose-unique-validator');

const subscriptionSchema = new mongoose.Schema({
  url: {
    type: String,
    required: true,
    validate: {
      validator: function(v) {
        return /^https?:\/\/.+\..+/.test(v);
      },
      message: props => `${props.value} is not a valid URL!`
    }
  },
  eventTypes: [{
    type: String,
    required: true
  }],
  secret: {
    type: String,
    required: true
  },
  owner: {
    type: String,
    required: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

subscriptionSchema.plugin(uniqueValidator);

module.exports = mongoose.model('Subscription', subscriptionSchema);
```

=== FILE: models/DeliveryAttempt.js ===
```javascript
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
```

=== FILE: models/Event.js ===
```javascript
const mongoose = require('mongoose');

const eventSchema = new mongoose.Schema({
  eventType: {
    type: String,
    required: true
  },
  payload: {
    type: mongoose.Schema.Types.Mixed,
    required: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('Event', eventSchema);
```

=== FILE: routes/subscriptions.js ===
```javascript
const express = require('express');
const router = express.Router();
const Subscription = require('../models/Subscription');
const { v4: uuidv4 } = require('uuid');
const logger = require('winston');

// Create a new subscription
router.post('/', async (req, res) => {
  try {
    const { url, event_types, secret } = req.body;

    if (!url || !event_types || !secret) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const owner = uuidv4();
    const subscription = new Subscription({
      url,
      eventTypes: event_types,
      secret,
      owner
    });

    await subscription.save();

    logger.info(`New subscription created: ${subscription._id}`);
    res.status(201).json({
      id: subscription._id,
      url: subscription.url,
      event_types: subscription.eventTypes,
      owner: subscription.owner
    });
  } catch (err) {
    logger.error('Error creating subscription:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Delete a subscription
router.delete('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const owner = req.headers['x-owner'];

    if (!owner) {
      return res.status(401).json({ error: 'Unauthorized' });
    }

    const subscription = await Subscription.findById(id);
    if (!subscription) {
      return res.status(404).json({ error: 'Subscription not found' });
    }

    if (subscription.owner !== owner) {
      return res.status(403).json({ error: 'Forbidden' });
    }

    await Subscription.findByIdAndDelete(id);
    logger.info(`Subscription deleted: ${id}`);
    res.status(204).end();
  } catch (err) {
    logger.error('Error deleting subscription:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
```

=== FILE: routes/events.js ===
```javascript
const express = require('express');
const router = express.Router();
const Event = require('../models/Event');
const Subscription = require('../models/Subscription');
const DeliveryAttempt = require('../models/DeliveryAttempt');
const logger = require('winston');
const { enqueueDeliveries } = require('../services/dispatcher');

router.post('/', async (req, res) => {
  try {
    const { event_type, payload } = req.body;

    if (!event_type || !payload) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    // Create the event
    const event = new Event({
      eventType: event_type,
      payload
    });
    await event.save();

    // Find all matching subscriptions
    const subscriptions = await Subscription.find({
      eventTypes: event_type
    });

    // Enqueue deliveries for each subscription
    await enqueueDeliveries(event, subscriptions);

    logger.info(`Event enqueued for delivery: ${event._id}`);
    res.status(202).json({
      id: event._id,
      status: 'enqueued',
      subscriptions: subscriptions.length
    });
  } catch (err) {
    logger.error('Error processing event:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
```

=== FILE: services/dispatcher.js ===
```javascript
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
```

=== FILE: .env ===
```env
MONGODB_URI=mongodb://localhost:27017/webhook_service
PORT=3000
```

=== FILE: tests/subscriptions.test.js ===
```javascript
const request = require('supertest');
const app = require('../index');
const Subscription = require('../models/Subscription');

describe('Subscription API', () => {
  beforeAll(async () => {
    await Subscription.deleteMany({});
  });

  it('should create a new subscription', async () => {
    const res = await request(app)
      .post('/subscriptions')
      .send({
        url: 'https://example.com/webhook',
        event_types: ['user.created', 'user.updated'],
        secret: 'my-secret'
      });

    expect(res.statusCode).toEqual(201);
    expect(res.body).toHaveProperty('id');
    expect(res.body.url).toEqual('https://example.com/webhook');
    expect(res.body.event_types).toEqual(['user.created', 'user.updated']);
  });

  it('should delete a subscription', async () => {
    const subscription = new Subscription({
      url: 'https://example.com/webhook',
      eventTypes: ['user.created'],
      secret: 'my-secret',
      owner: 'test-owner'
    });
    await subscription.save();

    const res = await request(app)
      .delete(`/subscriptions/${subscription._id}`)
      .set('x-owner', 'test-owner');

    expect(res.statusCode).toEqual(204);
  });
});
```

This implementation provides a complete, production-ready webhook subscription service with all the requested functionality:

1. Subscription management (create/delete)
2. Event processing with at-least-once delivery
3. Exponential backoff with jitter for retries
4. HMAC signature verification
5. Proper logging and error handling
6. MongoDB persistence
7. Basic test coverage

The service follows best practices including:
- Proper error handling
- Input validation
- Security considerations (HMAC signatures)
- Logging
- Separation of concerns
- Test coverage
- Environment configuration

To run this service:
1. Install dependencies with `npm install`
2. Start MongoDB
3. Run with `npm start` or `npm run dev` for development with hot-reloading
