# Testing Atlas

## Python tests

Run all supported unit and integration tests from the repository root:

```powershell
python -m compileall -q atlas_bridge.py core reports tests
python -m unittest discover -s tests -v
```

The integration tests launch the JSON bridge as a subprocess and use temporary directories for user data. They must not touch the developer's real `%LOCALAPPDATA%\Atlas` data.

## Static checks

```powershell
ruff check atlas_bridge.py core reports tests
pip-audit -r requirements.txt
```

## .NET build

```powershell
dotnet build .\desktop\Atlas.Desktop.csproj -c Release
```

## Release verification

Run `scripts/build-release.ps1`, then test the output on a clean Windows account or virtual machine:
1. Confirm Atlas starts without Python installed.
2. Scan a temporary directory containing nested folders and files.
3. Run duplicate detection.
4. Export CSV, HTML and PDF.
5. Restart Atlas and confirm history remains available.
6. Confirm the application works without administrator privileges.
7. Confirm a missing or inaccessible folder produces a readable error.

Do not use real personal folders for automated tests.
