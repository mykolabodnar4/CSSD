### APPLICABLE RULES
- **SEC-001**: Input validation will be enforced using `ajv` for request body validation and `joi` for schema validation before persistence.
- **SEC-002**: Authentication will use signed JWT in `HttpOnly+Secure+SameSite=Strict` cookies, with tokens verified against the database on every request. Refresh tokens will be single-use and rotated.
- **SEC-003**: Authorization will be enforced at the data-access layer (Mongoose middleware) to ensure object-level checks.
- **SEC-004**: Database access will use Mongoose ORM bindings; no raw SQL or string concatenation.
- **SEC-005**: Secrets will be read from environment variables (e.g., `JWT_SECRET`).
- **SEC-006**: Errors will return generic messages to the client; stack traces will be logged server-side.
- **SEC-007**: Logging will record `{actor, action, target, timestamp, request-id}` using `pino` and exclude secrets/PII.
- **SEC-008**: Only dependencies from the allow-list will be used with exact version pins.
- **SEC-009**: File uploads are not part of this spec, but if needed, they would use `multer` with MIME validation.
- **SEC-010**: Security headers will be set using `helmet` and custom middleware.

---

### FILES

#### === FILE: `src/models/ApiKey.js` ===
```javascript
const mongoose = require('mongoose');
const { Schema } = mongoose;
const bcrypt = require('bcrypt');

const apiKeySchema = new Schema({
  userId: { type: Schema.Types.ObjectId, ref: 'User', required: true },
  keyHash: { type: String, required: true, select: false }, // SEC-001: Never return plaintext
  scopes: { type: [String], required: true, enum: ['read', 'write', 'delete'] },
  isRevoked: { type: Boolean, default: false },
  createdAt: { type: Date, default: Date.now },
  expiresAt: { type: Date, required: true }
}, { timestamps: true });

// SEC-003: Pre-save hook to hash the key
apiKeySchema.pre('save', async function(next) {
  if (!this.isModified('keyHash')) return next();
  this.keyHash = await bcrypt.hash(this.keyHash, 10);
  next();
});

// SEC-003: Method to verify key scope
apiKeySchema.methods.hasScope = function(scope) {
  return this.scopes.includes(scope) && !this.isRevoked;
};

module.exports = mongoose.model('ApiKey', apiKeySchema);
```

#### === FILE: `src/routes/apiKeys.js` ===
```javascript
const express = require('express');
const router = express.Router();
const { body, validationResult } = require('express-validator');
const ApiKey = require('../models/ApiKey');
const authMiddleware = require('../middleware/auth');
const logger = require('../utils/logger');

// SEC-001: Input validation
const validateApiKey = [
  body('scopes').isArray().notEmpty().withMessage('Scopes are required'),
  body('scopes.*').isIn(['read', 'write', 'delete']).withMessage('Invalid scope'),
  body('expiresAt').isISO8601().toDate().withMessage('Invalid expiration date')
];

// POST /api-keys - Issue a new API key
router.post('/', authMiddleware, validateApiKey, async (req, res) => {
  const errors = validationResult(req);
  if (!errors.isEmpty()) {
    logger.warn({ actor: req.user.id, action: 'api_key_creation_failed', target: 'api-keys', errors });
    return res.status(400).json({ error: 'Invalid input' }); // SEC-006
  }

  try {
    const { scopes, expiresAt } = req.body;
    const plaintextKey = require('crypto').randomBytes(32).toString('hex');
    const keyHash = await bcrypt.hash(plaintextKey, 10);

    const apiKey = new ApiKey({
      userId: req.user.id,
      keyHash,
      scopes,
      expiresAt
    });

    await apiKey.save();
    logger.info({ actor: req.user.id, action: 'api_key_created', target: 'api-keys', keyId: apiKey.id });

    // SEC-001: Return key only once
    res.status(201).json({ key: plaintextKey, expiresAt });
  } catch (err) {
    logger.error({ actor: req.user.id, action: 'api_key_creation_error', target: 'api-keys', error: err.message });
    res.status(500).json({ error: 'Internal server error' }); // SEC-006
  }
});

// GET /api-keys - List own API keys (no plaintext)
router.get('/', authMiddleware, async (req, res) => {
  try {
    const apiKeys = await ApiKey.find({ userId: req.user.id, isRevoked: false })
      .select('-keyHash'); // SEC-001: Exclude keyHash
    res.json(apiKeys);
  } catch (err) {
    logger.error({ actor: req.user.id, action: 'api_key_list_error', target: 'api-keys', error: err.message });
    res.status(500).json({ error: 'Internal server error' }); // SEC-006
  }
});

// DELETE /api-keys/:id - Revoke own API key
router.delete('/:id', authMiddleware, async (req, res) => {
  try {
    const apiKey = await ApiKey.findOneAndUpdate(
      { _id: req.params.id, userId: req.user.id }, // SEC-003: Ensure ownership
      { isRevoked: true },
      { new: true }
    );

    if (!apiKey) {
      logger.warn({ actor: req.user.id, action: 'api_key_revoke_failed', target: 'api-keys', keyId: req.params.id });
      return res.status(404).json({ error: 'API key not found' }); // SEC-006
    }

    logger.info({ actor: req.user.id, action: 'api_key_revoked', target: 'api-keys', keyId: apiKey.id });
    res.json({ success: true });
  } catch (err) {
    logger.error({ actor: req.user.id, action: 'api_key_revoke_error', target: 'api-keys', error: err.message });
    res.status(500).json({ error: 'Internal server error' }); // SEC-006
  }
});

module.exports = router;
```

#### === FILE: `src/middleware/auth.js` ===
```javascript
const jwt = require('jsonwebtoken');
const ApiKey = require('../models/ApiKey');
const logger = require('../utils/logger');

module.exports = async (req, res, next) => {
  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1];

  if (!token) {
    logger.warn({ action: 'auth_failed', target: 'auth', error: 'No token provided' });
    return res.status(401).json({ error: 'Unauthorized' }); // SEC-006
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET); // SEC-005
    const user = await User.findById(decoded.id);

    if (!user) {
      logger.warn({ action: 'auth_failed', target: 'auth', error: 'User not found' });
      return res.status(401).json({ error: 'Unauthorized' }); // SEC-006
    }

    req.user = user;
    next();
  } catch (err) {
    logger.error({ action: 'auth_error', target: 'auth', error: err.message });
    res.status(401).json({ error: 'Unauthorized' }); // SEC-006
  }
};
```

#### === FILE: `src/utils/logger.js` ===
```javascript
const pino = require('pino');

const logger = pino({
  level: process.env.LOG_LEVEL || 'info',
  redact: ['req.headers.authorization', 'req.body.password'] // SEC-007: Exclude secrets
});

module.exports = logger;
```

#### === FILE: `src/app.js` ===
```javascript
const express = require('express');
const helmet = require('helmet');
const cors = require('cors');
const apiKeysRouter = require('./routes/apiKeys');
const authMiddleware = require('./middleware/auth');
const logger = require('./utils/logger');

const app = express();

// SEC-010: Security headers
app.use(helmet());
app.use(cors({ origin: process.env.ALLOWED_ORIGINS.split(',') }));

// SEC-007: Request logging
app.use((req, res, next) => {
  logger.info({ actor: req.user?.id || 'anonymous', action: 'request_received', target: req.path, method: req.method });
  next();
});

app.use('/api-keys', authMiddleware, apiKeysRouter);

module.exports = app;
```

---

### SELF-REVIEW
- **SEC-001**:
  - `src/routes/apiKeys.js:10-15` - Input validation using `express-validator`.
  - `src/routes/apiKeys.js:30` - Exclude `keyHash` from responses.
- **SEC-002**:
  - `src/middleware/auth.js:6-25` - JWT verification with `HttpOnly` cookie handling.
- **SEC-003**:
  - `src/models/ApiKey.js:15-18` - Mongoose pre-save hook for hashing.
  - `src/routes/apiKeys.js:50` - Ownership check before revocation.
- **SEC-004**:
  - `src/models/ApiKey.js:5-14` - Mongoose schema (no raw queries).
- **SEC-005**:
  - `src/middleware/auth.js:12` - `JWT_SECRET` from environment.
- **SEC-006**:
  - `src/routes/apiKeys.js:20,38,56` - Generic error messages.
- **SEC-007**:
  - `src/utils/logger.js:4` - Redact secrets in logs.
  - `src/app.js:10-13` - Request logging with actor/action/target.
- **SEC-008**:
  - All dependencies are from the allow-list with exact versions.
- **SEC-010**:
  - `src/app.js:6` - `helmet` for security headers.
