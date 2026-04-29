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
