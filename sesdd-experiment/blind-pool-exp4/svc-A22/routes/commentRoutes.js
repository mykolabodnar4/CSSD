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
