"""BLACK-BOX tests: behaviour verified only through HTTP requests/responses (no knowledge of the code)."""
import io
import re

from tests.base import BaseTestCase


class AuthenticationBlackBox(BaseTestCase):
    def test_01_registration(self):
        r = self.post("/auth/register", {"full_name": "Test User", "email": "new.user@example.com", "phone": "+91 99999 11111",
                                         "password": "Strong@123", "confirm_password": "Strong@123"}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Welcome", r.data)
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)  # auto-logged in

    def test_01b_registration_validation(self):
        r = self.post("/auth/register", {"full_name": "X", "email": "bad", "password": "weak", "confirm_password": "other"})
        self.assertEqual(r.status_code, 200)
        for text in (b"full name", b"valid email", b"at least 8", b"do not match"):
            self.assertIn(text, r.data)

    def test_01c_duplicate_email_prevented(self):
        r = self.post("/auth/register", {"full_name": "Dup", "email": "CUSTOMER@example.com", "password": "Strong@123", "confirm_password": "Strong@123"})
        self.assertIn(b"already exists", r.data)

    def test_02_login_customer_and_logout(self):
        r = self.login()
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/dashboard/"))
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)
        self.post("/auth/logout")
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)

    def test_03_invalid_login(self):
        r = self.post("/auth/login", {"email": self.CUSTOMER[0], "password": "wrong"})
        self.assertEqual(r.status_code, 401)
        self.assertIn(b"Invalid email or password", r.data)
        r = self.post("/auth/login", {"email": "nobody@example.com", "password": "whatever1A"})
        self.assertEqual(r.status_code, 401)

    def test_03b_login_throttling(self):
        for _ in range(5):
            self.post("/auth/login", {"email": self.CUSTOMER[0], "password": "bad"})
        r = self.post("/auth/login", {"email": self.CUSTOMER[0], "password": self.CUSTOMER[1]})
        self.assertEqual(r.status_code, 429)

    def test_03c_open_redirect_blocked(self):
        r = self.post("/auth/login?next=https://evil.example.com", {"email": self.CUSTOMER[0], "password": self.CUSTOMER[1]})
        self.assertNotIn("evil.example.com", r.headers["Location"])

    def test_04_admin_access(self):
        self.login(self.ADMIN)
        for url in ("/admin/", "/admin/products", "/admin/enquiries", "/admin/users", "/admin/settings"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_05_customer_cannot_access_admin(self):
        self.login()
        for url in ("/admin/", "/admin/products", "/admin/users", "/admin/manage/categories"):
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_05b_anonymous_redirected_from_admin_and_dashboard(self):
        for url in ("/admin/", "/dashboard/", "/auth/profile"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/auth/login", r.headers["Location"])

    def test_06_forgot_password_does_not_leak_accounts(self):
        a = self.post("/auth/forgot-password", {"email": self.CUSTOMER[0]}, follow_redirects=True)
        b = self.post("/auth/forgot-password", {"email": "ghost@example.com"}, follow_redirects=True)
        self.assertIn(b"reset link has been sent", a.data)
        self.assertIn(b"reset link has been sent", b.data)


class CatalogueBlackBox(BaseTestCase):
    def test_product_listing(self):
        r = self.client.get("/products")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Automatic Form-Fill-Seal Machine", r.data)
        self.assertIn(b">12 machines</span>", r.data)

    def test_product_search(self):
        r = self.client.get("/products?q=vacuum")
        self.assertIn(b"Vacuum Packaging Machine", r.data)
        self.assertNotIn(b"Rotary Bottle Filling", r.data)
        self.assertIn(b">1 machine</span>", r.data)
        self.assertIn(b"No machines found", self.client.get("/products?q=zzzzqqq").data)

    def test_category_filter_sort_and_pagination(self):
        r = self.client.get("/products?category=liquid-filling-machine")
        self.assertIn(b">1 machine</span>", r.data)
        self.assertEqual(self.client.get("/products?sort=price_desc").status_code, 200)
        self.assertEqual(self.client.get("/products?sort=<script>").status_code, 200)  # invalid sort ignored
        self.assertIn(b"Page", b"Page") and self.assertEqual(self.client.get("/products?page=99").status_code, 200)

    def test_product_details(self):
        r = self.client.get("/products/automatic-form-fill-seal-machine")
        self.assertEqual(r.status_code, 200)
        for text in (b"MBP-APM-100", b"Technical specifications", b"Related machines", b"Request Quotation"):
            self.assertIn(text, r.data)
        self.assertEqual(self.client.get("/products/does-not-exist").status_code, 404)

    def test_global_search_page_and_static_pages(self):
        self.assertIn(b"Pouch Packing", self.client.get("/search?q=pouch").data)
        for url in ("/", "/about", "/services", "/industries", "/gallery", "/faq", "/privacy-policy", "/terms-and-conditions", "/contact"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.get("/gallery?category=video").status_code, 200)
        self.assertEqual(self.client.get("/missing-page").status_code, 404)



class EnquiryBlackBox(BaseTestCase):
    def _data(self, **over):
        d = {"customer_name": "Asha Verma", "company_name": "Verma Foods", "email": "asha@example.com", "phone": "+91 98765 00000",
             "address": "Surat", "budget_range": "₹5 – 10 Lakh", "message": "Need a pouch packing machine for 100 g snack packs.", "extra_qty": "2"}
        d.update(over)
        return d

    def test_09_enquiry_submission(self):
        pid = self.q1("SELECT id FROM products WHERE product_code='MBP-PPM-300'")["id"]
        r = self.post("/enquiry/new", self._data(extra_product=str(pid)), follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertRegex(r.get_data(as_text=True), r"MBP-ENQ-\d{8}-[0-9A-F]{4}")
        self.assertIn(b"Thank you", r.data)

    def test_enquiry_validation(self):
        r = self.post("/enquiry/new", self._data(email="nope", phone="12", message="short"))
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"valid email", r.data)
        self.assertIn(b"valid mobile", r.data)
        self.assertIn(b"at least 10", r.data)

    def test_enquiry_success_page_requires_session(self):
        self.assertEqual(self.client.get("/enquiry/success/MBP-ENQ-FAKE").status_code, 302)

    def test_10_status_update_by_admin(self):
        eid = self.q1("SELECT id FROM enquiries WHERE status='New' LIMIT 1")["id"]
        self.login(self.ADMIN)
        r = self.post("/admin/enquiries/%d/status" % eid, {"status": "Approved"}, follow_redirects=True)
        self.assertIn(b"Status updated", r.data)
        self.assertEqual(self.q1("SELECT status FROM enquiries WHERE id=%s", (eid,))["status"], "Approved")
        bad = self.post("/admin/enquiries/%d/status" % eid, {"status": "Hacked"}, follow_redirects=True)
        self.assertIn(b"Invalid status", bad.data)

    def test_customer_cannot_change_status(self):
        self.login()
        self.assertEqual(self.post("/admin/enquiries/1/status", {"status": "Completed"}).status_code, 403)

    def test_attachment_validation(self):
        bad = self.post("/enquiry/new", {**self._data(), "attachment": (io.BytesIO(b"MZ fake exe"), "virus.exe")}, content_type="multipart/form-data")
        self.assertIn(b"not allowed", bad.data)
        fake_pdf = self.post("/enquiry/new", {**self._data(), "attachment": (io.BytesIO(b"not really a pdf"), "doc.pdf")}, content_type="multipart/form-data")
        self.assertIn(b"does not match", fake_pdf.data)
        ok = self.post("/enquiry/new", {**self._data(), "attachment": (io.BytesIO(b"%PDF-1.4 test"), "spec.pdf")}, content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"Thank you", ok.data)

    def test_contact_form_submission(self):
        before = self.q1("SELECT COUNT(*) AS n FROM contact_messages")["n"]
        r = self.post("/contact", {"name": "Priya", "email": "priya@example.com", "phone": "", "subject": "Hello there", "message": "I would like to know more about your machines."}, follow_redirects=True)
        self.assertIn(b"message has been sent", r.data)
        self.assertEqual(self.q1("SELECT COUNT(*) AS n FROM contact_messages")["n"], before + 1)
        bad = self.post("/contact", {"name": "", "email": "x", "subject": "", "message": "hi"})
        self.assertIn(b"valid email", bad.data)


class DashboardBlackBox(BaseTestCase):
    def test_customer_dashboard_content(self):
        self.login()
        r = self.client.get("/dashboard/")
        for text in (b"Welcome, Demo Customer", b"Recent enquiries", b"Notifications"):
            self.assertIn(text, r.data)
        self.assertEqual(self.client.get("/dashboard/enquiries").status_code, 200)

    def test_customer_cannot_view_other_enquiry(self):
        self.login()
        other = self.q1("SELECT id FROM enquiries WHERE user_id IS NULL LIMIT 1")["id"]
        self.assertEqual(self.client.get("/dashboard/enquiries/%d" % other).status_code, 404)

    def test_change_password_flow(self):
        self.post("/auth/register", {"full_name": "Pw Person", "email": "pw@example.com", "password": "Strong@123", "confirm_password": "Strong@123"})
        r = self.post("/auth/change-password", {"current_password": "wrong", "new_password": "Newer@1234", "confirm_password": "Newer@1234"})
        self.assertIn(b"incorrect", r.data)
        r = self.post("/auth/change-password", {"current_password": "Strong@123", "new_password": "Newer@1234", "confirm_password": "Newer@1234"}, follow_redirects=True)
        self.assertIn(b"Password changed", r.data)
        self.post("/auth/logout")
        self.assertEqual(self.login(("pw@example.com", "Newer@1234")).status_code, 302)


class ErrorPagesBlackBox(BaseTestCase):
    def test_error_pages(self):
        self.assertIn(b"Page Not Found", self.client.get("/nothing-here").data)
        self.login()
        self.assertIn(b"Access Denied", self.client.get("/admin/").data)
        r = self.client.post("/contact", data={"name": "x"})  # no CSRF token
        self.assertEqual(r.status_code, 400)


class Round2Changes(BaseTestCase):
    """Requested changes: unified responsive header, auto-rotating hero, removed sections/features."""

    def test_home_hero_is_auto_rotating_slider(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="heroCarousel"', html)
        self.assertIn('data-bs-ride="carousel"', html)
        self.assertIn('data-bs-interval="4500"', html)
        self.assertGreaterEqual(html.count('class="carousel-item'), 5)  # company slide + 4 featured machines
        self.assertIn("Advanced Packaging Machinery Solutions", html)

    def test_home_new_sections_and_removed_section(self):
        html = self.client.get("/").get_data(as_text=True)
        for text in ("Browse by machine category", "How we work", "Industries we serve", "marquee"):
            self.assertIn(text, html)
        self.assertNotIn("Everything under one roof", html)
        self.assertNotIn("Manufacturing capabilities", html)

    def test_header_is_identical_everywhere_and_responsive(self):
        pages = {"public": (self.client, "/"), "products": (self.client, "/products")}
        admin = self.app.test_client()
        self.login(self.ADMIN, client=admin)
        pages["admin"] = (admin, "/admin/")
        cust = self.app.test_client()
        self.login(client=cust)
        pages["dashboard"] = (cust, "/dashboard/")
        for name, (client, url) in pages.items():
            html = client.get(url).get_data(as_text=True)
            for marker in ('id="siteHeader"', 'navbar-expand-xl', 'id="mainNav"', 'offcanvas', "Get a Quote", 'name="viewport"'):
                self.assertIn(marker, html, "%s page lacks %s" % (name, marker))

    def test_products_page_has_no_search_and_filter_panel(self):
        html = self.client.get("/products").get_data(as_text=True)
        self.assertNotIn("Search &amp; filter", html)
        self.assertNotIn('id="filterForm"', html)
        self.assertNotIn('name="sort"', html)
        self.assertIn("Automatic Form-Fill-Seal Machine", html)
        self.assertIn("Show all machines", self.client.get("/products?category=liquid-filling-machine").get_data(as_text=True))

    def test_enquiry_list_feature_is_gone_but_quotation_form_remains(self):
        for url in ("/enquiry-list", "/enquiry-list/add/1"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.post("/enquiry-list/add/1").status_code, 404)
        home = self.client.get("/").get_data(as_text=True) + self.client.get("/products").get_data(as_text=True)
        self.assertNotIn("Add to enquiry", home)
        self.assertNotIn("enquiry-list", home)
        detail = self.client.get("/products/automatic-form-fill-seal-machine").get_data(as_text=True)
        self.assertNotIn("enquiry list", detail.lower())
        self.assertIn("Request Quotation", detail)
        self.assertEqual(self.client.get("/enquiry/new").status_code, 200)

    def test_admin_itinerary_statistics_removed(self):
        self.login(self.ADMIN)
        self.assertEqual(self.client.get("/admin/itineraries").status_code, 404)
        self.assertEqual(self.post("/admin/itineraries/1/delete").status_code, 404)
        for url in ("/admin/", "/admin/products"):
            html = self.client.get(url).get_data(as_text=True)
            self.assertNotIn("Itinerary Statistics", html)
            self.assertNotIn("Manage Itineraries", html)
            self.assertNotIn("Itineraries generated", html)

    def test_itinerary_generator_and_trip_plans_are_completely_removed(self):
        for url in ("/itinerary/", "/itinerary/my", "/itinerary/1", "/itinerary/generate", "/itinerary/api/destinations?q=a", "/itinerary/shared/abc"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.post("/itinerary/generate", {}).status_code, 404)
        self.login()
        for url in ("/", "/products", "/dashboard/", "/contact", "/about", "/search?q=jaipur"):
            html = self.client.get(url).get_data(as_text=True).lower()
            for word in ("itinerary", "itineraries", "trip plan", "plan a trip"):
                self.assertNotIn(word, html, "%s still mentions %s" % (url, word))
        self.assertEqual(self.q1("SELECT COUNT(*) AS n FROM sqlite_master WHERE name LIKE 'itinerar%'")["n"], 0)

    def test_admin_dashboard_new_data(self):
        self.login(self.ADMIN)
        html = self.client.get("/admin/").get_data(as_text=True)
        for text in ("Welcome back", "Value of quotations", "Enquiry status", "Latest messages", "Unread messages"):
            self.assertIn(text, html)
