"""Excel backup: one tab per month, rows keyed by invoice number (no duplicates)."""
import datetime as dt

from openpyxl import load_workbook

from app.crons.excel_backup import run_backup
from tests.conftest import login


async def make_invoice(client, headers, name, date, rate="100.50", qty=2, paid="0"):
    resp = await client.post(
        "/api/invoices",
        headers=headers,
        json={"name": name, "date": date, "previousAmount": "0", "paidAmount": paid,
              "products": [{"item": "Rice 1kg", "quantity": qty, "price": rate}]},
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["data"]["id"]


def rows(path, tab):
    ws = load_workbook(path)[tab]
    return [r for r in ws.iter_rows(min_row=2, values_only=True)]


def workbook(tmp_path, year, company_id):
    folders = list(tmp_path.glob(f"{company_id}-*"))
    assert len(folders) == 1, folders
    return folders[0] / f"invoices-{year}.xlsx"


async def test_month_tabs_and_no_duplicates(client, companies, tmp_path):
    a_id, b_id = companies
    h = await login(client, "a@example.com")
    nov = await make_invoice(client, h, "Ahmed", "2026-11-30")
    dec = await make_invoice(client, h, "احمد خان", "2026-12-01", paid="50")
    jan = await make_invoice(client, h, "Bilal", "2027-01-02")
    await make_invoice(client, await login(client, "b@example.com"), "Other co", "2026-12-05")

    report = await run_backup(tmp_path)  # first run copies everything
    assert (report.added, report.updated, report.errors) == (4, 0, [])

    path_2026 = workbook(tmp_path, 2026, a_id)
    assert load_workbook(path_2026).sheetnames == ["Nov 2026", "Dec 2026"]
    assert load_workbook(workbook(tmp_path, 2027, a_id)).sheetnames == ["Jan 2027"]
    assert workbook(tmp_path, 2026, b_id).exists()  # each company has its own file

    (row,) = rows(path_2026, "Dec 2026")
    assert row[0] == dec and row[1].date() == dt.date(2026, 12, 1) and row[2] == "احمد خان"
    assert row[4] == 201.0 and row[6] == 201.0 and row[7] == 50.0 and row[9] == 151.0
    assert row[10] == "Partial" and "2 × Rice 1kg @ 100.50 = 201.00" in row[3]
    assert rows(path_2026, "Nov 2026")[0][0] == nov

    # Nothing changed: nothing copied, nothing duplicated.
    report = await run_backup(tmp_path)
    assert (report.added, report.updated) == (0, 0)

    # A payment updates the existing row in place; a new invoice is appended to its month.
    resp = await client.put("/api/invoices", headers=h,
                              json={"id": dec, "paidAmount": "201", "paidAmountDate": "2026-12-20"})
    assert resp.status_code == 200, resp.text
    dec2 = await make_invoice(client, h, "Usman", "2026-12-15")
    report = await run_backup(tmp_path)
    assert (report.added, report.updated) == (1, 1)

    dec_rows = rows(path_2026, "Dec 2026")
    assert [r[0] for r in dec_rows] == [dec, dec2]
    assert dec_rows[0][7] == 201.0 and dec_rows[0][9] == 0.0 and dec_rows[0][10] == "Paid"
    assert dec_rows[0][8].date() == dt.date(2026, 12, 20)

    # --all and --date rewrite the same rows, never add copies.
    report = await run_backup(tmp_path, full=True)
    assert (report.added, report.updated) == (0, 5)
    report = await run_backup(tmp_path, day=dt.date(2026, 11, 30))
    assert (report.added, report.updated) == (0, 1)
    assert len(rows(path_2026, "Dec 2026")) == 2 and len(rows(path_2026, "Nov 2026")) == 1
    assert jan


async def test_month_inserted_in_calendar_order(client, companies, tmp_path):
    a_id, _ = companies
    h = await login(client, "a@example.com")
    await make_invoice(client, h, "March", "2026-03-10")
    await run_backup(tmp_path)
    await make_invoice(client, h, "January", "2026-01-10")  # backdated, after March's tab exists
    await run_backup(tmp_path)
    assert load_workbook(workbook(tmp_path, 2026, a_id)).sheetnames == ["Jan 2026", "Mar 2026"]


async def test_file_open_elsewhere_is_retried(client, companies, tmp_path, monkeypatch):
    h = await login(client, "a@example.com")
    await make_invoice(client, h, "Ahmed", "2026-12-01")

    import app.crons.excel_backup as backup

    def locked(*_args):
        raise PermissionError("in use")

    monkeypatch.setattr(backup.os, "replace", locked)
    report = await run_backup(tmp_path)
    assert report.errors and not (tmp_path / backup.STATE_FILE).exists()
    monkeypatch.undo()

    report = await run_backup(tmp_path)  # the mark did not move, so it is copied now
    assert (report.added, report.errors) == (1, [])
