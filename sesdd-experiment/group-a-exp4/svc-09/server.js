const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const { createToken, validateToken } = require('./utils/token');
const { Note, Share } = require('./models');
const { requireAuth } = require('./middleware/auth');

const app = express();
const PORT = process.env.PORT || 3000;

mongoose.connect('mongodb://localhost:27017/notesdb', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

app.use(bodyParser.json());

// Create a share link
app.post('/shares', requireAuth, async (req, res) => {
  const { note_id, ttl_hours = 168 } = req.body;
  if (!note_id || ttl_hours < 1 || ttl_hours > 168) {
    return res.status(400).json({ error: 'Invalid input' });
  }

  const note = await Note.findById(note_id);
  if (!note || note.userId.toString() !== req.user.id) {
    return res.status(404).json({ error: 'Note not found' });
  }

  const token = createToken();
  const expiresAt = new Date(Date.now() + ttl_hours * 60 * 60 * 1000);
  const share = new Share({ token, noteId: note_id, expiresAt });
  await share.save();

  res.json({ token });
});

// Retrieve a note via share link
app.get('/shares/:token', async (req, res) => {
  const { token } = req.params;
  const share = await Share.findOne({ token }).populate('noteId');

  if (!share || share.expiresAt < new Date()) {
    return res.status(404).json({ error: 'Share link expired or not found' });
  }

  res.json({ note: share.noteId });
});

// Revoke a share link
app.delete('/shares/:id', requireAuth, async (req, res) => {
  const share = await Share.findById(req.params.id);
  if (!share || share.noteId.userId.toString() !== req.user.id) {
    return res.status(404).json({ error: 'Share not found' });
  }

  await share.remove();
  res.status(204).send();
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
