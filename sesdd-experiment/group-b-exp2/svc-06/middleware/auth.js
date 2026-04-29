const jwt = require('jsonwebtoken');
const logger = require('../utils/logger');

const authMiddleware = (req, res, next) => {
  const token = req.cookies.token;

  if (!token) {
    logger.warn('Unauthorized access attempt', { requestId: req.requestId });
    return res.status(401).json({ error: 'Unauthorized' });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    logger.warn('Invalid token', { requestId: req.requestId });
    res.status(401).json({ error: 'Unauthorized' });
  }
};

module.exports = { authMiddleware };
