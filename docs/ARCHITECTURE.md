# Architecture notes

## Layers
* **Presentation** – Jinja2 templates in three layouts: public (`base.html`), customer dashboard (`dashboard_base.html`), and admin (`admin/base.html`). All three include the same header partial `_navbar.html`.
* **Application** – Flask blueprints: `main`, `auth`, `products`, `enquiries`, `dashboard`, `admin`, `contact`. The admin blueprint registers a `before_request` guard so *every* admin route requires an authenticated administrator (403 otherwise).
* **Services** – `email_service` (SMTP or `instance/outbox.log`), `quotation_service` (maths, numbering, PDF), 
* **Data** – `extensions.Database`: thin wrapper over PyMySQL (MySQL/MariaDB) with parameterised queries; the same SQL runs on SQLite for tests (schema converted from `database.sql`).

## Request lifecycle
1. `before_request` (CSRF check on POST/PUT/PATCH/DELETE) → `load_user` (session → active user + role) → blueprint guard / decorators → view → template.
2. `after_request` adds security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`).

## Security controls
| Control | Where |
|---|---|
| Password hashing (Werkzeug scrypt/pbkdf2 salted) | `auth/routes.py`, `seed.py` |
| CSRF tokens (form field or `X-CSRFToken`) | `security.py` |
| SQL injection prevention | parameter binding everywhere; identifier whitelist in `db.insert/update` |
| XSS | Jinja autoescape; `nl2br` escapes first; map popups built with DOM `textContent` |
| Session | HttpOnly, SameSite=Lax, optional Secure, 8 h lifetime, session cleared on login (fixation) |
| Access control | `login_required`, admin blueprint guard, ownership checks (404 for other customers' enquiries and quotations) |
| Uploads | extension whitelist, magic-byte check, UUID names, 8 MB cap, enquiry attachments stored outside `static/` and served only to admins |
| Brute force | in-memory throttle: 5 failures / 10 min per IP+email |
| Open redirect | `safe_next()` only allows same-site paths |
| Account enumeration | identical response for forgot-password |
| Secrets | `.env` / environment; random secret key generated into `instance/.secret_key` when none is set |

