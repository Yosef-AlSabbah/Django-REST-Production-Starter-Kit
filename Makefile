# Files created in the development containers belong to the current user.
export DEV_UID := $(shell id -u)
export DEV_GID := $(shell id -g)

DEV := docker compose -f docker-compose.dev.yml
PROD := docker compose -f docker-compose.yml

.DEFAULT_GOAL := help
.PHONY: help up down logs shell migrate migrations superuser test lint format schema \
	env prod-up prod-down prod-logs backup

help: ## List the available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

# Development

up: ## Build and start the development stack
	$(DEV) up --build --detach --wait

down: ## Stop the development stack
	$(DEV) down

logs: ## Follow the development logs
	$(DEV) logs --follow

shell: ## Open a shell in the web container
	$(DEV) exec web bash

migrations: ## Create migrations for model changes
	$(DEV) exec web python manage.py makemigrations

migrate: ## Apply migrations
	$(DEV) exec web python manage.py migrate

superuser: ## Create an administrator
	$(DEV) exec web python manage.py createsuperuser

test: ## Run the test suite
	$(DEV) exec web pytest

lint: ## Check style and formatting
	$(DEV) exec web sh -c "ruff check . && ruff format --check ."

format: ## Format the code
	$(DEV) exec web sh -c "ruff check --fix . && ruff format ."

schema: ## Write the OpenAPI schema to openapi.yml
	$(DEV) exec -T web python manage.py spectacular --api-version v1 \
		--validate --fail-on-warn > openapi.yml

# Production

env: ## Create .env with random secrets
	python3 scripts/create_env.py

prod-up: ## Build and start the production stack
	$(PROD) up --build --detach --wait

prod-down: ## Stop the production stack
	$(PROD) down

backup: ## Back up the production database and uploads
	scripts/backup.sh

prod-logs: ## Follow the production logs
	$(PROD) logs --follow
