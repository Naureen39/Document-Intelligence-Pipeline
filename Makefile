.PHONY: up down logs lint test

up:
	cp -n .env.example .env
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

lint:
	ruff check .

test:
	pip install -r requirements.txt -r requirements-dev.txt
	python -m pytest -q
