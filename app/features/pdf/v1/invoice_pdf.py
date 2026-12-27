# Path: features/pdf/v1/invoice_pdf.py
"""
Purpose:
    Renders an invoice as an A4 PDF with fpdf2 (port of the old Puppeteer pdfGenerator.ts).

What it does:
    - Uses Noto Nastaliq Urdu with HarfBuzz text shaping, so Urdu letters join and
      read right to left; Noto Sans is the fallback for Latin text and digits.
    - Draws a letterhead on every page (logo, company name, address, phone numbers and a
      red line), then the invoice details, the product table and the totals block
      (current, previous, grand total, paid, remaining).
"""
import base64
import binascii
import io
from decimal import Decimal
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

from app.logging_config import logger
from app.models import Company, Invoice

FONTS_DIR = Path(__file__).resolve().parents[3] / "assets" / "fonts"
URDU_FONT = FONTS_DIR / "NotoNastaliqUrdu-Regular.ttf"
LATIN_FONT = FONTS_DIR / "NotoSans-Regular.ttf"
LATIN_BOLD_FONT = FONTS_DIR / "NotoSans-Bold.ttf"

RED = (196, 23, 23)
DARK_GRAY = (70, 70, 70)
PLACEHOLDER_CONTACT = "03xxxxxxxx"  # default in a new company's settings

# Letterhead geometry (mm)
LOGO_BOX_W, LOGO_BOX_H = 32, 24
LOGO_GAP = 6


def first_capital_letter(text: str | None) -> str:
    """Port of firstCapitalLetter() from lib/utils.ts."""
    return " ".join(word[:1].upper() + word[1:] for word in (text or "").split(" "))


def pkr(value: Decimal | float | int | None) -> str:
    """Matches toLocaleString('en-US', {style: 'currency', currency: 'PKR'})."""
    amount = Decimal(value or 0)
    sign = "-" if amount < 0 else ""
    return f"{sign}PKR {abs(amount):,.2f}"


def plain_number(value: Decimal | int | None) -> str:
    if value is None or value == 0:
        return ""
    amount = Decimal(value)
    return f"{amount.normalize():f}" if amount == amount.to_integral() else f"{amount:.2f}"


def has_urdu(text: str) -> bool:
    """True when the text has Arabic-script letters (Urdu), which need the Nastaliq font."""
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f" or "\ufb50" <= ch <= "\ufeff" for ch in text)


def phone_numbers(company: Company | None) -> list[str]:
    contacts = (company.contacts if company else None) or []
    return [c.strip() for c in contacts if c and c.strip() and c.strip() != PLACEHOLDER_CONTACT]


def decode_logo(logo: str | None) -> io.BytesIO | None:
    if not logo:
        return None
    payload = logo.split(",", 1)[1] if logo.startswith("data:") else logo
    try:
        return io.BytesIO(base64.b64decode(payload, validate=False))
    except (binascii.Error, ValueError):
        logger.warning("Company logo is not valid base64; skipping it")
        return None


class InvoicePDF(FPDF):
    def __init__(self, company: Company | None = None) -> None:
        super().__init__(format="A4", unit="mm")
        self.company = company
        # 80% wide centered container, as in the old HTML template.
        self.content_w = self.w * 0.8
        margin = (self.w - self.content_w) / 2
        self.set_margins(margin, 15, margin)
        self.set_auto_page_break(auto=True, margin=15)
        self.add_font("Urdu", fname=str(URDU_FONT))
        self.add_font("Latin", fname=str(LATIN_FONT))
        self.add_font("Latin", style="B", fname=str(LATIN_BOLD_FONT))
        self.set_fallback_fonts(["Latin"], exact_match=False)
        self.set_text_shaping(use_shaping_engine=True)
        self.set_font("Urdu", size=11)

    def header(self) -> None:
        """Letterhead, drawn by fpdf2 at the top of every page."""
        draw_letterhead(self, self.company)


def draw_letterhead(pdf: InvoicePDF, company: Company | None) -> None:
    left, top, width = pdf.l_margin, pdf.t_margin, pdf.content_w

    # Logo on the left, kept in proportion inside its box.
    logo_h = 0.0
    logo = decode_logo(company.logo if company else None)
    if logo is not None:
        try:
            pdf.image(logo, x=left, y=top, w=LOGO_BOX_W, h=LOGO_BOX_H, keep_aspect_ratio=True)
            logo_h = LOGO_BOX_H
        except Exception as exc:  # unsupported image format
            logger.warning(f"Could not draw company logo: {exc}")
    text_x = left + (LOGO_BOX_W + LOGO_GAP if logo_h else 0)
    text_w = left + width - text_x

    # Company details on the right: name, address, phone numbers.
    pdf.set_xy(text_x, top)
    name = first_capital_letter(company.name if company else "")
    pdf.set_text_color(*RED)
    if has_urdu(name):
        pdf.set_font("Urdu", size=20)
        pdf.cell(text_w, 13, name, align="R", new_x="LEFT", new_y="NEXT")
    else:
        pdf.set_font("Latin", "B", 20)
        pdf.cell(text_w, 10, name, align="R", new_x="LEFT", new_y="NEXT")

    pdf.set_text_color(*DARK_GRAY)
    address = (company.address if company else "") or ""
    if address.strip():
        if has_urdu(address):
            pdf.set_font("Urdu", size=10)
            pdf.multi_cell(text_w, 8, address.strip(), align="R", new_x="LEFT", new_y="NEXT")
        else:
            pdf.set_font("Latin", size=10)
            pdf.multi_cell(text_w, 5.5, address.strip(), align="R", new_x="LEFT", new_y="NEXT")

    phones = phone_numbers(company)
    if phones:
        pdf.set_font("Latin", size=10)
        pdf.cell(text_w, 5.5, "" + "   |   ".join(phones), align="R", new_x="LEFT", new_y="NEXT")

    # Gray rule below whichever is taller: logo or text.
    rule_y = max(pdf.get_y(), top + logo_h) + 3
    pdf.set_draw_color(*DARK_GRAY)
    pdf.set_line_width(0.8)
    pdf.line(left, rule_y, left + width, rule_y)

    # Reset for the page body.
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Urdu", size=11)
    pdf.set_xy(left, rule_y + 6)


# The bill reads right to left (Urdu): label on the right, its value to the left
# ("12/27/2026 :تاریخ"). Label, colon and value are drawn as separate pieces at fixed
# positions, so right-to-left text handling can never swap them.
COLON = " : "


def pair_width(pdf: InvoicePDF, label: str, value: str) -> float:
    return sum(pdf.get_string_width(part) for part in (value, COLON, label))


def draw_pair(pdf: InvoicePDF, label: str, value: str, x: float, y: float, h: float) -> None:
    """Draws "value : label" starting at x (the value is leftmost, the label rightmost)."""
    for part in (value, COLON, label):
        width = pdf.get_string_width(part)
        pdf.set_xy(x, y)
        pdf.cell(width, h, part)
        x += width


def build_invoice_pdf(invoice: Invoice, company: Company | None) -> bytes:
    pdf = InvoicePDF(company)
    pdf.set_title(f"{invoice.name}-invoice-{invoice.id}")
    pdf.add_page()  # draws the letterhead
    content_w = pdf.content_w

    # Details row, each field as "value : label": customer (right), date (middle), bill no. (left).
    pdf.set_font("Urdu", size=11)
    col = content_w / 3
    row_h = 12
    left, y = pdf.l_margin, pdf.get_y()
    date = invoice.date
    fields = (
        ("بل نمبر", str(invoice.id), "L"),
        ("تاریخ", f"{date.month}/{date.day}/{date.year}", "C"),
        ("نام", invoice.name or "", "R"),
    )
    for index, (label, value, align) in enumerate(fields):
        col_x = left + index * col
        width = pair_width(pdf, label, value)
        x = {"L": col_x, "C": col_x + (col - width) / 2, "R": col_x + col - width}[align]
        draw_pair(pdf, label, value, x, y, row_h)
    pdf.set_xy(left, y + row_h + 3)

    # Product table (same column order as the HTML template).
    headings = ("رقم", "ریٹ", "تفصیل", "تعداد")
    with pdf.table(
        col_widths=(22, 22, 40, 16),
        text_align="RIGHT",
        line_height=11,
        headings_style=FontFace(emphasis=None),
        borders_layout="ALL",
        padding=2,
    ) as table:
        header = table.row()
        for heading in headings:
            header.cell(heading)
        for product in invoice.products:
            row = table.row()
            row.cell(plain_number(product.total))
            row.cell(plain_number(product.price))
            row.cell(product.item or "")
            row.cell(str(product.quantity) if product.quantity else "")

    # Totals block on the right: labels in one column, colons lined up, amounts right-aligned
    # in one column (so the decimals line up), every row the same height.
    pdf.ln(6)
    remaining = (invoice.grand_total or 0) - (invoice.paid_amount or 0)
    totals = (
        ("موجودہ رقم", invoice.current_total),
        ("سابقہ رقم", invoice.previous_amount),
        ("کل رقم", invoice.grand_total),
        ("وصول", invoice.paid_amount),
        ("بقایا", remaining),
    )
    amounts = [pkr(value) for _, value in totals]
    label_w = max(pdf.get_string_width(label) for label, _ in totals) + 1
    colon_w = pdf.get_string_width(COLON)
    amount_w = max(pdf.get_string_width(amount) for amount in amounts) + 1
    right = pdf.l_margin + content_w
    label_x = right - label_w
    colon_x = label_x - colon_w
    amount_x = colon_x - amount_w
    row_h = 10
    # Keep the block together: move all of it to the next page if it doesn't fit.
    if pdf.will_page_break(row_h * len(totals)):
        pdf.add_page()
    for (label, _), amount in zip(totals, amounts):
        y = pdf.get_y()
        pdf.set_xy(amount_x, y)
        pdf.cell(amount_w, row_h, amount, align="R")
        pdf.set_xy(colon_x, y)
        pdf.cell(colon_w, row_h, COLON, align="C")
        pdf.set_xy(label_x, y)
        pdf.cell(label_w, row_h, label, align="R")
        pdf.set_xy(pdf.l_margin, y + row_h)

    return bytes(pdf.output())
