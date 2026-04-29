const mongoose = require('mongoose');
const { v4: uuidv4 } = require('uuid');

const apiKeySchema = new mongoose.Schema({
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    required: true,
    ref: 'User'
  },
  keyId: {
    type: String,
    default: uuidv4,
    unique: true
  },
  keyHash: {
    type: String,
    required: true
  },
  scopes: {
    type: [String],
    required: true,
    default: ['read']
  },
  isActive: {
    type: Boolean,
    default: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  },
  expiresAt: {
    type: Date,
    required: false
  }
});

module.exports = mongoose.model('ApiKey', apiKeySchema);
