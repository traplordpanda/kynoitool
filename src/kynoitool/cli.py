"""Textual CLI for monitoring and managing Noita."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Input, Static

from .lib.service import AppState, NoitaService


class KynoiToolApp(App[None]):
    """Minimal Textual UI for monitoring Noita and editing HP values."""

    CSS = """
    Screen {
        layout: vertical;
    }

    #content {
        height: 1fr;
        padding: 1 2;
    }

    #status-panel {
        height: auto;
        border: round $accent;
        padding: 1 2;
        margin-bottom: 1;
    }

    .status-row {
        height: auto;
        margin-bottom: 1;
    }

    .status-cell {
        width: 1fr;
        margin-right: 2;
    }

    #details {
        height: auto;
    }

    #actions, #set-max-row, #money-row {
        height: auto;
        margin-top: 1;
    }

    Button {
        margin-right: 1;
    }

    Input {
        width: 24;
        margin-right: 1;
    }

    .value {
        margin-bottom: 1;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh", "Refresh"),
    ]

    def __init__(self, service: NoitaService | None = None, *, refresh_interval: float = 2.0) -> None:
        super().__init__()
        self.service = service or NoitaService()
        self.refresh_interval = refresh_interval

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="content"):
            with Vertical(id="status-panel"):
                with Horizontal(classes="status-row"):
                    yield Static("Run: --", id="run-state", classes="value status-cell")
                    yield Static("HP: --", id="hp-state", classes="value status-cell")
                    yield Static("Max: --", id="max-hp-state", classes="value status-cell")
                    yield Static("Gold: --", id="money-state", classes="value status-cell")
                with Horizontal(classes="status-row"):
                    yield Static("Seed: --", id="world-seed-state", classes="value status-cell")
                    yield Static("Kills: --", id="enemies-killed-state", classes="value status-cell")
                    yield Static("Time: --", id="playtime-state", classes="value status-cell")
                    yield Static("Snap: --", id="snapshot-state", classes="value status-cell")
                with Vertical(id="details"):
                    yield Static("Snapshot Time: --", id="snapshot-time-state", classes="value")
                    yield Static("Shifts: --", id="fungal-shifts-state", classes="value")
                    yield Static("Executable: --", id="exe-state", classes="value")
                    yield Static("Player XML: --", id="xml-state", classes="value")
                    yield Static("", id="error-state", classes="value")
            with Horizontal(id="actions"):
                yield Button("Refresh", id="refresh")
                yield Button("Heal To Max", id="heal")
                yield Button("Heal + Restart/Launch", id="heal-restart")
                yield Button("Restart/Launch", id="restart")
                yield Button("Save Snapshot", id="save-snapshot")
                yield Button("Load Snapshot", id="load-snapshot")
            with Horizontal(id="set-max-row"):
                yield Input(placeholder="Set exact max HP", id="max-hp-input")
                yield Button("Apply Max HP", id="apply-max")
            with Horizontal(id="money-row"):
                yield Input(placeholder="Increase money by", id="money-input")
                yield Button("Add Money", id="add-money")
        yield Footer()

    async def on_mount(self) -> None:
        self.set_interval(self.refresh_interval, self.action_refresh)
        await self._refresh_state()

    def action_refresh(self) -> None:
        self.run_worker(self._refresh_state(), exclusive=True, group="state")

    async def _refresh_state(self) -> None:
        try:
            state = await self.service.get_state()
        except Exception as exc:  # noqa: BLE001
            self._apply_error(str(exc))
            return
        self._apply_state(state)

    async def _heal(self) -> None:
        await self._run_action(self.service.heal_to_max)

    async def _heal_and_restart(self) -> None:
        await self._run_action(self.service.heal_and_restart_or_launch)

    async def _restart_or_launch(self) -> None:
        await self._run_action(self.service.restart_or_launch)

    async def _set_max_hp(self, value: float) -> None:
        await self._run_action(lambda: self.service.set_max_hp(value))

    async def _increase_money(self, amount: int) -> None:
        await self._run_action(lambda: self.service.increase_money(amount))

    async def _save_snapshot(self) -> None:
        await self._run_action(self.service.save_snapshot)

    async def _load_snapshot(self) -> None:
        await self._run_action(self.service.load_snapshot)

    async def _run_action(self, operation: Callable[[], Awaitable[AppState]]) -> None:
        try:
            state = await operation()
        except Exception as exc:  # noqa: BLE001
            self._apply_error(str(exc))
            return
        self._apply_state(state)

    def _format_snapshot_timestamp(self, timestamp: datetime | None) -> str:
        if timestamp is None:
            return "--"
        return timestamp.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")

    def _apply_state(self, state: AppState) -> None:
        running_text = "Running" if state.running else "Stopped"
        self.query_one("#run-state", Static).update(f"Run: {running_text}")
        if state.health is None:
            self.query_one("#hp-state", Static).update("HP: --")
            self.query_one("#max-hp-state", Static).update("Max: --")
        else:
            self.query_one("#hp-state", Static).update(f"HP: {state.health.hp:g}")
            self.query_one("#max-hp-state", Static).update(f"Max: {state.health.max_hp:g}")
        self.query_one("#money-state", Static).update(
            f"Gold: {state.money if state.money is not None else '--'}"
        )
        if state.world_stats is None:
            self.query_one("#world-seed-state", Static).update("Seed: --")
            self.query_one("#enemies-killed-state", Static).update("Kills: --")
            self.query_one("#playtime-state", Static).update("Time: --")
        else:
            playtime = state.world_stats.playtime_str or f"{state.world_stats.playtime:.2f}s"
            self.query_one("#world-seed-state", Static).update(
                f"Seed: {state.world_stats.world_seed}"
            )
            self.query_one("#enemies-killed-state", Static).update(
                f"Kills: {state.world_stats.enemies_killed}"
            )
            self.query_one("#playtime-state", Static).update(f"Time: {playtime}")
        self.query_one("#snapshot-state", Static).update(
            f"Snap: {'Available' if state.snapshot_available else 'Missing'}"
        )
        self.query_one("#snapshot-time-state", Static).update(
            f"Snapshot Time: {self._format_snapshot_timestamp(state.snapshot_timestamp)}"
        )
        if state.fungal_shifts:
            shifts = "; ".join(
                f"{shift.from_material} -> {shift.to_material}"
                for shift in state.fungal_shifts
            )
            self.query_one("#fungal-shifts-state", Static).update(f"Shifts: {shifts}")
        else:
            self.query_one("#fungal-shifts-state", Static).update("Shifts: --")
        self.query_one("#exe-state", Static).update(
            f"Executable: {state.executable_path or 'Not found'}"
        )
        self.query_one("#xml-state", Static).update(f"Player XML: {state.player_xml_path}")
        self.query_one("#error-state", Static).update(
            f"Error: {state.last_error}" if state.last_error else ""
        )

    def _apply_error(self, message: str) -> None:
        self.query_one("#error-state", Static).update(f"Error: {message}")

    @on(Button.Pressed, "#refresh")
    def handle_refresh(self) -> None:
        self.action_refresh()

    @on(Button.Pressed, "#heal")
    def handle_heal(self) -> None:
        self.run_worker(self._heal(), exclusive=True, group="actions")

    @on(Button.Pressed, "#heal-restart")
    def handle_heal_restart(self) -> None:
        self.run_worker(self._heal_and_restart(), exclusive=True, group="actions")

    @on(Button.Pressed, "#restart")
    def handle_restart(self) -> None:
        self.run_worker(self._restart_or_launch(), exclusive=True, group="actions")

    @on(Button.Pressed, "#save-snapshot")
    def handle_save_snapshot(self) -> None:
        self.run_worker(self._save_snapshot(), exclusive=True, group="actions")

    @on(Button.Pressed, "#load-snapshot")
    def handle_load_snapshot(self) -> None:
        self.run_worker(self._load_snapshot(), exclusive=True, group="actions")

    @on(Button.Pressed, "#apply-max")
    def handle_apply_max(self) -> None:
        raw_value = self.query_one("#max-hp-input", Input).value.strip()
        if not raw_value:
            self._apply_error("Enter a max HP value before applying.")
            return
        try:
            value = float(raw_value)
        except ValueError:
            self._apply_error(f"Invalid max HP value: {raw_value!r}")
            return
        if value <= 0:
            self._apply_error("Max HP must be greater than zero.")
            return
        self.run_worker(self._set_max_hp(value), exclusive=True, group="actions")

    @on(Button.Pressed, "#add-money")
    def handle_add_money(self) -> None:
        raw_value = self.query_one("#money-input", Input).value.strip()
        if not raw_value:
            self._apply_error("Enter a money amount before applying.")
            return
        try:
            value = int(raw_value)
        except ValueError:
            self._apply_error(f"Invalid money amount: {raw_value!r}")
            return
        if value <= 0:
            self._apply_error("Money increase must be greater than zero.")
            return
        self.run_worker(self._increase_money(value), exclusive=True, group="actions")


def main() -> None:
    """Run the Textual application."""
    KynoiToolApp().run()
