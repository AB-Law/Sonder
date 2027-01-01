# Builds the web app and serves it, passing /api on to the server. compose.yaml
# gives it the server's folder, under the name "server".

# The web app's API client is made from the server's code.
FROM python:3.13-slim AS api-description
RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /server
COPY --from=server pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY --from=server . .
RUN uv run --frozen --no-dev python -m sonder.api.openapi /openapi.json

FROM node:24-slim AS build
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
COPY --from=api-description /openapi.json node_modules/.cache/openapi.json
# Not `npm run build`, which would make the description again and needs uv.
RUN npx openapi-ts && npx vite build

# nginx's own registry, which gets each release first. Dependabot watches it.
FROM ghcr.io/nginx/nginx-unprivileged:1.30.9-alpine
# The image already runs as this unprivileged user. Said here so a change
# upstream cannot make it run as root.
USER 101
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
