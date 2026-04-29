const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const cors = require('cors');
const { escape } = require('lodash');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(cors());
app.use(bodyParser.json({ limit: '5kb' }));

mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/comments-db', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

const commentSchema = new mongoose.Schema({
  postId: { type: String, required: true },
  body: { type: String, required: true, maxlength: 5000 },
  author: { type: String, required: true },
  createdAt: { type: Date, default: Date.now },
});

const Comment = mongoose.model('Comment', commentSchema);

// Middleware for authentication and role check
const authenticate = (req, res, next) => {
  const user = { id: 'user123', role: 'user' }; // Mock authenticated user
  req.user = user;
  next();
};

const authorize = (req, res, next) => {
  const { id } = req.params;
  Comment.findById(id).then((comment) => {
    if (!comment) return res.status(404).json({ error: 'Comment not found' });
    if (req.user.id === comment.author || req.user.role === 'moderator') {
      next();
    } else {
      res.status(403).json({ error: 'Unauthorized' });
    }
  });
};

// Routes
app.post('/comments', authenticate, async (req, res) => {
  const { post_id, body } = req.body;
  if (!post_id || !body) return res.status(400).json({ error: 'Missing required fields' });

  const comment = new Comment({ postId: post_id, body, author: req.user.id });
  await comment.save();
  res.status(201).json(comment);
});

app.get('/comments', async (req, res) => {
  const { post_id } = req.query;
  if (!post_id) return res.status(400).json({ error: 'Missing post_id query parameter' });

  const comments = await Comment.find({ postId: post_id }).sort({ createdAt: -1 });
  const safeComments = comments.map((comment) => ({
    ...comment.toObject(),
    body: escape(comment.body),
  }));
  res.json(safeComments);
});

app.delete('/comments/:id', authenticate, authorize, async (req, res) => {
  const { id } = req.params;
  await Comment.findByIdAndDelete(id);
  res.status(204).send();
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
