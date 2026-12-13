# Contributing to Code Arena

Start with [the roadmap](docs/ROADMAP.md), the [architecture](docs/ARCHITECTURE.md), and existing issues. Bug reports should include steps to reproduce; feature requests should explain the user's problem and the smallest useful change. Use private vulnerability reporting for security findings when it is enabled; see [SECURITY.md](SECURITY.md).

## Set up

Use Python 3.12+ and Node.js 24. Run `python scripts/dev.py --setup` from the repository root. This starts local SQLite mode with a separate worker. Demo accounts and the SQL evaluator work without external credentials.

## Branch, review and merge

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/short-description
```

Make a focused change, run the relevant checks, commit, and push the branch. Open a pull request to `main` using the included template. Explain the problem, resulting behavior and validation. Include screenshots for interface changes. Ask for review, wait for CI, then squash-merge. The maintainer is listed in `.github/CODEOWNERS`.

Keep Windows checkouts outside OneDrive and stop running processes before changing branches when files are locked.

## Code and data rules

- Put behavior in the API/frontend module that owns it; prefer existing helpers and dependencies.
- Enforce roles, ownership, deadlines and private-question access in the API.
- Add a new Alembic migration for schema changes; do not rewrite deployed migrations.
- Use UTC timestamps on the server. Keep source code, passwords, invite codes and provider credentials out of logs.
- Keep user programs away from the application host; algorithm execution belongs in the configured Judge0 service.
- Preserve the original files under `legacy/` as historical reference. Do not run its SQL reset scripts against the web database.

For new exercises, add original wording, public samples, edge-case fixtures and a trusted reference implementation to `services/api/app/catalog.py`. Run the catalog checks. Hidden grading fixtures must not be returned by public APIs; the starter repository itself is open practice material, so confidential assessment questions belong in the private bank.

## Validate your change

Activate the project virtual environment first. For a complete verification:

```bash
cd services/api
python -m pytest
python -m ruff check . --select F,E9
python -m alembic check
cd ../../apps/web
npm test
npm run build
npm run typecheck
npx playwright install chromium
cd ../..
python scripts/e2e.py
```

The browser harness uses ports 3000 and 8000 and creates its own temporary database. To change the API port, set `CODEARENA_API_PORT` in the shell before both the web build and the browser tests. Put Vitest cases in `tests/unit/*.test.ts(x)` and Playwright journeys in `tests/*.spec.ts`. For behavior changes, add a regression check and run the affected suite. CI also checks PostgreSQL and containers.

Never commit `.env`, provider keys, local databases, dependencies, backups or traces with real sessions. Commit lockfile changes with dependency updates. Report which checks actually ran; do not mark unexecuted provider or deployment checks as passed.
