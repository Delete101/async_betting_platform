.PHONY: test test-summary test-coverage \
	test-line-provider test-bet-maker test-line-provider-cov test-bet-maker-cov \
	bm-alembic-upgrade bm-alembic-downgrade bm-alembic-revision \
	bm-alembic-upgrade-docker bm-alembic-downgrade-docker bm-alembic-revision-docker

test: test-line-provider test-bet-maker

test-summary:
	@echo "================ line-provider tests ================"
	@if command -v pytest >/dev/null 2>&1; then \
		cd line-provider && PYTHONPATH=. pytest -ra tests; \
	else \
		echo "pytest not found locally -> running tests in python:3.10 container"; \
		docker run --rm -v "$$PWD/line-provider:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -ra tests"; \
	fi
	@echo "================= bet-maker tests ==================="
	@if command -v pytest >/dev/null 2>&1; then \
		cd bet-maker && PYTHONPATH=. pytest -ra tests; \
	else \
		echo "pytest not found locally -> running tests in python:3.10 container"; \
		docker run --rm -v "$$PWD/bet-maker:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -ra tests"; \
	fi

test-coverage: test-line-provider-cov test-bet-maker-cov

test-line-provider:
	@if command -v pytest >/dev/null 2>&1; then \
		cd line-provider && PYTHONPATH=. pytest -q tests; \
	else \
		echo "pytest not found locally -> running tests in python:3.10 container"; \
		docker run --rm -v "$$PWD/line-provider:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -q tests"; \
	fi

test-bet-maker:
	@if command -v pytest >/dev/null 2>&1; then \
		cd bet-maker && PYTHONPATH=. pytest -q tests; \
	else \
		echo "pytest not found locally -> running tests in python:3.10 container"; \
		docker run --rm -v "$$PWD/bet-maker:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -q tests"; \
	fi

test-line-provider-cov:
	@if command -v pytest >/dev/null 2>&1; then \
		cd line-provider && PYTHONPATH=. pytest -q --cov=app --cov-report=term-missing --cov-report=html:htmlcov tests; \
	else \
		echo "pytest not found locally -> running coverage in python:3.10 container"; \
		docker run --rm -v "$$PWD/line-provider:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -q --cov=app --cov-report=term-missing --cov-report=html:htmlcov tests"; \
	fi

test-bet-maker-cov:
	@if command -v pytest >/dev/null 2>&1; then \
		cd bet-maker && PYTHONPATH=. pytest -q --cov=app --cov-report=term-missing --cov-report=html:htmlcov tests; \
	else \
		echo "pytest not found locally -> running coverage in python:3.10 container"; \
		docker run --rm -v "$$PWD/bet-maker:/work" -w /work python:3.10-slim sh -lc "pip install --no-cache-dir -r requirements-dev.txt >/dev/null && PYTHONPATH=. pytest -q --cov=app --cov-report=term-missing --cov-report=html:htmlcov tests"; \
	fi

bm-alembic-upgrade:
	@if command -v alembic >/dev/null 2>&1; then \
		cd bet-maker && alembic upgrade head; \
	else \
		echo "alembic not found locally -> using docker compose"; \
		docker compose run --rm bet-maker alembic upgrade head; \
	fi

bm-alembic-downgrade:
	@if command -v alembic >/dev/null 2>&1; then \
		cd bet-maker && alembic downgrade -1; \
	else \
		echo "alembic not found locally -> using docker compose"; \
		docker compose run --rm bet-maker alembic downgrade -1; \
	fi

bm-alembic-revision:
	@[ -n "$(MSG)" ] || (echo "Usage: make bm-alembic-revision MSG='your message'"; exit 1)
	@if command -v alembic >/dev/null 2>&1; then \
		cd bet-maker && alembic revision --autogenerate -m "$(MSG)"; \
	else \
		echo "alembic not found locally -> using docker compose"; \
		docker compose run --rm bet-maker alembic revision --autogenerate -m "$(MSG)"; \
	fi

bm-alembic-upgrade-docker:
	docker compose run --rm bet-maker alembic upgrade head

bm-alembic-downgrade-docker:
	docker compose run --rm bet-maker alembic downgrade -1

bm-alembic-revision-docker:
	@[ -n "$(MSG)" ] || (echo "Usage: make bm-alembic-revision-docker MSG='your message'"; exit 1)
	docker compose run --rm bet-maker alembic revision --autogenerate -m "$(MSG)"
