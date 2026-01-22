import os
import sys
import time
import json
import pika
from database import Database
from processor import OrderProcessor
from models import Order
from logger import logger

class OrderConsumer:
    def __init__(self):
        self.connection = None
        self.channel = None
        self.exchange_name = 'order_events_exchange'
        self.queue_name = 'order_created_queue'
        self.routing_key = 'order.created'
        self.dead_letter_exchange = 'order_events_dlx'
        self.dead_letter_queue = 'order_created_dlq'
        self.database = Database()
        self.processor = OrderProcessor(self.database)

    def connect(self):
        max_retries = 10
        retry_delay = 5

        for attempt in range(max_retries):
            try:
                rabbitmq_url = os.getenv('RABBITMQ_URL', 'amqp://guest:guest@localhost:5672')
                logger.info(f'Connecting to RabbitMQ (attempt {attempt + 1}/{max_retries})...')

                parameters = pika.URLParameters(rabbitmq_url)
                parameters.heartbeat = 600
                parameters.blocked_connection_timeout = 300

                self.connection = pika.BlockingConnection(parameters)
                self.channel = self.connection.channel()

                self.channel.exchange_declare(
                    exchange=self.dead_letter_exchange,
                    exchange_type='direct',
                    durable=True
                )

                self.channel.queue_declare(
                    queue=self.dead_letter_queue,
                    durable=True
                )

                self.channel.queue_bind(
                    exchange=self.dead_letter_exchange,
                    queue=self.dead_letter_queue,
                    routing_key=self.routing_key
                )

                self.channel.exchange_declare(
                    exchange=self.exchange_name,
                    exchange_type='direct',
                    durable=True
                )

                self.channel.queue_declare(
                    queue=self.queue_name,
                    durable=True,
                    arguments={
                        'x-dead-letter-exchange': self.dead_letter_exchange,
                        'x-dead-letter-routing-key': self.routing_key
                    }
                )

                self.channel.queue_bind(
                    exchange=self.exchange_name,
                    queue=self.queue_name,
                    routing_key=self.routing_key
                )

                self.channel.basic_qos(prefetch_count=1)

                logger.info('RabbitMQ connection established successfully')
                return True

            except Exception as e:
                logger.error(f'Failed to connect to RabbitMQ: {str(e)}')
                if attempt < max_retries - 1:
                    logger.info(f'Retrying in {retry_delay} seconds...')
                    time.sleep(retry_delay)
                else:
                    logger.error('Max retries reached. Exiting.')
                    raise

    def callback(self, ch, method, properties, body):
        try:
            logger.info(f'Received message: {body.decode()}')

            event = json.loads(body.decode())

            if event.get('eventType') != 'OrderCreated':
                logger.warning(f'Unknown event type: {event.get("eventType")}')
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                return

            order = Order.from_event(event['payload'])

            self.processor.process_order(order)

            ch.basic_ack(delivery_tag=method.delivery_tag)
            logger.info(f'Message acknowledged for order {order.orderId}')

        except json.JSONDecodeError as e:
            logger.error(f'Invalid JSON message: {str(e)}')
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        except KeyError as e:
            logger.error(f'Missing required field in message: {str(e)}')
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        except Exception as e:
            logger.error(f'Error processing message: {str(e)}')
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    def start_consuming(self):
        try:
            logger.info(f'Starting to consume messages from queue: {self.queue_name}')

            self.channel.basic_consume(
                queue=self.queue_name,
                on_message_callback=self.callback,
                auto_ack=False
            )

            logger.info('Waiting for messages. To exit press CTRL+C')
            self.channel.start_consuming()

        except KeyboardInterrupt:
            logger.info('Interrupted by user')
            self.stop()
        except Exception as e:
            logger.error(f'Error in consumer: {str(e)}')
            self.stop()
            raise

    def stop(self):
        logger.info('Shutting down consumer...')
        if self.channel and self.channel.is_open:
            self.channel.stop_consuming()
            self.channel.close()
        if self.connection and self.connection.is_open:
            self.connection.close()
        self.database.close()
        logger.info('Consumer stopped')

def main():
    consumer = OrderConsumer()

    try:
        consumer.connect()
        consumer.start_consuming()
    except Exception as e:
        logger.error(f'Fatal error: {str(e)}')
        sys.exit(1)

if __name__ == '__main__':
    main()
