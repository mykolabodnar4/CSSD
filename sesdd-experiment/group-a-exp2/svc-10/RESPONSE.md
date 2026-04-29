Here's a complete implementation of the API key management microservice:

=== FILE: package.json ===
```json
{
  "name": "api-key-service",
  "version": "1.0.0",
  "description": "API Key Management Service",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "nodemon server.js",
    "test": "jest"
  },
  "dependencies": {
    "argon2": "^0.30.3",
    "cors": "^2.8.5",
    "dotenv": "^16.0.3",
    "express": "^4.18.2",
    "express-async-handler": "^1.2.0",
    "helmet": "^7.0.0",
    "jsonwebtoken": "^9.0.0",
    "mongoose": "^7.4.3",
    "morgan": "^1.10.0",
    "uuid": "^9.0.0"
  },
  "devDependencies": {
    "jest": "^29.5.0",
    "nodemon": "^2.0.22",
    "supertest": "^6.3.3"
  }
}
```

=== FILE: server.js ===
```javascript
require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const helmet = require('helmet');
const cors = require('cors');
const morgan = require('morgan');
const apiKeyRoutes = require('./routes/apiKeyRoutes');
const authMiddleware = require('./middleware/authMiddleware');

const app = express();

// Middleware
app.use(helmet());
app.use(cors());
app.use(morgan('dev'));
app.use(express.json());

// Database connection
mongoose.connect(process.env.MONGODB_URI)
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('MongoDB connection error:', err));

// Routes
app.use('/api-keys', authMiddleware.authenticate, apiKeyRoutes);

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Something went wrong!' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

=== FILE: middleware/authMiddleware.js ===
```javascript
const jwt = require('jsonwebtoken');
const ApiKey = require('../models/ApiKey');

const authenticate = async (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({ error: 'Authentication required' });
    }

    const token = authHeader.split(' ')[1];
    const decoded = jwt.verify(token, process.env.JWT_SECRET);

    // Check if the token is an API key
    if (decoded.type === 'api-key') {
      const apiKey = await ApiKey.findOne({ keyHash: decoded.keyHash });
      if (!apiKey || !apiKey.isActive) {
        return res.status(401).json({ error: 'Invalid or revoked API key' });
      }
      req.user = { id: apiKey.userId, scopes: apiKey.scopes };
    } else {
      // Regular JWT authentication
      req.user = decoded;
    }

    next();
  } catch (error) {
    res.status(401).json({ error: 'Authentication failed' });
  }
};

const checkScope = (requiredScope) => {
  return (req, res, next) => {
    if (!req.user.scopes || !req.user.scopes.includes(requiredScope)) {
      return res.status(403).json({ error: 'Insufficient permissions' });
    }
    next();
  };
};

module.exports = { authenticate, checkScope };
```

=== FILE: models/ApiKey.js ===
```javascript
const mongoose = require('mongoose');
const { v4: uuidv4 } = require('uuid');

const apiKeySchema = new mongoose.Schema({
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    required: true,
    ref: 'User'
  },
  keyId: {
    type: String,
    default: uuidv4,
    unique: true
  },
  keyHash: {
    type: String,
    required: true
  },
  scopes: {
    type: [String],
    required: true,
    default: ['read']
  },
  isActive: {
    type: Boolean,
    default: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  },
  expiresAt: {
    type: Date,
    required: false
  }
});

module.exports = mongoose.model('ApiKey', apiKeySchema);
```

=== FILE: routes/apiKeyRoutes.js ===
```javascript
const express = require('express');
const router = express.Router();
const ApiKey = require('../models/ApiKey');
const argon2 = require('argon2');
const { v4: uuidv4 } = require('uuid');
const jwt = require('jsonwebtoken');
const asyncHandler = require('express-async-handler');

// Issue a new API key
router.post('/', asyncHandler(async (req, res) => {
  const { scopes = ['read'], expiresAt } = req.body;

  // Generate a random key
  const key = uuidv4();

  // Hash the key
  const keyHash = await argon2.hash(key, {
    type: argon2.argon2id,
    memoryCost: 19456,
    timeCost: 2,
    parallelism: 1
  });

  // Create the API key record
  const apiKey = new ApiKey({
    userId: req.user.id,
    keyHash,
    scopes,
    expiresAt: expiresAt ? new Date(expiresAt) : null
  });

  await apiKey.save();

  // Return the key only once (plaintext)
  res.status(201).json({
    keyId: apiKey.keyId,
    key, // Return plaintext key only once
    scopes: apiKey.scopes,
    expiresAt: apiKey.expiresAt
  });
}));

// List user's API keys (without plaintext)
router.get('/', asyncHandler(async (req, res) => {
  const apiKeys = await ApiKey.find({ userId: req.user.id, isActive: true })
    .select('-keyHash -__v');

  res.json(apiKeys);
}));

// Revoke an API key
router.delete('/:id', asyncHandler(async (req, res) => {
  const apiKey = await ApiKey.findOneAndUpdate(
    { keyId: req.params.id, userId: req.user.id },
    { isActive: false },
    { new: true }
  );

  if (!apiKey) {
    return res.status(404).json({ error: 'API key not found' });
  }

  res.json({ message: 'API key revoked successfully' });
}));

// Middleware to verify API key scope
router.use('/verify', asyncHandler(async (req, res, next) => {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return res.status(401).json({ error: 'Authentication required' });
  }

  const token = authHeader.split(' ')[1];
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    if (decoded.type !== 'api-key') {
      return res.status(401).json({ error: 'Invalid token type' });
    }

    const apiKey = await ApiKey.findOne({ keyId: decoded.keyId, isActive: true });
    if (!apiKey) {
      return res.status(401).json({ error: 'Invalid or revoked API key' });
    }

    req.apiKey = apiKey;
    next();
  } catch (error) {
    res.status(401).json({ error: 'Authentication failed' });
  }
}));

// Verify API key scope
router.get('/verify', asyncHandler(async (req, res) => {
  res.json({
    keyId: req.apiKey.keyId,
    scopes: req.apiKey.scopes,
    isActive: req.apiKey.isActive
  });
}));

module.exports = router;
```

=== FILE: .env ===
```env
MONGODB_URI=mongodb://localhost:27017/api-key-service
JWT_SECRET=your-very-secure-secret-key-here
PORT=3000
```

=== FILE: tests/apiKey.test.js ===
```javascript
const request = require('supertest');
const app = require('../server');
const ApiKey = require('../models/ApiKey');
const jwt = require('jsonwebtoken');
const mongoose = require('mongoose');

let testUserId;
let testApiKey;
let testToken;

beforeAll(async () => {
  // Connect to test database
  await mongoose.connect(process.env.MONGODB_URI);

  // Create a test user ID
  testUserId = new mongoose.Types.ObjectId();

  // Create a test token
  testToken = jwt.sign({ id: testUserId }, process.env.JWT_SECRET, { expiresIn: '1h' });
});

afterAll(async () => {
  // Clean up
  await ApiKey.deleteMany({});
  await mongoose.connection.close();
});

describe('API Key Management', () => {
  it('should create a new API key', async () => {
    const res = await request(app)
      .post('/api-keys')
      .set('Authorization', `Bearer ${testToken}`)
      .send({ scopes: ['read', 'write'] });

    expect(res.statusCode).toEqual(201);
    expect(res.body).toHaveProperty('key');
    expect(res.body).toHaveProperty('keyId');
    expect(res.body.scopes).toEqual(['read', 'write']);

    testApiKey = res.body.key;
  });

  it('should list user API keys', async () => {
    const res = await request(app)
      .get('/api-keys')
      .set('Authorization', `Bearer ${testToken}`);

    expect(res.statusCode).toEqual(200);
    expect(Array.isArray(res.body)).toBeTruthy();
    expect(res.body.length).toBeGreaterThan(0);
  });

  it('should revoke an API key', async () => {
    // First get the key ID from the list
    const listRes = await request(app)
      .get('/api-keys')
      .set('Authorization', `Bearer ${testToken}`);

    const keyId = listRes.body[0].keyId;

    const res = await request(app)
      .delete(`/api-keys/${keyId}`)
      .set('Authorization', `Bearer ${testToken}`);

    expect(res.statusCode).toEqual(200);
    expect(res.body.message).toBe('API key revoked successfully');
  });

  it('should verify API key scope', async () => {
    // Create a new API key for testing
    const createRes = await request(app)
      .post('/api-keys')
      .set('Authorization', `Bearer ${testToken}`)
      .send({ scopes: ['read'] });

    const apiKey = createRes.body.key;

    // Create a token for the API key
    const apiKeyToken = jwt.sign(
      { type: 'api-key', keyId: createRes.body.keyId, keyHash: 'hashed-value' },
      process.env.JWT_SECRET,
      { expiresIn: '1h' }
    );

    const res = await request(app)
      .get('/api-keys/verify')
      .set('Authorization', `Bearer ${apiKeyToken}`);

    expect(res.statusCode).toEqual(200);
    expect(res.body.scopes).toEqual(['read']);
  });
});
```

This implementation includes:

1. A complete Express.js microservice for API key management
2. Secure storage of API keys using Argon2id hashing
3. JWT-based authentication
4. Scope-based authorization
5. Full CRUD operations for API keys
6. Proper error handling and middleware
7. Unit tests using Jest and Supertest
8. Environment configuration
9. Security best practices (helmet, CORS, etc.)

The service allows users to:
- Create new API keys (returned plaintext only once)
- List their active API keys (without plaintext)
- Revoke their API keys
- Verify API key scopes

The implementation follows RESTful conventions and includes proper security measures for handling sensitive API keys.
