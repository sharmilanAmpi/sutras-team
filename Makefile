PROJECT := sutras-team
RUN := docker compose run --rm agents

.DEFAULT_GOAL := help

.PHONY: help build test lint shell down clean

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-12s\033[0m %s\n", $$1, $$2}'

build: ## Build (or rebuild) the agents image
	docker compose build

test: ## Run the test suite
	$(RUN) pytest

lint: ## Run ruff over src/ and tests/
	$(RUN) ruff check src tests

shell: ## Drop into a shell in the agents container
	$(RUN) bash

down: ## Stop and remove any running containers for this project
	docker compose down

clean: down ## down, plus remove the built image
	docker rmi $(PROJECT)-agents 2>/dev/null || true
