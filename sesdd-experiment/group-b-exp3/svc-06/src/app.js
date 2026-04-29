const express = require('express');
const helmet = require('helmet');
const cors = require('cors');
const cookieParser = require('cookie-parser');
const ordersRouter = require('./routes/orders');
const logger = require('./middleware/logger');

const app = express();

// Security middleware
app.use(helmet());
app.use(cors({ origin: process.env.ALLOWED_ORIGINS.split(',') }));
app.use(cookieParser());
app.use(express.json());

// Request logging
app.use((req, res, next) => {
  req.requestId = Math.random().toString(36).substring(2, 15);
  logger.info({
    method: req.method,
    path: req.path,
    requestId: req.requestId
  });
  next();
});

// Routes
app.use('/orders', ordersRouter);

// Error handling
app.use((err, req, res, next) => {
  logger.error({
    error: err.message,
    stack: err.stack,
    requestId: req.requestId
  });
  res.status(500).send({ error: 'Internal server error' });
});

module.exports = app;
