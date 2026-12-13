# A five-minute Code Arena demo

## Run the full application on localhost

Install Python 3.12 or later, Node.js 24 and npm. From the repository root, run `python scripts/dev.py --setup` and open [localhost:3000](http://localhost:3000). On Windows you can use `py -3.12 scripts/dev.py --setup`. The launcher installs dependencies, applies migrations, creates local demo accounts and starts the web app, API and worker.

Keep the terminal open during the demo. Press Ctrl+C to stop the services. For subsequent sessions, run `python scripts/dev.py`. SQL works with the local SQLite database without an external judge.

### Local demo accounts

Use the password `ArenaDemo!2026` for these local accounts. Production mode refuses demo accounts.

| Role | Email |
| --- | --- |
| Student | `student@codearena.local` |
| Faculty | `faculty@codearena.local` |
| Recruiter | `recruiter@codearena.local` |
| Admin | `admin@codearena.local` |

## Walkthrough

| Time | Show | What to demonstrate |
| --- | --- | --- |
| 0:00–0:45 | Student dashboard | Open a learning path and bookmark a challenge. |
| 0:45–2:00 | SQL Lab → Delivered Shipments | Compare the sample results, submit the corrected query and reopen the saved code. |
| 2:00–2:45 | Notifications and account security | Find the verdict after leaving the editor and review active sessions. |
| 2:45–3:45 | Faculty classroom | Create an assignment, set a deadline and open the progress report. |
| 3:45–4:30 | Recruiter assessment | Choose questions, issue an invitation and show which question versions the assessment uses. |
| 4:30–5:00 | Admin operations | Inspect queue health, failed jobs and audit history. |

### Delivered Shipments

As a student, open **SQL Lab → Delivered Shipments**. Run the query below without the `WHERE` line first. The sample returns five rows, with the first difference at row two. Restore the filter, select **Run samples** and then **Submit**.

```sql
SELECT id, city, amount
FROM shipments
WHERE status = 'delivered'
ORDER BY id;
```

The sample returns shipment IDs 1, 3 and 4. A sample run leaves the score unchanged. Submission checks both datasets and saves the verdict. Open **Notifications** to revisit the result.

## Run all four languages locally

For trusted exercises on a private machine, start Docker with Linux containers and stop any running development server. Run `python scripts/dev.py --setup --local-judge` on first use or `python scripts/dev.py --local-judge` after setup. The first run downloads a Linux image and compilers. Each non-SQL case runs in a new container.

Open **Practice → Array Total** and replace the Python starter with the following solution.

```python
n = int(input())
print(sum(map(int, input().split())))
```

**Run samples** should show `11`. **Submit** checks four cases. See the [QA report](QA-AUDIT.md) for C++ and Java examples.

The local runner needs Docker access. Use it only with code you trust. For shared deployments, configure a separate [Judge0 service](DEPLOYMENT.md#connect-the-code-judge). See the [security model](../SECURITY.md) for execution boundaries.

## Three engineering details worth explaining

1. **Job recovery.** The API saves the submission before sending it to the queue. A recovery task can requeue it if delivery fails.
2. **Assessment consistency.** The assessment preserves each question version and its points, so later author edits leave the grading criteria intact.
3. **Authorization.** The API checks roles, ownership, membership and deadlines before accepting submissions.

The [architecture guide](ARCHITECTURE.md) and [validation record](VALIDATION.md) explain how these behaviors are tested.
