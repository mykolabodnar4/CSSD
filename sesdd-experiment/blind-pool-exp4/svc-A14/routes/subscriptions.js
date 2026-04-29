const express = require('express');
const router = express.Router();
const Subscription = require('../models/Subscription');
const { v4: uuidv4 } = require('uuid');

// Create a new subscription
router.post('/', async (req, res) => {
  try {
    const { url, event_types, secret } = req.body;

    if (!url || !event_types || !secret) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const subscription = new Subscription({
      url,
      eventTypes: event_types,
      secret,
      owner: uuidv4() // In a real app, this would come from authentication
    });

    await subscription.save();
    res.status(201).json(subscription);
  } catch (error) {
    if (error.name === 'ValidationError') {
      return res.status(400).json({ error: error.message });
    }
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Delete a subscription
router.delete('/:id', async (req, res) => {
  try {
    const subscription = await Subscription.findById(req.params.id);
    if (!subscription) {
      return res.status(404).json({ error: 'Subscription not found' });
    }

    // In a real app, we would verify the owner here
    await Subscription.findByIdAndDelete(req.params.id);
    res.status(204).send();
  } catch (error) {
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
