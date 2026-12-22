from flask import Blueprint, abort, jsonify, render_template, request

from ..extensions import db
from ..models.models import GALLERY_CATEGORIES, PRODUCT_SELECT
from ..utils import clean, get_settings, lines

bp = Blueprint("main", __name__)


DEFAULT_STEPS = ("Enquiry & Requirement|Tell us your product, pack size and target output.|fa-comments\n"
                 "Design & Quotation|We recommend a machine and send a detailed quotation.|fa-drafting-compass\n"
                 "Manufacturing|Fabrication, assembly and wiring in our own workshop.|fa-industry\n"
                 "Trial & Quality Check|Every machine is test-run with your product.|fa-clipboard-check\n"
                 "Delivery & Installation|On-site installation, commissioning and operator training.|fa-truck-fast\n"
                 "After-Sales Support|Spares, maintenance and technical help whenever needed.|fa-headset")


def _pipe_rows(text, size):
    rows = []
    for ln in lines(text):
        parts = [p.strip() for p in ln.split("|")]
        parts += [""] * (size - len(parts))
        rows.append(parts[:size])
    return rows


@bp.route("/")
def home():
    featured = db.all(PRODUCT_SELECT + "WHERE p.is_active=1 AND p.is_featured=1 ORDER BY p.id LIMIT 6")
    services = db.all("SELECT * FROM services WHERE is_active=1 ORDER BY sort_order, id")
    industries = db.all("SELECT * FROM industries WHERE is_active=1 ORDER BY sort_order, id")
    testimonials = db.all("SELECT * FROM testimonials WHERE is_active=1 ORDER BY sort_order, id")
    announcements = db.all("SELECT * FROM announcements WHERE is_active=1 ORDER BY published_on DESC, id DESC LIMIT 3")
    categories = db.all("SELECT c.id, c.name, c.slug, c.icon, c.description, COUNT(p.id) AS product_count FROM categories c "
                        "LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1 WHERE c.is_active = 1 "
                        "GROUP BY c.id, c.name, c.slug, c.icon, c.description ORDER BY c.sort_order, c.name")
    steps = _pipe_rows(get_settings().get("process_steps") or DEFAULT_STEPS, 3)
    clients = []
    for t in testimonials:
        if t["company"] and t["company"] not in clients:
            clients.append(t["company"])
    return render_template("home.html", featured=featured, services=services, industries=industries, testimonials=testimonials,
                           announcements=announcements, categories=categories, steps=steps, clients=clients)


@bp.route("/about")
def about():
    team = db.all("SELECT * FROM team_members WHERE is_active=1 ORDER BY sort_order, id")
    gallery = db.all("SELECT * FROM gallery WHERE is_active=1 AND category='factory' AND media_type='image' ORDER BY sort_order, id LIMIT 4")
    return render_template("about.html", team=team, factory_images=gallery, pipe_rows=_pipe_rows)


@bp.route("/services")
def services():
    return render_template("services.html", services=db.all("SELECT * FROM services WHERE is_active=1 ORDER BY sort_order, id"))


@bp.route("/industries")
def industries():
    return render_template("industries.html", industries=db.all("SELECT * FROM industries WHERE is_active=1 ORDER BY sort_order, id"))


@bp.route("/gallery")
def gallery():
    category = request.args.get("category", "all")
    valid = [c[0] for c in GALLERY_CATEGORIES]
    sql, params = "SELECT * FROM gallery WHERE is_active=1", []
    if category in valid:
        sql += " AND category=%s"
        params.append(category)
    else:
        category = "all"
    items = db.all(sql + " ORDER BY sort_order, id DESC", params)
    return render_template("gallery.html", items=items, category=category, categories=GALLERY_CATEGORIES)


@bp.route("/faq")
def faq():
    return render_template("faq.html", faqs=db.all("SELECT * FROM faqs WHERE is_active=1 ORDER BY sort_order, id"))


@bp.route("/privacy-policy")
def privacy():
    return render_template("privacy.html")


@bp.route("/terms-and-conditions")
def terms():
    return render_template("terms.html")


@bp.route("/search")
def search():
    q = clean(request.args.get("q"), 80)
    products, services = [], []
    if len(q) >= 2:
        like = "%" + q.replace("%", "").replace("_", "") + "%"
        products = db.all(PRODUCT_SELECT + "WHERE p.is_active=1 AND c.is_active=1 AND (p.name LIKE %s OR p.product_code LIKE %s "
                          "OR p.short_description LIKE %s OR p.description LIKE %s OR c.name LIKE %s) ORDER BY p.name LIMIT 24",
                          (like,) * 5)
        services = db.all("SELECT * FROM services WHERE is_active=1 AND (title LIKE %s OR short_description LIKE %s OR description LIKE %s) LIMIT 12",
                          (like,) * 3)
    return render_template("search.html", q=q, products=products, services=services)


@bp.route("/healthz")
def healthz():
    try:
        db.scalar("SELECT 1")
        return jsonify(status="ok", database="connected")
    except Exception:
        return jsonify(status="error", database="unavailable"), 503
