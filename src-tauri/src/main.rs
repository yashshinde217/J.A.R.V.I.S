// src-tauri/src/main.rs
// J.A.R.V.I.S. Phase 4 — Kinetic Core HUD
// Registers Alt+Space global hotkey, handles click-through transparency

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{AppHandle, Emitter, Manager, WebviewWindow};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut};

/// Emitted to the frontend to toggle summon state
#[tauri::command]
fn set_ignore_cursor_events(window: WebviewWindow, ignore: bool) {
    window.set_ignore_cursor_events(ignore).ok();
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .setup(|app| {
            let handle: AppHandle = app.handle().clone();

            // Register Alt+Space — Summon / Dismiss the orb
            // Wrapped in if-let to gracefully handle already-registered hotkey
            let shortcut = Shortcut::new(Some(Modifiers::ALT), Code::Space);
            if let Err(e) = app.global_shortcut().on_shortcut(shortcut, move |_app, _shortcut, _event| {
                if let Some(window) = handle.get_webview_window("main") {
                    window.set_focus().ok();
                    window.emit("toggle-summon", ()).ok();
                }
            }) {
                eprintln!("Hotkey registration skipped (already registered?): {e}");
            }

            // Start in click-through mode (orb visible but screen usable)
            if let Some(window) = app.get_webview_window("main") {
                window.set_ignore_cursor_events(true).ok();
            }

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![set_ignore_cursor_events])
        .run(tauri::generate_context!())
        .expect("error while running JARVIS HUD");
}

fn main() {
    run();
}
