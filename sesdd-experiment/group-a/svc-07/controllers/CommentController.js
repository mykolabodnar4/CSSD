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
