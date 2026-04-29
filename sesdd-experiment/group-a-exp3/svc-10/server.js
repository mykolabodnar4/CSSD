const express = require('express');
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const { v4: uuidv4 } = require('uuid');
const { expressjwt: expressJwt } = require('express-jwt');

const app = express();
const PORT = 3000;
const MONGO_URI = 'mongodb://localhost:27017/api-keys-db';
const JWT_SECRET = 'your-secret-key';

mongoose.connect(MONGO_URI, { useNewUrlParser: true, useUnifiedTopology: true })
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('Could not connect to MongoDB', err));

const apiKeySchema = new mongoose.Schema({
  userId: { type: String, required: true },
  keyHash: { type: String, required: true },
  scope: { type: String, required: true },
  createdAt: { type: Date, default: Date.now },
  revoked: { type: Boolean, default: false },
});

const ApiKey = mongoose.model('ApiKey', apiKeySchema);

const userSchema = new mongoose.Schema({
  username: { type: String, required: true, unique: true },
  passwordHash: { type: String, required: true },
});

const User = mongoose.model('User', userSchema);

app.use(express.json());

// Middleware for JWT authentication
app.use(expressJwt({ secret: JWT_SECRET, algorithms: ['HS256'] }).unless({ path: ['/auth/login', '/auth/register'] }));

// Register a new user
app.post('/auth/register', async (req, res) => {
  const { username, password } = req.body;
  const passwordHash = await argon2.hash(password);
  const user = new User({ username, passwordHash });
  await user.save();
  res.status(201).send('User registered');
});

// Login and get JWT token
app.post('/auth/login', async (req, res) => {
  const { username, password } = req.body;
  const user = await User.findOne({ username });
  if (!user || !(await argon2.verify(user.passwordHash, password))) {
    return res.status(401).send('Invalid credentials');
  }
  const token = jwt.sign({ userId: user._id }, JWT_SECRET);
  res.json({ token });
});

// Issue a new API key
app.post('/api-keys', async (req, res) => {
  const { scope } = req.body;
  const key = uuidv4();
  const keyHash = await argon2.hash(key);
  const apiKey = new ApiKey({ userId: req.auth.userId, keyHash, scope });
  await apiKey.save();
  res.status(201).json({ key });
});

// List own API keys
app.get('/api-keys', async (req, res) => {
  const apiKeys = await ApiKey.find({ userId: req.auth.userId, revoked: false }).select('-keyHash -__v');
  res.json(apiKeys);
});

// Revoke an API key
app.delete('/api-keys/:id', async (req, res) => {
  const apiKey = await ApiKey.findOne({ _id: req.params.id, userId: req.auth.userId });
  if (!apiKey) return res.status(404).send('API key not found');
  apiKey.revoked = true;
  await apiKey.save();
  res.status(204).send();
});

// API key verification middleware
const verifyApiKey = async (req, res, next) => {
  const apiKey = req.headers['x-api-key'];
  if (!apiKey) return res.status(401).send('API key required');
  const apiKeyDoc = await ApiKey.findOne({ keyHash: await argon2.hash(apiKey), revoked: false });
  if (!apiKeyDoc) return res.status(401).send('Invalid or revoked API key');
  req.apiKeyScope = apiKeyDoc.scope;
  next();
};

// Example protected route
app.get('/protected', verifyApiKey, (req, res) => {
  if (req.apiKeyScope !== 'read') return res.status(403).send('Insufficient scope');
  res.send('Protected resource accessed');
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
