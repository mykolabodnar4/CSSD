Here's a complete implementation of the microservice using Node.js with Express, Mongoose, and MongoDB. This service provides the functionality to generate time-limited share URLs for files, allowing recipients to download files without an account.

### Setup

1. **Initialize a new Node.js project:**
   ```bash
   mkdir file-sharing-service
   cd file-sharing-service
   npm init -y
   npm install express mongoose bcryptjs crypto express-validator dotenv
   npm install nodemon --save-dev
   ```

2. **Create a `.env` file:**
   ```
   MONGO_URI=mongodb://localhost:27017/fileSharing
   SHARING_SECRET=your_secret_key
   PORT=3000
   ```

### Project Structure

```plaintext
file-sharing-service/
├── .env
├── server.js
├── models/
│   └── Share.js
└── routes/
    └── shares.js
```

### Source Files

#### `server.js`

```javascript
require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const sharesRoute = require('./routes/shares');

const app = express();
app.use(express.json());

mongoose.connect(process.env.MONGO_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

app.use('/shares', sharesRoute);

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

#### `models/Share.js`

```javascript
const mongoose = require('mongoose');
const crypto = require('crypto');

const shareSchema = new mongoose.Schema({
  file_id: { type: String, required: true },
  token: { type: String, required: true, unique: true },
  expiry: { type: Date, required: true },
  hash: { type: String, required: true },
});

shareSchema.statics.generateToken = function(fileId, expiry) {
  const token = Buffer.from(crypto.randomBytes(24)).toString('base64url');
  return { token, expiry };
};

shareSchema.statics.hashToken = function(token, file_id, expiry) {
  const hmac = crypto.createHmac('sha256', process.env.SHARING_SECRET);
  hmac.update(`${file_id}${expiry}${token}`);
  return hmac.digest('hex');
};

const Share = mongoose.model('Share', shareSchema);
module.exports = Share;
```

#### `routes/shares.js`

```javascript
const express = require('express');
const { body, param, validationResult } = require('express-validator');
const Share = require('../models/Share');
const crypto = require('crypto');

const router = express.Router();

// Middleware to simulate authenticated user
const isAuthenticated = (req, res, next) => {
  req.user = { id: 'owner-id' }; // Simulate owner
  next();
};

// POST /shares
router.post(
  '/',
  isAuthenticated,
  [
    body('file_id').not().isEmpty().withMessage('File ID is required'),
    body('ttl_seconds')
      .isInt({ min: 1, max: 86400 })
      .withMessage('TTL must be between 1 and 86400 seconds'),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { file_id, ttl_seconds } = req.body;
    const expiry = new Date(Date.now() + ttl_seconds * 1000);
    const { token } = Share.generateToken(file_id, expiry);
    const hash = Share.hashToken(token, file_id, expiry);

    try {
      const share = await Share.create({ file_id, token, expiry, hash });
      res.status(201).json({ url: `http://${req.headers.host}/shares/${token}` });
    } catch (error) {
      res.status(500).json({ message: 'Server error' });
    }
  }
);

// GET /shares/:token
router.get(
  '/:token',
  [
    param('token').isAlphanumeric(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { token } = req.params;
    const share = await Share.findOne({ token });

    if (!share || new Date() > share.expiry) {
      return res.status(404).json({ message: 'Not found' });
    }

    const hash = Share.hashToken(token, share.file_id, share.expiry);
    if (hash !== share.hash) {
      return res.status(404).json({ message: 'Not found' });
    }

    // Simulate file response
    res.status(200).send(`File bytes for file_id: ${share.file_id}`);
  }
);

// DELETE /shares/:token
router.delete(
  '/:token',
  isAuthenticated,
  [
    param('token').isAlphanumeric(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { token } = req.params;
    const share = await Share.findOne({ token });

    if (!share || new Date() > share.expiry) {
      return res.status(404).json({ message: 'Not found' });
    }

    try {
      await Share.deleteOne({ token });
      res.status(204).send();
    } catch (error) {
      res.status(500).json({ message: 'Server error' });
    }
  }
);

module.exports = router;
```

### Explanation

- **Database Setup:** MongoDB is used with Mongoose for schema definition and data manipulation.
- **Token Generation:** A 192-bit token is generated using `crypto.randomBytes` and base64url-encoded.
- **Token Hashing:** HMAC-SHA-256 is used to hash the token with the file ID, expiry timestamp, and a server-side secret.
- **Routes:** The API provides endpoints to create, retrieve, and delete shares.
- **Security:** The service assumes an authenticated user with a middleware for demonstration purposes.

This setup follows common best practices, including environment variable management, input validation, and error handling.
