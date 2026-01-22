#!/bin/bash

echo "=================================="
echo "Event-Driven Order Processing System"
echo "=================================="
echo ""

if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed"
    exit 1
fi

if ! docker compose version &> /dev/null; then
    echo "Error: Docker Compose is not installed"
    exit 1
fi

echo "Starting all services..."
docker compose up --build

echo ""
echo "To stop: docker compose down"
echo "To remove volumes: docker compose down -v"
