# A five-minute Code Arena demo

## Try the hosted preview

Open **[Code Arena](https://codearena.adityabajorialis.chatgpt.site)** while signed in to the owner's ChatGPT account. This is a private interactive preview, hosted through ChatGPT Sites like SmartKart.

Start with **SQL Lab → Delivered Shipments**, run the query below, submit it, and reopen the saved attempt. SQL executes in the browser; attempts, bookmarks and progress remain in that browser. You can also explore the catalog, learning paths, notifications and demo contests.

The preview does not host the Python API or judging worker. Shared accounts, role permissions, recruiter workflows and persistent server data require the full application. The preview's **Preview details** page explains its limits.

## Run the full application on localhost

Install Python 3.12+ and Node.js 24 with npm. Extract `codearena.zip` and open a terminal in the `codearena` folder containing `README.md`.

Run `python scripts/dev.py --setup` from the root and open `http://localhost:3000`. Use the local demo accounts below with password `ArenaDemo!2026`. They are for local development only.

On Windows, `py -3.12 scripts/dev.py --setup` is an alternative when Python is installed through the Python launcher. Keep the terminal open while using the app. For later runs, use `python scripts/dev.py`; Ctrl+C stops the services.

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:45 | Student dashboard and learning paths | Progress comes from saved submissions; paths and bookmarks help students choose their next task. |
| 0:45–2:00 | SQL Lab → Delivered Shipments | Run samples, submit against all datasets, inspect the verdict, then open the saved source. |
| 2:00–2:45 | Notifications and account security | Results persist after leaving the editor; password changes revoke other sessions. |
| 2:45–3:45 | Faculty classroom | Create a class and assignment, then show how membership and deadlines control submissions. |
| 3:45–4:30 | Recruiter assessment | Select questions and show single-use invitations, the assessment window and frozen problem versions. |
| 4:30–5:00 | Admin operations and architecture | Explain durable jobs, leases, retry controls, audit history and the separate judge service. |

Demo emails: `student@codearena.local`, `faculty@codearena.local`, `recruiter@codearena.local`, and `admin@codearena.local`.

Use this valid SQL submission:

```sql
SELECT id, city, amount
FROM shipments
WHERE status = 'delivered'
ORDER BY id;
```

The demo needs no external key for SQL. State clearly that Python/C++/Java execution requires a configured Judge0 endpoint and optional AI coaching requires provider credentials. Empty reports remain empty until participants submit; do not present seeded or invented scores as real results.

## Three engineering details worth explaining

1. **A queue message is not the only copy of a job.** The submission is saved in the database before publication; recovery can requeue work if the broker fails.
2. **An assessment is a snapshot.** Problem versions and points are frozen so later author edits cannot change what a candidate is graded against.
3. **Authorization belongs on the server.** Roles, ownership, membership, private questions and deadlines are checked by the API.

The [architecture guide](ARCHITECTURE.md) and [validation record](VALIDATION.md) provide the detail behind these statements.
