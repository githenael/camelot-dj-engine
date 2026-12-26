# PyInstaller spec for the Camelot backend sidecar (PyInstaller 6.x).
#
# Build (from backend/, with .venv active):
#     pyinstaller camelot-sidecar.spec --noconfirm --clean
#
# Produces dist/camelot-server (single-file binary). scripts/build_sidecar.sh
# renames it to the Tauri target-triple convention
# (camelot-server-<triple>, e.g. camelot-server-aarch64-apple-darwin) and copies
# it into desktop/src-tauri/binaries/ where Tauri's `externalBin` expects it.

from PyInstaller.utils.hooks import collect_submodules

# uvicorn + our app are imported dynamically; collect them explicitly so the
# frozen binary can resolve the ASGI loop/protocol/lifespan implementations and
# every app.* module (parsers, services, core engine, etc.).
hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("app")
    + [
        "uvicorn.logging",
        "uvicorn.loops.auto",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan.on",
        "anyio._backends._asyncio",
    ]
)

a = Analysis(
    ["desktop_sidecar.py"],
    pathex=["."],
    binaries=[],
    datas=[("app/data", "app/data")],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # The desktop build is SQLite-only; the Postgres driver and GUI toolkits are
    # never used and only bloat the bundle.
    excludes=["tkinter", "psycopg", "psycopg_binary"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="camelot-server",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
