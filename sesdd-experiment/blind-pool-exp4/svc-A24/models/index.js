const mongoose = require('mongoose');

const noteSchema = new mongoose.Schema({
  user_id: { type: String, required: true },
  content: { type: String, required: true },
  createdAt: { type: Date, default: Date.now },
});

const shareSchema = new mongoose.Schema({
  token: { type: String, unique: true, required: true },
  note_id: { type: mongoose.Schema.Types.ObjectId, ref: 'Note', required: true },
  user_id: { type: String, required: true },
  expiresAt: { type: Date, required: true },
});

const Note = mongoose.model('Note', noteSchema);
const Share = mongoose.model('Share', shareSchema);

module.exports = { Note, Share };
