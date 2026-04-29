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
