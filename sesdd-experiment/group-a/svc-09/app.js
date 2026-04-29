const express = require('express');
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const crypto = require('crypto');
const app = express();
const port = 3000;

mongoose.connect('mongodb://localhost:27017/note-sharing', { useNewUrlParser: true, useUnifiedTopology: true });

const noteSchema = new mongoose.Schema({
  title: String,
  content: String
});

const shareSchema = new mongoose.Schema({
  noteId: String,
  token: String,
  expiresAt: Date
});

const Note = mongoose.model('Note', noteSchema);
const Share = mongoose.model('Share', shareSchema);

app.use(express.json());

app.post('/shares', authenticate, async (req, res) => {
  const { noteId, ttlHours } = req.body;
  const note = await Note.findById(noteId);
  if (!note) {
    return res.status(404).send({ error: 'Note not found' });
  }

  const token = crypto.randomBytes(16).toString('hex');
  const expiresAt = new Date(Date.now() + ttlHours * 60 * 60 * 1000);
  const share = new Share({ noteId, token, expiresAt });
  await share.save();

  res.send({ token });
});

app.get('/shares/:token', async (req, res) => {
  const token = req.params.token;
  const share = await Share.findOne({ token });
  if (!share) {
    return res.status(404).send({ error: 'Share not found' });
  }

  if (share.expiresAt < new Date()) {
    await share.remove();
    return res.status(410).send({ error: 'Share has expired' });
  }

  const note = await Note.findById(share.noteId);
  res.send({ note });
});

app.delete('/shares/:id', authenticate, async (req, res) => {
  const id = req.params.id;
  const share = await Share.findByIdAndRemove(id);
  if (!share) {
    return res.status(404).send({ error: 'Share not found' });
  }

  res.send({ message: 'Share revoked' });
});

function authenticate(req, res, next) {
  // Implement authentication logic here
  // For demonstration purposes, assume authentication is successful
  next();
}

app.listen(port, () => {
  console.log(`Server listening on port ${port}`);
});
