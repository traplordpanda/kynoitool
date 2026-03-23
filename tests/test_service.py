from __future__ import annotations

from datetime import datetime, timezone

import pytest
from anyio import Path

from kynoitool.lib.player_state import HealthState, PlayerState
from kynoitool.lib.service import NoitaService
from kynoitool.lib.world_state import MaterialShift, WorldStats


@pytest.mark.asyncio
async def test_heal_and_restart_or_launch_orders_operations(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, object]] = []

    async def fake_heal(player_xml_path: Path) -> HealthState:
        calls.append(("heal", player_xml_path))
        return HealthState(hp=10.0, max_hp=10.0)

    async def fake_find_executable() -> Path:
        calls.append(("find_executable", None))
        return Path("C:/Games/Noita/noita.exe")

    async def fake_restart(executable: Path) -> bool:
        calls.append(("restart", executable))
        return True

    async def fake_get_state(self: NoitaService):
        calls.append(("state", None))
        return "sentinel-state"

    monkeypatch.setattr("kynoitool.lib.service.heal_to_max", fake_heal)
    monkeypatch.setattr("kynoitool.lib.service.find_noita_executable", fake_find_executable)
    monkeypatch.setattr("kynoitool.lib.service.restart_or_launch_noita", fake_restart)
    monkeypatch.setattr(NoitaService, "get_state", fake_get_state)

    service = NoitaService(player_xml_path=Path("C:/Users/test/player.xml"))
    state = await service.heal_and_restart_or_launch()

    assert state == "sentinel-state"
    assert calls == [
        ("heal", Path("C:/Users/test/player.xml")),
        ("find_executable", None),
        ("restart", Path("C:/Games/Noita/noita.exe")),
        ("state", None),
    ]


@pytest.mark.asyncio
async def test_get_state_collects_health_and_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_running() -> bool:
        return False

    async def fake_read_player_state(player_xml_path: Path) -> PlayerState:
        return PlayerState(
            health=HealthState(hp=125, max_hp=300),
            money=450,
        )

    async def fake_find_executable() -> Path:
        return Path("C:/Games/Noita/noita.exe")

    async def fake_snapshot_exists(snapshot_dir: Path) -> bool:
        return True

    async def fake_get_snapshot_timestamp(snapshot_dir: Path) -> datetime:
        return datetime(2026, 3, 22, 19, 30, tzinfo=timezone.utc)

    async def fake_read_world_stats(
        stats_file: Path | None = None,
        *,
        stats_sessions_dir: Path | None = None,
    ) -> WorldStats:
        return WorldStats(
            world_seed=585109126,
            enemies_killed=950,
            playtime=9231.52,
            playtime_str="2:33:51",
            session_file="20260322-150031_stats.xml",
        )

    async def fake_read_changed_materials(world_state_file: Path | None = None) -> tuple[MaterialShift, ...]:
        return (
            MaterialShift(from_material="blood_cold", to_material="poison"),
            MaterialShift(from_material="blood_worm", to_material="poison"),
        )

    monkeypatch.setattr("kynoitool.lib.service.is_noita_running", fake_running)
    monkeypatch.setattr("kynoitool.lib.service.read_player_state", fake_read_player_state)
    monkeypatch.setattr("kynoitool.lib.service.read_world_stats", fake_read_world_stats)
    monkeypatch.setattr("kynoitool.lib.service.read_changed_materials", fake_read_changed_materials)
    monkeypatch.setattr("kynoitool.lib.service.find_noita_executable", fake_find_executable)
    monkeypatch.setattr("kynoitool.lib.service.snapshot_exists", fake_snapshot_exists)
    monkeypatch.setattr("kynoitool.lib.service.get_snapshot_timestamp", fake_get_snapshot_timestamp)

    service = NoitaService(player_xml_path=Path("C:/Users/test/player.xml"))
    state = await service.get_state()

    assert state.running is False
    assert state.health == HealthState(hp=125, max_hp=300)
    assert state.money == 450
    assert state.world_stats == WorldStats(
        world_seed=585109126,
        enemies_killed=950,
        playtime=9231.52,
        playtime_str="2:33:51",
        session_file="20260322-150031_stats.xml",
    )
    assert state.fungal_shifts == (
        MaterialShift(from_material="blood_cold", to_material="poison"),
        MaterialShift(from_material="blood_worm", to_material="poison"),
    )
    assert state.snapshot_available is True
    assert state.snapshot_timestamp == datetime(2026, 3, 22, 19, 30, tzinfo=timezone.utc)
    assert state.executable_path == str(Path("C:/Games/Noita/noita.exe"))
    assert state.last_error is None


@pytest.mark.asyncio
async def test_save_snapshot_delegates_to_snapshot_layer(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, Path, Path] | tuple[str, None, None]] = []

    async def fake_save_snapshot(save_dir: Path, snapshot_dir: Path) -> None:
        calls.append(("save", save_dir, snapshot_dir))

    async def fake_get_state(self: NoitaService):
        calls.append(("state", None, None))
        return "saved-state"

    monkeypatch.setattr("kynoitool.lib.service.save_snapshot", fake_save_snapshot)
    monkeypatch.setattr(NoitaService, "get_state", fake_get_state)

    service = NoitaService(
        player_xml_path=Path("C:/Users/test/AppData/LocalLow/Nolla_Games_Noita/save00/player.xml"),
        save_dir=Path("C:/Users/test/AppData/LocalLow/Nolla_Games_Noita/save00"),
        snapshot_dir=Path("C:/Users/test/AppData/Local/kynoitool/snapshots/save00"),
    )
    state = await service.save_snapshot()

    assert state == "saved-state"
    assert calls == [
        (
            "save",
            Path("C:/Users/test/AppData/LocalLow/Nolla_Games_Noita/save00"),
            Path("C:/Users/test/AppData/Local/kynoitool/snapshots/save00"),
        ),
        ("state", None, None),
    ]
