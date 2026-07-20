.PHONY: dev migrate test lint schema

dev:
	docker compose up --build

migrate:
	docker compose run --rm api python manage.py migrate

test:
	docker compose run --rm api pytest

lint:
	docker compose run --rm api ruff check .
	cd frontend && npm run lint

schema:
	docker compose run --rm api python manage.py spectacular --file openapi.yaml --validate

