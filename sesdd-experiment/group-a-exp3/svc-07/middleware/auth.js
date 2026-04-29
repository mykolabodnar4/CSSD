// Mock authentication middleware for demonstration purposes
// Replace with your actual authentication logic
module.exports = {
  authMiddleware: (req, res, next) => {
    req.user = { id: 'user123', role: 'user' }; // Mock user object
    next();
  },
};
