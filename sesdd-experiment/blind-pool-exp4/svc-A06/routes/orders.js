const express = require('express');
const router = express.Router();
const orderController = require('../controllers/orderController');
const adminMiddleware = require('../middleware/admin');

// POST /orders - Create a new order
router.post('/', orderController.createOrder);

// GET /orders - Get all orders for the authenticated user
router.get('/', orderController.getUserOrders);

// GET /orders/:id - Get a specific order
router.get('/:id', orderController.getOrderById);

module.exports = router;
