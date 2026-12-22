"""Application factory for Maa Balvi Packaging."""
import logging
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, g, render_template, session

from config import Config

from . import template_utils
from .extensions import db
from .models.models import get_user
from .security import init_security
from .utils import get_settings


def create_app(config_object=None):
    base_dir = Path(__file__).resolve().parent.parent
    app = Flask(__name__, instance_path=str(base_dir / "instance"))
    app.config.from_object(config_object or Config)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["PRIVATE_UPLOAD_FOLDER"], exist_ok=True)
    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    init_security(app)
    template_utils.register(app)

    from .admin.routes import bp as admin_bp
    from .auth.routes import bp as auth_bp
    from .contact.routes import bp as contact_bp
    from .dashboard.routes import bp as dashboard_bp
    from .enquiries.routes import bp as enquiries_bp
    from .main.routes import bp as main_bp
    from .products.routes import bp as products_bp

    for blueprint in (main_bp, auth_bp, products_bp, enquiries_bp, dashboard_bp, admin_bp, contact_bp):
        app.register_blueprint(blueprint)

    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("user_id")
        if uid:
            try:
                user = get_user(uid)
            except Exception:  # database down: treat as anonymous, the page itself will report the error
                user = None
            if user and user["is_active"]:
                g.user = user
            else:
                session.pop("user_id", None)

    @app.context_processor
    def inject_globals():
        ctx = {"current_user": g.get("user"), "site": {}, "nav_categories": [], "unread_count": 0, "now_year": datetime.now().year}
        try:
            ctx["site"] = get_settings()
            ctx["nav_categories"] = db.all("SELECT name, slug FROM categories WHERE is_active=1 ORDER BY sort_order, name")
            if g.get("user"):
                ctx["unread_count"] = db.scalar("SELECT COUNT(*) FROM notifications WHERE user_id=%s AND is_read=0", (g.user["id"],))
        except Exception:
            app.logger.exception("Could not load site settings")
        return ctx

    register_error_handlers(app)
    return app


def register_error_handlers(app):
    def make(code, title):
        def handler(error):
            description = getattr(error, "description", "") if code in (400, 413) else ""
            return render_template("errors/error.html", code=code, title=title, description=description), code
        return handler

    app.register_error_handler(400, make(400, "Bad Request"))
    app.register_error_handler(403, make(403, "Access Denied"))
    app.register_error_handler(404, make(404, "Page Not Found"))
    app.register_error_handler(413, make(413, "File Too Large"))

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unhandled server error")
        return render_template("errors/error.html", code=500, title="Server Error", description=""), 500
