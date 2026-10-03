# Sources and attribution

Official resources consulted while implementing this release (2026-09-30):

- [Next.js installation and App Router documentation](https://nextjs.org/docs/app/getting-started/installation) — application setup and routing.
- [FastAPI background tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) — why substantial execution jobs belong in a separate worker.
- [SQLAlchemy session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) — request-scoped database sessions and transactions.
- [Celery tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html) — idempotence, late acknowledgement, and worker retry behavior.
- [Microsoft Monaco Editor on GitHub](https://github.com/microsoft/monaco-editor) — browser editor. Loaded from local installed assets; no external editor CDN is needed at runtime.
- [Judge0 on GitHub](https://github.com/judge0/judge0) and [Judge0 CE API documentation](https://ce.judge0.com/) — asynchronous submissions, base64 input/output, status mapping, and resource-limit options.
- Original project: [adityabajoria-426/CODE_ARENA](https://github.com/adityabajoria-426/CODE_ARENA). The supplied ZIP was the authoritative source for legacy files because a live read of that repository was unavailable during this build.

The application source, UI, exercise wording, test fixtures, and integration code were written for this release. No unrelated GitHub application was copied. Third-party packages retain their own licenses: Next.js, React, Monaco and FastAPI are distributed by their upstream maintainers; Lucide icons use their upstream ISC license. Judge0 is a separate GPL-licensed service, not bundled here. Follow the licenses of the service/images you deploy.

Classic algorithm concepts (binary search, BFS, Dijkstra, dynamic programming) are used with original task descriptions. Reference Python solutions are included solely for automated fixture verification and local development.

## V4 implementation reference

- [OpenAI text generation guide](https://developers.openai.com/api/docs/guides/text) and [API quickstart](https://developers.openai.com/api/docs/quickstart), consulted during the v4 build: server-side Responses API use, instruction/input separation, and extracting text from message output. No AI account credentials are included.

Learning-path lessons and all new assessment, coaching, and operations code were written for this project.

## v4.1 engineering references (2026-10-01)

- [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https): domain/port/certificate persistence requirements.
- [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy): forwarded-header trust boundary.
- [Caddy request body](https://caddyserver.com/docs/caddyfile/directives/request_body): maximum body size.
- [Next.js self-hosting](https://nextjs.org/docs/app/guides/self-hosting): immutable static assets, private dynamic responses and CDN coordination.
- [PostgreSQL 17 pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html): consistent custom-format backups and restoration.
- [GitHub Actions container publishing](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images): registry authentication and image build/publishing workflow.
