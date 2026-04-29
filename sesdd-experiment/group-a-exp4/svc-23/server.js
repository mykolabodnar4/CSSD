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
