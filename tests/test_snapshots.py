from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path as SyncPath

import pytest
from anyio import Path

from kynoitool.lib.errors import SnapshotNotFoundError
from kynoitool.lib.snapshots import (
    get_snapshot_timestamp,
    load_snapshot,
    save_snapshot,
    snapshot_exists,
)


async def _write_text(path: Path, content: str) -> None:
    await path.parent.mkdir(parents=True, exist_ok=True)
    await path.write_text(content, encoding="utf-8")


@pytest.mark.asyncio
async def test_save_snapshot_copies_save_tree(tmp_path: SyncPath) -> None:
    save_dir = Path(tmp_path / "save00")
    snapshot_dir = Path(tmp_path / "cache" / "save00")
    await _write_text(save_dir / "player.xml", "<player />")
    await _write_text(save_dir / "nested" / "flags.txt", "abc")

    await save_snapshot(save_dir, snapshot_dir)

    assert await snapshot_exists(snapshot_dir) is True
    timestamp = await get_snapshot_timestamp(snapshot_dir)
    assert timestamp is not None
    assert timestamp.tzinfo is not None
    assert await (snapshot_dir / "player.xml").read_text(encoding="utf-8") == "<player />"
    assert await (snapshot_dir / "nested" / "flags.txt").read_text(encoding="utf-8") == "abc"


@pytest.mark.asyncio
async def test_load_snapshot_replaces_current_save(tmp_path: SyncPath) -> None:
    save_dir = Path(tmp_path / "save00")
    snapshot_dir = Path(tmp_path / "cache" / "save00")
    await _write_text(save_dir / "player.xml", "live")
    await _write_text(snapshot_dir / "player.xml", "snapshot")
    await _write_text(snapshot_dir / "mods" / "state.txt", "restored")

    await load_snapshot(save_dir, snapshot_dir)

    assert await (save_dir / "player.xml").read_text(encoding="utf-8") == "snapshot"
    assert await (save_dir / "mods" / "state.txt").read_text(encoding="utf-8") == "restored"


@pytest.mark.asyncio
async def test_load_snapshot_requires_existing_snapshot(tmp_path: SyncPath) -> None:
    save_dir = Path(tmp_path / "save00")
    snapshot_dir = Path(tmp_path / "cache" / "save00")

    with pytest.raises(SnapshotNotFoundError):
        await load_snapshot(save_dir, snapshot_dir)


@pytest.mark.asyncio
async def test_get_snapshot_timestamp_returns_none_without_metadata(tmp_path: SyncPath) -> None:
    snapshot_dir = Path(tmp_path / "cache" / "save00")
    await _write_text(snapshot_dir / "player.xml", "<player />")

    assert await get_snapshot_timestamp(snapshot_dir) is None
