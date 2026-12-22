"""Thin database layer.

* Production / XAMPP: PyMySQL connecting to MySQL / MariaDB.
* Automated tests: SQLite (the schema in database.sql is converted on the fly),
  so the test-suite runs without a MySQL server.

All SQL in the application uses %s placeholders and parameter binding (no string
interpolation of user input), which prevents SQL injection.
"""
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from flask import current_app, g

sqlite3.register_adapter(datetime, lambda d: d.isoformat(sep=" "))
sqlite3.register_adapter(date, lambda d: d.isoformat())
sqlite3.register_converter("DATE", lambda b: date.fromisoformat(b.decode()))
sqlite3.register_converter("DATETIME", lambda b: datetime.fromisoformat(b.decode()))

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _dict_factory(cursor, row):
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


def _check_ident(name):
    if not _IDENT.match(name):
        raise ValueError("Invalid SQL identifier: %r" % name)
    return name


class Database:
    def __init__(self):
        self.engine = "mysql"

    def init_app(self, app):
        self.engine = app.config["DB_ENGINE"]
        app.teardown_appcontext(self.close)

    # ---- connection handling -------------------------------------------------
    @property
    def integrity_errors(self):
        if self.engine == "sqlite":
            return (sqlite3.IntegrityError,)
        import pymysql
        return (pymysql.IntegrityError,)

    def _connect(self):
        cfg = current_app.config
        if cfg["DB_ENGINE"] == "sqlite":
            conn = sqlite3.connect(cfg["DB_SQLITE_PATH"], detect_types=sqlite3.PARSE_DECLTYPES,
                                   isolation_level=None)
            conn.row_factory = _dict_factory
            conn.execute("PRAGMA foreign_keys=ON")
            return conn
        import pymysql
        import pymysql.cursors
        return pymysql.connect(host=cfg["DB_HOST"], port=cfg["DB_PORT"], user=cfg["DB_USER"],
                               password=cfg["DB_PASSWORD"], database=cfg["DB_NAME"], charset="utf8mb4",
                               cursorclass=pymysql.cursors.DictCursor, autocommit=True)

    def conn(self):
        if "db_conn" not in g:
            g.db_conn = self._connect()
        return g.db_conn

    def close(self, exc=None):
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()

    # ---- query helpers -------------------------------------------------------
    def _sql(self, sql):
        return sql.replace("%s", "?") if self.engine == "sqlite" else sql

    def _run(self, sql, params=()):
        cur = self.conn().cursor()
        cur.execute(self._sql(sql), tuple(params))
        return cur

    def all(self, sql, params=()):
        cur = self._run(sql, params)
        rows = cur.fetchall()
        cur.close()
        return list(rows)

    def one(self, sql, params=()):
        cur = self._run(sql, params)
        row = cur.fetchone()
        cur.close()
        return row

    def scalar(self, sql, params=(), default=0):
        row = self.one(sql, params)
        if not row:
            return default
        value = next(iter(row.values()))
        return default if value is None else value

    def execute(self, sql, params=()):
        cur = self._run(sql, params)
        last = cur.lastrowid
        cur.close()
        return last

    def insert(self, table, data):
        cols = [_check_ident(c) for c in data]
        sql = "INSERT INTO %s (%s) VALUES (%s)" % (_check_ident(table), ", ".join(cols), ", ".join(["%s"] * len(cols)))
        return self.execute(sql, list(data.values()))

    def update(self, table, row_id, data):
        if not data:
            return
        sets = ", ".join("%s=%%s" % _check_ident(c) for c in data)
        self.execute("UPDATE %s SET %s WHERE id=%%s" % (_check_ident(table), sets), list(data.values()) + [row_id])

    def delete(self, table, row_id):
        self.execute("DELETE FROM %s WHERE id=%%s" % _check_ident(table), (row_id,))

    @contextmanager
    def transaction(self):
        conn = self.conn()
        sqlite = self.engine == "sqlite"
        conn.execute("BEGIN") if sqlite else conn.begin()
        try:
            yield
        except Exception:
            conn.execute("ROLLBACK") if sqlite else conn.rollback()
            raise
        else:
            conn.execute("COMMIT") if sqlite else conn.commit()

    # ---- schema --------------------------------------------------------------
    def init_schema(self, sql_path=None):
        """Apply database.sql (idempotent). Used by seed.py and the tests."""
        sql_path = Path(sql_path or Path(current_app.root_path).parent / "database.sql")
        text = sql_path.read_text(encoding="utf8")
        statements = split_statements(text if self.engine != "sqlite" else mysql_to_sqlite(text))
        for stmt in statements:
            self.execute(stmt)

    def table_names(self):
        text = (Path(current_app.root_path).parent / "database.sql").read_text(encoding="utf8")
        return re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", text)


def split_statements(text):
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    out = []
    for stmt in "\n".join(lines).split(";"):
        stmt = stmt.strip()
        if stmt and not re.match(r"(?i)^(CREATE DATABASE|USE|SET )", stmt):
            out.append(stmt)
    return out


def mysql_to_sqlite(text):
    """Convert database.sql (MySQL dialect) to SQLite for the automated tests."""
    text = re.sub(r"(?im)^\s*(CREATE DATABASE|USE)\b[^;]*;", "", text)
    text = text.replace("INSERT IGNORE", "INSERT OR IGNORE")
    pattern = re.compile(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\) ENGINE[^;]*;", re.S)
    extra_indexes = []

    def convert(match):
        table, body = match.group(1), match.group(2)
        kept = []
        for line in body.strip("\n").split("\n"):
            line = line.strip().rstrip(",")
            m = re.match(r"^(UNIQUE\s+)?(INDEX|KEY)\s+(\w+)\s*\(([^)]*)\)$", line, re.I)
            if m:
                extra_indexes.append("CREATE %sINDEX IF NOT EXISTS %s ON %s (%s);" %
                                     ("UNIQUE " if m.group(1) else "", m.group(3), table, m.group(4)))
                continue
            line = line.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
            line = re.sub(r"\s+ON UPDATE CURRENT_TIMESTAMP", "", line)
            kept.append(line)
        return "CREATE TABLE IF NOT EXISTS %s (\n  %s\n);" % (table, ",\n  ".join(kept))

    text = pattern.sub(convert, text)
    return text + "\n" + "\n".join(extra_indexes)


db = Database()
