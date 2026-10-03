"""Restore a trusted backup into a NEW isolated database and verify application data counts."""

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ["docker", "compose", "exec", "-T", "postgres"]


def run(*args, **kwargs):
    return subprocess.run([*BASE, *args], cwd=ROOT, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    parser.add_argument("database", help="A NEW name starting with restore_check_")
    args = parser.parse_args()
    if not re.fullmatch(r"restore_check_[a-z0-9_]{1,40}", args.database):
        parser.error(
            "Use restore_check_ followed by 1–40 lowercase letters, digits or underscores"
        )
    with args.backup.open("rb") as source:
        if source.read(5) != b"PGDMP":
            parser.error("Expected a trusted PostgreSQL custom-format backup")
        source.seek(0)
        run("createdb", "-U", "arena", "--template=template0", args.database)
        run(
            "pg_restore",
            "-U",
            "arena",
            "--dbname=" + args.database,
            "--no-owner",
            "--no-acl",
            "--exit-on-error",
            stdin=source,
        )
    for table in ("users", "problems", "submissions", "assessment_attempts"):
        result = run(
            "psql",
            "-U",
            "arena",
            "-d",
            args.database,
            "-Atc",
            f"SELECT count(*) FROM {table}",
            capture_output=True,
            text=True,
        )
        print(json.dumps({"table": table, "rows": int(result.stdout.strip())}))
    print(
        f"Restored to {args.database}. Inspect it before manually dropping this verification database."
    )


if __name__ == "__main__":
    main()
