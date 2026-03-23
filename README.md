# KynoiTool

`kynoitool` is a Windows-only Noita helper with a Textual TUI. It can detect whether `noita.exe` is running, locate the Steam install, read the active `player.xml`, heal the player to max HP, set max HP, view wallet money, increase wallet money, and restart or launch the game.

## Current Features

- Detect running `noita.exe` processes asynchronously.
- Discover the Noita install from Steam library metadata.
- Read active save data from `%USERPROFILE%\AppData\LocalLow\Nolla_Games_Noita\save00\player.xml`.
- Show current HP, max HP, and money in game-facing units.
- Heal current HP to max HP.
- Set an exact max HP value.
- Increase wallet money by a chosen amount.
- Restart Noita if it is already running, or launch it if it is not.

## Health Units

Noita stores HP values in `player.xml` using quarter-scale values.

- XML `hp="4"` means `100` displayed HP.
- The app converts XML health values by multiplying by `25`.
- Max HP input in the UI uses displayed health units, not raw XML values.

## Requirements

- Windows
- Python 3.12+
- `uv`
- A Steam-installed copy of Noita

## Install

```powershell
uv sync
```

## Run

```powershell
uv run knt
```

## Test

```powershell
uv run pytest
```

## Project Layout

- `src/kynoitool/lib`: reusable async logic for Noita paths, process management, XML parsing, and app orchestration.
- `src/kynoitool/cli.py`: the Textual application entrypoint and UI.
- `tests/data/player.xml`: representative Noita save data fixture.
- `tests/test_player_state.py`: XML parsing and mutation tests.
- `tests/test_service.py`: service orchestration tests.
- `tests/test_cli.py`: Textual app behavior tests.

## Notes

- Steam discovery is the only supported install lookup path right now.
- The active save path is currently the default `save00` location.
- File access can fail while Noita is running because Windows may lock files.

## Developer Docs

See `HACKING.md` for architecture, invariants, and guidance for extending the codebase safely.
