"""Domain constants and reusable data-access helpers (plain SQL, parameterised)."""
from ..extensions import db

ENQUIRY_STATUSES = ["New", "Under Review", "Quotation Sent", "Approved", "Rejected", "Completed"]
PENDING_STATUSES = ["New", "Under Review"]
QUOTATION_STATUSES = ["Draft", "Sent", "Accepted", "Rejected", "Expired"]
MESSAGE_STATUSES = ["New", "Read", "Replied", "Archived"]
AVAILABILITY = ["In Stock", "Made to Order", "Out of Stock"]
BUDGET_RANGES = ["Below ₹5 Lakh", "₹5 – 10 Lakh", "₹10 – 25 Lakh", "₹25 – 50 Lakh", "Above ₹50 Lakh", "Not decided"]
GALLERY_CATEGORIES = [("machine", "Machine Gallery"), ("factory", "Factory Gallery"),
                      ("process", "Manufacturing Process"), ("video", "Product Videos"), ("project", "Project Gallery")]

IMAGE_SUBQUERY = ("(SELECT pi.image_path FROM product_images pi WHERE pi.product_id = p.id "
                  "ORDER BY pi.is_primary DESC, pi.sort_order, pi.id LIMIT 1)")
PRODUCT_SELECT = ("SELECT p.*, c.name AS category_name, c.slug AS category_slug, %s AS image "
                  "FROM products p JOIN categories c ON c.id = p.category_id " % IMAGE_SUBQUERY)


def get_product(slug=None, product_id=None, active_only=True):
    where, params = ("p.slug=%s", slug) if slug is not None else ("p.id=%s", product_id)
    sql = PRODUCT_SELECT + "WHERE " + where
    if active_only:
        sql += " AND p.is_active=1 AND c.is_active=1"
    return db.one(sql, (params,))


def get_role_id(name):
    return db.scalar("SELECT id FROM roles WHERE name=%s", (name,), default=None)


def get_user_by_email(email):
    return db.one("SELECT u.*, r.name AS role FROM users u JOIN roles r ON r.id=u.role_id WHERE u.email=%s",
                  (email.lower(),))


def get_user(user_id):
    return db.one("SELECT u.id, u.full_name, u.email, u.phone, u.company, u.address, u.is_active, u.created_at, "
                  "r.name AS role FROM users u JOIN roles r ON r.id=u.role_id WHERE u.id=%s", (user_id,))
