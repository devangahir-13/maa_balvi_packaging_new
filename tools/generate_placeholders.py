"""Generate SVG placeholder artwork (logo, hero, product and gallery images).
Replace the generated files in app/static/images/ with real photographs / the real logo at any time.
Run:  python tools/generate_placeholders.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import seed_data as sd  # noqa: E402

IMG = os.path.join(ROOT, "app", "static", "images")
for sub in ("products", "gallery"):
    os.makedirs(os.path.join(IMG, sub), exist_ok=True)


def write(path, content):
    with open(os.path.join(IMG, path), "w", encoding="utf8") as fh:
        fh.write(content)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def machine(hue, variant, label, code):
    c1, c2 = ("#0a1f44", "#1565d8") if hue % 2 == 0 else ("#0d2b5e", "#2a8bf2")
    body = ('<rect x="170" y="150" width="260" height="170" rx="10" fill="#e8f1ff" stroke="#9fb7e0" stroke-width="3"/>'
            '<rect x="190" y="170" width="90" height="60" rx="6" fill="#0a1f44"/><circle cx="395" cy="190" r="14" fill="#1565d8"/>'
            '<polygon points="215,150 385,150 345,95 255,95" fill="#c8d9f5" stroke="#9fb7e0" stroke-width="3"/>'
            '<rect x="120" y="320" width="360" height="22" rx="6" fill="#37507d"/>')
    if variant == 0:
        extra = '<rect x="430" y="235" width="110" height="26" rx="6" fill="#9fb7e0"/><circle cx="545" cy="248" r="14" fill="#37507d"/>'
    else:
        extra = ('<rect x="440" y="120" width="26" height="200" fill="#9fb7e0"/><rect x="440" y="120" width="100" height="22" rx="5" fill="#37507d"/>'
                 '<circle cx="90" cy="300" r="26" fill="#c8d9f5" stroke="#9fb7e0" stroke-width="3"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 400" role="img" aria-label="%s">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>'
            '<rect width="600" height="400" fill="url(#g)"/>'
            '<g opacity=".08" fill="#fff"><circle cx="520" cy="60" r="90"/><circle cx="60" cy="360" r="110"/></g>%s%s'
            '<text x="300" y="378" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="17" fill="#cfe0ff" letter-spacing="2">%s - IMAGE PLACEHOLDER</text></svg>'
            % (esc(label), c1, c2, body, extra, esc(code)))


for i, p in enumerate(sd.PRODUCTS):
    code = p[0].lower()
    write("products/%s.svg" % code, machine(i, 0, p[1], p[0]))
    write("products/%s-detail.svg" % code, machine(i + 1, 1, p[1] + " detail", p[0]))
write("products/placeholder.svg", machine(0, 0, "Machine", "MAA BALVI"))

for i, g in enumerate(sd.GALLERY, 1):
    hue = ["#0a1f44", "#123a7a", "#1565d8", "#0f4c81", "#16325c"][i % 5]
    write("gallery/g%d.svg" % i, (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 420" role="img" aria-label="%s"><rect width="600" height="420" fill="%s"/>'
        '<g fill="#fff" opacity=".12"><rect x="60" y="210" width="480" height="120" rx="8"/><rect x="100" y="120" width="140" height="90"/>'
        '<rect x="300" y="150" width="200" height="60"/></g><text x="300" y="360" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="20" fill="#dbe8ff">%s</text>'
        '<text x="300" y="390" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="#9fb7e0" letter-spacing="2">PHOTO PLACEHOLDER</text></svg>' % (esc(g[0]), hue, esc(g[0]))))

write("logo.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="Maa Balvi Packaging logo">'
      '<rect width="64" height="64" rx="14" fill="#0a1f44"/><path d="M12 46V20l12 14 12-14v26" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
      '<path d="M40 46V20h8a7 7 0 010 14h-8" fill="none" stroke="#4aa3ff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/></svg>')
write("favicon.svg", open(os.path.join(IMG, "logo.svg"), encoding="utf8").read())
write("hero-bg.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 800" preserveAspectRatio="xMidYMid slice"><defs>'
      '<linearGradient id="h" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06142e"/><stop offset=".6" stop-color="#0a2a66"/><stop offset="1" stop-color="#1565d8"/></linearGradient>'
      '<pattern id="p" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0H0V60" fill="none" stroke="#fff" stroke-opacity=".05"/></pattern></defs>'
      '<rect width="1600" height="800" fill="url(#h)"/><rect width="1600" height="800" fill="url(#p)"/>'
      '<g fill="#fff" opacity=".06"><circle cx="1350" cy="180" r="260"/><circle cx="200" cy="700" r="220"/><rect x="900" y="420" width="520" height="260" rx="20"/></g></svg>')
write("factory.svg", machine(2, 1, "Factory", "FACTORY PLACEHOLDER"))
print("placeholders written")
