"""Async process helpers for managing Noita."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

import psutil
from anyio import Path

PROCESS_NAME = "noita.exe"


async def _find_noita_processes() -> list[psutil.Process]:
    def _collect() -> list[psutil.Process]:
        matches: list[psutil.Process] = []
        for proc in psutil.process_iter(["name"]):
            try:
                name = proc.info.get("name")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            if isinstance(name, str) and name.lower() == PROCESS_NAME:
                matches.append(proc)
        return matches

    return await asyncio.to_thread(_collect)


async def is_noita_running() -> bool:
    """Return whether any Noita process is currently running."""
    return bool(await _find_noita_processes())


async def terminate_noita(timeout: float = 10.0) -> int:
    """Terminate running Noita processes and wait for them to exit."""
    processes = await _find_noita_processes()
    if not processes:
        return 0

    def _terminate(procs: Sequence[psutil.Process]) -> int:
        terminated = 0
        alive: list[psutil.Process] = []
        for proc in procs:
            try:
                proc.terminate()
                alive.append(proc)
                terminated += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
                continue

        _, remaining = psutil.wait_procs(alive, timeout=timeout)
        for proc in remaining:
            try:
                proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
                continue
        return terminated

    return await asyncio.to_thread(_terminate, processes)


async def launch_noita(executable: Path) -> asyncio.subprocess.Process:
    """Launch Noita without blocking the TUI event loop."""
    return await asyncio.create_subprocess_exec(
        str(executable),
        cwd=str(executable.parent),
    )


async def restart_or_launch_noita(executable: Path) -> bool:
    """Restart Noita if running, otherwise just launch it.

    Returns True if a restart occurred, False if this was a cold launch.
    """
    was_running = await is_noita_running()
    if was_running:
        await terminate_noita()
        await asyncio.sleep(0.5)
    await launch_noita(executable)
    return was_running
