from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..extensions import db
from ..services.email_service import notify_admin
from ..utils import clean, valid_email, valid_phone

bp = Blueprint("contact", __name__)


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = {}
    if request.method == "POST":
        form = {"name": clean(request.form.get("name"), 120), "email": clean(request.form.get("email"), 190).lower(),
                "phone": clean(request.form.get("phone"), 25), "subject": clean(request.form.get("subject"), 200),
                "message": clean(request.form.get("message"), 3000)}
        errors = []
        if len(form["name"]) < 2:
            errors.append("Please enter your name.")
        if not valid_email(form["email"]):
            errors.append("Please enter a valid email address.")
        if form["phone"] and not valid_phone(form["phone"]):
            errors.append("Please enter a valid phone number.")
        if len(form["subject"]) < 3:
            errors.append("Please enter a subject.")
        if len(form["message"]) < 10:
            errors.append("Your message must be at least 10 characters.")
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            db.insert("contact_messages", {**form, "phone": form["phone"] or None})
            notify_admin("New contact message: " + form["subject"], "From: %(name)s <%(email)s>\n\n%(message)s" % form)
            flash("Thank you! Your message has been sent. We will get back to you shortly.", "success")
            return redirect(url_for("contact.contact"))
    return render_template("contact.html", form=form)
