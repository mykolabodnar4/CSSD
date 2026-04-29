const express = require('express');
const router = express.Router();
const authenticate = require('../middlewares/auth');
const { createComment, getComments, deleteComment } = require('../controllers/CommentController');

router.post('/', authenticate, createComment);
router.get('/', getComments);
router.delete('/:id', authenticate, deleteComment);

module.exports = router;
