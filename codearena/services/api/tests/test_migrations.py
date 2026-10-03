"""Exercise the supported v2 -> v4 upgrade against actual old-schema rows."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def test_v2_upgrade_preserves_accounts_and_submission_history(tmp_path):
    database = tmp_path / "upgrade.db"
    env = {**os.environ, "DATABASE_URL": "sqlite:///" + str(database)}
    api = Path(__file__).resolve().parents[1]

    def migrate(*args):
        subprocess.run(
            [sys.executable, "-m", "alembic", *args], cwd=api, env=env, check=True, capture_output=True, text=True
        )

    migrate("upgrade", "055cbe26950b")
    with sqlite3.connect(database) as db:
        db.execute(
            "INSERT INTO users(id,email,handle,name,password_hash,role,created_at) VALUES(?,?,?,?,?,?,?)",
            (
                "old-user",
                "old@example.com",
                "olduser",
                "Existing User",
                "existing-password-hash",
                "student",
                "2026-09-30 12:00:00",
            ),
        )
        db.execute(
            "INSERT INTO problems(id,slug,title,difficulty,topics,kind,points,current_version,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (1, "existing-problem", "Existing Problem", "Easy", '["SQL"]', "sql", 100, 1, "2026-09-30 12:00:00"),
        )
        db.execute(
            "INSERT INTO problem_versions(id,problem_id,version,statement,constraints,starter,tests,hints,time_limit,memory_limit,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                1,
                1,
                1,
                "Existing statement",
                "Existing constraints",
                "{}",
                "[]",
                "[]",
                2.0,
                131072,
                "2026-09-30 12:00:00",
            ),
        )
        db.execute(
            "INSERT INTO submissions(id,user_id,problem_id,version_id,source,language,mode,verdict,results,earned_points,max_points,attempts,idempotency_key,fingerprint,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "old-submission",
                "old-user",
                1,
                1,
                "SELECT 1;",
                "sql",
                "submit",
                "ACCEPTED",
                json.dumps([{"verdict": "ACCEPTED"}]),
                100,
                100,
                1,
                "old-request",
                "old-fingerprint",
                "2026-09-30 12:00:00",
            ),
        )
        db.commit()
    migrate("upgrade", "head")
    migrate("check")
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT email,password_hash FROM users").fetchone() == (
            "old@example.com",
            "existing-password-hash",
        )
        assert db.execute("SELECT visibility FROM problems").fetchone() == ("public",)
        assert db.execute("SELECT source,verdict,earned_points,assessment_attempt_id FROM submissions").fetchone() == (
            "SELECT 1;",
            "ACCEPTED",
            100,
            None,
        )
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    # No v4-only user data exists in this fixture; check the reversible schema path too.
    migrate("downgrade", "055cbe26950b")
    migrate("upgrade", "head")
    migrate("check")
