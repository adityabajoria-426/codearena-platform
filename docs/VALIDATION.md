# Release validation

## Four-language audit · December 12, 2026

The [QA report](QA-AUDIT.md) records the latest checks and limitations. All 218 cases passed across 64 language and exercise combinations using the development Docker runner and SQLite. See the [exercise results](qa-results.csv) for each sample output. These checks cover the full-stack source application. Production Judge0 and live AI integrations require separate validation.

## Earlier practice workflow update · December 12, 2026

Tested locally with Python 3.12, Node.js 24, Chromium, SQLite and PostgreSQL 16.2. The results below cover changes since the October release.

| Check | Result |
|---|---|
| SQLite API suite | 80 passed. The row-lock test runs only on PostgreSQL. |
| PostgreSQL platform, reliability and v4 suites | 56 passed, including seven concurrent requests from a new account. Five were admitted and two received HTTP 429. |
| Schema checks | Alembic reported no drift on SQLite and PostgreSQL. The PostgreSQL upgrade, downgrade and second upgrade used a separate disposable database. |
| Web | Production build, TypeScript and 13 Vitest tests passed. |
| Browser | 12 Playwright journeys passed without retries. The four new journeys cover saved-code conflicts and recovery from a failed verdict request, guest sign-in, language isolation with Judge0 offline, and filtered catalog navigation. |
| Layout | The catalog and SQL editor fit widths of 320, 360, 390, 768, 980, 1024, 1280 and 1440 pixels in Chromium. |
| Python checks | Ruff passed with `--select F,E9`. |

SQL ran through the local worker. Judge0 and OpenAI checks used test doubles. This run did not cover Docker, Redis, Celery, external providers or a public deployment.

[SQL sample comparison](screenshots/sql-comparison.png) · [Mobile practice catalog](screenshots/mobile-catalog.png)

## October 2026 release

Validated on 2026-10-01 with Python 3.12, Node.js 24, SQLite, and Chromium 153 on Linux. These are results from the local build environment, not a claim that a hosted production deployment has been tested.

| Check | Result | Scope |
|---|---|---|
| Backend test suite | **73 passed** | Existing platform and catalog checks plus private assessments, invitations, deadline/role isolation, learning progress, bookmarks, AI request contracts, operations retries, and the v2 migration; 15 new reliability/security cases |
| Browser journeys | **8 passed** | Real Next.js server, FastAPI, persisted submissions, local worker, and SQL evaluator against a disposable database |
| Production web build | **Passed** | `npm run build`, including TypeScript checks and standalone server output |
| TypeScript | **Passed** | `npm run typecheck` |
| Python static checks | **Passed** | Ruff fatal-error and undefined-name checks (`--select F,E9`) |
| SQLite migrations | **Passed** | Initial setup plus a v2 → v4.1 → v2 → v4.1 schema cycle preserving old account/submission rows; `alembic check` reports no drift |
| Judge0 adapter contract | **Passed** | Mock HTTP transport verifies submission encoding, execution limits, output comparison, status mapping, and failure handling |
| OpenAI coaching adapter contract | **Passed** | Mock HTTP verifies consent and assessment guards, permitted prompt fields, `store: false`, token cap, and sanitized failure responses |

## Browser coverage

1. Student signs in, searches the SQL catalog, runs a sample, submits against both datasets, opens saved source, reopens the editor, and retains a draft after reload.
2. Faculty creates a classroom and assignment; a student joins with its invite code, submits a correct query, and appears in the faculty report with 1/1 solved and 100 points.
3. Student joins the live demo contest, submits a correct SQL solution, and appears in its standings with 100 points.
4. At a 390 × 844 viewport, the mobile navigation opens the SQL catalog and the document fits the viewport while the table scrolls within its container.
5. A new learner registers, enrolls in SQL Essentials, bookmarks a question, receives an actual accepted SQL result, and sees 1/4 path completion and the saved challenge. The learning page fits a mobile viewport.
6. A recruiter creates an assessment and invitation; the candidate claims it, starts the timer, submits SQL, and finishes. The recruiter sees 100/100, exports CSV, and reviews the candidate's saved code.
7. An administrator opens the operations console and audit history.
8. A new account revokes a second browser session, changes its password, remains signed in after refresh, fits a mobile screen, then leaves the editor after a submission is accepted for processing and receives its real SQL verdict in the private inbox; mark-all-read and the saved-source link work.

The test harness applies migrations, seeds an isolated temporary database, and starts all three application processes. It refuses to run against occupied service ports. SQL verdicts in these journeys come from actual query execution; they are not mocked. Screenshots in `docs/screenshots` come from this running application.

Browser verification found and corrected a Monaco change-listener issue and a mobile overflow caused by an absolutely positioned accessibility label. The final browser suite completed without retries. A separately installed Chromium executable was used because the standard Playwright browser download was incomplete in this environment; it is not included as an application dependency.

## Reproduce

Prepare the development environment with `python scripts/dev.py --setup-only`, then activate the project `.venv` and run:

```bash
cd services/api
python -m pytest
python -m alembic check
python -m ruff check . --select F,E9
cd ../../apps/web
npm test
npm run build
npm run typecheck
npx playwright install chromium
cd ../..
python scripts/e2e.py
```

Use `CAPTURE_SCREENSHOTS=1 python scripts/e2e.py` on Linux/macOS to refresh screenshots after a successful run. Stop the development server first; ports 3000 and 8000 must be free.

## Deployment checks still required

- **Live OpenAI coaching:** no API project key/model was supplied. Provider transport was mocked for contract tests; no paid requests were sent and hint quality was not evaluated live.
- **Live Judge0:** no authenticated endpoint was supplied. Python reference programs were executed only as trusted test fixtures; user-submitted Python, C++, and Java must be verified against the operator's actual isolated Judge0 deployment.
- **PostgreSQL, Redis, Celery, and Docker:** these services could not be launched here. The supplied GitHub Actions workflow includes PostgreSQL domain tests, a migration round trip, container smoke checks, Caddy validation and verified image publishing, but that remote workflow has not been run from this workspace.
- **Hosting and capacity:** HTTPS/reverse-proxy behavior, real-device Safari/Firefox behavior, backups, recovery procedures, and concurrent-user capacity require checks in the intended environment. No load-test or uptime claims are made.

The v4.1 source archive is ready for a campus pilot or portfolio demonstration. It has not been pushed to GitHub or deployed to a public server by this build.

## v4.1 checks

New tests cover cookie rotation and revocation, the ten-session limit, private notifications and pagination, idempotent verdict notifications, retry updates, stale worker ownership, retention without deleting source/history, actual request bytes including forged lengths, sanitized errors and request references, API role restrictions, cache expiry/bounds/invalidation and private-bank exclusion, safe cache failure, fail-closed Redis rate limiting, distinct fixed windows, and rejection of default production database credentials. Redis outage behavior is simulated; a real Redis service is not included in the locally executed suite.

The HTTPS overlay and GitHub workflow YAML were parsed locally; Docker/Caddy cannot be executed in this environment. The backup and restore scripts were syntax-checked and are gated by explicit paths/new-database naming, but a real PostgreSQL dump/restore still requires the target environment. Do not mistake prepared deployment tooling for completed hosting. No external notification delivery or paid cloud service was activated.
