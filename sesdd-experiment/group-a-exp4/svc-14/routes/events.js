const express = require('express');
const router = express.Router();
const { v4: uuidv4 } = require('uuid');
const DeliveryAttempt = require('../models/DeliveryAttempt');
const Subscription = require('../models/Subscription');

// Create a new event
router.post('/', async (req, res) => {
  try {
    const { event_type, payload } = req.body;

    if (!event_type || !payload) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const eventId = uuidv4();

    // Find all subscriptions that match this event type
    const subscriptions = await Subscription.find({ eventTypes: event_type });

    // Create delivery attempts for each subscription
    const deliveryAttempts = subscriptions.map(subscription => ({
      eventId,
      subscriptionId: subscription._id,
      status: 'pending',
      attemptNumber: 0,
      nextAttemptAt: new Date()
    }));

    await DeliveryAttempt.insertMany(deliveryAttempts);

    res.status(202).json({
      message: 'Event enqueued for delivery',
      eventId,
      deliveryCount: deliveryAttempts.length
    });
  } catch (error) {
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
