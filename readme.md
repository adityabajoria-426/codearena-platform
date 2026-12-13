<p align="center">
  <img src="docs/images/codearena-banner.svg" alt="Code Arena — Practice. Compete. Grow. Built by Aditya Bajoria." width="100%" />
</p>

<p align="center">
  <strong>A coding workspace for learners, classrooms and skill assessments.</strong><br />
  Next.js · TypeScript · FastAPI · PostgreSQL · Redis · Celery
</p>

<p align="center">
  <a href="https://codearena.adityabajorialis.chatgpt.site">Live preview</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#product-tour">Product tour</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/GITHUB_SETUP.md">GitHub setup</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

---

## From practice to progress

Code Arena brings coding practice, SQL exercises, contests, classroom assignments and recruiter assessments into one browser workspace. Learners write and submit code, teachers track progress, and recruiters review timed assessments with versioned questions and private results.

Built by **[Aditya Bajoria](https://github.com/adityabajoria-426)**, the project grew from an academic Python/PostgreSQL CLI into a full-stack platform with a separate judging worker, persistent learning history and operational tooling.

| Current release | Exercise catalog | Backend checks | Browser journeys |
| :---: | :---: | :---: | :---: |
| **v4.1.0** | **20 algorithms + 4 SQL** | **73 passed** | **8 passed** |

These are the original v4.1 release results. See the [December QA report](docs/QA-AUDIT.md) and [exercise results](docs/qa-results.csv) for the latest checks.

![Code Arena overview with saved progress, activity and recommended challenges](docs/screenshots/dashboard.png)

## Hosted preview

**[Open Code Arena →](https://codearena.adityabajorialis.chatgpt.site)**

The private interactive preview is hosted through ChatGPT Sites, using the same hosting approach as SmartKart. Access is limited to the owner's ChatGPT account.

Explore the problem catalog, editor, learning paths and contests, or run SQL exercises directly in the browser. Saved attempts, bookmarks and progress stay in that browser. The preview explains which screens are demonstrations and which features require the full backend.

Shared accounts, role permissions, persistent server data, recruiter assessments and server-side judging belong to the full application. Run it at **[localhost:3000](http://localhost:3000)** using the [quick start](#quick-start) below. The Python API and worker are not part of the hosted preview.

## Product tour

| Write and evaluate | Follow a learning path |
| --- | --- |
| ![Monaco coding workspace and SQL exercise](docs/screenshots/workspace.png) | ![Guided learning paths](docs/screenshots/learning.png) |
| Saved drafts, sample runs, full submissions and source history. | Three guided paths, bookmarks and progress from accepted solutions. |

| Review assessments | Keep the platform running |
| --- | --- |
| ![Recruiter assessment report](docs/screenshots/recruiter-assessment.png) | ![Admin operations and audit history](docs/screenshots/operations.png) |
| Frozen questions, timed attempts, candidate code review and CSV reports. | Queue visibility, safe error references, alerts and audited retries. |

<details>
<summary><strong>More screens: account security, notifications and mobile</strong></summary>

| Manage account security | Keep submission results |
| --- | --- |
| ![Password and session controls](docs/screenshots/account-security.png) | ![Private submission notifications](docs/screenshots/notifications.png) |

<p align="center">
  <img src="docs/screenshots/mobile-learning.png" alt="Learning paths on a mobile screen" width="260" />
  <img src="docs/screenshots/mobile.png" alt="Dashboard on a mobile screen" width="260" />
</p>

</details>

All product screenshots come from the running application. The demo uses actual SQL execution and saved submissions.

## One platform, four roles

| Role | What they can do |
| --- | --- |
| **Student** | Practice algorithms and SQL, follow learning paths, save challenges, enter contests, complete assignments and view results. |
| **Faculty** | Create classrooms, invite students, publish assignments, author public challenges and export progress reports. |
| **Recruiter** | Build private question banks, issue single-use assessment invitations, review timed attempts and export scores. |
| **Admin** | Inspect queue health, review sanitized errors and audit history, retry infrastructure failures and manage authoring. |

New registrations become students. Privileged roles are assigned by the operator; hiding a button is never the only permission check.

## Engineering behind the experience

- **Durable judging.** A submission is saved before queue publication. Workers claim jobs using leases and commit a verdict only while they own the claim. Duplicate deliveries do not duplicate scores or notifications.
- **Clear execution boundaries.** SQL runs against fresh, bounded, read-only exercise databases. Production uses a separate Judge0 service for Python, C++ and Java. Local developers can opt into a disposable Docker container per test.
- **Private assessment workflows.** The API enforces ownership, membership, server deadlines and access to private questions. Assessment snapshots keep later edits from changing an active test.
- **Account security.** Scrypt password hashes, hashed opaque sessions, HttpOnly cookies, password changes, session revocation and shared production rate limits.
- **Useful operations.** Request references, sanitized JSON logs, queue alerts, private result notifications, public-only catalog caching and bounded retention cleanup.
- **Repeatable delivery.** Alembic migrations, lockfiles, Docker Compose, HTTPS configuration, database backup/restore tooling and CI with a manual verified image-release workflow.

The [v4.1 engineering guide](docs/V4.1.md) maps caching, authentication, monitoring, scaling and deployment decisions to the code.

## Quick start

**Requirements:** Python 3.12+, Node.js 24 LTS and npm. Initial setup needs internet access. Local mode uses SQLite and a separate polling worker, so PostgreSQL and Redis are not required to try the app.

Extract or clone the project, open a terminal in the folder containing this README, and run:

```bash
python scripts/dev.py --setup
```

On Windows, use `py -3.12 scripts/dev.py --setup` if needed. Keep the checkout outside OneDrive to avoid build-file locks. The command installs dependencies, applies migrations, creates local demo accounts and starts the frontend, API and worker.

Open **[localhost:3000](http://localhost:3000)**. For later runs:

```bash
python scripts/dev.py
```

### Try a complete flow in two minutes

1. Sign in as `student@codearena.local` with password `ArenaDemo!2026`.
2. Open **SQL Lab → Delivered Shipments**.
3. Run the query below with **Run samples**, then **Submit**.
4. Open the saved attempt or Notifications to see the result.

```sql
SELECT id, city, amount
FROM shipments
WHERE status = 'delivered'
ORDER BY id;
```

### Run all four languages locally

SQL works with the default command. For **Python, C++17 and Java 17**, start Docker with Linux containers, stop any running development server and run the following from the repository root.

```bash
python scripts/dev.py --setup --local-judge
```

On subsequent runs use `python scripts/dev.py --local-judge`. The first run downloads a Linux image and compilers. This option gives the local worker access to Docker. Use it only on a private development machine with code you trust. Each case runs in a new container with no network or host directories. Startup and compilation take extra time, especially on full submissions. See the [security notes](SECURITY.md).

Open **Practice → Array Total**. The starter does not print an answer. Replace it with this Python example and press **Run samples**.

```python
n = int(input())
print(sum(map(int, input().split())))
```

The sample should print **11**. **Submit** checks four cases. See the [QA report](docs/QA-AUDIT.md) for the C++ and Java examples, test coverage and limitations.

For a shared deployment, configure an [isolated Judge0 service](docs/DEPLOYMENT.md#connect-the-code-judge) on the API and worker. Production rejects the local Docker option. AI coaching is optional and requires a server-side OpenAI key and model.

### Practice tools

- Search by title or topic. Sign in to filter by **Solved**, **Unsolved** or **Saved**. The URL keeps the search, difficulty, progress filter and page when you refresh.
- In the editor, press **Ctrl+Shift+Enter** to run samples or **Ctrl+Enter** to submit. On macOS, use **Command** instead of **Ctrl**. Sample runs do not affect scores.
- For a failed SQL sample, compare your output with the expected table. The first different row is highlighted when order matters. Hidden datasets remain private.
- Reloading after a run retrieves that attempt. If your local draft differs, the editor keeps it until you choose **Load saved code** and confirm. Guest drafts can be imported after signing in from the editor.

![Side-by-side comparison of a SQL sample and the expected result](docs/screenshots/sql-comparison.png)

<details>
<summary><strong>Local demo accounts</strong></summary>

| Role | Email | Password |
| --- | --- | --- |
| Student | `student@codearena.local` | `ArenaDemo!2026` |
| Faculty | `faculty@codearena.local` | `ArenaDemo!2026` |
| Recruiter | `recruiter@codearena.local` | `ArenaDemo!2026` |
| Admin | `admin@codearena.local` | `ArenaDemo!2026` |

The setup launcher explicitly invokes demo seeding. Production mode refuses these demo accounts. Use operator-created accounts for a hosted environment.

</details>

## Architecture

```mermaid
flowchart TD
  Browser["Browser + Monaco"] --> Edge["Same-origin web entry"]
  Edge --> Web["Next.js interface"]
  Edge --> API["FastAPI + access checks"]
  API --> DB["PostgreSQL: application state"]
  API --> Redis["Redis: queue, cache, limits"]
  Redis --> Worker["Judging workers"]
  Worker --> DB
  Worker --> Judge["External Judge0"]
  Worker --> SQL["Isolated SQL fixtures"]
```

Caddy is the entry point in the supplied HTTPS deployment; Next.js proxies API calls in local mode. Local development substitutes SQLite and a polling worker. Celery beat recovers stranded jobs in the Redis deployment. [Read the design and scaling limits →](docs/ARCHITECTURE.md)

## Technology and project layout

| Layer | Technology | Location |
| --- | --- | --- |
| Frontend | Next.js, React, TypeScript, Monaco | `apps/web/` |
| API and domain logic | Python, FastAPI, SQLAlchemy | `services/api/app/` |
| Schema history | Alembic | `services/api/migrations/` |
| Data and jobs | PostgreSQL, Redis, Celery | `compose.yaml` |
| Quality checks | pytest, Playwright, Ruff, TypeScript | `services/api/tests/`, `apps/web/tests/` |
| Hosting and recovery | Docker, Caddy, PostgreSQL utilities | `deploy/`, `scripts/`, `compose.production.yaml` |
| Documentation | Setup, architecture, validation and roadmap | `docs/` |
| Project origins | Original CLI, SQL and academic design documents | `legacy/` |

<details>
<summary><strong>Run the checks locally</strong></summary>

Prepare the environment with `python scripts/dev.py --setup-only`, then activate `.venv` (`.venv\Scripts\activate` in Windows CMD, or `source .venv/bin/activate` on macOS/Linux).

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
# Additional language tests with Docker
python scripts/e2e.py --local-judge execution.spec.ts
```

Stop the development server first. The browser harness uses ports 3000 and 8000 with its own temporary database. If port 8000 is occupied, set `CODEARENA_API_PORT` to a free port in your shell before both the web build and the browser tests. The local development launcher also honors this setting. The [validation record](docs/VALIDATION.md) covers the release checks.

</details>

## Documentation

| Start here | Go deeper |
| --- | --- |
| [Create a new GitHub repository](docs/GITHUB_SETUP.md) | [System architecture](docs/ARCHITECTURE.md) |
| [Run a portfolio demo](docs/DEMO.md) | [Deployment, HTTPS and backups](docs/DEPLOYMENT.md) |
| [Roadmap](docs/ROADMAP.md) | [Tests and validation](docs/VALIDATION.md) |
| [Contributing](CONTRIBUTING.md) | [Security model](SECURITY.md) |
| [Release notes](CHANGELOG.md) | [Migration history](docs/MIGRATION.md) |

## Scope and next steps

This is a working campus-pilot and portfolio release. Live Judge0/OpenAI connections, hosted HTTPS behavior and concurrent-user capacity must be validated in the chosen environment. The repository contains public starter fixtures; confidential assessments belong in private question banks. Verified identity, forgotten-password delivery, SSO/MFA, proctoring and verifiable certificates are future work in the [roadmap](docs/ROADMAP.md).

The original CLI and database design remain in [legacy/](legacy/README.md). They use a separate schema and are not executed by the web launcher.

## Author and license

**Aditya Bajoria** · [GitHub](https://github.com/adityabajoria-426)

Application source is available under the [MIT License](LICENSE). Third-party packages and external execution services retain their own licenses. See [sources and attribution](docs/SOURCES.md).
