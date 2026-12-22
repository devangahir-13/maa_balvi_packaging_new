"""Real photographs: every image path stored in the database must exist on disk and be used by the pages."""
import os

from tests.base import BaseTestCase


class PhotoIntegrity(BaseTestCase):
    def exists(self, rel):
        return os.path.isfile(os.path.join(self.app.static_folder, rel))

    def test_every_product_has_a_real_photo_file(self):
        rows = self.q("SELECT p.product_code, i.image_path FROM products p JOIN product_images i ON i.product_id=p.id")
        self.assertEqual(len(rows), 12)
        for r in rows:
            self.assertTrue(r["image_path"].startswith("images/photos/products/"), r)
            self.assertTrue(self.exists(r["image_path"]), "missing file for %s: %s" % (r["product_code"], r["image_path"]))

    def test_every_gallery_item_has_a_photo_file(self):
        rows = self.q("SELECT title, image_path FROM gallery")
        self.assertEqual(len(rows), 11)
        for r in rows:
            self.assertTrue(self.exists(r["image_path"]), r)

    def test_site_photos_logo_and_favicon_exist(self):
        for rel in ("images/photos/shop-floor.webp", "images/photos/shop-front.webp", "images/photos/workshop.webp",
                    "images/photos/office.webp", "images/logo-mbp.png", "images/favicon.png"):
            self.assertTrue(self.exists(rel), rel)

    def test_pages_show_the_photos(self):
        home = self.client.get("/").get_data(as_text=True)
        for rel in ("images/photos/shop-floor.webp", "images/photos/shop-front.webp", "images/logo-mbp.png", "images/photos/products/mbp-apm-100.jpg"):
            self.assertIn(rel, home)
        about = self.client.get("/about").get_data(as_text=True)
        self.assertIn("images/photos/workshop.webp", about)
        self.assertIn("images/photos/office.webp", about)
        gallery = self.client.get("/gallery").get_data(as_text=True)
        self.assertEqual(gallery.count("images/photos/gallery/"), 11 * 2)  # thumbnail link + image tag per item
        detail = self.client.get("/products/automatic-form-fill-seal-machine").get_data(as_text=True)
        self.assertIn("images/photos/products/mbp-apm-100.jpg", detail)
        self.assertNotIn("factory.svg", home + about)

    def test_real_company_details_are_seeded(self):
        contact = self.client.get("/contact").get_data(as_text=True)
        self.assertIn("Survey No. 402", contact)
        self.assertIn("Mavdi, Rajkot", contact)
        self.assertIn("+91 70966 65521", contact)
        self.assertIn("Devang Maru", self.client.get("/").get_data(as_text=True))
