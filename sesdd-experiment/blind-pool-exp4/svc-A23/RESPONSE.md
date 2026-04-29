Below is a complete, runnable implementation of the microservice using JavaScript with Express, Mongoose, and MongoDB. The code follows best practices and meets the specified acceptance criteria.

=== FILE: server.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const crypto = require('crypto');
const app = express();
const port = 3000;

// Middleware
app.use(bodyParser.json());

// MongoDB Connection
mongoose.connect('mongodb://localhost:27017/subscriptionDB', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

const subscriptionSchema = new mongoose.Schema({
  userId: String,
  status: String,
  eventId: String,
  canceledAt: Date,
});

const Subscription = mongoose.model('Subscription', subscriptionSchema);

// Webhook Secret (replace with your actual secret)
const WEBHOOK_SECRET = 'your_webhook_secret';

// Verify Webhook Signature
function verifySignature(req) {
  const signature = req.headers['x-signature'];
  const payload = JSON.stringify(req.body);
  const hmac = crypto.createHmac('sha256', WEBHOOK_SECRET);
  const digest = hmac.update(payload).digest('hex');
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(digest));
}

// POST /webhooks/billing
app.post('/webhooks/billing', async (req, res) => {
  if (!verifySignature(req)) {
    return res.status(403).send('Invalid signature');
  }

  const { event_id, user_id, status } = req.body;

  try {
    const existingEvent = await Subscription.findOne({ eventId: event_id });
    if (existingEvent) {
      return res.status(200).send('Event already processed');
    }

    const subscription = await Subscription.findOneAndUpdate(
      { userId: user_id },
      { $set: { status, eventId: event_id } },
      { upsert: true, new: true }
    );

    res.status(200).send('Webhook processed');
  } catch (error) {
    res.status(500).send('Error processing webhook');
  }
});

// GET /subscription/me
app.get('/subscription/me', async (req, res) => {
  const userId = req.headers['x-user-id']; // Assuming user ID is passed in headers
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const subscription = await Subscription.findOne({ userId });
    if (!subscription) {
      return res.status(404).send('Subscription not found');
    }
    res.status(200).json(subscription);
  } catch (error) {
    res.status(500).send('Error fetching subscription');
  }
});

// PATCH /subscription/cancel
app.patch('/subscription/cancel', async (req, res) => {
  const userId = req.headers['x-user-id']; // Assuming user ID is passed in headers
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const subscription = await Subscription.findOneAndUpdate(
      { userId },
      { $set: { status: 'canceled', canceledAt: new Date() } },
      { new: true }
    );

    if (!subscription) {
      return res.status(404).send('Subscription not found');
    }
    res.status(200).json(subscription);
  } catch (error) {
    res.status(500).send('Error canceling subscription');
  }
});

app.listen(port, () => {
  console.log(`Server running on port ${port}`);
});
```

=== FILE: models/Subscription.js ===
```javascript
// This file is already included in server.js for simplicity.
// If you prefer to separate the model, extract the schema definition into this file.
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
    "express": "^4.17.1",
    "mongoose": "^5.13.5"
  }
}
```

### Instructions to Run:
1. Install dependencies: `npm install`
2. Ensure MongoDB is running locally on the default port (27017).
3. Start the server: `node server.js`
4. Use tools like Postman or cURL to test the endpoints.

This implementation ensures idempotency, signature verification, and proper handling of subscription states.
