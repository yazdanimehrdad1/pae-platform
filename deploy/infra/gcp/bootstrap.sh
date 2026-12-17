#!/usr/bin/env bash
# Create (or complete) the production infrastructure in GCP. Idempotent: every step checks first and
# only creates what is missing, so re-running it is safe and changes nothing once it is all there.
#
#   make infra-up env=prod             (or: ENV=prod bash deploy/infra/gcp/bootstrap.sh)
#   make infra-up env=dev
#
# Two environments, same shape: prod (pae-platform-prod, real sites) and dev (pae-development, a
# smaller mirror with non-client data). The image registry and the GitHub Workload Identity
# Federation live in prod only; dev's VM pulls the same images from there.
#
# Needs only gcloud, logged in as an owner of both projects (gcloud auth login). It never prints a
# secret: database passwords are generated with openssl and piped straight into Secret Manager; the
# API keys are created empty and the owner adds their values (see README.md).
#
# What it creates is listed in README.md. Settings can be overridden with environment variables.
set -euo pipefail

ENV="${ENV:-}"
case "$ENV" in
prod)
	PROJECT="${PROJECT:-pae-platform-prod}"
	VM="pae-prod"
	MACHINE_TYPE="${MACHINE_TYPE:-e2-standard-2}"
	DATA_DISK_GB="${DATA_DISK_GB:-50}"
	PUBLIC_HTTP="${PUBLIC_HTTP:-false}"
	;;
dev)
	PROJECT="${PROJECT:-pae-development}"
	VM="pae-dev"
	MACHINE_TYPE="${MACHINE_TYPE:-e2-medium}"
	DATA_DISK_GB="${DATA_DISK_GB:-30}"
	# Temporary (2026-10-26): dev is public over plain HTTP for demos, linked from the owner's
	# website. No login exists yet (deploy/PLAN.md, Stage 4); dev holds simulated data only.
	PUBLIC_HTTP="${PUBLIC_HTTP:-true}"
	;;
*)
	echo "usage: ENV=prod|dev bash deploy/infra/gcp/bootstrap.sh   (make infra-up env=prod|dev)" >&2
	exit 2
	;;
esac
# The shared registry and WIF are in the prod project, whichever environment this run is for.
REGISTRY_PROJECT="${REGISTRY_PROJECT:-pae-platform-prod}"
REGION="${REGION:-us-central1}"
ZONE="${ZONE:-us-central1-a}"
BACKUP_REGION="${BACKUP_REGION:-us-east1}"
GITHUB_REPO="${GITHUB_REPO:-yazdanimehrdad1/pae-platform}"
# GitHub's numeric ids (https://api.github.com/repos/<owner>/<repo>): unlike names, they can't be
# re-registered by someone else after a rename or delete, so WIF trusts these.
GITHUB_REPO_ID="${GITHUB_REPO_ID:-1384254484}"
GITHUB_OWNER_ID="${GITHUB_OWNER_ID:-11001227}"

BOOT_DISK_GB="${BOOT_DISK_GB:-20}"
DATA_DISK="${VM}-data"
NETWORK="pae-vpc"
SUBNET="pae-usc1"
SUBNET_RANGE="10.10.0.0/24"
NETWORK_TAG="$VM"
IAP_RANGE="35.235.240.0/20" # Google's IAP TCP forwarding source range
# Google's load balancer proxies and health checks reach the VM from these ranges.
LB_RANGES="35.191.0.0/16,130.211.0.0/22"
# HSTS lifetime sent by the load balancer: browsers then use HTTPS only for this long. Short at
# first (a mistake can't lock browsers out for long); raise to 31536000 (a year) once HTTPS is proven.
LB_HSTS_MAX_AGE="${LB_HSTS_MAX_AGE:-300}"

# The environment's public domain (deploy/cloud/config/<env>.env, the same value deploy.sh reads).
# With one, this script builds the HTTPS load balancer in front of the VM (prod's way in for real
# clients); without one (dev today) there is no load balancer.
CLOUD_CONFIG="$(cd "$(dirname "$0")/../../cloud/config" && pwd)/${ENV}.env"
# shellcheck disable=SC1090
PUBLIC_DOMAIN="$(. "$CLOUD_CONFIG" && echo "${PUBLIC_DOMAIN:-}")"
if [ -n "$PUBLIC_DOMAIN" ] && ! [[ "$PUBLIC_DOMAIN" =~ ^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$ ]]; then
	echo "PUBLIC_DOMAIN in ${CLOUD_CONFIG} is not a lower-case host name: ${PUBLIC_DOMAIN}" >&2
	exit 1
fi
if [ -n "$PUBLIC_DOMAIN" ] && [ "$PUBLIC_HTTP" = true ]; then
	# The VM's own public port 80 would be a plain-HTTP way around the load balancer.
	echo "PUBLIC_DOMAIN (load balancer) and PUBLIC_HTTP=true don't go together: run with PUBLIC_HTTP=false" >&2
	exit 1
fi
REGISTRY_REPO="pae"
BACKUP_BUCKET="${PROJECT}-backups"
SNAPSHOT_POLICY="pae-daily"
VM_SA="${VM}-vm"
CI_SA="pae-ci"
WIF_POOL="github"
WIF_PROVIDER="github-actions"

VM_SA_EMAIL="${VM_SA}@${PROJECT}.iam.gserviceaccount.com"
CI_SA_EMAIL="${CI_SA}@${REGISTRY_PROJECT}.iam.gserviceaccount.com"

# Secrets: generated ones get a random value once; owner ones are created empty.
GENERATED_SECRETS=(backend-ot-postgres-password intelli-gateway-postgres-password powerflow-postgres-password
	intelli-gateway-bootstrap-admin-password)
# The public demo login (demo@plusdas.dev) exists on dev only (prod never gets the secret). Its
# password is meant to be shared, so it is a known value, not a random one.
DEMO_SECRET=""
[ "$ENV" = dev ] && DEMO_SECRET=intelli-gateway-demo-user-password
DEMO_PASSWORD="demo-password"
OWNER_SECRETS=(intelli-gateway-anthropic-api-key intelli-gateway-open-meteo-api-key)
# The RSA key intelli-gateway signs access tokens with (base64 PEM, generated here, never shown);
# the previous one is empty until a rotation (services/intelli-gateway/docs/IDENTITY.md).
JWT_KEY_SECRET=intelli-gateway-jwt-signing-key
JWT_PREVIOUS_KEY_SECRET=intelli-gateway-jwt-previous-signing-key

gc() { gcloud --project "$PROJECT" --quiet "$@"; }
# A gcloud value to use in the script: on Windows gcloud ends its lines with CRLF, so drop the CR.
gcv() { gc "$@" | tr -d '\r'; }
exists() { "$@" >/dev/null 2>&1; }
step() { printf '\n==> %s\n' "$*"; }
skip() { printf '    exists: %s\n' "$*"; }

step "Project ${PROJECT}"
if ! exists gcloud projects describe "$PROJECT"; then
	echo "Project ${PROJECT} not found (create it and link billing first; see README.md)." >&2
	exit 1
fi
PROJECT_NUMBER="$(gcv projects describe "$PROJECT" --format='value(projectNumber)')"

step "APIs"
gc services enable compute.googleapis.com iap.googleapis.com artifactregistry.googleapis.com \
	secretmanager.googleapis.com iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com \
	cloudresourcemanager.googleapis.com logging.googleapis.com monitoring.googleapis.com

step "Remove the auto-created 'default' network (its rules open SSH/RDP to the internet)"
if exists gc compute networks describe default; then
	if [ -n "$(gcv compute instances list --filter 'networkInterfaces.network~/networks/default$' --format 'value(name)')" ]; then
		echo "    kept: VMs still use the default network" >&2
	else
		for rule in $(gcv compute firewall-rules list --filter 'network~/networks/default$' --format 'value(name)'); do
			gc compute firewall-rules delete "$rule"
		done
		gc compute networks delete default
	fi
else
	skip "no default network"
fi

step "Network ${NETWORK} / ${SUBNET} (private Google access on), firewall from IAP only"
if exists gc compute networks describe "$NETWORK"; then skip "$NETWORK"; else
	gc compute networks create "$NETWORK" --subnet-mode=custom
fi
if exists gc compute networks subnets describe "$SUBNET" --region "$REGION"; then skip "$SUBNET"; else
	gc compute networks subnets create "$SUBNET" --network "$NETWORK" --region "$REGION" \
		--range "$SUBNET_RANGE" --enable-private-ip-google-access
fi
if exists gc compute firewall-rules describe pae-allow-iap; then skip pae-allow-iap; else
	gc compute firewall-rules create pae-allow-iap --network "$NETWORK" --direction INGRESS \
		--action ALLOW --rules tcp:22,tcp:80 --source-ranges "$IAP_RANGE" --target-tags "$NETWORK_TAG" \
		--description "SSH and the UI through IAP TCP forwarding only"
fi

step "Cloud NAT (outbound internet for a VM without an external IP) on a fixed egress IP"
# The fixed address is what cloud-mode sites put on their firewall allow-list (cloud links of type
# allow_list): the cloud poller reaches their aggregator from it. A VM with its own external IP
# (dev with PUBLIC_HTTP=true) goes out through that IP instead; the summary prints which one applies.
EGRESS_IP_NAME="pae-nat-egress-ip"
if exists gc compute addresses describe "$EGRESS_IP_NAME" --region "$REGION"; then skip "$EGRESS_IP_NAME"; else
	gc compute addresses create "$EGRESS_IP_NAME" --region "$REGION" --network-tier PREMIUM \
		--description "Fixed outbound IP of Cloud NAT: sites allow-list it for the cloud poller"
fi
if exists gc compute routers describe pae-router --region "$REGION"; then skip pae-router; else
	gc compute routers create pae-router --network "$NETWORK" --region "$REGION"
fi
if exists gc compute routers nats describe pae-nat --router pae-router --region "$REGION"; then
	if [ "$(gcv compute routers nats describe pae-nat --router pae-router --region "$REGION" --format 'value(natIpAllocateOption)')" = MANUAL_ONLY ]; then
		skip "pae-nat on ${EGRESS_IP_NAME}"
	else
		# Moving from auto-allocated IPs: open outbound connections (image pulls, API calls) restart.
		gc compute routers nats update pae-nat --router pae-router --region "$REGION" \
			--nat-external-ip-pool "$EGRESS_IP_NAME"
	fi
else
	gc compute routers nats create pae-nat --router pae-router --region "$REGION" \
		--nat-external-ip-pool "$EGRESS_IP_NAME" --nat-all-subnet-ip-ranges
fi

step "Service accounts"
accounts=("$VM_SA:PAE ${ENV} VM")
[ "$ENV" = prod ] && accounts+=("$CI_SA:PAE CI (GitHub Actions via WIF)")
for account in "${accounts[@]}"; do
	name="${account%%:*}"
	if exists gc iam service-accounts describe "${name}@${PROJECT}.iam.gserviceaccount.com"; then skip "$name"; else
		gc iam service-accounts create "$name" --display-name "${account#*:}"
	fi
done
for role in roles/logging.logWriter roles/monitoring.metricWriter; do
	gc projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:${VM_SA_EMAIL}" \
		--role "$role" --condition=None >/dev/null
done

if [ "$ENV" = prod ]; then
step "Artifact Registry ${REGISTRY_REPO} (keeps the 30 newest releases per image)"
if exists gc artifacts repositories describe "$REGISTRY_REPO" --location "$REGION"; then skip "$REGISTRY_REPO"; else
	gc artifacts repositories create "$REGISTRY_REPO" --repository-format docker --location "$REGION" \
		--description "PAE production images: pae-<service>:<git sha>"
fi
policy_file="$(mktemp)"
trap 'rm -f "$policy_file"' EXIT
cat >"$policy_file" <<'POLICY'
[
  {"name": "keep-newest-30", "action": {"type": "Keep"},
   "mostRecentVersions": {"keepCount": 30}},
  {"name": "delete-older", "action": {"type": "Delete"},
   "condition": {"tagState": "any", "olderThan": "2592000s"}}
]
POLICY
gc artifacts repositories set-cleanup-policies "$REGISTRY_REPO" --location "$REGION" \
	--policy "$policy_file" --no-dry-run >/dev/null
gc artifacts repositories add-iam-policy-binding "$REGISTRY_REPO" --location "$REGION" \
	--member "serviceAccount:${CI_SA_EMAIL}" --role roles/artifactregistry.writer >/dev/null
fi

step "Image pulls: ${VM_SA} reads ${REGISTRY_PROJECT}'s registry (one image, both environments)"
gcloud --project "$REGISTRY_PROJECT" --quiet artifacts repositories add-iam-policy-binding "$REGISTRY_REPO" \
	--location "$REGION" --member "serviceAccount:${VM_SA_EMAIL}" --role roles/artifactregistry.reader >/dev/null

step "Backup bucket gs://${BACKUP_BUCKET} (${BACKUP_REGION}, private)"
if exists gc storage buckets describe "gs://${BACKUP_BUCKET}"; then skip "$BACKUP_BUCKET"; else
	gc storage buckets create "gs://${BACKUP_BUCKET}" --location "$BACKUP_REGION" \
		--uniform-bucket-level-access --public-access-prevention
fi
gc storage buckets add-iam-policy-binding "gs://${BACKUP_BUCKET}" \
	--member "serviceAccount:${VM_SA_EMAIL}" --role roles/storage.objectAdmin >/dev/null

step "Secret Manager"
for secret in "${GENERATED_SECRETS[@]}"; do
	if exists gc secrets describe "$secret"; then skip "$secret"; else
		openssl rand -base64 48 | tr -d '\n/+=' | head -c 40 |
			gc secrets create "$secret" --replication-policy automatic --data-file=- >/dev/null
		echo "    created $secret (random value, never shown)"
	fi
done
if [ -n "$DEMO_SECRET" ]; then
	if exists gc secrets describe "$DEMO_SECRET"; then skip "$DEMO_SECRET"; else
		printf '%s' "$DEMO_PASSWORD" |
			gc secrets create "$DEMO_SECRET" --replication-policy automatic --data-file=- >/dev/null
		echo "    created $DEMO_SECRET (the shared demo password, $DEMO_PASSWORD)"
	fi
fi
for secret in "${OWNER_SECRETS[@]}" "$JWT_PREVIOUS_KEY_SECRET"; do
	if exists gc secrets describe "$secret"; then skip "$secret"; else
		gc secrets create "$secret" --replication-policy automatic >/dev/null
		echo "    created $secret (empty: the owner adds its value)"
	fi
done
if exists gc secrets describe "$JWT_KEY_SECRET"; then skip "$JWT_KEY_SECRET"; else
	openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 2>/dev/null | base64 | tr -d '\n' |
		gc secrets create "$JWT_KEY_SECRET" --replication-policy automatic --data-file=- >/dev/null
	echo "    created $JWT_KEY_SECRET (an RSA key, never shown)"
fi
for secret in "${GENERATED_SECRETS[@]}" $DEMO_SECRET "${OWNER_SECRETS[@]}" "$JWT_KEY_SECRET" "$JWT_PREVIOUS_KEY_SECRET"; do
	gc secrets add-iam-policy-binding "$secret" --member "serviceAccount:${VM_SA_EMAIL}" \
		--role roles/secretmanager.secretAccessor >/dev/null
done

if [ "$ENV" = prod ]; then
step "Workload Identity Federation for ${GITHUB_REPO} (main branch only)"
if exists gc iam workload-identity-pools describe "$WIF_POOL" --location global; then skip "$WIF_POOL"; else
	gc iam workload-identity-pools create "$WIF_POOL" --location global --display-name "GitHub Actions"
fi
# Trust only this repository (by numeric id and owner id) on refs/heads/main. The provider is
# created or, when it exists, updated, so a re-run also repairs a drifted condition.
WIF_MAPPING="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.repository_id=assertion.repository_id,attribute.repository_owner_id=assertion.repository_owner_id,attribute.ref=assertion.ref"
WIF_CONDITION="assertion.repository_id == '${GITHUB_REPO_ID}' && assertion.repository_owner_id == '${GITHUB_OWNER_ID}' && assertion.ref == 'refs/heads/main'"
if exists gc iam workload-identity-pools providers describe "$WIF_PROVIDER" --workload-identity-pool "$WIF_POOL" --location global; then
	gc iam workload-identity-pools providers update-oidc "$WIF_PROVIDER" --location global \
		--workload-identity-pool "$WIF_POOL" --attribute-mapping "$WIF_MAPPING" \
		--attribute-condition "$WIF_CONDITION" >/dev/null
	echo "    updated: ${WIF_PROVIDER} (mapping and condition)"
else
	gc iam workload-identity-pools providers create-oidc "$WIF_PROVIDER" --location global \
		--workload-identity-pool "$WIF_POOL" --display-name "pae-platform" \
		--issuer-uri "https://token.actions.githubusercontent.com" \
		--attribute-mapping "$WIF_MAPPING" --attribute-condition "$WIF_CONDITION"
fi
WIF_PRINCIPALS="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${WIF_POOL}"
# An older version of this script bound by repository name; that binding is removed.
gc iam service-accounts remove-iam-policy-binding "$CI_SA_EMAIL" --role roles/iam.workloadIdentityUser \
	--member "${WIF_PRINCIPALS}/attribute.repository/${GITHUB_REPO}" >/dev/null 2>&1 || true
# A just-created service account can take a few seconds to propagate before its policy can be set.
for attempt in 1 2 3 4 5 6; do
	if gc iam service-accounts add-iam-policy-binding "$CI_SA_EMAIL" --role roles/iam.workloadIdentityUser \
		--member "${WIF_PRINCIPALS}/attribute.repository_id/${GITHUB_REPO_ID}" >/dev/null; then
		break
	fi
	[ "$attempt" -lt 6 ] || exit 1
	echo "    retrying in 10 s (new service account still propagating)"
	sleep 10
done
fi

step "CD access: ${CI_SA} may SSH (through IAP, OS Login with sudo) to ${VM} to run deploy.sh"
# Project-level because the roles are about reaching this project's one VM; IAP's firewall rule
# and the VM's lack of an external IP still apply. serviceAccountUser is needed to log in to a VM
# that runs as ${VM_SA}.
for role in roles/iap.tunnelResourceAccessor roles/compute.osAdminLogin roles/compute.viewer; do
	gc projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:${CI_SA_EMAIL}" \
		--role "$role" --condition=None >/dev/null
done
gc iam service-accounts add-iam-policy-binding "$VM_SA_EMAIL" --role roles/iam.serviceAccountUser \
	--member "serviceAccount:${CI_SA_EMAIL}" >/dev/null

step "Daily snapshot schedule ${SNAPSHOT_POLICY} (7 kept)"
if exists gc compute resource-policies describe "$SNAPSHOT_POLICY" --region "$REGION"; then skip "$SNAPSHOT_POLICY"; else
	gc compute resource-policies create snapshot-schedule "$SNAPSHOT_POLICY" --region "$REGION" \
		--daily-schedule --start-time 03:00 --max-retention-days 7 \
		--on-source-disk-delete keep-auto-snapshots --storage-location "$REGION"
fi

step "Data disk ${DATA_DISK} (${DATA_DISK_GB} GB pd-balanced)"
if exists gc compute disks describe "$DATA_DISK" --zone "$ZONE"; then skip "$DATA_DISK"; else
	gc compute disks create "$DATA_DISK" --zone "$ZONE" --size "${DATA_DISK_GB}GB" --type pd-balanced \
		--resource-policies "$SNAPSHOT_POLICY"
fi

step "VM ${VM} (${MACHINE_TYPE}, Debian 12, no external IP)"
if exists gc compute instances describe "$VM" --zone "$ZONE"; then skip "$VM"; else
	gc compute instances create "$VM" --zone "$ZONE" --machine-type "$MACHINE_TYPE" \
		--network-interface "subnet=${SUBNET},no-address" \
		--image-family debian-12 --image-project debian-cloud \
		--boot-disk-size "${BOOT_DISK_GB}GB" --boot-disk-type pd-balanced --boot-disk-device-name "$VM" \
		--disk "name=${DATA_DISK},device-name=pae-data,mode=rw,boot=no,auto-delete=no" \
		--service-account "$VM_SA_EMAIL" --scopes cloud-platform \
		--tags "$NETWORK_TAG" --metadata enable-oslogin=TRUE \
		--shielded-secure-boot --shielded-vtpm --shielded-integrity-monitoring \
		--deletion-protection
fi
PUBLIC_IP_NAME="${VM}-public-ip"
if [ "$PUBLIC_HTTP" = true ]; then
	step "Public HTTP (port 80 from the internet) on a static IP"
	if exists gc compute addresses describe "$PUBLIC_IP_NAME" --region "$REGION"; then skip "$PUBLIC_IP_NAME"; else
		gc compute addresses create "$PUBLIC_IP_NAME" --region "$REGION" --network-tier PREMIUM
	fi
	public_ip="$(gcv compute addresses describe "$PUBLIC_IP_NAME" --region "$REGION" --format 'value(address)')"
	if [ "$(gcv compute instances describe "$VM" --zone "$ZONE" --format 'value(networkInterfaces[0].accessConfigs[0].natIP)')" = "$public_ip" ]; then
		skip "${public_ip} on ${VM}"
	else
		gc compute instances add-access-config "$VM" --zone "$ZONE" --access-config-name external-nat --address "$public_ip"
	fi
	if exists gc compute firewall-rules describe pae-allow-public-http; then skip pae-allow-public-http; else
		gc compute firewall-rules create pae-allow-public-http --network "$NETWORK" --direction INGRESS \
			--action ALLOW --rules tcp:80 --source-ranges 0.0.0.0/0 --target-tags "$NETWORK_TAG" \
			--description "Public HTTP for demos (no login yet); SSH stays IAP-only"
	fi
	echo "    public UI: http://${public_ip}"
else
	step "No public access (IAP only)"
	if exists gc compute firewall-rules describe pae-allow-public-http; then
		gc compute firewall-rules delete pae-allow-public-http
	fi
	if [ -n "$(gcv compute instances describe "$VM" --zone "$ZONE" --format 'value(networkInterfaces[0].accessConfigs[0].natIP)')" ]; then
		gc compute instances delete-access-config "$VM" --zone "$ZONE" --access-config-name external-nat
	fi
	if exists gc compute addresses describe "$PUBLIC_IP_NAME" --region "$REGION"; then
		gc compute addresses delete "$PUBLIC_IP_NAME" --region "$REGION"
	fi
fi

if [ -n "$PUBLIC_DOMAIN" ]; then
	# Global external Application Load Balancer: the only public way in once an environment has a
	# domain. The VM keeps no external IP; Google's edge terminates TLS with a Google-managed
	# certificate and forwards plain HTTP to nginx (web-plusdas, port 80) over Google's network.
	#   internet ─▶ pae-web-ip :443 ─▶ HTTPS proxy (certificate, TLS policy) ─▶ URL map
	#            ─▶ backend service (Cloud Armor, HSTS header, health check) ─▶ VM :80 (nginx)
	#   internet ─▶ pae-web-ip :80  ─▶ redirect to https://
	# About $18/month for the load balancer plus about $9/month for Cloud Armor (policy and rules).
	step "HTTPS load balancer for ${PUBLIC_DOMAIN} (Cloud Armor, managed certificate)"

	if exists gc compute addresses describe pae-web-ip --global; then skip pae-web-ip; else
		gc compute addresses create pae-web-ip --global --ip-version IPV4
	fi
	lb_ip="$(gcv compute addresses describe pae-web-ip --global --format 'value(address)')"

	if exists gc compute firewall-rules describe pae-allow-lb; then skip pae-allow-lb; else
		gc compute firewall-rules create pae-allow-lb --network "$NETWORK" --direction INGRESS \
			--action ALLOW --rules tcp:80 --source-ranges "$LB_RANGES" --target-tags "$NETWORK_TAG" \
			--description "Google's load balancer proxies and health checks to nginx"
	fi

	# The VM as the load balancer's backend: an unmanaged instance group with one member.
	if exists gc compute instance-groups unmanaged describe pae-web-ig --zone "$ZONE"; then skip pae-web-ig; else
		gc compute instance-groups unmanaged create pae-web-ig --zone "$ZONE"
	fi
	if gcv compute instance-groups unmanaged list-instances pae-web-ig --zone "$ZONE" --format 'value(instance)' | grep -q "/${VM}\$\|^${VM}\$"; then
		skip "${VM} in pae-web-ig"
	else
		gc compute instance-groups unmanaged add-instances pae-web-ig --zone "$ZONE" --instances "$VM"
	fi
	gc compute instance-groups unmanaged set-named-ports pae-web-ig --zone "$ZONE" --named-ports http:80

	# nginx serving the UI is "healthy"; a down API still lets the UI load and show the error.
	if exists gc compute health-checks describe pae-web-hc --global; then skip pae-web-hc; else
		gc compute health-checks create http pae-web-hc --global --port 80 --request-path / \
			--check-interval 10s --timeout 5s --healthy-threshold 2 --unhealthy-threshold 3
	fi

	# Timeout 3600 s: the live register stream (SSE) stays open up to an hour, AI answers take
	# minutes. HSTS (LB_HSTS_MAX_AGE) starts at 5 minutes; raise it to a year (31536000) once HTTPS
	# has run fine. Both are (re)applied on every run, so changing them here takes effect.
	if exists gc compute backend-services describe pae-web-backend --global; then skip pae-web-backend; else
		gc compute backend-services create pae-web-backend --global --load-balancing-scheme EXTERNAL_MANAGED \
			--protocol HTTP --port-name http --health-checks pae-web-hc
	fi
	gc compute backend-services update pae-web-backend --global --timeout 3600s \
		--custom-response-header "Strict-Transport-Security: max-age=${LB_HSTS_MAX_AGE}"
	if gcv compute backend-services describe pae-web-backend --global --format 'value(backends[].group)' | grep -q '/instanceGroups/pae-web-ig'; then
		skip "pae-web-ig in pae-web-backend"
	else
		gc compute backend-services add-backend pae-web-backend --global \
			--instance-group pae-web-ig --instance-group-zone "$ZONE"
	fi

	# Cloud Armor, checked at Google's edge before a request reaches the VM. Rules run in priority
	# order and the first match decides; a rule in preview only logs and evaluation goes on, so
	# the signature rules come first or the throttles (which match everything) would hide them.
	#   500  SQL injection and 501 XSS signatures: preview only (logged, not blocked) until the
	#        logs show they don't flag normal app traffic; then drop --preview to enforce
	#   1000 login: at most 10 attempts per minute per IP (429 beyond; the app limits too)
	#   2000 everything: at most 3000 requests per minute per IP (an office behind one NAT
	#        shares it)
	#   default: allow
	if exists gc compute security-policies describe pae-web-armor; then skip pae-web-armor; else
		gc compute security-policies create pae-web-armor --description "PlusDAS web front"
	fi
	if exists gc compute security-policies rules describe 1000 --security-policy pae-web-armor; then skip "armor rule 1000"; else
		gc compute security-policies rules create 1000 --security-policy pae-web-armor \
			--expression "request.path.startsWith('/intelli-gateway-api/v1/auth/login')" \
			--action throttle --rate-limit-threshold-count 10 --rate-limit-threshold-interval-sec 60 \
			--conform-action allow --exceed-action deny-429 --enforce-on-key IP \
			--description "login attempts per IP"
	fi
	if exists gc compute security-policies rules describe 2000 --security-policy pae-web-armor; then skip "armor rule 2000"; else
		gc compute security-policies rules create 2000 --security-policy pae-web-armor \
			--src-ip-ranges "*" \
			--action throttle --rate-limit-threshold-count 3000 --rate-limit-threshold-interval-sec 60 \
			--conform-action allow --exceed-action deny-429 --enforce-on-key IP \
			--description "all requests per IP"
	fi
	if exists gc compute security-policies rules describe 500 --security-policy pae-web-armor; then skip "armor rule 500"; else
		gc compute security-policies rules create 500 --security-policy pae-web-armor \
			--expression "evaluatePreconfiguredWaf('sqli-v33-stable', {'sensitivity': 1})" \
			--action deny-403 --preview --description "SQL injection signatures (preview)"
	fi
	if exists gc compute security-policies rules describe 501 --security-policy pae-web-armor; then skip "armor rule 501"; else
		gc compute security-policies rules create 501 --security-policy pae-web-armor \
			--expression "evaluatePreconfiguredWaf('xss-v33-stable', {'sensitivity': 1})" \
			--action deny-403 --preview --description "XSS signatures (preview)"
	fi
	gc compute backend-services update pae-web-backend --global --security-policy pae-web-armor

	if exists gc compute url-maps describe pae-web-https --global; then skip pae-web-https; else
		gc compute url-maps create pae-web-https --global --default-service pae-web-backend
	fi

	# Google-managed certificate: issued once the domain's DNS A record points at pae-web-ip (can
	# take up to an hour), renewed by Google. One per domain name, so a new domain gets a new one.
	lb_cert="pae-web-cert-${PUBLIC_DOMAIN//./-}"
	if exists gc compute ssl-certificates describe "$lb_cert" --global; then skip "$lb_cert"; else
		gc compute ssl-certificates create "$lb_cert" --global --domains "$PUBLIC_DOMAIN"
	fi
	if exists gc compute ssl-policies describe pae-web-tls --global; then skip pae-web-tls; else
		gc compute ssl-policies create pae-web-tls --global --profile MODERN --min-tls-version 1.2
	fi
	if exists gc compute target-https-proxies describe pae-web-https-proxy --global; then
		# A new domain: keep serving the old certificate next to the new one while Google issues it
		# (up to an hour), so HTTPS never goes down. Remove the old one by hand once the new one is
		# ACTIVE (README.md).
		proxy_certs="$(gcv compute target-https-proxies describe pae-web-https-proxy --global \
			--format 'value(sslCertificates)' | tr ';' '\n' | sed 's#.*/##' | grep -v '^$' || true)"
		if printf '%s\n' "$proxy_certs" | grep -qx "$lb_cert"; then
			skip "${lb_cert} on pae-web-https-proxy"
		else
			all_certs="$(printf '%s\n%s\n' "$proxy_certs" "$lb_cert" | grep -v '^$' | paste -sd, -)"
			gc compute target-https-proxies update pae-web-https-proxy --global --ssl-certificates "$all_certs"
		fi
		gc compute target-https-proxies update pae-web-https-proxy --global --ssl-policy pae-web-tls
	else
		gc compute target-https-proxies create pae-web-https-proxy --global --url-map pae-web-https \
			--ssl-certificates "$lb_cert" --ssl-policy pae-web-tls
	fi
	if exists gc compute forwarding-rules describe pae-web-https-rule --global; then skip pae-web-https-rule; else
		gc compute forwarding-rules create pae-web-https-rule --global --load-balancing-scheme EXTERNAL_MANAGED \
			--address pae-web-ip --ports 443 --target-https-proxy pae-web-https-proxy
	fi

	# Port 80 on the same IP only redirects to HTTPS.
	if exists gc compute url-maps describe pae-web-http-redirect --global; then skip pae-web-http-redirect; else
		redirect_map="$(mktemp)"
		printf 'name: pae-web-http-redirect\ndefaultUrlRedirect:\n  httpsRedirect: true\n  redirectResponseCode: MOVED_PERMANENTLY_DEFAULT\n' >"$redirect_map"
		gc compute url-maps import pae-web-http-redirect --global --source "$redirect_map" ||
			{ rm -f "$redirect_map"; exit 1; }
		rm -f "$redirect_map"
	fi
	if exists gc compute target-http-proxies describe pae-web-http-proxy --global; then skip pae-web-http-proxy; else
		gc compute target-http-proxies create pae-web-http-proxy --global --url-map pae-web-http-redirect
	fi
	if exists gc compute forwarding-rules describe pae-web-http-rule --global; then skip pae-web-http-rule; else
		gc compute forwarding-rules create pae-web-http-rule --global --load-balancing-scheme EXTERNAL_MANAGED \
			--address pae-web-ip --ports 80 --target-http-proxy pae-web-http-proxy
	fi
	echo "    point ${PUBLIC_DOMAIN}'s DNS A record at ${lb_ip}; then https://${PUBLIC_DOMAIN}"
	echo "    certificate status: gcloud compute ssl-certificates describe ${lb_cert} --global --project ${PROJECT}"
else
	# Never removed automatically (an empty config must not take prod's front door down); see
	# README.md for removing it by hand.
	if exists gc compute forwarding-rules describe pae-web-https-rule --global; then
		echo "    note: a load balancer exists but config/${ENV}.env has no PUBLIC_DOMAIN (left as it is)"
	fi
fi

for disk in "$VM" "$DATA_DISK"; do
	if gcv compute disks describe "$disk" --zone "$ZONE" --format 'value(resourcePolicies)' | grep -q "/${SNAPSHOT_POLICY}"; then
		skip "snapshot schedule on ${disk}"
	else
		gc compute disks add-resource-policies "$disk" --zone "$ZONE" --resource-policies "$SNAPSHOT_POLICY"
	fi
done

step "Done (${ENV})"
egress_ip="$(gcv compute addresses describe "$EGRESS_IP_NAME" --region "$REGION" --format 'value(address)')"
vm_external_ip="$(gcv compute instances describe "$VM" --zone "$ZONE" --format 'value(networkInterfaces[0].accessConfigs[0].natIP)')"
cat <<SUMMARY
    VM:            ${VM} (${PROJECT}, ${ZONE}), reach it with: make ssh env=${ENV}
    Egress IP:     ${vm_external_ip:-$egress_ip} (sites with an allow_list cloud link allow this address)
    Images from:   ${REGION}-docker.pkg.dev/${REGISTRY_PROJECT}/${REGISTRY_REPO}
    Backup bucket: gs://${BACKUP_BUCKET}

    API keys to add (values typed by the owner, never committed):
      gcloud secrets versions add intelli-gateway-anthropic-api-key --project ${PROJECT} --data-file=-
      gcloud secrets versions add intelli-gateway-open-meteo-api-key --project ${PROJECT} --data-file=-
SUMMARY
if [ "$ENV" = prod ]; then
	cat <<SUMMARY

    GitHub repository variables (Settings > Secrets and variables > Actions > Variables), not secrets:
      GCP_WORKLOAD_IDENTITY_PROVIDER = projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${WIF_POOL}/providers/${WIF_PROVIDER}
      GCP_CI_SERVICE_ACCOUNT         = ${CI_SA_EMAIL}
SUMMARY
fi
