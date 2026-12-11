# edge-collector — service Makefile.
#
# Run from anywhere with `make -C services/edge-collector <target>` (or from this directory).
# Standard targets (same names in every service): install lint format typecheck test
# build up down logs run (no contract: it only consumes). Tooling: uv only; every Python tool runs from uv.lock.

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
.PHONY: require-no-dev-stack help install lint lint-fix format typecheck test dev-pair dev-unpair build rebuild up down down-all restart \
	logs ps clean run

# Standalone stack (no host port: the box has no API). Its cloud is EDGE_CLOUD_URL (see .env.example).
COMPOSE := docker compose -f compose.yaml
APP     := edge-collector
UV_RUN  := uv run --frozen
# The dev stack (root make up) runs this service too; dev-pair puts a token into that container.
DEV_COMPOSE := docker compose -p pae-dev
DEV_API     ?= http://localhost:8000

help:
	@echo "edge-collector - make -C services/edge-collector <target>"
	@echo ""
	@echo "Develop (host, via uv):"
	@echo "  install          uv sync (creates .venv from uv.lock, incl. dev group)"
	@echo "  lint / lint-fix  ruff check src tests scripts / auto-fix"
	@echo "  format           ruff format + ruff --fix"
	@echo "  typecheck        pyright"
	@echo "  test             pytest, no Docker (includes the decode cases and the contract check)"
	@echo "  run              run the collector on the host (state in ./data, cloud EDGE_CLOUD_URL)"
	@echo ""
	@echo "Dev stack (root make up):"
	@echo "  dev-pair SITE=<id> | SITE_NAME='<name>' [AGGREGATOR=mock-modbus:502]  set the site to edge, pair, hand the box its token"
	@echo "  dev-unpair SITE=<id> | SITE_NAME='<name>'          unpair, remove the token, set the site back to cloud"
	@echo ""
	@echo "Containers (docker compose):"
	@echo "  build / rebuild  build the image (rebuild = no cache)"
	@echo "  up / down / restart / logs / ps / clean"
	@echo "  down-all         DESTRUCTIVE: down + delete volumes (the queue and plan cache), images, network"

# ---------------------------------------------------------------------------
# Develop
# ---------------------------------------------------------------------------
install:
	uv sync --frozen

lint:
	$(UV_RUN) ruff check src tests scripts

lint-fix:
	$(UV_RUN) ruff check --fix src tests scripts

format:
	$(UV_RUN) ruff format src tests scripts
	$(UV_RUN) ruff check --fix src tests scripts

typecheck:
	$(UV_RUN) pyright

test:
	$(UV_RUN) pytest $(or $(TEST_PATH),tests) -v --color=yes -rfE

run:
	PYTHONPATH=src EDGE_DATA_DIR=data $(UV_RUN) python -m edge_collector

# ---------------------------------------------------------------------------
# Dev stack: pair the dev stack's edge-collector with a site (backend-ot at DEV_API). The token goes
# straight from backend-ot into the container's /data/token, never to the terminal.
# ---------------------------------------------------------------------------
# SITE=<id> or SITE_NAME="<name>" picks the site.
SITE_ARG = $(if $(SITE),--site $(SITE),--site-name "$(SITE_NAME)")

dev-pair:
	@test -n "$(SITE)$(SITE_NAME)" || { echo "usage: make dev-pair SITE=<site id> | SITE_NAME='<name>' [AGGREGATOR=host:port]" >&2; exit 1; }
	@token=$$(uv run --no-project python scripts/dev_pair.py pair --api $(DEV_API) $(SITE_ARG) --aggregator $(or $(AGGREGATOR),mock-modbus:502)) \
		&& printf '%s' "$$token" | $(DEV_COMPOSE) exec -T $(APP) sh -c 'umask 077 && cat > /data/token'
	@echo "edge-collector: paired with site $(or $(SITE),$(SITE_NAME)); it starts collecting within a minute"

dev-unpair:
	@test -n "$(SITE)$(SITE_NAME)" || { echo "usage: make dev-unpair SITE=<site id> | SITE_NAME='<name>'" >&2; exit 1; }
	$(DEV_COMPOSE) exec -T $(APP) rm -f /data/token /data/poll-plan.json
	uv run --no-project python scripts/dev_pair.py unpair --api $(DEV_API) $(SITE_ARG)
	$(DEV_COMPOSE) restart $(APP)

# ---------------------------------------------------------------------------
# Containers
# ---------------------------------------------------------------------------
# The monorepo root takes priority: while its dev stack (compose project pae-dev) is running,
# this service already runs there. Run make down at the repo root before running it alone.
require-no-dev-stack:
	@if docker compose ls -q 2>/dev/null | grep -qx pae-dev; then \
		echo "edge-collector: the platform dev stack (pae-dev) is running; run 'make down' at the repo root first" >&2; \
		exit 1; \
	fi

build: require-no-dev-stack
	$(COMPOSE) build

rebuild: require-no-dev-stack
	$(COMPOSE) build --no-cache

up: require-no-dev-stack
	$(COMPOSE) up -d --build --wait

down:
	$(COMPOSE) down

# DESTRUCTIVE: also deletes this stack's data volume (the queue: unsent readings are lost), the
# images it uses and its network. down keeps the volume.
down-all:
	$(COMPOSE) down --volumes --rmi all --remove-orphans

restart: down up

logs:
	$(COMPOSE) logs -f $(APP)

ps:
	$(COMPOSE) ps

# Removes this project's containers and the images it built (volumes are kept).
clean:
	$(COMPOSE) down --rmi local
