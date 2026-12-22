import hashlib
import secrets
import time
from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models.models import get_role_id, get_user_by_email
from ..services.email_service import send_email
from ..utils import clean, log_activity, login_required, password_errors, safe_next, to_datetime, valid_email
from .forms import validate_profile, validate_registration

bp = Blueprint("auth", __name__, url_prefix="/auth")

_FAILED = {}  # (ip, email) -> [timestamps]  (simple in-memory brute-force throttle)
MAX_ATTEMPTS, WINDOW = 5, 600


def _throttled(key):
    now = time.time()
    _FAILED[key] = [t for t in _FAILED.get(key, []) if now - t < WINDOW]
    return len(_FAILED[key]) >= MAX_ATTEMPTS


def _after_login_url():
    nxt = safe_next(request.args.get("next") or request.form.get("next"))
    if nxt:
        return nxt
    return url_for("admin.dashboard") if g.user and g.user["role"] == "admin" else url_for("dashboard.index")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard.index"))
    form_data = {}
    if request.method == "POST":
        form_data, password, errors = validate_registration(request.form)
        if not errors:
            try:
                uid = db.insert("users", {"role_id": get_role_id("customer"), "full_name": form_data["full_name"],
                                          "email": form_data["email"], "phone": form_data["phone"] or None,
                                          "company": form_data["company"] or None,
                                          "password_hash": generate_password_hash(password)})
            except db.integrity_errors:
                errors.append("An account with this email already exists.")
            else:
                session.clear()
                session["user_id"] = uid
                session.permanent = True
                g.user = {"id": uid, "role": "customer"}
                log_activity("register", form_data["email"])
                flash("Welcome! Your account has been created.", "success")
                return redirect(url_for("dashboard.index"))
        for e in errors:
            flash(e, "danger")
    return render_template("register.html", form=form_data)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(_after_login_url())
    if request.method == "POST":
        email = clean(request.form.get("email"), 190).lower()
        password = request.form.get("password", "")
        key = (request.remote_addr, email)
        if _throttled(key):
            flash("Too many failed attempts. Please wait a few minutes and try again.", "danger")
            return render_template("login.html", email=email), 429
        user = get_user_by_email(email) if valid_email(email) else None
        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            _FAILED.pop(key, None)
            session.clear()  # prevents session fixation
            session["user_id"] = user["id"]
            session.permanent = True
            db.update("users", user["id"], {"last_login": datetime.now()})
            g.user = {"id": user["id"], "role": user["role"]}
            log_activity("login", email)
            flash("Welcome back, %s!" % user["full_name"].split()[0], "success")
            return redirect(_after_login_url())
        _FAILED.setdefault(key, []).append(time.time())
        if user and not user["is_active"]:
            flash("This account has been deactivated. Please contact support.", "danger")
        else:
            flash("Invalid email or password.", "danger")
        return render_template("login.html", email=email), 401
    return render_template("login.html", email="")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = clean(request.form.get("email"), 190).lower()
        user = get_user_by_email(email) if valid_email(email) else None
        if user and user["is_active"]:
            token = secrets.token_urlsafe(32)
            db.insert("password_resets", {"user_id": user["id"], "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                                          "expires_at": datetime.now() + timedelta(hours=1)})
            link = "%s%s" % (current_app.config["APP_BASE_URL"], url_for("auth.reset_password", token=token))
            send_email(user["email"], "Reset your Maa Balvi Packaging password",
                       "Hello %s,\n\nUse the link below to choose a new password (valid for 1 hour):\n%s\n\n"
                       "If you did not request this, you can ignore this email." % (user["full_name"], link))
        # identical response whether or not the account exists (prevents account enumeration)
        flash("If that email is registered, a password reset link has been sent.", "info")
        return redirect(url_for("auth.login"))
    return render_template("forgot_password.html")


def _valid_reset(token):
    row = db.one("SELECT * FROM password_resets WHERE token_hash=%s AND used_at IS NULL",
                 (hashlib.sha256(token.encode()).hexdigest(),))
    if row and to_datetime(row["expires_at"]) and to_datetime(row["expires_at"]) > datetime.now():
        return row
    return None


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    row = _valid_reset(token)
    if not row:
        flash("This password reset link is invalid or has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password, confirm = request.form.get("password", ""), request.form.get("confirm_password", "")
        errors = password_errors(password) + (["Passwords do not match."] if password != confirm else [])
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            db.update("users", row["user_id"], {"password_hash": generate_password_hash(password)})
            db.update("password_resets", row["id"], {"used_at": datetime.now()})
            flash("Your password has been reset. You can now log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("reset_password.html", token=token)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        data, errors = validate_profile(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            db.update("users", g.user["id"], {k: (v or None) for k, v in data.items()} | {"full_name": data["full_name"]})
            flash("Profile updated.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("profile.html", layout=_layout())


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current, new, confirm = (request.form.get(k, "") for k in ("current_password", "new_password", "confirm_password"))
        row = db.one("SELECT password_hash FROM users WHERE id=%s", (g.user["id"],))
        errors = []
        if not check_password_hash(row["password_hash"], current):
            errors.append("Your current password is incorrect.")
        errors += password_errors(new)
        if new != confirm:
            errors.append("New passwords do not match.")
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            db.update("users", g.user["id"], {"password_hash": generate_password_hash(new)})
            log_activity("password_change")
            flash("Password changed successfully.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("change_password.html", layout=_layout())


def _layout():
    return "admin/base.html" if g.user["role"] == "admin" else "dashboard_base.html"
