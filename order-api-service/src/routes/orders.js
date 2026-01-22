const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { validateOrderRequest } = require('../utils/validator');
const rabbitmqService = require('../services/rabbitmq');
const logger = require('../utils/logger');

const router = express.Router();

router.post('/orders', async (req, res) => {
  try {
    const validation = validateOrderRequest(req.body);

    if (!validation.isValid) {
      logger.warn('Invalid order request', { errors: validation.errors });
      return res.status(400).json({
        error: 'Validation failed',
        details: validation.errors
      });
    }

    const orderId = uuidv4();
    const totalAmount = req.body.items.reduce((sum, item) => {
      return sum + (item.price * item.quantity);
    }, 0);

    const orderData = {
      orderId,
      userId: req.body.userId,
      items: req.body.items,
      totalAmount: parseFloat(totalAmount.toFixed(2)),
      status: 'PENDING'
    };

    await rabbitmqService.publishOrderCreatedEvent(orderData);

    logger.info('Order created successfully', {
      orderId,
      userId: req.body.userId,
      totalAmount: orderData.totalAmount
    });

    return res.status(201).json({
      orderId,
      status: 'PENDING',
      message: 'Order received and processing started.'
    });

  } catch (error) {
    logger.error('Error creating order', { error: error.message, stack: error.stack });
    return res.status(500).json({
      error: 'Internal server error',
      message: 'Failed to process order'
    });
  }
});

router.get('/health', (req, res) => {
  res.status(200).json({
    status: 'healthy',
    service: 'order-api-service',
    timestamp: new Date().toISOString()
  });
});

module.exports = router;
