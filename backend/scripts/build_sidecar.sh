#!/usr/bin/env bash
#
# Build the Camelot FastAPI backend into a standalone sidecar binary for Tauri.
#
# Usage (from anywhere):
#     bash backend/scripts/build_sidecar.sh
#
# It runs PyInstaller inside backend/.venv, then copies the resulting binary to
# desktop/src-tauri/binaries/ under the Tauri target-triple name that
# `externalBin` resolves at build time (camelot-server-<triple>).
set -euo pipefail

# Resolve to backend/ regardless of where the script is invoked from.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${BACKEND_DIR}"

# Activate the project venv unless one is already active.
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  if [[ -f .venv/bin/activate ]]; then
    # shellcheck disable=SC1091
    source .venv/bin/activate
  else
    echo "error: backend/.venv not found; create it and install requirements first" >&2
    exit 1
  fi
fi

# PyInstaller is a build-only dependency (not in requirements.txt).
if ! python -c "import PyInstaller" >/dev/null 2>&1; then
  echo "Installing PyInstaller into the venv..."
  pip install "pyinstaller==6.11.1"
fi

# Determine the Rust/Tauri target triple. Prefer rustc's host triple (the source
# of truth for what `externalBin` looks for); fall back to uname on macOS.
TRIPLE="$(rustc -Vv 2>/dev/null | sed -n 's/^host: //p' || true)"
if [[ -z "${TRIPLE}" ]]; then
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) TRIPLE="aarch64-apple-darwin" ;;
    Darwin-x86_64) TRIPLE="x86_64-apple-darwin" ;;
    *) echo "error: could not infer target triple; set TRIPLE=... and re-run" >&2; exit 1 ;;
  esac
fi
echo "Target triple: ${TRIPLE}"

pyinstaller camelot-sidecar.spec --noconfirm --clean

OUT_DIR="${BACKEND_DIR}/../desktop/src-tauri/binaries"
mkdir -p "${OUT_DIR}"
cp "dist/camelot-server" "${OUT_DIR}/camelot-server-${TRIPLE}"
chmod +x "${OUT_DIR}/camelot-server-${TRIPLE}"

echo "Sidecar built: ${OUT_DIR}/camelot-server-${TRIPLE}"
echo "Smoke test:    CAMELOT_PORT=8420 '${OUT_DIR}/camelot-server-${TRIPLE}' &  then  curl localhost:8420/health"
