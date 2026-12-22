"""GREY-BOX tests: black-box HTTP actions combined with knowledge of the schema to inspect the database."""
import json
import os
import re
from datetime import date, timedelta
from unittest import mock

from tests.base import BaseTestCase


class SecurityGreyBox(BaseTestCase):
    def test_passwords_stored_as_hashes(self):
        self.post("/auth/register", {"full_name": "Hash Check", "email": "hash@example.com", "password": "Strong@123", "confirm_password": "Strong@123"})
        row = self.q1("SELECT password_hash FROM users WHERE email='hash@example.com'")
        self.assertNotIn("Strong@123", row["password_hash"])
        self.assertTrue(row["password_hash"].startswith(("scrypt:", "pbkdf2:")))
        for u in self.q("SELECT password_hash FROM users"):
            self.assertNotIn("Admin@123", u["password_hash"])
            self.assertNotIn("Customer@123", u["password_hash"])

    def test_csrf_enforced_and_token_present_in_pages(self):
        r = self.client.get("/auth/login")
        self.assertRegex(r.get_data(as_text=True), r'name="csrf-token" content="[0-9a-f]{64}"')
        self.assertEqual(self.client.post("/auth/login", data={"email": "a@b.co", "password": "x"}).status_code, 400)
        self.assertEqual(self.client.post("/auth/login", data={"email": "a@b.co", "password": "x", "csrf_token": "forged"}).status_code, 400)

    def test_session_cookie_flags(self):
        r = self.client.get("/")
        cookie = r.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r.headers["X-Frame-Options"], "SAMEORIGIN")

    def test_sql_injection_attempts_are_harmless(self):
        before = self.q1("SELECT COUNT(*) AS n FROM users")["n"]
        for payload in ("' OR 1=1 --", "'; DROP TABLE users; --", "%' UNION SELECT password_hash FROM users --"):
            self.assertEqual(self.client.get("/products", query_string={"q": payload, "category": payload}).status_code, 200)
            self.assertEqual(self.client.get("/search", query_string={"q": payload}).status_code, 200)
            self.post("/auth/login", {"email": payload, "password": payload})
        self.assertEqual(self.q1("SELECT COUNT(*) AS n FROM users")["n"], before)

    def test_xss_is_escaped_in_output(self):
        payload = "<script>alert(1)</script>"
        self.post("/contact", {"name": "Xss Tester", "email": "xss@example.com", "subject": "Test subject", "message": payload + " padding text"})
        self.login(self.ADMIN)
        mid = self.q1("SELECT id FROM contact_messages WHERE email='xss@example.com'")["id"]
        html = self.client.get("/admin/messages/%d" % mid).get_data(as_text=True)
        self.assertNotIn(payload, html)
        self.assertIn("&lt;script&gt;", html)

    def test_deactivated_user_blocked_and_session_dropped(self):
        self.post("/auth/register", {"full_name": "Soon Gone", "email": "gone@example.com", "password": "Strong@123", "confirm_password": "Strong@123"})
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)
        self.x("UPDATE users SET is_active=0 WHERE email='gone@example.com'")
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)  # existing session no longer valid
        other = self.app.test_client()
        r = self.post("/auth/login", {"email": "gone@example.com", "password": "Strong@123"}, client=other)
        self.assertEqual(r.status_code, 401)
        self.assertIn(b"deactivated", r.data)

    def test_admin_cannot_deactivate_self(self):
        self.login(self.ADMIN)
        aid = self.q1("SELECT id FROM users WHERE email=%s", (self.ADMIN[0],))["id"]
        self.post("/admin/users/%d/toggle" % aid)
        self.assertEqual(self.q1("SELECT is_active FROM users WHERE id=%s", (aid,))["is_active"], 1)

    def test_password_reset_token_lifecycle(self):
        self.post("/auth/forgot-password", {"email": self.CUSTOMER[0]})
        outbox = self.outbox()
        token = re.findall(r"/auth/reset-password/([\w-]+)", outbox)[-1]
        self.assertEqual(self.client.get("/auth/reset-password/" + token).status_code, 200)
        self.assertEqual(self.client.get("/auth/reset-password/invalid-token").status_code, 302)
        r = self.post("/auth/reset-password/" + token, {"password": "Reset@12345", "confirm_password": "Reset@12345"}, follow_redirects=True)
        self.assertIn(b"has been reset", r.data)
        self.assertEqual(self.client.get("/auth/reset-password/" + token).status_code, 302)  # single use
        self.assertEqual(self.login((self.CUSTOMER[0], "Reset@12345")).status_code, 302)
        self.x("UPDATE users SET password_hash=%s WHERE email=%s", (self._orig_hash(), self.CUSTOMER[0]))

    def _orig_hash(self):
        from werkzeug.security import generate_password_hash
        return generate_password_hash(self.CUSTOMER[1])


class EnquiryGreyBox(BaseTestCase):
    def _submit(self, pid, **over):
        d = {"customer_name": "Grey Box", "email": "grey@example.com", "phone": "+91 90000 12345", "message": "Please quote for this machine.",
             "extra_product": str(pid), "extra_qty": "3"}
        d.update(over)
        return self.post("/enquiry/new", d, content_type="multipart/form-data", follow_redirects=True)

    def test_enquiry_rows_created_with_unique_code(self):
        pid = self.q1("SELECT id FROM products WHERE product_code='MBP-LFM-400'")["id"]
        self._submit(pid)
        self._submit(pid)
        rows = self.q("SELECT * FROM enquiries WHERE email='grey@example.com'")
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({r["enquiry_code"] for r in rows}), 2)
        items = self.q("SELECT * FROM enquiry_items WHERE enquiry_id=%s", (rows[0]["id"],))
        self.assertEqual((items[0]["product_id"], items[0]["quantity"], rows[0]["status"]), (pid, 3, "New"))
        self.assertIn("grey@example.com", self.outbox())

    def test_logged_in_enquiry_linked_and_notifies_user(self):
        self.login()
        uid = self.q1("SELECT id FROM users WHERE email=%s", (self.CUSTOMER[0],))["id"]
        self._submit(self.q1("SELECT id FROM products LIMIT 1")["id"], email=self.CUSTOMER[0])
        enq = self.q1("SELECT * FROM enquiries WHERE user_id=%s ORDER BY id DESC LIMIT 1", (uid,))
        self.assertIsNotNone(self.q1("SELECT id FROM notifications WHERE user_id=%s AND title LIKE %s", (uid, "%" + enq["enquiry_code"] + "%")))

    def test_attachment_stored_privately_and_admin_only(self):
        import io
        pid = self.q1("SELECT id FROM products LIMIT 1")["id"]
        d = {"customer_name": "Att Test", "email": "att@example.com", "phone": "+91 90000 12345", "message": "Spec sheet attached here.",
             "extra_product": str(pid), "attachment": (io.BytesIO(b"%PDF-1.4 hello"), "spec.pdf")}
        self.post("/enquiry/new", d, content_type="multipart/form-data")
        enq = self.q1("SELECT * FROM enquiries WHERE email='att@example.com'")
        self.assertTrue(enq["attachment_path"].startswith("enquiries/"))
        self.assertTrue(os.path.exists(os.path.join(self.Cfg.PRIVATE_UPLOAD_FOLDER, enq["attachment_path"])))
        self.assertFalse(os.path.exists(os.path.join(self.app.static_folder, "uploads", enq["attachment_path"])))
        self.assertEqual(self.client.get("/admin/enquiries/%d/attachment" % enq["id"]).status_code, 302)  # anonymous
        self.login(self.ADMIN)
        resp = self.client.get("/admin/enquiries/%d/attachment" % enq["id"])
        self.assertEqual(resp.data, b"%PDF-1.4 hello")
        resp.close()

    def test_status_change_creates_notification_and_email(self):
        enq = self.q1("SELECT * FROM enquiries WHERE user_id IS NOT NULL AND status='New' LIMIT 1")
        self.login(self.ADMIN)
        self.post("/admin/enquiries/%d/status" % enq["id"], {"status": "Under Review"})
        n = self.q1("SELECT * FROM notifications WHERE user_id=%s ORDER BY id DESC LIMIT 1", (enq["user_id"],))
        self.assertIn("Under Review", n["title"])
        self.assertIn("Under Review", self.outbox())

    def test_internal_notes_never_visible_to_customer(self):
        enq = self.q1("SELECT * FROM enquiries WHERE user_id IS NOT NULL LIMIT 1")
        self.login(self.ADMIN)
        self.post("/admin/enquiries/%d/note" % enq["id"], {"body": "SECRET-INTERNAL-NOTE do not share"})
        self.post("/admin/enquiries/%d/respond" % enq["id"], {"body": "Public reply to customer here"})
        cust = self.app.test_client()
        self.login(client=cust)
        html = cust.get("/dashboard/enquiries/%d" % enq["id"]).get_data(as_text=True)
        self.assertNotIn("SECRET-INTERNAL-NOTE", html)
        self.assertIn("Public reply to customer here", html)

    def test_quotation_workflow(self):
        enq = self.q1("SELECT * FROM enquiries WHERE user_id IS NOT NULL AND status='New' LIMIT 1")
        self.login(self.ADMIN)
        r = self.post("/admin/quotations/new", {"enquiry_id": enq["id"], "desc": ["Machine A", "Spare kit"], "qty": ["2", "1"], "price": ["100000", "5000"], "pid": ["", ""],
                                                 "tax_percent": "18", "discount": "5000", "valid_days": "15", "terms": "T", "notes": "N"})
        self.assertEqual(r.status_code, 302)
        q = self.q1("SELECT * FROM quotations WHERE enquiry_id=%s ORDER BY id DESC", (enq["id"],))
        self.assertEqual(float(q["subtotal"]), 205000.0)
        self.assertEqual(float(q["total"]), round(200000 * 1.18, 2))
        self.assertRegex(q["quotation_number"], r"^MBP-QT-\d{4}-\d{4}$")
        self.assertEqual(q["status"], "Draft")
        cust = self.app.test_client()
        self.login(client=cust)
        self.assertEqual(cust.get("/dashboard/quotations/%d" % q["id"]).status_code, 404)  # drafts are hidden
        self.post("/admin/quotations/%d/send" % q["id"])
        self.assertEqual(self.q1("SELECT status FROM enquiries WHERE id=%s", (enq["id"],))["status"], "Quotation Sent")
        self.assertEqual(cust.get("/dashboard/quotations/%d" % q["id"]).status_code, 200)
        pdf = cust.get("/dashboard/quotations/%d/pdf" % q["id"])
        self.assertTrue(pdf.data.startswith(b"%PDF"))
        r = self.post("/admin/quotations/new", {"enquiry_id": enq["id"], "desc": [""], "qty": ["1"], "price": ["1"], "tax_percent": "18"})
        self.assertIn(b"at least one line", r.data)


class AdminCrudGreyBox(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.login(self.ADMIN)

    def test_category_crud_and_integrity_protection(self):
        r = self.post("/admin/manage/categories/new", {"name": "Test Category", "description": "d", "sort_order": "50", "is_active": "on"}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        cid = self.q1("SELECT id FROM categories WHERE name='Test Category'")["id"]
        dup = self.post("/admin/manage/categories/new", {"name": "Test Category"}, content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"already exists", dup.data)
        self.post("/admin/manage/categories/%d/edit" % cid, {"name": "Test Category 2", "sort_order": "1"}, content_type="multipart/form-data")
        self.assertEqual(self.q1("SELECT slug FROM categories WHERE id=%s", (cid,))["slug"], "test-category-2")
        self.post("/admin/manage/categories/%d/delete" % cid)
        self.assertIsNone(self.q1("SELECT id FROM categories WHERE id=%s", (cid,)))
        used = self.q1("SELECT category_id AS id FROM products LIMIT 1")["id"]
        r = self.post("/admin/manage/categories/%d/delete" % used, follow_redirects=True)
        self.assertIn(b"still in use", r.data)
        self.assertIsNotNone(self.q1("SELECT id FROM categories WHERE id=%s", (used,)))

    def test_product_create_with_specs_image_and_duplicate_code(self):
        import io
        cat = self.q1("SELECT id FROM categories LIMIT 1")["id"]
        data = {"name": "Test Machine X1", "product_code": "tst-x1", "category_id": str(cat), "price": "123456.50", "availability": "In Stock", "is_active": "on",
                "short_description": "Short", "specs": "Speed: 10 rpm\nVoltage: 230 V", "images": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 30), "x.png")}
        r = self.post("/admin/products/new", data, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        p = self.q1("SELECT * FROM products WHERE product_code='TST-X1'")
        self.assertEqual(float(p["price"]), 123456.5)
        self.assertEqual(len(self.q("SELECT id FROM product_specifications WHERE product_id=%s", (p["id"],))), 2)
        img = self.q1("SELECT * FROM product_images WHERE product_id=%s", (p["id"],))
        self.assertEqual(img["is_primary"], 1)
        self.assertEqual(self.client.get("/products/" + p["slug"]).status_code, 200)
        dup = self.post("/admin/products/new", {**data, "images": (io.BytesIO(b""), "")}, content_type="multipart/form-data")
        self.assertIn(b"already uses this product code", dup.data)
        bad = self.post("/admin/products/new", {**data, "product_code": "tst-x2", "price": "abc", "specs": "no colon", "images": (io.BytesIO(b""), "")}, content_type="multipart/form-data")
        self.assertIn(b"Price must be", bad.data)
        self.post("/admin/products/%d/delete" % p["id"])
        self.assertIsNone(self.q1("SELECT id FROM products WHERE id=%s", (p["id"],)))
        self.assertEqual(self.q("SELECT id FROM product_images WHERE product_id=%s", (p["id"],)), [])  # cascade
        if os.path.exists(os.path.join(self.app.static_folder, img["image_path"])):
            self.fail("uploaded image file should be removed with the product")

    def test_gallery_validation_and_settings_update(self):
        r = self.post("/admin/manage/gallery/new", {"title": "Vid", "category": "video", "media_type": "video", "video_url": "http://insecure.example.com"}, content_type="multipart/form-data")
        self.assertIn(b"must start with https", r.data)
        r = self.post("/admin/manage/gallery/new", {"title": "Vid", "category": "video", "media_type": "video", "video_url": "https://www.youtube.com/watch?v=abcdefghijk", "is_active": "on"}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        self.assertIn(b"youtube.com/embed/abcdefghijk", self.client.get("/gallery?category=video").data)
        row = self.q1("SELECT id FROM website_settings WHERE setting_key='phone'")
        self.post("/admin/settings", {"s_%d" % row["id"]: "+91 11111 22222"})
        self.assertIn(b"+91 11111 22222", self.client.get("/contact").data)

    def test_user_toggle_and_message_reply(self):
        uid = self.q1("SELECT id FROM users WHERE email=%s", (self.CUSTOMER[0],))["id"]
        self.post("/admin/users/%d/toggle" % uid)
        self.assertEqual(self.q1("SELECT is_active FROM users WHERE id=%s", (uid,))["is_active"], 0)
        self.post("/admin/users/%d/toggle" % uid)
        self.assertEqual(self.q1("SELECT is_active FROM users WHERE id=%s", (uid,))["is_active"], 1)
        mid = self.q1("SELECT id FROM contact_messages WHERE status='New' LIMIT 1")["id"]
        self.client.get("/admin/messages/%d" % mid)
        self.assertEqual(self.q1("SELECT status FROM contact_messages WHERE id=%s", (mid,))["status"], "Read")
        self.post("/admin/messages/%d/reply" % mid, {"body": "Thanks for writing to us."})
        self.assertEqual(self.q1("SELECT status FROM contact_messages WHERE id=%s", (mid,))["status"], "Replied")

    def test_admin_charts_data(self):
        html = self.client.get("/admin/").get_data(as_text=True)
        self.assertIn('id="chartData"', html)
        data = json.loads(re.search(r'id="chartData">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(len(data["months"]), 6)
        self.assertEqual(sum(data["category_counts"]), self.q1("SELECT COUNT(*) AS n FROM products")["n"])
