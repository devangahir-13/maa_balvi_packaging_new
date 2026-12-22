"""Configuration-driven CRUD for simple admin-managed content tables."""
from flask import current_app

from ..utils import UploadError, clean, remove_upload, save_upload, to_date, to_int


def F(name, label, type="text", required=False, max_len=255, options=None, default=None, hint=None):
    return {"name": name, "label": label, "type": type, "required": required, "max_len": max_len,
            "options": options, "default": default, "hint": hint}


ACTIVE = F("is_active", "Active (visible on website)", "checkbox", default=1)
ORDER = F("sort_order", "Sort order", "number", default=0, hint="Lower numbers appear first")


def _gallery_validate(data, existing):
    errors = []
    if data["media_type"] == "image" and not (data.get("image_path") or (existing and existing.get("image_path"))):
        errors.append("Please upload an image for an image item.")
    if data["media_type"] == "video" and not data.get("video_url"):
        errors.append("Please provide a video URL (https://...) for a video item.")
    return errors


CRUD = {
    "categories": {"table": "categories", "singular": "Category", "plural": "Categories", "icon": "fa-layer-group",
                   "slug_from": "name", "order": "sort_order, name", "search": ["name"], "image_dir": "categories",
                   "fields": [F("name", "Category name", required=True, max_len=120), F("description", "Description", "textarea", max_len=2000),
                              F("icon", "Font Awesome icon class", max_len=60, hint="e.g. fa-boxes-packing"), F("image", "Image", "image"), ORDER, ACTIVE],
                   "columns": [("name", "Name"), ("slug", "Slug"), ("sort_order", "Order"), ("is_active", "Active")]},
    "services": {"table": "services", "singular": "Service", "plural": "Services", "icon": "fa-screwdriver-wrench",
                 "slug_from": "title", "order": "sort_order, id", "search": ["title"],
                 "fields": [F("title", "Title", required=True, max_len=150), F("icon", "Font Awesome icon class", max_len=60),
                            F("short_description", "Short description", max_len=300), F("description", "Full description", "textarea", max_len=4000), ORDER, ACTIVE],
                 "columns": [("title", "Title"), ("sort_order", "Order"), ("is_active", "Active")]},
    "gallery": {"table": "gallery", "singular": "Gallery item", "plural": "Gallery", "icon": "fa-images", "order": "id DESC",
                "search": ["title"], "image_dir": "gallery", "validate": _gallery_validate,
                "fields": [F("title", "Title", required=True, max_len=150),
                           F("category", "Category", "select", required=True, options=[("machine", "Machine Gallery"), ("factory", "Factory Gallery"), ("process", "Manufacturing Process"), ("video", "Product Videos"), ("project", "Project Gallery")]),
                           F("media_type", "Media type", "select", required=True, options=[("image", "Image"), ("video", "Video link")]),
                           F("image", "Image file", "image", hint="PNG, JPG, WEBP or GIF"), F("video_url", "Video URL", "url", hint="YouTube / Vimeo link starting with https://"),
                           F("description", "Description", max_len=300), ORDER, ACTIVE],
                "columns": [("title", "Title"), ("category", "Category"), ("media_type", "Type"), ("is_active", "Active")]},
    "testimonials": {"table": "testimonials", "singular": "Testimonial", "plural": "Testimonials", "icon": "fa-comments", "order": "sort_order, id",
                     "search": ["customer_name", "company"],
                     "fields": [F("customer_name", "Customer name", required=True, max_len=120), F("company", "Company", max_len=150),
                                F("designation", "Designation", max_len=100), F("message", "Testimonial", "textarea", required=True, max_len=1500),
                                F("rating", "Rating", "select", required=True, options=[("5", "5 stars"), ("4", "4 stars"), ("3", "3 stars")], default="5"), ORDER, ACTIVE],
                     "columns": [("customer_name", "Customer"), ("company", "Company"), ("rating", "Rating"), ("is_active", "Active")]},
    "team": {"table": "team_members", "singular": "Team member", "plural": "Team", "icon": "fa-people-group", "order": "sort_order, id",
             "search": ["name"], "image_dir": "team",
             "fields": [F("name", "Name", required=True, max_len=120), F("designation", "Designation", max_len=120), F("bio", "Short bio", "textarea", max_len=300),
                        F("image_path", "Photo", "image"), ORDER, ACTIVE],
             "columns": [("name", "Name"), ("designation", "Designation"), ("is_active", "Active")]},
    "industries": {"table": "industries", "singular": "Industry", "plural": "Industries", "icon": "fa-industry", "order": "sort_order, id",
                   "search": ["name"],
                   "fields": [F("name", "Industry name", required=True, max_len=120), F("icon", "Font Awesome icon class", max_len=60),
                              F("description", "Description", "textarea", max_len=400), ORDER, ACTIVE],
                   "columns": [("name", "Name"), ("sort_order", "Order"), ("is_active", "Active")]},
    "faqs": {"table": "faqs", "singular": "FAQ", "plural": "FAQs", "icon": "fa-circle-question", "order": "sort_order, id", "search": ["question"],
             "fields": [F("question", "Question", required=True, max_len=300), F("answer", "Answer", "textarea", required=True, max_len=3000), ORDER, ACTIVE],
             "columns": [("question", "Question"), ("sort_order", "Order"), ("is_active", "Active")]},
    "announcements": {"table": "announcements", "singular": "Announcement", "plural": "Announcements", "icon": "fa-bullhorn", "order": "published_on DESC, id DESC",
                      "search": ["title"],
                      "fields": [F("title", "Title", required=True, max_len=200), F("body", "Details", "textarea", max_len=500),
                                 F("published_on", "Publish date", "date", required=True), ACTIVE],
                      "columns": [("title", "Title"), ("published_on", "Date"), ("is_active", "Active")]},
}


def image_col(cfg, field):
    """Database column that stores the uploaded path for an image field."""
    return "image_path" if cfg["table"] in ("gallery", "team_members") else field["name"]


def parse_form(cfg, form, files, existing=None):
    """Validate + coerce a CRUD form. Returns (data, errors, uploaded_paths)."""
    data, errors = {}, []
    for f in cfg["fields"]:
        name, kind = f["name"], f["type"]
        raw = form.get(name)
        if kind == "checkbox":
            data[name] = 1 if raw else 0
        elif kind == "number":
            data[name] = to_int(raw, f["default"] or 0, 0, 100000)
        elif kind == "select":
            allowed = [o[0] if isinstance(o, (tuple, list)) else o for o in f["options"]]
            value = clean(raw, 40)
            if value not in allowed:
                errors.append("Please choose a valid %s." % f["label"].lower())
            data[name] = value
        elif kind == "date":
            d = to_date(raw)
            if not d and f["required"]:
                errors.append("%s is required." % f["label"])
            data[name] = d
        elif kind == "image":
            continue
        else:
            value = clean(raw, f["max_len"])
            if kind == "url" and value and not value.startswith("https://"):
                errors.append("%s must start with https://" % f["label"])
                value = ""
            if f["required"] and not value:
                errors.append("%s is required." % f["label"])
            data[name] = value or None if not f["required"] else value
    uploaded = []
    for f in cfg["fields"]:
        if f["type"] != "image":
            continue
        try:
            rel, _ = save_upload(files.get(f["name"]), cfg.get("image_dir", cfg["table"]), current_app.config["IMAGE_EXTENSIONS"])
        except UploadError as exc:
            errors.append(str(exc))
            continue
        col = image_col(cfg, f)
        if rel:
            data[col] = rel
            uploaded.append(rel)
        elif f["required"] and not (existing and existing.get(col)):
            errors.append("%s is required." % f["label"])
    if "rating" in data:
        data["rating"] = to_int(data["rating"], 5, 1, 5)
    if "validate" in cfg:
        errors += cfg["validate"](data, existing)
    return data, errors, uploaded
