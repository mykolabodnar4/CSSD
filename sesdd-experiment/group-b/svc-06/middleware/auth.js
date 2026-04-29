const jwt = require('jsonwebtoken@9.0.2');
const mongoose = require('mongoose@8.9.1');
const pino = require('pino@9.5.0');
const User = require('../models/user');

const logger = pino({ level: process.env.LOG_LEVEL || 'info' });

const verifyToken = async (req, res, next) => {
  try {
    const token = req.cookies.auth_token;
    if (!token) {
      return res.status(401).json({ error: 'Authentication required' });
    }

    const decoded = jwt.verify(token, process.env.JWT_SECRET, { maxAge: '8h' });
    const user = await User.findById(decoded.userId);
    if (!user || user.tokenVersion !== decoded.tokenVersion) {
      return res.status(401).json({ error: 'Invalid token' });
    }

    req.user = { id: user._id, role: user.role };
    next();
  } catch (err) {
    logger.error({ err: err.message, requestId: req.id }, 'Token verification failed');
    res.status(401).json({ error: 'Invalid token' });
  }
};

const isAdmin = (req, res, next) => {
  if (req.user.role !== 'admin') {
    return res.status(403).json({ error: 'Admin access required' });
  }
  next();
};

module.exports = { verifyToken, isAdmin };
