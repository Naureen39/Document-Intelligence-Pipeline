.PHONY: up down logs test

up:
	cp -n .env.example .env
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

test:
	pip install -r requirements.txt -r requirements-dev.txt
	python -m pytest -q
