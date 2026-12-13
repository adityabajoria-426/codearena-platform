"""Execution adapters. User programs are NEVER executed in the API/worker process."""

import base64
from collections import Counter
import math
import sqlite3
import time
import httpx
from .config import settings


class JudgeUnavailable(Exception):
    pass


def normalized(output):
    return "\n".join(line.rstrip() for line in output.replace("\r\n", "\n").rstrip().split("\n"))


def encode(text):
    return base64.b64encode(text.encode()).decode()


def decode(text):
    return base64.b64decode(text or "").decode(errors="replace")


def preview(text):
    # Compare the full output first. Bound only the text saved for display.
    return text[:16000].replace("\x00", "\ufffd") + ("\n… (truncated)" if len(text) > 16000 else "")


class Judge0:
    def __init__(self, client=None):
        headers = {}
        if settings.judge0_token:
            headers["X-Auth-Token"] = settings.judge0_token
        if settings.judge0_rapidapi_key:
            headers["X-RapidAPI-Key"] = settings.judge0_rapidapi_key
            headers["X-RapidAPI-Host"] = settings.judge0_rapidapi_host
        self.client = client or httpx.Client(
            base_url=settings.judge0_url, headers=headers, timeout=15, follow_redirects=False
        )

    def close(self):
        self.client.close()

    def run(self, source, language_id, case, version):
        try:
            response = self.client.post(
                "/submissions?base64_encoded=true&wait=false",
                json={
                    "source_code": encode(source),
                    "language_id": language_id,
                    "stdin": encode(case["stdin"]),
                    "cpu_time_limit": version.time_limit,
                    "wall_time_limit": version.time_limit * 3,
                    "memory_limit": version.memory_limit,
                    "max_file_size": 64,
                    "enable_network": False,
                    "max_processes_and_or_threads": 60,
                    "number_of_runs": 1,
                },
            )
            response.raise_for_status()
            token = response.json()["token"]
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                response = self.client.get(
                    f"/submissions/{token}?base64_encoded=true&fields=status,stdout,stderr,compile_output,time,memory"
                )
                response.raise_for_status()
                result = response.json()
                status = result["status"]["id"]
                if status > 2:
                    break
                time.sleep(0.3)
            else:
                raise JudgeUnavailable("Execution service timed out")
            output = decode(result.get("stdout"))
            error = decode(result.get("compile_output") or result.get("stderr"))
            if status == 3:
                verdict = "ACCEPTED" if normalized(output) == normalized(case["expected"]) else "WRONG_ANSWER"
            elif status == 5:
                verdict = "TIME_LIMIT_EXCEEDED"
            elif status == 6:
                verdict = "COMPILATION_ERROR"
            elif status in (7, 8, 9, 10, 11, 12):
                verdict = "RUNTIME_ERROR"
            else:
                raise JudgeUnavailable("Execution service could not evaluate the program")
            return {
                "verdict": verdict,
                "stdout": preview(output),
                "error": preview(error),
                "runtime_ms": round(float(result.get("time") or 0) * 1000),
                "memory_kb": result.get("memory") or 0,
            }
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise JudgeUnavailable("Execution service is unavailable") from exc


SQL_FUNCTIONS = {
    "count",
    "sum",
    "avg",
    "min",
    "max",
    "round",
    "abs",
    "coalesce",
    "ifnull",
    "nullif",
    "lower",
    "upper",
    "length",
    "substr",
    "substring",
    "trim",
    "ltrim",
    "rtrim",
    "date",
    "strftime",
    "row_number",
    "rank",
    "dense_rank",
    "lag",
    "lead",
    "total",
    "first_value",
    "last_value",
    "nth_value",
    "ntile",
    "percent_rank",
    "cume_dist",
}


def sql_case(query, case):
    """A fresh, bounded, in-memory SQLite database containing only exercise fixtures."""
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(case["setup"])  # trusted, versioned seed data only
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100000)
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 64000)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 100)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 60)
        db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 10)
        started = time.monotonic()
        instructions = 0

        def budget():
            nonlocal instructions
            instructions += 1000
            return int(instructions > 200000 or time.monotonic() - started > 0.3)

        def authorize(action, arg1, arg2, *_):
            if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in SQL_FUNCTIONS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        db.set_progress_handler(budget, 1000)
        db.set_authorizer(authorize)
        cur = db.execute(query)
        if not cur.description:
            raise sqlite3.DataError("Write a SELECT query that returns columns.")
        columns = [d[0] for d in cur.description or []]
        rows = []
        # Check each row before retaining it. SQLite permits binary and infinite
        # values that cannot be stored or served as JSON by the worker and API.
        text_size = sum(map(len, columns))
        for row in cur:
            if len(rows) >= 500:
                raise sqlite3.DataError("Result exceeds 500 rows")
            for value in row:
                if isinstance(value, bytes) or (isinstance(value, str) and "\x00" in value):
                    raise sqlite3.DataError("Return text or numbers instead of binary data.")
                if isinstance(value, float) and not math.isfinite(value):
                    raise sqlite3.DataError("Result contains a non-finite number.")
                if isinstance(value, str):
                    text_size += len(value)
            if text_size > 100000:
                raise sqlite3.DataError("Result exceeds 100,000 characters of text.")
            rows.append(list(row))
        expected = case["expected"]
        correct = (
            rows == expected if case.get("ordered") else Counter(map(tuple, rows)) == Counter(map(tuple, expected))
        )
        return {
            "verdict": "ACCEPTED" if correct else "WRONG_ANSWER",
            "rows": rows,
            "columns": columns,
            "runtime_ms": round((time.monotonic() - started) * 1000),
            "memory_kb": 0,
        }
    except sqlite3.Error as exc:
        return {
            "verdict": "TIME_LIMIT_EXCEEDED" if "interrupted" in str(exc) else "RUNTIME_ERROR",
            "error": str(exc)[:300],
            "runtime_ms": 0,
            "memory_kb": 0,
        }
    finally:
        db.close()


def evaluate(submission, version, adapter=None):
    cases = [c for c in version.tests if c.get("sample")] if submission.mode == "run" else version.tests
    results = []
    owned_adapter = False
    if submission.language != "sql" and adapter is None:
        if not settings.judge0_url:
            raise JudgeUnavailable("Configure JUDGE0_URL to enable Python, C++, and Java execution")
        adapter = Judge0()
        owned_adapter = True
    try:
        for i, case in enumerate(cases):
            output = (
                sql_case(submission.source, case)
                if submission.language == "sql"
                else adapter.run(submission.source, submission.judge_language_id, case, version)
            )
            safe = {key: output[key] for key in ("verdict", "runtime_ms", "memory_kb")}
            safe.update(index=i + 1, sample=bool(case.get("sample")))
            # A program can echo hidden stdin into stdout/stderr. Never return either for hidden cases.
            if case.get("sample"):
                for key in ("stdout", "error", "rows", "columns"):
                    if key in output:
                        safe[key] = output[key]
                safe["expected"] = case["expected"]
                if submission.language == "sql":
                    safe["expected_columns"] = case["columns"]
                    safe["ordered"] = bool(case.get("ordered"))
            results.append(safe)
        verdict = next((r["verdict"] for r in results if r["verdict"] != "ACCEPTED"), "ACCEPTED")
        return verdict, results
    finally:
        if owned_adapter:
            adapter.close()
