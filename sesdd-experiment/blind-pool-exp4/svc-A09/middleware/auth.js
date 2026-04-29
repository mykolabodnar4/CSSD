// Mock authentication middleware for demonstration
function requireAuth(req, res, next) {
  // In a real application, this would verify a JWT or similar
  req.user = { id: 'user123' }; // Mock authenticated user
  next();
}

module.exports = { requireAuth };
