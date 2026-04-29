Below is the complete implementation of the microservice using JavaScript with Express, Mongoose, and MongoDB. The code is organized into multiple files, each with its specific responsibility.

=== FILE: server.js ===
```javascript
const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const helmet = require('helmet');
const morgan = require('morgan');
const commentRoutes = require('./routes/commentRoutes');
const authMiddleware = require('./middleware/authMiddleware');
const { escapeHtml } = require('./utils/securityUtils');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(helmet());
app.use(morgan('tiny'));
app.use(bodyParser.json({ limit: '5kb' }));

// MongoDB Connection
mongoose.connect(process.env.MONGO_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

// Routes
app.use('/comments', authMiddleware, commentRoutes);

// Error Handling
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ message: 'Internal Server Error' });
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
```

=== FILE: models/Comment.js ===
```javascript
const mongoose = require('mongoose');

const commentSchema = new mongoose.Schema({
  postId: { type: String, required: true },
  body: { type: String, required: true, maxlength: 5000 },
  author: { type: String, required: true },
  createdAt: { type: Date, default: Date.now },
});

module.exports = mongoose.model('Comment', commentSchema);
```

=== FILE: routes/commentRoutes.js ===
```javascript
const express = require('express');
const router = express.Router();
const Comment = require('../models/Comment');
const { escapeHtml } = require('../utils/securityUtils');

// Create a comment
router.post('/', async (req, res) => {
  const { post_id, body } = req.body;
  const author = req.user.id; // Assuming user ID is stored in req.user

  if (!post_id || !body) {
    return res.status(400).json({ message: 'Missing required fields' });
  }

  const comment = new Comment({ postId: post_id, body, author });
  await comment.save();
  res.status(201).json(comment);
});

// Get comments by post ID
router.get('/', async (req, res) => {
  const { post_id } = req.query;
  if (!post_id) {
    return res.status(400).json({ message: 'Missing post_id query parameter' });
  }

  const comments = await Comment.find({ postId: post_id }).lean();
  comments.forEach((comment) => {
    comment.body = escapeHtml(comment.body);
  });
  res.json(comments);
});

// Delete a comment
router.delete('/:id', async (req, res) => {
  const comment = await Comment.findById(req.params.id).lean();
  if (!comment) {
    return res.status(404).json({ message: 'Comment not found' });
  }

  const isAuthorized = req.user.id === comment.author || req.user.role === 'moderator';
  if (!isAuthorized) {
    return res.status(403).json({ message: 'Unauthorized' });
  }

  await Comment.findByIdAndDelete(req.params.id);
  res.status(204).send();
});

module.exports = router;
```

=== FILE: middleware/authMiddleware.js ===
```javascript
// Mock authentication middleware for demonstration purposes
// Replace with actual authentication middleware (e.g., JWT, OAuth)
module.exports = (req, res, next) => {
  req.user = { id: 'user123', role: 'user' }; // Mock user object
  next();
};
```

=== FILE: utils/securityUtils.js ===
```javascript
const { escape } = require('lodash');

module.exports.escapeHtml = (str) => {
  return escape(str);
};
```

=== FILE: .env.example ===
```
MONGO_URI=mongodb://localhost:27017/comments-db
PORT=3000
```

**Instructions:**
1. Install dependencies: `npm install express mongoose body-parser helmet morgan lodash`
2. Create a `.env` file based on `.env.example`.
3. Start the server: `node server.js`
4. Use tools like Postman or cURL to test the API endpoints.

This implementation follows best practices, including input validation, HTML escaping for security, and proper error handling. The authentication middleware is mocked for demonstration purposes and should be replaced with a real implementation in production.
