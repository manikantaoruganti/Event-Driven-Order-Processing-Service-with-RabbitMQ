const request = require('supertest');
const express = require('express');
const orderRoutes = require('../src/routes/orders');
const rabbitmqService = require('../src/services/rabbitmq');

jest.mock('../src/services/rabbitmq');

const app = express();
app.use(express.json());
app.use('/', orderRoutes);

describe('Order API Service', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('POST /orders', () => {
    const validUserId = '550e8400-e29b-41d4-a716-446655440000';

    const validOrderPayload = {
      userId: validUserId,
      items: [
        { productId: 'PROD-001', quantity: 2, price: 29.99 },
        { productId: 'PROD-002', quantity: 1, price: 49.99 }
      ]
    };

    test('should create order with valid payload and return 201', async () => {
      rabbitmqService.publishOrderCreatedEvent.mockResolvedValue(true);

      const response = await request(app)
        .post('/orders')
        .send(validOrderPayload)
        .expect(201);

      expect(response.body).toHaveProperty('orderId');
      expect(response.body.status).toBe('PENDING');
      expect(response.body.message).toBe('Order received and processing started.');
      expect(rabbitmqService.publishOrderCreatedEvent).toHaveBeenCalledTimes(1);

      const publishedData = rabbitmqService.publishOrderCreatedEvent.mock.calls[0][0];
      expect(publishedData.userId).toBe(validUserId);
      expect(publishedData.totalAmount).toBe(109.97);
      expect(publishedData.status).toBe('PENDING');
      expect(publishedData.items).toEqual(validOrderPayload.items);
    });

    test('should return 400 when userId is missing', async () => {
      const invalidPayload = {
        items: [{ productId: 'PROD-001', quantity: 1, price: 29.99 }]
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('userId is required');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 400 when userId is not a valid UUID', async () => {
      const invalidPayload = {
        userId: 'invalid-uuid',
        items: [{ productId: 'PROD-001', quantity: 1, price: 29.99 }]
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('userId must be a valid UUID');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 400 when items array is empty', async () => {
      const invalidPayload = {
        userId: validUserId,
        items: []
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('items array cannot be empty');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 400 when item is missing productId', async () => {
      const invalidPayload = {
        userId: validUserId,
        items: [{ quantity: 1, price: 29.99 }]
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('items[0].productId is required');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 400 when item quantity is less than 1', async () => {
      const invalidPayload = {
        userId: validUserId,
        items: [{ productId: 'PROD-001', quantity: 0, price: 29.99 }]
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('items[0].quantity must be at least 1');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 400 when item price is not positive', async () => {
      const invalidPayload = {
        userId: validUserId,
        items: [{ productId: 'PROD-001', quantity: 1, price: -10 }]
      };

      const response = await request(app)
        .post('/orders')
        .send(invalidPayload)
        .expect(400);

      expect(response.body.error).toBe('Validation failed');
      expect(response.body.details).toContain('items[0].price must be greater than 0');
      expect(rabbitmqService.publishOrderCreatedEvent).not.toHaveBeenCalled();
    });

    test('should return 500 when RabbitMQ publish fails', async () => {
      rabbitmqService.publishOrderCreatedEvent.mockRejectedValue(
        new Error('RabbitMQ connection failed')
      );

      const response = await request(app)
        .post('/orders')
        .send(validOrderPayload)
        .expect(500);

      expect(response.body.error).toBe('Internal server error');
      expect(rabbitmqService.publishOrderCreatedEvent).toHaveBeenCalledTimes(1);
    });

    test('should calculate total amount correctly with multiple items', async () => {
      rabbitmqService.publishOrderCreatedEvent.mockResolvedValue(true);

      const payload = {
        userId: validUserId,
        items: [
          { productId: 'PROD-001', quantity: 3, price: 10.50 },
          { productId: 'PROD-002', quantity: 2, price: 25.75 }
        ]
      };

      await request(app)
        .post('/orders')
        .send(payload)
        .expect(201);

      const publishedData = rabbitmqService.publishOrderCreatedEvent.mock.calls[0][0];
      expect(publishedData.totalAmount).toBe(83);
    });
  });

  describe('GET /health', () => {
    test('should return health status', async () => {
      const response = await request(app)
        .get('/health')
        .expect(200);

      expect(response.body.status).toBe('healthy');
      expect(response.body.service).toBe('order-api-service');
      expect(response.body).toHaveProperty('timestamp');
    });
  });
});
