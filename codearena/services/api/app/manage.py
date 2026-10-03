"""Explicit operator-only CLI for role changes; never exposed as a public endpoint."""

import argparse
from sqlalchemy import select
from .db import SessionLocal
from .models import User


def main():
    p = argparse.ArgumentParser()
    p.add_argument("email")
    p.add_argument("role", choices=["student", "faculty", "recruiter", "admin"])
    args = p.parse_args()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == args.email.lower()))
        if not user:
            raise SystemExit("Account not found")
        user.role = args.role
        db.commit()
        print(f"Updated {user.handle} to {user.role}")


if __name__ == "__main__":
    main()
