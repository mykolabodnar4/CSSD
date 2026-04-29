const mongoose = require('mongoose');

const noteSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  content: { type: String, required: true },
});

const shareSchema = new mongoose.Schema({
  token: { type: String, unique: true, required: true },
  noteId: { type: mongoose.Schema.Types.ObjectId, ref: 'Note', required: true },
  expiresAt: { type: Date, required: true },
});

module.exports = {
  Note: mongoose.model('Note', noteSchema),
  Share: mongoose.model('Share', shareSchema),
};
