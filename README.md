# invoice-management-system

FastAPI + SQLite backend (`app/`) serving the invoice UI (`frontend/`, Vite + React).

## Setup

```bash
uv sync
cp .env.example .env          # set AUTH_SECRET_KEY
uv run alembic upgrade head   # create/upgrade invoices.db
uv run python -m app.seed.create_company --email owner@example.com --name "My Shop"
```

Signup is disabled in the app; accounts are created with the seed script. Passwords are hashed with Argon2id.

## Run

```bash
cd frontend && npm install && npm run build && cd ..   # writes frontend/dist
uv run uvicorn app.main:app --reload                                  # http://localhost:8000
```

API docs: http://localhost:8000/docs (when `ENVIRONMENT` is not `production`).

Frontend development with hot reload: run uvicorn, then `npm run dev` in `frontend/`
(http://localhost:3000; Vite proxies `/api/*` to port 8000).

## API

| Method | Path | |
|---|---|---|
| POST | `/api/auth/signin` | `{email, password}` → `{access_token}` |
| GET | `/api/invoices?page&limit&name` | invoice list for the company |
| POST | `/api/invoices` | create invoice with products |
| PUT | `/api/invoices` | `{id, paidAmount, paidAmountDate}` |
| GET | `/api/invoices/{id}` | invoice with products |
| GET | `/api/items?q&page&limit` | saved items (catalog), sorted by name |
| POST | `/api/items` | `{name, price}`; names are unique per company (409) |
| PUT / DELETE | `/api/items/{id}` | edit / delete a saved item |
| GET | `/api/pdf?id=` | invoice PDF (fpdf2, Noto Nastaliq Urdu) |
| GET/PUT | `/api/settings` | company profile |

All endpoints except signin need `Authorization: Bearer <token>`.

## Excel backup

`app/crons/excel_backup.py` copies invoices to Excel in `backups/` (set `BACKUP_DIR` to change it):

```
backups/<company id>-<company name>/invoices-2026.xlsx   one tab per month: "Nov 2026", "Dec 2026", ...
```

Each invoice is one row in the tab for its invoice date, so a new month starts a new tab.
Rows are keyed by invoice number: an invoice already in the sheet has its row updated
(for example after a payment), and a new one is added at the end. Rerunning never adds a duplicate.

```bash
uv run python -m app.crons.excel_backup               # invoices created or changed since the last run (first run: all)
uv run python -m app.crons.excel_backup --date 2026-12-26   # only invoices dated that day
uv run python -m app.crons.excel_backup --all         # everything (e.g. after deleting a workbook)
```

Days missed while the computer was off are caught up on the next run. If a workbook is open in
Excel it can't be saved; that run reports an error and the next run retries it.

Needs the `invoice.updated_at` column: run `uv run alembic upgrade head` once after updating.

**Run it every day (Windows):** `backup.bat` runs the backup and appends to `backups/backup.log`.

```
schtasks /Create /TN "Invoice backup" /SC DAILY /ST 23:30 /TR "\"C:\path\to\invoice-management-system\backup.bat\""
```

## Tests

```bash
uv run pytest
```
