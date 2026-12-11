# Privacy

Atlas is designed to analyze files locally on the Windows computer.

- File names, paths, sizes and timestamps are processed locally.
- History and snapshots are stored under `%LOCALAPPDATA%\Atlas`.
- The application does not need an account or cloud service to scan files.
- The release engine communicates with the desktop application through local standard input/output.
- Reports are written only to the destination selected by the user.

Do not add telemetry, analytics, crash uploads or remote file indexing without an explicit product decision, clear disclosure and user consent.

Users should avoid publishing exported reports because they may contain personal file names and full local paths.
