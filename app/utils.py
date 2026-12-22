"""Shared helpers: validation, decorators, uploads, pagination, notifications."""
import math
import os
import re
import uuid
from datetime import date, datetime
from functools import wraps
from urllib.parse import urlparse

from flask import abort, current_app, flash, g, redirect, request, url_for

from .extensions import db

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{8,20}$")


# ---------------------------------------------------------------- validation
def clean(value, max_len=None):
    """Trim, strip control characters and optionally truncate user input."""
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", (value or "").strip())
    return value[:max_len] if max_len else value


def valid_email(value):
    return bool(value) and len(value) <= 190 and bool(EMAIL_RE.match(value))


def valid_phone(value):
    return bool(PHONE_RE.match(value or "")) and sum(ch.isdigit() for ch in value) >= 8


def password_errors(password):
    errors = []
    if len(password or "") < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password or ""):
        errors.append("Password must contain an uppercase letter.")
    if not re.search(r"[a-z]", password or ""):
        errors.append("Password must contain a lowercase letter.")
    if not re.search(r"\d", password or ""):
        errors.append("Password must contain a digit.")
    if len(password or "") > 128:
        errors.append("Password is too long.")
    return errors


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return text or "item"


def unique_slug(table, base, exclude_id=None):
    slug, n = slugify(base), 1
    while True:
        row = db.one("SELECT id FROM %s WHERE slug=%%s" % table, (slug,))
        if not row or (exclude_id and row["id"] == exclude_id):
            return slug
        n += 1
        slug = "%s-%d" % (slugify(base), n)


def to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def to_datetime(value):
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def to_int(value, default=0, minimum=None, maximum=None):
    try:
        number = int(str(value).strip())
    except (ValueError, TypeError):
        return default
    if minimum is not None:
        number = max(minimum, number)
    if maximum is not None:
        number = min(maximum, number)
    return number


def to_float(value, default=None):
    try:
        return float(str(value).replace(",", "").strip())
    except (ValueError, TypeError):
        return default


def safe_next(target):
    """Only allow same-site relative redirects (prevents open redirects)."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None
    return target


def lines(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


# --------------------------------------------------------------- decorators
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Please log in to continue.", "warning")
            nxt = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.login", next=nxt))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


# ------------------------------------------------------------------ uploads
MAGIC = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": (b"RIFF",),
    "pdf": (b"%PDF",),
    "docx": (b"PK\x03\x04",),
    "xlsx": (b"PK\x03\x04",),
}


class UploadError(ValueError):
    pass


def save_upload(file_storage, subdir, allowed, private=False):
    """Validate (extension, size handled by Flask, magic bytes) and store a file.
    Returns (relative_path, original_name). Raises UploadError on invalid files."""
    if not file_storage or not file_storage.filename:
        return None, None
    original = os.path.basename(file_storage.filename)
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in allowed:
        raise UploadError("File type .%s is not allowed. Allowed: %s." % (ext or "?", ", ".join(sorted(allowed))))
    head = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    signatures = MAGIC.get(ext)
    if signatures and not any(head.startswith(sig) for sig in signatures):
        raise UploadError("The file content does not match its extension.")
    if ext == "webp" and head[8:12] != b"WEBP":
        raise UploadError("The file content does not match its extension.")
    name = "%s.%s" % (uuid.uuid4().hex, ext)
    if private:
        folder = os.path.join(current_app.config["PRIVATE_UPLOAD_FOLDER"], subdir)
        rel = "%s/%s" % (subdir, name)
    else:
        folder = os.path.join(current_app.static_folder, "uploads", subdir)
        rel = "uploads/%s/%s" % (subdir, name)
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, name))
    return rel, original[:190]


def remove_upload(rel_path):
    """Delete a previously uploaded public file (never touches bundled placeholders)."""
    if rel_path and rel_path.startswith("uploads/") and ".." not in rel_path:
        try:
            os.remove(os.path.join(current_app.static_folder, rel_path))
        except OSError:
            pass


# --------------------------------------------------------------- pagination
def get_page():
    return to_int(request.args.get("page"), 1, minimum=1)


def paginate(total, page, per_page):
    pages = max(1, math.ceil(total / per_page))
    page = min(max(page, 1), pages)
    return {"page": page, "pages": pages, "per_page": per_page, "total": total,
            "offset": (page - 1) * per_page, "has_prev": page > 1, "has_next": page < pages}


# ------------------------------------------------------- logging / notifications
def log_activity(action, details=""):
    try:
        db.insert("activity_logs", {"user_id": g.user["id"] if getattr(g, "user", None) else None,
                                    "action": action[:80], "details": details[:400],
                                    "ip_address": (request.remote_addr or "")[:45] if request else None})
    except Exception:  # logging must never break a request
        current_app.logger.exception("activity log failed")


def notify(user_id, title, message="", link=None):
    if user_id:
        db.insert("notifications", {"user_id": user_id, "title": title[:160], "message": message[:400], "link": link})


def get_settings():
    rows = db.all("SELECT setting_key, setting_value FROM website_settings")
    return {r["setting_key"]: (r["setting_value"] or "") for r in rows}
