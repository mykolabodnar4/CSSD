const mongoose = require('mongoose');

const shareSchema = new mongoose.Schema({
  noteId: { type: mongoose.Schema.Types.ObjectId, ref: 'Note' },
  token: { type: String, unique: true },
  expiresAt: Date,
});

module.exports = mongoose.model('Share', shareSchema);
