from __future__ import annotations

from pathlib import Path as SyncPath

import pytest
from anyio import Path

from kynoitool.lib.errors import WorldStatsError, WorldStatsNotFoundError
from kynoitool.lib.world_state import MaterialShift, find_latest_stats_session, read_changed_materials, read_world_stats


@pytest.mark.asyncio
async def test_read_world_stats_parses_fixture() -> None:
    stats = await read_world_stats(
        Path(SyncPath(__file__).parent / "data" / "20260322-150031_stats.xml")
    )

    assert stats.world_seed == 585109126
    assert stats.enemies_killed == 950
    assert stats.playtime == 9231.52
    assert stats.playtime_str == "2:33:51"
    assert stats.session_file == "20260322-150031_stats.xml"


@pytest.mark.asyncio
async def test_read_changed_materials_parses_fixture() -> None:
    shifts = await read_changed_materials(
        Path(SyncPath(__file__).parent / "data" / "world_state.xml")
    )

    assert shifts == (
        MaterialShift(from_material="blood_cold", to_material="poison"),
        MaterialShift(from_material="blood_worm", to_material="poison"),
    )


@pytest.mark.asyncio
async def test_find_latest_stats_session_uses_latest_name(tmp_path: SyncPath) -> None:
    sessions_dir = Path(tmp_path / "sessions")
    await sessions_dir.mkdir(parents=True, exist_ok=True)
    await (sessions_dir / "20260322-150031_stats.xml").write_text("<Stats />", encoding="utf-8")
    await (sessions_dir / "20260322-193700_stats.xml").write_text("<Stats />", encoding="utf-8")

    latest = await find_latest_stats_session(sessions_dir)

    assert latest.name == "20260322-193700_stats.xml"


@pytest.mark.asyncio
async def test_find_latest_stats_session_requires_files(tmp_path: SyncPath) -> None:
    sessions_dir = Path(tmp_path / "sessions")
    await sessions_dir.mkdir(parents=True, exist_ok=True)

    with pytest.raises(WorldStatsNotFoundError):
        await find_latest_stats_session(sessions_dir)


@pytest.mark.asyncio
async def test_read_world_stats_requires_stats_element(tmp_path: SyncPath) -> None:
    stats_file = Path(tmp_path / "broken_stats.xml")
    await stats_file.write_text("<Stats></Stats>", encoding="utf-8")

    with pytest.raises(WorldStatsError):
        await read_world_stats(stats_file)


@pytest.mark.asyncio
async def test_read_changed_materials_requires_even_pairs(tmp_path: SyncPath) -> None:
    world_state_file = Path(tmp_path / "world_state.xml")
    await world_state_file.write_text(
        "<Entity><WorldStateComponent><changed_materials><string>water</string></changed_materials></WorldStateComponent></Entity>",
        encoding="utf-8",
    )

    with pytest.raises(WorldStatsError):
        await read_changed_materials(world_state_file)
