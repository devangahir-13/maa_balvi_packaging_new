"""Email helper. Uses SMTP when configured; otherwise appends the message to
instance/outbox.log so nothing is silently lost during development."""
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage

from flask import current_app


def _one_line(text):
    return " ".join((text or "").split())


def send_email(to, subject, body):
    """Returns True if the message was handed to an SMTP server, False if it was only logged."""
    cfg = current_app.config
    to = _one_line(to)
    subject = _one_line(subject)[:200]
    if not to:
        return False
    if not cfg["MAIL_SERVER"]:
        _log_outbox(to, subject, body, "SMTP not configured - message logged only")
        return False
    msg = EmailMessage()
    msg["From"] = cfg["MAIL_FROM"]
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=15) as smtp:
            if cfg["MAIL_USE_TLS"]:
                smtp.starttls()
            if cfg["MAIL_USERNAME"]:
                smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            smtp.send_message(msg)
        return True
    except Exception as exc:  # network / auth problems must not break the user flow
        current_app.logger.warning("Email to %s failed: %s", to, exc)
        _log_outbox(to, subject, body, "SMTP error: %s" % exc)
        return False


def notify_admin(subject, body):
    target = current_app.config["MAIL_ADMIN"]
    if target:
        send_email(target, subject, body)


def _log_outbox(to, subject, body, note):
    path = current_app.config.get("OUTBOX_PATH") or os.path.join(current_app.instance_path, "outbox.log")
    with open(path, "a", encoding="utf8") as fh:
        fh.write("=== %s | %s ===\nTo: %s\nSubject: %s\n\n%s\n\n" % (datetime.now().isoformat(timespec="seconds"), note, to, subject, body))
