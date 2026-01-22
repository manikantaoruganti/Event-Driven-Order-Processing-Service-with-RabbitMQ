import os
import psycopg2
import psycopg2.extras
import json
from typing import Optional
from logger import logger

class Database:
    def __init__(self):
        self.conn = None
        self.connect()

    def connect(self):
        try:
            db_url = os.getenv('DATABASE_URL')
            if not db_url:
                raise ValueError('DATABASE_URL environment variable not set')

            logger.info('Connecting to PostgreSQL database...')
            self.conn = psycopg2.connect(db_url)
            self.conn.autocommit = False
            logger.info('Database connection established')

        except Exception as e:
            logger.error(f'Failed to connect to database: {str(e)}')
            raise

    def get_order(self, order_id: str) -> Optional[dict]:
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(
                    'SELECT * FROM orders WHERE id = %s',
                    (order_id,)
                )
                result = cursor.fetchone()
                return dict(result) if result else None

        except Exception as e:
            logger.error(f'Error fetching order {order_id}: {str(e)}')
            raise

    def insert_order(self, order_id: str, user_id: str, items: list,
                     total_amount: float, status: str) -> bool:
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(
                    '''
                    INSERT INTO orders (id, user_id, items, total_amount, status, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    ''',
                    (order_id, user_id, json.dumps(items), total_amount, status)
                )
                self.conn.commit()
                logger.info(f'Order {order_id} inserted successfully')
                return True

        except Exception as e:
            self.conn.rollback()
            logger.error(f'Error inserting order {order_id}: {str(e)}')
            raise

    def update_order_status(self, order_id: str, status: str) -> bool:
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(
                    '''
                    UPDATE orders
                    SET status = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    ''',
                    (status, order_id)
                )
                self.conn.commit()
                logger.info(f'Order {order_id} status updated to {status}')
                return True

        except Exception as e:
            self.conn.rollback()
            logger.error(f'Error updating order {order_id}: {str(e)}')
            raise

    def close(self):
        if self.conn:
            self.conn.close()
            logger.info('Database connection closed')
