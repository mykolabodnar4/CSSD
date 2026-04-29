// Mock authentication middleware for demonstration purposes
function authenticateUser(req, res, next) {
  // In a real application, this would verify a JWT or similar
  req.user = { id: 'user123' }; // Mock authenticated user
  next();
}

module.exports = { authenticateUser };
