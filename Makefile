# Camelot — convenience targets for desktop packaging.
#
# Prereqs (see docs/desktop-packaging.md): Node 20+, Rust/cargo (rustup),
# Tauri CLI (installed via `make desktop-install`), and backend/.venv with the
# requirements installed.

SIDECAR_PORT ?= 8420
API_URL      ?= http://127.0.0.1:$(SIDECAR_PORT)

.PHONY: help sidecar frontend-export desktop-install desktop-dev desktop-build clean-desktop

help:
	@echo "Camelot desktop packaging targets:"
	@echo "  make sidecar          Build the FastAPI backend into a Tauri sidecar binary (PyInstaller)"
	@echo "  make frontend-export  Build the static Next.js bundle (frontend/out) wired to the sidecar"
	@echo "  make desktop-install  Install the Tauri CLI (desktop/node_modules)"
	@echo "  make desktop-dev      Build the sidecar, then launch the app via 'tauri dev'"
	@echo "  make desktop-build    Build the sidecar, then produce a .app/.dmg via 'tauri build'"

# Bundle the backend as a standalone sidecar binary (target-triple named).
sidecar:
	bash backend/scripts/build_sidecar.sh

# Static export of the frontend -> frontend/.next-desktop (a dedicated build dir
# so it never clobbers a running `next dev` server's .next cache).
frontend-export:
	cd frontend && NEXT_OUTPUT_EXPORT=true NEXT_PUBLIC_API_URL=$(API_URL) npm run build

desktop-install:
	cd desktop && npm install

# `tauri dev` runs `frontend:export` itself (beforeDevCommand); the sidecar must
# exist first because externalBin is validated at startup.
desktop-dev: sidecar
	cd desktop && npm run dev

desktop-build: sidecar
	cd desktop && npm run build

clean-desktop:
	rm -rf desktop/src-tauri/target frontend/.next-desktop backend/build backend/dist
	rm -f desktop/src-tauri/binaries/camelot-server-*
