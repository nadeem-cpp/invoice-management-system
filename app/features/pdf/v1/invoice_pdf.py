# Path: features/pdf/v1/invoice_pdf.py
"""
Purpose:
    Renders an invoice as an A4 PDF with fpdf2 (port of the old Puppeteer pdfGenerator.ts).

What it does:
    - Uses Noto Nastaliq Urdu with HarfBuzz text shaping, so Urdu letters join and
      read right to left; Noto Sans is the fallback for Latin text and digits.
    - Draws the header (logo, company name, contacts), invoice details, the product
      table and the totals block (current, previous, grand total, paid, remaining).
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
GRAY = (128, 128, 128)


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
    def __init__(self) -> None:
        super().__init__(format="A4", unit="mm")
        self.set_auto_page_break(auto=True, margin=15)
        self.add_font("Urdu", fname=str(URDU_FONT))
        self.add_font("Latin", fname=str(LATIN_FONT))
        self.add_font("Latin", style="B", fname=str(LATIN_BOLD_FONT))
        self.set_fallback_fonts(["Latin"], exact_match=False)
        self.set_text_shaping(use_shaping_engine=True)
        self.set_font("Urdu", size=11)


def build_invoice_pdf(invoice: Invoice, company: Company | None) -> bytes:
    pdf = InvoicePDF()
    pdf.set_title(f"{invoice.name}-invoice-{invoice.id}")
    pdf.add_page()

    # 80% wide centered container, as in the old HTML template.
    page_w = pdf.w
    content_w = page_w * 0.8
    left = (page_w - content_w) / 2
    pdf.set_margins(left, 15, left)
    pdf.set_x(left)
    top = pdf.get_y()

    # Header: logo on the left, company name and contacts on the right.
    logo = decode_logo(company.logo if company else None)
    logo_h = 0.0
    if logo is not None:
        try:
            pdf.image(logo, x=left, y=top, w=26, h=26)
            logo_h = 26
        except Exception as exc:  # unsupported image format
            logger.warning(f"Could not draw company logo: {exc}")

    pdf.set_xy(left, top)
    pdf.set_font("Latin", "B", 18)
    pdf.set_text_color(*RED)
    pdf.cell(content_w, 10, first_capital_letter(company.name if company else ""), align="R",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Latin", size=11)
    contacts = (company.contacts if company else None) or []
    for contact in (contacts + ["", ""])[:2]:
        pdf.cell(content_w, 7, contact or "", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(max(pdf.get_y(), top + logo_h) + 4)

    # Details: bill number (left), date (middle), customer name (right).
    pdf.set_font("Urdu", size=11)
    col = content_w / 3
    row_h = 12
    date = invoice.date
    pdf.cell(col, row_h, f"بل نمبر #{invoice.id}", align="L")
    pdf.cell(col, row_h, f"{date.month}/{date.day}/{date.year}  :تاریخ", align="C")
    pdf.cell(col, row_h, f"نام: {invoice.name}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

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

    # Totals block, right aligned.
    pdf.ln(6)
    remaining = (invoice.grand_total or 0) - (invoice.paid_amount or 0)
    totals = (
        ("موجودہ رقم", invoice.current_total),
        ("سابقہ رقم", invoice.previous_amount),
        ("کل رقم", invoice.grand_total),
        ("وصول", invoice.paid_amount),
        ("بقایا", remaining),
    )
    for label, value in totals:
        pdf.cell(content_w, 11, f"{pkr(value)}  : {label}", align="R", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
