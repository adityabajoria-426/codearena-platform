<p align="center">
  <img src="docs/images/codearena-banner.svg" alt="Code Arena — Practice. Compete. Grow. Built by Aditya Bajoria." width="100%" />
</p>

<p align="center">
  <strong>Practice in Python, C++, Java and SQL. Run contests, manage classrooms and assess candidates.</strong><br />
  Next.js · TypeScript · FastAPI · PostgreSQL · Redis · Celery
</p>

<p align="center">
  <a href="#product-tour">Product tour</a> ·
  <a href="#engineering-behind-the-experience">Engineering</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#technology-and-project-layout">Project layout</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="#scope-and-next-steps">Next steps</a>
</p>

## From a database project to a coding platform

### Situation

Code Arena began as a [Python and PostgreSQL command-line project](legacy/README.md) that tracked problems, assignments and scores. Students could see their score, but they still had to work out which part of a solution had failed.

### Task

The goal was to give students useful feedback after each attempt and let faculty and recruiters grade work consistently. Each assessment had to enforce its deadline, preserve the questions each candidate saw and restrict who could view the results.

### Action

I integrated the Monaco editor into a Next.js workspace that saves drafts by language and compares sample output with expected results. The FastAPI backend records each submission and its question version before a separate worker grades it. Students can leave the editor and retrieve the verdict later.

### Result

Students can work through **24 challenges** across **three learning paths**. Faculty can track submissions by class, and recruiters can review the exact question and code behind a candidate’s score.

Reference solutions passed **all 218 test cases** in the [December 2026 evaluation](docs/QA-AUDIT.md). The [results](docs/qa-results.csv) cover 20 algorithm problems tested in Python, C++ and Java, plus four SQL problems. The browser suites covered **27 distinct scenarios**, including draft recovery, deadline checks and revoked invitations.

![Student dashboard showing progress, recent submissions and recommended challenges](docs/screenshots/dashboard.png)

## Product tour

| Write and evaluate code | Follow a learning path |
| --- | --- |
| ![Monaco editor with the Delivered Shipments SQL exercise](docs/screenshots/workspace.png) | ![SQL Essentials, Coding Foundations and Algorithm Toolkit learning paths](docs/screenshots/learning.png) |
| Run a public sample, revise a draft or reopen a previous submission. | Choose a path, bookmark a challenge and see progress update after an accepted submission. |

### How SQL feedback works

In **Delivered Shipments**, the query below returns five rows when only three shipments qualify. The first mismatch is in row two. Shipment 2 was delayed, so the expected result skips to shipment 3. A student can add the missing status filter and rerun the sample without affecting their score. **Submit** also checks a hidden dataset.

![Actual and expected SQL results side by side, highlighting the first different row](docs/screenshots/sql-comparison.png)

| Review a timed assessment | Monitor judging |
| --- | --- |
| ![Recruiter assessment with a fixed question set, invitation and candidate results](docs/screenshots/recruiter-assessment.png) | ![Operations dashboard with job status, errors and audit history](docs/screenshots/operations.png) |
| Issue a single-use invitation, inspect a candidate’s code and export the report. | Check the queue, investigate failed jobs and review the audit trail for retries. |

<details>
<summary><strong>More screens · Contests, lessons, account security and notifications</strong></summary>

| Upcoming contests | SQL Essentials |
| --- | --- |
| ![Contest cards with scheduled start times](docs/screenshots/contests.png) | ![SQL Essentials lessons and completion status](docs/screenshots/learning-path.png) |

| Account security | Private notifications |
| --- | --- |
| ![Password and session controls](docs/screenshots/account-security.png) | ![Saved submission results in the notification inbox](docs/screenshots/notifications.png) |

</details>

<details>
<summary><strong>Mobile views · Dashboard, practice catalog and learning paths</strong></summary>

<p align="center">
  <img src="docs/screenshots/mobile.png" alt="Student dashboard on mobile" width="220" />
  <img src="docs/screenshots/mobile-catalog.png" alt="Search and challenge filters on mobile" width="220" />
  <img src="docs/screenshots/mobile-learning.png" alt="Learning paths and saved challenges on mobile" width="220" />
</p>

</details>

## One platform, four roles

| Role | What they can do |
| --- | --- |
| **Student** | Practice algorithms and SQL, save drafts, join contests, complete assignments and revisit feedback. |
| **Faculty** | Create classrooms, invite students, publish challenges, set deadlines and export progress reports. |
| **Recruiter** | Build private question banks, invite candidates, review timed attempts and export scores. |
| **Admin** | Manage author access, inspect queue health, review errors and retry failed jobs. |

New accounts start as students. An operator assigns privileged roles, and the API checks permissions on each protected request.

## Engineering behind the experience

**What happens if a student submits just before a deadline?** The API checks the deadline when it receives the submission. If it accepts the work on time, the worker can finish grading after the deadline without penalizing the student for time spent in the queue.

| Engineering decision | Effect |
| --- | --- |
| Save each submission before queuing it | A recovery task can find work interrupted by a queue outage. A worker can commit results only while it holds the job’s lease. |
| Separate code execution from the API | SQL runs in a fresh SQLite database for each case. A separate Judge0 service runs Python, C++ and Java in production. Trusted local exercises can use disposable Docker containers. |
| Freeze questions and points for assessments | A later edit to the question bank cannot change the grading criteria for an existing assessment. |
| Protect sessions and private data | The API checks ownership, membership and deadlines. Passwords use scrypt, sessions can be revoked and the shared cache holds public catalog data only. |
| Save the verdict and notification together | Students can retrieve a result after closing the editor. Administrators can trace errors and retries using request references and audit records. |
| Test the release process | Continuous integration checks database migrations, browser workflows, code execution and container readiness. Backup and restore tools support recovery. |

[Read the v4.1 engineering guide](docs/V4.1.md)

## Architecture

```mermaid
flowchart TD
  Browser["Browser and Monaco"] --> Edge["Caddy HTTPS proxy"]
  Edge --> Web["Next.js interface"]
  Edge --> API["FastAPI"]
  API --> DB["PostgreSQL"]
  API --> Redis["Redis queue, cache and rate limits"]
  Redis --> Worker["Celery workers"]
  Worker --> DB
  Worker --> Judge["Judge0 for Python, C++ and Java"]
  Worker --> SQL["Isolated SQLite exercises"]
```

The diagram shows the HTTPS deployment. In local development, Next.js proxies API requests, SQLite stores application data and a worker polls the database for submissions. In the Redis deployment, Celery beat schedules recovery for stranded jobs.

[Trace a submission through the system](docs/ARCHITECTURE.md#request-and-execution-lifecycle)

## Technology and project layout

| Layer | Technology | Location |
| --- | --- | --- |
| Web interface | Next.js, React, TypeScript, Monaco | [apps/web/](apps/web/) |
| API and domain logic | Python, FastAPI, SQLAlchemy | [services/api/app/](services/api/app/) |
| Schema history | Alembic | [services/api/migrations/](services/api/migrations/) |
| Data and jobs | PostgreSQL, Redis, Celery | [compose.yaml](compose.yaml) |
| Automated checks | pytest, Vitest, Playwright, Ruff, TypeScript | [API tests](services/api/tests/) · [Web tests](apps/web/tests/) · [CI](.github/workflows/ci.yml) |
| Hosting and recovery | Docker, Caddy, PostgreSQL utilities | [deploy/](deploy/) · [scripts/](scripts/) · [Production configuration](compose.production.yaml) |
| Documentation | Design, validation and roadmap | [docs/](docs/) |
| Project origins | Python CLI, SQL and database design | [legacy/](legacy/) |

## Documentation

| Explore the product | Understand and maintain the system |
| --- | --- |
| [Five-minute demo](docs/DEMO.md) | [System architecture](docs/ARCHITECTURE.md) |
| [QA report](docs/QA-AUDIT.md) · [Exercise results](docs/qa-results.csv) | [Test suites and validation](docs/VALIDATION.md) |
| [Roadmap](docs/ROADMAP.md) | [Deployment, HTTPS and backups](docs/DEPLOYMENT.md) |
| [Release notes](CHANGELOG.md) · [Migration history](docs/MIGRATION.md) | [Security model](SECURITY.md) |
| [Contributing](CONTRIBUTING.md) | [GitHub repository setup](docs/GITHUB_SETUP.md) |

## Scope and next steps

Code Arena is a portfolio project designed for a campus pilot. The evaluation measures grading correctness and browser workflows. Capacity and uptime under real campus traffic remain unmeasured.

1. **Validate a hosted pilot.** Test Judge0 isolation, HTTPS, database recovery and submission latency during a contest. Validate the optional coaching service separately if enabled.
2. **Improve account recovery and access.** Add verified email and expiring password reset links, then evaluate institutional sign-in and multi-factor authentication.
3. **Test accessibility and scale.** Check keyboard and screen reader workflows across browsers. Measure queue delays and reporting queries before changing how rankings are calculated.

The [roadmap](docs/ROADMAP.md) lists longer-term decisions about proctoring, identity verification and certificates. Confidential assessments belong in private question banks. The original CLI uses a [separate database schema](legacy/README.md).

## Author and license

**[Aditya Bajoria](https://github.com/adityabajoria-426)** · [MIT License](LICENSE) · [Sources and attribution](docs/SOURCES.md)
