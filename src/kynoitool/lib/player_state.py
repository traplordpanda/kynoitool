"""Read and update the active Noita player XML."""

from __future__ import annotations

from dataclasses import dataclass
import math
from xml.etree import ElementTree as ET

from anyio import Path

from .errors import (
    DamageModelComponentNotFoundError,
    HealthAttributeError,
    MoneyAttributeError,
    WalletComponentNotFoundError,
)
from .paths import get_default_player_xml_path

HEALTH_SCALE = 25.0


@dataclass(slots=True, frozen=True)
class HealthState:
    hp: int
    max_hp: int


@dataclass(slots=True, frozen=True)
class PlayerState:
    health: HealthState
    money: int


def _parse_health(value: str | None, attribute_name: str) -> float:
    if value is None:
        raise HealthAttributeError(f"Missing '{attribute_name}' attribute in DamageModelComponent.")
    try:
        return float(value)
    except ValueError as exc:
        raise HealthAttributeError(f"Invalid '{attribute_name}' attribute value: {value!r}.") from exc


def _get_damage_model_component(root: ET.Element) -> ET.Element:
    component = root.find("./DamageModelComponent")
    if component is None:
        raise DamageModelComponentNotFoundError("Root DamageModelComponent was not found in player.xml.")
    return component


def _get_wallet_component(root: ET.Element) -> ET.Element:
    component = root.find("./WalletComponent")
    if component is None:
        raise WalletComponentNotFoundError("Root WalletComponent was not found in player.xml.")
    return component


def _xml_health_to_display(value: float) -> int:
    return math.ceil(value * HEALTH_SCALE)


def _display_health_to_xml(value: float) -> float:
    return value / HEALTH_SCALE


def _parse_money(value: str | None) -> int:
    if value is None:
        raise MoneyAttributeError("Missing 'money' attribute in WalletComponent.")
    try:
        return int(value)
    except ValueError as exc:
        raise MoneyAttributeError(f"Invalid 'money' attribute value: {value!r}.") from exc


async def _read_tree(player_xml_path: Path | None = None) -> ET.ElementTree:
    path = player_xml_path or get_default_player_xml_path()
    content = await path.read_text(encoding="utf-8", errors="ignore")
    return ET.ElementTree(ET.fromstring(content))


async def _write_tree(tree: ET.ElementTree, player_xml_path: Path | None = None) -> None:
    path = player_xml_path or get_default_player_xml_path()
    xml_text = ET.tostring(tree.getroot(), encoding="unicode")
    await path.write_text(xml_text, encoding="utf-8")


async def read_health(player_xml_path: Path | None = None) -> HealthState:
    """Read hp and max_hp from the root player DamageModelComponent."""
    tree = await _read_tree(player_xml_path)
    component = _get_damage_model_component(tree.getroot())
    hp = _parse_health(component.get("hp"), "hp")
    max_hp = _parse_health(component.get("max_hp"), "max_hp")
    return HealthState(
        hp=_xml_health_to_display(hp),
        max_hp=_xml_health_to_display(max_hp),
    )


async def read_money(player_xml_path: Path | None = None) -> int:
    """Read the player's current money from WalletComponent."""
    tree = await _read_tree(player_xml_path)
    component = _get_wallet_component(tree.getroot())
    return _parse_money(component.get("money"))


async def read_player_state(player_xml_path: Path | None = None) -> PlayerState:
    """Read the player health and wallet state from player.xml."""
    tree = await _read_tree(player_xml_path)
    root = tree.getroot()
    damage_model = _get_damage_model_component(root)
    wallet = _get_wallet_component(root)
    hp = _parse_health(damage_model.get("hp"), "hp")
    max_hp = _parse_health(damage_model.get("max_hp"), "max_hp")
    money = _parse_money(wallet.get("money"))
    return PlayerState(
        health=HealthState(
            hp=_xml_health_to_display(hp),
            max_hp=_xml_health_to_display(max_hp),
        ),
        money=money,
    )


async def heal_to_max(player_xml_path: Path | None = None) -> HealthState:
    """Set hp to max_hp and persist the updated player XML."""
    tree = await _read_tree(player_xml_path)
    component = _get_damage_model_component(tree.getroot())
    max_hp = _parse_health(component.get("max_hp"), "max_hp")
    component.set("hp", str(max_hp))
    await _write_tree(tree, player_xml_path)
    display_max = _xml_health_to_display(max_hp)
    return HealthState(hp=display_max, max_hp=display_max)


async def set_max_hp(value: float, player_xml_path: Path | None = None, *, heal: bool = False) -> HealthState:
    """Update max_hp and optionally heal current hp to match it."""
    tree = await _read_tree(player_xml_path)
    component = _get_damage_model_component(tree.getroot())
    hp = _parse_health(component.get("hp"), "hp")
    xml_value = _display_health_to_xml(value)
    component.set("max_hp", str(xml_value))
    if heal:
        component.set("hp", str(xml_value))
    await _write_tree(tree, player_xml_path)
    return HealthState(
        hp=_xml_health_to_display(xml_value if heal else hp),
        max_hp=_xml_health_to_display(xml_value),
    )


async def increase_money(amount: int, player_xml_path: Path | None = None) -> int:
    """Increase wallet money by the given amount and return the updated total."""
    tree = await _read_tree(player_xml_path)
    component = _get_wallet_component(tree.getroot())
    current_money = _parse_money(component.get("money"))
    updated_money = current_money + amount
    component.set("money", str(updated_money))
    await _write_tree(tree, player_xml_path)
    return updated_money
