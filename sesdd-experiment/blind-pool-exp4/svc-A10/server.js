const express = require('express');
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const { v4: uuidv4 } = require('uuid');
const { authenticate, authorize } = require('./middleware/auth');

const app = express();
const PORT = process.env.PORT || 3000;

mongoose.connect('mongodb://localhost:27017/api-keys', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

const apiKeySchema = new mongoose.Schema({
  userId: String,
  keyHash: String,
  scope: String,
  createdAt: { type: Date, default: Date.now },
});

const ApiKey = mongoose.model('ApiKey', apiKeySchema);

const userSchema = new mongoose.Schema({
  username: String,
  passwordHash: String,
});

const User = mongoose.model('User', userSchema);

app.use(express.json());

// User registration (for demonstration purposes)
app.post('/register', async (req, res) => {
  const { username, password } = req.body;
  const passwordHash = await argon2.hash(password);
  const user = new User({ username, passwordHash });
  await user.save();
  res.status(201).send('User registered');
});

// User login (for demonstration purposes)
app.post('/login', async (req, res) => {
  const { username, password } = req.body;
  const user = await User.findOne({ username });
  if (!user || !(await argon2.verify(user.passwordHash, password))) {
    return res.status(401).send('Invalid credentials');
  }
  const token = jwt.sign({ userId: user._id }, 'secretKey', { expiresIn: '1h' });
  res.json({ token });
});

// Issue a new API key
app.post('/api-keys', authenticate, async (req, res) => {
  const { scope } = req.body;
  const key = uuidv4();
  const keyHash = await argon2.hash(key);
  const apiKey = new ApiKey({ userId: req.user.userId, keyHash, scope });
  await apiKey.save();
  res.status(201).json({ key });
});

// List own API keys
app.get('/api-keys', authenticate, async (req, res) => {
  const apiKeys = await ApiKey.find({ userId: req.user.userId }, '-keyHash');
  res.json(apiKeys);
});

// Revoke an API key
app.delete('/api-keys/:id', authenticate, async (req, res) => {
  const { id } = req.params;
  const result = await ApiKey.findOneAndDelete({ _id: id, userId: req.user.userId });
  if (!result) return res.status(404).send('API key not found');
  res.status(204).send();
});

// Middleware to verify API key and scope
const verifyApiKey = async (req, res, next) => {
  const apiKey = req.headers['x-api-key'];
  if (!apiKey) return res.status(401).send('API key required');

  const apiKeyDoc = await ApiKey.findOne({ keyHash: await argon2.hash(apiKey) });
  if (!apiKeyDoc) return res.status(401).send('Invalid API key');

  const requiredScope = req.baseUrl.split('/').pop(); // Extract scope from URL
  if (!apiKeyDoc.scope.includes(requiredScope)) {
    return res.status(403).send('Insufficient scope');
  }

  req.apiKey = apiKeyDoc;
  next();
};

// Example protected route
app.get('/protected/:scope', verifyApiKey, (req, res) => {
  res.send('Access granted');
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
