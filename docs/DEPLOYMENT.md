# Setup and deployment

## Local development

Prerequisites: Python 3.12+, Node.js 24 LTS, npm, and internet for initial dependency installation. No PostgreSQL/Redis installation is required for local mode.

From the project root: `python scripts/dev.py --setup`. Subsequent runs: `python scripts/dev.py`. Open http://localhost:3000. Use `localhost`, not a different hostname, unless you update `WEB_ORIGIN` too.

The launcher uses a project virtual environment and a local SQLite database in `services/api`. It applies Alembic migrations, seeds the catalog idempotently, and starts the API, one polling worker, and Next dev server. Ctrl+C stops the services. `--setup-only` prepares dependencies/data without launching them.

Copy `.env.example` to `.env` for custom judge settings. The launcher reads simple KEY=VALUE entries; it never evaluates shell code. No real credentials belong in Git.

## Connect the code judge

Use your own isolated, patched Judge0 installation or an account you control with a managed Judge0 provider. This package does not bundle a privileged sandbox or assume that a public demonstration endpoint is available.

Configuration shared by API and workers:

| Variable | Meaning |
|---|---|
| `JUDGE0_URL` | Base URL of your Judge0 API, without a trailing slash |
| `JUDGE0_AUTH_TOKEN` | Optional `X-Auth-Token` for a self-hosted endpoint |
| `JUDGE0_RAPIDAPI_KEY` | Optional managed-provider API key |
| `JUDGE0_RAPIDAPI_HOST` | Corresponding managed-provider host header |
| `JUDGE0_LANGUAGE_IDS` | JSON object mapping python/cpp/java to your installed language IDs |

Default language IDs are Python 71, C++ 54, and Java 62; verify these with your actual endpoint's `/languages` response. Compiler versions vary by Judge0 installation. Pin the judge image/runtime versions in your own infrastructure if you need reproducibility across upgrades.

The adapter uses POST `/submissions?base64_encoded=true&wait=false` and polls GET `/submissions/{token}`. It requests no networking, 2 CPU seconds, a bounded wall time, 128 MB memory, 60 processes/threads, and 64 KB file size. Check these options against the chosen provider's policy. Submitted code must have no access to the API network, PostgreSQL/Redis, cloud metadata endpoints, or application secrets. Do not mount a Docker socket in the web/API containers.

Verify with a sample Python solution for Array Total:

```python
import sys
values = list(map(int, sys.stdin.read().split()))
print(sum(values[1:]))
```

Then deliberately try a wrong answer, compilation error, runtime error, and infinite loop. Confirm the corresponding verdicts and execution-service resource limits before admitting untrusted users. The integration adapter was contract-tested during this build; an authenticated live Judge0 endpoint was not available.

## PostgreSQL + Celery with Docker

1. Copy `.env.example` to `.env`; set a strong PostgreSQL password using URL-safe characters.
2. Configure Judge0 if algorithm execution is needed.
3. Run `docker compose up --build -d`.
4. Inspect `docker compose ps` and `docker compose logs api worker beat`.
5. In local development only, run `docker compose exec api python -m app.seed --demo`.
6. For a real environment, instead create an administrator with `docker compose exec api python -m app.seed --admin`.

The web server is exposed only at 127.0.0.1:3000. Database and broker ports are not exposed. The migration container exits successfully before the API/workers start. Named volumes persist PostgreSQL and Redis data. `docker compose down` keeps these volumes; `docker compose down -v` deletes them and must only be used deliberately on disposable data.

To promote a registered faculty account:

```bash
docker compose exec api python -m app.manage faculty@example.com faculty
```

Workers use leases and idempotent commits. Start additional replicas with `docker compose up -d --scale worker=3`; tune their concurrency to the capacity and rate limits of your judge service. Keep a single beat scheduler.

## Production configuration

Set `ENVIRONMENT=production`, `COOKIE_SECURE=true`, and `WEB_ORIGIN=https://your-domain`. Compose already sets `QUEUE_MODE=celery` and PostgreSQL; production startup rejects insecure cookie/origin/database/queue combinations.

Use the v4.1 Caddy overlay below for the supplied HTTPS topology. If substituting another reverse proxy, preserve Host/Origin, bound request bytes and timeouts, keep API/broker ports private, and configure trusted forwarding only from that proxy. Do not enable wildcard CORS.

Next's backend rewrite target is baked at build time (`API_INTERNAL_URL`), so rebuild the web image if changing the internal API address. Judge secrets exist only on the API/worker side; they are never sent to the browser.

Backup PostgreSQL before migrations. Test restore procedures on a separate database, monitor queue backlog and worker errors, and verify the real Judge0 deployment. `/api/health` checks the application database and reports whether a judge URL is configured; it does not certify that the external judge is reachable. Interactive API docs are available at `/api/docs` in development and disabled in production.

Docker/PostgreSQL/Celery deployment has a CI configuration and was reviewed in this environment, but could not be launched here because Docker and PostgreSQL executables were unavailable. Run the supplied CI and an actual deployment smoke test before describing the service as production-tested.

## Troubleshooting

- **Code execution not configured:** set `JUDGE0_URL` for both API and worker, then restart. SQL does not need Judge0.
- **Stuck QUEUED:** start the local worker or, in Docker, verify worker + beat + Redis. A crashed RUNNING lease can take up to 20 minutes to expire before recovery.
- **JUDGE_ERROR:** check the provider URL, auth headers, language IDs, account quota, allowed resource limits, and worker logs. No points are awarded for this infrastructure error.
- **Request origin not allowed:** open the exact `WEB_ORIGIN` hostname and scheme, or update the configuration and restart.
- **Port in use:** stop the old process before launching. The e2e runner refuses to use an already-running app so it cannot alter your normal data.
- **Windows file locks:** move the checkout outside OneDrive, stop Node/Python processes, and rerun setup.
- **Monaco missing:** run `npm ci` in `apps/web`; the postinstall script copies the editor's assets locally.

## v4.1 HTTPS deployment

The supplied overlay runs Caddy at the public edge. Use a Linux server with Docker Compose, persistent disk, DNS and ports 80/443 available. Keep PostgreSQL, Redis and the API private. A paid cloud account or domain is not included.

1. Set `DOMAIN=arena.your-domain.example` and `TLS_EMAIL=your-address` in `.env`. Generate a unique URL-safe database password of at least 24 characters (for example `python -c "import secrets; print(secrets.token_urlsafe(32))"`) and set `POSTGRES_PASSWORD` before initializing the database volume. Changing this variable does not change an existing database user's password.
2. Set the Judge0/provider values you intend to use. SQL works without an external judge. The overlay enforces production mode, secure cookies and `WEB_ORIGIN=https://$DOMAIN` for application services.
3. Point the domain's A/AAAA records at the host, then run:

```bash
docker compose -f compose.yaml -f compose.production.yaml config --quiet
docker compose -f compose.yaml -f compose.production.yaml up -d --build
curl --fail https://arena.your-domain.example/api/ready
```

Caddy obtains/renews TLS certificates and stores them in persistent volumes. Start with this direct-to-origin deployment. Public API traffic goes from Caddy directly to the private API, preserving the real peer IP for rate limiting. Only trusted internal services may reach API port 8000 because the overlay trusts proxy headers. The web debugging port remains bound to host loopback. No API, Redis or PostgreSQL port is published.

Use an admin account to review `/operations` and complete a real SQL submission after deployment. Verify your authorized Judge0 instance separately before enabling code languages. Review `/api/ready` externally as well as the operator alerts. Caddy certificate logs and application stdout should be retained by your host; container logs rotate at 10 MB × three files per service. The release has no published capacity claim.

## CDN policy

A CDN is optional for this app. Cache only `/_next/static/*` using Next's immutable headers and `/monaco/*` for one hour, respecting query keys and encoding. Purge Monaco paths on an editor upgrade, or allow the one-hour TTL to elapse. Bypass cache for `/api/*` and all HTML; never override no-store. Do not cache errors or responses that set cookies.

When adding a CDN, configure Caddy's trusted proxy ranges from the provider's current documentation and restrict origin ingress to those ranges. Do not trust arbitrary `X-Forwarded-For`. Until this is configured, peer-based limits will see the CDN address. The app does not create or bill a CDN account.

## Backup and restore verification

From the checkout root on the Docker host:

```bash
python scripts/backup.py /secure-backups/codearena-2026-10-01.dump
python scripts/restore-check.py /secure-backups/codearena-2026-10-01.dump restore_check_20261001
```

The backup uses PostgreSQL's consistent custom format, writes an owner-only temporary file and publishes the final file only after a successful dump. Existing files and paths inside the checkout are refused. Keep the destination on a filesystem supporting hard links. Copy backups to encrypted off-host storage, schedule them using your hosting scheduler, and test restoration regularly.

Restore-check accepts a trusted archive and only creates a new database prefixed `restore_check_`; it never overwrites the application database. It restores with exit-on-error and reports key table counts. The verification database remains for inspection; remove it manually after validation. Restore only archives you trust, because a database dump can contain executable SQL. For managed PostgreSQL, use that provider's snapshot/PITR tools or run equivalent PostgreSQL tools with your managed connection.

## Releases and version control

For the first upload to a new repository, follow [GITHUB_SETUP.md](GITHUB_SETUP.md). For later updates, review `git diff` and run the documented checks before committing. Preserve your repository history. No secrets, runtime database, dependency tree or backup belongs in a commit.

`.github/workflows/ci.yml` tests both SQLite and PostgreSQL, browser flows, migration round trips, container startup and Caddy configuration. `.github/workflows/release.yml` is a manually triggered delivery workflow: it first runs CI, then publishes API/web images to GHCR tagged with the exact Git commit, plus provenance/SBOM metadata. It does not change a live server. The repository owner must enable Actions/package publishing; no workflow or image was published from this workspace. The supplied Compose files build reviewed source locally; using published images requires setting `image:` to the verified SHA-tagged image in your deployment override.

For rollback, retain the prior images/source and a pre-migration backup. Prefer running the previous compatible app against the additive v4.1 schema; do not blindly downgrade and discard notifications/errors. Test the chosen rollback on a restored database first.
