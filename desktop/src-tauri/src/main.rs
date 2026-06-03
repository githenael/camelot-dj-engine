// Camelot desktop shell (Tauri v2).
//
// Responsibilities:
//   1. Spawn the bundled FastAPI backend ("camelot-server" sidecar) on startup.
//   2. Point the WebView at the static Next.js export (configured in
//      tauri.conf.json -> build.frontendDist). The frontend talks to the sidecar
//      over http://127.0.0.1:8420 (baked in at export time via NEXT_PUBLIC_API_URL).
//   3. Terminate the sidecar when the app exits so no orphan uvicorn is left.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::sync::Mutex;

use tauri::{Manager, RunEvent, State};
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

/// Holds the running sidecar process so we can kill it on exit.
#[derive(Default)]
struct SidecarState(Mutex<Option<CommandChild>>);

/// Loopback port the sidecar binds and the WebView talks to. Must match
/// NEXT_PUBLIC_API_URL used for the frontend export and DEFAULT_PORT in
/// backend/desktop_sidecar.py.
const SIDECAR_PORT: &str = "8420";

fn spawn_sidecar(app: &tauri::AppHandle) -> Result<CommandChild, String> {
    let port = std::env::var("CAMELOT_PORT").unwrap_or_else(|_| SIDECAR_PORT.to_string());

    let command = app
        .shell()
        .sidecar("camelot-server")
        .map_err(|e| format!("sidecar lookup failed: {e}"))?
        .env("CAMELOT_HOST", "127.0.0.1")
        .env("CAMELOT_PORT", port);

    let (mut rx, child) = command
        .spawn()
        .map_err(|e| format!("failed to spawn sidecar: {e}"))?;

    // Continuously drain the sidecar's output so its pipes never fill/block, and
    // mirror logs to the parent's stderr for debugging.
    tauri::async_runtime::spawn(async move {
        while let Some(event) = rx.recv().await {
            match event {
                CommandEvent::Stdout(line) | CommandEvent::Stderr(line) => {
                    eprintln!("[camelot-server] {}", String::from_utf8_lossy(&line));
                }
                CommandEvent::Terminated(payload) => {
                    eprintln!("[camelot-server] terminated: {payload:?}");
                    break;
                }
                _ => {}
            }
        }
    });

    Ok(child)
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(SidecarState::default())
        .setup(|app| {
            match spawn_sidecar(&app.handle().clone()) {
                Ok(child) => {
                    let state: State<SidecarState> = app.state();
                    *state.0.lock().unwrap() = Some(child);
                }
                // Don't hard-fail the window if the backend can't start; the UI
                // will surface fetch errors and the logs above explain why.
                Err(e) => eprintln!("Camelot: {e}"),
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building the Camelot application")
        .run(|app_handle, event| {
            if let RunEvent::Exit = event {
                let state: State<SidecarState> = app_handle.state();
                // Take the child out (releasing the lock) before killing it so
                // the MutexGuard temporary doesn't outlive this block.
                let child = state.0.lock().unwrap().take();
                if let Some(child) = child {
                    let _ = child.kill();
                }
            }
        });
}
