# Atlas

**Atlas** is a Windows desktop application for understanding local storage usage. It scans folders, finds duplicate files, compares historical snapshots and exports reports.

> Current development target: Windows 10/11 x64 · C# / WPF · .NET 10 · Python analysis engine

## Features

- Folder and file inventory with size and modification metadata.
- Search and exploration of scanned files.
- Storage treemap and largest-file overview.
- Duplicate detection using SHA-256 content hashes.
- Insights for large files, old files, empty folders and scan warnings.
- Local scan history and compressed snapshots.
- Snapshot comparison to identify added, removed and changed files.
- CSV, HTML and PDF report export.
- Local favorites and persistent light/dark appearance.
- Offline interface localization: Portuguese (Brazil), English, Spanish, French, German, Italian, Russian, Simplified Chinese, Japanese, Korean, Arabic and Hebrew.
- Automatic Windows-language detection with a manual language selector in Settings.
- Right-to-left layout support for Arabic and Hebrew.
- CSV, HTML and PDF report labels follow the selected language.

## Privacy

Atlas processes file metadata locally. It does not require an account or cloud service. History and snapshots are stored in `%LOCALAPPDATA%\Atlas`. Reports are written only to the destination selected by the user.

Be careful when sharing exported reports: they may contain personal file names and full local paths. Read [Privacy](docs/PRIVACY.md).

## Download

Download `Atlas-Windows-x64.zip` from the repository's **Releases** page and extract the entire archive into one folder. It contains:
- `Atlas.exe`: self-contained WPF desktop client.
- `engine/atlas-engine.exe`: bundled Python analysis engine.

Keep the `engine` folder beside `Atlas.exe`. The packaged release runs without a separate Python installation.

## Run from source

Requirements:
- Windows 10/11 x64.
- .NET 10 SDK.
- Python 3.10+ for development mode.

```powershell
git clone <repository-url>
cd Atlas
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
dotnet run --project .\desktop\Atlas.Desktop.csproj
```

For development, the WPF app invokes `atlas_bridge.py` through the Python interpreter. Set `ATLAS_PYTHON` if your interpreter is not available as `python`.

## Build a release

On Windows with .NET 10 SDK and Python 3.10+:

```powershell
.\scripts\build-release.ps1
```

The output is created in `dist/`. See [Building](docs/BUILDING.md).

## Run tests

```powershell
python -m compileall -q atlas_bridge.py core reports tests
python -m unittest discover -s tests -v
ruff check atlas_bridge.py core reports tests
dotnet build .\desktop\Atlas.Desktop.csproj -c Release
```

See [Testing](docs/TESTING.md).

## Architecture

- **Desktop:** C# / WPF on .NET 10.
- **Engine:** Python standard library plus ReportLab for PDF export.
- **Bridge:** local JSON request/response over standard input/output.
- **Core:** scanner, duplicate detection, snapshots and treemap calculations.
- **Reports:** CSV, HTML and PDF exporters.

See [Architecture](docs/ARCHITECTURE.md).

## Contributing

Bug reports, feature suggestions and pull requests are welcome. Please read [CONTRIBUTING](CONTRIBUTING.md) before submitting changes. Security issues should be reported privately as described in [SECURITY](SECURITY.md).
