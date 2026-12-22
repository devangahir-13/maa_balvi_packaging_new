# Photos used by the website
| Where | File(s) |
|---|---|
| Header, footer, admin sidebar | `app/static/images/logo-mbp.png` (your MBP logo on a white badge), favicon `favicon.png` |
| Product photos (12) | `app/static/images/photos/products/<product-code>.<ext>` – the photo you assigned to each machine in the admin panel |
| Gallery (11) | `app/static/images/photos/gallery/g1 … g11` |
| Home hero slide 1 | `photos/shop-floor.webp` |
| Home "About us" | `photos/shop-front.webp` |
| About page | `photos/workshop.webp`, `photos/office.webp` |
| Your originals | `images/` (project root) |

To change a photo: Admin → Manage Products (edit product → upload image) or Admin → Manage Gallery. Photos you upload in the admin panel are saved in `app/static/uploads/` and are stored in the database, so they are **not** replaced by `seed.py` unless you run `python seed.py --reset`.
