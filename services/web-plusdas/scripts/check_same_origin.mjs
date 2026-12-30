// Integration check for a RUNNING web-plusdas container: the SPA is served with the right
// cache headers, /api reaches backend-ot, /powerflow-api powerflow and /intelli-gateway-api
// intelli-gateway on the same origin, and /api and /powerflow-api need a login (nginx auth_request).
// Node stdlib only (fetch).
//
// Usage: node scripts/check_same_origin.mjs [--url http://localhost:5173]
// Run by `make test-integration`. Needs the root dev stack (`make up` at the repo root) or a
// standalone `make up` here with backend-ot reachable.

const urlFlag = process.argv.indexOf("--url");
const baseUrl = (urlFlag > -1 ? process.argv[urlFlag + 1] : "http://localhost:5173").replace(/\/$/, "");

const failures = [];
const check = (name, passed, detail = "") => {
  console.log(`${passed ? "ok  " : "FAIL"} ${name}${detail ? ` (${detail})` : ""}`);
  if (!passed) failures.push(name);
};

async function get(path, cookie) {
  const headers = cookie ? { cookie } : {};
  const response = await fetch(`${baseUrl}${path}`, { redirect: "manual", headers });
  return { response, body: await response.text() };
}

// The dev stack's demo login (demo@plusdas.local, created by make up), or CHECK_EMAIL / CHECK_PASSWORD.
const LOGIN = {
  email: process.env.CHECK_EMAIL ?? "demo@plusdas.local",
  password: process.env.CHECK_PASSWORD ?? "demo-password",
};

/** The session cookie ("name=value"), or null when that login doesn't exist here. */
async function login() {
  const response = await fetch(`${baseUrl}/intelli-gateway-api/v1/auth/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(LOGIN),
  });
  await response.text();
  if (response.status !== 200) return null;
  return response.headers.get("set-cookie")?.split(";")[0] ?? null;
}

async function main() {
  try {
    await get("/");
  } catch {
    console.error(`check_same_origin: nothing answers on ${baseUrl}; start the dev stack first (make up)`);
    return 2;
  }

  const root = await get("/");
  check("/ serves the app shell", root.response.status === 200 && root.body.includes('<div id="root">'));
  check("/ is not cached", root.response.headers.get("cache-control") === "no-cache",
    root.response.headers.get("cache-control") ?? "no header");
  check("index.html loads /config.js", root.body.includes('src="/config.js"'));

  // server_tokens off: no nginx version in the Server header or on nginx's own error pages.
  const hasVersion = (text) => /nginx\/\d/.test(text ?? "");
  check("Server header has no nginx version", !hasVersion(root.response.headers.get("server")),
    root.response.headers.get("server") ?? "no header");
  const missingAsset = await get("/assets/does-not-exist.js");
  check("nginx error page has no version",
    missingAsset.response.status === 404 && !hasVersion(missingAsset.body),
    `status ${missingAsset.response.status}`);

  const deepRoute = await get("/sites/manage");
  check("client-side route falls back to index.html",
    deepRoute.response.status === 200 && deepRoute.body.includes('<div id="root">'));

  const config = await get("/config.js");
  check("/config.js sets window.__APP_CONFIG__", config.body.includes("window.__APP_CONFIG__"));
  check("/config.js is never cached", config.response.headers.get("cache-control") === "no-store",
    config.response.headers.get("cache-control") ?? "no header");

  const assetPath = root.body.match(/\/assets\/[^"']+\.js/)?.[0];
  if (assetPath) {
    const asset = await get(assetPath);
    check(`${assetPath} is cached immutably`,
      (asset.response.headers.get("cache-control") ?? "").includes("immutable"));
  } else {
    check("index.html references a hashed /assets/*.js bundle", false);
  }

  // Liveness stays open (the deploy checks it through this origin); readiness, which reports the
  // databases' state, is internal only.
  const health = await get("/api/healthz");
  const healthJson = (health.response.headers.get("content-type") ?? "").includes("application/json");
  check(`/api/healthz reaches backend-ot through ${baseUrl} without a login`,
    health.response.status === 200 && healthJson, `status ${health.response.status}`);
  for (const internalPath of ["/api/readyz", "/intelli-gateway-api/readyz"]) {
    const readiness = await get(internalPath);
    check(`${internalPath} is not served through ${baseUrl}`, readiness.response.status === 404,
      `status ${readiness.response.status}`);
  }

  // Everything else on /api, /powerflow-api and /optimizer-api needs a session (nginx asks
  // intelli-gateway).
  for (const apiPath of ["/api/sites", "/powerflow-api/sites", "/optimizer-api/sizing/studies"]) {
    const anonymous = await get(apiPath);
    check(`${apiPath} without a session is 401`, anonymous.response.status === 401,
      `status ${anonymous.response.status}`);
  }
  const cookie = await login();
  if (cookie) {
    const sites = await get("/api/sites", cookie);
    const sitesJson = (sites.response.headers.get("content-type") ?? "").includes("application/json");
    check(`/api/sites reaches backend-ot through ${baseUrl} when logged in`,
      sites.response.status === 200 && sitesJson, `status ${sites.response.status}`);
  } else {
    console.log(`skip logged-in checks: no login ${LOGIN.email} (the gateway creates it at startup: DEMO_USER_PASSWORD)`);
  }

  const powerflow = await get("/powerflow-api/health");
  const powerflowJson = (powerflow.response.headers.get("content-type") ?? "").includes("application/json");
  check(`/powerflow-api/health reaches powerflow through ${baseUrl}`,
    powerflow.response.status === 200 && powerflowJson, `status ${powerflow.response.status}`);

  const gateway = await get("/intelli-gateway-api/healthz");
  const gatewayJson = (gateway.response.headers.get("content-type") ?? "").includes("application/json");
  check(`/intelli-gateway-api/healthz reaches intelli-gateway through ${baseUrl}`,
    gateway.response.status === 200 && gatewayJson, `status ${gateway.response.status}`);

  // Security headers on every kind of response: the app shell, the locations with their own
  // add_header (nginx drops inherited headers there), a proxied API answer and an error.
  const SECURITY_HEADERS = {
    "content-security-policy": "default-src 'self'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "x-frame-options": "DENY",
  };
  const headerPaths = ["/", "/index.html", "/config.js", assetPath, "/api/healthz", "/api/sites"]
    .filter(Boolean);
  for (const path of headerPaths) {
    const { response } = await get(path);
    const missing = Object.entries(SECURITY_HEADERS)
      .filter(([name, expected]) => !(response.headers.get(name) ?? "").includes(expected))
      .map(([name]) => name);
    check(`${path} sends the security headers`, missing.length === 0,
      missing.length ? `missing: ${missing.join(", ")}` : `status ${response.status}`);
  }

  // client_max_body_size 2m: a body just over backend-ot's 1 MB CSV limit still reaches the
  // upstream (which answers with its own status); a far bigger one is stopped by nginx (413).
  // Sent to the gateway's healthz, which only answers GET (405): no login attempt, no side effect.
  const postBody = async (bytes) => {
    const response = await fetch(`${baseUrl}/intelli-gateway-api/healthz`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: "x".repeat(bytes),
    });
    await response.text();
    return response.status;
  };
  const midStatus = await postBody(1_500_000);
  check("a 1.5 MB body reaches the upstream", midStatus !== 413, `status ${midStatus}`);
  const hugeStatus = await postBody(3_000_000);
  check("a 3 MB body is stopped by nginx", hugeStatus === 413, `status ${hugeStatus}`);

  console.log(failures.length ? `RESULT: ${failures.length} check(s) failed` : "RESULT: same-origin OK");
  return failures.length ? 1 : 0;
}

// Set exitCode and let Node exit on its own: process.exit() while fetch's keep-alive sockets
// are still closing crashes Node on Windows (libuv assertion in src/win/async.c).
process.exitCode = await main();
