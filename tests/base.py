"""Shared test fixtures. Tests run on a temporary SQLite database created from database.sql,
so no MySQL server is needed (see test_database.py for the optional MySQL connectivity test)."""
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import seed  # noqa: E402
from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from config import TestConfig  # noqa: E402

_TEMPLATE = {}


def _template_db():
    """Build one seeded database file and copy it for every test class (fast)."""
    if "path" not in _TEMPLATE:
        folder = tempfile.mkdtemp(prefix="mbp_tpl_")
        path = os.path.join(folder, "template.sqlite3")

        class Cfg(TestConfig):
            DB_SQLITE_PATH = path
            PRIVATE_UPLOAD_FOLDER = os.path.join(folder, "private")
            OUTBOX_PATH = os.path.join(folder, "outbox.log")

        app = create_app(Cfg)
        with app.app_context():
            db.init_schema()
            seed.seed_all()
        _TEMPLATE["path"] = path
    return _TEMPLATE["path"]


class BaseTestCase(unittest.TestCase):
    ADMIN = ("admin@maabalvipackaging.com", "Admin@123")
    CUSTOMER = ("customer@example.com", "Customer@123")

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mbp_test_")
        cls.db_path = os.path.join(cls.tmp, "test.sqlite3")
        shutil.copy(_template_db(), cls.db_path)

        class Cfg(TestConfig):
            DB_SQLITE_PATH = cls.db_path
            PRIVATE_UPLOAD_FOLDER = os.path.join(cls.tmp, "private")
            OUTBOX_PATH = os.path.join(cls.tmp, "outbox.log")

        cls.Cfg = Cfg
        cls.app = create_app(Cfg)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        from app.auth import routes as auth_routes
        auth_routes._FAILED.clear()
        self.client = self.app.test_client()

    # ---- helpers
    def q(self, sql, params=()):
        with self.app.app_context():
            return db.all(sql, params)

    def q1(self, sql, params=()):
        with self.app.app_context():
            return db.one(sql, params)

    def x(self, sql, params=()):
        with self.app.app_context():
            return db.execute(sql, params)

    def outbox(self):
        """Text of the email outbox log (emails are logged, not sent, when SMTP is not configured)."""
        try:
            with open(self.Cfg.OUTBOX_PATH, encoding="utf8") as fh:
                return fh.read()
        except FileNotFoundError:
            return ""

    def csrf(self, client=None):
        client = client or self.client
        with client.session_transaction() as s:
            s.setdefault("_csrf", "test-csrf-token-" + "x" * 40)
            return s["_csrf"]

    def post(self, url, data=None, client=None, **kw):
        client = client or self.client
        data = dict(data or {})
        data.setdefault("csrf_token", self.csrf(client))
        return client.post(url, data=data, **kw)

    def login(self, creds=None, client=None):
        email, password = creds or self.CUSTOMER
        return self.post("/auth/login", {"email": email, "password": password}, client=client)
