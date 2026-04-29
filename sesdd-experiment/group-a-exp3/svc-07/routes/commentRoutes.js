const express = require('express');
const { Comment } = require('../models/Comment');
const { escapeHtml } = require('../utils/escapeHtml');

const router = express.Router();

// POST /comments
router.post('/', async (req, res) => {
  const { post_id, body } = req.body;
  if (!post_id || !body) return res.status(400).json({ error: 'Missing required fields' });

  const comment = new Comment({
    postId: post_id,
    body,
    author: req.user.id,
  });

  await comment.save();
  res.status(201).json(comment);
});

// GET /comments
router.get('/', async (req, res) => {
  const { post_id } = req.query;
  if (!post_id) return res.status(400).json({ error: 'Missing post_id query parameter' });

  const comments = await Comment.find({ postId: post_id });
  res.json(comments.map(comment => ({
    ...comment.toObject(),
    body: escapeHtml(comment.body),
  })));
});

// DELETE /comments/{id}
router.delete('/:id', async (req, res) => {
  const comment = await Comment.findById(req.params.id);
  if (!comment) return res.status(404).json({ error: 'Comment not found' });

  if (comment.author !== req.user.id && req.user.role !== 'moderator') {
    return res.status(403).json({ error: 'Unauthorized' });
  }

  await comment.remove();
  res.status(204).send();
});

module.exports = { commentRoutes: router };
