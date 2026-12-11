#!/bin/sh
# Provision a box for an edge-mode site (run once, as root, on the box, in the office before shipping).
#
#   sudo sh provision.sh --image <registry/pae-edge-collector:sha> --cloud-url <https://plusdas host>
#
# Installs Docker (if missing) and the edge-collector systemd service, writes
# /etc/edge-collector/config.env, and creates an empty token file. Then pair the box in PlusDAS
# (Manage Sites > Edge collector) and write the token, shown once there, onto the box:
#
#   sudo sh -c 'umask 077 && cat > /etc/edge-collector/token'   (paste the token, then Ctrl-D)
#   sudo systemctl restart edge-collector
#
# Safe to run again: it updates the image and the cloud address, and keeps the token and the data.
# Image pull permission and remote access to boxes are not decided yet (deploy/PLAN.md, Stage 6c):
# for now the image must be pullable (docker login done by hand, or loaded with docker load).
set -eu

image=""
cloud_url=""
while [ $# -gt 0 ]; do
	case "$1" in
	--image) image=$2; shift 2 ;;
	--cloud-url) cloud_url=$2; shift 2 ;;
	*) echo "provision.sh: unknown argument $1" >&2; exit 2 ;;
	esac
done
if [ -z "$image" ] || [ -z "$cloud_url" ]; then
	echo "usage: sudo sh provision.sh --image <image:tag> --cloud-url <https://host>" >&2
	exit 2
fi
if [ "$(id -u)" -ne 0 ]; then
	echo "provision.sh: run as root" >&2
	exit 1
fi

here=$(cd "$(dirname "$0")" && pwd)

if ! command -v docker >/dev/null 2>&1; then
	echo "==> installing Docker (distribution package)"
	if command -v apt-get >/dev/null 2>&1; then
		apt-get update -q && apt-get install -y -q docker.io
	else
		echo "provision.sh: install Docker first (no apt-get here)" >&2
		exit 1
	fi
fi
systemctl enable --now docker

echo "==> config"
install -d -m 755 /etc/edge-collector
# The container runs as uid 999 (the image's app user): it owns its state directory.
install -d -m 700 -o 999 -g 999 /var/lib/edge-collector
umask 077
cat >/etc/edge-collector/config.env <<EOF
EDGE_IMAGE=$image
EDGE_CLOUD_URL=$cloud_url
EOF
if [ ! -f /etc/edge-collector/token ]; then
	: >/etc/edge-collector/token
fi
chown 999:999 /etc/edge-collector/token
chmod 600 /etc/edge-collector/token
umask 022

echo "==> image $image"
docker pull "$image" || echo "provision.sh: could not pull $image yet; the service retries at start" >&2

echo "==> service"
install -m 644 "$here/edge-collector.service" /etc/systemd/system/edge-collector.service
systemctl daemon-reload
systemctl enable edge-collector
systemctl restart edge-collector

echo "done. The box waits for its token: pair it in PlusDAS, write /etc/edge-collector/token, restart."
echo "Check: systemctl status edge-collector; journalctl -u edge-collector -f"
