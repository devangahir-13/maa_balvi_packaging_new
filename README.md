# MAA BALVI PACKAGING — Packaging Machinery Website

A full-stack **Flask + MySQL** web application for a packaging-machinery manufacturer: catalogue, enquiries and quotations, services, gallery, customer dashboard and a complete admin panel.

> **Demo credentials (development only — change before deployment!)**
> | Role | Email | Password |
> |---|---|---|
> | Admin | `admin@maabalvipackaging.com` | `Admin@123` |
> | Customer | `customer@example.com` | `Customer@123` |
>
> Passwords are stored only as salted hashes (created by `seed.py`).

---

## What changed in this update
* **Your real photos are now part of the project.** Product photos (all 12 machines), the 11 gallery photos, workshop / office / shop-front photos and the **MBP logo** are stored in `app/static/images/photos/` and `app/static/images/logo-mbp.png`, and `seed.py` loads them, so a fresh install shows them straight away. Your original files are also kept in the `images/` folder at the project root. Your admin edits were carried over too: real address, phone, tagline, product names (without the old "MB-xxx" prefix), the Auger Powder machine price (₹1,25,000) and your two testimonials.
* **Itinerary Generator and all trip-plan features were removed completely** (pages, routes, menu links, dashboard section, AI settings, database tables, sample data, tests).
* **One header everywhere** – the same fully responsive navbar (offcanvas menu on phones/tablets, shrink-on-scroll, search dropdown, scroll-progress bar) now appears on the public site, itinerary pages, customer dashboard and the admin panel.
* **Home hero is an auto-rotating slider** (5 slides, 4.5 s, progress bar, swipe/arrow/dot controls; slides come from the company intro + your *featured* products).
* **Removed:** home "Everything under one roof" section, product-page *Search & filter* panel, client-side *Enquiry List* (header icon, buttons, page and routes), and the admin *Itinerary Statistics* page/menu/charts. Quotation requests still work through **Get a Quote** / **Request Quotation**.
* **Added:** machine-category grid, trusted-by marquee, *How we work* timeline (editable in Admin → Website Content), testimonial carousel, richer admin dashboard (welcome banner, quotation value, enquiry-status chart, latest messages), card tilt/hover effects, back-to-top button, reduced-motion support.

## Table of contents
1. [Project introduction](#1-project-introduction) · 2. [Objectives](#2-project-objectives) · 3. [Scope](#3-project-scope) · 4. [Features & modules](#4-features-and-modules) · 5. [Technology stack](#5-technology-stack) · 6. [System requirements](#6-system-requirements) · 7. [Folder structure](#7-project-folder-structure) · 8. [Database design](#8-database-design) · 9. [ER diagram](#9-er-diagram) · 10. [Installation](#10-installation-instructions-windows) · 11. [XAMPP](#11-xampp-configuration) · 12. [Database setup](#12-database-setup) · 13. [Python environment](#13-python-environment-setup) · 14. [Run](#14-application-execution) · 15. [Admin login](#15-admin-login) · 16. [Customer login](#16-customer-login) · 17. [Using the website](#17-using-the-website) · 18. [Testing](#18-testing-instructions) · 19. [Troubleshooting](#19-troubleshooting) · 20. [Future enhancements](#20-future-enhancements) · [Diagrams](#diagrams)

## 1. Project introduction
Maa Balvi Packaging is a packaging-machinery manufacturer. This application lets customers explore machines, request quotations and track enquiries, while administrators manage the catalogue, enquiries, quotations, content and users.

## 2. Project objectives
* Present the company and its machines professionally (premium blue/white/navy industrial design, responsive).
* Convert visitors into leads through an enquiry → quotation workflow with e-mail and in-app notifications.
* Give administrators full control (CRUD, analytics, content) behind authentication and role checks.
* Follow standard web-security practice (CSRF, hashing, parameterised SQL, upload validation, access control).

## 3. Project scope
**In scope:** public website, authentication, customer dashboard, admin panel, enquiries/quotations (with PDF), gallery, content management, notifications, automated tests, documentation.
**Out of scope / not included:** online payments, real hotel/flight booking, live pricing feeds, multi-language UI, a production deployment (see *Future enhancements* and `docs/DEPLOYMENT_SECURITY.md`).

## 4. Features and modules
| # | Module | Highlights |
|---|---|---|
| 1 | Home | **Auto-rotating hero image slider** (company slide + featured machines, every 4.5 s, swipe/arrows/dots), animated statistics, trusted-by marquee, about, machine-category grid, why-choose, featured machines, services, *How we work* timeline, industries, testimonial carousel, announcements, CTA — all driven by the database |
| 2 | About Us | History, mission/vision, values, capabilities, QA, infrastructure, achievements, team (admin-editable) |
| 3 | Products | Responsive catalogue grid with pagination (categories reachable from the Products menu), detail page with image gallery, specs table, related machines and *Request Quotation* |
| 4 | Enquiry & Quotation | Validated form, private attachment upload, unique enquiry ID (`MBP-ENQ-YYYYMMDD-XXXX`), confirmation, admin status workflow (New → Under Review → Quotation Sent → Approved/Rejected → Completed), internal notes, replies by e-mail, quotations with GST, PDF download |
| 5 | Services | 8 services, each with an enquiry button |
| 6 | Industries | 8 industries (admin-editable) |
| 7 | Gallery | Machine / Factory / Process / Video / Project galleries; admin upload, edit, delete |
| 9 | Authentication | Register, login, logout, forgot/reset password (hashed one-hour tokens), profile, change password, roles (admin/customer), login throttling |
| 10 | Customer dashboard | Profile, recent enquiries + status, replies, quotations, notifications |
| 11 | Admin dashboard | KPIs, quotation value cards, Chart.js charts (monthly enquiries, enquiry status, products by category), manage products/categories/services/gallery/users/enquiries/quotations/testimonials/content/contact messages/settings, plus industries, team, FAQs, announcements |
| 12 | Contact | Form stored in MySQL, OpenStreetMap (Leaflet) map, admin inbox with reply |
| 13 | Extra pages | FAQ, Privacy, Terms, Search results, 400/403/404/413/500 pages |

## 5. Technology stack
Frontend: HTML5, CSS3, JavaScript, Bootstrap 5, Font Awesome, Fetch API, Leaflet.js (maps), Chart.js (charts).
Backend: Python 3.10+, Flask (Blueprints, sessions, Jinja2), Werkzeug password hashing, python-dotenv, PyMySQL, ReportLab (PDFs).
Database: MySQL/MariaDB (XAMPP) managed with phpMyAdmin.
Testing: pytest-compatible `unittest` tests running on a temporary SQLite database.
No paid service is required. Bootstrap, Font Awesome, Leaflet, Chart.js and map tiles are loaded from public CDNs, so the browser needs internet access.

## 6. System requirements
* Windows 10/11 (also works on macOS/Linux), 4 GB RAM
* Python **3.10 or newer** (tick *Add python.exe to PATH* in the installer)
* XAMPP (MySQL/MariaDB + phpMyAdmin; Apache is optional for this project but needed for phpMyAdmin)
* Visual Studio Code, Google Chrome, internet access for CDN assets

## 7. Project folder structure
```
maa_balvi_packaging/
├── app.py                  # entry point (python app.py)
├── config.py               # configuration from environment / .env
├── requirements.txt
├── .env.example            # copy to .env
├── database.sql            # complete MySQL schema (24 tables)
├── seed.py / seed_data.py  # creates schema + demo data (hashed demo accounts)
├── images/                 # your original photos (kept as a backup)
├── README.md
├── app/
│   ├── __init__.py         # application factory, error handlers, context processors
│   ├── extensions.py       # database layer (MySQL via PyMySQL; SQLite for tests)
│   ├── security.py         # CSRF protection + security headers
│   ├── utils.py            # validation, decorators, uploads, pagination, logging
│   ├── template_utils.py   # Jinja filters (₹ formatting, dates, video embeds)
│   ├── auth/ (routes.py, forms.py)
│   ├── main/  products/  enquiries/  contact/  dashboard/  admin/ (routes.py, crud.py)
│   ├── models/models.py    # constants + shared queries
│   ├── services/ (email_service.py, quotation_service.py)
│   ├── templates/ (public, dashboard, admin/, errors/)
│   └── static/ (css/, js/, images/ incl. images/photos/, uploads/, fonts/)
├── tests/                  # white-box, black-box, grey-box, database, navigation tests
├── docs/                   # ARCHITECTURE.md, DATABASE.md, ROUTES.md, TEST_REPORT.md, DEPLOYMENT_SECURITY.md, CHECKLIST.md
├── migrations/             # notes on schema changes
├── tools/                  # placeholder-image + route-list generators
└── instance/               # runtime files (secret key, private uploads, outbox.log) – not committed
```
(The brief's `app/init.py` is the standard Python package file `app/__init__.py`.)

## 8. Database design
`database.sql` creates database **`maa_balvi_packaging`** with **24 InnoDB tables** (utf8mb4): users/roles, catalogue, enquiries/quotations, gallery, content tables and logs; `website_settings` rows drive editable content. Highlights: primary keys everywhere, foreign keys with deliberate `ON DELETE` rules, unique constraints (email, product code, slugs, enquiry code, quotation number), indexes on lookup columns, `DECIMAL` for money, timestamps, image **paths** (never blobs). A table dictionary is in `docs/DATABASE.md`.

## 9. ER diagram
```mermaid
erDiagram
    roles ||--o{ users : has
    users ||--o{ enquiries : submits
    users ||--o{ notifications : receives
    users ||--o{ password_resets : requests
    users ||--o{ activity_logs : performs
    categories ||--o{ products : groups
    products ||--o{ product_images : has
    products ||--o{ product_specifications : has
    products ||--o{ enquiry_items : requested_in
    products ||--o{ quotation_items : quoted_in
    services ||--o{ enquiries : about
    enquiries ||--o{ enquiry_items : contains
    enquiries ||--o{ enquiry_messages : discussion
    enquiries ||--o{ quotations : leads_to
    quotations ||--o{ quotation_items : lists
    users { int id PK
            int role_id FK
            string email UK
            string password_hash
            bool is_active }
    products { int id PK
               int category_id FK
               string product_code UK
               decimal price }
    enquiries { int id PK
                string enquiry_code UK
                int user_id FK
                string status }
```

## 10. Installation instructions (Windows)
1. **Install Python** 3.10+ from python.org (check *Add to PATH*). Verify: `python --version`.
2. **Install XAMPP** from apachefriends.org.
3. **Start Apache and MySQL** in the XAMPP Control Panel.
4. **Create the database** (see §12) — or let `seed.py` create it.
5. **Import `database.sql`** in phpMyAdmin (optional if you run `seed.py`).
6. **Open the project folder in VS Code** (*File → Open Folder → maa_balvi_packaging*) and open a terminal (*Terminal → New Terminal*).
7. **Create a virtual environment:** `python -m venv venv`
8. **Activate and install requirements:**
   ```powershell
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   (If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process Bypass`, then activate again.)
9. **Configure `.env`:** `copy .env.example .env` — the XAMPP defaults (user `root`, empty password, host `127.0.0.1`, port `3306`) already work. Set `FLASK_DEBUG=1` for development.
10. **Run the seed script:** `python seed.py`
11. **Start the server:** `python app.py`
12. **Open Google Chrome** at **http://127.0.0.1:5000**

## 11. XAMPP configuration
* Open the XAMPP Control Panel → **Start** *MySQL* (and *Apache* for phpMyAdmin at `http://localhost/phpmyadmin`).
* Default MySQL credentials: user `root`, password empty, port `3306`. If you set a root password, put it in `DB_PASSWORD` in `.env`.
* If port 3306 is used by another MySQL service, change the port in XAMPP (*Config → my.ini*) and set `DB_PORT` in `.env`.

## 12. Database setup
**Option A (recommended): automatic.** `python seed.py` creates the database if it is missing, applies `database.sql` and loads demo data. Re-running is safe (it refuses to duplicate data); `python seed.py --reset` drops all tables and starts over (**destroys data**).

**Option B: phpMyAdmin.** Open `http://localhost/phpmyadmin` → *Import* → choose `database.sql` → *Go* (the file creates and selects the database itself). Then run `python seed.py` to add demo data and the hashed demo accounts.

## 13. Python environment setup
```powershell
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```
Dependencies: Flask, python-dotenv, PyMySQL, cryptography, reportlab, pytest.

## 14. Application execution
```powershell
python app.py
```
Open **http://127.0.0.1:5000**. Health check: `http://127.0.0.1:5000/healthz` → `{"status":"ok","database":"connected"}`.

## 15. Admin login
Go to *Login* → `admin@maabalvipackaging.com` / `Admin@123` → you are redirected to **/admin/**. **Change this password immediately** (Admin → Admin Profile → Change password) and never deploy with demo credentials.

## 16. Customer login
`customer@example.com` / `Customer@123` → **/dashboard/**. Or click *Register* to create your own account.

## 17. Using the website
* **Visitors:** browse machines (Products menu and category grid), read About/Services/Industries/Gallery/FAQ, send a **Get a Quote** enquiry or a contact message.
* **Customers:** register/log in, then follow enquiries and quotations in the dashboard (status, replies from our team, quotation PDFs) and manage the profile.
* **Administrators:** manage products, categories, services, gallery, testimonials, FAQs, team, industries, announcements, website content and settings, handle enquiries and quotations, answer contact messages, and manage users.

## 18. Testing instructions
```powershell
pytest -v                       # or:  python -m unittest discover -s tests -t . -v
```
The suite (85 tests) uses a temporary SQLite database built from `database.sql`, so **MySQL need not be running**. To also test a live MySQL server: `set TEST_MYSQL=1` then run the tests (uses your `.env`). Categories: **white-box** (`test_whitebox.py` – internal functions/branches), **black-box** (`test_blackbox.py` – HTTP only), **grey-box** (`test_greybox.py` – HTTP + database inspection), **database** (`test_database.py`) and **navigation** (`test_links.py` – crawls every internal link). A sample run is in `docs/TEST_REPORT.md`.

## 19. Troubleshooting
| Problem | Fix |
|---|---|
| `Can't connect to MySQL server` | Start **MySQL** in XAMPP; check `DB_HOST/DB_PORT/DB_USER/DB_PASSWORD` in `.env` |
| `Access denied for user 'root'` | Put your MySQL root password in `DB_PASSWORD` |
| `Unknown database` | Run `python seed.py` (creates it) or create `maa_balvi_packaging` in phpMyAdmin |
| `ModuleNotFoundError` | Activate the venv and run `pip install -r requirements.txt` |
| PowerShell won't activate venv | `Set-ExecutionPolicy -Scope Process Bypass` |
| Port 5000 in use | Edit the port in `app.py` |
| Pages look unstyled / no maps / no charts | The browser needs internet for Bootstrap, Font Awesome, Leaflet, Chart.js and map tiles |
| "Email not sent" messages | SMTP is optional. Without `MAIL_SERVER`, emails are written to `instance/outbox.log` (this also includes password-reset links in development) |
| Forgot admin password | `python seed.py --reset` (wipes data) or update the hash in phpMyAdmin using a value generated by `python -c "from werkzeug.security import generate_password_hash as g; print(g('NewPass@123'))"` |
| Upload rejected | Allowed: images (PNG/JPG/WEBP/GIF) and enquiry attachments (PDF/PNG/JPG/DOCX/XLSX), max 8 MB, content must match extension |

## 20. Future enhancements
Online payments and order tracking · live hotel/flight/price APIs · multi-language UI · e-signature on quotations · WhatsApp/SMS notifications · product comparison · CMS-style page builder · rate limiting backed by Redis · CAPTCHA on public forms · Docker/Gunicorn/Nginx deployment profile · Alembic migrations · richer analytics.

---

## Diagrams

### System architecture
```mermaid
flowchart LR
  B[Browser<br/>Bootstrap + JS + Leaflet + Chart.js] -->|HTTP / Fetch| F[Flask app<br/>Blueprints + Jinja2]
  F --> S[Security layer<br/>CSRF, sessions, role checks]
  F --> DB[(MySQL<br/>maa_balvi_packaging)]
  F --> E[Email service<br/>SMTP or outbox.log]
  F --> FS[(File storage<br/>static/uploads, instance/private_uploads)]
```

### Data-flow diagram (level 0 / 1)
```mermaid
flowchart TB
  C[Customer] -->|enquiry, quote request| P1((1 Enquiry & Quotation))
  C -->|credentials| P3((3 Authentication))
  A[Administrator] -->|status, notes, quotes| P1
  A -->|content, products| P4((4 Content & Catalogue Mgmt))
  P1 <--> D1[(enquiries, quotations)]
  P3 <--> D4[(users, roles, password_resets)]
  P4 <--> D5[(products, categories, services, gallery, settings)]
  P1 -->|notifications / email| C
```

### Use-case diagram
```mermaid
flowchart LR
  V([Visitor]) --- U1[Browse machines / search]
  V --- U2[Submit enquiry / contact]
  V --- U3[Register / log in]
  C([Customer]) --- U4[Track enquiries & quotations]
  C --- U6[Manage profile & password]
  A([Administrator]) --- U7[Manage products, categories, services, gallery, content]
  A --- U8[Handle enquiries, create & send quotations]
  A --- U10[Manage users, messages, settings]
  A --- U11[View analytics dashboard]
```

### Flowchart – enquiry & quotation
```mermaid
flowchart TD
  A[Open Get a Quote / machine page] --> B[Fill enquiry form]
  B --> C{Client + server validation}
  C -- invalid --> B
  C -- valid --> D[(Save enquiry + items, unique ID)]
  D --> E[Confirmation page + email]
  E --> F[Admin reviews: status / notes / reply]
  F --> G[Create quotation with GST]
  G --> H[Send -> status 'Quotation Sent' + notification]
  H --> I[Customer views / downloads PDF]
```

### Flowchart – authentication
```mermaid
flowchart TD
  L[Login form] --> T{Throttled?}
  T -- yes --> E429[429 try later]
  T -- no --> U{User exists, active, hash matches?}
  U -- no --> F[Generic error + count failure]
  U -- yes --> S[Clear session, set user id] --> R{Role}
  R -- admin --> AD[/admin/]
  R -- customer --> CD[/dashboard/]
```

---
*Sample data (company address, phone, team, testimonials, statistics, machine prices) is fictional placeholder content — replace it with real information. Legal pages are templates and should be reviewed by a professional.*
