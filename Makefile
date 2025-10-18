.PHONY: help build up down logs shell db-shell migrate test clean

help:
	@echo "AWS Heimdall - Available commands:"
	@echo "  make build       - Build Docker images"
	@echo "  make up          - Start services"
	@echo "  make down        - Stop services"
	@echo "  make logs        - View application logs"
	@echo "  make shell       - Open shell in API container"
	@echo "  make db-shell    - Open PostgreSQL shell"
	@echo "  make migrate     - Run database migrations"
	@echo "  make test        - Run tests"
	@echo "  make clean       - Remove containers and volumes"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Services started. API available at http://localhost:8000"
	@echo "API docs at http://localhost:8000/docs"

down:
	docker-compose down

logs:
	docker-compose logs -f api

shell:
	docker-compose exec api /bin/bash

db-shell:
	docker-compose exec db psql -U heimdall -d heimdall

migrate:
	docker-compose exec api alembic upgrade head

test:
	docker-compose exec api pytest tests/ -v

clean:
	docker-compose down -v
	@echo "All containers and volumes removed"