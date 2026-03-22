# AGENTS.md

## Project Overview
This project is a Windows-exclusive CLI application designed to manage **Noita** game files and processes. It is built with a focus on high performance, modern asynchronous Python patterns, and a robust Terminal User Interface (TUI).

### Core Tech Stack
* **Language:** Python 3.12+ (utilizing latest type hinting and async features).
* **Package Manager:** `uv` (Fast, reliable, and handles `pyproject.toml` standards).
* **TUI Framework:** `textual` (Fully async TUI).
* **Async Primitives:** `anyio` for file I/O; native `asyncio` for subprocesses.
* **Testing:** `pytest` with `pytest-asyncio`.

---

## Architectural Constraints

### 1. Separation of Concerns
The project must strictly maintain a boundary between the **Library** and the **Application**:
* **`src/noita_manager/lib/`**: Contains pure logic for interacting with Noita. This includes parsing `.xml` files, managing save backups, and monitoring the `noita.exe` process. It must have **zero** dependency on the TUI.
* **`src/noita_manager/cli/`**: The `textual` application logic. It consumes the library and handles user interaction.

### 2. Asynchronous Execution
* **File I/O:** Never use blocking `open()` or `shutil`. Always use `anyio.Path`.
* **Subprocesses:** When launching Noita or opening folders, use `asyncio.create_subprocess_exec` or `asyncio.create_subprocess_shell`.
* **Concurrency:** Use `anyio.create_task_group` for managing multiple concurrent background workers (e.g., watching file changes while updating the UI).

---

## Windows & Noita Specifics

### Game Data Paths
Noita stores active save data in the `LocalLow` directory. 

**Standard Path:** `C:\Users\<USER>\AppData\LocalLow\Nolla_Games_Noita\save00`

#### How to Resolve this Path on Windows:
To ensure the application works across different user environments, do **not** hardcode the username. Use one of the following methods:

1.  **Environment Variables (Recommended):**
    The `%USERPROFILE%` variable is the most reliable starting point.
    ```python
    import os
    from anyio import Path
    
    user_profile = os.getenv("USERPROFILE")
    noita_path = Path(user_profile) / "AppData" / "LocalLow" / "Nolla_Games_Noita" / "save00"
    ```
2.  **Pathlib Home:**
    ```python
    from pathlib import Path
    noita_path = Path.home() / "AppData" / "LocalLow" / "Nolla_Games_Noita" / "save00"
    ```

### Process Management
When checking if Noita is running, use asynchronous wrappers around `psutil` or native Windows CLI tools via `asyncio.subprocess` to avoid UI freezes.

---

## Development & Dependency Management

### Dependency Setup
Always use `uv` to manage the environment. To add a new dependency:
```bash
uv add <package_name>
```

### Required Packages (Initial List)
The following should be present in your `pyproject.toml`:
* `textual`: For the TUI.
* `anyio`: For async file operations.
* `pytest`, `pytest-asyncio`: For testing.
* `psutil`: (Optional but recommended) For process monitoring.

### Running Tests
Tests must be async-compatible.
```bash
uv run pytest
```

---

## Agent Instructions for Implementation
* **Error Handling:** Windows file locks are common when Noita is running. Always wrap file operations in `try/except` blocks specifically handling `PermissionError`.
* **Pathing:** Always use `anyio.Path` for cross-compatibility between the async event loop and the Windows filesystem.
* **UI Updates:** In `textual`, use `self.call_from_thread()` if you are ever interacting with the UI from a non-async callback (though native async is preferred).
---