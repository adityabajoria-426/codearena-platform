# Architecture

Code Arena is a modular Python backend plus a Next.js client and a separate judging process. PostgreSQL is the deployment database. SQLite is an intentionally simple local development option. The API never executes submitted programs. The production worker uses Judge0. The optional development worker launches Docker with fixed arguments and passes source and input over standard input to a fresh container for each case. See [local setup](../readme.md#run-all-four-languages-locally).

```mermaid
flowchart TD
  Browser["Browser"] --> Edge["Caddy: HTTPS + request cap"]
  Edge --> Web["Next.js + Monaco"]
  Edge --> API["FastAPI + session checks"]
  API --> Cache["Redis: public cache + rate limits"]
  API --> DB["PostgreSQL: accounts, versions, submissions"]
  API --> Broker["Redis / Celery queue"]
  Broker --> Worker["Judging workers"]
  Worker --> Judge["Operator-provided Judge0"]
  Worker --> SQL["Bounded SQLite exercise database"]
  Worker --> DB
  Recovery["Celery beat: recovery"] --> Broker
  Recovery --> DB
```

## Request and execution lifecycle

1. Browser calls same-origin `/api` through Caddy in the HTTPS deployment or the Next server in local mode. The API verifies the session, role, Origin/custom header, input size, language, membership, time window, and pending-job limit.
2. The API writes one submission with source code, problem-version ID, language ID, maximum points, context, request fingerprint, and idempotency key. A repeated key with the same payload returns that submission; different code with the same key returns 409.
3. The transaction commits before any broker publication. If publication fails, the stored QUEUED record remains recoverable. Beat scans eligible records every 30 seconds.
4. A worker atomically claims the submission with an expiring lease and a random lease token. Concurrent deliveries cannot both claim an unexpired job. Results and the private submission notification are committed together only if the worker still owns that token.
5. Python/C++/Java are submitted to the configured Judge0 instance with base64 code and stdin, no network, and time/memory/process/file limits. The worker polls for completion, normalizes trailing whitespace/CRLF, compares stdout to expected output, and records the verdict. It does not send expected answers to Judge0.
6. SQL uses an isolated in-memory exercise database. The schema and data come from trusted versioned catalog fixtures. The evaluator denies writes and filesystem/extension access, checks multiple datasets, and compares row values in the required order. Column aliases are not graded.
7. Sample outputs may be returned to the student; hidden outputs and diagnostics are stripped. The frontend polls its own submission until a terminal state and can recover it after refresh.

Transient judge failure retries up to three attempts; the terminal failure is JUDGE_ERROR and awards no points. It does not masquerade as Wrong Answer. The local development worker uses the same evaluators with DB polling and requires no Redis. No fake judge is available as a runtime mode; mock transport exists only in tests.

## Data and correctness

- `users`, `sessions`: opaque hashed tokens, scrypt passwords, and operator-assigned roles.
- `problems`, `problem_versions`: current catalog metadata and immutable statement/test/starter snapshots.
- `submissions`: every run and submit, context, request fingerprint, scores, results, retry count, and lease state.
- `contests`, `enrollments`: server time windows and participating users.
- `classrooms`, `memberships`, `assignments`: owner access, invite membership, problem sets, and deadlines.
- `audit_events`: authoring/revision and key creator operations.

Primary/foreign keys and unique constraints enforce identities. Submission indexes cover user history, solved progress, contexts, and recovery state. Catalog and submission-history pagination happen in SQL.

Points are derived from distinct accepted problems, not a sum over test-case rows. Runs never count as solves. Contest rankings use one accepted result per user/problem; points are ordered descending, penalty ascending, then handle for deterministic ties. Penalty is time to the first accepted submission plus 20 minutes for each earlier wrong attempt on that solved problem. Deadline eligibility uses the server's receipt timestamp, so a queued submission received before closing can finish afterward.

Problem revision is blocked while an unended contest or open assignment references it. Earlier submissions retain their version IDs and maximum points. PostgreSQL row locks serialize problem revision against event creation, and submission admission per account. SQLite local mode is for one API/worker pair, not a concurrency-capacity claim.

## Scaling path and honest limits

Worker replicas can be added independently (`docker compose up -d --scale worker=3`) when PostgreSQL, Redis, and Judge0 have capacity. Run exactly one beat scheduler. Jobs are recoverable from PostgreSQL, so Redis is transport rather than the only record of work.

Before opening to a large audience, measure API p50/p95, query plans, active connections, backlog age, execution latency, and the judge's resource usage with a representative workload. This release computes contest rankings from contest submissions and classroom reports per student; those queries should move to aggregate snapshots/materialized rankings when event sizes warrant it. The current release has no published load-test capacity or uptime guarantee.

Next steps should follow observed demand: organization tenancy, verified email/password recovery, aggregated leaderboards, worker heartbeat telemetry, off-host backup scheduling, and identity verification for confidential assessments. The v4 recruiter and AI modules use explicit access and data boundaries.

## V4 extension

The `assessments` router adds recruiter-owned definitions with immutable question snapshots, hashed single-use invitations, and one timed attempt per candidate. The submission route validates this context under a row lock; the existing worker evaluates the frozen version. Owner-scoped reports aggregate the best accepted submission per question. Private questions are excluded at the shared public catalog and recommendation boundaries.

`learning` computes path completion from public practice results and persists enrollment/bookmarks. `coaching` passes only public problem material and the consenting user's draft to the configured OpenAI model, with shared contest/assessment hint restrictions. `operations` exposes admin-only queue state and audited infrastructure retries. Readiness checks the database and broker; it does not certify worker or external provider health. See [V4.md](V4.md) for the complete behavior and configuration.

## v4.1 operational state

Notification rows belong to one user and one submission. The worker creates or updates a single result notification, including an infrastructure retry, in the verdict transaction. Error rows contain only a random reference and safe diagnostic metadata. Neither Redis nor frontend caches contain private question banks or source code. The catalog cache uses an invalidation generation to prevent a concurrent old load from refilling the active cache after an author edit.

Pool sizes apply per API process and per Celery child process: budget `(pool_size + max_overflow) × process_count`, plus migration/beat/operator connections. Default limits are 5 pooled + 5 overflow connections, with five-second checkout/connect timeouts. Start with one API instance and one beat; scale workers only after checking execution and database capacity. Redis uses `noeviction` because it also transports jobs: memory exhaustion must raise errors rather than evict queued jobs or rate-limit keys.

The Operations page shows actual persisted state, not synthetic health. Alerts derive from backlog age, lease expiry, failures and recent errors. An idle/dead worker with an empty queue cannot be distinguished by these metrics; worker heartbeat instrumentation and independent uptime probes remain appropriate next steps when hosting is selected.
