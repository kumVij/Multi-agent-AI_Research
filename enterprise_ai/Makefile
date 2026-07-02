.PHONY: help install dev frontend test lint clean docker-up docker-down cli

# ── Default ───────────────────────────────────────────────────────────────────
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ── Setup ─────────────────────────────────────────────────────────────────────
install: ## Install production + dev dependencies
	python -m pip install --upgrade pip
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

# ── Run ───────────────────────────────────────────────────────────────────────
dev: ## Start FastAPI dev server
	python main.py

frontend: ## Start Streamlit frontend
	streamlit run frontend/app.py

cli: ## Run CLI research (usage: make cli TOPIC="LangGraph")
	python cli.py "$(TOPIC)"

# ── Quality ───────────────────────────────────────────────────────────────────
test: ## Run test suite
	pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage report
	pytest tests/ --cov=. --cov-report=html --cov-report=term-missing

lint: ## Run ruff linter
	ruff check .

lint-fix: ## Auto-fix lint issues
	ruff check . --fix

# ── Docker ────────────────────────────────────────────────────────────────────
docker-up: ## Start all services via Docker Compose
	docker compose up --build -d

docker-down: ## Stop all Docker services
	docker compose down

docker-logs: ## Tail Docker logs
	docker compose logs -f

# ── Cleanup ───────────────────────────────────────────────────────────────────
clean: ## Remove caches, runtime data, and build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov .coverage coverage.xml
	rm -rf dist build *.egg-info
	@echo "Cleaned."
