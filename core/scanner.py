from __future__ import annotations

import hashlib
import os
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable


@dataclass
class ScanResult:
    root: str
    scanned_at: str
    files: list[dict]
    total_bytes: int
    folder_count: int
    skipped_count: int
    duration_seconds: float
    disk_total: int = 0
    disk_free: int = 0
    cancelled: bool = False
    errors: list[str] = field(default_factory=list)
    empty_folders: list[str] = field(default_factory=list)

    def summary(self):
        return {
            "total_bytes": self.total_bytes,
            "file_count": len(self.files),
            "folder_count": self.folder_count,
            "largest": max(self.files, key=lambda item: item["size"], default=None),
            "extensions": extension_totals(self.files),
            "empty_folder_count": len(self.empty_folders),
        }


def extension_totals(files):
    totals = Counter()
    for item in files:
        totals[item.get("extension", "Sem extensão")] += item.get("size", 0)
    return dict(totals)


def scan_folder(folder: str, cancel_event, progress: Callable | None = None) -> ScanResult:
    started = time.monotonic()
    root = os.path.abspath(os.path.expanduser(folder))
    rows: list[dict] = []
    total_bytes = 0
    folder_count = 0
    skipped = 0
    errors: list[str] = []
    empty_folders: list[str] = []
    last_update = started

    if not os.path.isdir(root):
        raise NotADirectoryError(f"A pasta selecionada não existe ou não pode ser acessada:\n{root}")

    for current, dirs, names in os.walk(root, topdown=True, followlinks=False, onerror=lambda exc: errors.append(str(exc))):
        if cancel_event.is_set():
            break

        safe_dirs = []
        for name in dirs:
            candidate = os.path.join(current, name)
            try:
                if os.path.islink(candidate):
                    skipped += 1
                    continue
                safe_dirs.append(name)
                folder_count += 1
            except OSError as exc:
                skipped += 1
                errors.append(f"{candidate}: {exc}")
        dirs[:] = safe_dirs

        if not dirs and not names and current != root:
            empty_folders.append(current)

        for name in names:
            if cancel_event.is_set():
                break
            path = os.path.join(current, name)
            try:
                if os.path.islink(path):
                    skipped += 1
                    continue
                stat = os.stat(path, follow_symlinks=False)
                if not os.path.isfile(path):
                    continue
                size = stat.st_size
                extension = Path(name).suffix.lower() or "Sem extensão"
                rows.append({
                    "name": name,
                    "path": path,
                    "folder": current,
                    "size": size,
                    "extension": extension,
                    "modified": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds"),
                    "created": datetime.fromtimestamp(stat.st_ctime).astimezone().isoformat(timespec="seconds"),
                })
                total_bytes += size
            except OSError as exc:
                skipped += 1
                errors.append(f"{path}: {exc}")

            now = time.monotonic()
            if progress and now - last_update >= 0.12:
                progress(len(rows), total_bytes, current)
                last_update = now

    rows.sort(key=lambda item: item["size"], reverse=True)
    disk_total = disk_free = 0
    try:
        import shutil
        usage = shutil.disk_usage(root)
        disk_total, disk_free = usage.total, usage.free
    except OSError as exc:
        errors.append(f"Unidade: {exc}")

    return ScanResult(
        root=root,
        scanned_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        files=rows,
        total_bytes=total_bytes,
        folder_count=folder_count,
        skipped_count=skipped + len(errors),
        duration_seconds=time.monotonic() - started,
        disk_total=disk_total,
        disk_free=disk_free,
        cancelled=cancel_event.is_set(),
        errors=errors[:500],
        empty_folders=empty_folders,
    )


def find_duplicates(files, cancel_event=None, progress=None):
    candidates: dict[int, list[dict]] = {}
    for item in files:
        if cancel_event and cancel_event.is_set():
            return []
        candidates.setdefault(item["size"], []).append(item)

    groups: dict[tuple[int, str], list[dict]] = {}
    targets = [item for group in candidates.values() if len(group) > 1 for item in group]
    total = len(targets)
    done = 0

    for item in targets:
        if cancel_event and cancel_event.is_set():
            break
        digest = hashlib.sha256()
        try:
            before = os.stat(item["path"])
            with open(item["path"], "rb") as stream:
                while True:
                    if cancel_event and cancel_event.is_set():
                        break
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
            after = os.stat(item["path"])
            unchanged = (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
            if not (cancel_event and cancel_event.is_set()) and unchanged:
                groups.setdefault((item["size"], digest.hexdigest()), []).append(item)
        except OSError:
            pass
        done += 1
        if progress:
            progress(done, total, item["name"])

    return [group for group in groups.values() if len(group) > 1]
