# Set up, update and restore the server

Commands run on the server, as root, in `/opt/sonder`. Read the warning in
[the overview](README.md) first.

## Before you start

- A server with Ubuntu, 8 GB of memory, which leaves room for search by
  meaning. What that uses has not been measured yet: see below.
- About 15 GB of free disk before your writing: Ollama's image alone takes 9 GB.
- A domain name.
- A private bucket at a storage company other than the server's. For
  Backblaze B2: set its lifecycle to **Keep only the last version** (otherwise
  dropped copies are only hidden, not deleted), and make an application key for
  that bucket alone.

## Set up

1. At the server company, let in only TCP 22, 80 and 443, and UDP 443. Use its
   firewall: Docker goes around `ufw`. Sign in with an SSH key, not a password,
   and turn on automatic security updates.
2. Point the domain's `A` record at it. Add no `AAAA` record: over IPv6, Docker
   would hide each visitor's address from Sonder.
3. Install [Docker Engine](https://docs.docker.com/engine/install/ubuntu/). It
   starts at boot, and so then does Sonder.
4. Get Sonder and fill in the settings:

   ```sh
   git clone https://github.com/AB-Law/Sonder /opt/sonder
   cd /opt/sonder
   cp hosting/env.example .env
   chmod 600 .env
   nano .env
   ```

   **Save a copy of `.env` in your password manager.**
5. Start it: `docker compose up -d --build`. The first time, this downloads
   Ollama and the model for search by meaning. Open `https://your-domain`.
6. Make the first backup: `./hosting/nightly.sh`. Then run it every night:

   ```sh
   echo '30 2 * * * root /opt/sonder/hosting/nightly.sh >>/var/log/sonder-nightly.log 2>&1' >/etc/cron.d/sonder
   ```

## Invite someone

```sh
docker compose run --rm api python -m sonder.cli.invite
```

It works once and lasts 7 days. Make your own account this way first.

## Alerts

- **The site is down:** at a monitor such as
  [UptimeRobot](https://uptimerobot.com), watch
  `https://your-domain/api/health/ready` and have it email you.
- **A night failed**, or a part such as the worker stopped: at
  [Healthchecks](https://healthchecks.io), make a check with a period of one
  day, and put its address in `SONDER_HEARTBEAT_URL`. It emails you when the
  call does not come.

Try the first one: `docker compose stop api`, wait for the email, then
`docker compose start api`.

## Update

```sh
./hosting/nightly.sh
git pull
docker compose pull db caddy meaning
docker compose up -d --build
curl https://your-domain/api/health/ready
```

The database is brought up to date by itself. An older Sonder cannot use a newer
database, so to go back, check out the old version and restore the backup made
just before the update, with `--replace`.

## Restore on a new server

1. Do steps 1 to 4 of setting up, with your saved `.env`. Point the domain at
   the new server.
2. Bring back the latest copy, load it and start:

   ```sh
   docker compose run --rm offsite fetch
   docker compose run --rm restore sonder-fetched-<date>-<time>.tar
   docker compose up -d --build
   ```

3. Sign in again. Then do steps 5 and 6.

A backup still holds accounts that were deleted after it was made, and restoring
brings them back. Note who has deleted an account since, and delete those again.

`docker compose run --rm offsite list` shows older copies, and `fetch <id>`
brings one back. Over data that is already there, first run
`docker compose stop api worker` and add `--replace` after the file name.

## Check by hand

- **HOST-13:** from another computer,
  `nmap -Pn -p- your-domain` shows only 22, 80 and 443.
- **HOST-14:** on a second, clean server, restore as above, and open a note and
  a picture. Delete that server afterwards.

## The memory search by meaning uses

This starts only the model, with the real one, on any computer with Docker. It
is kept apart from a Sonder already there. In PowerShell:

```powershell
$env:SONDER_DB_PASSWORD = "unused"
$env:SONDER_DOMAIN = "localhost"
$try = "-p", "sondertry", "-f", "compose.yaml", "-f", "compose.hosted.yaml"
docker compose @try up -d meaning
docker compose @try exec meaning ollama run bge-m3 "wanting power"
docker stats --no-stream sondertry-meaning-1
docker compose @try down -v
Remove-Item Env:SONDER_DB_PASSWORD, Env:SONDER_DOMAIN
```

`MEM USAGE` is the figure. The last lines remove what was made.

## A forgotten password

`docker compose run --rm api python -m sonder.cli.reset_password --account <email>`
