from hashlib import sha256
from pathlib import Path

from fortress.infrastructure.database.connection import get_connection

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"


def apply_migrations() -> None:
    """Apply pending SQL migrations with checksum validation."""

    migration_files = sorted(MIGRATIONS_DIR.glob("[0-9]*_*.sql"))

    if not migration_files:
        raise RuntimeError("No SQL migrations found.")

    with get_connection() as connection:
        with connection.transaction():
            connection.execute(
                """
                CREATE SCHEMA IF NOT EXISTS metadata;

                CREATE TABLE IF NOT EXISTS metadata.schema_migrations (
                    version TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """,
                prepare=False,
            )

        applied_rows = connection.execute(
            """
            SELECT version, checksum
            FROM metadata.schema_migrations
            """
        ).fetchall()

        applied = {version: checksum for version, checksum in applied_rows}

        for migration_file in migration_files:
            version = migration_file.name.split("_", maxsplit=1)[0]
            sql = migration_file.read_text(encoding="utf-8")
            checksum = sha256(sql.encode("utf-8")).hexdigest()

            if version in applied:
                if applied[version] != checksum:
                    raise RuntimeError(f"Migration checksum mismatch: {migration_file.name}")

                print(f"[SKIP] {migration_file.name} already applied.")
                continue

            with connection.transaction():
                connection.execute(sql, prepare=False)

                connection.execute(
                    """
                    INSERT INTO metadata.schema_migrations
                        (version, filename, checksum)
                    VALUES (%s, %s, %s)
                    """,
                    (version, migration_file.name, checksum),
                )

            print(f"[APPLIED] {migration_file.name}")

    print("Migration process completed successfully.")


if __name__ == "__main__":
    apply_migrations()
