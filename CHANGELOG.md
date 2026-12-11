# Changelog

## 4.1.1 - Unreleased

### Reliability and packaging
- Hardened the C# process bridge with startup diagnostics, JSON response validation, a 30-minute timeout and process-tree termination.
- Added support for a bundled `atlas-engine.exe`, with Python interpreter fallback for development.
- Added an engine health command and protocol version.
- Made local JSON writes atomic with unique temporary files.
- Validated bridge payloads and corrected history handling when history is disabled.
- Added subprocess integration tests for health, scanning, snapshots and structured errors.

### Project readiness
- Separated runtime and development Python dependencies.
- Archived the retired Tkinter and Qt interfaces locally, outside the active repository.
- Added architecture, build, testing and privacy documentation.
- Added contribution, security and community policies.
- Added GitHub issue and pull request templates.
- Added a repeatable Windows release build script and CI workflow.
- Expanded Git ignore rules for generated output, local data and secrets.

### Interface
- No visual changes. The established Atlas 4.1.0 design is intentionally preserved.

## 4.1.0

### Interface Liquid Glass
- Interface migrated to C# + WPF / .NET 10.
- Top bar with macOS-inspired window controls.
- Sidebar with translucent navigation surfaces.
- Windows backdrop effect with opaque fallback.
- Light/dark color tokens, compact typography and refined controls.
- Thin scrollbars, subtle shadows and persistent dark theme.
- WPF desktop application published as a self-contained executable.
- Python engine retained behind a local JSON bridge.

## 3.0.0

### Historical Qt interface
- Replaced the original Tkinter interface with PySide6 / Qt 6.
- Added light/dark themes, navigation, data tables and storage visualizations.
- Retained scanning, favorites, history, snapshots, comparisons and report export.

## 2.1.0
- Added dark theme, collapsible sidebar, folders and map pages.
- Added history snapshots and comparison.
- Added progressive file loading.

## 2.0.0
- Added favorites, insights, local history, snapshot comparison and report export.
