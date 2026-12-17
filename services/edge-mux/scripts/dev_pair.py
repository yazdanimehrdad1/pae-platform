"""Pair (or unpair) the dev stack's edge mux with a site, through backend-ot's API.

Dev only, called by `make dev-pair` / `make dev-unpair`. `pair` sets the site to edge mode, pairs a
box with it (replacing the token if one is paired) and prints ONLY the token on stdout, which the
Makefile pipes into the container. `unpair` removes the pairing and sets the site back to cloud.
backend-ot needs an admin's access token: BACKEND_OT_TOKEN (the root `make seed-edge-site` passes
one). Standard library only.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BOX_NAME = "dev-stack edge-mux"
TOKEN_ENV = "BACKEND_OT_TOKEN"


def headers() -> dict[str, str]:
    token = os.environ.get(TOKEN_ENV, "").strip()
    auth = {"Authorization": f"Bearer {token}"} if token else {}
    return {"Content-Type": "application/json", **auth}


def call(api: str, method: str, path: str, body: object | None = None) -> tuple[int, object]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        f"{api.rstrip('/')}/api{path}", data=data, method=method, headers=headers()
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


def require(status: int, payload: object, expected: tuple[int, ...], what: str) -> object:
    if status not in expected:
        sys.exit(f"dev_pair: {what} failed ({status}): {payload}")
    return payload


def site_id_by_name(api: str, name: str) -> int:
    sites = require(*call(api, "GET", "/sites"), (200,), "listing the sites")
    assert isinstance(sites, list)
    matches = [site["site_id"] for site in sites if isinstance(site, dict) and site.get("name") == name]
    if not matches:
        sys.exit(f"dev_pair: no site named {name!r} (seed it first: make seed-edge-site)")
    return int(matches[0])


def pair(api: str, site: int, aggregator: str) -> None:
    host, _, port = aggregator.partition(":")
    settings = {"name": BOX_NAME, "aggregator_host": host or None, "aggregator_port": int(port or 502)}
    require(*call(api, "PUT", f"/sites/{site}", {"acquisition_mode": "edge"}), (200,), "setting the site to edge")
    status, payload = call(api, "POST", f"/edge-muxes/site/{site}", settings)
    if status == 409:  # already paired: keep the pairing, give it these settings and a new token
        require(*call(api, "PUT", f"/edge-muxes/site/{site}", settings), (200,), "updating the pairing")
        status, payload = call(api, "POST", f"/edge-muxes/site/{site}/token")
    result = require(status, payload, (200, 201), "pairing")
    assert isinstance(result, dict)
    sys.stdout.write(result["token"])


def unpair(api: str, site: int) -> None:
    require(*call(api, "DELETE", f"/edge-muxes/site/{site}"), (200, 404), "unpairing")
    require(*call(api, "PUT", f"/sites/{site}", {"acquisition_mode": "cloud"}), (200,), "setting the site to cloud")
    print(f"site {site}: unpaired, back to cloud polling", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["pair", "unpair"])
    parser.add_argument("--api", required=True, help="backend-ot, e.g. http://localhost:8000")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--site", type=int, help="the site id")
    which.add_argument("--site-name", help="the site name, e.g. 'Site With Edge Box'")
    parser.add_argument("--aggregator", default="mock-modbus:502", help="host:port on the site network")
    args = parser.parse_args()
    site = args.site if args.site is not None else site_id_by_name(args.api, args.site_name)
    if args.action == "pair":
        pair(args.api, site, args.aggregator)
    else:
        unpair(args.api, site)


if __name__ == "__main__":
    main()
