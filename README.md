# Event-Driven Order Processing System

A production-ready microservices system demonstrating Event-Driven Architecture (EDA) using RabbitMQ for asynchronous order processing.

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [API Usage](#api-usage)
- [Testing](#testing)
- [Design Decisions](#design-decisions)
- [Event Flow](#event-flow)
- [Idempotency](#idempotency)

## Project Overview

This system implements a complete order processing workflow using event-driven architecture. It consists of two fully decoupled microservices that communicate exclusively through RabbitMQ message broker:

1. **Order API Service** (Node.js + Express) - Handles HTTP requests and publishes events
2. **Order Processor Service** (Python) - Consumes events and processes orders asynchronously

## Architecture

### High-Level Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────────┐
│              │         │              │         │                  │
│   Client     │────────▶│  Order API   │────────▶│    RabbitMQ      │
│              │  HTTP   │   Service    │  AMQP   │   (Exchange)     │
└──────────────┘         └──────────────┘         └────────┬─────────┘
                                                            │
                                                            │ Queue
                                                            │
                                                   ┌────────▼─────────┐
                                                   │                  │
                                                   │ Order Processor  │
                                                   │    Service       │
                                                   └────────┬─────────┘
                                                            │
                                                            ▼
                                                   ┌──────────────────┐
                                                   │   PostgreSQL     │
                                                   │    Database      │
                                                   └──────────────────┘
```

### Key Architectural Principles

- **Service Decoupling**: Services communicate only via events, no direct dependencies
- **Asynchronous Processing**: Order processing happens in the background
- **Reliability**: Persistent messages, durable queues, and manual acknowledgments
- **Idempotency**: Duplicate events are safely handled without side effects
- **Fault Tolerance**: Dead-letter queues for failed messages

## Technology Stack

### Languages & Frameworks
- **Order API Service**: Node.js 18 + Express.js
- **Order Processor Service**: Python 3.11

### Infrastructure
- **Message Broker**: RabbitMQ 3.12 with Management Plugin
- **Database**: PostgreSQL 15 with JSONB support
- **Containerization**: Docker + Docker Compose

### Libraries
- **Node.js**: `amqplib`, `uuid`, `express`, `winston`, `dotenv`
- **Python**: `pika`, `psycopg2-binary`, `python-dotenv`

### Testing
- **Node.js**: Jest + Supertest
- **Python**: Pytest

## Project Structure

```
my-event-driven-orders/
│
├── order-api-service/
│   ├── src/
│   │   ├── app.js                    # Express application entry point
│   │   ├── routes/orders.js          # Order endpoints and health check
│   │   ├── services/rabbitmq.js      # RabbitMQ connection and publishing
│   │   ├── utils/validator.js        # Request validation logic
│   │   └── utils/logger.js           # Winston logger configuration
│   ├── tests/
│   │   └── orders.test.js            # Jest test suite
│   ├── Dockerfile                     # Node.js service container
│   └── package.json                   # Node.js dependencies
│
├── order-processor-service/
│   ├── src/
│   │   ├── consumer.py               # RabbitMQ consumer entry point
│   │   ├── database.py               # PostgreSQL connection and queries
│   │   ├── models.py                 # Order data models
│   │   ├── processor.py              # Business logic for order processing
│   │   └── logger.py                 # Python logger configuration
│   ├── tests/
│   │   └── test_processor.py         # Pytest test suite
│   ├── Dockerfile                     # Python service container
│   └── requirements.txt               # Python dependencies
│
├── shared-contracts/
│   └── order-events.json             # Event schema documentation
│
├── db/
│   └── init.sql                      # Database schema and seed data
│
├── docker-compose.yml                # Service orchestration
├── .env.example                      # Environment variables template
└── README.md                         # This file
```

## Setup Instructions

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+

### Quick Start

1. **Clone the repository**:
   ```bash
   cd my-event-driven-orders
   ```

2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` if you need custom configuration (optional)

3. **Start all services**:
   ```bash
   docker-compose up --build
   ```

   This single command will:
   - Build both microservices
   - Start PostgreSQL with initialized schema
   - Start RabbitMQ with management interface
   - Start the Order API Service
   - Start the Order Processor Service

4. **Verify services are healthy**:
   ```bash
   # Check API health
   curl http://localhost:3000/health

   # Check RabbitMQ management UI
   # Open browser: http://localhost:15672 (guest/guest)
   ```

### Service Ports

| Service | Port | Description |
|---------|------|-------------|
| Order API | 3000 | HTTP REST API |
| PostgreSQL | 5432 | Database |
| RabbitMQ | 5672 | AMQP Protocol |
| RabbitMQ Management | 15672 | Web UI |

## API Usage

### Create Order

**Endpoint**: `POST /orders`

**Request Body**:
```json
{
  "userId": "550e8400-e29b-41d4-a716-446655440001",
  "items": [
    {
      "productId": "PROD-001",
      "quantity": 2,
      "price": 29.99
    },
    {
      "productId": "PROD-002",
      "quantity": 1,
      "price": 49.99
    }
  ]
}
```

**Success Response** (201 Created):
```json
{
  "orderId": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
  "status": "PENDING",
  "message": "Order received and processing started."
}
```

**Error Response** (400 Bad Request):
```json
{
  "error": "Validation failed",
  "details": [
    "userId must be a valid UUID",
    "items[0].quantity must be at least 1"
  ]
}
```

### cURL Examples

**Create order with single item**:
```bash
curl -X POST http://localhost:3000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "550e8400-e29b-41d4-a716-446655440001",
    "items": [
      {
        "productId": "LAPTOP-XPS15",
        "quantity": 1,
        "price": 1299.99
      }
    ]
  }'
```

**Create order with multiple items**:
```bash
curl -X POST http://localhost:3000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "550e8400-e29b-41d4-a716-446655440002",
    "items": [
      {
        "productId": "MOUSE-MX3",
        "quantity": 2,
        "price": 99.99
      },
      {
        "productId": "KEYBOARD-K95",
        "quantity": 1,
        "price": 199.99
      }
    ]
  }'
```

**Check API health**:
```bash
curl http://localhost:3000/health
```

### Seeded Users

The database comes with three pre-seeded users for testing:

| User ID | Email | Name |
|---------|-------|------|
| `550e8400-e29b-41d4-a716-446655440001` | john.doe@example.com | John Doe |
| `550e8400-e29b-41d4-a716-446655440002` | jane.smith@example.com | Jane Smith |
| `550e8400-e29b-41d4-a716-446655440003` | bob.wilson@example.com | Bob Wilson |

## Testing

### API Service Tests (Node.js)

```bash
cd order-api-service
npm install
npm test
```

**Test Coverage**:
- Valid order creation (201)
- Invalid payloads (400)
- Missing/invalid UUID
- Empty items array
- Invalid item properties
- Total amount calculation
- RabbitMQ publish verification
- Error handling (500)

### Processor Service Tests (Python)

```bash
cd order-processor-service
pip install -r requirements.txt
pytest tests/ -v
```

**Test Coverage**:
- Idempotent processing
- Status transitions (PROCESSING → COMPLETED/FAILED)
- Database error handling
- Order with multiple items
- Random outcome distribution

### Running Tests in Docker

```bash
# API Service
docker-compose run --rm order-api-service npm test

# Processor Service
docker-compose run --rm order-processor-service pytest tests/ -v
```

## Design Decisions

### 1. Event-Driven Architecture (EDA)

**Why**: Decouples services, enables scalability, and provides natural fault tolerance. If the processor is down, messages queue up and process when it recovers.

### 2. RabbitMQ Direct Exchange

**Why**: Provides precise routing with routing keys. Direct exchange is efficient and perfect for targeted message delivery to specific queues.

**Configuration**:
- Exchange: `order_events_exchange` (durable)
- Queue: `order_created_queue` (durable)
- Routing Key: `order.created`
- Dead Letter Queue: `order_created_dlq`

### 3. Manual Message Acknowledgment

**Why**: Ensures messages aren't lost if processing fails. The processor ACKs only after successful database persistence and processing.

### 4. Persistent Messages

**Why**: Messages survive RabbitMQ restarts, ensuring no order loss even during infrastructure failures.

### 5. Dead Letter Queue (DLQ)

**Why**: Poison messages (invalid format, repeated failures) are routed to DLQ for investigation rather than blocking the main queue.

### 6. PostgreSQL JSONB for Items

**Why**: Flexible schema for order items without separate tables. Efficient indexing and querying of JSON data.

### 7. No Direct Database Access from API

**Why**: Maintains service boundaries. API service focuses on validation and event publishing; processor owns data persistence.

### 8. Health Checks

**Why**: Docker Compose uses health checks to ensure services start in correct order and are ready before dependent services start.

### 9. Structured Logging

**Why**: JSON-formatted logs with context (orderId, userId) enable effective debugging and monitoring in production.

### 10. Simulated Processing Time

**Why**: Demonstrates asynchronous nature. Real-world processing includes payment verification, inventory checks, and external API calls.

## Event Flow

### Detailed Sequence

```
1. Client sends POST /orders
   │
   ▼
2. API validates request
   ├─ Invalid → Return 400
   └─ Valid → Continue
   │
   ▼
3. API generates orderId (UUID v4)
   │
   ▼
4. API calculates totalAmount
   │
   ▼
5. API publishes OrderCreated event to RabbitMQ
   │
   ▼
6. API returns 201 response immediately
   │
   ▼
7. RabbitMQ routes event to order_created_queue
   │
   ▼
8. Processor consumes event
   │
   ▼
9. Processor checks if order exists (idempotency)
   ├─ Exists → ACK and skip
   └─ New → Continue
   │
   ▼
10. Processor inserts order with status PROCESSING
    │
    ▼
11. Processor simulates work (1-3 seconds)
    │
    ▼
12. Processor determines final status
    ├─ 80% → COMPLETED
    └─ 20% → FAILED
    │
    ▼
13. Processor updates order status
    │
    ▼
14. Processor ACKs message to RabbitMQ
```

### Event Contract

**Event Type**: `OrderCreated`

**Schema**:
```json
{
  "eventType": "OrderCreated",
  "timestamp": "2024-01-15T10:30:45.123Z",
  "payload": {
    "orderId": "550e8400-e29b-41d4-a716-446655440000",
    "userId": "550e8400-e29b-41d4-a716-446655440001",
    "items": [
      {
        "productId": "PROD-001",
        "quantity": 2,
        "price": 29.99
      }
    ],
    "totalAmount": 59.98,
    "status": "PENDING"
  }
}
```

## Idempotency

### Why Idempotency Matters

In distributed systems, messages can be delivered multiple times due to:
- Network retries
- Consumer crashes after processing but before ACK
- RabbitMQ redelivery on connection loss

### Implementation

**Check Before Insert**:
```python
existing_order = self.db.get_order(order.orderId)
if existing_order:
    logger.info(f'Order {order.orderId} already exists, skipping')
    return True  # ACK the message, don't reprocess
```

**Result**: Processing the same event multiple times has no additional side effects. The first processing creates the order; subsequent deliveries are safely ignored.

### Testing Idempotency

1. Send duplicate events to RabbitMQ
2. Verify only one database record created
3. Verify both messages are ACKed
4. Check logs for "already exists, skipping" message

## Monitoring

### RabbitMQ Management UI

Access at `http://localhost:15672` (guest/guest)

**Monitor**:
- Queue depth (should be near zero under normal load)
- Message rates (publish/deliver/ack)
- Consumer status
- Connection health

### Database Queries

```sql
-- Check order status distribution
SELECT status, COUNT(*) FROM orders GROUP BY status;

-- Recent orders
SELECT id, user_id, status, created_at, updated_at
FROM orders
ORDER BY created_at DESC
LIMIT 10;

-- Orders by user
SELECT id, status, total_amount, created_at
FROM orders
WHERE user_id = '550e8400-e29b-41d4-a716-446655440001'
ORDER BY created_at DESC;
```

### Logs

```bash
# API Service logs
docker-compose logs -f order-api-service

# Processor Service logs
docker-compose logs -f order-processor-service

# All services
docker-compose logs -f
```

## Troubleshooting

### Service Won't Start

**Check dependencies**:
```bash
docker-compose ps
```

All services should show "healthy" status.

### Messages Not Processing

1. Check RabbitMQ connection: http://localhost:15672
2. Verify queue has consumer
3. Check processor logs: `docker-compose logs order-processor-service`

### Database Connection Issues

```bash
# Connect to database
docker-compose exec postgres psql -U postgres -d ordersdb

# List tables
\dt

# Check orders
SELECT * FROM orders LIMIT 5;
```

## Cleanup

```bash
# Stop all services
docker-compose down

# Remove volumes (deletes data)
docker-compose down -v

# Remove images
docker-compose down --rmi all -v
```

## Production Considerations

For production deployment, consider:

1. **Authentication**: Add JWT/API keys to Order API
2. **Rate Limiting**: Prevent abuse of order endpoint
3. **Monitoring**: Integrate Prometheus/Grafana
4. **Logging**: Ship logs to ELK or similar
5. **Secrets Management**: Use Vault or cloud provider secrets
6. **Scaling**: Run multiple processor instances
7. **Database Pooling**: Configure connection pools
8. **Circuit Breakers**: Add resilience patterns
9. **Message TTL**: Set expiration for old messages
10. **Backup Strategy**: Automated database backups

## License

MIT

## Author

Built for Event-Driven Architecture assessment
