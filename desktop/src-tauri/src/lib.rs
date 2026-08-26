use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::Manager;

struct Backend(Mutex<Option<Child>>);

fn spawn_backend() -> Option<Child> {
    if let Ok(bin) = std::env::var("STORYSMITH_BACKEND") {
        if let Ok(child) = Command::new(bin).stdout(Stdio::null()).stderr(Stdio::null()).spawn() {
            return Some(child);
        }
    }
    if let Ok(child) = Command::new("storysmith-backend")
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
    {
        return Some(child);
    }
    for py in ["python", "python3"] {
        if let Ok(child) = Command::new(py)
            .args(["-m", "storysmith.main"])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
        {
            return Some(child);
        }
    }
    None
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            app.manage(Backend(Mutex::new(spawn_backend())));
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running StorySmith");
}
