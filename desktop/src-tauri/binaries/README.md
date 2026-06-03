# Sidecar binaries

Tauri's `externalBin` (see `../tauri.conf.json`) resolves the backend sidecar
from this directory at build/dev time, using the Rust **target-triple** naming
convention:

```
camelot-server-<target-triple>     e.g. camelot-server-aarch64-apple-darwin
```

These binaries are **built locally, not committed** (they are hundreds of MB and
platform-specific). Build one with:

```bash
bash ../../../backend/scripts/build_sidecar.sh
```

That script runs PyInstaller against `backend/.venv` and drops the correctly
named binary here. `.gitignore` ignores `camelot-server-*` in this folder.
