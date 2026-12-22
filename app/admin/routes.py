import os
from datetime import date, datetime, timedelta

from flask import (Blueprint, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request,
                   send_from_directory, url_for)

from ..extensions import db
from ..models.models import (AVAILABILITY, ENQUIRY_STATUSES, MESSAGE_STATUSES, PENDING_STATUSES, PRODUCT_SELECT,
                             QUOTATION_STATUSES)
from ..services.email_service import send_email
from ..services.quotation_service import (create_quotation, get_quotation, quotation_pdf, update_quotation)
from ..utils import (UploadError, clean, get_page, get_settings, log_activity, notify, paginate, remove_upload,
                     save_upload, slugify, to_datetime, to_float, to_int, unique_slug, valid_email)
from .crud import CRUD, image_col, parse_form

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
def guard():
    """Every /admin route requires a logged-in administrator."""
    if not g.user:
        flash("Please log in as an administrator.", "warning")
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "admin":
        abort(403)
    return None


def per_page():
    return current_app.config["ADMIN_ITEMS_PER_PAGE"]


def _like(q):
    return "%" + q.replace("%", "").replace("_", "") + "%"


# ------------------------------------------------------------------ dashboard
def last_months(n=6):
    today = date.today()
    out = []
    for i in range(n - 1, -1, -1):
        y, m = today.year, today.month - i
        while m <= 0:
            m += 12
            y -= 1
        out.append((y, m))
    return out


def monthly_counts(table, months):
    start = datetime(months[0][0], months[0][1], 1)
    counts = {m: 0 for m in months}
    for row in db.all("SELECT created_at FROM %s WHERE created_at >= %%s" % table, (start,)):
        dt = to_datetime(row["created_at"])
        if dt and (dt.year, dt.month) in counts:
            counts[(dt.year, dt.month)] += 1
    return [counts[m] for m in months]


@bp.route("/")
def dashboard():
    months = last_months()
    labels = [date(y, m, 1).strftime("%b %Y") for y, m in months]
    stats = {
        "users": db.scalar("SELECT COUNT(*) FROM users u JOIN roles r ON r.id=u.role_id WHERE r.name='customer'"),
        "products": db.scalar("SELECT COUNT(*) FROM products"),
        "enquiries": db.scalar("SELECT COUNT(*) FROM enquiries"),
        "pending": db.scalar("SELECT COUNT(*) FROM enquiries WHERE status IN (%s, %s)", PENDING_STATUSES),
        "completed": db.scalar("SELECT COUNT(*) FROM enquiries WHERE status='Completed'"),
        "messages": db.scalar("SELECT COUNT(*) FROM contact_messages WHERE status='New'"),
        "quoted_value": float(db.scalar("SELECT SUM(total) FROM quotations WHERE status IN ('Sent','Accepted')")),
        "quotations": db.scalar("SELECT COUNT(*) FROM quotations"),
    }
    cat_rows = db.all("SELECT c.name AS name, COUNT(p.id) AS n FROM categories c LEFT JOIN products p ON p.category_id=c.id GROUP BY c.id, c.name ORDER BY c.name")
    status_rows = {r["status"]: r["n"] for r in db.all("SELECT status, COUNT(*) AS n FROM enquiries GROUP BY status")}
    charts = {"months": labels, "enquiries": monthly_counts("enquiries", months),
              "categories": [r["name"] for r in cat_rows], "category_counts": [r["n"] for r in cat_rows],
              "statuses": ENQUIRY_STATUSES, "status_counts": [status_rows.get(s, 0) for s in ENQUIRY_STATUSES]}
    return render_template("admin/dashboard.html", stats=stats, charts=charts,
                           recent_users=db.all("SELECT u.id, u.full_name, u.email, u.created_at FROM users u JOIN roles r ON r.id=u.role_id WHERE r.name='customer' ORDER BY u.created_at DESC, u.id DESC LIMIT 5"),
                           recent_enquiries=db.all("SELECT * FROM enquiries ORDER BY created_at DESC, id DESC LIMIT 5"),
                           recent_messages=db.all("SELECT id, name, subject, status, created_at FROM contact_messages ORDER BY id DESC LIMIT 5"),
                           logs=db.all("SELECT l.*, u.full_name FROM activity_logs l LEFT JOIN users u ON u.id=l.user_id ORDER BY l.id DESC LIMIT 8"))


# ------------------------------------------------------------------- products
def _parse_specs(text):
    specs, errors = [], []
    for ln in (text or "").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ":" not in ln:
            errors.append("Specification line '%s' must look like 'Name: Value'." % ln[:40])
            continue
        name, value = ln.split(":", 1)
        if name.strip() and value.strip():
            specs.append((name.strip()[:120], value.strip()[:255]))
    return specs, errors


def _product_data(form, pid=None):
    f = lambda k, n: clean(form.get(k), n)
    data = {"category_id": to_int(form.get("category_id"), 0), "name": f("name", 160), "product_code": f("product_code", 40).upper(),
            "short_description": f("short_description", 300) or None, "description": f("description", 6000) or None,
            "capacity": f("capacity", 120) or None, "operating_speed": f("operating_speed", 120) or None,
            "power_consumption": f("power_consumption", 120) or None, "dimensions": f("dimensions", 120) or None,
            "weight": f("weight", 60) or None, "material": f("material", 160) or None, "availability": f("availability", 30),
            "is_featured": 1 if form.get("is_featured") else 0, "is_active": 1 if form.get("is_active") else 0}
    errors = []
    price_raw = f("price", 20)
    data["price"] = None
    if price_raw:
        price = to_float(price_raw)
        if price is None or price < 0 or price > 1e9:
            errors.append("Price must be a positive number (leave empty for 'Request quote').")
        else:
            data["price"] = round(price, 2)
    if not db.one("SELECT id FROM categories WHERE id=%s", (data["category_id"],)):
        errors.append("Please choose a category.")
    if len(data["name"]) < 3:
        errors.append("Product name is required (min 3 characters).")
    if len(data["product_code"]) < 3:
        errors.append("Product code is required (min 3 characters).")
    else:
        dup = db.one("SELECT id FROM products WHERE product_code=%s", (data["product_code"],))
        if dup and dup["id"] != pid:
            errors.append("Another product already uses this product code.")
    if data["availability"] not in AVAILABILITY:
        errors.append("Please choose a valid availability status.")
    specs, spec_errors = _parse_specs(form.get("specs"))
    return data, specs, errors + spec_errors


def _store_images(pid, files, name):
    saved = 0
    has_primary = db.scalar("SELECT COUNT(*) FROM product_images WHERE product_id=%s AND is_primary=1", (pid,))
    order = db.scalar("SELECT MAX(sort_order) FROM product_images WHERE product_id=%s", (pid,), default=-1) + 1
    for fs in files:
        if not fs or not fs.filename:
            continue
        rel, _ = save_upload(fs, "products", current_app.config["IMAGE_EXTENSIONS"])
        db.insert("product_images", {"product_id": pid, "image_path": rel, "alt_text": name[:160],
                                     "is_primary": 0 if has_primary else 1, "sort_order": order})
        has_primary, order, saved = 1, order + 1, saved + 1
    return saved


@bp.route("/products")
def products():
    q, cat = clean(request.args.get("q"), 80), to_int(request.args.get("category"), 0)
    where, params = ["1=1"], []
    if q:
        where.append("(p.name LIKE %s OR p.product_code LIKE %s)")
        params += [_like(q)] * 2
    if cat:
        where.append("p.category_id=%s")
        params.append(cat)
    clause = " WHERE " + " AND ".join(where)
    total = db.scalar("SELECT COUNT(*) FROM products p" + clause, params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all(PRODUCT_SELECT + clause + " ORDER BY p.id DESC LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    return render_template("admin/products.html", rows=rows, pg=pg, q=q, cat=cat, categories=db.all("SELECT id, name FROM categories ORDER BY name"))


@bp.route("/products/new", methods=["GET", "POST"])
def product_new():
    return _product_form(None)


@bp.route("/products/<int:pid>/edit", methods=["GET", "POST"])
def product_edit(pid):
    if not db.one("SELECT id FROM products WHERE id=%s", (pid,)):
        abort(404)
    return _product_form(pid)


def _product_form(pid):
    categories = db.all("SELECT id, name FROM categories ORDER BY name")
    product = db.one("SELECT * FROM products WHERE id=%s", (pid,)) if pid else {"is_active": 1, "availability": "In Stock"}
    images = db.all("SELECT * FROM product_images WHERE product_id=%s ORDER BY is_primary DESC, sort_order, id", (pid,)) if pid else []
    specs_text = "\n".join("%s: %s" % (s["spec_name"], s["spec_value"]) for s in
                           db.all("SELECT * FROM product_specifications WHERE product_id=%s ORDER BY sort_order, id", (pid,))) if pid else ""
    if request.method == "POST":
        data, specs, errors = _product_data(request.form, pid)
        product = {**product, **data, "price": request.form.get("price", "")}
        specs_text = request.form.get("specs", "")
        if not errors:
            try:
                with db.transaction():
                    if pid:
                        db.update("products", pid, data)
                    else:
                        pid = db.insert("products", {**data, "slug": unique_slug("products", data["name"])})
                    db.execute("DELETE FROM product_specifications WHERE product_id=%s", (pid,))
                    for i, (n, v) in enumerate(specs):
                        db.insert("product_specifications", {"product_id": pid, "spec_name": n, "spec_value": v, "sort_order": i})
                    _store_images(pid, request.files.getlist("images"), data["name"])
            except UploadError as exc:
                flash(str(exc), "danger")
            except db.integrity_errors:
                flash("Could not save: the product code or name conflicts with another product.", "danger")
            else:
                log_activity("product_save", data["product_code"])
                flash("Product saved.", "success")
                return redirect(url_for("admin.product_edit", pid=pid))
        for e in errors:
            flash(e, "danger")
    return render_template("admin/product_form.html", product=product, categories=categories, images=images,
                           specs_text=specs_text, availability=AVAILABILITY, pid=pid)


@bp.route("/products/<int:pid>/delete", methods=["POST"])
def product_delete(pid):
    imgs = db.all("SELECT image_path FROM product_images WHERE product_id=%s", (pid,))
    row = db.one("SELECT product_code FROM products WHERE id=%s", (pid,))
    if not row:
        abort(404)
    db.delete("products", pid)
    for im in imgs:
        remove_upload(im["image_path"])
    log_activity("product_delete", row["product_code"])
    flash("Product deleted.", "info")
    return redirect(url_for("admin.products"))


@bp.route("/products/<int:pid>/images/<int:img_id>/delete", methods=["POST"])
def product_image_delete(pid, img_id):
    img = db.one("SELECT * FROM product_images WHERE id=%s AND product_id=%s", (img_id, pid))
    if not img:
        abort(404)
    db.delete("product_images", img_id)
    remove_upload(img["image_path"])
    if img["is_primary"]:
        nxt = db.one("SELECT id FROM product_images WHERE product_id=%s ORDER BY sort_order, id LIMIT 1", (pid,))
        if nxt:
            db.update("product_images", nxt["id"], {"is_primary": 1})
    flash("Image removed.", "info")
    return redirect(url_for("admin.product_edit", pid=pid))


@bp.route("/products/<int:pid>/images/<int:img_id>/primary", methods=["POST"])
def product_image_primary(pid, img_id):
    if not db.one("SELECT id FROM product_images WHERE id=%s AND product_id=%s", (img_id, pid)):
        abort(404)
    db.execute("UPDATE product_images SET is_primary=0 WHERE product_id=%s", (pid,))
    db.update("product_images", img_id, {"is_primary": 1})
    flash("Primary image updated.", "success")
    return redirect(url_for("admin.product_edit", pid=pid))


# ------------------------------------------------------------ generic CRUD
def _cfg(entity):
    cfg = CRUD.get(entity)
    if not cfg:
        abort(404)
    return cfg


@bp.route("/manage/<entity>")
def crud_list(entity):
    cfg = _cfg(entity)
    q = clean(request.args.get("q"), 80)
    where, params = "", []
    if q and cfg["search"]:
        where = " WHERE " + " OR ".join("%s LIKE %%s" % c for c in cfg["search"])
        params = [_like(q)] * len(cfg["search"])
    total = db.scalar("SELECT COUNT(*) FROM %s%s" % (cfg["table"], where), params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all("SELECT * FROM %s%s ORDER BY %s LIMIT %%s OFFSET %%s" % (cfg["table"], where, cfg["order"]), params + [pg["per_page"], pg["offset"]])
    return render_template("admin/crud_list.html", cfg=cfg, entity=entity, rows=rows, pg=pg, q=q)


@bp.route("/manage/<entity>/new", methods=["GET", "POST"])
def crud_new(entity):
    return _crud_form(entity, None)


@bp.route("/manage/<entity>/<int:rid>/edit", methods=["GET", "POST"])
def crud_edit(entity, rid):
    return _crud_form(entity, rid)


def _crud_form(entity, rid):
    cfg = _cfg(entity)
    existing = None
    if rid:
        existing = db.one("SELECT * FROM %s WHERE id=%%s" % cfg["table"], (rid,))
        if not existing:
            abort(404)
    values = dict(existing or {f["name"]: f["default"] for f in cfg["fields"] if f["default"] is not None})
    if request.method == "POST":
        data, errors, uploaded = parse_form(cfg, request.form, request.files, existing)
        values = {**values, **{k: v for k, v in data.items()}}
        if errors:
            for e in errors:
                flash(e, "danger")
            for rel in uploaded:
                remove_upload(rel)
        else:
            try:
                if cfg.get("slug_from") and (not existing or existing[cfg["slug_from"]] != data[cfg["slug_from"]]):
                    data["slug"] = unique_slug(cfg["table"], data[cfg["slug_from"]], rid)
                if rid:
                    db.update(cfg["table"], rid, data)
                    for f in cfg["fields"]:
                        col = image_col(cfg, f)
                        if f["type"] == "image" and col in data and existing.get(col):
                            remove_upload(existing[col])
                else:
                    rid = db.insert(cfg["table"], data)
            except db.integrity_errors:
                flash("Could not save: a record with the same unique value (e.g. name) already exists.", "danger")
            else:
                log_activity("%s_save" % entity, str(rid))
                flash("%s saved." % cfg["singular"], "success")
                return redirect(url_for("admin.crud_list", entity=entity))
    return render_template("admin/crud_form.html", cfg=cfg, entity=entity, values=values, rid=rid, image_col=image_col)


@bp.route("/manage/<entity>/<int:rid>/delete", methods=["POST"])
def crud_delete(entity, rid):
    cfg = _cfg(entity)
    row = db.one("SELECT * FROM %s WHERE id=%%s" % cfg["table"], (rid,))
    if not row:
        abort(404)
    try:
        db.delete(cfg["table"], rid)
    except db.integrity_errors:
        flash("This %s is still in use (e.g. products belong to it) and cannot be deleted. Deactivate it instead." % cfg["singular"].lower(), "danger")
        return redirect(url_for("admin.crud_list", entity=entity))
    for f in cfg["fields"]:
        if f["type"] == "image":
            remove_upload(row.get(image_col(cfg, f)))
    log_activity("%s_delete" % entity, str(rid))
    flash("%s deleted." % cfg["singular"], "info")
    return redirect(url_for("admin.crud_list", entity=entity))


# ---------------------------------------------------------------------- users
@bp.route("/users")
def users():
    q, role = clean(request.args.get("q"), 80), request.args.get("role", "")
    where, params = ["1=1"], []
    if q:
        where.append("(u.full_name LIKE %s OR u.email LIKE %s)")
        params += [_like(q)] * 2
    if role in ("admin", "customer"):
        where.append("r.name=%s")
        params.append(role)
    clause = " WHERE " + " AND ".join(where)
    total = db.scalar("SELECT COUNT(*) FROM users u JOIN roles r ON r.id=u.role_id" + clause, params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all("SELECT u.id, u.full_name, u.email, u.phone, u.company, u.is_active, u.last_login, u.created_at, r.name AS role "
                  "FROM users u JOIN roles r ON r.id=u.role_id" + clause + " ORDER BY u.id DESC LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    return render_template("admin/users.html", rows=rows, pg=pg, q=q, role=role)


@bp.route("/users/<int:uid>/toggle", methods=["POST"])
def user_toggle(uid):
    user = db.one("SELECT id, email, is_active FROM users WHERE id=%s", (uid,))
    if not user:
        abort(404)
    if uid == g.user["id"]:
        flash("You cannot deactivate your own account.", "danger")
    else:
        db.update("users", uid, {"is_active": 0 if user["is_active"] else 1})
        log_activity("user_toggle", user["email"])
        flash("User %s." % ("deactivated" if user["is_active"] else "activated"), "success")
    return redirect(request.referrer if (request.referrer or "").startswith(request.host_url) else url_for("admin.users"))


# ------------------------------------------------------------------ enquiries
@bp.route("/enquiries")
def enquiries():
    q, status = clean(request.args.get("q"), 80), request.args.get("status", "")
    where, params = ["1=1"], []
    if q:
        where.append("(e.enquiry_code LIKE %s OR e.customer_name LIKE %s OR e.email LIKE %s OR e.company_name LIKE %s)")
        params += [_like(q)] * 4
    if status in ENQUIRY_STATUSES:
        where.append("e.status=%s")
        params.append(status)
    clause = " WHERE " + " AND ".join(where)
    total = db.scalar("SELECT COUNT(*) FROM enquiries e" + clause, params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all("SELECT e.*, (SELECT COUNT(*) FROM enquiry_items i WHERE i.enquiry_id=e.id) AS item_count FROM enquiries e" + clause +
                  " ORDER BY e.created_at DESC, e.id DESC LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    return render_template("admin/enquiries.html", rows=rows, pg=pg, q=q, status=status, statuses=ENQUIRY_STATUSES)


def _enquiry_or_404(eid):
    enq = db.one("SELECT * FROM enquiries WHERE id=%s", (eid,))
    if not enq:
        abort(404)
    return enq


@bp.route("/enquiries/<int:eid>")
def enquiry_detail(eid):
    enq = _enquiry_or_404(eid)
    return render_template("admin/enquiry_detail.html", enq=enq, statuses=ENQUIRY_STATUSES,
                           items=db.all("SELECT * FROM enquiry_items WHERE enquiry_id=%s", (eid,)),
                           msgs=db.all("SELECT m.*, u.full_name FROM enquiry_messages m LEFT JOIN users u ON u.id=m.admin_id WHERE m.enquiry_id=%s ORDER BY m.id", (eid,)),
                           quotes=db.all("SELECT * FROM quotations WHERE enquiry_id=%s ORDER BY id DESC", (eid,)),
                           service=db.one("SELECT title FROM services WHERE id=%s", (enq["service_id"],)) if enq["service_id"] else None)


@bp.route("/enquiries/<int:eid>/status", methods=["POST"])
def enquiry_status(eid):
    enq = _enquiry_or_404(eid)
    status = request.form.get("status", "")
    if status not in ENQUIRY_STATUSES:
        flash("Invalid status.", "danger")
    elif status != enq["status"]:
        db.update("enquiries", eid, {"status": status})
        notify(enq["user_id"], "Enquiry %s: %s" % (enq["enquiry_code"], status), "The status of your enquiry was updated.",
               url_for("dashboard.enquiry_detail", eid=eid))
        send_email(enq["email"], "Update on your enquiry " + enq["enquiry_code"],
                   "Dear %s,\n\nThe status of your enquiry %s is now: %s.\n\nRegards,\nMaa Balvi Packaging" % (enq["customer_name"], enq["enquiry_code"], status))
        log_activity("enquiry_status", "%s -> %s" % (enq["enquiry_code"], status))
        flash("Status updated to '%s'." % status, "success")
    return redirect(url_for("admin.enquiry_detail", eid=eid))


@bp.route("/enquiries/<int:eid>/note", methods=["POST"])
def enquiry_note(eid):
    _enquiry_or_404(eid)
    body = clean(request.form.get("body"), 3000)
    if len(body) < 2:
        flash("Please write a note.", "danger")
    else:
        db.insert("enquiry_messages", {"enquiry_id": eid, "admin_id": g.user["id"], "kind": "note", "body": body})
        flash("Internal note added.", "success")
    return redirect(url_for("admin.enquiry_detail", eid=eid))


@bp.route("/enquiries/<int:eid>/respond", methods=["POST"])
def enquiry_respond(eid):
    enq = _enquiry_or_404(eid)
    body = clean(request.form.get("body"), 5000)
    if len(body) < 5:
        flash("Please write a response.", "danger")
    else:
        db.insert("enquiry_messages", {"enquiry_id": eid, "admin_id": g.user["id"], "kind": "response", "body": body})
        sent = send_email(enq["email"], "Re: your enquiry " + enq["enquiry_code"], "Dear %s,\n\n%s\n\nRegards,\nMaa Balvi Packaging" % (enq["customer_name"], body))
        notify(enq["user_id"], "New reply on enquiry " + enq["enquiry_code"], body[:200], url_for("dashboard.enquiry_detail", eid=eid))
        flash("Response saved%s." % (" and emailed" if sent else " (email not sent - SMTP is not configured; see instance/outbox.log)"), "success")
    return redirect(url_for("admin.enquiry_detail", eid=eid))


@bp.route("/enquiries/<int:eid>/attachment")
def enquiry_attachment(eid):
    enq = _enquiry_or_404(eid)
    if not enq["attachment_path"]:
        abort(404)
    return send_from_directory(current_app.config["PRIVATE_UPLOAD_FOLDER"], enq["attachment_path"], as_attachment=True,
                               download_name=enq["attachment_name"] or "attachment")


# ----------------------------------------------------------------- quotations
@bp.route("/quotations")
def quotations():
    status = request.args.get("status", "")
    where, params = "", []
    if status in QUOTATION_STATUSES:
        where, params = " WHERE q.status=%s", [status]
    total = db.scalar("SELECT COUNT(*) FROM quotations q" + where, params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all("SELECT q.*, e.enquiry_code, e.customer_name FROM quotations q JOIN enquiries e ON e.id=q.enquiry_id" + where +
                  " ORDER BY q.id DESC LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    return render_template("admin/quotations.html", rows=rows, pg=pg, status=status, statuses=QUOTATION_STATUSES)


def _parse_quote(form):
    items, errors = [], []
    descs, qtys, prices, pids = (form.getlist(k) for k in ("desc", "qty", "price", "pid"))
    for i, desc in enumerate(descs):
        desc = clean(desc, 300)
        if not desc:
            continue
        qty = to_int(qtys[i] if i < len(qtys) else 1, 1, 1, 100000)
        price = to_float(prices[i] if i < len(prices) else 0, None)
        if price is None or price < 0 or price > 1e9:
            errors.append("Line %d: unit price must be a number ≥ 0." % (i + 1))
            continue
        pid = to_int(pids[i] if i < len(pids) else 0, 0)
        items.append({"description": desc, "quantity": qty, "unit_price": round(price, 2), "product_id": pid or None})
    if not items:
        errors.append("Add at least one line item.")
    tax = to_float(form.get("tax_percent"), None)
    if tax is None or not 0 <= tax <= 50:
        errors.append("Tax percentage must be between 0 and 50.")
    discount = to_float(form.get("discount") or 0, None)
    if discount is None or discount < 0:
        errors.append("Discount must be a number ≥ 0.")
    return {"items": items, "tax": tax or 0, "discount": discount or 0, "valid_days": to_int(form.get("valid_days"), 30, 1, 365),
            "terms": clean(form.get("terms"), 3000), "notes": clean(form.get("notes"), 2000)}, errors


DEFAULT_TERMS = ("1. Prices are ex-works unless stated otherwise.\n2. 50% advance with order, balance before dispatch.\n"
                 "3. Delivery within 4-8 weeks from receipt of advance.\n4. Warranty: 12 months against manufacturing defects.\n"
                 "5. This quotation is valid for the period stated above.")


@bp.route("/quotations/new", methods=["GET", "POST"])
def quotation_new():
    eid = to_int(request.values.get("enquiry_id"), 0)
    enq = _enquiry_or_404(eid)
    if request.method == "POST":
        data, errors = _parse_quote(request.form)
        if not errors:
            qid = create_quotation(eid, g.user["id"], data["items"], data["tax"], data["discount"], data["valid_days"], data["terms"], data["notes"])
            log_activity("quotation_create", str(qid))
            flash("Quotation created. Review it and press 'Send to customer' when ready.", "success")
            return redirect(url_for("admin.quotation_view", qid=qid))
        for e in errors:
            flash(e, "danger")
        form_items = [{"description": i["description"], "quantity": i["quantity"], "unit_price": i["unit_price"], "product_id": i["product_id"]} for i in data["items"]]
        return render_template("admin/quotation_form.html", enq=enq, q=None, items=form_items, defaults=data)
    items = []
    for it in db.all("SELECT * FROM enquiry_items WHERE enquiry_id=%s", (eid,)):
        price = db.scalar("SELECT price FROM products WHERE id=%s", (it["product_id"],), default=0) if it["product_id"] else 0
        items.append({"description": it["product_name"], "quantity": it["quantity"], "unit_price": float(price or 0), "product_id": it["product_id"]})
    return render_template("admin/quotation_form.html", enq=enq, q=None, items=items or [{"description": "", "quantity": 1, "unit_price": 0, "product_id": None}],
                           defaults={"tax": 18, "discount": 0, "valid_days": 30, "terms": DEFAULT_TERMS, "notes": ""})


@bp.route("/quotations/<int:qid>/edit", methods=["GET", "POST"])
def quotation_edit(qid):
    q = get_quotation(qid) or abort(404)
    enq = _enquiry_or_404(q["enquiry_id"])
    if request.method == "POST":
        data, errors = _parse_quote(request.form)
        if not errors:
            update_quotation(qid, data["items"], data["tax"], data["discount"], data["valid_days"], data["terms"], data["notes"])
            flash("Quotation updated.", "success")
            return redirect(url_for("admin.quotation_view", qid=qid))
        for e in errors:
            flash(e, "danger")
    valid_days = max(1, (q["valid_until"] - date.today()).days) if q["valid_until"] else 30
    return render_template("admin/quotation_form.html", enq=enq, q=q, items=q["items"],
                           defaults={"tax": float(q["tax_percent"]), "discount": float(q["discount"]), "valid_days": valid_days,
                                     "terms": q["terms"] or "", "notes": q["notes"] or ""})


@bp.route("/quotations/<int:qid>")
def quotation_view(qid):
    q = get_quotation(qid) or abort(404)
    return render_template("quotation_view.html", q=q, admin_view=True, statuses=QUOTATION_STATUSES)


@bp.route("/quotations/<int:qid>/pdf")
def quotation_download(qid):
    q = get_quotation(qid) or abort(404)
    return Response(quotation_pdf(q, get_settings()), mimetype="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="%s.pdf"' % q["quotation_number"]})


@bp.route("/quotations/<int:qid>/send", methods=["POST"])
def quotation_send(qid):
    q = get_quotation(qid) or abort(404)
    db.update("quotations", qid, {"status": "Sent", "sent_at": datetime.now()})
    enq = _enquiry_or_404(q["enquiry_id"])
    if enq["status"] in ("New", "Under Review"):
        db.update("enquiries", enq["id"], {"status": "Quotation Sent"})
    lines_txt = "\n".join("- %s x %d @ Rs. %.2f" % (i["description"], i["quantity"], float(i["unit_price"])) for i in q["items"])
    link = current_app.config["APP_BASE_URL"] + url_for("dashboard.quotation", qid=qid)
    sent = send_email(enq["email"], "Quotation %s from Maa Balvi Packaging" % q["quotation_number"],
                      "Dear %s,\n\nPlease find our quotation %s:\n%s\n\nTotal (incl. tax): Rs. %.2f\n\nLog in to view or download the PDF: %s\n\nRegards,\nMaa Balvi Packaging"
                      % (enq["customer_name"], q["quotation_number"], lines_txt, float(q["total"]), link))
    notify(enq["user_id"], "Quotation %s received" % q["quotation_number"], "Total Rs. %.2f" % float(q["total"]), url_for("dashboard.quotation", qid=qid))
    log_activity("quotation_send", q["quotation_number"])
    flash("Quotation marked as sent%s." % (" and emailed" if sent else " (email not sent - SMTP is not configured; see instance/outbox.log)"), "success")
    return redirect(url_for("admin.quotation_view", qid=qid))


@bp.route("/quotations/<int:qid>/status", methods=["POST"])
def quotation_status(qid):
    get_quotation(qid) or abort(404)
    status = request.form.get("status", "")
    if status in QUOTATION_STATUSES:
        db.update("quotations", qid, {"status": status})
        flash("Quotation status updated.", "success")
    return redirect(url_for("admin.quotation_view", qid=qid))


@bp.route("/quotations/<int:qid>/delete", methods=["POST"])
def quotation_delete(qid):
    get_quotation(qid) or abort(404)
    db.delete("quotations", qid)
    flash("Quotation deleted.", "info")
    return redirect(url_for("admin.quotations"))


# ------------------------------------------------------- content & settings
def _settings_page(group, title, endpoint):
    rows = db.all("SELECT * FROM website_settings WHERE setting_group=%s ORDER BY sort_order, id", (group,))
    if request.method == "POST":
        for r in rows:
            value = clean(request.form.get("s_%d" % r["id"]), 8000 if r["input_type"] == "textarea" else 500)
            db.update("website_settings", r["id"], {"setting_value": value})
        log_activity("settings_update", group)
        flash("%s saved." % title, "success")
        return redirect(url_for(endpoint))
    return render_template("admin/settings_form.html", rows=rows, title=title, endpoint=endpoint)


@bp.route("/content", methods=["GET", "POST"])
def content():
    return _settings_page("content", "Website content", "admin.content")


@bp.route("/settings", methods=["GET", "POST"])
def settings():
    return _settings_page("settings", "Site settings", "admin.settings")


# ------------------------------------------------------------------- messages
@bp.route("/messages")
def messages():
    status = request.args.get("status", "")
    where, params = "", []
    if status in MESSAGE_STATUSES:
        where, params = " WHERE status=%s", [status]
    total = db.scalar("SELECT COUNT(*) FROM contact_messages" + where, params)
    pg = paginate(total, get_page(), per_page())
    rows = db.all("SELECT * FROM contact_messages" + where + " ORDER BY id DESC LIMIT %s OFFSET %s", params + [pg["per_page"], pg["offset"]])
    return render_template("admin/messages.html", rows=rows, pg=pg, status=status, statuses=MESSAGE_STATUSES)


@bp.route("/messages/<int:mid>")
def message_detail(mid):
    msg = db.one("SELECT * FROM contact_messages WHERE id=%s", (mid,)) or abort(404)
    if msg["status"] == "New":
        db.update("contact_messages", mid, {"status": "Read"})
        msg["status"] = "Read"
    return render_template("admin/message_detail.html", msg=msg, statuses=MESSAGE_STATUSES)


@bp.route("/messages/<int:mid>/reply", methods=["POST"])
def message_reply(mid):
    msg = db.one("SELECT * FROM contact_messages WHERE id=%s", (mid,)) or abort(404)
    body = clean(request.form.get("body"), 5000)
    if len(body) < 5:
        flash("Please write a reply.", "danger")
    else:
        sent = send_email(msg["email"], "Re: " + msg["subject"], "Dear %s,\n\n%s\n\nRegards,\nMaa Balvi Packaging" % (msg["name"], body))
        db.update("contact_messages", mid, {"admin_reply": body, "replied_at": datetime.now(), "status": "Replied"})
        flash("Reply saved%s." % (" and emailed" if sent else " (email not sent - SMTP is not configured; see instance/outbox.log)"), "success")
    return redirect(url_for("admin.message_detail", mid=mid))


@bp.route("/messages/<int:mid>/status", methods=["POST"])
def message_status(mid):
    db.one("SELECT id FROM contact_messages WHERE id=%s", (mid,)) or abort(404)
    status = request.form.get("status", "")
    if status in MESSAGE_STATUSES:
        db.update("contact_messages", mid, {"status": status})
        flash("Message marked as %s." % status, "success")
    return redirect(url_for("admin.message_detail", mid=mid))


@bp.route("/messages/<int:mid>/delete", methods=["POST"])
def message_delete(mid):
    db.one("SELECT id FROM contact_messages WHERE id=%s", (mid,)) or abort(404)
    db.delete("contact_messages", mid)
    flash("Message deleted.", "info")
    return redirect(url_for("admin.messages"))
