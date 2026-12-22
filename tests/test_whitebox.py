"""WHITE-BOX tests: unit tests that exercise internal functions and branches directly."""
import io
from datetime import date, timedelta

from werkzeug.datastructures import MultiDict

from app import template_utils, utils
from app.extensions import db, mysql_to_sqlite, split_statements
from app.services.quotation_service import calculate_totals
from tests.base import BaseTestCase


class UtilityUnitTests(BaseTestCase):
    def test_password_rules(self):
        self.assertEqual(utils.password_errors("Strong@123"), [])
        self.assertGreaterEqual(len(utils.password_errors("abc")), 3)
        self.assertTrue(any("uppercase" in e for e in utils.password_errors("lowercase1")))

    def test_email_and_phone_validation(self):
        self.assertTrue(utils.valid_email("a.b+c@example.co.in"))
        for bad in ("", "a@b", "no-at.example.com", "a@@b.com", "x" * 200 + "@a.com"):
            self.assertFalse(utils.valid_email(bad), bad)
        self.assertTrue(utils.valid_phone("+91 98765 43210"))
        self.assertFalse(utils.valid_phone("12345"))
        self.assertFalse(utils.valid_phone("abcdefghij"))

    def test_safe_next(self):
        self.assertEqual(utils.safe_next("/admin/"), "/admin/")
        for bad in ("http://evil.com", "//evil.com", "javascript:alert(1)", "\\\\evil", "", None):
            self.assertIsNone(utils.safe_next(bad), bad)

    def test_slugify_clean_and_dates(self):
        self.assertEqual(utils.slugify("MB-A100 Automatic (FFS)!"), "mb-a100-automatic-ffs")
        self.assertEqual(utils.clean("  hi\x00there  ", 5), "hithe")
        self.assertEqual(utils.to_date("2026-03-04"), date(2026, 3, 4))
        self.assertIsNone(utils.to_date("not a date"))
        self.assertEqual(utils.to_int("abc", 7), 7)
        self.assertEqual(utils.to_int("500", 1, 1, 10), 10)

    def test_pagination_bounds(self):
        pg = utils.paginate(25, 99, 10)
        self.assertEqual((pg["page"], pg["pages"], pg["offset"]), (3, 3, 20))
        self.assertEqual(utils.paginate(0, 1, 10)["pages"], 1)

    def test_indian_currency_format(self):
        self.assertEqual(template_utils.inr(1234567.4), "₹12,34,567")
        self.assertEqual(template_utils.inr(999), "₹999")
        self.assertEqual(template_utils.inr(1500.5, 2), "₹1,500.50")
        self.assertEqual(template_utils.inr(None), "₹0")

    def test_video_embed_only_for_trusted_hosts(self):
        self.assertTrue(template_utils.video_embed("https://www.youtube.com/watch?v=abcdefghijk").startswith("https://www.youtube.com/embed/"))
        self.assertIsNone(template_utils.video_embed("https://evil.example.com/watch?v=abcdefghijk"))
        self.assertIsNone(template_utils.video_embed("javascript:alert(1)"))

    def test_upload_magic_bytes(self):
        from werkzeug.datastructures import FileStorage
        with self.app.test_request_context():
            good = FileStorage(io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 20), filename="a.png")
            rel, name = utils.save_upload(good, "unit", {"png"})
            self.assertTrue(rel.startswith("uploads/unit/"))
            utils.remove_upload(rel)
            with self.assertRaises(utils.UploadError):
                utils.save_upload(FileStorage(io.BytesIO(b"GIF89a"), filename="a.png"), "unit", {"png"})
            with self.assertRaises(utils.UploadError):
                utils.save_upload(FileStorage(io.BytesIO(b"x"), filename="a.php"), "unit", {"png"})


class DatabaseLayerUnitTests(BaseTestCase):
    def test_schema_converter(self):
        with open("database.sql", encoding="utf8") as fh:
            sql = mysql_to_sqlite(fh.read())
        self.assertNotIn("AUTO_INCREMENT", sql)
        self.assertNotIn("ENGINE=", sql)
        self.assertNotIn("ON UPDATE", sql)
        self.assertIn("INTEGER PRIMARY KEY AUTOINCREMENT", sql)
        self.assertIn("CREATE INDEX IF NOT EXISTS idx_users_role ON users", sql)
        self.assertGreater(len(split_statements(sql)), 40)

    def test_identifier_guard_blocks_sql_injection_in_helpers(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                db.insert("users; DROP TABLE users", {"a": 1})
            with self.assertRaises(ValueError):
                db.update("users", 1, {"name=1 --": "x"})

    def test_parameter_binding_neutralises_injection(self):
        with self.app.app_context():
            row = db.one("SELECT id FROM users WHERE email=%s", ("' OR '1'='1",))
            self.assertIsNone(row)
            self.assertGreater(db.scalar("SELECT COUNT(*) FROM users"), 1)


class QuotationUnitTests(BaseTestCase):
    def test_totals_with_discount_and_tax(self):
        t = calculate_totals([{"quantity": 2, "unit_price": 100000.0}, {"quantity": 1, "unit_price": 50000.0}], 18, 10000)
        self.assertEqual(t["subtotal"], 250000.0)
        self.assertEqual(t["tax_amount"], round(240000 * 0.18, 2))
        self.assertEqual(t["total"], 240000 + 43200)

    def test_discount_cannot_exceed_subtotal(self):
        t = calculate_totals([{"quantity": 1, "unit_price": 1000.0}], 18, 5000)
        self.assertEqual(t["discount"], 1000.0)
        self.assertEqual(t["total"], 0)


