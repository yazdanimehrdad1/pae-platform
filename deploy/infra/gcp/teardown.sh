#!/usr/bin/env bash
# Delete everything of one environment that costs money while nothing runs, so it costs (almost)
# nothing until bootstrap.sh builds it again. The reverse of bootstrap.sh; idempotent: every step
# checks first, so re-running it after a partial failure finishes the job.
#
#   make cloud-down env=dev CONFIRM=dev [KEEP_BACKUPS=no]   (backs up first; see deploy/cloud/Makefile)
#
# Deleted (the data on the VM is gone; a backup in the bucket is the only copy):
#   the VM, its boot and data disks, their snapshots, the reserved addresses (public HTTP and the
#   NAT egress IP, so the next build gets new ones), Cloud NAT, and the HTTPS load balancer if any;
#   with KEEP_BACKUPS=no also the backup bucket.
# Kept (free or cents, and keeping them makes the next `make cloud-up` a plain rebuild):
#   the project, network, subnet, firewall rules, router, service accounts and IAM, the snapshot
#   schedule, Secret Manager secrets (API keys typed by the owner, the admin password, the token
#   signing key), and in prod the image registry and GitHub's Workload Identity Federation.
#
# Needs only gcloud, logged in as an owner of the project. Never reads a secret.
set -euo pipefail

ENV="${ENV:-}"
case "$ENV" in
prod)
	PROJECT="${PROJECT:-pae-platform-prod}"
	VM="pae-prod"
	;;
dev)
	PROJECT="${PROJECT:-pae-development}"
	VM="pae-dev"
	;;
*)
	echo "usage: ENV=prod|dev CONFIRM=<env> bash deploy/infra/gcp/teardown.sh   (make cloud-down env=prod|dev CONFIRM=<env>)" >&2
	exit 2
	;;
esac
if [ "${CONFIRM:-}" != "$ENV" ]; then
	echo "teardown deletes ${ENV}'s VM and all its data: pass CONFIRM=${ENV} to go ahead" >&2
	exit 2
fi
KEEP_BACKUPS="${KEEP_BACKUPS:-yes}"
if [ "$KEEP_BACKUPS" = no ] && [ "$ENV" = prod ] && [ "${CONFIRM_BACKUPS:-}" != prod ]; then
	echo "KEEP_BACKUPS=no deletes every prod backup too: pass CONFIRM_BACKUPS=prod as well" >&2
	exit 2
fi
REGION="${REGION:-us-central1}"
ZONE="${ZONE:-us-central1-a}"
DATA_DISK="${VM}-data"
PUBLIC_IP_NAME="${VM}-public-ip"
EGRESS_IP_NAME="pae-nat-egress-ip"
BACKUP_BUCKET="${PROJECT}-backups"

gc() { gcloud --project "$PROJECT" --quiet "$@"; }
# A gcloud value to use in the script: on Windows gcloud ends its lines with CRLF, so drop the CR.
gcv() { gc "$@" | tr -d '\r'; }
# Whether a resource exists: only gcloud's "not found" means gone. Any other error (permissions,
# network, API) stops the script, so a resource that still bills is never reported as gone.
exists() {
	local error
	if error="$("$@" 2>&1 >/dev/null)"; then
		return 0
	fi
	if grep -qiE "not found|notFound|404" <<<"$error"; then
		return 1
	fi
	printf 'gcloud failed (%s):\n%s\n' "$*" "$error" >&2
	exit 1
}
step() { printf '\n==> %s\n' "$*"; }
gone() { printf '    not there: %s\n' "$*"; }

step "HTTPS load balancer (if any), front to back"
# Same names as bootstrap.sh, as "<gcloud compute group>|<name and scope>". Each part is deleted
# before the parts it points at.
lb_parts=(
	"forwarding-rules|pae-web-https-rule --global"
	"forwarding-rules|pae-web-http-rule --global"
	"target-https-proxies|pae-web-https-proxy --global"
	"target-http-proxies|pae-web-http-proxy --global"
	"url-maps|pae-web-https --global"
	"url-maps|pae-web-http-redirect --global"
	"backend-services|pae-web-backend --global"
	"security-policies|pae-web-armor"
	"ssl-policies|pae-web-tls --global"
	"health-checks|pae-web-hc --global"
	"instance-groups unmanaged|pae-web-ig --zone ${ZONE}"
	"addresses|pae-web-ip --global"
	"firewall-rules|pae-allow-lb"
)
for part in "${lb_parts[@]}"; do
	group="${part%%|*}"
	name_and_scope="${part#*|}"
	# shellcheck disable=SC2086 # the words are separate gcloud arguments
	if exists gc compute $group describe $name_and_scope; then
		# shellcheck disable=SC2086
		gc compute $group delete $name_and_scope
	else
		gone "${name_and_scope%% *}"
	fi
done
# The managed certificate's name carries the domain: delete whichever exist.
# Listed first: a failed list inside the for line itself would be ignored (set -e doesn't see it).
certificates="$(gcv compute ssl-certificates list --global --filter 'name~^pae-web-cert-' --format 'value(name)')"
for cert in $certificates; do
	gc compute ssl-certificates delete "$cert" --global
done

step "VM ${VM} and its disks"
if exists gc compute instances describe "$VM" --zone "$ZONE"; then
	gc compute instances update "$VM" --zone "$ZONE" --no-deletion-protection
	gc compute instances delete "$VM" --zone "$ZONE" --delete-disks all
else
	gone "$VM"
fi
# Left over when a disk wasn't attached (an earlier partial run, or the VM deleted by hand).
for disk in "$VM" "$DATA_DISK"; do
	if exists gc compute disks describe "$disk" --zone "$ZONE"; then
		gc compute disks delete "$disk" --zone "$ZONE"
	fi
done

step "Snapshots of ${VM}'s disks (the schedule keeps them after the disks are gone)"
snapshots="$(gcv compute snapshots list --filter "sourceDisk~/disks/(${VM}|${DATA_DISK})\$" --format 'value(name)')"
if [ -n "$snapshots" ]; then
	# shellcheck disable=SC2086 # one name per word
	gc compute snapshots delete $snapshots
else
	gone "snapshots"
fi

step "Reserved addresses and Cloud NAT"
if exists gc compute routers nats describe pae-nat --router pae-router --region "$REGION"; then
	gc compute routers nats delete pae-nat --router pae-router --region "$REGION"
else
	gone pae-nat
fi
for address in "$PUBLIC_IP_NAME" "$EGRESS_IP_NAME"; do
	if exists gc compute addresses describe "$address" --region "$REGION"; then
		gc compute addresses delete "$address" --region "$REGION"
	else
		gone "$address"
	fi
done

step "Backup bucket gs://${BACKUP_BUCKET}"
if [ "$KEEP_BACKUPS" = no ]; then
	if exists gc storage buckets describe "gs://${BACKUP_BUCKET}"; then
		gc storage rm --recursive "gs://${BACKUP_BUCKET}"
	else
		gone "$BACKUP_BUCKET"
	fi
else
	echo "    kept (KEEP_BACKUPS=no deletes it): gcloud storage ls gs://${BACKUP_BUCKET}"
fi

step "Done (${ENV} torn down)"
cat <<SUMMARY
    Build it again with: make cloud-up env=${ENV}
    Still there, free or cents: network, firewall, router, service accounts, secrets$([ "$ENV" = prod ] && echo ", image registry, WIF")
SUMMARY
