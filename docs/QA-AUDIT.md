# Code Arena QA report

**12 December 2026 · Full-stack application · Chromium on Linux**

The sample for Array Total printed **11** in Python, C++ and Java. Delivered Shipments returned the three expected rows in SQL. I used the built-in problems and test data because the original failing snippet was unavailable.

## Why Run appeared to produce nothing

The default development configuration had no Judge0 URL. Its health response advertised only SQL, so the editor disabled Run samples and Submit for the other languages. A separate issue occurs when a learner runs an untouched starter. The Python template ends with `pass` and the C++ and Java templates have no output statement. A successful process can therefore produce an empty answer.

The development launcher now supports an explicit local Docker option. The editor explains how to enable execution, distinguishes an empty answer from a compiler or runtime failure, gives language-specific printing guidance and brings results into view. SQL continues to use isolated in-memory SQLite fixtures. Runs check public samples. Submissions also check hidden cases and award points.

## Execution results

| Language | Exercises | Cases passed | Example verified in the browser |
| --- | ---: | ---: | --- |
| Python 3.12 | 20 | 70/70 | Array Total printed 11 and earned 100 points on submission |
| C++17 with GCC 14 | 20 | 70/70 | Array Total printed 11 and earned 100 points on submission |
| Java 17 | 20 | 70/70 | Array Total printed 11 and earned 100 points on submission |
| SQLite | 4 | 8/8 | Delivered Shipments returned IDs 1, 3 and 4 and passed both datasets |
| **Total** | **64 language and exercise combinations** | **218/218** | **24 distinct challenges** |

The catalog run passed source through the application's evaluator. It used the repository's Python and SQL reference programs and independently written C++ and Java solutions. Each non-SQL case ran in a fresh Docker container. The returned hidden-test records excluded source input, expected values, rows, stdout and diagnostics. Sample results were compared with the fixtures. The file `docs/qa-results.csv` records the verdict, count and sample output for each combination.

The browser suite separately typed solutions into Monaco, ran samples, checked visible results, submitted all cases, inspected saved attempts and reopened code. Negative tests covered three untouched starters, an incorrect answer, a Python exception, a Python timeout, C++ and Java compiler errors, a missing SQL table, extra SQL rows, a dropped verdict request and an unavailable judge.

## Automated checks

| Check | Result |
| --- | --- |
| SQLite API and domain tests | 81 passed. One PostgreSQL-specific lock test skipped on SQLite. |
| PostgreSQL platform, reliability and assessment tests | 57 passed including the lock test |
| Web unit tests | 13 passed |
| Build and static checks | Next.js production build, TypeScript checking, Prettier and Ruff checks passed |
| Default Chromium suite | 23 passed without retries on a fresh database |
| Chromium with the Docker judge | 5 passed, including the SQL test shared with the default suite |

Together the two suites cover 27 distinct browser scenarios. The SQL scenario runs in both suites. Use the commands in the README to repeat the browser suites. The default suite exercises SQL and the disabled-judge state. The additional command `python scripts/e2e.py --local-judge execution.spec.ts` checks all four languages.

## Findings and fixes

| Finding | Change and verification |
| --- | --- |
| Only SQL was enabled with the default configuration | Added `--local-judge` to the development and test launchers. Verified that the offline mode sends no jobs, all four languages work in the enabled configuration and production rejects the local runner. |
| Empty output and judge errors were easy to miss | Added printing examples, exposed error messages and expanded the first public sample even when a hidden case is listed first. Verified empty, wrong, compiler, runtime and timeout paths. |
| Viewing a saved attempt linked back to itself, and missing attempts showed a persistent spinner | Removed the self-link, added retry and kept the separate editor return action. Verified the successful and missing-attempt pages. |
| Guest hints requested a protected endpoint and invalid nested URLs could open a real page | Guest hints now lead to sign-in for the selected problem. Extra route segments lead to a recovery page. Account changes remount the workspace. |
| The invitation list could show a revoked attempt as active, while the private question stayed open in the editor | Joined the invitation state into the list, used the assessment ID supplied by the API, and closed the editor on revocation, expiry or lost access. The candidate and recruiter views were checked in separate sessions. The API remains authoritative. The editor checks for revocation every five seconds. Revoked attempts also stop blocking practice hints. Active contests still restrict hints. |
| A claimed or revoked code remained available for copying | The recruiter view now hides the code when its invitation becomes unavailable. Verified claim, revoke, candidate status and report export. |
| Switching Creator studio tabs discarded form fields and retained inconsistent test data | Both forms retain their own values while switching. Verified challenge publishing, sample and hidden validation, duplicate slug handling and contest scheduling. |
| Unjoined contests and closed activities opened submission contexts that the API rejected | Links open in practice mode until a learner joins an active contest, and after a contest or assignment ends. Scheduled contests refresh. Verified the join transition, a scheduled refresh, a contest submission, standings and past-due validation. |
| Clipboard denial caused unhandled errors, and dialogs lost keyboard focus | Added manual copy guidance, dialog focus management, Escape handling and return focus. Checked unavailable clipboard access, keyboard navigation and dialog closure. |
| Earlier fixes in the same branch | Separated frontend unit and browser tests, fixed test-server cleanup, protected concurrent submission admission, bounded unsafe SQL results and preserved per-language drafts and filters through refresh and saved-attempt recovery. |

## Site coverage

- **Guests and students** visited the landing page, registration, valid and invalid sign-in, sign-out, dashboard, global search, progress and difficulty filters, pagination, bookmarks, history, notifications, password validation and rotation, session revocation, denied pages and invalid URLs.
- **Practice and learning** opened all 24 challenge pages, every relevant starter language, existing guided hints, sample SQL datasets, reset and cancellation, guest draft recovery, keyboard execution, daily practice and all 24 lesson links across the three learning paths.
- **Campus** covered classroom creation, invalid and valid invite codes, assignments, deadlines, a learner submission, a faculty progress report and CSV download. Contest checks covered registration, upcoming events, live scoring and standings.
- **Recruiting** covered private question creation, bank search, invalid and valid invitations, clipboard controls, timed starts, review, finish, revocation during an active session, private access checks and CSV download.
- **Administration** covered both visibility choices, operations refresh, a seeded infrastructure failure, real retry through the worker, the resulting audit entry and history and notification pagination.
- **Small screens** included 360 px and 390 px Chromium viewports. The tests traversed all eight main navigation entries and checked horizontal overflow on the menu destinations, editor feedback, learning, account and operations views.

## Verify the result locally

Use Python 3.12+, Node.js 24 and Docker with Linux containers. Run `python scripts/dev.py --setup --local-judge` from the project root for a trusted personal development environment. Sign in at localhost port 3000 with `student@codearena.local` and `ArenaDemo!2026`. Replace the starter, then click **Run samples** followed by **Submit**.

### Array Total

The sample input is five readings on the second line, preceded by their count.

```text
5
2 7 -3 4 1
```

Each of these programs should print `11` and pass all four fixtures.

**Python**

```python
n = int(input())
print(sum(map(int, input().split())))
```

**C++17**

```cpp
#include <iostream>
int main() {
    int n;
    long long value, total = 0;
    std::cin >> n;
    while (n-- && std::cin >> value) total += value;
    std::cout << total;
}
```

**Java 17**

```java
import java.util.Scanner;
public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        int n = in.nextInt();
        long sum = 0;
        while (n-- > 0) sum += in.nextLong();
        System.out.println(sum);
    }
}
```

### Delivered Shipments

```sql
SELECT id, city, amount
FROM shipments
WHERE status = 'delivered'
ORDER BY id;
```

| id | city | amount |
| ---: | --- | ---: |
| 1 | Ahmedabad | 120 |
| 3 | Ahmedabad | 80 |
| 4 | Surat | 150 |

## Test environment and limits

The Next.js production build ran with a development-mode FastAPI service, a separate worker and a temporary SQLite database. Backend tests also ran against PostgreSQL. The private preview uses its own demo database. The full-stack application and the separate browser-only preview linked from the original README have different capabilities.

The combined browser and direct HTTP checks reached all 52 documented operations across 47 API paths. This counts one HTTP method and path template as an operation. The OpenAPI schema and development documentation, health and readiness endpoints returned HTTP 200. The admin overview and a private question revision were exercised directly through the API. The only 5xx response recorded on the final test server was an expected HTTP 503 when calling the coach directly with the provider disabled.

The Docker runner is for trusted, private development. Each case incurs startup and, for compiled languages, compilation overhead. Docker resource enforcement depends on host cgroup support. The test host used rootless Docker with limited cgroup support, so these results establish functional behavior only. For production, configure and validate an isolated Judge0 service. Live external Judge0, live OpenAI responses, production infrastructure, high-concurrency load, physical devices and other browser engines were outside this run. AI consent and goal selection were exercised with simulated responses. No customer code was sent to an AI service.

These checks cover the listed routes and workflows. They cannot establish that every possible input, browser combination or timing race is free of defects.
