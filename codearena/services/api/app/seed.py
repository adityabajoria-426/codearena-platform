import argparse
import getpass
import os
from datetime import timedelta
from sqlalchemy import select
from .db import SessionLocal, utcnow
from .config import settings
from .models import User, Problem, ProblemVersion, Contest
from .security import hash_password
from .catalog import CATALOG


def seed_catalog(db):
    for item in CATALOG:
        if db.scalar(select(Problem).where(Problem.slug == item["slug"])):
            continue
        p = Problem(**{k: item[k] for k in ("slug", "title", "difficulty", "topics", "kind", "points")})
        db.add(p)
        db.flush()
        db.add(
            ProblemVersion(
                problem_id=p.id,
                version=1,
                **{k: item[k] for k in ("statement", "constraints", "starter", "tests", "hints")},
                sql_schema=item.get("sql_schema"),
            )
        )
    db.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Create local demo accounts and practice contests")
    parser.add_argument("--admin", action="store_true", help="Create an admin account interactively")
    args = parser.parse_args()
    with SessionLocal() as db:
        seed_catalog(db)
        if args.demo:
            if settings.environment == "production":
                raise SystemExit("Demo accounts cannot be created in production")
            for handle, name, role in [
                ("student", "Aditya Bajoria", "student"),
                ("faculty", "Faculty Demo", "faculty"),
                ("admin", "Arena Admin", "admin"),
                ("recruiter", "Recruiter Demo", "recruiter"),
            ]:
                if not db.scalar(select(User).where(User.handle == handle)):
                    db.add(
                        User(
                            handle=handle,
                            email=f"{handle}@codearena.local",
                            name=name,
                            role=role,
                            password_hash=hash_password("ArenaDemo!2026"),
                        )
                    )
            db.commit()
            admin = db.scalar(select(User).where(User.handle == "admin"))
            if not db.scalar(select(Contest)):
                pids = list(db.scalars(select(Problem.id).where(Problem.kind == "sql").limit(3)))
                db.add(
                    Contest(
                        title="Campus SQL Sprint",
                        description="A practice contest in joins, filtering, and aggregation. Solve three challenges and climb the standings.",
                        starts_at=utcnow() - timedelta(hours=1),
                        ends_at=utcnow() + timedelta(days=7),
                        problem_ids=pids,
                        owner_id=admin.id,
                    )
                )
                code_ids = list(db.scalars(select(Problem.id).where(Problem.kind == "code").limit(5)))
                db.add(
                    Contest(
                        title="Algorithm Launchpad",
                        description="Five foundational challenges to build confidence with arrays, strings, and hashing.",
                        starts_at=utcnow() + timedelta(days=2),
                        ends_at=utcnow() + timedelta(days=3),
                        problem_ids=code_ids,
                        owner_id=admin.id,
                    )
                )
            db.commit()
            print("Local demo accounts: student, faculty, recruiter, admin @codearena.local | Password: ArenaDemo!2026")
        if args.admin:
            email = os.getenv("ADMIN_EMAIL") or input("Admin email: ").strip().lower()
            password = os.getenv("ADMIN_PASSWORD") or getpass.getpass("Admin password (12+ characters): ")
            if len(password) < 12:
                raise SystemExit("Use at least 12 characters")
            if db.scalar(select(User).where(User.email == email)):
                raise SystemExit("Account already exists; use app.manage to change its role")
            handle = input("Admin handle: ").strip()
            from .schemas import Registration

            Registration(email=email, password=password, handle=handle, name="Administrator")
            db.add(
                User(
                    email=email,
                    handle=handle,
                    name="Administrator",
                    role="admin",
                    password_hash=hash_password(password),
                )
            )
            db.commit()
        print(f"Catalog ready: {len(CATALOG)} exercises. Existing data was preserved.")


if __name__ == "__main__":
    main()
