const jwt = require('jsonwebtoken');

const authenticate = (req, res, next) => {
  const token = req.headers.authorization?.split(' ')[1];
  if (!token) return res.status(401).send('Token required');

  try {
    const decoded = jwt.verify(token, 'secretKey');
    req.user = decoded;
    next();
  } catch (err) {
    res.status(401).send('Invalid token');
  }
};

const authorize = (scope) => (req, res, next) => {
  if (!req.user.scopes.includes(scope)) {
    return res.status(403).send('Insufficient scope');
  }
  next();
};

module.exports = { authenticate, authorize };
