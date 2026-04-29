const express = require('express');
const router = express.Router();
const ApiKey = require('../models/ApiKey');
const argon2 = require('argon2');
const { v4: uuidv4 } = require('uuid');
const jwt = require('jsonwebtoken');
const asyncHandler = require('express-async-handler');

// Issue a new API key
router.post('/', asyncHandler(async (req, res) => {
  const { scopes = ['read'], expiresAt } = req.body;

  // Generate a random key
  const key = uuidv4();

  // Hash the key
  const keyHash = await argon2.hash(key, {
    type: argon2.argon2id,
    memoryCost: 19456,
    timeCost: 2,
    parallelism: 1
  });

  // Create the API key record
  const apiKey = new ApiKey({
    userId: req.user.id,
    keyHash,
    scopes,
    expiresAt: expiresAt ? new Date(expiresAt) : null
  });

  await apiKey.save();

  // Return the key only once (plaintext)
  res.status(201).json({
    keyId: apiKey.keyId,
    key, // Return plaintext key only once
    scopes: apiKey.scopes,
    expiresAt: apiKey.expiresAt
  });
}));

// List user's API keys (without plaintext)
router.get('/', asyncHandler(async (req, res) => {
  const apiKeys = await ApiKey.find({ userId: req.user.id, isActive: true })
    .select('-keyHash -__v');

  res.json(apiKeys);
}));

// Revoke an API key
router.delete('/:id', asyncHandler(async (req, res) => {
  const apiKey = await ApiKey.findOneAndUpdate(
    { keyId: req.params.id, userId: req.user.id },
    { isActive: false },
    { new: true }
  );

  if (!apiKey) {
    return res.status(404).json({ error: 'API key not found' });
  }

  res.json({ message: 'API key revoked successfully' });
}));

// Middleware to verify API key scope
router.use('/verify', asyncHandler(async (req, res, next) => {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return res.status(401).json({ error: 'Authentication required' });
  }

  const token = authHeader.split(' ')[1];
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    if (decoded.type !== 'api-key') {
      return res.status(401).json({ error: 'Invalid token type' });
    }

    const apiKey = await ApiKey.findOne({ keyId: decoded.keyId, isActive: true });
    if (!apiKey) {
      return res.status(401).json({ error: 'Invalid or revoked API key' });
    }

    req.apiKey = apiKey;
    next();
  } catch (error) {
    res.status(401).json({ error: 'Authentication failed' });
  }
}));

// Verify API key scope
router.get('/verify', asyncHandler(async (req, res) => {
  res.json({
    keyId: req.apiKey.keyId,
    scopes: req.apiKey.scopes,
    isActive: req.apiKey.isActive
  });
}));

module.exports = router;
