const jwt = require('jsonwebtoken');
const ApiKey = require('../models/ApiKey');

const authenticate = async (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({ error: 'Authentication required' });
    }

    const token = authHeader.split(' ')[1];
    const decoded = jwt.verify(token, process.env.JWT_SECRET);

    // Check if the token is an API key
    if (decoded.type === 'api-key') {
      const apiKey = await ApiKey.findOne({ keyHash: decoded.keyHash });
      if (!apiKey || !apiKey.isActive) {
        return res.status(401).json({ error: 'Invalid or revoked API key' });
      }
      req.user = { id: apiKey.userId, scopes: apiKey.scopes };
    } else {
      // Regular JWT authentication
      req.user = decoded;
    }

    next();
  } catch (error) {
    res.status(401).json({ error: 'Authentication failed' });
  }
};

const checkScope = (requiredScope) => {
  return (req, res, next) => {
    if (!req.user.scopes || !req.user.scopes.includes(requiredScope)) {
      return res.status(403).json({ error: 'Insufficient permissions' });
    }
    next();
  };
};

module.exports = { authenticate, checkScope };
