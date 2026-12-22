from flask import Blueprint, abort, current_app, render_template, request

from ..extensions import db
from ..models.models import PRODUCT_SELECT, get_product
from ..utils import clean, get_page, paginate

bp = Blueprint("products", __name__)

SORTS = {"name": "p.name ASC", "newest": "p.id DESC", "price_asc": "(p.price IS NULL), p.price ASC",
         "price_desc": "(p.price IS NULL), p.price DESC", "featured": "p.is_featured DESC, p.name ASC"}


@bp.route("/products")
def listing():
    q = clean(request.args.get("q"), 80)
    category = clean(request.args.get("category"), 150)
    sort = request.args.get("sort", "featured")
    sort = sort if sort in SORTS else "featured"
    availability = clean(request.args.get("availability"), 30)
    where, params = ["p.is_active=1", "c.is_active=1"], []
    if q:
        like = "%" + q.replace("%", "").replace("_", "") + "%"
        where.append("(p.name LIKE %s OR p.product_code LIKE %s OR p.short_description LIKE %s OR p.description LIKE %s)")
        params += [like] * 4
    if category:
        where.append("c.slug=%s")
        params.append(category)
    if availability in ("In Stock", "Made to Order", "Out of Stock"):
        where.append("p.availability=%s")
        params.append(availability)
    clause = " WHERE " + " AND ".join(where)
    total = db.scalar("SELECT COUNT(*) FROM products p JOIN categories c ON c.id=p.category_id" + clause, params)
    pg = paginate(total, get_page(), current_app.config["ITEMS_PER_PAGE"])
    items = db.all(PRODUCT_SELECT + clause + " ORDER BY " + SORTS[sort] + " LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    categories = db.all("SELECT c.*, (SELECT COUNT(*) FROM products p WHERE p.category_id=c.id AND p.is_active=1) AS product_count "
                        "FROM categories c WHERE c.is_active=1 ORDER BY c.sort_order, c.name")
    return render_template("products.html", items=items, pg=pg, q=q, category=category, sort=sort, availability=availability,
                           categories=categories, active_category=next((c for c in categories if c["slug"] == category), None))


@bp.route("/products/<slug>")
def details(slug):
    product = get_product(slug=slug)
    if not product:
        abort(404)
    images = db.all("SELECT * FROM product_images WHERE product_id=%s ORDER BY is_primary DESC, sort_order, id", (product["id"],))
    specs = db.all("SELECT * FROM product_specifications WHERE product_id=%s ORDER BY sort_order, id", (product["id"],))
    related = db.all(PRODUCT_SELECT + "WHERE p.is_active=1 AND p.category_id=%s AND p.id<>%s ORDER BY p.is_featured DESC, p.id LIMIT 4",
                     (product["category_id"], product["id"]))
    if len(related) < 4:
        more = db.all(PRODUCT_SELECT + "WHERE p.is_active=1 AND p.category_id<>%s AND p.id<>%s ORDER BY p.is_featured DESC, p.id LIMIT %s",
                      (product["category_id"], product["id"], 4 - len(related)))
        related += more
    return render_template("product_details.html", product=product, images=images, specs=specs, related=related)
