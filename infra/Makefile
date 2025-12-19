# SIGNALFRACTURE Build and Deployment Makefile
# Ultra-high complexity, zero-tolerance for dead code or stubs

.PHONY: all build up down clean test lint format docker-build docker-push deploy dev prod logs monitor

# Environment variables
DOCKER_REGISTRY ?= localhost:5000
IMAGE_TAG ?= latest
ENVIRONMENT ?= development

# Default target
all: clean build test

# Development workflow
dev: up logs

# Production deployment
prod: docker-build docker-push deploy

# Build all services
build:
	@echo "Building SIGNALFRACTURE backend..."
	cd ../backend && pip install -r requirements.txt
	@echo "Building SIGNALFRACTURE DSL compiler..."
	cd ../dsl/sfl && npm install && npm run build
	@echo "Building SIGNALFRACTURE frontend..."
	cd ../frontend && npm install && npm run build

# Docker operations
docker-build:
	@echo "Building Docker images..."
	docker build -f infra/Dockerfile.backend -t $(DOCKER_REGISTRY)/signalfracture-backend:$(IMAGE_TAG) .
	docker build -f infra/Dockerfile.frontend -t $(DOCKER_REGISTRY)/signalfracture-frontend:$(IMAGE_TAG) .
	docker build -f infra/Dockerfile.dsl -t $(DOCKER_REGISTRY)/signalfracture-dsl:$(IMAGE_TAG) .

docker-push:
	@echo "Pushing Docker images..."
	docker push $(DOCKER_REGISTRY)/signalfracture-backend:$(IMAGE_TAG)
	docker push $(DOCKER_REGISTRY)/signalfracture-frontend:$(IMAGE_TAG)
	docker push $(DOCKER_REGISTRY)/signalfracture-dsl:$(IMAGE_TAG)

# Docker Compose operations
up:
	@echo "Starting SIGNALFRACTURE services..."
	docker-compose -f infra/docker-compose.yml up -d
	@echo "Waiting for services to be ready..."
	@sleep 30
	@echo "Services started successfully"

down:
	@echo "Stopping SIGNALFRACTURE services..."
	docker-compose -f infra/docker-compose.yml down

logs:
	docker-compose -f infra/docker-compose.yml logs -f

# Database operations
db-init:
	@echo "Initializing database..."
	docker-compose -f infra/docker-compose.yml exec postgres psql -U signalfracture -d signalfracture -f /docker-entrypoint-initdb.d/init.sql

db-migrate:
	@echo "Running database migrations..."
	cd ../backend && alembic upgrade head

db-reset:
	@echo "Resetting database..."
	docker-compose -f infra/docker-compose.yml down -v
	docker-compose -f infra/docker-compose.yml up -d postgres
	@sleep 10
	make db-init

# Testing
test:
	@echo "Running backend tests..."
	cd ../backend && pytest tests/ -v --cov=backend --cov-report=html --cov-report=term
	@echo "Running DSL tests..."
	cd ../dsl/sfl && npm test -- --coverage
	@echo "Running frontend tests..."
	cd ../frontend && npm test -- --coverage --watchAll=false

test-backend:
	cd ../backend && pytest tests/ -v --cov=backend --cov-report=html

test-dsl:
	cd ../dsl/sfl && npm test -- --coverage

test-frontend:
	cd ../frontend && npm test -- --coverage --watchAll=false

test-integration:
	@echo "Running integration tests..."
	docker-compose -f infra/docker-compose.yml exec backend pytest tests/test_integration.py -v

# Code quality
lint:
	@echo "Linting backend..."
	cd ../backend && flake8 backend/ tests/ && black --check backend/ tests/ && isort --check-only backend/ tests/
	@echo "Linting DSL..."
	cd ../dsl/sfl && npm run lint
	@echo "Linting frontend..."
	cd ../frontend && npm run lint

format:
	@echo "Formatting backend..."
	cd ../backend && black backend/ tests/ && isort backend/ tests/
	@echo "Formatting DSL..."
	cd ../dsl/sfl && npm run format
	@echo "Formatting frontend..."
	cd ../frontend && npm run format

# Development tools
run-backend:
	cd ../backend && uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	cd ../frontend && npm start

run-dsl:
	cd ../dsl/sfl && npm run dev

# Simulation operations
run-simulation:
	@echo "Running SIGNALFRACTURE simulation..."
	curl -X POST http://localhost:8000/scenario/run \
		-H "Content-Type: application/json" \
		-d @../examples/simulation_scenario.json

run-sfl:
	@echo "Compiling SFL scenario..."
	curl -X POST http://localhost:8000/sfl/compile \
		-H "Content-Type: application/json" \
		-d @../examples/example.sfl

# Monitoring
monitor:
	@echo "Opening monitoring dashboards..."
	@echo "Grafana: http://localhost:3002 (admin/signalfracture)"
	@echo "Prometheus: http://localhost:9090"
	@echo "Backend API: http://localhost:8000/docs"
	@echo "Frontend: http://localhost:3000"

# Cleanup
clean:
	@echo "Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name node_modules -prune -exec rm -rf {} +
	find . -type d -name dist -exec rm -rf {} +
	find . -type d -name build -exec rm -rf {} +
	find . -name "*.pyc" -delete
	find . -name "*.pyo" -delete
	find . -name ".coverage" -delete
	find . -name "coverage.xml" -delete
	docker system prune -f

clean-all: clean
	docker-compose -f infra/docker-compose.yml down -v
	docker system prune -a -f --volumes

# Deployment
deploy:
	@echo "Deploying to $(ENVIRONMENT) environment..."
	@if [ "$(ENVIRONMENT)" = "production" ]; then \
		kubectl apply -f infra/k8s/; \
		kubectl rollout restart deployment/signalfracture-backend; \
		kubectl rollout restart deployment/signalfracture-frontend; \
		kubectl rollout restart deployment/signalfracture-dsl; \
	else \
		echo "Environment $(ENVIRONMENT) not supported for deployment"; \
		exit 1; \
	fi

# Development helpers
setup-dev:
	@echo "Setting up development environment..."
	# Install Python dependencies
	cd ../backend && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt
	# Install Node.js dependencies
	cd ../dsl/sfl && npm install
	cd ../frontend && npm install
	# Setup pre-commit hooks
	pre-commit install
	@echo "Development environment setup complete"

install-hooks:
	pre-commit install
	pre-commit run --all-files

# Performance profiling
profile-backend:
	cd ../backend && python -m cProfile -o profile.prof -s cumtime backend/app.py
	snakeviz profile.prof

profile-simulation:
	cd ../backend && python -c "
import cProfile
from backend.simulation.cycle_engine import CycleEngine
engine = CycleEngine()
cProfile.run('engine.run_simulation(scenario_id=\"test\", steps=100)', 'simulation.prof')
"
	snakeviz simulation.prof

# Documentation
docs:
	@echo "Generating documentation..."
	cd ../backend && sphinx-build docs/ docs/_build/
	cd ../dsl/sfl && npm run docs
	cd ../frontend && npm run docs

docs-serve:
	cd ../backend/docs/_build && python -m http.server 8080

# Security scanning
security-scan:
	@echo "Running security scans..."
	cd ../backend && safety check
	cd ../dsl/sfl && npm audit
	cd ../frontend && npm audit
	trivy image $(DOCKER_REGISTRY)/signalfracture-backend:$(IMAGE_TAG)
	trivy image $(DOCKER_REGISTRY)/signalfracture-frontend:$(IMAGE_TAG)
	trivy image $(DOCKER_REGISTRY)/signalfracture-dsl:$(IMAGE_TAG)

# Load testing
load-test:
	@echo "Running load tests..."
	artillery run infra/load-test.yml --output report.json
	artillery report report.json

# Backup and restore
backup:
	@echo "Creating backup..."
	docker-compose -f infra/docker-compose.yml exec postgres pg_dump -U signalfracture signalfracture > backup_$(shell date +%Y%m%d_%H%M%S).sql

restore:
	@echo "Restoring from backup..."
	docker-compose -f infra/docker-compose.yml exec -T postgres psql -U signalfracture signalfracture < $(BACKUP_FILE)

# Metrics and analytics
metrics:
	@echo "Collecting metrics..."
	docker-compose -f infra/docker-compose.yml exec backend python -c "
from backend.analytics.misalignment_index_engine import MisalignmentIndexEngine
engine = MisalignmentIndexEngine()
metrics = engine.compute_global_metrics()
print('Global Misalignment Metrics:', metrics)
"

# Help
help:
	@echo "SIGNALFRACTURE Build and Deployment Makefile"
	@echo ""
	@echo "Development:"
	@echo "  dev           Start development environment"
	@echo "  run-backend   Run backend server"
	@echo "  run-frontend  Run frontend development server"
	@echo "  run-dsl       Run DSL compiler"
	@echo ""
	@echo "Testing:"
	@echo "  test          Run all tests"
	@echo "  test-backend  Run backend tests only"
	@echo "  test-dsl      Run DSL tests only"
	@echo "  test-frontend Run frontend tests only"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint          Run all linters"
	@echo "  format        Format all code"
	@echo ""
	@echo "Docker:"
	@echo "  up            Start all services"
	@echo "  down          Stop all services"
	@echo "  logs          Show service logs"
	@echo ""
	@echo "Database:"
	@echo "  db-init       Initialize database"
	@echo "  db-migrate    Run migrations"
	@echo "  db-reset      Reset database"
	@echo ""
	@echo "Production:"
	@echo "  prod          Build and deploy to production"
	@echo "  deploy        Deploy to Kubernetes"
	@echo ""
	@echo "Maintenance:"
	@echo "  clean         Clean build artifacts"
	@echo "  backup        Create database backup"
	@echo "  monitor       Open monitoring dashboards"
