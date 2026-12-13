"""Prepare paginated history and one retryable SQL failure in the disposable E2E database."""

import sys
from pathlib import Path


def seed():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))
    from sqlalchemy import select
    from app.db import SessionLocal, utcnow
    from app.models import Notification, Problem, ProblemVersion, Submission, User

    with SessionLocal() as db:
        url = db.get_bind().url
        path = Path(url.database or "")
        if (
            url.get_backend_name() != "sqlite"
            or path.name != "e2e.db"
            or not path.parent.name.startswith("codearena-e2e-")
        ):
            raise SystemExit(
                "Browser fixtures require a disposable database created by scripts/e2e.py."
            )
        admin = db.scalar(select(User).where(User.handle == "admin"))
        problem = db.scalar(
            select(Problem).where(Problem.slug == "delivered-shipments")
        )
        version = db.scalar(
            select(ProblemVersion).where(ProblemVersion.problem_id == problem.id)
        )
        for index in range(21):
            failed = index == 20
            attempt = Submission(
                user_id=admin.id,
                problem_id=problem.id,
                version_id=version.id,
                language="sql",
                source="SELECT id, city, amount FROM shipments WHERE status='delivered' ORDER BY id"
                if failed
                else "SELECT 1",
                verdict="JUDGE_ERROR" if failed else "WRONG_ANSWER",
                results=[
                    {
                        "verdict": "JUDGE_ERROR",
                        "message": "Execution service unavailable.",
                    }
                ]
                if failed
                else [],
                attempts=3 if failed else 1,
                max_points=problem.points,
                finished_at=utcnow(),
                idempotency_key=f"e2e-only-{index}",
                fingerprint="0" * 64,
            )
            db.add(attempt)
            db.flush()
            db.add(
                Notification(
                    user_id=admin.id,
                    submission_id=attempt.id,
                    message=f"Fixture result {index}",
                )
            )
        db.commit()


if __name__ == "__main__":
    seed()
