"""Navigation integrity: every internal link and every url_for() endpoint referenced by templates must resolve."""
import os
import re
from html import unescape

from tests.base import BaseTestCase

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "templates")


class TemplateReferences(BaseTestCase):
    def test_all_url_for_endpoints_exist(self):
        endpoints = {r.endpoint for r in self.app.url_map.iter_rules()}
        missing = []
        for root, _, files in os.walk(TEMPLATES):
            for f in files:
                with open(os.path.join(root, f), encoding="utf8") as fh:
                    text = fh.read()
                for ep in re.findall(r"url_for\(\s*'([\w.]+)'", text):
                    if ep not in endpoints:
                        missing.append((f, ep))
        self.assertEqual(missing, [])

    def test_all_extended_and_included_templates_exist(self):
        names = set()
        for root, _, files in os.walk(TEMPLATES):
            for f in files:
                names.add(os.path.relpath(os.path.join(root, f), TEMPLATES).replace(os.sep, "/"))
        missing = []
        for n in names:
            with open(os.path.join(TEMPLATES, n), encoding="utf8") as fh:
                for ref in re.findall(r"\{%\s*(?:extends|import|include)\s+'([^']+)'", fh.read()):
                    if ref not in names:
                        missing.append((n, ref))
        self.assertEqual(missing, [])

    def test_every_template_is_used_by_a_route_or_extends_chain(self):
        sources = ""
        for root, _, files in os.walk(os.path.join(TEMPLATES, "..")):
            for f in files:
                if f.endswith(".py"):
                    with open(os.path.join(root, f), encoding="utf8") as fh:
                        sources += fh.read()
        unused = []
        for root, _, files in os.walk(TEMPLATES):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), TEMPLATES).replace(os.sep, "/")
                if rel.startswith("emails/") or rel in ("_macros.html",):
                    continue
                with open(os.path.join(TEMPLATES, rel), encoding="utf8") as fh:
                    pass
                if rel not in sources and not re.search(r"(extends|include)\s+'%s'" % re.escape(rel), self._all_templates()):
                    unused.append(rel)
        self.assertEqual([u for u in unused if not u.startswith("errors/")], [])

    def _all_templates(self):
        out = ""
        for root, _, files in os.walk(TEMPLATES):
            for f in files:
                with open(os.path.join(root, f), encoding="utf8") as fh:
                    out += fh.read()
        return out


class LinkCrawler(BaseTestCase):
    def crawl(self, client, seeds, limit=400):
        seen, queue, bad = set(), list(seeds), []
        while queue and len(seen) < limit:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            resp = client.get(url)
            if resp.status_code >= 400:
                bad.append((url, resp.status_code))
                continue
            if resp.status_code == 200 and "text/html" in resp.content_type:
                html = resp.get_data(as_text=True)
                for href in re.findall(r'href="(/[^"#]*)', html):
                    href = unescape(href)
                    if href.startswith(("/static/", "//")) or "/pdf" in href or "attachment" in href:
                        continue
                    if href not in seen:
                        queue.append(href)
            resp.close()
        return seen, bad

    def test_public_site_links(self):
        seen, bad = self.crawl(self.client, ["/", "/products", "/about", "/services", "/gallery", "/contact", "/faq"])
        self.assertEqual(bad, [])
        self.assertGreater(len(seen), 40)

    def test_customer_area_links(self):
        self.login()
        seen, bad = self.crawl(self.client, ["/dashboard/", "/dashboard/enquiries"])
        self.assertEqual(bad, [])
        self.assertTrue(any(u.startswith("/dashboard/enquiries/") for u in seen))

    def test_admin_area_links(self):
        self.login(self.ADMIN)
        seen, bad = self.crawl(self.client, ["/admin/"])
        self.assertEqual(bad, [])
        self.assertGreater(len(seen), 25)
