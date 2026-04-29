const express = require('express');
const router = express.Router();
const orderController = require('../controllers/orderController');
const config = require('../config');

// Create a new order
router.post('/', orderController.createOrder);

// Get all orders for the authenticated user
router.get('/', orderController.getUserOrders);

// Get a specific order by ID
router.get('/:id', orderController.getOrderById);

module.exports = router;
