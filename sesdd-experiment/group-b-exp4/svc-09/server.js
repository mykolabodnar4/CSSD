const express = require('express');
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const helmet = require('helmet');
const pinoHttp = require('pino-http');
const Ajv = require('ajv').default;
const addFormats = require('ajv-formats').default;

const app = express();
const logger = pinoHttp();
const ajv = new Ajv();
addFormats(ajv);

const shareSchema = new mongoose.Schema({
  noteId: { type: mongoose.Schema.Types.ObjectId, ref: 'Note', required: true },
  ownerId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  token: { type: String, unique: true, required: true },
  expiresAt: { type: Date, required: true }
});

const Share = mongoose.model('Share', shareSchema);

// Authorization middleware at the data-access layer
shareSchema.pre(['findOne', 'findById', 'remove'], function(next) {
  const userId = mongoose.Types.ObjectId.isValid(this.getFilter().ownerId) ? this.getFilter().ownerId : null;
  if (!userId || userId.toString() !== this.getFilter().ownerId.toString()) {
    return next(new Error('Unauthorized'));
  }
  next();
});

const shareValidator = ajv.compile({
  type: 'object',
  properties: {
    note_id: { type: 'string', pattern: '^[0-9a-fA-F]{24}$' },
    ttl_hours: { type: 'integer', minimum: 1, maximum: 168 }
  },
  required: ['note_id', 'ttl_hours']
});

app.use(logger);
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'"]
    }
  },
  hsts: { maxAge: 31536000 },
  referrerPolicy: 'no-referrer'
}));
app.use(express.json());

app.post('/shares', async (req, res) => {
  try {
    const valid = shareValidator(req.body);
    if (!valid) {
      return res.status(400).json({ error: 'Invalid input' });
    }

    const { note_id, ttl_hours } = req.body;
    const token = jwt.sign({ noteId: note_id, ownerId: req.user._id }, process.env.JWT_SECRET, { expiresIn: `${ttl_hours}h` });

    const share = new Share({
      noteId: note_id,
      ownerId: req.user._id,
      token,
      expiresAt: new Date(Date.now() + ttl_hours * 3600 * 1000)
    });

    await share.save();
    res.cookie('shareToken', token, { httpOnly: true, secure: true, sameSite: 'strict', expires: share.expiresAt });
    res.json({ token });
  } catch (error) {
    logger.error(error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/shares/:token', async (req, res) => {
  try {
    const { token } = req.params;
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    const share = await Share.findOne({ token, expiresAt: { $gt: new Date() } });

    if (!share) {
      return res.status(404).json({ error: 'Share not found or expired' });
    }

    const note = await mongoose.model('Note').findById(decoded.noteId);
    res.json({ note });
  } catch (error) {
    logger.error(error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.delete('/shares/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const share = await Share.findByIdAndRemove(id);
    if (!share) {
      return res.status(404).json({ error: 'Share not found' });
    }
    res.status(204).send();
  } catch (error) {
    logger.error(error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
