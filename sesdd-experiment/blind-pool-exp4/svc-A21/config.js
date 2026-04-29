module.exports = {
  mongoUri: process.env.MONGO_URI || 'mongodb://localhost:27017/orders',
  jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
  corsOrigins: process.env.CORS_ORIGINS || ['http://localhost:3000'],
  adminRole: 'admin',
  customerRole: 'customer'
};
