# PyInstaller spec for the Windows desktop app. Build with installer/build.ps1.
# Output: dist/InvoiceManager/InvoiceManager.exe (one folder, no console window).
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent

datas = [
    (str(ROOT / "frontend" / "dist"), "frontend/dist"),        # React build
    (str(ROOT / "app" / "assets"), "app/assets"),              # PDF fonts
    (str(ROOT / "alembic" / "env.py"), "alembic"),             # migrations, run on startup
    (str(ROOT / "alembic" / "script.py.mako"), "alembic"),
]
datas += [(str(p), "alembic/versions") for p in (ROOT / "alembic" / "versions").glob("*.py")]
datas += collect_data_files("fpdf")

hiddenimports = (
    collect_submodules("app")
    + collect_submodules("uvicorn")
    + collect_submodules("alembic", filter=lambda name: ".testing" not in name)
    # fontTools loads font table modules by name while fpdf2 subsets fonts
    + collect_submodules("fontTools.ttLib.tables")
    + ["aiosqlite", "sqlalchemy.dialects.sqlite.aiosqlite", "_cffi_backend", "logging.config"]
)

a = Analysis(
    [str(ROOT / "app" / "desktop.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "httpx", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="InvoiceManager",
    icon=str(ROOT / "installer" / "app.ico"),
    console=False,
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name="InvoiceManager", upx=False)
