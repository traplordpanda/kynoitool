from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest
from textual.widgets import Input

from kynoitool.cli import KynoiToolApp
from kynoitool.lib.player_state import HealthState
from kynoitool.lib.service import AppState
from kynoitool.lib.world_state import MaterialShift, WorldStats


@dataclass
class StubService:
    state: AppState
    heal_calls: int = 0
    heal_restart_calls: int = 0
    restart_calls: int = 0
    save_snapshot_calls: int = 0
    load_snapshot_calls: int = 0
    money_calls: list[int] | None = None
    max_hp_values: list[float] | None = None

    def __post_init__(self) -> None:
        if self.max_hp_values is None:
            self.max_hp_values = []
        if self.money_calls is None:
            self.money_calls = []

    async def get_state(self) -> AppState:
        return self.state

    async def heal_to_max(self) -> AppState:
        self.heal_calls += 1
        return self.state

    async def heal_and_restart_or_launch(self) -> AppState:
        self.heal_restart_calls += 1
        return self.state

    async def restart_or_launch(self) -> AppState:
        self.restart_calls += 1
        return self.state

    async def set_max_hp(self, value: float, *, heal: bool = False) -> AppState:
        assert heal is False
        self.max_hp_values.append(value)
        return self.state

    async def increase_money(self, amount: int) -> AppState:
        self.money_calls.append(amount)
        return self.state

    async def save_snapshot(self) -> AppState:
        self.save_snapshot_calls += 1
        return self.state

    async def load_snapshot(self) -> AppState:
        self.load_snapshot_calls += 1
        return self.state


@pytest.mark.asyncio
async def test_textual_app_renders_state() -> None:
    service = StubService(
        state=AppState(
            running=True,
            executable_path="C:/Games/Noita/noita.exe",
            player_xml_path="C:/Users/test/player.xml",
            health=HealthState(hp=200, max_hp=250),
            money=999,
            world_stats=WorldStats(
                world_seed=585109126,
                enemies_killed=950,
                playtime=9231.52,
                playtime_str="2:33:51",
                session_file="20260322-150031_stats.xml",
            ),
            fungal_shifts=(
                MaterialShift(from_material="blood_cold", to_material="poison"),
                MaterialShift(from_material="blood_worm", to_material="poison"),
            ),
            snapshot_available=True,
            snapshot_timestamp=datetime(2026, 3, 22, 19, 30, tzinfo=timezone.utc),
            last_error=None,
        )
    )

    app = KynoiToolApp(service=service, refresh_interval=60.0)
    async with app.run_test() as pilot:
        await pilot.pause()
        assert "Run: Running" in app.query_one("#run-state").render().plain
        assert "HP: 200" in app.query_one("#hp-state").render().plain
        assert "Max: 250" in app.query_one("#max-hp-state").render().plain
        assert "Gold: 999" in app.query_one("#money-state").render().plain
        assert "Seed: 585109126" in app.query_one("#world-seed-state").render().plain
        assert "Kills: 950" in app.query_one("#enemies-killed-state").render().plain
        assert "Time: 2:33:51" in app.query_one("#playtime-state").render().plain
        assert "Snap: Available" in app.query_one("#snapshot-state").render().plain
        assert "Snapshot Time: 2026-03-22 15:30:00" in app.query_one("#snapshot-time-state").render().plain
        assert "blood_cold -> poison" in app.query_one("#fungal-shifts-state").render().plain
        assert "blood_worm -> poison" in app.query_one("#fungal-shifts-state").render().plain


@pytest.mark.asyncio
async def test_apply_max_button_sends_exact_value() -> None:
    service = StubService(
        state=AppState(
            running=False,
            executable_path=None,
            player_xml_path="C:/Users/test/player.xml",
            health=HealthState(hp=100, max_hp=100),
            money=0,
            world_stats=None,
            fungal_shifts=(),
            snapshot_available=False,
            snapshot_timestamp=None,
            last_error=None,
        )
    )

    app = KynoiToolApp(service=service, refresh_interval=60.0)
    async with app.run_test() as pilot:
        await pilot.pause()
        app.query_one("#max-hp-input", Input).value = "12.5"
        app.handle_apply_max()
        await pilot.pause()

    assert service.max_hp_values == [12.5]


@pytest.mark.asyncio
async def test_add_money_button_invokes_service() -> None:
    service = StubService(
        state=AppState(
            running=False,
            executable_path=None,
            player_xml_path="C:/Users/test/player.xml",
            health=HealthState(hp=100, max_hp=100),
            money=50,
            world_stats=None,
            fungal_shifts=(),
            snapshot_available=False,
            snapshot_timestamp=None,
            last_error=None,
        )
    )

    app = KynoiToolApp(service=service, refresh_interval=60.0)
    async with app.run_test() as pilot:
        await pilot.pause()
        app.query_one("#money-input", Input).value = "250"
        app.handle_add_money()
        await pilot.pause()

    assert service.money_calls == [250]


@pytest.mark.asyncio
async def test_save_snapshot_button_invokes_service() -> None:
    service = StubService(
        state=AppState(
            running=False,
            executable_path=None,
            player_xml_path="C:/Users/test/player.xml",
            health=HealthState(hp=100, max_hp=100),
            money=0,
            world_stats=None,
            fungal_shifts=(),
            snapshot_available=False,
            snapshot_timestamp=None,
            last_error=None,
        )
    )

    app = KynoiToolApp(service=service, refresh_interval=60.0)
    async with app.run_test() as pilot:
        await pilot.pause()
        app.handle_save_snapshot()
        await pilot.pause()

    assert service.save_snapshot_calls == 1


@pytest.mark.asyncio
async def test_heal_restart_button_invokes_service() -> None:
    service = StubService(
        state=AppState(
            running=False,
            executable_path=None,
            player_xml_path="C:/Users/test/player.xml",
            health=HealthState(hp=100, max_hp=100),
            money=0,
            world_stats=None,
            fungal_shifts=(),
            snapshot_available=False,
            snapshot_timestamp=None,
            last_error=None,
        )
    )

    app = KynoiToolApp(service=service, refresh_interval=60.0)
    async with app.run_test() as pilot:
        await pilot.pause()
        app.handle_heal_restart()
        await pilot.pause()

    assert service.heal_restart_calls == 1
