import os
import secrets
from datetime import datetime

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from ..extensions import db
from ..models.models import BUDGET_RANGES, get_product
from ..services.email_service import notify_admin, send_email
from ..utils import UploadError, clean, log_activity, notify, save_upload, to_int, valid_email, valid_phone

bp = Blueprint("enquiries", __name__)


@bp.route("/enquiry/new", methods=["GET", "POST"])
def new_enquiry():
    service = None
    sid = to_int(request.values.get("service"), 0)
    if sid:
        service = db.one("SELECT id, title FROM services WHERE id=%s AND is_active=1", (sid,))
    all_products = db.all("SELECT id, name, product_code FROM products WHERE is_active=1 ORDER BY name")
    preselect = to_int(request.args.get("product"), 0)
    form = {}
    if g.user and request.method == "GET":
        form = {"customer_name": g.user["full_name"], "email": g.user["email"], "phone": g.user["phone"] or "",
                "company_name": g.user["company"] or "", "address": g.user["address"] or ""}

    if request.method == "POST":
        form = {"customer_name": clean(request.form.get("customer_name"), 120), "company_name": clean(request.form.get("company_name"), 150),
                "email": clean(request.form.get("email"), 190).lower(), "phone": clean(request.form.get("phone"), 25),
                "address": clean(request.form.get("address"), 300), "budget_range": clean(request.form.get("budget_range"), 60),
                "message": clean(request.form.get("message"), 4000)}
        errors = []
        if len(form["customer_name"]) < 2:
            errors.append("Please enter your name.")
        if not valid_email(form["email"]):
            errors.append("Please enter a valid email address.")
        if not valid_phone(form["phone"]):
            errors.append("Please enter a valid mobile number (digits, +, - and spaces).")
        if len(form["message"]) < 10:
            errors.append("Please describe your requirement (at least 10 characters).")
        if form["budget_range"] and form["budget_range"] not in BUDGET_RANGES:
            errors.append("Please choose a valid budget range.")

        items = []
        machine = to_int(request.form.get("extra_product"), 0)
        if machine:
            product = get_product(product_id=machine)
            if product:
                items.append((product["id"], product["name"], to_int(request.form.get("extra_qty"), 1, 1, 10000)))
            else:
                errors.append("The selected machine is not available.")

        attachment = (None, None)
        if not errors:
            try:
                attachment = save_upload(request.files.get("attachment"), "enquiries", current_app.config["ATTACHMENT_EXTENSIONS"], private=True)
            except UploadError as exc:
                errors.append(str(exc))
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            code = None
            with db.transaction():
                for _ in range(10):
                    candidate = "MBP-ENQ-%s-%s" % (datetime.now().strftime("%Y%m%d"), secrets.token_hex(2).upper())
                    if not db.one("SELECT id FROM enquiries WHERE enquiry_code=%s", (candidate,)):
                        code = candidate
                        break
                eid = db.insert("enquiries", {**form, "enquiry_code": code, "user_id": g.user["id"] if g.user else None,
                                              "service_id": service["id"] if service else None, "budget_range": form["budget_range"] or None,
                                              "company_name": form["company_name"] or None, "address": form["address"] or None,
                                              "attachment_path": attachment[0], "attachment_name": attachment[1], "status": "New"})
                for pid, name, qty in items:
                    db.insert("enquiry_items", {"enquiry_id": eid, "product_id": pid, "product_name": name, "quantity": qty})
            session["last_enquiry"] = code
            summary = "\n".join("- %s x %d" % (n, q) for _, n, q in items) or ("Service: " + service["title"] if service else "General enquiry")
            send_email(form["email"], "We received your enquiry " + code,
                       "Dear %s,\n\nThank you for contacting Maa Balvi Packaging. Your enquiry ID is %s.\n\n%s\n\n"
                       "Our team will respond shortly." % (form["customer_name"], code, summary))
            notify_admin("New enquiry " + code, "%s <%s>\n%s\n\n%s" % (form["customer_name"], form["email"], summary, form["message"]))
            if g.user:
                notify(g.user["id"], "Enquiry %s received" % code, "We will review it shortly.", url_for("dashboard.enquiry_detail", eid=eid))
            log_activity("enquiry_create", code)
            return redirect(url_for("enquiries.success", code=code))

    return render_template("enquiry_form.html", form=form, service=service, all_products=all_products,
                           preselect=preselect, budget_ranges=BUDGET_RANGES)


@bp.route("/enquiry/success/<code>")
def success(code):
    if session.get("last_enquiry") != code:
        return redirect(url_for("enquiries.new_enquiry"))
    return render_template("enquiry_success.html", code=code)
