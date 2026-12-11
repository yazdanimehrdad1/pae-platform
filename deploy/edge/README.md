# deploy/edge: the box at an edge-mode site

An edge-mode site gets one of our standard x86 boxes. The box runs `services/edge-collector` as a
Docker container that systemd keeps running. It reads the site's Modbus devices on the OT network,
queues the readings on disk, and pushes them to PlusDAS over outbound HTTPS. The box opens no port
and the cloud never calls it. This folder is how a box is set up (PLAN.md Stage 6c).

| File | Where it goes on the box |
|---|---|
| `provision.sh` | run once as root: Docker, config, token file, service |
| `edge-collector.service` | `/etc/systemd/system/` (installed by provision.sh) |
| `config.env.example` | `/etc/edge-collector/config.env` (written by provision.sh): image and cloud address |

The token is in `/etc/edge-collector/token` (mode 600). The plan cache and the queue are in
`/var/lib/edge-collector`.

## Getting a box running at a site
1. **In the office:** install the standard OS (Debian/Ubuntu), copy this folder over, then run
   `sudo sh provision.sh --image <registry>/pae-edge-collector:<approved sha> --cloud-url https://<PlusDAS host>`.
2. **In PlusDAS:** set the site to **Edge collector** on Manage Sites, then open its Edge collector
   dialog. Pair the box (name, and the site aggregator's address on the site network), and copy the
   token, which is shown only once, onto the box:
   `sudo sh -c 'umask 077 && cat > /etc/edge-collector/token' && sudo systemctl restart edge-collector`.
3. **On site:** one network port goes to the OT network (where the RTAC is), the other to the
   internet (outbound HTTPS only). The box's clock must be right (NTP): readings carry its time.
4. **The box starts by itself:** it fetches its poll plan, caches it, and starts polling. From then on
   it keeps collecting through WAN outages and backfills when the link returns.
5. **Check:** the Edge collector dialog shows Online, a last contact, the point list "Current", and
   a newest reading; readings appear in the Historian.

## Updates
Same release as the cloud: CI pushes `pae-edge-collector:<sha>` with every `main` commit. A box is
moved to a release only after it is approved for prod. Run provision.sh again with the new
`--image`; it keeps the token and the queue. **Not decided yet:** how boxes get permission to pull
images, and remote shell access to boxes for support. Until then an update is done by hand.

## Troubleshooting
- `journalctl -u edge-collector -f` shows the collector's log.
- "cloud refused the box (401)": the token is wrong or was replaced. Write the current one.
- "(409)": the site isn't in edge mode in PlusDAS.
- The queue (`/var/lib/edge-collector/queue.sqlite3`) holds what hasn't reached the cloud yet.
  Never delete it while readings are waiting.
