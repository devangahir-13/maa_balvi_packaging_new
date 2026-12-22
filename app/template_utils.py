"""Jinja filters."""
import re
from datetime import date, datetime

from markupsafe import Markup, escape

from .utils import to_date, to_datetime


def inr(value, decimals=0):
    """Format a number with Indian digit grouping: 1234567.5 -> ₹12,34,568"""
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        number = 0.0
    sign = "-" if number < 0 else ""
    number = abs(number)
    text = ("%.*f" % (decimals, number))
    whole, _, frac = text.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return "%s₹%s%s" % (sign, whole, ("." + frac) if frac else "")


def fmt_date(value, pattern="%d %b %Y"):
    d = to_date(value)
    return d.strftime(pattern) if d else ""


def fmt_datetime(value, pattern="%d %b %Y, %H:%M"):
    d = to_datetime(value)
    return d.strftime(pattern) if d else ""


def nl2br(value):
    return Markup("<br>").join(escape(part) for part in (value or "").splitlines())


def video_embed(url):
    """Return an embeddable URL for YouTube / Vimeo links only (else None)."""
    url = url or ""
    m = re.match(r"^https://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([\w-]{6,15})", url)
    if m:
        return "https://www.youtube.com/embed/" + m.group(1)
    m = re.match(r"^https://(?:www\.)?vimeo\.com/(\d+)", url)
    if m:
        return "https://player.vimeo.com/video/" + m.group(1)
    return None


STATUS_CLASSES = {
    "New": "primary", "Under Review": "warning", "Quotation Sent": "info", "Approved": "success",
    "Rejected": "danger", "Completed": "dark", "Draft": "secondary", "Sent": "info", "Accepted": "success",
    "Expired": "secondary", "Read": "secondary", "Replied": "success", "Archived": "dark",
}


def status_class(value):
    return STATUS_CLASSES.get(value, "secondary")


def register(app):
    app.jinja_env.filters.update(inr=inr, fmt_date=fmt_date, fmt_datetime=fmt_datetime, nl2br=nl2br,
                                 video_embed=video_embed, status_class=status_class)
