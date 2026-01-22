import pytest
import sys
import os
from unittest.mock import Mock, MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))

from processor import OrderProcessor
from models import Order

class TestOrderProcessor:

    @pytest.fixture
    def mock_database(self):
        db = Mock()
        db.get_order = Mock(return_value=None)
        db.insert_order = Mock(return_value=True)
        db.update_order_status = Mock(return_value=True)
        return db

    @pytest.fixture
    def processor(self, mock_database):
        return OrderProcessor(mock_database)

    @pytest.fixture
    def sample_order(self):
        return Order(
            orderId='550e8400-e29b-41d4-a716-446655440000',
            userId='660e8400-e29b-41d4-a716-446655440001',
            items=[
                {'productId': 'PROD-001', 'quantity': 2, 'price': 29.99}
            ],
            totalAmount=59.98,
            status='PENDING'
        )

    def test_process_new_order_success(self, processor, mock_database, sample_order):
        mock_database.get_order.return_value = None

        with patch('processor.time.sleep'):
            with patch('processor.random.random', return_value=0.5):
                result = processor.process_order(sample_order)

        assert result is True
        mock_database.get_order.assert_called_once_with(sample_order.orderId)
        mock_database.insert_order.assert_called_once_with(
            order_id=sample_order.orderId,
            user_id=sample_order.userId,
            items=sample_order.items,
            total_amount=sample_order.totalAmount,
            status='PROCESSING'
        )
        mock_database.update_order_status.assert_called_once()
        call_args = mock_database.update_order_status.call_args
        assert call_args[0][0] == sample_order.orderId
        assert call_args[0][1] in ['COMPLETED', 'FAILED']

    def test_idempotency_existing_order(self, processor, mock_database, sample_order):
        existing_order = {
            'id': sample_order.orderId,
            'user_id': sample_order.userId,
            'status': 'COMPLETED'
        }
        mock_database.get_order.return_value = existing_order

        result = processor.process_order(sample_order)

        assert result is True
        mock_database.get_order.assert_called_once_with(sample_order.orderId)
        mock_database.insert_order.assert_not_called()
        mock_database.update_order_status.assert_not_called()

    def test_process_order_completed_status(self, processor, mock_database, sample_order):
        mock_database.get_order.return_value = None

        with patch('processor.time.sleep'):
            with patch('processor.random.random', return_value=0.5):
                processor.process_order(sample_order)

        call_args = mock_database.update_order_status.call_args
        assert call_args[0][1] == 'COMPLETED'

    def test_process_order_failed_status(self, processor, mock_database, sample_order):
        mock_database.get_order.return_value = None

        with patch('processor.time.sleep'):
            with patch('processor.random.random', return_value=0.9):
                processor.process_order(sample_order)

        call_args = mock_database.update_order_status.call_args
        assert call_args[0][1] == 'FAILED'

    def test_process_order_database_error(self, processor, mock_database, sample_order):
        mock_database.get_order.return_value = None
        mock_database.insert_order.side_effect = Exception('Database connection failed')

        with pytest.raises(Exception) as exc_info:
            processor.process_order(sample_order)

        assert 'Database connection failed' in str(exc_info.value)

    def test_determine_final_status_distribution(self, processor):
        with patch('processor.random.random') as mock_random:
            mock_random.return_value = 0.7
            status = processor._determine_final_status()
            assert status == 'COMPLETED'

            mock_random.return_value = 0.85
            status = processor._determine_final_status()
            assert status == 'FAILED'

    def test_process_order_with_multiple_items(self, processor, mock_database):
        order = Order(
            orderId='123e4567-e89b-12d3-a456-426614174000',
            userId='223e4567-e89b-12d3-a456-426614174001',
            items=[
                {'productId': 'PROD-001', 'quantity': 2, 'price': 29.99},
                {'productId': 'PROD-002', 'quantity': 1, 'price': 49.99}
            ],
            totalAmount=109.97,
            status='PENDING'
        )

        mock_database.get_order.return_value = None

        with patch('processor.time.sleep'):
            with patch('processor.random.random', return_value=0.5):
                result = processor.process_order(order)

        assert result is True
        assert mock_database.insert_order.called
        call_args = mock_database.insert_order.call_args
        assert len(call_args[1]['items']) == 2
