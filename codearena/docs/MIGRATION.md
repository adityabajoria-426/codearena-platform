# Upgrade from the CLI repository

The supplied original ZIP is preserved byte-for-byte for its source/SQL/PDF files in `legacy/`; the embedded `.git` directory was not copied into the distributable. The root README, app structure, and deployment files describe the new web release.

Do not run `legacy/sql/database.sql` against the web database. It is a separate, original academic schema and can contain destructive reset statements. The web database is created by Alembic migrations only.

There is deliberately no automatic importer of historical pass/fail rows. They were manually entered and cannot establish that a real source submission passed an immutable test version. A future importer can retain them as explicitly labeled legacy activity, map developers to verified accounts, and preserve provenance without granting judged scores.

## Start a new GitHub repository

Use [GITHUB_SETUP.md](GITHUB_SETUP.md) for the new `codearena-platform` repository. It has the exact Windows commands, description, topics, social preview and collaboration workflow. The original `CODE_ARENA` repository remains a separate historical project.

For an existing deployed web database, take a backup and run `alembic upgrade head` before starting updated API/worker processes. No legacy SQL reset script participates in that migration.

## v4 → v4.1

Revision `8accfbf08c05` follows `4a0c0de2026`. It adds notifications, error events and history/audit/inbox indexes. Apply `alembic upgrade head` before restarting the API and workers. Existing data and assessment snapshots remain in place. Downgrading drops the two new tables; back up first. See [V4.1.md](V4.1.md).
