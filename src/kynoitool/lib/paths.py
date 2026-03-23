"""Path resolution helpers for Steam and Noita save data."""

from __future__ import annotations

import os
import re

from anyio import Path

from .errors import NoitaExecutableNotFoundError, SteamInstallNotFoundError

NOITA_APP_ID = "881100"
SAVE_DIR_RELATIVE_PATH = Path("AppData") / "LocalLow" / "Nolla_Games_Noita" / "save00"
PLAYER_XML_RELATIVE_PATH = SAVE_DIR_RELATIVE_PATH / "player.xml"
STATS_SESSIONS_RELATIVE_PATH = SAVE_DIR_RELATIVE_PATH / "stats" / "sessions"
WORLD_STATE_RELATIVE_PATH = SAVE_DIR_RELATIVE_PATH / "world_state.xml"


def get_user_profile() -> Path:
    """Return the current Windows user profile path."""
    user_profile = os.getenv("USERPROFILE")
    if not user_profile:
        raise SteamInstallNotFoundError("USERPROFILE is not set; cannot resolve Noita paths.")
    return Path(user_profile)


def get_default_player_xml_path() -> Path:
    """Return the active Noita player XML path under LocalLow."""
    return get_user_profile() / PLAYER_XML_RELATIVE_PATH


def get_default_save_dir() -> Path:
    """Return the active Noita save00 directory."""
    return get_user_profile() / SAVE_DIR_RELATIVE_PATH


def get_stats_sessions_dir() -> Path:
    """Return the directory containing Noita run stats session XML files."""
    return get_user_profile() / STATS_SESSIONS_RELATIVE_PATH


def get_world_state_xml_path() -> Path:
    """Return the world_state.xml path under the active save."""
    return get_user_profile() / WORLD_STATE_RELATIVE_PATH


def get_cache_root() -> Path:
    """Return the tool cache root used for snapshots."""
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "kynoitool"
    return get_user_profile() / "AppData" / "Local" / "kynoitool"


def get_snapshot_dir() -> Path:
    """Return the single snapshot directory path."""
    return get_cache_root() / "snapshots" / "save00"


def _steam_root_candidates() -> list[Path]:
    candidates: list[Path] = []
    for env_name in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.getenv(env_name)
        if not base:
            continue
        root = Path(base)
        candidates.append(root / "Steam")
        candidates.append(root / "Valve" / "Steam")
    return candidates


async def find_steam_root() -> Path:
    """Return the first Steam root that contains a steamapps directory."""
    for candidate in _steam_root_candidates():
        if await (candidate / "steamapps").exists():
            return candidate
    raise SteamInstallNotFoundError("Steam installation root was not found.")


async def _read_library_paths(library_folders: Path) -> list[Path]:
    content = await library_folders.read_text(encoding="utf-8", errors="ignore")
    paths: list[Path] = []
    for match in re.finditer(r'"path"\s+"([^"]+)"', content):
        raw_path = match.group(1).replace("\\\\", "\\")
        path = Path(raw_path)
        if path not in paths:
            paths.append(path)
    return paths


async def find_noita_install_dir() -> Path:
    """Return the installed Noita directory from Steam metadata."""
    steam_root = await find_steam_root()
    libraries = [steam_root]
    library_folders = steam_root / "steamapps" / "libraryfolders.vdf"
    if await library_folders.exists():
        libraries.extend(await _read_library_paths(library_folders))

    for library in libraries:
        manifest = library / "steamapps" / f"appmanifest_{NOITA_APP_ID}.acf"
        if not await manifest.exists():
            continue

        content = await manifest.read_text(encoding="utf-8", errors="ignore")
        install_dir_match = re.search(r'"installdir"\s+"([^"]+)"', content)
        if not install_dir_match:
            continue

        install_dir = install_dir_match.group(1)
        resolved_dir = library / "steamapps" / "common" / install_dir
        if await resolved_dir.exists():
            return resolved_dir

    raise SteamInstallNotFoundError("Noita Steam installation was not found.")


async def find_noita_executable() -> Path:
    """Return the Noita executable path from the Steam install directory."""
    install_dir = await find_noita_install_dir()
    executable = install_dir / "noita.exe"
    if not await executable.exists():
        raise NoitaExecutableNotFoundError(f"Noita executable was not found at {executable}.")
    return executable
