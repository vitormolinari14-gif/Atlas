# Building Atlas

## Requirements

- Windows 10/11 x64.
- .NET 10 SDK.
- Python 3.10 or newer.
- PowerShell 5.1 or PowerShell 7.
- Internet access for installing Python build dependencies on a clean development machine.

## Development setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt
dotnet restore .\desktop\Atlas.Desktop.csproj
dotnet build .\desktop\Atlas.Desktop.csproj -c Release
```

For local development, the WPF client can use the installed Python interpreter. Set `ATLAS_PYTHON` if the interpreter is not named `python` or is not on PATH.

## Create a distributable build

```powershell
.\scripts\build-release.ps1
```

The runnable output is placed in `dist/`:
- `Atlas.exe`: self-contained WPF application.
- `engine\atlas-engine.exe`: bundled Python analysis engine.

The script also creates `artifacts/Atlas-Windows-x64.zip`, the archive to attach to a GitHub Release. Extract the complete archive and keep the `engine` folder beside `Atlas.exe`. The distributable does not require Python to be installed on the target computer.

## Manual build

```powershell
python -m PyInstaller --noconfirm --clean --onefile --name atlas-engine --distpath .\dist\engine --workpath .\build\pyinstaller --specpath .\build .\atlas_bridge.py
dotnet publish .\desktop\Atlas.Desktop.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o .\dist
```
