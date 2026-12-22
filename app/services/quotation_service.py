"""Quotation maths, numbering and PDF generation."""
import io
import uuid
from datetime import date, timedelta
from xml.sax.saxutils import escape

from ..extensions import db


def calculate_totals(items, tax_percent, discount):
    """items: list of dicts with quantity & unit_price. Returns dict of rounded totals."""
    subtotal = round(sum(i["quantity"] * i["unit_price"] for i in items), 2)
    discount = min(max(discount, 0), subtotal)
    taxable = subtotal - discount
    tax_amount = round(taxable * tax_percent / 100.0, 2)
    return {"subtotal": subtotal, "discount": round(discount, 2), "tax_amount": tax_amount,
            "total": round(taxable + tax_amount, 2)}


def create_quotation(enquiry_id, admin_id, items, tax_percent, discount, valid_days, terms, notes):
    totals = calculate_totals(items, tax_percent, discount)
    with db.transaction():
        qid = db.insert("quotations", {
            "quotation_number": "TMP-" + uuid.uuid4().hex[:12], "enquiry_id": enquiry_id, "created_by": admin_id,
            "subtotal": totals["subtotal"], "discount": totals["discount"], "tax_percent": tax_percent,
            "tax_amount": totals["tax_amount"], "total": totals["total"],
            "valid_until": date.today() + timedelta(days=valid_days), "terms": terms, "notes": notes,
            "status": "Draft"})
        db.update("quotations", qid, {"quotation_number": "MBP-QT-%d-%04d" % (date.today().year, qid)})
        _save_items(qid, items)
    return qid


def update_quotation(qid, items, tax_percent, discount, valid_days, terms, notes):
    totals = calculate_totals(items, tax_percent, discount)
    with db.transaction():
        db.update("quotations", qid, {
            "subtotal": totals["subtotal"], "discount": totals["discount"], "tax_percent": tax_percent,
            "tax_amount": totals["tax_amount"], "total": totals["total"],
            "valid_until": date.today() + timedelta(days=valid_days), "terms": terms, "notes": notes})
        db.execute("DELETE FROM quotation_items WHERE quotation_id=%s", (qid,))
        _save_items(qid, items)


def _save_items(qid, items):
    for it in items:
        db.insert("quotation_items", {"quotation_id": qid, "product_id": it.get("product_id"),
                                      "description": it["description"][:300], "quantity": it["quantity"],
                                      "unit_price": it["unit_price"],
                                      "line_total": round(it["quantity"] * it["unit_price"], 2)})


def get_quotation(qid):
    q = db.one("SELECT q.*, e.enquiry_code, e.customer_name, e.company_name, e.email, e.phone, e.address, e.user_id "
               "FROM quotations q JOIN enquiries e ON e.id=q.enquiry_id WHERE q.id=%s", (qid,))
    if q:
        q["items"] = db.all("SELECT * FROM quotation_items WHERE quotation_id=%s ORDER BY id", (qid,))
    return q


def _rs(value):
    return "Rs. {:,.2f}".format(float(value or 0))


def quotation_pdf(q, company):
    """Return PDF bytes for a quotation (reportlab; uses 'Rs.' because the base fonts lack the rupee glyph)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Quotation " + q["quotation_number"])
    ss = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=ss["Title"], textColor=colors.HexColor("#0a1f44"), alignment=0, fontSize=20)
    small = ParagraphStyle("s", parent=ss["Normal"], fontSize=9, leading=12)
    P = lambda t, st=small: Paragraph(escape(str(t or "")).replace("\n", "<br/>"), st)
    story = [Paragraph(escape(company.get("company_name", "Maa Balvi Packaging")), h),
             P("%s\n%s | %s" % (company.get("address", ""), company.get("phone", ""), company.get("email", ""))),
             Spacer(1, 8 * mm), Paragraph("QUOTATION " + escape(q["quotation_number"]), ss["Heading2"]),
             P("Date: %s    Valid until: %s    Ref. enquiry: %s" % (
                 q["created_at"].strftime("%d %b %Y") if hasattr(q["created_at"], "strftime") else q["created_at"],
                 q["valid_until"].strftime("%d %b %Y") if hasattr(q["valid_until"], "strftime") else q["valid_until"] or "-",
                 q["enquiry_code"])),
             Spacer(1, 4 * mm),
             P("To: %s\n%s\n%s | %s" % (q["customer_name"], q["company_name"] or "", q["email"], q["phone"])),
             Spacer(1, 6 * mm)]
    rows = [["#", "Description", "Qty", "Unit price", "Amount"]]
    for i, it in enumerate(q["items"], 1):
        rows.append([str(i), P(it["description"]), str(it["quantity"]), _rs(it["unit_price"]), _rs(it["line_total"])])
    rows += [["", "", "", "Subtotal", _rs(q["subtotal"])], ["", "", "", "Discount", "- " + _rs(q["discount"])],
             ["", "", "", "GST/Tax (%s%%)" % q["tax_percent"], _rs(q["tax_amount"])], ["", "", "", "TOTAL", _rs(q["total"])]]
    table = Table(rows, colWidths=[10 * mm, 80 * mm, 14 * mm, 35 * mm, 35 * mm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0a1f44")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, len(q["items"])), 0.4, colors.HexColor("#c8d3e6")),
                               ("FONTNAME", (3, -1), (-1, -1), "Helvetica-Bold"), ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
    story += [table, Spacer(1, 6 * mm)]
    if q.get("terms"):
        story += [Paragraph("Terms &amp; conditions", ss["Heading4"]), P(q["terms"])]
    if q.get("notes"):
        story += [Spacer(1, 3 * mm), Paragraph("Notes", ss["Heading4"]), P(q["notes"])]
    doc.build(story)
    return buf.getvalue()
