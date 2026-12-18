# Deployment status and next steps

Where the deployment stands, how to use it day to day, and what is left before prod goes live.
The full plan and reasoning are in [`PLAN.md`](PLAN.md). Last updated: 2026-10-26.

## Where things stand

| Environment | Where | State |
|---|---|---|
| **local** | the laptop, `make up` | unchanged: every service from source, with the Modbus simulator and powerflow sites |
| **CI** | GitHub Actions (`.github/workflows/ci.yml`) | every PR is checked (changed services, contracts, boundaries); every merge to `main` builds the 4 images and pushes them to Artifact Registry as `pae-<service>:<git sha>` |
| **dev** | GCP `pae-development`, VM `pae-dev` (e2-medium), **public at http://136.115.89.60** (temporary, for demos; see "Public dev") | **deploys itself on every merge to `main`** (`.github/workflows/deploy.yml`). Runs `ce69a5a` with the simulated site `2bess_1pv`; all containers healthy; the e2e check agrees on all 9 devices |
| **prod** | GCP `pae-platform-prod`, VM `pae-prod` (e2-standard-2) | infrastructure ready, **VM stopped** (about $8/month for disks and snapshots); deploys only with the owner's approval |

Done stages (details in `PLAN.md`): 0 cleanup, 1 deployment readiness, 2 CI, 3 infrastructure
(dev and prod), 5 the stack (live on dev), 7 automatic deploys.

## Day to day

| To | Do |
|---|---|
| Ship a change to dev | Merge to `main`. CI runs, then dev updates itself (about 20 minutes) |
| See the pipeline | https://github.com/yazdanimehrdad1/pae-platform/actions (runs), https://github.com/yazdanimehrdad1/pae-platform/deployments (which commit is where) |
| Roll dev back | Actions → Deploy → Run workflow → `dev`, with the older commit's SHA |
| Deploy to prod | Actions → Deploy → Run workflow → `prod`, then **Review deployments** → Approve (prod VM must be running) |
| Open dev's UI | http://136.115.89.60 (public), or privately: `make ui env=dev`, then http://localhost:8080 |
| Check dev | `make status env=dev` (release + container health), `make logs env=dev svc=backend-ot`, `make stats env=dev` |
| Deploy by hand | `make deploy env=dev` (newest `main`) or `make deploy env=dev RELEASE=<sha>` |
| Back up now | `make backup env=dev` (all databases to `gs://pae-development-backups`; weekly runs are automatic) |
| Load a simulated site | `make cloud-seed-site env=dev SITE=2bess_1pv` (dev only; `REPLACE=1` deletes the site and its history first, to apply a changed point list) |
| Stop paying for an environment | `make cloud-pause env=dev` (stop the VM, keep data: a few $/month) or `make cloud-down env=dev CONFIRM=dev` (delete the VM, disks and addresses: almost $0; `KEEP_BACKUPS=no` also drops the backups) |
| Bring it back | `make cloud-resume env=dev` after a pause; `make cloud-up env=dev` after a down (rebuilds, deploys main, loads `2bess_1pv`; new public IP) |
| Shell on the server | `make ssh env=dev` |
| Log in (first time) | dev `admin@plusdas.dev`, prod `admin@plusdas.local` (`BOOTSTRAP_ADMIN_EMAIL` in `cloud/config/<env>.env`); its password: `make admin-password env=dev` (or `env=prod`; the secret `intelli-gateway-bootstrap-admin-password`). Then set your own in Settings (the secret keeps the first one), and add everyone else on the Users page |
| Forgotten password | `make set-password env=dev EMAIL=<address>` (or `env=prod`): asks for a new one on the VM over IAP SSH, ends that user's sessions; needs GCP access, no PlusDAS login |
| Demo login (dev only) | `demo@plusdas.dev` / `demo-password` (the dev secret `intelli-gateway-demo-user-password`; to change it: add a new version, then redeploy) |
| Logs in the Console | https://console.cloud.google.com/logs/query?project=pae-development, query `log_id("pae_containers")` |
| Servers in the Console | https://console.cloud.google.com/compute/instances?project=pae-development (and `?project=pae-platform-prod`) |

Plain `make logs` (no `env=`) still follows the local stack.

## Before merging the PlusDAS login (once)

The login change reads two new secrets at deploy time. A deploy may only read secrets (the VM's
account has no right to create them), so `infra-up` creates them first; otherwise the next deploy of
that environment stops at "secrets" (safely: the running release is not touched):

1. `make infra-up env=dev`: creates `intelli-gateway-bootstrap-admin-password` and
   `intelli-gateway-demo-user-password` (admin: random, never shown; demo: `demo-password`) and
   lets the VM read them.
2. `make infra-up env=prod`: creates `intelli-gateway-bootstrap-admin-password` only.
3. Merge. After the deploy, `make admin-password env=dev` shows the admin login (`admin@plusdas.dev`;
   prod: `admin@plusdas.local`); log in, set your own password in Settings, and add
   people on the Users page. Delete this section once both environments have deployed.

## Before merging the auth hardening (once)

backend-ot now refuses every request without an access token signed by intelli-gateway, so the
gateway needs its signing key before this deploys (the deploy stops at "secrets" otherwise, safely):

1. `make infra-up env=dev` and `make infra-up env=prod`: create `intelli-gateway-jwt-signing-key`
   (a random RSA key, never shown) and an empty `intelli-gateway-jwt-previous-signing-key`, and let
   the VM read them.
2. Merge. The bootstrap admin is now the super admin: at its next login it must set up two-factor
   sign-in (an authenticator app) before anything else. Other admins likewise. The old `monitor`
   accounts became engineers with every site.
3. The phone app can't read backend-ot any more (TODO_MONOREPO_TASKS.md, Mobile). Delete this
   section once both environments have deployed.

## What is left

All of these matter mainly for prod; none blocks dev.

| Stage | What | Why |
|---|---|---|
| **4 Public access** | prod's domain. The HTTPS load balancer is ready in `bootstrap.sh` and switched on by `PUBLIC_DOMAIN` in `config/prod.env` (`deploy/infra/gcp/README.md`). Auth hardening runs in phases on top | Needed before clients or the mobile app use it |
| **6 Site links** | Per site: a cloud link (VPN or IP allow-list) or an edge box; the code is in place (per-site cloud links, edge pairing and `deploy/edge/`), the first real site is not | prod has nothing to poll until then; the steps are PLAN.md's "Site onboarding runbook" |
| **8 Cost controls** | Built: `make cloud-up` / `cloud-pause` / `cloud-resume` / `cloud-down env=...` (see Day to day); still to rehearse a down → up and a restore | Test cycles cost money only while they run |
| **9 Operations** | Alerts (disk above 80%, VM down, container restarting, `/api/readyz` failing), dashboards, a short runbook | Problems show up before someone notices; suggested next, on dev first |

Not in this work (by decision): historian retention or archiving (readings are kept; the disk grows),
powerflow multi-user isolation, the 20 s vs 10 s poll question.

## Prod go-live checklist

1. Stage 6 done for the first site (PLAN.md "Site onboarding runbook"): its cloud link reaches the RTAC, or its edge box is paired and Online.
2. Stage 4 decided if anyone outside the team needs access.
3. Start the VM: `gcloud compute instances start pae-prod --project pae-platform-prod --zone us-central1-a`.
4. Add the Anthropic key (and the Open-Meteo commercial key if used) in `pae-platform-prod`: Console → Security → Secret Manager → the secret → New version.
5. `make host-setup env=prod` (data disk, Docker, Ops Agent, backup timer).
6. First deploy: Actions → Deploy → Run workflow → `prod` → Approve. Check with `make status env=prod`.
7. Optional: set the repository variable `PROD_AUTO_PROMOTE=true`, so every dev deploy is offered to prod for approval.

## Owner notes

- `services/backend-ot/Readme-dev/gcloud-notes.md` (untracked) held a plaintext password for the deleted project `prd-pae-rtac-server`: delete the file.
- `prd-pae-rtac-server` can be restored with `gcloud projects undelete prd-pae-rtac-server` until about 2026-11-24; after that it is gone for good.
- Costs now: dev about $32/month while running, prod about $8/month while stopped. `make cloud-pause env=dev` saves about $24/month; `make cloud-down env=dev CONFIRM=dev` takes dev to almost $0.

## Public dev (temporary, since 2026-10-26)

dev is reachable from the internet at **http://136.115.89.60** (a reserved static IP, so the link
on the owner's website keeps working), for demos. Set by `PUBLIC_HTTP=true` for dev in
`deploy/infra/gcp/bootstrap.sh`: firewall rule `pae-allow-public-http` (tcp 80 from anywhere, dev
VM only) and the static IP `pae-dev-public-ip` (about $3.65/month). SSH stays IAP-only; prod
stays private.

What that means (login exists since 2026-11; HTTPS and login rate limiting are still Stage 4):
- Everything needs a PlusDAS login (intelli-gateway). Anyone you give the dev `demo@plusdas.dev` password can
  use everything as an engineer, including changing dev's (simulated) data and asking the AI
  assistant (it spends the Anthropic key's budget; a budget limit is set on the key).
- Plain HTTP: browsers show "Not secure", and passwords cross the network unencrypted. A domain
  with HTTPS comes with Stage 4 (then set `SESSION_COOKIE_SECURE=true`).
- To make dev private again: `PUBLIC_HTTP=false make infra-up env=dev` (removes the rule, the
  public IP and its reservation; the link stops working).
