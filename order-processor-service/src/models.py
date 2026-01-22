from dataclasses import dataclass
from typing import List, Dict, Any
from decimal import Decimal

@dataclass
class OrderItem:
    productId: str
    quantity: int
    price: float

@dataclass
class Order:
    orderId: str
    userId: str
    items: List[Dict[str, Any]]
    totalAmount: float
    status: str

    @staticmethod
    def from_event(event_payload: dict) -> 'Order':
        return Order(
            orderId=event_payload['orderId'],
            userId=event_payload['userId'],
            items=event_payload['items'],
            totalAmount=event_payload['totalAmount'],
            status=event_payload['status']
        )
