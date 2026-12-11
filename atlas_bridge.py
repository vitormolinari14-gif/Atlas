from __future__ import annotations

import json
import os
import platform
import sys
import threading
import uuid
from dataclasses import asdict
from pathlib import Path

ENGINE_VERSION = "4.1.1"
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from core.scanner import scan_folder, find_duplicates, ScanResult
from core.snapshots import save_snapshot, compare_snapshots
from reports.exporters import export_csv, export_html, export_pdf


def data_dir() -> Path:
    path = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Atlas"
    path.mkdir(parents=True, exist_ok=True)
    (path / "snapshots").mkdir(parents=True, exist_ok=True)
    return path


def read_json(path: Path, fallback):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, type(fallback)) else fallback
    except (OSError, ValueError, TypeError):
        return fallback


def atomic_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(
            json.dumps(value, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def run(request: dict) -> dict:
    if not isinstance(request, dict):
        raise ValueError("A solicitação precisa ser um objeto JSON.")

    command = request.get("command")

    if command == "health":
        return {
            "engine_version": ENGINE_VERSION,
            "python_version": platform.python_version(),
            "protocol_version": 1,
        }

    if command == "scan":
        root = request.get("root")
        if not isinstance(root, str) or not root.strip():
            raise ValueError("Informe uma pasta válida para analisar.")

        result = scan_folder(root, threading.Event())
        folder = data_dir()
        settings = read_json(folder / "settings.json", {})
        history = read_json(folder / "history.json", [])
        if not isinstance(history, list):
            history = []

        if settings.get("history_enabled", True):
            snapshot = folder / "snapshots" / (uuid.uuid4().hex + ".json.gz")
            snapshot_path = save_snapshot(result.files, result.root, snapshot)
            record = {
                "root": result.root,
                "scanned_at": result.scanned_at,
                "file_count": len(result.files),
                "folder_count": result.folder_count,
                "total_bytes": result.total_bytes,
                "snapshot": snapshot_path,
            }
            history.insert(0, record)
            try:
                history_limit = int(settings.get("history_limit", 50))
            except (TypeError, ValueError):
                history_limit = 50
            history = history[:max(1, min(history_limit, 500))]
            atomic_json(folder / "history.json", history)

            retained = {
                str(Path(item["snapshot"]).resolve())
                for item in history
                if isinstance(item, dict) and isinstance(item.get("snapshot"), str)
            }
            for old in (folder / "snapshots").glob("*.json.gz"):
                if str(old.resolve()) not in retained:
                    try:
                        old.unlink()
                    except OSError:
                        pass

        return {"scan": asdict(result), "history": history}

    if command == "duplicates":
        files = request.get("files", [])
        if not isinstance(files, list):
            raise ValueError("A lista de arquivos para comparar é inválida.")
        return {"groups": find_duplicates(files, threading.Event())}

    if command == "history":
        return {"history": read_json(data_dir() / "history.json", [])}

    if command == "compare":
        first = request.get("first")
        second = request.get("second")
        if not isinstance(first, str) or not isinstance(second, str):
            raise ValueError("Os dois snapshots precisam ser informados.")
        return {"changes": compare_snapshots(first, second)}

    if command == "export":
        result_data = request.get("scan")
        if not isinstance(result_data, dict):
            raise ValueError("Os dados da análise para exportação são inválidos.")
        destination = request.get("destination")
        if not isinstance(destination, str) or not destination.strip():
            raise ValueError("Escolha um destino válido para o relatório.")

        result = ScanResult(**result_data)
        fmt = str(request.get("format", "")).lower()
        language = str(request.get("language", "pt-BR"))
        target = Path(destination)
        if fmt == "csv":
            export_csv(result, target, language)
        elif fmt == "html":
            export_html(result, target, language)
        elif fmt == "pdf":
            export_pdf(result, target, language)
        else:
            raise ValueError("Formato de relatório inválido.")
        return {"destination": str(target)}

    raise ValueError("Comando desconhecido: " + str(command))


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin)
        response = {"ok": True, "data": run(request)}
    except Exception as exc:
        response = {"ok": False, "error": str(exc), "type": type(exc).__name__}
    print(json.dumps(response, ensure_ascii=False))
