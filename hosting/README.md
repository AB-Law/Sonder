# Hosting

One server on the internet that invited people use in the browser
([hosted mode](../docs/decisions/0004-hosted-mode.md)). Running your own copy
with `docker compose up` is unchanged.

**Do not put it where others can reach it** until invitations (#309) and the
security check (#315) are done: until then anyone who finds it can sign up.

To set it up, update it or restore it, follow [the steps](setup.md).

## What is here

- [compose.hosted.yaml](../compose.hosted.yaml) is laid over `compose.yaml`.
- [Caddyfile](Caddyfile): HTTPS.
- [env.example](env.example): the settings, to copy to `.env` on the server.
- [nightly.sh](nightly.sh): the nightly backup and check.
- [offsite.sh](offsite.sh): encrypted copies away from the server.

## Rules that must stay true

1. Only Caddy publishes ports: 80 and 443.
2. There is no default password. Without its settings, nothing starts.
3. The sign-in cookie is sent over HTTPS only.
4. A backup leaves the server only encrypted.
5. No request log is kept by Caddy.
6. The server takes a visitor's address only from its own proxies.

## Decisions

- One server with Docker Compose. Several servers are not planned.
- [Caddy](https://github.com/caddyserver/caddy) (Apache-2.0) gets and renews
  certificates by itself.
- [restic](https://github.com/restic/restic) (BSD-2-Clause) encrypts and keeps
  the copies, in any store it supports. They are dropped after 30 days, so that
  what someone deletes does not stay for ever.
- The alerts come from outside the server, which cannot report that it is down.
- The secret that unlocks the saved AI keys is not backed up, as for every
  copy. After a restore on a new server, people enter their keys again.
- No model reads notes on this server. With no cloud key, notes wait.

## Tests

[test_compose_hosted.py](../server/tests/hosting/test_compose_hosted.py) reads
the merged settings (`HOST-13`). By hand, on the real server: `HOST-13` and
`HOST-14` in [the steps](setup.md).

## Where to look next

- [Backup and restore](../backup/README.md)
