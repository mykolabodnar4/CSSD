// Mock authentication middleware for demonstration purposes
// Replace with actual authentication middleware (e.g., JWT, OAuth)
module.exports = (req, res, next) => {
  req.user = { id: 'user123', role: 'user' }; // Mock user object
  next();
};
