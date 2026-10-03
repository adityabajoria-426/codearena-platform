"""Build a source-only release archive, excluding secrets, dependencies and runtime data."""

from pathlib import Path
import os
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git",
    "backups",
    ".venv",
    "node_modules",
    ".next",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "test-results",
    "playwright-report",
}


def main():
    destination = (
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else ROOT.parent / "deliverables" / "codearena.zip"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(
        destination, "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for directory, dirs, files in os.walk(ROOT):
            dirs[:] = sorted(
                d
                for d in dirs
                if d not in EXCLUDED_DIRS
                and not (d == "monaco" and Path(directory).name == "public")
            )
            for name in sorted(files):
                source = Path(directory) / name
                if source == destination or source.is_symlink():
                    continue
                if name.startswith(".env") and name != ".env.example":
                    continue
                if (
                    name.endswith(
                        (".dump", ".sql.gz", ".db", ".db-shm", ".db-wal", ".tsbuildinfo", ".pyc", ".log")
                    )
                    or name.startswith("celerybeat-schedule")
                    or name in {".DS_Store", "Thumbs.db"}
                ):
                    continue
                archive.write(source, Path("codearena") / source.relative_to(ROOT))
                count += 1
    print(f"{destination}: {count} files, {destination.stat().st_size} bytes")


if __name__ == "__main__":
    main()
