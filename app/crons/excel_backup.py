# Path: crons/excel_backup.py
"""
Purpose:
    Backs up invoices to Excel workbooks in the backup folder (BACKUP_DIR, default ./backups).

Layout:
    backups/<company id>-<company name>/invoices-<year>.xlsx
    One tab per month ("Dec 2026"), tabs in date order, one row per invoice.
    An invoice goes in the tab for its invoice date, so a new month starts a new tab.

Duplicates:
    Rows are keyed by invoice number. An invoice that is already in its tab has its row
    updated in place (for example after a payment); a new invoice is added at the end.
    Running the backup twice never creates a second row, so a rerun is always safe.

What each run copies:
    - Default: every invoice created or changed since the last successful run, so days
      missed while the computer was off are caught up. The first run copies everything.
    - --date YYYY-MM-DD: only the invoices dated that day.
    - --all: every invoice (rebuilds missing rows, e.g. after deleting a workbook).

Usage:
    uv run python -m app.crons.excel_backup
    uv run python -m app.crons.excel_backup --date 2026-12-26
    uv run python -m app.crons.excel_backup --all
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path


def _bootstrap_path() -> None:
    root = str(Path(__file__).resolve().parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)


_bootstrap_path()

from openpyxl import Workbook, load_workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.worksheet.worksheet import Worksheet  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import selectinload  # noqa: E402

from app.config import BACKUP_DIR  # noqa: E402
from app.db.db import SessionLocal, close_db_conn  # noqa: E402
from app.models import Company, Invoice  # noqa: E402
from app.models.invoice import utc_now  # noqa: E402

STATE_FILE = ".backup-state.json"
MAX_CELL = 32_000  # Excel allows 32,767 characters per cell

# (header, column width, number format)
COLUMNS: list[tuple[str, int, str | None]] = [
    ("Invoice #", 10, "0"),
    ("Date", 13, "dd mmm yyyy"),
    ("Customer", 28, None),
    ("Items", 48, None),
    ("Current total", 15, "#,##0.00"),
    ("Previous balance", 16, "#,##0.00"),
    ("Grand total", 15, "#,##0.00"),
    ("Paid", 15, "#,##0.00"),
    ("Paid on", 13, "dd mmm yyyy"),
    ("Remaining", 15, "#,##0.00"),
    ("Status", 10, None),
    ("Backed up", 18, "dd mmm yyyy hh:mm"),
]
HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(bold=True, color="FFFFFF")


@dataclass
class Report:
    added: int = 0
    updated: int = 0
    files: set[Path] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- state


def read_last_run(backup_dir: Path) -> dt.datetime | None:
    try:
        data = json.loads((backup_dir / STATE_FILE).read_text(encoding="utf-8"))
        return dt.datetime.fromisoformat(data["last_run_utc"])
    except (FileNotFoundError, KeyError, ValueError):
        return None


def write_last_run(backup_dir: Path, when: dt.datetime) -> None:
    path = backup_dir / STATE_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"last_run_utc": when.isoformat()}), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- data


async def load_invoices(*, day: dt.date | None, since: dt.datetime | None) -> list[Invoice]:
    """day: invoices dated that day. since: changed after that time. Neither: all."""
    query = select(Invoice).options(selectinload(Invoice.products), selectinload(Invoice.company))
    if day is not None:
        start = dt.datetime.combine(day, dt.time())
        query = query.where(Invoice.date >= start, Invoice.date < start + dt.timedelta(days=1))
    elif since is not None:
        query = query.where(Invoice.updated_at > since)
    async with SessionLocal() as session:
        return list((await session.scalars(query.order_by(Invoice.id))).all())


def money(value: Decimal) -> float:
    # Amounts have 2 decimals, which a float holds exactly enough for Excel to show them right.
    return float(value)


def status(invoice: Invoice) -> str:
    if invoice.remaining_amount <= 0:
        return "Paid"
    return "Partial" if invoice.paid_amount > 0 else "Unpaid"


def items_text(invoice: Invoice) -> str:
    lines = [f"{p.quantity} × {p.item} @ {p.price:,.2f} = {p.total:,.2f}" for p in invoice.products]
    text = "\n".join(lines)
    return text if len(text) <= MAX_CELL else text[: MAX_CELL - 1] + "…"


def as_date(value: dt.datetime | None) -> dt.date | None:
    return value.date() if value else None


def row_values(invoice: Invoice, backed_up: dt.datetime) -> list:
    return [
        invoice.id,
        as_date(invoice.date),
        invoice.name,
        items_text(invoice),
        money(invoice.current_total),
        money(invoice.previous_amount),
        money(invoice.grand_total),
        money(invoice.paid_amount),
        as_date(invoice.paid_amount_date) if invoice.paid_amount > 0 else None,
        money(invoice.remaining_amount),
        status(invoice),
        backed_up,
    ]


# ---------------------------------------------------------------- workbook


def company_folder(backup_dir: Path, company: Company) -> Path:
    """backups/<id>-<name>. An existing <id>-* folder is reused, so renaming the company
    in Settings keeps writing to the same place."""
    existing = sorted(p for p in backup_dir.glob(f"{company.id}-*") if p.is_dir())
    if existing:
        return existing[0]
    safe = re.sub(r"[^\w\- ]+", "", company.name).strip()[:50] or "company"
    return backup_dir / f"{company.id}-{safe}"


def sheet_title(day: dt.date) -> str:
    return day.strftime("%b %Y")  # "Dec 2026"


def month_sheet(wb: Workbook, day: dt.date) -> Worksheet:
    title = sheet_title(day)
    if title in wb.sheetnames:
        return wb[title]

    # Keep tabs in calendar order, wherever this month falls.
    def month_of(name: str) -> dt.date | None:
        try:
            return dt.datetime.strptime(name, "%b %Y").date()
        except ValueError:
            return None

    first = day.replace(day=1)
    index = sum(1 for name in wb.sheetnames if (m := month_of(name)) is not None and m < first)
    ws = wb.create_sheet(title, index)

    for col, (header, width, _fmt) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(vertical="center")
        ws.column_dimensions[cell.column_letter].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{ws.cell(row=1, column=len(COLUMNS)).column_letter}1"
    return ws


def row_index(ws: Worksheet) -> dict[int, int]:
    """Invoice number -> row, read once per tab from column A."""
    index: dict[int, int] = {}
    for row, (value,) in enumerate(ws.iter_rows(min_row=2, max_col=1, values_only=True), start=2):
        if isinstance(value, (int, float)):
            index[int(value)] = row
    return index


def write_row(ws: Worksheet, row: int, values: list) -> None:
    for col, (value, (_h, _w, fmt)) in enumerate(zip(values, COLUMNS), start=1):
        cell = ws.cell(row=row, column=col, value=value)
        if fmt:
            cell.number_format = fmt
        if col == 4:  # items: one per line
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        else:
            cell.alignment = Alignment(vertical="top")


def save_atomic(wb: Workbook, path: Path) -> None:
    """Write next to the target, then swap, so a crash never leaves a half-written file."""
    tmp = path.with_name(f"~{path.stem}.tmp.xlsx")
    wb.save(tmp)
    try:
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def backup_workbook(path: Path, invoices: list[Invoice], backed_up: dt.datetime, report: Report) -> None:
    if path.exists():
        wb = load_workbook(path)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        wb = Workbook()
        wb.remove(wb.active)  # drop the empty default "Sheet"

    by_month: dict[str, list[Invoice]] = defaultdict(list)
    for invoice in invoices:
        by_month[sheet_title(invoice.date.date())].append(invoice)

    for month_invoices in by_month.values():
        ws = month_sheet(wb, month_invoices[0].date.date())
        index = row_index(ws)
        next_row = max(index.values(), default=1) + 1
        for invoice in month_invoices:
            if invoice.id in index:
                write_row(ws, index[invoice.id], row_values(invoice, backed_up))
                report.updated += 1
            else:
                write_row(ws, next_row, row_values(invoice, backed_up))
                index[invoice.id] = next_row
                next_row += 1
                report.added += 1

    save_atomic(wb, path)
    report.files.add(path)


def write_backup(backup_dir: Path, invoices: list[Invoice], backed_up: dt.datetime) -> Report:
    report = Report()
    groups: dict[Path, list[Invoice]] = defaultdict(list)
    for invoice in invoices:
        folder = company_folder(backup_dir, invoice.company)
        groups[folder / f"invoices-{invoice.date.year}.xlsx"].append(invoice)

    for path, group in groups.items():
        try:
            backup_workbook(path, group, backed_up, report)
        except PermissionError:
            report.errors.append(f"{path}: file is in use (close it in Excel), will retry next run")
        except Exception as exc:  # noqa: BLE001 - report and keep going with other files
            report.errors.append(f"{path}: {exc}")
    return report


# ---------------------------------------------------------------- entry point


async def run_backup(backup_dir: Path, *, day: dt.date | None = None, full: bool = False) -> Report:
    backup_dir.mkdir(parents=True, exist_ok=True)
    started = utc_now()  # taken before reading, so changes made during the run are copied next time
    incremental = day is None and not full
    since = read_last_run(backup_dir) if incremental else None

    invoices = await load_invoices(day=day, since=since)
    # Writing workbooks is blocking file work: keep it off the event loop when run inside the server.
    report = await asyncio.to_thread(write_backup, backup_dir, invoices, dt.datetime.now().replace(microsecond=0))

    # Move the "last run" mark only when every file was written; otherwise the next run retries.
    if incremental and not report.errors:
        write_last_run(backup_dir, started)
    return report


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Back up invoices to Excel (one tab per month).")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--date", type=dt.date.fromisoformat, help="Only invoices dated this day (YYYY-MM-DD)")
    group.add_argument("--all", action="store_true", help="Every invoice")
    parser.add_argument("--dir", type=Path, default=BACKUP_DIR, help=f"Backup folder (default {BACKUP_DIR})")
    return parser.parse_args()


async def _main() -> int:
    # Company names may be Urdu; don't crash when output goes to a log file or a cp1252 console.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = _parse_args()
    try:
        report = await run_backup(args.dir, day=args.date, full=args.all)
    except OperationalError as exc:
        if "updated_at" not in str(exc):
            raise
        print("The database is missing a column the backup needs. Run: uv run alembic upgrade head", file=sys.stderr)
        return 1
    finally:
        await close_db_conn()

    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"[{stamp}] {report.added} added, {report.updated} updated")
    for path in sorted(report.files):
        print(f"  saved {path}")
    for error in report.errors:
        print(f"  ERROR {error}", file=sys.stderr)
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(_main()))
