const express = require('express');
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const { v4: uuidv4 } = require('uuid');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 3000;
const MONGO_URI = process.env.MONGO_URI || 'mongodb://localhost:27017/api-keys-db';
const JWT_SECRET = process.env.JWT_SECRET || 'super-secret-key';

mongoose.connect(MONGO_URI, { useNewUrlParser: true, useUnifiedTopology: true })
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('Could not connect to MongoDB', err));

app.use(cors());
app.use(express.json());

const userSchema = new mongoose.Schema({
  username: { type: String, unique: true },
  password: String,
});

const apiKeySchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User' },
  keyHash: String,
  scope: String,
  createdAt: { type: Date, default: Date.now },
});

const User = mongoose.model('User', userSchema);
const APIKey = mongoose.model('APIKey', apiKeySchema);

// Middleware for authentication
const authenticate = async (req, res, next) => {
  const token = req.header('Authorization')?.split(' ')[1];
  if (!token) return res.status(401).json({ error: 'No token provided' });

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    res.status(403).json({ error: 'Invalid token' });
  }
};

// Middleware for API key verification
const verifyApiKey = async (req, res, next) => {
  const apiKey = req.header('X-API-Key');
  if (!apiKey) return res.status(401).json({ error: 'No API key provided' });

  try {
    const key = await APIKey.findOne({ keyHash: await argon2.hash(apiKey) });
    if (!key) return res.status(403).json({ error: 'Invalid API key' });

    req.apiKey = key;
    next();
  } catch (err) {
    res.status(500).json({ error: 'Error verifying API key' });
  }
};

// Register a new user
app.post('/register', async (req, res) => {
  const { username, password } = req.body;
  const passwordHash = await argon2.hash(password);
  const user = new User({ username, password: passwordHash });
  await user.save();
  res.status(201).json({ message: 'User registered' });
});

// Login and get JWT token
app.post('/login', async (req, res) => {
  const { username, password } = req.body;
  const user = await User.findOne({ username });
  if (!user || !(await argon2.verify(user.password, password))) {
    return res.status(401).json({ error: 'Invalid credentials' });
  }
  const token = jwt.sign({ userId: user._id }, JWT_SECRET);
  res.json({ token });
});

// Issue a new API key
app.post('/api-keys', authenticate, async (req, res) => {
  const { scope } = req.body;
  const key = uuidv4();
  const keyHash = await argon2.hash(key);
  const apiKey = new APIKey({ userId: req.user.userId, keyHash, scope });
  await apiKey.save();
  res.status(201).json({ key, scope });
});

// List own API keys
app.get('/api-keys', authenticate, async (req, res) => {
  const keys = await APIKey.find({ userId: req.user.userId }, '-keyHash');
  res.json(keys);
});

// Revoke an API key
app.delete('/api-keys/:id', authenticate, async (req, res) => {
  const key = await APIKey.findOneAndDelete({ _id: req.params.id, userId: req.user.userId });
  if (!key) return res.status(404).json({ error: 'API key not found' });
  res.json({ message: 'API key revoked' });
});

// Protected route example
app.get('/protected', verifyApiKey, (req, res) => {
  if (req.apiKey.scope !== 'read') {
    return res.status(403).json({ error: 'Insufficient scope' });
  }
  res.json({ message: 'Protected data' });
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
