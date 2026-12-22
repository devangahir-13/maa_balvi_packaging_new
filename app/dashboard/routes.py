from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, url_for

from ..extensions import db
from ..services.quotation_service import get_quotation, quotation_pdf
from ..utils import get_page, get_settings, login_required, paginate

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.before_request
def only_customers():
    if g.user and g.user["role"] == "admin":
        return redirect(url_for("admin.dashboard"))
    return None


@bp.route("/")
@login_required
def index():
    uid = g.user["id"]
    enquiries = db.all("SELECT * FROM enquiries WHERE user_id=%s ORDER BY created_at DESC, id DESC LIMIT 5", (uid,))
    notes = db.all("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC, id DESC LIMIT 6", (uid,))
    counts = {"enquiries": db.scalar("SELECT COUNT(*) FROM enquiries WHERE user_id=%s", (uid,)),
              "open": db.scalar("SELECT COUNT(*) FROM enquiries WHERE user_id=%s AND status NOT IN ('Completed','Rejected')", (uid,))}
    return render_template("dashboard.html", enquiries=enquiries, notes=notes, counts=counts)


@bp.route("/enquiries")
@login_required
def enquiries():
    total = db.scalar("SELECT COUNT(*) FROM enquiries WHERE user_id=%s", (g.user["id"],))
    pg = paginate(total, get_page(), 10)
    rows = db.all("SELECT * FROM enquiries WHERE user_id=%s ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
                  (g.user["id"], pg["per_page"], pg["offset"]))
    return render_template("dash_enquiries.html", rows=rows, pg=pg)


@bp.route("/enquiries/<int:eid>")
@login_required
def enquiry_detail(eid):
    enq = db.one("SELECT * FROM enquiries WHERE id=%s AND user_id=%s", (eid, g.user["id"]))
    if not enq:
        abort(404)
    items = db.all("SELECT * FROM enquiry_items WHERE enquiry_id=%s", (eid,))
    responses = db.all("SELECT * FROM enquiry_messages WHERE enquiry_id=%s AND kind='response' ORDER BY created_at, id", (eid,))
    quotes = db.all("SELECT * FROM quotations WHERE enquiry_id=%s AND status<>'Draft' ORDER BY id DESC", (eid,))
    service = db.one("SELECT title FROM services WHERE id=%s", (enq["service_id"],)) if enq["service_id"] else None
    return render_template("dash_enquiry.html", enq=enq, items=items, responses=responses, quotes=quotes, service=service)


def _own_quote(qid):
    q = get_quotation(qid)
    if not q or q["user_id"] != g.user["id"] or q["status"] == "Draft":
        abort(404)
    return q


@bp.route("/quotations/<int:qid>")
@login_required
def quotation(qid):
    return render_template("quotation_view.html", q=_own_quote(qid), admin_view=False)


@bp.route("/quotations/<int:qid>/pdf")
@login_required
def quotation_download(qid):
    q = _own_quote(qid)
    return Response(quotation_pdf(q, get_settings()), mimetype="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="%s.pdf"' % q["quotation_number"]})


@bp.route("/notifications/read", methods=["POST"])
@login_required
def mark_read():
    db.execute("UPDATE notifications SET is_read=1 WHERE user_id=%s", (g.user["id"],))
    flash("Notifications marked as read.", "info")
    return redirect(url_for("dashboard.index"))
