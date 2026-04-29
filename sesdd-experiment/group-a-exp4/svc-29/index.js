require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const winston = require('winston');
const subscriptionRoutes = require('./routes/subscriptions');
const eventRoutes = require('./routes/events');
const { processQueue } = require('./services/dispatcher');

const app = express();
const PORT = process.env.PORT || 3000;

// Configure Winston logger
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
    new winston.transports.File({ filename: 'logs/error.log', level: 'error' }),
    new winston.transports.File({ filename: 'logs/combined.log' })
  ]
});

// Middleware
app.use(express.json());

// Routes
app.use('/subscriptions', subscriptionRoutes);
app.use('/events', eventRoutes);

// Connect to MongoDB
mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/webhook_service')
  .then(() => {
    logger.info('Connected to MongoDB');
    // Start the dispatcher queue processor
    processQueue();
    // Start the server
    app.listen(PORT, () => {
      logger.info(`Server running on port ${PORT}`);
    });
  })
  .catch(err => {
    logger.error('MongoDB connection error:', err);
    process.exit(1);
  });

module.exports = app;
