const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const { createToken, validateToken } = require('./utils/token');
const { Note, Share } = require('./models');
const { authenticateUser } = require('./middleware/auth');

const app = express();
const PORT = process.env.PORT || 3000;

mongoose.connect('mongodb://localhost:27017/share-notes', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

app.use(bodyParser.json());

// Create a share link
app.post('/shares', authenticateUser, async (req, res) => {
  const { note_id, ttl_hours = 168 } = req.body;
  const user_id = req.user.id;

  if (ttl_hours < 1 || ttl_hours > 168) {
    return res.status(400).json({ error: 'TTL must be between 1 and 168 hours' });
  }

  const note = await Note.findOne({ _id: note_id, user_id });
  if (!note) {
    return res.status(404).json({ error: 'Note not found or unauthorized' });
  }

  const token = createToken();
  const expiresAt = new Date(Date.now() + ttl_hours * 60 * 60 * 1000);

  const share = new Share({
    token,
    note_id,
    user_id,
    expiresAt,
  });

  await share.save();
  res.json({ token });
});

// Get a note by share token
app.get('/shares/:token', async (req, res) => {
  const { token } = req.params;
  const share = await Share.findOne({ token }).populate('note_id');

  if (!share || share.expiresAt < new Date()) {
    return res.status(404).json({ error: 'Share link not found or expired' });
  }

  res.json({ note: share.note_id });
});

// Revoke a share link
app.delete('/shares/:id', authenticateUser, async (req, res) => {
  const { id } = req.params;
  const user_id = req.user.id;

  const share = await Share.findOne({ _id: id, user_id });
  if (!share) {
    return res.status(404).json({ error: 'Share link not found or unauthorized' });
  }

  await share.remove();
  res.status(204).send();
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
