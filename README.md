# invoice-management-system

FastAPI + SQLite backend (`app/`) serving the invoice UI (`frontend/`, Vite + React).

## Setup

```bash
uv sync
cp .env.example .env          # optional; AUTH_SECRET_KEY is generated into secret.key if unset
uv run alembic upgrade head   # create/upgrade invoices.db
uv run python -m app.seed.create_company --email owner@example.com --name "My Shop"
```

Signup is disabled in the app. On an empty database the app shows a one-time setup screen to create
the first company; further accounts are created with the seed script. Passwords are hashed with Argon2id.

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

## Windows desktop app (for clients)

The client needs nothing installed: the installer contains Python, the server and the built frontend.

```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```

Needs on the developer machine: uv, Node.js, and [Inno Setup 6](https://jrsoftware.org/isinfo.php)
(`winget install JRSoftware.InnoSetup`). Output: `dist\installer\InvoiceManager-Setup-<version>.exe`
(the version comes from `pyproject.toml`; raise it for each release so upgrades install cleanly).

What the client gets:

- Installs for their Windows user only (no admin), with a desktop and Start menu shortcut.
- **First run:** a one-time setup screen to create the company account (email + password).
  It disappears once an account exists.
- The shortcut opens the dashboard in its own window (Microsoft Edge app mode). The server starts
  with Windows in the background (`InvoiceManager.exe --background`), listening on 127.0.0.1:18765 only.
- Data: `%LOCALAPPDATA%\Invoice Manager` (database `invoices.db`, `secret.key`, `logs\server.log`).
  Kept when uninstalling or upgrading; migrations run automatically on start.
- Excel backup on start and every hour to `Documents\Invoice Backups`.

Test the launcher from source: `uv run python -m app.desktop`.

## Tests

```bash
uv run pytest
```
