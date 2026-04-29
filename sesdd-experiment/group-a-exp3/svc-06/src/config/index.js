require('dotenv').config();

module.exports = {
  mongoUri: process.env.MONGO_URI || 'mongodb://localhost:27017/orders',
  jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
  corsOptions: {
    origin: process.env.CORS_ORIGIN || '*',
    optionsSuccessStatus: 200
  },
  adminRole: 'admin',
  customerRole: 'customer'
};
