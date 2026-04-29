const mongoose = require('mongoose');

const apiKeySchema = new mongoose.Schema({
  userId: String,
  keyHash: String,
  scope: String,
  createdAt: { type: Date, default: Date.now },
});

module.exports = mongoose.model('ApiKey', apiKeySchema);
