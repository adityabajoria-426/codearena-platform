"""Create an atomic, owner-only PostgreSQL custom-format backup via the existing Compose service."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New .dump file outside the checkout"
    )
    args = parser.parse_args()
    destination = args.destination.resolve()
    if destination.exists():
        parser.error(
            "Choose a new backup filename; existing backups are never overwritten"
        )
    if ROOT in destination.parents:
        parser.error("Store backups outside the source checkout")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=".codearena-backup-", dir=destination.parent
    )
    try:
        with os.fdopen(fd, "wb") as output:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "exec",
                    "-T",
                    "postgres",
                    "pg_dump",
                    "-U",
                    "arena",
                    "-d",
                    "codearena",
                    "--format=custom",
                    "--no-owner",
                    "--no-acl",
                ],
                cwd=ROOT,
                stdout=output,
                check=True,
            )
            output.flush()
            os.fsync(output.fileno())
        with open(temporary, "rb") as check:
            valid = check.read(5) == b"PGDMP"
        if not valid:
            raise RuntimeError(
                "The database did not return a PostgreSQL custom-format archive"
            )
        # Link fails if another backup acquired this filename. No partial final file is published.
        os.link(temporary, destination)
        print(f"Backup created: {destination}")
    finally:
        Path(temporary).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
