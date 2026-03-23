"""Single-slot snapshot support for the active Noita save."""

from __future__ import annotations

from datetime import datetime, timezone

from anyio import Path

from .errors import SnapshotNotFoundError


def _timestamp_path(snapshot_dir: Path) -> Path:
    return snapshot_dir.parent / f"{snapshot_dir.name}.timestamp"


async def _copy_tree(source: Path, destination: Path) -> None:
    if await source.is_dir():
        await destination.mkdir(parents=True, exist_ok=True)
        async for child in source.iterdir():
            await _copy_tree(child, destination / child.name)
        return

    await destination.parent.mkdir(parents=True, exist_ok=True)
    await destination.write_bytes(await source.read_bytes())


async def _remove_tree(path: Path) -> None:
    if not await path.exists():
        return
    if await path.is_dir():
        async for child in path.iterdir():
            await _remove_tree(child)
        await path.rmdir()
        return
    await path.unlink()


async def snapshot_exists(snapshot_dir: Path) -> bool:
    """Return whether the single snapshot currently exists."""
    return await snapshot_dir.exists()


async def get_snapshot_timestamp(snapshot_dir: Path) -> datetime | None:
    """Return when the snapshot was created, if metadata is available."""
    timestamp_path = _timestamp_path(snapshot_dir)
    if not await timestamp_path.exists():
        return None

    raw_timestamp = (await timestamp_path.read_text(encoding="utf-8")).strip()
    if not raw_timestamp:
        return None
    return datetime.fromisoformat(raw_timestamp)


async def save_snapshot(save_dir: Path, snapshot_dir: Path) -> None:
    """Copy the current save00 tree into the snapshot slot."""
    await _remove_tree(snapshot_dir)
    await _copy_tree(save_dir, snapshot_dir)
    timestamp = datetime.now(timezone.utc).isoformat()
    timestamp_path = _timestamp_path(snapshot_dir)
    await timestamp_path.parent.mkdir(parents=True, exist_ok=True)
    await timestamp_path.write_text(timestamp, encoding="utf-8")


async def load_snapshot(save_dir: Path, snapshot_dir: Path) -> None:
    """Replace the active save00 tree with the saved snapshot."""
    if not await snapshot_dir.exists():
        raise SnapshotNotFoundError(f"Snapshot was not found at {snapshot_dir}.")

    await _remove_tree(save_dir)
    await _copy_tree(snapshot_dir, save_dir)
