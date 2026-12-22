"""Create the schema (if needed) and load demo data.

    python seed.py            # create tables + load demo data (only if the database is empty)
    python seed.py --reset    # DROP all tables, recreate and reload demo data (destroys data!)

DEMO CREDENTIALS (development only - change before deployment):
    admin@maabalvipackaging.com / Admin@123
    customer@example.com        / Customer@123
"""
import sys
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

import seed_data as sd
from app import create_app
from app.extensions import db
from app.models.models import get_role_id
from app.utils import slugify


def ensure_mysql_database(app):
    """Create the MySQL database if it does not exist yet (XAMPP: user root, empty password)."""
    cfg = app.config
    if cfg["DB_ENGINE"] != "mysql":
        return
    import pymysql
    conn = pymysql.connect(host=cfg["DB_HOST"], port=cfg["DB_PORT"], user=cfg["DB_USER"], password=cfg["DB_PASSWORD"], charset="utf8mb4")
    with conn.cursor() as cur:
        cur.execute("CREATE DATABASE IF NOT EXISTS `%s` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci" % cfg["DB_NAME"].replace("`", ""))
    conn.commit()
    conn.close()


def drop_all():
    names = db.table_names()
    if db.engine == "mysql":
        db.execute("SET FOREIGN_KEY_CHECKS=0")
    for name in reversed(names):
        db.execute("DROP TABLE IF EXISTS %s" % name)
    if db.engine == "mysql":
        db.execute("SET FOREIGN_KEY_CHECKS=1")


def seed_all():
    now = datetime.now()
    role_admin, role_customer = get_role_id("admin"), get_role_id("customer")
    a, c = sd.DEMO_ADMIN, sd.DEMO_CUSTOMER
    admin_id = db.insert("users", {"role_id": role_admin, "full_name": a["full_name"], "email": a["email"], "phone": a["phone"],
                                   "password_hash": generate_password_hash(a["password"])})
    cust_id = db.insert("users", {"role_id": role_customer, "full_name": c["full_name"], "email": c["email"], "phone": c["phone"],
                                  "company": c["company"], "password_hash": generate_password_hash(c["password"])})

    cat_ids = []
    for i, (name, icon, desc) in enumerate(sd.CATEGORIES):
        cat_ids.append(db.insert("categories", {"name": name, "slug": slugify(name), "icon": icon, "description": desc, "sort_order": i}))

    product_ids = []
    for code, name, ci, short, desc, cap, speed, power, dims, weight, material, price, avail, featured, specs in sd.PRODUCTS:
        pid = db.insert("products", {"category_id": cat_ids[ci], "name": name, "slug": slugify(name), "product_code": code, "short_description": short,
                                     "description": desc, "capacity": cap, "operating_speed": speed, "power_consumption": power, "dimensions": dims,
                                     "weight": weight, "material": material, "price": price, "availability": avail, "is_featured": featured})
        product_ids.append(pid)
        for i, (sn, sv) in enumerate(specs):
            db.insert("product_specifications", {"product_id": pid, "spec_name": sn, "spec_value": sv, "sort_order": i})
        db.insert("product_images", {"product_id": pid, "image_path": "images/photos/products/" + sd.PRODUCT_PHOTOS[code], "alt_text": name, "is_primary": 1, "sort_order": 0})

    for i, (title, icon, short, desc) in enumerate(sd.SERVICES):
        db.insert("services", {"title": title, "slug": slugify(title), "icon": icon, "short_description": short, "description": desc, "sort_order": i})
    for i, (name, icon, desc) in enumerate(sd.INDUSTRIES):
        db.insert("industries", {"name": name, "icon": icon, "description": desc, "sort_order": i})
    for i, (n, co, des, msg, rating) in enumerate(sd.TESTIMONIALS):
        db.insert("testimonials", {"customer_name": n, "company": co, "designation": des, "message": msg, "rating": rating, "sort_order": i})
    for i, (title, cat, fname, desc) in enumerate(sd.GALLERY):
        db.insert("gallery", {"title": title, "category": cat, "media_type": "image", "image_path": "images/photos/gallery/" + fname, "description": desc, "sort_order": i})
    for i, (n, d, b) in enumerate(sd.TEAM):
        db.insert("team_members", {"name": n, "designation": d, "bio": b, "sort_order": i})
    for i, (q, ans) in enumerate(sd.FAQS):
        db.insert("faqs", {"question": q, "answer": ans, "sort_order": i})
    for title, body, ago in sd.ANNOUNCEMENTS:
        db.insert("announcements", {"title": title, "body": body, "published_on": date.today() - timedelta(days=ago)})
    for i, (key, label, group, itype, value) in enumerate(sd.SETTINGS):
        db.insert("website_settings", {"setting_key": key, "label": label, "setting_group": group, "input_type": itype, "setting_value": value, "sort_order": i})

    # ---- enquiries (+ one quotation for the demo customer)
    for i, (name, company, email, phone, items, budget, msg, status, ago, linked) in enumerate(sd.ENQUIRIES, 1):
        created = now - timedelta(days=ago)
        eid = db.insert("enquiries", {"enquiry_code": "MBP-ENQ-%s-%04d" % (created.strftime("%Y%m%d"), 1000 + i), "user_id": cust_id if linked else None,
                                      "customer_name": name, "company_name": company, "email": email, "phone": phone, "budget_range": budget,
                                      "message": msg, "status": status, "created_at": created})
        for idx, qty in items:
            db.insert("enquiry_items", {"enquiry_id": eid, "product_id": product_ids[idx], "product_name": sd.PRODUCTS[idx][1], "quantity": qty})
        if status in ("Quotation Sent", "Approved", "Completed"):
            from app.services.quotation_service import create_quotation
            q_items = [{"description": sd.PRODUCTS[idx][1], "quantity": qty, "unit_price": float(sd.PRODUCTS[idx][11] or 250000), "product_id": product_ids[idx]} for idx, qty in items]
            qid = create_quotation(eid, admin_id, q_items, 18, 0, 30, "50% advance, balance before dispatch. Valid for 30 days.", "Sample quotation generated by seed.py")
            db.update("quotations", qid, {"status": "Sent" if status == "Quotation Sent" else "Accepted", "sent_at": created + timedelta(days=2)})
        if status != "New":
            db.insert("enquiry_messages", {"enquiry_id": eid, "admin_id": admin_id, "kind": "note", "body": "Called customer to confirm requirements."})
    for name, email, phone, subject, message, status in sd.CONTACT_MESSAGES:
        db.insert("contact_messages", {"name": name, "email": email, "phone": phone or None, "subject": subject, "message": message, "status": status})
    db.insert("notifications", {"user_id": cust_id, "title": "Welcome to Maa Balvi Packaging", "message": "Your demo account is ready.", "link": None})

    return {"admin_id": admin_id, "customer_id": cust_id}


def main(argv):
    reset = "--reset" in argv
    app = create_app()
    ensure_mysql_database(app)
    with app.app_context():
        if reset:
            db.init_schema()
            drop_all()
        db.init_schema()
        if db.scalar("SELECT COUNT(*) FROM users") > 0:
            print("Database already contains data. Run 'python seed.py --reset' to wipe and re-seed.")
            return 0
        seed_all()
    print("Database initialised and seeded.")
    print("  DEMO admin   : admin@maabalvipackaging.com / Admin@123   (change before deployment!)")
    print("  DEMO customer: customer@example.com / Customer@123       (change before deployment!)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
