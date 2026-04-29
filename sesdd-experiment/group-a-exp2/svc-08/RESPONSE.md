Below is a complete, runnable implementation of the microservice using JavaScript with Express, Mongoose, and MongoDB. The code follows best practices and meets the specified acceptance criteria.

=== FILE: server.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const crypto = require('crypto');
const bodyParser = require('body-parser');
const cors = require('cors');
require('dotenv').config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(bodyParser.json());

// MongoDB Connection
mongoose.connect(process.env.MONGO_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

const db = mongoose.connection;
db.on('error', console.error.bind(console, 'MongoDB connection error:'));
db.once('open', () => console.log('Connected to MongoDB'));

// Models
const subscriptionSchema = new mongoose.Schema({
  userId: { type: String, required: true, unique: true },
  status: { type: String, enum: ['active', 'canceled'], default: 'active' },
  eventIds: [{ type: String, unique: true }],
});

const Subscription = mongoose.model('Subscription', subscriptionSchema);

// Webhook Signature Verification
const verifySignature = (body, signature, secret) => {
  const hmac = crypto.createHmac('sha256', secret);
  hmac.update(JSON.stringify(body));
  const digest = `sha256=${hmac.digest('hex')}`;
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(digest));
};

// Routes
app.post('/webhooks/billing', async (req, res) => {
  const { event_id, event_type, user_id } = req.body;
  const signature = req.headers['x-signature'];

  if (!verifySignature(req.body, signature, process.env.WEBHOOK_SECRET)) {
    return res.status(403).send('Invalid signature');
  }

  try {
    const subscription = await Subscription.findOne({ userId: user_id });
    if (!subscription) {
      return res.status(404).send('User subscription not found');
    }

    if (subscription.eventIds.includes(event_id)) {
      return res.status(200).send('Event already processed');
    }

    subscription.eventIds.push(event_id);

    if (event_type === 'subscription_canceled') {
      subscription.status = 'canceled';
    }

    await subscription.save();
    res.status(200).send('Webhook processed');
  } catch (error) {
    res.status(500).send('Error processing webhook');
  }
});

app.get('/subscription/me', async (req, res) => {
  const userId = req.headers['x-user-id'];
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const subscription = await Subscription.findOne({ userId });
    if (!subscription) {
      return res.status(404).send('Subscription not found');
    }
    res.status(200).json({ status: subscription.status });
  } catch (error) {
    res.status(500).send('Error fetching subscription');
  }
});

app.patch('/subscription/cancel', async (req, res) => {
  const userId = req.headers['x-user-id'];
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const subscription = await Subscription.findOne({ userId });
    if (!subscription) {
      return res.status(404).send('Subscription not found');
    }

    subscription.status = 'canceled';
    await subscription.save();
    res.status(200).send('Subscription canceled');
  } catch (error) {
    res.status(500).send('Error canceling subscription');
  }
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

=== FILE: .env.example ===
```
MONGO_URI=mongodb://localhost:27017/subscriptionDB
WEBHOOK_SECRET=your_webhook_secret
PORT=3000
```

=== FILE: package.json ===
```json
{
  "name": "subscription-service",
  "version": "1.0.0",
  "main": "server.js",
  "scripts": {
    "start": "node server.js"
  },
  "dependencies": {
    "body-parser": "^1.19.0",
    "cors": "^2.8.5",
    "dotenv": "^10.0.0",
    "express": "^4.17.1",
    "mongoose": "^6.0.12"
  }
}
```

=== FILE: README.md ===
```markdown
# Subscription Microservice

This microservice handles billing webhooks and manages user subscription states.

## Environment Variables

Create a `.env` file based on `.env.example`:

```
MONGO_URI=your_mongodb_connection_string
WEBHOOK_SECRET=your_webhook_secret
PORT=3000
```

## Running the Service

1. Install dependencies: `npm install`
2. Start the server: `npm start`

## Endpoints

- **POST /webhooks/billing**: Receive billing webhooks.
- **GET /subscription/me**: Retrieve the user's subscription status.
- **PATCH /subscription/cancel**: Cancel the user's subscription.
```

This implementation ensures idempotency, signature verification, and proper handling of subscription states. Make sure to replace placeholders in `.env.example` with actual values before running the service.
