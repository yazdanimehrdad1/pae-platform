# backend-ot — service Makefile.
#
# Run from anywhere with `make -C services/backend-ot <target>` (or from this directory).
# Standard targets (same names in every service): install lint format typecheck test
# test-integration build up down logs run contract. Service-specific: migrate seed-db-*.
# Tooling: uv only; every Python tool runs from uv.lock via `uv run --frozen`.

# ---------------------------------------------------------------------------
# Shell: POSIX sh everywhere. On Windows, GNU make would otherwise fall back to cmd.exe,
# so point it at Git for Windows' sh (8.3 path: make can't handle spaces in SHELL).
# Override with `make GIT_SH=/path/to/sh.exe` if Git lives elsewhere.
# ---------------------------------------------------------------------------
ifeq ($(OS),Windows_NT)
GIT_SH ?= $(firstword $(wildcard C:/PROGRA~1/Git/bin/sh.exe C:/PROGRA~1/Git/usr/bin/sh.exe $(LOCALAPPDATA)/Programs/Git/bin/sh.exe))
ifeq ($(GIT_SH),)
$(error Git for Windows sh.exe not found; pass GIT_SH=<path to sh.exe>)
endif
SHELL := $(GIT_SH)
# Stop Git-Bash rewriting container paths like /app into C:/Program Files/Git/app.
export MSYS_NO_PATHCONV := 1
export MSYS2_ARG_CONV_EXCL := *
endif
.SHELLFLAGS := -ec

.DEFAULT_GOAL := help
.PHONY: require-no-dev-stack help install lint lint-fix format typecheck test test-unit test-integration test-all contract postman \
	build rebuild up up-build down down-all restart logs ps shell health clean \
	run migrate apply-migration seed-db-mock-modbus seed-db-mock-modbus-edge seed-db-powerflow seed-db-ricu seed-bundle

# Standalone stack. Host ports: BACKEND_OT_HTTP_PORT / _POSTGRES_PORT / _REDIS_PORT (defaults
# 8000/5435/6380). The Modbus aggregator defaults to mock-modbus's host port via
# host.docker.internal; override with BACKEND_OT_AGGREGATOR_HOST / _PORT.
COMPOSE := docker compose -f compose.yaml
APP     := backend-ot
HTTP_PORT := $(or $(BACKEND_OT_HTTP_PORT),8000)
UV_RUN  := uv run --frozen

# Integration-test stack: one isolated compose project per worktree, so parallel agent
# worktrees never share (or tear down) each other's throwaway postgres/redis.
WORKTREE_ID  := $(shell basename "$(abspath $(CURDIR)/../..)" | tr 'A-Z' 'a-z' | tr -c 'a-z0-9\n' '-')
TEST_COMPOSE := docker compose -p backend-ot-test-$(WORKTREE_ID) -f compose.test.yaml

# config.py requires POSTGRES_PASSWORD at import time. Unit tests do no I/O, so any value
# works; a real value from the environment or .env still takes precedence.
UNIT_ENV := POSTGRES_PASSWORD=$${POSTGRES_PASSWORD:-unit-test} SCHEDULER_ENABLED=false

help:
	@echo "backend-ot — make -C services/backend-ot <target>"
	@echo ""
	@echo "Develop (host, via uv):"
	@echo "  install          uv sync (creates .venv from uv.lock, incl. dev group)"
	@echo "  lint / lint-fix  ruff check src tests (CI-enforced) / auto-fix"
	@echo "  format           black + ruff --fix on src/"
	@echo "  typecheck        mypy src (blocking)"
	@echo "  test             unit tests (fast, no Docker). TEST_PATH=... to narrow"
	@echo "  test-integration integration tests on a throwaway postgres+redis stack (Docker)"
	@echo "  test-all         test + test-integration"
	@echo "  run              run the API on the host (needs postgres+redis reachable)"
	@echo "  migrate          apply SQL migrations from the host"
	@echo "  contract         regenerate $(CONTRACT_FILE) (the OpenAPI spec)"
	@echo "  postman          write $(POSTMAN_FILE) (Postman collection from the OpenAPI spec)"
	@echo ""
	@echo "Containers (docker compose):"
	@echo "  build / rebuild  build the image (rebuild = no cache)"
	@echo "  up / up-build    start postgres, redis, app (up-build builds first)"
	@echo "  down / restart / logs / ps / shell / health / clean"
	@echo "  down-all         DESTRUCTIVE: down + delete volumes (postgres/redis data), images, network"
	@echo "  apply-migration  run migrations inside the running app container"
	@echo "  seed-db-mock-modbus  load the mock-modbus dev site (Alpha Solar Farm) into the running stack"
	@echo "  seed-db-mock-modbus-edge  load the edge-mode site on the same devices (Site With Edge Box)"
	@echo "  seed-db-powerflow SITE=2bess_1pv  load one of powerflow's simulated sites (dev stack only:"
	@echo "                   its devices read powerflow:502 on the compose network)"
	@echo "  seed-db-ricu     load the RICU site (RTAC aggregator 192.168.168.201 over a vpn cloud link,"
	@echo "                   flywheel read directly at 192.168.168.226)"
	@echo "  seed-bundle OUT=<dir>  copy the seeder + its contracts into <dir> (root cloud-seed-site)"

# ---------------------------------------------------------------------------
# Develop
# ---------------------------------------------------------------------------
install:
	uv sync --frozen

lint:
	$(UV_RUN) ruff check src tests tools

# B904 exception chaining is not auto-fixable and must be fixed by hand.
lint-fix:
	$(UV_RUN) ruff check --fix src tests tools

format:
	$(UV_RUN) black src
	$(UV_RUN) ruff check --fix src

# Blocking: mypy src must stay clean (config in pyproject [tool.mypy]).
typecheck:
	$(UV_RUN) mypy src

test:
	$(UNIT_ENV) $(UV_RUN) pytest $(or $(TEST_PATH),tests/unit) -v --color=yes -rfE

# Alias kept for muscle memory; `test` is the standard name.
test-unit: test

# Always tears the stack down; keeps pytest's exit code.
test-integration:
	@echo "Running integration tests (project backend-ot-test-$(WORKTREE_ID))..."
	@docker volume create backend-ot-uv-cache >/dev/null
	@status=0; PYTEST_TARGET=$(or $(TEST_PATH),tests/integration) $(TEST_COMPOSE) run --rm tests || status=$$?; \
		$(TEST_COMPOSE) down --remove-orphans >/dev/null 2>&1 || true; exit $$status

test-all: test test-integration

# Runs from src/ like the container does; config.py finds ../.env regardless of CWD.
run:
	cd src && API_RELOAD=true $(UV_RUN) python -m main

migrate:
	$(UV_RUN) python scripts/migrate_db.py

# Published contracts (contracts/ is the only directory shared between services): the HTTP API, and
# the decode test cases every copy of the Modbus decode logic must pass (the edge collector's too).
# Run after any route/model or decode change; `make test` fails while either is stale.
CONTRACT_FILE := ../../contracts/openapi/backend-ot.openapi.json
DECODE_CASES_FILE := ../../contracts/modbus/backend-ot.decode-cases.json
contract:
	$(UNIT_ENV) $(UV_RUN) python tools/export_openapi.py --output $(CONTRACT_FILE)
	$(UNIT_ENV) $(UV_RUN) python tools/export_decode_cases.py --output $(DECODE_CASES_FILE)

# Postman collection built from the same spec. Import it in Postman (Import > File); requests use
# the {{baseUrl}} collection variable (default http://localhost:8000). Rerun after route changes.
POSTMAN_FILE := postman/backend-ot.postman_collection.json
postman:
	$(UNIT_ENV) $(UV_RUN) python tools/export_postman.py --output $(POSTMAN_FILE)

# ---------------------------------------------------------------------------
# Containers
# ---------------------------------------------------------------------------
# The monorepo root takes priority: while its dev stack (compose project pae-dev) is running,
# this service already runs there. Run `make down` at the repo root before running it alone.
require-no-dev-stack:
	@if docker compose ls -q 2>/dev/null | grep -qx pae-dev; then \
		echo "backend-ot: the platform dev stack (pae-dev) is running; run 'make down' at the repo root first" >&2; \
		exit 1; \
	fi

build: require-no-dev-stack
	$(COMPOSE) build

rebuild: require-no-dev-stack
	$(COMPOSE) build --no-cache

# --wait blocks until postgres, redis and the app report healthy (migrations run in the
# app's entrypoint before uvicorn starts).
up: require-no-dev-stack
	$(COMPOSE) up -d --wait

up-build: require-no-dev-stack
	$(COMPOSE) up -d --build --wait

down:
	$(COMPOSE) down

# DESTRUCTIVE: also deletes this stack's data volumes, the images it uses (built and pulled)
# and its network. `down` keeps the volumes.
down-all:
	$(COMPOSE) down --volumes --rmi all --remove-orphans

restart:
	$(COMPOSE) restart

logs:
	$(COMPOSE) logs -f $(APP)

ps:
	$(COMPOSE) ps

shell:
	$(COMPOSE) exec $(APP) /bin/bash

health:
	@curl -fsS http://localhost:$(HTTP_PORT)/api/healthz && echo || echo "Service not responding"

# Removes this project's containers and the images it built (volumes are kept).
clean:
	$(COMPOSE) down --rmi local

apply-migration:
	$(COMPOSE) exec $(APP) python scripts/migrate_db.py

# tests/ and contracts/ are not shipped in the image, so copy the seed files in first —
# including the contracts the seeded devices/points are built from (seed_db.py imports both
# seeds, so the mock-modbus contract is copied for the powerflow seed too).
MOCK_MODBUS_CONTRACT := ../../contracts/modbus/mock-modbus.devices.json
seed-db-mock-modbus:
	$(COMPOSE) exec -T $(APP) mkdir -p /app/tests/seed_db
	$(COMPOSE) cp tests/seed_db/. $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(MOCK_MODBUS_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) exec -T $(APP) python tests/seed_db/seed_db.py mock-modbus

# The edge-mode site on the same mock-modbus devices (Site With Edge Box); the root's
# seed-edge-site also pairs the dev stack's edge-collector with it.
seed-db-mock-modbus-edge:
	$(COMPOSE) exec -T $(APP) mkdir -p /app/tests/seed_db
	$(COMPOSE) cp tests/seed_db/. $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(MOCK_MODBUS_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) exec -T $(APP) python tests/seed_db/seed_db.py mock-modbus-edge

# The RICU site (tests/seed_db/ricu_seed.py): its devices read the site's SEL RTAC through a vpn
# cloud link, the flywheel directly. seed_db.py imports every seed, so the mock-modbus contract
# is copied too.
seed-db-ricu:
	$(COMPOSE) exec -T $(APP) mkdir -p /app/tests/seed_db
	$(COMPOSE) cp tests/seed_db/. $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(MOCK_MODBUS_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) exec -T $(APP) python tests/seed_db/seed_db.py ricu

# One of powerflow's default sites, built from powerflow's published topology and register
# layout (both generated by `make -C services/powerflow contract`).
POWERFLOW_REGISTERS_CONTRACT := ../../contracts/modbus/powerflow.registers.json
POWERFLOW_SITES_CONTRACT := ../../contracts/powerflow/sites.json
seed-db-powerflow:
	@test -n "$(SITE)" || { echo "usage: make seed-db-powerflow SITE=<powerflow site, e.g. 2bess_1pv>"; exit 2; }
	$(COMPOSE) exec -T $(APP) mkdir -p /app/tests/seed_db
	$(COMPOSE) cp tests/seed_db/. $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(MOCK_MODBUS_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(POWERFLOW_REGISTERS_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) cp $(POWERFLOW_SITES_CONTRACT) $(APP):/app/tests/seed_db/
	$(COMPOSE) exec -T $(APP) python tests/seed_db/seed_db.py powerflow $(SITE)$(if $(filter 1,$(REPLACE)), --replace)

# The seeder and the contracts it reads, copied into OUT (a new or empty directory), for running
# the seed inside a backend-ot container elsewhere (tests/seed_db/run_in_container.sh). The root
# `make cloud-seed-site env=dev` ships it to the dev cloud VM; that caller and deploy/cloud refuse
# prod, which holds real client data.
seed-bundle:
	@test -n "$(OUT)" || { echo "usage: make seed-bundle OUT=<directory>"; exit 2; }
	mkdir -p "$(OUT)"
	cp -r tests/seed_db/. "$(OUT)/"
	cp $(MOCK_MODBUS_CONTRACT) $(POWERFLOW_REGISTERS_CONTRACT) $(POWERFLOW_SITES_CONTRACT) "$(OUT)/"
	find "$(OUT)" -name __pycache__ -prune -exec rm -rf {} +
