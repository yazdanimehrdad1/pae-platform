# Cloud environment targets (run from the repo root as `make <target> env=prod|dev`; the root
# Makefile delegates here). dev is a smaller mirror of prod with non-client data; local is the
# laptop's `make up`. The laptop needs only gcloud (logged in as an owner of both projects) and
# Git Bash. Plan: deploy/PLAN.md.

# Shell: POSIX sh everywhere (Git for Windows' sh on Windows; 8.3 path, no spaces).
ifeq ($(OS),Windows_NT)
GIT_SH ?= $(firstword $(wildcard C:/PROGRA~1/Git/bin/sh.exe C:/PROGRA~1/Git/usr/bin/sh.exe $(LOCALAPPDATA)/Programs/Git/bin/sh.exe))
ifeq ($(GIT_SH),)
$(error Git for Windows sh.exe not found; pass GIT_SH=<path to sh.exe>)
endif
SHELL := $(GIT_SH)
endif
# The root Makefile turns Git-Bash path conversion off for Docker; gcloud on Windows needs it on
# (with it off, gcloud's launcher can't find its own gcloud.py).
unexport MSYS_NO_PATHCONV MSYS2_ARG_CONV_EXCL
.SHELLFLAGS := -ec

# Every target names its environment: there is no default, so nothing hits prod by accident.
ifeq ($(env),prod)
PROJECT := pae-platform-prod
VM := pae-prod
else ifeq ($(env),dev)
PROJECT := pae-development
VM := pae-dev
endif
ZONE ?= us-central1-a
UI_PORT ?= 8080
REPO_ROOT := $(abspath $(CURDIR)/../..)

GCLOUD_VM := --project $(PROJECT) --zone $(ZONE) --tunnel-through-iap --quiet --strict-host-key-checking=no
SSH := gcloud compute ssh $(VM) $(GCLOUD_VM) --command
COMPOSE_ON_VM := sudo docker compose -p pae

.PHONY: require-env infra-up admin-password set-password ssh ui host-setup deploy status logs stats backup seed-site \
	vm-state start-vm wait-ssh cloud-up cloud-pause cloud-resume cloud-down

require-env:
	@case "$(env)" in prod|dev) ;; *) echo "pass env=prod or env=dev" >&2; exit 2 ;; esac

# Create or complete the environment's GCP infrastructure (idempotent).
infra-up: require-env
	ENV=$(env) bash "$(REPO_ROOT)/deploy/infra/gcp/bootstrap.sh"

# The first admin's login: its address (config/<env>.env) and the password from Secret Manager,
# printed in this terminal only. It stays valid until that admin changes it in Settings.
# The password is one line with $(...) so it runs in sh: on Windows, make runs a line without
# shell syntax directly, where printf doesn't exist.
admin-password: require-env
	@echo "login: $$(sed -n 's/^BOOTSTRAP_ADMIN_EMAIL=//p' config/$(env).env)"
	@password="$$(gcloud secrets versions access latest --secret intelli-gateway-bootstrap-admin-password --project $(PROJECT))"; \
		printf 'first password (until changed in Settings): %s\n' "$$password"
	@echo "forgotten since? make set-password env=$(env) EMAIL=<address>"

# Recovery without an admin login: set a user's password on the VM, as the gateway's
# manage_users CLI (asked twice, not echoed, never stored outside the gateway's database; ends
# their sessions). GCP access to the project is the authority. -t gives the prompt a terminal.
set-password: require-env
	@echo "$(EMAIL)" | grep -Eqx '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+' || { echo "usage: make set-password env=$(env) EMAIL=<address>" >&2; exit 2; }
	gcloud compute ssh $(VM) --project $(PROJECT) --zone $(ZONE) --tunnel-through-iap \
		--command "$(COMPOSE_ON_VM) exec intelli-gateway python -m intelli_gateway.manage_users set-password --email $(EMAIL)" -- -t

# A shell on the VM through IAP (OS Login; no external IP, no keys to manage).
ssh: require-env
	gcloud compute ssh $(VM) --project $(PROJECT) --zone $(ZONE) --tunnel-through-iap

# The UI through an IAP tunnel: http://localhost:$(UI_PORT) (Ctrl+C to close).
ui: require-env
	@echo "$(env) UI on http://localhost:$(UI_PORT) (Ctrl+C to stop)"
	gcloud compute start-iap-tunnel $(VM) 80 --local-host-port=localhost:$(UI_PORT) --project $(PROJECT) --zone $(ZONE)

# Copy local files to a fresh directory in the SSH user's home on the VM (relative path; each user
# - the owner, the CI account - has its own, so nobody trips over another's files in /tmp):
# $(call upload,<dir under home>,<local paths>)
upload = $(SSH) "rm -rf $(1) && mkdir -p $(1)" && gcloud compute scp --recurse $(2) $(VM):$(1)/ $(GCLOUD_VM)

# One-time (re-runnable) VM setup: data disk, Docker, registry login, Ops Agent, backup timer.
host-setup: require-env
	$(call upload,pae-setup,scripts)
	$(SSH) "sudo bash pae-setup/scripts/host-setup.sh"

# Deploy a release (default: the newest commit on origin/main, whose images CI pushed).
deploy: require-env
	@release="$(RELEASE)"; \
	if [ -z "$$release" ]; then git fetch -q origin main && release="$$(git rev-parse origin/main)"; fi; \
	echo "deploying $$release to $(env)"; \
	$(call upload,pae-bundle,compose.yaml config scripts) && \
	$(SSH) "sudo bash pae-bundle/scripts/deploy.sh $(env) $$release"

# What runs, and which release.
status: require-env
	$(SSH) "echo release=\$$(cat /opt/pae/RELEASE 2>/dev/null || echo none); $(COMPOSE_ON_VM) ps"

# The last 200 log lines (svc=<compose service> for one).
logs: require-env
	$(SSH) "$(COMPOSE_ON_VM) logs --tail 200 $(svc)"

# Live CPU and memory per container (one sample).
stats: require-env
	$(SSH) "sudo docker stats --no-stream"

# Dump every database to the environment's backup bucket now.
backup: require-env
	$(SSH) "sudo /opt/pae/scripts/backup.sh manual"

# dev only: load a powerflow simulated site into dev's backend-ot and run it in dev's powerflow.
# BUNDLE is the directory `make -C services/backend-ot seed-bundle` filled (the root
# `make cloud-seed-site env=dev SITE=...` does both). Never prod: prod holds real client data.
seed-site: require-env
	@test "$(env)" = dev || { echo "seed-site loads simulated data into dev only" >&2; exit 2; }
	@test -n "$(SITE)" && test -d "$(BUNDLE)" || { echo "usage: make seed-site env=dev SITE=<site> BUNDLE=<dir>" >&2; exit 2; }
	@echo "$(SITE)" | grep -Eqx '[a-z0-9_]+' || { echo "SITE must match [a-z0-9_]+" >&2; exit 2; }
	$(call upload,pae-seed,$(BUNDLE))
	@# docker cp leaves root-owned files the container's user can't remove, so each run gets a new
	@# directory inside the container (gone when the container is next recreated).
	$(SSH) "set -e; c=\"$(COMPOSE_ON_VM)\"; d=/tmp/pae-seed-\$$(date +%s); \
		\$$c cp pae-seed/$(notdir $(BUNDLE)) backend-ot:\$$d; \
		\$$c exec -T backend-ot sh \$$d/run_in_container.sh $(SITE)$(if $(filter 1,$(REPLACE)), --replace); \
		curl -fsS -o /dev/null -X POST http://localhost/powerflow-api/sim/stop; \
		curl -fsS -o /dev/null -X POST http://localhost/powerflow-api/sites/$(SITE)/activate; \
		curl -fsS -o /dev/null -X POST http://localhost/powerflow-api/sim/start; \
		echo 'dev: powerflow is running $(SITE); backend-ot polls it at powerflow:502'"

# ---- Cost controls (Stage 8): build, pause, resume and tear down a whole environment ----------
#   cloud-up      build everything and deploy (a fresh environment, or after cloud-down)
#   cloud-pause   back up, stop the VM: compute stops billing, disks and addresses still bill
#   cloud-resume  start the VM again; the containers come back on their own (restart: unless-stopped)
#   cloud-down    back up, then delete the VM, disks, snapshots, addresses, NAT, load balancer
#                 (deploy/infra/gcp/teardown.sh); CONFIRM=<env> required
# While an environment is paused or down, CD skips its automatic deploys (_deploy-env.yml checks
# the VM first), so merges to main stay green; cloud-up deploys the newest main.

# How many databases a complete backup dumps (scripts/backup.sh's list). cloud-down deletes the
# disks only after a backup that dumped them all.
BACKUP_DATABASE_COUNT := 3

# The VM's state for scripts: RUNNING, TERMINATED (stopped), SUSPENDED, ... or absent. A list, not
# a describe: a gcloud error (permissions, network) fails here instead of reading as "absent".
vm-state: require-env
	@state="$$(gcloud compute instances list --project $(PROJECT) --zones $(ZONE) --filter 'name=$(VM)' --format 'value(status)')"; \
		state="$$(printf '%s' "$$state" | tr -d '\r')"; echo "$${state:-absent}"

# Bring an existing VM to RUNNING from whatever state it is in: start a stopped one, resume a
# suspended one, wait out a transition (stopping, starting, ...) for up to about 5 minutes.
start-vm: require-env
	@for attempt in $$(seq 1 30); do \
		state="$$($(MAKE) --no-print-directory -s vm-state env=$(env))"; \
		case "$$state" in \
			RUNNING) exit 0 ;; \
			absent) echo "$(VM) doesn't exist (torn down?); build it with: make cloud-up env=$(env)" >&2; exit 1 ;; \
			TERMINATED) gcloud compute instances start $(VM) --project $(PROJECT) --zone $(ZONE) ;; \
			SUSPENDED) gcloud compute instances resume $(VM) --project $(PROJECT) --zone $(ZONE) ;; \
			*) echo "$(VM) is $$state, waiting"; sleep 10 ;; \
		esac; \
	done; \
	echo "$(VM) didn't reach RUNNING; check: make vm-state env=$(env)" >&2; exit 1

# A VM that just booted takes a minute before IAP SSH answers: retry for up to about 5 minutes.
wait-ssh: require-env
	@echo "waiting for $(VM) to accept SSH"; \
	for attempt in $$(seq 1 30); do \
		if $(SSH) true >/dev/null 2>&1; then echo "$(VM) is up"; exit 0; fi; \
		sleep 10; \
	done; \
	echo "$(VM) still doesn't answer SSH; try: make ssh env=$(env)" >&2; exit 1

# Everything from nothing: infrastructure, VM setup, the newest release (RELEASE=<sha> for another).
# The root `make cloud-up env=dev` also loads a simulated site (SITE=..., default 2bess_1pv).
cloud-up: require-env
	$(MAKE) --no-print-directory infra-up env=$(env)
	$(MAKE) --no-print-directory start-vm env=$(env)
	$(MAKE) --no-print-directory wait-ssh env=$(env)
	$(MAKE) --no-print-directory host-setup env=$(env)
	$(MAKE) --no-print-directory deploy env=$(env) RELEASE=$(RELEASE)
	$(MAKE) --no-print-directory status env=$(env)

# Stop the VM. The backup first is a convenience (the data stays on the disks), so a failed one
# only warns. Disks, snapshots and reserved addresses keep billing (a few $/month).
cloud-pause: require-env
	@state="$$($(MAKE) --no-print-directory -s vm-state env=$(env))"; \
	case "$$state" in \
		RUNNING) $(SSH) "sudo /opt/pae/scripts/backup.sh pause" || echo "warning: backup failed; pausing anyway (the data stays on the disk)" >&2; \
			gcloud compute instances stop $(VM) --project $(PROJECT) --zone $(ZONE); \
			echo "$(env) paused; back with: make cloud-resume env=$(env)" ;; \
		absent) echo "$(VM) doesn't exist (torn down?); build it with: make cloud-up env=$(env)" >&2; exit 1 ;; \
		*) echo "$(VM) is $$state: nothing to stop" ;; \
	esac

# Start a paused VM. The release it ran comes back as it was; deploy a newer one with `make deploy`.
cloud-resume: require-env
	$(MAKE) --no-print-directory start-vm env=$(env)
	$(MAKE) --no-print-directory wait-ssh env=$(env)
	$(MAKE) --no-print-directory status env=$(env)

# Delete the environment's VM and everything that bills while it's gone (teardown.sh lists what
# stays). The disks go only after a backup that dumped every database, so:
#   - a running VM is backed up first, and a partial backup stops here;
#   - a VM that isn't running, or a stack that isn't (fully) up, needs SKIP_BACKUP=yes;
#   - KEEP_BACKUPS=no also deletes the backups: no backup is taken, and prod asks for
#     CONFIRM_BACKUPS=prod as well (teardown.sh checks it again).
cloud-down: require-env
	@test "$(CONFIRM)" = "$(env)" || { echo "cloud-down deletes $(env)'s VM and all its data: pass CONFIRM=$(env)" >&2; exit 2; }
	@if [ "$(KEEP_BACKUPS)" = no ] && [ "$(env)" = prod ] && [ "$(CONFIRM_BACKUPS)" != prod ]; then \
		echo "KEEP_BACKUPS=no deletes every prod backup too: pass CONFIRM_BACKUPS=prod as well" >&2; exit 2; \
	fi
	@state="$$($(MAKE) --no-print-directory -s vm-state env=$(env))"; \
	if [ "$(KEEP_BACKUPS)" = no ]; then \
		echo "no backup: KEEP_BACKUPS=no deletes the bucket"; \
	elif [ "$(SKIP_BACKUP)" = yes ]; then \
		echo "no fresh backup: SKIP_BACKUP=yes"; \
	elif [ "$$state" = absent ]; then \
		echo "no backup: $(VM) is gone already"; \
	elif [ "$$state" != RUNNING ]; then \
		echo "$(VM) is $$state, so no fresh backup can be taken: make cloud-resume env=$(env) first, or pass SKIP_BACKUP=yes" >&2; exit 2; \
	else \
		output="$$($(SSH) "sudo /opt/pae/scripts/backup.sh teardown" 2>&1)" || true; \
		printf '%s\n' "$$output"; \
		printf '%s\n' "$$output" | grep -q "backup: $(BACKUP_DATABASE_COUNT) database(s) dumped" || { \
			echo "the backup didn't dump all $(BACKUP_DATABASE_COUNT) databases, so nothing was deleted; fix the stack, or pass SKIP_BACKUP=yes" >&2; exit 2; }; \
	fi
	ENV=$(env) CONFIRM=$(CONFIRM) KEEP_BACKUPS=$(or $(KEEP_BACKUPS),yes) CONFIRM_BACKUPS=$(CONFIRM_BACKUPS) \
		bash "$(REPO_ROOT)/deploy/infra/gcp/teardown.sh"
