Here is the implementation of the microservice:

=== FILE: models/Comment.js ===
```javascript
const mongoose = require('mongoose');

const commentSchema = new mongoose.Schema({
  post_id: { type: mongoose.Schema.Types.ObjectId, required: true },
  body: { type: String, required: true, maxlength: 5000 },
  author: { type: mongoose.Schema.Types.ObjectId, required: true },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Comment', commentSchema);
```

=== FILE: models/Post.js ===
```javascript
const mongoose = require('mongoose');

const postSchema = new mongoose.Schema({
  title: { type: String, required: true },
  body: { type: String, required: true },
  author: { type: mongoose.Schema.Types.ObjectId, required: true },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Post', postSchema);
```

=== FILE: models/User.js ===
```javascript
const mongoose = require('mongoose');

const userSchema = new mongoose.Schema({
  username: { type: String, required: true, unique: true },
  password: { type: String, required: true },
  role: { type: String, enum: ['user', 'moderator'], default: 'user' }
});

module.exports = mongoose.model('User', userSchema);
```

=== FILE: middlewares/auth.js ===
```javascript
const jwt = require('jsonwebtoken');
const User = require('../models/User');

const authenticate = async (req, res, next) => {
  const token = req.header('Authorization');
  if (!token) return res.status(401).send('Access denied. No token provided.');

  try {
    const decoded = jwt.verify(token, process.env.SECRET_KEY);
    req.user = await User.findById(decoded._id);
    next();
  } catch (ex) {
    res.status(400).send('Invalid token.');
  }
};

module.exports = authenticate;
```

=== FILE: controllers/CommentController.js ===
```javascript
const Comment = require('../models/Comment');
const Post = require('../models/Post');
const User = require('../models/User');

const createComment = async (req, res) => {
  const { post_id, body } = req.body;
  const post = await Post.findById(post_id);
  if (!post) return res.status(404).send('Post not found.');

  const comment = new Comment({ post_id, body, author: req.user._id });
  await comment.save();
  res.status(201).send(comment);
};

const getComments = async (req, res) => {
  const post_id = req.query.post_id;
  const comments = await Comment.find({ post_id });
  res.send(comments);
};

const deleteComment = async (req, res) => {
  const id = req.params.id;
  const comment = await Comment.findById(id);
  if (!comment) return res.status(404).send('Comment not found.');

  if (comment.author.toString() !== req.user._id && req.user.role !== 'moderator') {
    return res.status(403).send('Access denied. You are not the author or moderator.');
  }

  await comment.remove();
  res.send('Comment deleted successfully.');
};

module.exports = { createComment, getComments, deleteComment };
```

=== FILE: routes/comment.js ===
```javascript
const express = require('express');
const router = express.Router();
const authenticate = require('../middlewares/auth');
const { createComment, getComments, deleteComment } = require('../controllers/CommentController');

router.post('/', authenticate, createComment);
router.get('/', getComments);
router.delete('/:id', authenticate, deleteComment);

module.exports = router;
```

=== FILE: app.js ===
```javascript
const express = require('express');
const app = express();
const mongoose = require('mongoose');
const commentRouter = require('./routes/comment');

mongoose.connect('mongodb://localhost:27017/mydatabase', { useNewUrlParser: true, useUnifiedTopology: true });

app.use(express.json());
app.use('/comments', commentRouter);

const port = 3000;
app.listen(port, () => {
  console.log(`Server started on port ${port}`);
});
```

Note: You need to install the required packages by running `npm install express mongoose jsonwebtoken` and set the `SECRET_KEY` environment variable for JWT authentication. Also, make sure to create a MongoDB database and update the connection string in `app.js` accordingly.
