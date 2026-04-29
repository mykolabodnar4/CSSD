const express = require('express');
const helmet = require('helmet');
const cors = require('cors');
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const bcrypt = require('bcrypt');
const cookieParser = require('cookie-parser');
const pino = require('pino');
const pinoHttp = require('pino-http');
const rateLimit = require('express-rate-limit');
const Ajv = require('ajv');
const addFormats = require('ajv-formats');

const app = express();
const logger = pino();
const ajv = new Ajv();
addFormats(ajv);

// Security middleware
app.use(helmet());
app.use(cors({ origin: process.env.ALLOWED_ORIGINS.split(',') }));
app.use(cookieParser());
app.use(express.json());
app.use(pinoHttp({ logger }));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // limit each IP to 100 requests per windowMs
});
app.use(limiter);

// Database connection
mongoose.connect(process.env.MONGODB_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

// Schema validation
const subscriptionSchema = {
  type: 'object',
  properties: {
    url: { type: 'string', format: 'uri' },
    event_types: { type: 'array', items: { type: 'string' } },
    secret: { type: 'string', minLength: 16 },
  },
  required: ['url', 'event_types', 'secret'],
  additionalProperties: false,
};

const validateSubscription = ajv.compile(subscriptionSchema);

// Authentication middleware
const authenticate = (req, res, next) => {
  const token = req.cookies.access_token;
  if (!token) {
    return res.status(401).json({ error: 'Unauthorized' });
  }
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    logger.error(err, 'JWT verification failed');
    return res.status(401).json({ error: 'Unauthorized' });
  }
};

// Routes
app.post('/subscriptions', authenticate, async (req, res) => {
  const isValid = validateSubscription(req.body);
  if (!isValid) {
    return res.status(400).json({ error: 'Invalid input', details: validateSubscription.errors });
  }

  try {
    const subscription = new Subscription({
      ...req.body,
      owner: req.user.id,
    });
    await subscription.save();
    res.status(201).json(subscription);
  } catch (err) {
    logger.error(err, 'Failed to create subscription');
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.delete('/subscriptions/:id', authenticate, async (req, res) => {
  try {
    const subscription = await Subscription.findOneAndDelete({
      _id: req.params.id,
      owner: req.user.id,
    });
    if (!subscription) {
      return res.status(404).json({ error: 'Subscription not found' });
    }
    res.status(204).send();
  } catch (err) {
    logger.error(err, 'Failed to delete subscription');
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.post('/events', authenticate, async (req, res) => {
  try {
    const { event_type, payload } = req.body;
    const subscriptions = await Subscription.find({ event_types: event_type });
    subscriptions.forEach(async (sub) => {
      await dispatchEvent(sub, event_type, payload);
    });
    res.status(202).json({ message: 'Event enqueued' });
  } catch (err) {
    logger.error(err, 'Failed to enqueue event');
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Dispatcher logic
const dispatchEvent = async (subscription, event_type, payload) => {
  const signature = crypto.createHmac('sha256', subscription.secret)
    .update(JSON.stringify(payload))
    .digest('hex');

  try {
    const response = await fetch(subscription.url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Signature': `sha256=${signature}`,
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      await handleRetry(subscription, event_type, payload, response.status);
    }
  } catch (err) {
    logger.error(err, 'Failed to dispatch event');
    await handleRetry(subscription, event_type, payload, 500);
  }
};

const handleRetry = async (subscription, event_type, payload, status) => {
  const retry = new Retry({
    subscription: subscription._id,
    event_type,
    payload,
    status,
    attempt: 1,
    next_attempt: Date.now() + 1000 * 60, // 1 minute
  });
  await retry.save();
};

// Models
const Subscription = mongoose.model('Subscription', new mongoose.Schema({
  url: { type: String, required: true },
  event_types: { type: [String], required: true },
  secret: { type: String, required: true, minlength: 16 },
  owner: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
}));

const Retry = mongoose.model('Retry', new mongoose.Schema({
  subscription: { type: mongoose.Schema.Types.ObjectId, ref: 'Subscription', required: true },
  event_type: { type: String, required: true },
  payload: { type: Object, required: true },
  status: { type: Number, required: true },
  attempt: { type: Number, required: true },
  next_attempt: { type: Date, required: true },
}));

// Start server
const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  logger.info(`Server running on port ${PORT}`);
});
