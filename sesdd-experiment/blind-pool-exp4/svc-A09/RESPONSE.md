Below is the complete implementation of the microservice using JavaScript with Express, Mongoose, and MongoDB. The code is organized into multiple files, each with its specific functionality.

=== FILE: server.js ===
```javascript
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
```

=== FILE: models/index.js ===
```javascript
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
```

=== FILE: utils/token.js ===
```javascript
const crypto = require('crypto');

function createToken() {
  return crypto.randomBytes(16).toString('hex'); // 128-bit entropy
}

function validateToken(token) {
  return /^[0-9a-f]{32}$/.test(token); // Ensure token is a valid 32-character hex string
}

module.exports = { createToken, validateToken };
```

=== FILE: middleware/auth.js ===
```javascript
// Mock authentication middleware for demonstration
function requireAuth(req, res, next) {
  // In a real application, this would verify a JWT or similar
  req.user = { id: 'user123' }; // Mock authenticated user
  next();
}

module.exports = { requireAuth };
```

=== FILE: package.json ===
```json
{
  "name": "note-sharing-service",
  "version": "1.0.0",
  "scripts": {
    "start": "node server.js"
  },
  "dependencies": {
    "body-parser": "^1.19.0",
    "express": "^4.17.1",
    "mongoose": "^5.12.14"
  }
}
```

This implementation includes:
- **server.js**: Main application file with routes and middleware
- **models/index.js**: Mongoose schemas for Notes and Shares
- **utils/token.js**: Token generation and validation utilities
- **middleware/auth.js**: Mock authentication middleware
- **package.json**: Project dependencies and scripts

The service uses 128-bit entropy tokens, enforces TTL constraints, and includes basic input validation. Authentication is mocked for demonstration purposes and should be replaced with a proper auth mechanism in production.
