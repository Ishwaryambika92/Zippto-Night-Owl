"""
Secure MySQL connection utilities for Zippto Night Owl.
Reads credentials exclusively from environment variables / `.env` via python-dotenv.
Never hardcodes or prints passwords, and enforces database isolation from `datatrust360`.
"""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv
import pymysql

ALLOWED_DATABASE_NAME = "zippto_night_owl"
PROTECTED_DATABASES = {
    "datatrust360",
    "mysql",
    "information_schema",
    "performance_schema",
    "sys",
}


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str

    def safe_summary(self) -> str:
        """Return connection details without ever exposing the password."""
        pw_status = "SET (hidden)" if self.password else "EMPTY"
        return (
            f"host={self.host}, port={self.port}, user={self.user}, "
            f"database={self.database}, password={pw_status}"
        )


def load_db_config(project_root: Path) -> DBConfig:
    """Load database settings from `.env` (without overriding existing shell env vars)."""
    env_path = project_root / ".env"
    if env_path.exists():
        # override=False lets shell environment variables take precedence without editing `.env`
        load_dotenv(dotenv_path=env_path, override=False)

    host = os.environ.get("DB_HOST", "127.0.0.1").strip()
    port_raw = os.environ.get("DB_PORT", "3306").strip()
    user = os.environ.get("DB_USER", "zippto_user").strip()
    password = os.environ.get("DB_PASSWORD", "")
    database = os.environ.get("DB_NAME", ALLOWED_DATABASE_NAME).strip()

    if database.lower() in PROTECTED_DATABASES or database != ALLOWED_DATABASE_NAME:
        raise ValueError(
            f"Safety block: DB_NAME must be '{ALLOWED_DATABASE_NAME}', got '{database}'. "
            "Protected databases (including datatrust360) must never be accessed or modified."
        )

    return DBConfig(
        host=host,
        port=int(port_raw),
        user=user,
        password=password,
        database=database,
    )


def get_connection(config: DBConfig, select_database: bool = True) -> pymysql.connections.Connection:
    """Open an explicit-transaction PyMySQL connection (`autocommit=False`)."""
    kwargs: dict[str, object] = {
        "host": config.host,
        "port": config.port,
        "user": config.user,
        "password": config.password,
        "charset": "utf8mb4",
        "autocommit": False,
    }
    if select_database:
        kwargs["database"] = config.database
    return pymysql.connect(**kwargs)


def verify_active_database(
    conn: pymysql.connections.Connection, expected_db: str = ALLOWED_DATABASE_NAME
) -> str:
    """Confirm the active MySQL schema strictly matches `zippto_night_owl`."""
    with conn.cursor() as cursor:
        cursor.execute("SELECT DATABASE()")
        row = cursor.fetchone()
        active_db = row[0] if row else None
    if active_db != expected_db:
        raise RuntimeError(
            f"Safety block: active MySQL database is '{active_db}', expected '{expected_db}'."
        )
    return str(active_db)


def split_sql_statements(sql_text: str) -> list[str]:
    """Strip `--` line comments and split SQL script text into executable statements."""
    cleaned_lines: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        cleaned_lines.append(line)
    joined = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in joined.split(";") if stmt.strip()]


def execute_sql_file(conn: pymysql.connections.Connection, sql_path: Path) -> int:
    """Execute each statement in a `.sql` file sequentially and commit."""
    statements = split_sql_statements(sql_path.read_text(encoding="utf-8"))
    with conn.cursor() as cursor:
        for stmt in statements:
            cursor.execute(stmt)
    conn.commit()
    return len(statements)
