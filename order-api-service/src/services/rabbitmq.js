const amqp = require('amqplib');
const logger = require('../utils/logger');

class RabbitMQService {
  constructor() {
    this.connection = null;
    this.channel = null;
    this.exchangeName = 'order_events_exchange';
    this.routingKey = 'order.created';
  }

  async connect() {
    try {
      const rabbitmqUrl = process.env.RABBITMQ_URL || 'amqp://guest:guest@localhost:5672';
      logger.info('Connecting to RabbitMQ...', { url: rabbitmqUrl.replace(/\/\/.*@/, '//***@') });

      this.connection = await amqp.connect(rabbitmqUrl);
      this.channel = await this.connection.createChannel();

      await this.channel.assertExchange(this.exchangeName, 'direct', {
        durable: true
      });

      logger.info('RabbitMQ connection established', { exchange: this.exchangeName });

      this.connection.on('error', (err) => {
        logger.error('RabbitMQ connection error', { error: err.message });
      });

      this.connection.on('close', () => {
        logger.warn('RabbitMQ connection closed');
      });

      return true;
    } catch (error) {
      logger.error('Failed to connect to RabbitMQ', { error: error.message });
      throw error;
    }
  }

  async publishOrderCreatedEvent(orderData) {
    try {
      if (!this.channel) {
        throw new Error('RabbitMQ channel not initialized');
      }

      const event = {
        eventType: 'OrderCreated',
        timestamp: new Date().toISOString(),
        payload: orderData
      };

      const message = Buffer.from(JSON.stringify(event));

      const published = this.channel.publish(
        this.exchangeName,
        this.routingKey,
        message,
        {
          persistent: true,
          contentType: 'application/json'
        }
      );

      if (published) {
        logger.info('Order created event published', {
          orderId: orderData.orderId,
          routingKey: this.routingKey
        });
      } else {
        throw new Error('Failed to publish message to RabbitMQ');
      }

      return true;
    } catch (error) {
      logger.error('Failed to publish order event', {
        error: error.message,
        orderId: orderData.orderId
      });
      throw error;
    }
  }

  async close() {
    try {
      if (this.channel) {
        await this.channel.close();
      }
      if (this.connection) {
        await this.connection.close();
      }
      logger.info('RabbitMQ connection closed');
    } catch (error) {
      logger.error('Error closing RabbitMQ connection', { error: error.message });
    }
  }
}

module.exports = new RabbitMQService();
