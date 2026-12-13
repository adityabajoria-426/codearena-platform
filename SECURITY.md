# Security model

In production, the worker sends Python, C++ and Java programs to an operator-provided Judge0 endpoint with networking disabled and CPU, wall-clock, memory, process, and output-file limits. These request options must also be enforced and supported by the chosen execution service. Run that service on separate, patched infrastructure with no application credentials or access to the application network.

For trusted, single-user development, `scripts/dev.py --local-judge` runs a separate development worker with access to the local Docker daemon. Each test uses a disposable non-root Linux container with a read-only filesystem, writable temporary storage, no bind mounts, dropped capabilities and networking disabled. The launcher requests cgroup limits and the runner adds process limits and timeouts. Cgroup support depends on the host. The JVM has separate heap and virtual memory limits. Resource accounting and compiler versions can differ from production Judge0.

Containers share the host kernel. Keep this development mode private. Never expose the Docker socket to the application containers, mount project or credential directories into runners, or use this mode to process untrusted submissions on a shared service. Standard development mode keeps these languages disabled unless Judge0 is configured.

SQL exercises use a fresh in-memory SQLite database containing only a small exercise fixture. The authorizer permits SELECT, reads, recursion, and an explicit function allowlist. It denies writes, ATTACH, PRAGMA, extension loading, and unrestricted functions. Instruction/time, query-length, result-row, expression-depth, and field-size budgets bound execution. No application database connection is provided to this evaluator.

Opaque session tokens are random 256-bit values, stored as SHA-256 digests. Passwords use salted scrypt. Cookies are HttpOnly and SameSite=Lax; production startup additionally requires Secure cookies, an HTTPS origin, PostgreSQL, and the Celery queue. Mutation requests require the custom `X-Code-Arena` header and a matching browser Origin. The API enables no cross-origin access. HTTP mutation bodies require Content-Length and are capped at 512 KB. Apply the same cap at your public reverse proxy.

Public registration creates only student accounts. Faculty, recruiter and admin access is assigned with the operator CLI. Classroom and submission ownership checks run on the server. Hidden stdin, expected output, stdout, and stderr are excluded from submission responses, since programs can copy hidden stdin into their own output. Sample outputs are visible. Problems have immutable versions, and open events prevent revisions of their problem definitions.

Redis-backed production rate limits fail closed if Redis is unavailable. The supplied HTTPS overlay routes API traffic through Caddy and accepts forwarding headers only within the private deployment network. Local mode sees the Next proxy as the API peer; account-based limits still apply. If adding another proxy or CDN, configure its trusted ranges explicitly.

This release is a portfolio/campus pilot, not an audited hostile multi-tenant execution service. The public starter fixtures can be read in this repository. Private recruiter assessments and optional AI practice coaching are implemented. Verified identity, proctoring, plagiarism detection, forgotten-password/email delivery, OAuth/SSO and credentialed certificate verification remain future work.

Report a suspected vulnerability privately to the repository owner using GitHub's private vulnerability reporting if enabled. Do not post live credentials, exploit targets, or student data in public issues.

## Dependency checks

From `apps/web`, run `npm ci`, `npm audit`, and `npm ls dompurify`. Monaco 0.58.0 includes a separate copy of DOMPurify in its prebuilt editor and its source tree. The npm override resolves the package dependency. The Webpack alias makes the editor use that same package in development and production. Only the editor worker is copied to `public/monaco`.

When updating Monaco, check its sanitizer import against `next.config.mjs`. Run `npm run build` and verify that the DOMPurify version in the browser chunks matches the installed package. Run the browser tests before merging.

For Python, audit the API and development requirements with `pip-audit -r services/api/requirements-dev.txt` from the repository root. Check the original CLI dependencies separately with `pip-audit -r requirements.txt -r legacy/requirements.txt`.

## V4 boundaries

Private assessment questions require author/admin access or a candidate's active, unrevoked attempt. Recruiters review only their own assessments. Single-use invitation codes are bearer credentials, not verified candidate identity. The app provides no proctoring or plagiarism guarantee. Public questions remain public when used in assessments.

AI coaching is opt-in per request, restricted to public practice problems outside active assessment/contest use, and sends only the stated problem/sample material and current draft. Provider keys stay server-side. Configure a project spending limit as well as the application's request limits. Admin retries apply only to `JUDGE_ERROR` and are audited.

## v4.1 boundaries

Passwords change only after verifying the current password. All earlier cookies are revoked and the current browser receives a fresh token. New logins are serialized with account changes on PostgreSQL; at most ten unexpired sessions per user are retained. Authenticated notification APIs enforce ownership; operational error metadata requires the admin role.

API requests are capped at 512,000 actual bytes before route execution. Rejected requests receive a fresh request reference and no-store headers. JSON logs omit headers, query strings, bodies, user identifiers and exception messages. Error records retain only operation templates, component, type, timestamp and a reference. The frontend CSP restricts embedding, base URLs, forms and plugin objects; it is not a nonce-based script policy.

In the HTTPS overlay only the trusted container network reaches the API, which accepts Caddy's forwarding headers for client-IP limits. Never expose API port 8000 with this overlay. If placing a CDN ahead of Caddy, explicitly configure and firewall the CDN's current trusted ranges; otherwise the limit will see the CDN peer, not each visitor. Bypass CDN caching for all API and HTML requests.
