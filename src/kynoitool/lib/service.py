"""High-level service layer consumed by the CLI application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from anyio import Path

from .paths import (
    find_noita_executable,
    get_default_player_xml_path,
    get_default_save_dir,
    get_snapshot_dir,
    get_world_state_xml_path,
)
from .player_state import HealthState, heal_to_max, increase_money, read_player_state, set_max_hp
from .processes import is_noita_running, restart_or_launch_noita
from .snapshots import get_snapshot_timestamp, load_snapshot, save_snapshot, snapshot_exists
from .world_state import MaterialShift, WorldStats, read_changed_materials, read_world_stats


@dataclass(slots=True, frozen=True)
class AppState:
    running: bool
    executable_path: str | None
    player_xml_path: str
    health: HealthState | None
    money: int | None
    world_stats: WorldStats | None
    fungal_shifts: tuple[MaterialShift, ...]
    snapshot_available: bool
    snapshot_timestamp: datetime | None
    last_error: str | None = None


class NoitaService:
    """Application-facing orchestration for process and save management."""

    def __init__(
        self,
        player_xml_path: Path | None = None,
        save_dir: Path | None = None,
        stats_sessions_dir: Path | None = None,
        world_state_path: Path | None = None,
        snapshot_dir: Path | None = None,
    ) -> None:
        self._player_xml_path = player_xml_path or get_default_player_xml_path()
        self._save_dir = save_dir or get_default_save_dir()
        self._stats_sessions_dir = stats_sessions_dir or (self._save_dir / "stats" / "sessions")
        self._world_state_path = world_state_path or get_world_state_xml_path()
        self._snapshot_dir = snapshot_dir or get_snapshot_dir()

    @property
    def player_xml_path(self) -> Path:
        return self._player_xml_path

    @property
    def save_dir(self) -> Path:
        return self._save_dir

    @property
    def snapshot_dir(self) -> Path:
        return self._snapshot_dir

    @property
    def stats_sessions_dir(self) -> Path:
        return self._stats_sessions_dir

    @property
    def world_state_path(self) -> Path:
        return self._world_state_path

    async def get_state(self) -> AppState:
        running = await is_noita_running()
        health = None
        money = None
        world_stats = None
        fungal_shifts: tuple[MaterialShift, ...] = ()
        has_snapshot = await snapshot_exists(self._snapshot_dir)
        snapshot_timestamp = await get_snapshot_timestamp(self._snapshot_dir)
        state_error: str | None = None
        executable_path: str | None = None

        try:
            player_state = await read_player_state(self._player_xml_path)
            health = player_state.health
            money = player_state.money
        except Exception as exc:  # noqa: BLE001
            state_error = str(exc)

        try:
            world_stats = await read_world_stats(stats_sessions_dir=self._stats_sessions_dir)
        except Exception as exc:  # noqa: BLE001
            if state_error is None:
                state_error = str(exc)

        try:
            fungal_shifts = await read_changed_materials(self._world_state_path)
        except Exception as exc:  # noqa: BLE001
            if state_error is None:
                state_error = str(exc)

        try:
            executable_path = str(await find_noita_executable())
        except Exception as exc:  # noqa: BLE001
            state_error = str(exc) if state_error is None else state_error

        return AppState(
            running=running,
            executable_path=executable_path,
            player_xml_path=str(self._player_xml_path),
            health=health,
            money=money,
            world_stats=world_stats,
            fungal_shifts=fungal_shifts,
            snapshot_available=has_snapshot,
            snapshot_timestamp=snapshot_timestamp,
            last_error=state_error,
        )

    async def heal_and_restart_or_launch(self) -> AppState:
        await heal_to_max(self._player_xml_path)
        executable = await find_noita_executable()
        await restart_or_launch_noita(executable)
        return await self.get_state()

    async def restart_or_launch(self) -> AppState:
        executable = await find_noita_executable()
        await restart_or_launch_noita(executable)
        return await self.get_state()

    async def set_max_hp(self, value: float, *, heal: bool = False) -> AppState:
        await set_max_hp(value, self._player_xml_path, heal=heal)
        return await self.get_state()

    async def heal_to_max(self) -> AppState:
        await heal_to_max(self._player_xml_path)
        return await self.get_state()

    async def increase_money(self, amount: int) -> AppState:
        await increase_money(amount, self._player_xml_path)
        return await self.get_state()

    async def save_snapshot(self) -> AppState:
        await save_snapshot(self._save_dir, self._snapshot_dir)
        return await self.get_state()

    async def load_snapshot(self) -> AppState:
        await load_snapshot(self._save_dir, self._snapshot_dir)
        return await self.get_state()
