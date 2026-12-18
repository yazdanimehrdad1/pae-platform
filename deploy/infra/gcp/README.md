# Production infrastructure (GCP)

`bootstrap.sh` creates everything the production VM needs in project `pae-platform-prod`
(us-central1) with plain `gcloud` (run from Git Bash on Windows; it uses bash and openssl). It is idempotent: run it again any time; it creates only what is
missing. Plan and reasoning: [`deploy/PLAN.md`](../../PLAN.md) (Stage 3, "Tooling").

```sh
gcloud auth login                 # once, as a project owner
make infra-up env=prod            # = ENV=prod bash deploy/infra/gcp/bootstrap.sh (env=dev for dev)
make ssh env=prod                 # shell on the VM through IAP (no external IP, no SSH keys to manage)
```

## What it creates

| Resource | Name | Notes |
|---|---|---|
| (removed) | the auto-created `default` network and its firewall rules | They open SSH, RDP and ICMP to the whole internet; removed only while no VM uses it |
| VPC + subnet | `pae-vpc`, `pae-usc1` (10.10.0.0/24) | Private Google Access on (GCS, Artifact Registry, Secret Manager without the internet) |
| Firewall | `pae-allow-iap` | tcp 22 and 80 from Google's IAP range `35.235.240.0/20` only; nothing else is open |
| Cloud Router + NAT | `pae-router`, `pae-nat` on the static `pae-nat-egress-ip` | Outbound internet for the VM (Claude API, Open-Meteo, Modbus to sites). The fixed egress IP is what a site allow-lists for an `allow_list` cloud link; a VM with its own external IP (dev with `PUBLIC_HTTP=true`) goes out through that IP instead. The summary prints the one that applies (about $3/month for the reserved address) |
| Service accounts | `pae-prod-vm`, `pae-ci` | No keys. VM: log/metric writer, registry reader, backup bucket object admin, accessor on each secret. CI: registry writer, used through WIF |
| Artifact Registry | `pae` (docker) | `us-central1-docker.pkg.dev/pae-platform-prod/pae/pae-<service>:<git sha>`; keeps the 30 newest versions, deletes older ones after 30 days |
| Backup bucket | `gs://pae-platform-prod-backups` (us-east1) | Private, uniform access; another region than the VM |
| Secrets | `backend-ot-postgres-password`, `intelli-gateway-postgres-password`, `powerflow-postgres-password`, `intelli-gateway-bootstrap-admin-password` | Random values generated once, never printed (the admin's: `make admin-password env=...`) |
| Secret (dev only) | `intelli-gateway-demo-user-password` | The shared demo login's password, `demo-password` (a known value on purpose) |
| Secrets (owner fills) | `intelli-gateway-anthropic-api-key`, `intelli-gateway-open-meteo-api-key` | Created empty |
| Workload Identity Federation | pool `github`, provider `github-actions` | Only `yazdanimehrdad1/pae-platform` (matched by its numeric repository and owner ids, which can't be re-registered) on `refs/heads/main` can act as `pae-ci`; a re-run re-applies the condition |
| CD access (each project) | `pae-ci` gets `iap.tunnelResourceAccessor`, `compute.osAdminLogin`, `compute.viewer` and `iam.serviceAccountUser` on the VM's account | Lets `.github/workflows/deploy.yml` reach the VM the same way `make deploy` does (IAP SSH, OS Login with sudo); still no public IP or open port |
| Snapshot schedule | `pae-daily` | Daily 03:00 UTC, 7 kept, on the boot and data disks |
| Data disk | `pae-prod-data` (50 GB pd-balanced) | Holds the Docker volumes (databases); `auto-delete=no`, survives the VM |
| VM | `pae-prod` (e2-standard-2, Debian 12, us-central1-a) | No external IP, OS Login, Shielded VM, deletion protection |

## Public HTTP (`PUBLIC_HTTP`)

`PUBLIC_HTTP=true` (dev's default since 2026-10-26, for demos) reserves a static IP
(`<vm>-public-ip`), attaches it to the VM and adds the firewall rule `pae-allow-public-http`
(tcp 80 from anywhere, that VM only). SSH stays IAP-only. `PUBLIC_HTTP=false` (prod's default)
removes all three. There is no login in the app yet, so a public environment is usable by anyone.

## HTTPS load balancer (`PUBLIC_DOMAIN`, prod for real clients)

An environment whose `deploy/cloud/config/<env>.env` has `PUBLIC_DOMAIN=<host name>` gets a global
external Application Load Balancer in front of the VM. dev has none.

- **The VM stays private.** It has no external IP: `PUBLIC_HTTP=false`, and the script refuses both
  settings together.
- **One public address:** static IP `pae-web-ip`.
  - Port 443 is HTTPS with a Google-managed certificate (`pae-web-cert-<domain>`) and TLS 1.2+
    (`pae-web-tls`).
  - Port 80 only redirects to HTTPS.
- **Cloud Armor** (`pae-web-armor`):
  - login is limited to 10 attempts per minute per IP;
  - all traffic to 3000 requests per minute per IP;
  - SQL-injection and XSS signatures are on in preview, meaning logged but not yet blocked. They
    are checked first, priorities 500 and 501.
- **Changing the domain** adds the new certificate next to the old one, so HTTPS stays up while
  Google issues the new one. Remove the old one by hand once the new one is ACTIVE.
- **Routing:** the backend service `pae-web-backend` (health check `pae-web-hc`, instance group
  `pae-web-ig`) forwards plain HTTP to nginx on port 80 over Google's network. Firewall rule
  `pae-allow-lb` admits Google's load-balancer ranges. It also adds an HSTS header, starting at
  5 minutes.
- **Cost:** about $18/month for the load balancer, plus about $9/month for Cloud Armor.

**Going live:**
1. Add `PUBLIC_DOMAIN=<host>` to the config file.
2. Run `PUBLIC_HTTP=false make infra-up env=<env>`. It prints the IP.
3. Point the domain's DNS A record at that IP.
4. Deploy, which marks the login cookie `Secure`.

The certificate becomes ACTIVE within about an hour of the DNS change.

**Removing it** is never automatic, so an emptied config can't take the front door down. Delete by
hand, in this order:
1. the forwarding rules `pae-web-https-rule` and `pae-web-http-rule`;
2. the proxies;
3. the URL maps;
4. `pae-web-backend`;
5. `pae-web-armor`, `pae-web-hc`, `pae-web-ig`, the certificate, `pae-web-tls`, `pae-web-ip` and `pae-allow-lb`.

## dev (`env=dev`)

The same script with `env=dev` builds the same setup in `pae-development`: VM `pae-dev` (e2-medium),
data disk `pae-dev-data` (30 GB), service account `pae-dev-vm`, its own network, NAT, snapshot
schedule, secrets (its own random passwords and its own API keys) and `gs://pae-development-backups`.
It creates no registry and no WIF: `pae-dev-vm` gets read access to prod's registry, so dev runs the
exact images prod will. The dev VM cannot read prod's secrets or backups.

## After the first run (owner)

1. **API keys** (typed into the terminal, never committed):
   ```sh
   gcloud secrets versions add intelli-gateway-anthropic-api-key --project pae-platform-prod --data-file=-
   gcloud secrets versions add intelli-gateway-open-meteo-api-key --project pae-platform-prod --data-file=-
   ```
   (Paste the value, press Enter, then Ctrl+D; on Windows PowerShell pipe it: `"value" | gcloud ...`.)
2. **GitHub repository variables** (Settings → Secrets and variables → Actions → Variables; they
   are identifiers, not secrets): `GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_CI_SERVICE_ACCOUNT`,
   printed at the end of the run.

## Change or remove

- Bigger VM: `gcloud compute instances stop pae-prod`, `set-machine-type --machine-type e2-standard-4`, start.
- Bigger data disk (online, can't shrink): `gcloud compute disks resize pae-prod-data --size 100GB`, then `resize2fs` on the VM.
- Pause: `make cloud-pause env=<env>` (backup, stop the VM); back with `make cloud-resume env=<env>`.
- Tear down: `make cloud-down env=<env> CONFIRM=<env> [KEEP_BACKUPS=no]` runs `teardown.sh`
  after a backup: the VM, disks, snapshots, reserved addresses, Cloud NAT and the load balancer go;
  the free parts and the secrets stay. `make cloud-up env=<env>` builds it all again.
