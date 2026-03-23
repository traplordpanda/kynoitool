# Hacking Guide

This document is for contributors changing `kynoitool`. It explains the current architecture, the key invariants, and how to make changes without breaking the app’s model.

## Architecture

The codebase is intentionally split into two layers:

- `src/kynoitool/lib`
  - Pure application logic.
  - No Textual imports.
  - Owns Steam path discovery, process management, XML parsing, and state mutation.
- `src/kynoitool/cli.py`
  - The Textual UI.
  - Consumes `NoitaService`.
  - Should stay thin and avoid direct XML or process logic.

Current library modules:

- `errors.py`
  - Domain-specific exceptions for missing Steam installs, missing XML components, and invalid attribute values.
- `paths.py`
  - Resolves `%USERPROFILE%` save paths.
  - Discovers Steam roots and the Noita install directory.
- `processes.py`
  - Uses `psutil` behind `asyncio.to_thread`.
  - Launches and terminates `noita.exe` asynchronously.
- `player_state.py`
  - Reads and writes `player.xml`.
  - Owns health-unit conversion and wallet parsing.
- `service.py`
  - High-level façade used by the UI.
  - Composes XML mutation, Steam discovery, and process actions into app-friendly operations.

## Data Model Invariants

These rules matter. Keep them consistent if you add features.

- Health values in `player.xml` are not displayed-health values.
- The app-facing health model uses displayed health units.
- Conversion rule:
  - XML health to app health: `ceil(raw_xml_value * 25)`
  - App health to XML health: `displayed_value / 25`
- `AppState.health` is already converted for UI display.
- `WalletComponent.money` is an integer and should stay an integer in the app model.
- The UI should not parse XML directly. All XML reads and writes go through `player_state.py` and `service.py`.

## Async Rules

- Do not use blocking `open()` for repo code that touches Noita files. Use `anyio.Path`.
- Do not call `psutil` directly from UI code.
- Expensive or blocking work belongs in the library layer and should be exposed as async functions.
- In the Textual app, keep button handlers thin and dispatch async work through `run_worker(...)`.

## How To Add Features Safely

Use this workflow for most changes:

1. Decide whether the behavior belongs in the library or the UI.
2. Add or update a focused library function first.
3. Expose the new behavior through `NoitaService`.
4. Wire the UI to the service, not to the lower-level module.
5. Add tests at the lowest sensible layer first, then UI tests if the feature is user-visible.
6. Run `uv run pytest`.

If you are adding a new `player.xml` field:

1. Find the root component that owns the value.
2. Add a parser and validation in `player_state.py`.
3. Add mutation helpers there if the value is writable.
4. Decide whether the service should expose the field directly or compose it into `AppState`.
5. Add fixture-backed tests using `tests/data/player.xml` or a minimal synthetic XML snippet.

If you are adding a new game action:

1. Add the low-level behavior to `player_state.py`, `paths.py`, or `processes.py`.
2. Add one service method in `service.py` that represents the user-facing action.
3. Call that method from the Textual app.

## UI Guidance

The current UI is intentionally simple:

- Status values are rendered from `AppState`.
- Inputs should accept user-facing values, not raw XML values.
- Validation errors should be surfaced in the error status line rather than crashing the worker.

When updating the UI:

- Keep control handlers small.
- Prefer adding one service method per button-level action.
- Avoid leaking path-discovery or XML details into the widget layer.

## Testing Strategy

Tests are split by responsibility:

- `tests/test_player_state.py`
  - XML parsing, conversion, and mutation behavior.
- `tests/test_service.py`
  - Operation ordering and state aggregation.
- `tests/test_cli.py`
  - Basic Textual rendering and action wiring.

Preferred testing style:

- Use `tests/data/player.xml` when the full fixture helps prove correct component lookup.
- Use tiny synthetic XML strings when testing error conditions.
- Mock service collaborators in service tests instead of touching real processes or Steam installs.
- Keep UI tests focused on wiring and display, not internal Textual mechanics.

## Known Boundaries

- Steam discovery is Windows-specific and currently Steam-only.
- The app assumes the default active save path under `save00`.
- Process termination is best-effort because Windows access restrictions can interfere.
- XML writes currently serialize the tree back through `xml.etree.ElementTree`; formatting preservation is not guaranteed.

## Useful Commands

```powershell
uv sync
uv run knt
uv run pytest
```

## When Updating Docs

Update `README.md` when you change:

- user-visible features
- requirements
- startup or test commands
- health or money behavior that affects users

Update this file when you change:

- layer boundaries
- core invariants
- conversion rules
- the preferred implementation workflow
