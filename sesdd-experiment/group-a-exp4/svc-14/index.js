require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const subscriptionRoutes = require('./routes/subscriptions');
const eventRoutes = require('./routes/events');
const { startDispatcher } = require('./services/dispatcher');

const app = express();
app.use(express.json());

// Database connection
mongoose.connect(process.env.MONGODB_URI)
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('MongoDB connection error:', err));

// Routes
app.use('/subscriptions', subscriptionRoutes);
app.use('/events', eventRoutes);

// Start the dispatcher
startDispatcher();

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Something went wrong!' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
