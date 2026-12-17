"""E2E: nobody reaches backend-ot without a valid access token, and nginx is the way in.

Runs against the running dev stack (`make up`), from `make e2e-auth`:
1. Every route in backend-ot's contract, called directly with no token: 401, except the exempt
   ones (liveness/readiness checks; /api/edge/*, which an edge box calls with its own token and
   which answer 401 to no token as well, from that check).
2. A real token (BACKEND_OT_TOKEN, minted by intelli-gateway for the dev admin) works; the same
   token with its payload changed, signed with `alg: none`, or cut short: 401.
3. Through nginx (web-plusdas): /api without a session is 401; after logging in as the demo
   engineer it is 200; the token exchange is not reachable from outside (404); a change sent from
   another site is refused (403).

    uv run --no-project python scripts/e2e/check_auth.py [--api URL] [--web URL]

Standard library only. Exit status 0 when every check passes.
"""

from __future__ import annotations

import argparse
import base64
import http.cookiejar
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = REPO_ROOT / "contracts" / "openapi" / "backend-ot.openapi.json"
TOKEN_ENV = "BACKEND_OT_TOKEN"
# Routes that answer without a user's token (see backend-ot's CLAUDE.md).
OPEN_ROUTES = {"/api/healthz", "/api/readyz"}
EDGE_PREFIX = "/api/edge/"
# The dev stack's demo engineer (intelli-gateway creates it at startup: compose.yaml).
DEMO_LOGIN = {"email": "demo@plusdas.local", "password": "demo-password"}
PATH_PARAMETER = re.compile(r"\{[^}]+\}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: ANN002, ANN003, ANN201
        return None


def call(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: object | None = None,
    opener: urllib.request.OpenerDirector | None = None,
) -> int:
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    open_url = (opener or urllib.request.build_opener(NoRedirect)).open
    try:
        with open_url(request, timeout=15) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def tampered_tokens(token: str) -> dict[str, str]:
    header, payload, signature = token.split(".")
    claims = json.loads(unb64url(payload))
    more_sites = dict(claims, site_access="all", roles=["super_admin"], sub="999999")
    none_header = b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    return {
        "payload changed, old signature": f"{header}.{b64url(json.dumps(more_sites).encode())}.{signature}",
        "alg none, no signature": f"{none_header}.{payload}.",
        "signature cut short": f"{header}.{payload}.{signature[:-8]}",
        "not a JWT": "pae_edge_" + "x" * 43,
    }


def check_contract_routes(api_root: str) -> list[str]:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    failures: list[str] = []
    checked = 0
    for path, operations in contract["paths"].items():
        for method in operations:
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            if path in OPEN_ROUTES:
                continue
            url = api_root + PATH_PARAMETER.sub("1", path)
            body = {} if method in {"post", "put", "patch"} else None
            status = call(url, method.upper(), body=body)
            checked += 1
            if status != 401:
                failures.append(f"{method.upper()} {path} without a token: {status}, expected 401")
    print(f"  {checked} routes called without a token")
    return failures


def check_tokens(api_root: str, token: str) -> list[str]:
    failures: list[str] = []
    sites = f"{api_root}/api/sites"
    status = call(sites, headers={"Authorization": f"Bearer {token}"})
    if status != 200:
        failures.append(f"GET /api/sites with the dev admin's token: {status}, expected 200")
    for name, bad_token in tampered_tokens(token).items():
        status = call(sites, headers={"Authorization": f"Bearer {bad_token}"})
        if status != 401:
            failures.append(f"GET /api/sites with a token whose {name}: {status}, expected 401")
    return failures


def check_nginx(web: str) -> list[str]:
    failures: list[str] = []
    if (status := call(f"{web}/api/sites")) != 401:
        failures.append(f"nginx GET /api/sites without a session: {status}, expected 401")
    if (status := call(f"{web}/intelli-gateway-api/v1/auth/introspect")) != 404:
        failures.append(f"nginx GET the token exchange from outside: {status}, expected 404")
    jar = http.cookiejar.CookieJar()
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)
    login = call(f"{web}/intelli-gateway-api/v1/auth/login", "POST", body=DEMO_LOGIN, opener=browser)
    if login != 200:
        return [*failures, f"nginx login as {DEMO_LOGIN['email']}: {login}, expected 200"]
    if (status := call(f"{web}/api/sites", opener=browser)) != 200:
        failures.append(f"nginx GET /api/sites with a session: {status}, expected 200")
    # The client's own Authorization header is replaced by nginx (a forged token gains nothing).
    forged = {"Authorization": "Bearer forged"}
    if (status := call(f"{web}/api/sites", headers=forged, opener=browser)) != 200:
        failures.append(f"nginx GET /api/sites with a session and a forged header: {status}, expected 200")
    cross_site = {"Origin": "https://attacker.example", "Sec-Fetch-Site": "cross-site"}
    status = call(f"{web}/intelli-gateway-api/v1/auth/logout", "POST", headers=cross_site, opener=browser)
    if status != 403:
        failures.append(f"nginx cross-site POST: {status}, expected 403")
    if (status := call(f"{web}/api/sites", opener=browser)) != 200:
        failures.append(f"nginx GET /api/sites after the refused cross-site logout: {status}, expected 200")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default="http://localhost:8000", help="backend-ot, called directly")
    parser.add_argument("--web", default="http://localhost:5173", help="web-plusdas (nginx)")
    args = parser.parse_args()
    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        print(f"check_auth: {TOKEN_ENV} is not set (run it through `make e2e-auth`)", file=sys.stderr)
        return 2
    failures: list[str] = []
    print("backend-ot routes without a token:")
    failures += check_contract_routes(args.api.rstrip("/"))
    print("backend-ot with real and forged tokens:")
    failures += check_tokens(args.api.rstrip("/"), token)
    print("through nginx:")
    failures += check_nginx(args.web.rstrip("/"))
    for failure in failures:
        print(f"  FAIL {failure}")
    print("check_auth: " + ("OK" if not failures else f"{len(failures)} failure(s)"))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
