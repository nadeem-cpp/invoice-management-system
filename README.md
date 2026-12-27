# Invoice Manager

Invoicing for small shops in Pakistan: create bills, track payments, and print Urdu PDF invoices.
It runs on one Windows computer as a desktop app, with no internet connection and nothing to
install besides the setup file.

**Stack:** FastAPI · SQLite (SQLAlchemy async + Alembic) · React 19 + Vite + Tailwind · fpdf2 with HarfBuzz text shaping · PyInstaller + Inno Setup

## Features

- **Invoices:** add products line by line (whole-number quantities, rates in rupees). Totals,
  amount paid and amount remaining are calculated for you. Search by customer name, and record
  payments later.
- **Urdu PDF bills:** right-to-left layout in Noto Nastaliq Urdu, with a letterhead showing your
  logo, name, address and phone numbers.
- **Item catalog:** save products with a price. While billing, type a few letters to find an item
  and fill in its rate.
- **Excel backups:** one workbook per year, one tab per month. Invoices are updated in place, so
  backups never contain duplicates.
- **Readable in any light:** light and dark themes, and labels in English, Urdu, or both.
- **Money is exact:** amounts are stored as whole paisa, never as floating point.

## Quick start (development)

Requirements: [uv](https://docs.astral.sh/uv/) (installs Python 3.14 for you) and Node.js 20.19+ or 22.12+.

```bash
git clone https://github.com/nadeem-cpp/invoice-management-system.git
cd invoice-management-system

uv sync                                              # Python dependencies
uv run alembic upgrade head                          # create invoices.db
cd frontend && npm install && npm run build && cd .. # build the UI into frontend/dist

uv run uvicorn app.main:app --reload                 # http://localhost:8000
```

Open http://localhost:8000. On an empty database, a one-time setup screen creates the company
account. Signup is otherwise turned off. To add more accounts, run the seed script:

```bash
uv run python -m app.seed.create_company --email owner@example.com --name "My Shop" --address "Lahore"
```

The script asks for the password if you leave out `--password`.

**Frontend with hot reload:** keep uvicorn running, then run `npm run dev` in `frontend/` and open
http://localhost:3000. Vite forwards `/api/*` to port 8000.

**API docs:** http://localhost:8000/docs (shown unless `ENVIRONMENT=production`).

## Configuration

All settings are optional. Copy `.env.example` to `.env` to change them; the `.env` file is only
read when running from source.

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | Set `production` to hide the API docs |
| `DATABASE_URL` | `sqlite+aiosqlite:///<data dir>/invoices.db` | Database location |
| `AUTH_SECRET_KEY` | generated | JWT signing key. If not set, a random key is created once and kept in `secret.key` |
| `AUTH_ACCESS_TOKEN_EXPIRE_MINUTES` | 1 day (30 days in the desktop app) | How long a login lasts |
| `BACKUP_DIR` | `backups/` (`Documents\Invoice Backups` in the desktop app) | Where Excel backups go |
| `AUTO_BACKUP` | off (on in the desktop app) | Back up on startup and every hour |
| `INVOICE_DATA_DIR` | project folder (`%LOCALAPPDATA%\Invoice Manager` in the desktop app) | Folder for the database, key and logs |

`invoices.db`, `secret.key`, `.env` and `backups/` are git-ignored. Never commit them.

## Windows desktop app

The client installs a single `Setup.exe`. It contains Python, the server and the built UI, so the
client doesn't need Python or Node.

### Build the installer

Needs uv, Node.js and [Inno Setup 6](https://jrsoftware.org/isinfo.php)
(`winget install JRSoftware.InnoSetup`). Then run:

```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```

The output is `dist\installer\InvoiceManager-Setup-<version>.exe`. The version number comes from
`pyproject.toml`. Raise it for each release so the new version installs cleanly over the old one.

To test the desktop launcher without building, run `uv run python -m app.desktop`.

### What the client gets

- An install for their Windows user only (no admin rights needed), with desktop and Start menu
  shortcuts.
- The shortcut opens the dashboard in its own window, using Microsoft Edge app mode.
- The server starts in the background when Windows starts. It listens only on `127.0.0.1:18765`,
  so other computers can't reach it.
- Data lives in `%LOCALAPPDATA%\Invoice Manager`: `invoices.db`, `secret.key` and `logs\`.
  Upgrades and uninstalls keep it, and database migrations run automatically on start.
- Excel backups run on start and every hour, into `Documents\Invoice Backups`.

## Excel backups

```
<BACKUP_DIR>/<company id>-<company name>/invoices-2026.xlsx    tabs: "Nov 2026", "Dec 2026", ...
```

Each invoice is one row, in the tab for the month of its invoice date. Rows are matched by invoice
number: a changed invoice, such as one with a new payment, has its row updated. Running the backup
again never adds a duplicate.

```bash
uv run python -m app.crons.excel_backup                    # changes since the last run (first run: everything)
uv run python -m app.crons.excel_backup --date 2026-12-26  # only invoices dated that day
uv run python -m app.crons.excel_backup --all              # everything, e.g. after deleting a workbook
```

If the computer was off on some days, the next run catches up. A workbook that is open in Excel
can't be saved; that run reports an error, and the next run tries again.

**From source on a schedule:** the desktop app doesn't need this. `backup.bat` runs the backup and
appends its output to `backups\backup.log`. To run it daily with Windows Task Scheduler:

```
schtasks /Create /TN "Invoice backup" /SC DAILY /ST 23:30 /TR "\"C:\path\to\invoice-management-system\backup.bat\""
```

## API

Every endpoint needs an `Authorization: Bearer <token>` header, except sign-in and setup.

| Method | Path | Description |
|---|---|---|
| GET / POST | `/api/setup` | Check whether first-run setup is needed, or create the first company |
| POST | `/api/auth/signin` | Send `{email, password}`, get back `{access_token}` |
| GET | `/api/invoices?page&limit&name` | List the company's invoices, with an optional name search |
| POST | `/api/invoices` | Create an invoice with its products |
| PUT | `/api/invoices` | Record a payment: `{id, paidAmount, paidAmountDate}` |
| GET | `/api/invoices/{id}` | Get one invoice with its products |
| GET | `/api/items?q&page&limit` | List the item catalog, sorted by name |
| POST | `/api/items` | Add an item: `{name, price}`. Names are unique per company (409 if taken) |
| PUT / DELETE | `/api/items/{id}` | Edit or delete an item |
| GET | `/api/pdf?id=` | Download an invoice as a PDF |
| GET / PUT | `/api/settings` | Read or update the company profile (name, address, phones, logo) |
| GET | `/health` | Health check |

## Project layout

```
app/
  main.py            FastAPI app: API, static frontend, hourly backup task
  config.py          settings for source and packaged (PyInstaller) runs
  desktop.py         desktop launcher: background server + Edge app window
  features/          auth, invoices, items, pdf, settings, setup (routes + logic)
  models/ schemas/   SQLAlchemy models and Pydantic schemas
  crons/             Excel backup
  seed/              create_company script
  assets/fonts/      Noto Sans and Noto Nastaliq Urdu (SIL OFL)
alembic/             database migrations
frontend/            React + Vite UI (built into frontend/dist)
installer/           PyInstaller spec, Inno Setup script, build.ps1
tests/               pytest suite
```

## Tests

```bash
uv run pytest
```

The tests cover the API, authentication edge cases, money rounding and totals, the item catalog,
first-run setup and Excel backups.
