# pae-platform — monorepo root Makefile.
#
# Two jobs, nothing else:
#   1. the DEV stack: every service together (deploy/compose/dev.yaml);
#   2. fan standard targets out to services: `make test` runs `make -C services/<svc> test`
#      for every service; `make test svc=backend-ot` narrows it to one.
# Service logic lives in each service's own Makefile — never here.

# ---------------------------------------------------------------------------
# Shell: POSIX sh everywhere (Git for Windows' sh on Windows; 8.3 path, no spaces).
# ---------------------------------------------------------------------------
ifeq ($(OS),Windows_NT)
GIT_SH ?= $(firstword $(wildcard C:/PROGRA~1/Git/bin/sh.exe C:/PROGRA~1/Git/usr/bin/sh.exe $(LOCALAPPDATA)/Programs/Git/bin/sh.exe))
ifeq ($(GIT_SH),)
$(error Git for Windows sh.exe not found; pass GIT_SH=<path to sh.exe>)
endif
SHELL := $(GIT_SH)
export MSYS_NO_PATHCONV := 1
export MSYS2_ARG_CONV_EXCL := *
endif
.SHELLFLAGS := -ec

.DEFAULT_GOAL := help

# Every service under services/. A new service is added here (the new-service skill does it).
SERVICES := backend-ot mock-modbus web-plusdas powerflow mobile-plusdas intelli-gateway edge-mux optimizer
# `svc=<name>` narrows fan-out targets and dev-stack targets to one service.
TARGET_SERVICES := $(or $(svc),$(SERVICES))

# DEV stack. The root .env (optional, see .env.example) holds host-port overrides only
# (plain KEY=VALUE lines), so make can read it too: targets like `e2e` then see the same ports.
-include .env
DEV_COMPOSE := docker compose -f $(CURDIR)/deploy/compose/dev.yaml $(if $(wildcard .env),--env-file $(CURDIR)/.env)

FANOUT_TARGETS := install lint format typecheck test test-integration build contract
# Cloud environments dev and prod (deploy/PLAN.md): delegated to deploy/cloud/Makefile, always with env=prod|dev.
CLOUD_TARGETS := infra-up admin-password ssh ui host-setup deploy status stats backup vm-state cloud-pause cloud-resume cloud-down
.PHONY: help cloud-up cloud-seed-site up down down-all stop-all restart logs ps seed seed-mock-modbus seed-edge-site seed-ricu seed-2bess-1pv seed-ai-2bess-1pv create-user set-password disable-user enable-user seed-powerflow-site e2e e2e-2bess-1pv e2e-auth mobile-dev check check-boundaries contracts-check hooks $(CLOUD_TARGETS) $(FANOUT_TARGETS)

help:
	@echo "pae-platform — monorepo root"
	@echo ""
	@echo "Dev stack (all services on one network; mock-modbus included, DEV-ONLY):"
	@echo "  up [svc=...]       RESET: stop every platform container (dev stack + any service started"
	@echo "                     on its own), then build + start everything (or one service and its"
	@echo "                     deps) and wait for healthy"
	@echo "  down               stop every platform container, both modes (volumes kept)."
	@echo "                     Run it before starting a single service with make -C services/<svc> up"
	@echo "  down-all           DESTRUCTIVE: stop every platform container AND delete their volumes"
	@echo "                     (postgres/redis data, incl. powerflow's sites/maps/profile edits),"
	@echo "                     images (built and pulled) and networks"
	@echo "  restart / ps / logs [svc=...]"
	@echo "  seed-mock-modbus   seed backend-ot with the mock-modbus site (Alpha Solar Farm), built"
	@echo "                     from mock-modbus's contract"
	@echo "  seed-edge-site     seed Site With Edge Box (edge mode, the same mock-modbus devices) and"
	@echo "                     pair the dev stack's edge-mux with it"
	@echo "  seed-ricu          seed backend-ot with the RICU site (RTAC aggregator + flywheel)"
	@echo "  seed-2bess-1pv     seed backend-ot with powerflow's 2bess_1pv site as a real site (site,"
	@echo "                     devices, register maps, SLD from powerflow's contracts), then make it"
	@echo "                     powerflow's active site and start it"
	@echo "  seed-powerflow-site SITE=<site>  the same for any powerflow default site"
	@echo "  e2e                check backend-ot is polling mock-modbus and agrees with the contract"
	@echo "  e2e-2bess-1pv      check backend-ot's readings of 2bess_1pv agree with powerflow"
	@echo "  e2e-auth           check backend-ot refuses every call without a valid token, and nginx's login gate"
	@echo "  seed-ai-2bess-1pv  the AI assistant's knowledge for 2bess_1pv (needs its AI site profile approved)"
	@echo "  (logins: admin@plusdas.local / admin-password and demo@plusdas.local / demo-password, created by make up)"
	@echo "  create-user EMAIL=... [ROLE=engineer|site_admin|super_admin] [DISPLAY_NAME=...]  (asks for the password)"
	@echo "  set-password / disable-user / enable-user EMAIL=..."
	@echo ""
	@echo "Mobile app on a phone (Expo Go, same Wi-Fi):"
	@echo "  mobile-dev         start the stack and seed 2bess_1pv only if needed (no reset), print the"
	@echo "                     phone checks, then start Metro: scan its QR code, nothing to type"
	@echo ""
	@echo "Per service (runs in every service, or svc=<name>): $(FANOUT_TARGETS)"
	@echo "  check              lint + typecheck + test for every service, then check-boundaries + contracts-check"
	@echo "                     (stage regenerated contracts first)"
	@echo "  check-boundaries   no cross-service imports/paths; mock-modbus in no production manifest"
	@echo "  contracts-check    regenerate every contract; fail if contracts/ differs from the index"
	@echo "                     and if the services' audit log shapes (AuditEvent) differ"
	@echo "  hooks              enable the repo's git hooks (.githooks/pre-commit)"
	@echo ""
	@echo "Cloud environments (env=prod: pae-platform-prod, env=dev: pae-development; see deploy/PLAN.md):"
	@echo "  infra-up env=...   create or complete that environment's GCP infrastructure (idempotent)"
	@echo "  admin-password env=...  the first admin's login and first password (from Secret Manager)"
	@echo "  set-password env=... EMAIL=...  set a user's password on that VM (recovery, no login needed)"
	@echo "  ssh env=...        shell on that environment's VM through IAP"
	@echo "  ui env=...         that environment's UI through an IAP tunnel on http://localhost:8080"
	@echo "  host-setup env=... one-time VM setup (data disk, Docker, Ops Agent, backup timer)"
	@echo "  deploy env=... [RELEASE=<sha>]  deploy a release (default: newest origin/main)"
	@echo "  status / logs [svc=] / stats / backup  env=...   what runs, logs, CPU+memory, dump DBs now"
	@echo "  cloud-seed-site env=dev SITE=<site>  load a powerflow simulated site into dev (never prod)"
	@echo "  cloud-up env=... [SITE=<site>|none]  build the whole environment and deploy main (dev also"
	@echo "                     loads SITE, default 2bess_1pv)"
	@echo "  cloud-pause env=... / cloud-resume env=...  back up and stop the VM / start it again"
	@echo "  vm-state env=...   RUNNING, TERMINATED (paused), ... or absent (torn down)"
	@echo "  cloud-down env=... CONFIRM=<env> [KEEP_BACKUPS=no] [SKIP_BACKUP=yes]  back up, then delete the VM, disks,"
	@echo "                     snapshots and addresses; cloud-up builds it again"
	@echo ""
	@echo "Services: $(SERVICES)"
	@echo "Standalone: make -C services/<svc> <target>   (see each service's CLAUDE.md)"

# ---------------------------------------------------------------------------
# Dev stack
# ---------------------------------------------------------------------------
# Compose service names match service directory names by convention, so svc=<name>
# works for both the fan-out targets and the dev stack.
# The root takes priority: `up` always starts from a clean slate, so whatever was running
# (the dev stack, or services started on their own) is stopped first. Running a single service
# on its own is the exception: `make down` here first (the service Makefiles refuse to start
# while the dev stack is up). Volumes are always kept.
up: stop-all
	$(DEV_COMPOSE) up -d --build --wait $(svc)

down: stop-all

# DESTRUCTIVE clean slate: every platform stack (dev stack + each service's standalone stack,
# through that service's own `down-all`) loses its containers, data volumes, images and
# network. The next `make up` re-pulls/rebuilds images and starts with empty databases (seed-*
# again). Not touched: other Docker projects, the *-test-* stacks and the external
# backend-ot-uv-cache / powerflow-uv-cache volumes.
down-all:
	@echo "==> dev stack (pae-dev): down, deleting volumes, images, network"
	@$(DEV_COMPOSE) down --volumes --rmi all --remove-orphans
	@for service in $(SERVICES); do \
		echo "==> $$service (standalone): down-all"; \
		$(MAKE) -s --no-print-directory -C "services/$$service" down-all; \
	done

# Every platform container: the dev stack, then each service's standalone stack via that
# service's own `down` (the root never touches a service's compose file directly). Other
# Docker projects, including the integration-test stacks (backend-ot-test-*, powerflow-test-*),
# are left alone.
stop-all:
	@echo "==> dev stack (pae-dev): down"
	@$(DEV_COMPOSE) down --remove-orphans
	@for service in $(SERVICES); do \
		echo "==> $$service (standalone): down"; \
		$(MAKE) -s --no-print-directory -C "services/$$service" down; \
	done

restart:
	$(DEV_COMPOSE) restart $(svc)

ps:
	$(DEV_COMPOSE) ps

# `make logs` follows the local dev stack; `make logs env=dev|prod` shows a cloud VM's last lines.
logs:
	@if [ -n "$(env)" ]; then $(MAKE) --no-print-directory -C deploy/cloud logs env=$(env) svc=$(svc); \
	else $(DEV_COMPOSE) logs -f $(svc); fi

# backend-ot's own seed targets, pointed at the dev stack instead of its standalone stack.
seed:
	@echo "make seed was renamed: make seed-mock-modbus (the mock-modbus site) or"
	@echo "make seed-2bess-1pv (powerflow's 2bess_1pv site)"; exit 2

seed-mock-modbus:
	$(MAKE) -C services/backend-ot seed-db-mock-modbus COMPOSE="$(DEV_COMPOSE)"

# The edge-mode site: the same mock-modbus devices as Alpha Solar Farm, read by the dev stack's
# edge-mux (the box) instead of the cloud poller. Seeding again changes nothing; pairing
# again gives the box a new token.
EDGE_SITE_NAME := Site With Edge Box
seed-edge-site:
	$(MAKE) -C services/backend-ot seed-db-mock-modbus-edge COMPOSE="$(DEV_COMPOSE)"
	@$(WITH_DEV_TOKEN) $(MAKE) -C services/edge-mux dev-pair SITE_NAME="$(EDGE_SITE_NAME)"

# The RICU site: 14 devices read from the site's SEL RTAC (192.168.168.201, a vpn cloud link) and
# the flywheel read directly (192.168.168.226). The dev stack can't reach either, so its devices
# show comms errors here. Seeding again changes nothing.
seed-ricu:
	$(MAKE) -C services/backend-ot seed-db-ricu COMPOSE="$(DEV_COMPOSE)"

# Seed one of powerflow's default sites into backend-ot, then make it powerflow's active site
# and run it, so backend-ot polls the layout it was seeded with. Each site gets its own target.
POWERFLOW_API := http://localhost:$(or $(POWERFLOW_HTTP_PORT),8020)/api
seed-powerflow-site:
	@test -n "$(SITE)" || { echo "usage: make seed-powerflow-site SITE=<powerflow site>"; exit 2; }
	@curl -fsS -o /dev/null $(POWERFLOW_API)/health || { \
		echo "powerflow isn't reachable at $(POWERFLOW_API): run make up first"; exit 1; }
	$(MAKE) -C services/backend-ot seed-db-powerflow SITE=$(SITE) COMPOSE="$(DEV_COMPOSE)" REPLACE=$(REPLACE)
	curl -fsS -o /dev/null -X POST $(POWERFLOW_API)/sim/stop
	curl -fsS -o /dev/null -X POST $(POWERFLOW_API)/sites/$(SITE)/activate
	curl -fsS -o /dev/null -X POST $(POWERFLOW_API)/sim/start
	@echo "powerflow is running $(SITE); backend-ot polls it at powerflow:502"

seed-2bess-1pv:
	$(MAKE) seed-powerflow-site SITE=2bess_1pv REPLACE=$(REPLACE)

# The AI assistant's engineer knowledge for 2bess_1pv (ratings, point guides, documents, site
# prompts), in intelli-gateway. Needs the site seeded and its AI profile approved first.
seed-ai-2bess-1pv:
	$(MAKE) -C services/intelli-gateway seed-knowledge SEED=powerflow_2bess_1pv COMPOSE="$(DEV_COMPOSE)" SITE="$(SITE)"

# PlusDAS user accounts, kept by intelli-gateway (no self-signup), in the dev stack.
# set-password env=dev|prod sets it on that cloud's VM instead (deploy/cloud/Makefile).
USER_TARGETS := create-user set-password disable-user enable-user
$(USER_TARGETS):
	@if [ -n "$(env)" ]; then \
		test "$@" = set-password || { echo "$@ runs in the dev stack only (no env=); in the cloud use the Users page" >&2; exit 2; }; \
		$(MAKE) --no-print-directory -C deploy/cloud set-password env="$(env)" EMAIL="$(EMAIL)"; \
	else \
		$(MAKE) -C services/intelli-gateway $@ COMPOSE="$(DEV_COMPOSE)" EMAIL="$(EMAIL)" ROLE="$(ROLE)" DISPLAY_NAME="$(DISPLAY_NAME)"; \
	fi

# backend-ot needs an access token on every route but its health checks. For the dev stack's
# scripts: a 5-minute one as its bootstrap super admin, minted by intelli-gateway (local only),
# exported as BACKEND_OT_TOKEN inside the recipe (never on the command line make prints).
DEV_ADMIN_EMAIL := admin@plusdas.local
WITH_DEV_TOKEN = export BACKEND_OT_TOKEN="$$($(MAKE) -s --no-print-directory -C services/intelli-gateway access-token COMPOSE="$(DEV_COMPOSE)" EMAIL=$(DEV_ADMIN_EMAIL))" &&

# E2E against the running dev stack: backend-ot polls mock-modbus and agrees with the contract.
E2E_API := http://localhost:$(or $(BACKEND_OT_HTTP_PORT),8000)/api
e2e:
	@$(WITH_DEV_TOKEN) uv run --no-project python scripts/e2e/check_backend_reads_mock.py --api $(E2E_API)

# E2E: backend-ot's readings of a seeded powerflow site agree with powerflow's HTTP device view.
e2e-2bess-1pv:
	@$(WITH_DEV_TOKEN) uv run --no-project python scripts/e2e/check_backend_reads_powerflow.py --api $(E2E_API) \
		--powerflow-api $(POWERFLOW_API) --site 2bess_1pv

# E2E: backend-ot answers 401 to every contract route without a valid token (forged ones too),
# and nginx lets a logged-in browser through, hides the token exchange, refuses cross-site changes.
WEB_URL := http://localhost:$(or $(WEB_PLUSDAS_HTTP_PORT),5173)
e2e-auth:
	@$(WITH_DEV_TOKEN) uv run --no-project python scripts/e2e/check_auth.py --api http://localhost:$(or $(BACKEND_OT_HTTP_PORT),8000) --web $(WEB_URL)

# Mobile app against the dev stack (scripts/mobile/dev.py, HTTP only). mobile-dev never resets a
# running stack: it starts it only when backend-ot doesn't answer, and seeds only a missing site.
MOBILE_DEV := $(WITH_DEV_TOKEN) uv run --no-project python scripts/mobile/dev.py --api $(E2E_API) --powerflow-api $(POWERFLOW_API)
mobile-dev:
	@$(MOBILE_DEV) wait --timeout 3 2>/dev/null || { \
		echo "==> dev stack isn't running: starting it (make up)"; \
		$(MAKE) --no-print-directory up && $(MOBILE_DEV) wait; }
	@$(MOBILE_DEV) has-demo-site || { \
		echo "==> powerflow's 2bess_1pv site isn't seeded: seeding it"; \
		$(MAKE) --no-print-directory seed-2bess-1pv; }
	@$(MOBILE_DEV) info
	@$(MAKE) --no-print-directory -C services/mobile-plusdas run

# ---------------------------------------------------------------------------
# Fan-out: run the same target in each service that defines it (others are skipped).
# ---------------------------------------------------------------------------
$(FANOUT_TARGETS):
	@for service in $(TARGET_SERVICES); do \
		if [ ! -d "services/$$service" ]; then echo "unknown service: $$service" >&2; exit 2; fi; \
		if $(MAKE) -s -C "services/$$service" -n $@ >/dev/null 2>&1; then \
			echo "==> $$service: make $@"; \
			$(MAKE) --no-print-directory -C "services/$$service" $@; \
		else \
			echo "==> $$service: no '$@' target, skipped"; \
		fi; \
	done

# contracts-check compares with the git index: stage regenerated contracts before `make check`.
check: lint typecheck test check-boundaries contracts-check

# Stdlib-only script; `uv run --no-project` just supplies a Python.
check-boundaries:
	uv run --no-project python scripts/check_boundaries.py

hooks:
	git config core.hooksPath .githooks
	@echo "hooks: enabled .githooks/ (pre-commit: lint changed services, check-boundaries, contracts-check)"

# Regenerates every published contract (the `contract` fan-out), then fails if contracts/ now
# differs from what is staged/committed, or has untracked files. Compares against the index,
# so a regenerated-and-staged contract passes (the pre-commit case).
# Hand-written docs (contracts/**/*.md) are not generated, so they are not compared.
CONTRACT_FILES := contracts/ ":(exclude,glob)contracts/**/*.md"
contracts-check: contract
	@git diff --exit-code --stat -- $(CONTRACT_FILES) || { echo "contracts-check: contracts/ is stale; stage the regenerated files" >&2; exit 1; }
	@untracked="$$(git ls-files --others --exclude-standard -- $(CONTRACT_FILES))"; \
		if [ -n "$$untracked" ]; then echo "contracts-check: untracked contract files:" >&2; echo "$$untracked" >&2; exit 1; fi
	@echo "contracts-check: contracts/ is current"
	uv run --no-project python scripts/check_audit_shape.py

# ---------------------------------------------------------------------------
# Cloud environments: everything lives in deploy/cloud/Makefile.
# ---------------------------------------------------------------------------
$(CLOUD_TARGETS):
	@$(MAKE) --no-print-directory -C deploy/cloud $@

# Build a whole environment (deploy/cloud's cloud-up); on dev, then load a simulated site so there
# is something to look at (SITE=none skips it).
cloud-up:
	@$(MAKE) --no-print-directory -C deploy/cloud cloud-up
	@site="$(or $(SITE),2bess_1pv)"; \
	if [ "$(env)" = dev ] && [ "$$site" != none ]; then $(MAKE) --no-print-directory cloud-seed-site env=dev SITE="$$site"; fi

# dev cloud only: load one of powerflow's simulated sites into dev (backend-ot packages its seeder,
# deploy/cloud ships and runs it). Refuses prod, which holds real client data.
cloud-seed-site:
	@test "$(env)" = dev || { echo "cloud-seed-site seeds the dev cloud only: pass env=dev" >&2; exit 2; }
	@test -n "$(SITE)" || { echo "usage: make cloud-seed-site env=dev SITE=<powerflow site, e.g. 2bess_1pv>" >&2; exit 2; }
	@tmp="$$(mktemp -d)"; \
	$(MAKE) --no-print-directory -s -C services/backend-ot seed-bundle OUT="$$tmp/seed_db" && \
	$(MAKE) --no-print-directory -C deploy/cloud seed-site env=dev SITE=$(SITE) BUNDLE="$$tmp/seed_db" REPLACE=$(REPLACE); \
	status=$$?; rm -rf "$$tmp"; exit $$status
