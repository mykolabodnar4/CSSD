const express = require('express@4.21.2');
const helmet = require('helmet@8.0.0');
const cors = require('cors@2.8.5');
const rateLimit = require('express-rate-limit@7.4.1');
const cookieParser = require('cookie-parser@1.4.7');
const pino = require('pino@9.5.0');
const pinoHttp = require('pino-http@10.3.0');
const mongoose = require('mongoose@8.9.1');
const dotenv = require('dotenv');
const authMiddleware = require('./middleware/auth');
const orderRoutes = require('./routes/orders');

dotenv.config();

const app = express();
const logger = pino({ level: process.env.LOG_LEVEL || 'info' });

// Middleware
app.use(pinoHttp({ logger }));
app.use(express.json());
app.use(cookieParser());
app.use(cors({ origin: process.env.CLIENT_URL || 'http://localhost:3000', credentials: true }));
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      scriptSrc: ["'self'"],
    },
  },
  referrerPolicy: { policy: 'no-referrer' },
}));
app.use(rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // limit each IP to 100 requests per windowMs
}));

// MongoDB Connection
mongoose.connect(process.env.MONGO_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
})
.then(() => logger.info('Connected to MongoDB'))
.catch(err => logger.error('MongoDB connection error', { error: err.message }));

// Routes
app.use('/orders', authMiddleware.verifyToken, orderRoutes);

// Error Handling Middleware
app.use((err, req, res, next) => {
  logger.error({ err: err.message, requestId: req.id }, 'Server error');
  res.status(500).json({ error: 'Internal server error' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  logger.info(`Server running on port ${PORT}`);
});

module.exports = app;
