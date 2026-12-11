# Contributing to Atlas

Thanks for considering a contribution.

## Before starting

1. Check existing issues and discussions to avoid duplicate work.
2. For significant changes, open an issue describing the problem and proposed solution.
3. Keep pull requests focused and explain user-visible behavior changes.

## Development rules

- The supported desktop UI is C# / WPF. Do not reintroduce the archived Tkinter or Qt interfaces.
- Do not change the established visual design system as part of unrelated refactoring.
- Keep filesystem scanning and report generation in the Python engine unless there is a clear architectural reason to move them.
- Preserve the JSON protocol and update its documentation/tests when changing it.
- Do not add network access, telemetry or destructive file operations without explicit approval.
- Never commit user data, scan reports, snapshots, secrets, build output or personal paths.

## Before opening a pull request

Run:

```powershell
python -m compileall -q atlas_bridge.py core reports tests
python -m unittest discover -s tests -v
ruff check atlas_bridge.py core reports tests
dotnet build .\desktop\Atlas.Desktop.csproj -c Release
```

Include test results and explain any tests that could not be run.
