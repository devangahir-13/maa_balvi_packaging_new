"""Database connectivity and schema tests (15. Database connectivity).
Set TEST_MYSQL=1 (and DB_* variables / .env) to additionally verify a real MySQL/XAMPP server."""
import os
import unittest

from app import create_app
from app.extensions import db
from tests.base import BaseTestCase

REQUIRED_TABLES = ["users", "roles", "products", "categories", "product_images", "product_specifications", "services", "enquiries", "enquiry_items",
                   "quotations", "quotation_items", "gallery", "testimonials", "contact_messages", "notifications", "website_settings", "activity_logs"]


class DatabaseConnectivity(BaseTestCase):
    def test_15_connectivity_endpoint(self):
        r = self.client.get("/healthz")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json(), {"status": "ok", "database": "connected"})

    def test_all_required_tables_exist(self):
        with self.app.app_context():
            names = set(db.table_names())
        self.assertTrue(set(REQUIRED_TABLES) <= names, set(REQUIRED_TABLES) - names)
        for t in REQUIRED_TABLES:
            self.q("SELECT 1 FROM %s LIMIT 1" % t)

    def test_seed_data_volumes(self):
        n = lambda t: self.q1("SELECT COUNT(*) AS n FROM %s" % t)["n"]
        self.assertGreaterEqual(n("products"), 12)
        self.assertGreaterEqual(n("services"), 8)
        self.assertGreaterEqual(n("testimonials"), 2)
        self.assertGreaterEqual(n("gallery"), 10)
        self.assertGreaterEqual(n("enquiries"), 10)
        self.assertGreaterEqual(n("contact_messages"), 1)
        self.assertEqual(n("roles"), 2)

    def test_unique_and_foreign_key_constraints(self):
        with self.app.app_context():
            with self.assertRaises(db.integrity_errors):
                db.insert("users", {"role_id": 2, "full_name": "Dup", "email": "customer@example.com", "password_hash": "x"})
            with self.assertRaises(db.integrity_errors):
                db.insert("products", {"category_id": 99999, "name": "Bad", "slug": "bad", "product_code": "BAD-1"})

    def test_travel_tables_no_longer_exist(self):
        for t in ("itineraries", "itinerary_days", "itinerary_activities", "destinations", "attractions", "hotels", "restaurants", "travel_preferences"):
            with self.app.app_context():
                self.assertNotIn(t, db.table_names())

    def test_demo_accounts_exist_with_roles(self):
        rows = {r["email"]: r["role"] for r in self.q("SELECT u.email, r.name AS role FROM users u JOIN roles r ON r.id=u.role_id")}
        self.assertEqual(rows["admin@maabalvipackaging.com"], "admin")
        self.assertEqual(rows["customer@example.com"], "customer")


@unittest.skipUnless(os.getenv("TEST_MYSQL") == "1", "set TEST_MYSQL=1 to test a real MySQL server")
class MySQLConnectivity(unittest.TestCase):
    def test_mysql_connection(self):
        from config import Config
        app = create_app(Config)
        with app.app_context():
            self.assertEqual(db.scalar("SELECT 1"), 1)
            self.assertGreaterEqual(db.scalar("SELECT COUNT(*) FROM products"), 1)
