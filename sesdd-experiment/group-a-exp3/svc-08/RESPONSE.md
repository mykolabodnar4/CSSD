Below is a complete, runnable implementation of the microservice using JavaScript with Express, Mongoose, and MongoDB. The code follows best practices and meets the specified acceptance criteria.

=== FILE: server.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const crypto = require('crypto');
const bodyParser = require('body-parser');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 3000;
const MONGO_URI = process.env.MONGO_URI || 'mongodb://localhost:27017/subscription-service';
const WEBHOOK_SECRET = process.env.WEBHOOK_SECRET || 'your-secret-key';

mongoose.connect(MONGO_URI, { useNewUrlParser: true, useUnifiedTopology: true })
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('Could not connect to MongoDB', err));

app.use(cors());
app.use(bodyParser.json());

const userSchema = new mongoose.Schema({
  userId: { type: String, unique: true },
  subscription: {
    status: { type: String, enum: ['active', 'canceled'], default: 'active' },
    eventIds: [{ type: String, unique: true }]
  }
});

const User = mongoose.model('User', userSchema);

// Verify webhook signature
function verifySignature(body, signature) {
  const hmac = crypto.createHmac('sha256', WEBHOOK_SECRET);
  const digest = hmac.update(JSON.stringify(body)).digest('hex');
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(digest));
}

// POST /webhooks/billing
app.post('/webhooks/billing', async (req, res) => {
  const { event_id, user_id, event_type } = req.body;
  const signature = req.headers['x-signature'];

  if (!verifySignature(req.body, signature)) {
    return res.status(403).send('Invalid signature');
  }

  try {
    const user = await User.findOne({ userId: user_id });
    if (!user) {
      return res.status(404).send('User not found');
    }

    if (user.subscription.eventIds.includes(event_id)) {
      return res.status(200).send('Event already processed');
    }

    user.subscription.eventIds.push(event_id);

    if (event_type === 'subscription_canceled') {
      user.subscription.status = 'canceled';
    }

    await user.save();
    res.status(200).send('Webhook processed');
  } catch (error) {
    console.error('Error processing webhook:', error);
    res.status(500).send('Internal server error');
  }
});

// GET /subscription/me
app.get('/subscription/me', async (req, res) => {
  const userId = req.headers['x-user-id'];
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const user = await User.findOne({ userId });
    if (!user) {
      return res.status(404).send('User not found');
    }
    res.status(200).json({ subscription: user.subscription });
  } catch (error) {
    console.error('Error fetching subscription:', error);
    res.status(500).send('Internal server error');
  }
});

// PATCH /subscription/cancel
app.patch('/subscription/cancel', async (req, res) => {
  const userId = req.headers['x-user-id'];
  if (!userId) {
    return res.status(401).send('Unauthorized');
  }

  try {
    const user = await User.findOne({ userId });
    if (!user) {
      return res.status(404).send('User not found');
    }

    user.subscription.status = 'canceled';
    await user.save();
    res.status(200).json({ subscription: user.subscription });
  } catch (error) {
    console.error('Error canceling subscription:', error);
    res.status(500).send('Internal server error');
  }
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

=== FILE: models/User.js ===
```javascript
// This file is already included in server.js for simplicity.
// If you prefer to separate the model, you can extract the schema and model definition into this file.
```

=== FILE: .env.example ===
```
MONGO_URI=mongodb://localhost:27017/subscription-service
WEBHOOK_SECRET=your-secret-key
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
    "crypto": "^1.0.1",
    "express": "^4.17.1",
    "mongoose": "^6.0.0"
  }
}
```

### Instructions:
1. Install dependencies: `npm install`
2. Create a `.env` file based on `.env.example`.
3. Start the server: `node server.js`

This implementation ensures idempotency, signature verification, and proper handling of subscription states.
