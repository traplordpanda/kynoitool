from __future__ import annotations

from pathlib import Path as SyncPath

from xml.etree import ElementTree as ET

import pytest
from anyio import Path

from kynoitool.lib.errors import (
    DamageModelComponentNotFoundError,
    HealthAttributeError,
    MoneyAttributeError,
    WalletComponentNotFoundError,
)
from kynoitool.lib.player_state import (
    heal_to_max,
    increase_money,
    read_health,
    read_money,
    set_max_hp,
)


@pytest.fixture
def player_xml_copy(tmp_path: SyncPath) -> Path:
    destination = tmp_path / "player.xml"
    destination.write_text(
        (SyncPath(__file__).parent / "data" / "player.xml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return Path(destination)


@pytest.mark.asyncio
async def test_read_health_reads_root_damage_model(player_xml_copy: Path) -> None:
    health = await read_health(player_xml_copy)

    assert health.hp == 100
    assert health.max_hp == 100


@pytest.mark.asyncio
async def test_heal_to_max_updates_hp(player_xml_copy: Path) -> None:
    await set_max_hp(250, player_xml_copy)

    healed = await heal_to_max(player_xml_copy)

    assert healed.hp == 250
    assert healed.max_hp == 250

    tree = ET.fromstring(await player_xml_copy.read_text(encoding="utf-8"))
    damage_model = tree.find("./DamageModelComponent")
    assert damage_model is not None
    assert damage_model.get("hp") == "10.0"
    assert damage_model.get("max_hp") == "10.0"


@pytest.mark.asyncio
async def test_set_max_hp_updates_only_max_hp_by_default(player_xml_copy: Path) -> None:
    updated = await set_max_hp(225, player_xml_copy)

    assert updated.hp == 100
    assert updated.max_hp == 225

    tree = ET.fromstring(await player_xml_copy.read_text(encoding="utf-8"))
    damage_model = tree.find("./DamageModelComponent")
    assert damage_model is not None
    assert damage_model.get("hp") == "4"
    assert damage_model.get("max_hp") == "9.0"


@pytest.mark.asyncio
async def test_set_max_hp_can_heal(player_xml_copy: Path) -> None:
    updated = await set_max_hp(375, player_xml_copy, heal=True)

    assert updated.hp == 375
    assert updated.max_hp == 375


@pytest.mark.asyncio
async def test_read_money_reads_wallet_component(player_xml_copy: Path) -> None:
    money = await read_money(player_xml_copy)

    assert money == 0


@pytest.mark.asyncio
async def test_increase_money_updates_wallet_component(player_xml_copy: Path) -> None:
    money = await increase_money(250, player_xml_copy)

    assert money == 250

    tree = ET.fromstring(await player_xml_copy.read_text(encoding="utf-8"))
    wallet = tree.find("./WalletComponent")
    assert wallet is not None
    assert wallet.get("money") == "250"


@pytest.mark.asyncio
async def test_missing_damage_model_component_raises(tmp_path: SyncPath) -> None:
    player_xml = Path(tmp_path / "player.xml")
    await player_xml.write_text("<Entity></Entity>", encoding="utf-8")

    with pytest.raises(DamageModelComponentNotFoundError):
        await read_health(player_xml)


@pytest.mark.asyncio
async def test_missing_hp_attribute_raises(tmp_path: SyncPath) -> None:
    player_xml = Path(tmp_path / "player.xml")
    await player_xml.write_text(
        '<Entity><DamageModelComponent max_hp="4" /></Entity>',
        encoding="utf-8",
    )

    with pytest.raises(HealthAttributeError):
        await read_health(player_xml)


@pytest.mark.asyncio
async def test_missing_wallet_component_raises(tmp_path: SyncPath) -> None:
    player_xml = Path(tmp_path / "player.xml")
    await player_xml.write_text(
        '<Entity><DamageModelComponent hp="4" max_hp="4" /></Entity>',
        encoding="utf-8",
    )

    with pytest.raises(WalletComponentNotFoundError):
        await read_money(player_xml)


@pytest.mark.asyncio
async def test_invalid_money_attribute_raises(tmp_path: SyncPath) -> None:
    player_xml = Path(tmp_path / "player.xml")
    await player_xml.write_text(
        '<Entity><DamageModelComponent hp="4" max_hp="4" /><WalletComponent money="abc" /></Entity>',
        encoding="utf-8",
    )

    with pytest.raises(MoneyAttributeError):
        await read_money(player_xml)
