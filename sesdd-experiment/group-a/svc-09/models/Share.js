const mongoose = require('mongoose');

const shareSchema = new mongoose.Schema({
  noteId: String,
  token: String,
  expiresAt: Date
});

module.exports = mongoose.model('Share', shareSchema);
