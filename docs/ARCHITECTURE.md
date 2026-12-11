# Atlas architecture

## Current product

Atlas is a Windows desktop storage explorer. The supported desktop client is C# / WPF on .NET 10. The analysis engine is Python and communicates with the desktop client through a local, one-request/one-response JSON process.

The previous Tkinter and Qt interfaces are historical code. They are not the supported application entry point and are not included in release builds.

## Runtime layout

- `desktop/`: WPF application, navigation, data models and process bridge.
- `atlas_bridge.py`: JSON protocol entry point for the engine.
- `core/`: filesystem scanning, duplicate detection, snapshots and treemap calculations.
- `reports/`: CSV, HTML and PDF exporters.
- `assets/`: application icon assets.
- `tests/`: Python unit and integration tests.
- `scripts/`: repeatable build and release scripts.
- `docs/`: developer and product documentation.

## JSON protocol

The client starts the bundled `engine/atlas-engine.exe` when present. For development, it can fall back to `python atlas_bridge.py`. The executable can be overridden with `ATLAS_ENGINE`; the Python executable can be overridden with `ATLAS_PYTHON`.

The client writes one JSON object to standard input. The engine writes exactly one JSON object to standard output:

```json
{"ok": true, "data": {}}
```

or

```json
{"ok": false, "error": "Human-readable message", "type": "ValueError"}
```

Protocol version is returned by the `health` command. Keep stdout reserved for the protocol; diagnostics belong on stderr.

## Local data

User data is stored under `%LOCALAPPDATA%\Atlas`. This includes preferences, history and compressed snapshots. The engine must not upload scanned paths or file metadata to external services.

## Failure boundaries

- The desktop client owns process startup, timeout, cancellation token propagation and JSON validation.
- The Python engine validates command payloads and returns structured errors.
- File access errors are reported as scan warnings rather than crashing a scan where possible.
- Exporters must escape HTML and neutralize spreadsheet formula injection.

## Release

Run `scripts/build-release.ps1` on Windows with .NET 10 SDK and Python 3.10+ installed. The script creates a self-contained WPF application and a bundled Python engine under `dist/`.
