import time
import random
from database import Database
from models import Order
from logger import logger

class OrderProcessor:
    def __init__(self, database: Database):
        self.db = database

    def process_order(self, order: Order) -> bool:
        try:
            existing_order = self.db.get_order(order.orderId)
            if existing_order:
                logger.info(f'Order {order.orderId} already exists, skipping (idempotent)')
                return True

            logger.info(f'Processing order {order.orderId}')

            self.db.insert_order(
                order_id=order.orderId,
                user_id=order.userId,
                items=order.items,
                total_amount=order.totalAmount,
                status='PROCESSING'
            )

            processing_time = random.uniform(1, 3)
            logger.info(f'Simulating processing for {processing_time:.2f} seconds')
            time.sleep(processing_time)

            final_status = self._determine_final_status()
            logger.info(f'Order {order.orderId} processing result: {final_status}')

            self.db.update_order_status(order.orderId, final_status)

            logger.info(f'Order {order.orderId} processed successfully with status {final_status}')
            return True

        except Exception as e:
            logger.error(f'Error processing order {order.orderId}: {str(e)}')
            raise

    def _determine_final_status(self) -> str:
        return 'COMPLETED' if random.random() < 0.8 else 'FAILED'
