"""Resolve and parse the latest Noita stats session XML."""

from __future__ import annotations

from dataclasses import dataclass
from xml.etree import ElementTree as ET

from anyio import Path

from .errors import WorldStatsError, WorldStatsNotFoundError
from .paths import get_stats_sessions_dir, get_world_state_xml_path


@dataclass(slots=True, frozen=True)
class WorldStats:
    world_seed: int
    enemies_killed: int
    playtime: float
    playtime_str: str | None
    session_file: str


@dataclass(slots=True, frozen=True)
class MaterialShift:
    from_material: str
    to_material: str


async def find_latest_stats_session(stats_sessions_dir: Path | None = None) -> Path:
    """Return the lexicographically latest `*_stats.xml` session file."""
    sessions_dir = stats_sessions_dir or get_stats_sessions_dir()
    if not await sessions_dir.exists():
        raise WorldStatsNotFoundError(f"Stats sessions directory was not found at {sessions_dir}.")

    candidates: list[Path] = []
    async for child in sessions_dir.iterdir():
        if await child.is_file() and child.name.endswith("_stats.xml"):
            candidates.append(child)

    if not candidates:
        raise WorldStatsNotFoundError(f"No stats session files were found in {sessions_dir}.")

    return max(candidates, key=lambda path: path.name)


def _parse_required_int(stats: ET.Element, attribute_name: str) -> int:
    value = stats.get(attribute_name)
    if value is None:
        raise WorldStatsError(f"Missing '{attribute_name}' in stats session XML.")
    try:
        return int(value)
    except ValueError as exc:
        raise WorldStatsError(f"Invalid integer value for '{attribute_name}': {value!r}.") from exc


def _parse_required_float(stats: ET.Element, attribute_name: str) -> float:
    value = stats.get(attribute_name)
    if value is None:
        raise WorldStatsError(f"Missing '{attribute_name}' in stats session XML.")
    try:
        return float(value)
    except ValueError as exc:
        raise WorldStatsError(f"Invalid float value for '{attribute_name}': {value!r}.") from exc


async def read_world_stats(stats_file: Path | None = None, *, stats_sessions_dir: Path | None = None) -> WorldStats:
    """Parse the latest stats session file, or a provided stats file."""
    resolved_file = stats_file or await find_latest_stats_session(stats_sessions_dir)
    root = ET.fromstring(await resolved_file.read_text(encoding="utf-8", errors="ignore"))
    stats = root.find("./stats")
    if stats is None:
        raise WorldStatsError("Top-level <stats> element was not found in the stats session XML.")

    return WorldStats(
        world_seed=_parse_required_int(stats, "world_seed"),
        enemies_killed=_parse_required_int(stats, "enemies_killed"),
        playtime=_parse_required_float(stats, "playtime"),
        playtime_str=stats.get("playtime_str"),
        session_file=resolved_file.name,
    )


async def read_changed_materials(world_state_file: Path | None = None) -> tuple[MaterialShift, ...]:
    """Parse fungal shift history from world_state.xml changed_materials."""
    resolved_file = world_state_file or get_world_state_xml_path()
    root = ET.fromstring(await resolved_file.read_text(encoding="utf-8", errors="ignore"))
    changed_materials = root.find("./WorldStateComponent/changed_materials")
    if changed_materials is None:
        return ()

    values = [
        (element.text or "").strip()
        for element in changed_materials.findall("./string")
        if (element.text or "").strip()
    ]
    if len(values) % 2 != 0:
        raise WorldStatsError("changed_materials must contain an even number of material entries.")

    shifts = []
    for index in range(0, len(values), 2):
        shifts.append(MaterialShift(from_material=values[index], to_material=values[index + 1]))
    return tuple(shifts)
