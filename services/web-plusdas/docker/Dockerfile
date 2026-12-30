# syntax=docker/dockerfile:1
# web-plusdas image: the SPA built to static files, served by nginx, which also proxies /api to
# backend-ot so the browser only ever talks to its own origin.
# Build context: services/web-plusdas (never the monorepo root).
#
# One image for every environment: nothing environment-specific is baked into the bundle.
# At container start nginx renders docker/nginx/default.conf.template (API_UPSTREAM,
# POWERFLOW_UPSTREAM, INTELLI_GATEWAY_UPSTREAM, OPTIMIZER_UPSTREAM) and 40-app-config.sh writes /config.js
# (APP_API_BASE_URL, APP_POWERFLOW_BASE_URL, APP_INTELLI_GATEWAY_BASE_URL, APP_OPTIMIZER_BASE_URL). See .env.example.

# ---- build: node + npm ci from package-lock.json -------------------------------------------
FROM node:24-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# ---- serve: nginx, non-root ---------------------------------------------------------------------
# nginx-unprivileged runs every nginx process as uid 101 (not root), so it listens on 8080: a
# port below 1024 needs root. Same nginx release as the official nginx:1.30-alpine.
FROM nginxinc/nginx-unprivileged:1.30-alpine
# The official image renders /etc/nginx/templates/*.template into /etc/nginx/conf.d/ with
# envsubst at start, substituting only variables that are set (so nginx's own $uri etc. survive).
COPY docker/nginx/default.conf.template /etc/nginx/templates/default.conf.template
# Included by the server block and its locations; outside conf.d, which nginx loads on its own.
COPY docker/nginx/security-headers.conf /etc/nginx/snippets/security-headers.conf
COPY docker/config.js.template /etc/nginx/app/config.js.template
COPY --chmod=755 docker/40-app-config.sh /docker-entrypoint.d/40-app-config.sh
COPY --from=builder /app/dist /usr/share/nginx/html
# The site stays root-owned (read-only to nginx); only /config.js, which 40-app-config.sh writes
# at start, belongs to nginx.
USER root
RUN chown 101:0 /usr/share/nginx/html/config.js
USER 101

# Standalone defaults; compose overrides them (dev stack: http://backend-ot:8000,
# http://powerflow:8000, http://intelli-gateway:8000 and http://optimizer:8000).
ENV API_UPSTREAM=http://host.docker.internal:8000 \
    POWERFLOW_UPSTREAM=http://host.docker.internal:8020 \
    INTELLI_GATEWAY_UPSTREAM=http://host.docker.internal:8030 \
    OPTIMIZER_UPSTREAM=http://host.docker.internal:8010 \
    NGINX_RESOLVER=127.0.0.11 \
    APP_API_BASE_URL=/api \
    APP_POWERFLOW_BASE_URL=/powerflow-api \
    APP_INTELLI_GATEWAY_BASE_URL=/intelli-gateway-api \
    APP_OPTIMIZER_BASE_URL=/optimizer-api

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1
