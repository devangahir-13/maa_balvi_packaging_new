"""Regenerate docs/ROUTES.md from the live Flask URL map:  python tools/list_routes.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from config import TestConfig  # noqa: E402


class Cfg(TestConfig):
    DB_SQLITE_PATH = os.path.join(ROOT, "instance", "routes.sqlite3")


from app import create_app  # noqa: E402

app = create_app(Cfg)
lines = ["# Route reference", "", "| URL | Methods | Endpoint |", "|---|---|---|"]
for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    if r.endpoint != "static":
        lines.append("| `%s` | %s | `%s` |" % (r.rule, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS"))), r.endpoint))
with open(os.path.join(ROOT, "docs", "ROUTES.md"), "w", encoding="utf8") as fh:
    fh.write("\n".join(lines) + "\n")
print("docs/ROUTES.md written")
