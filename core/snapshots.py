"""Compressed local file snapshots used for historical comparisons."""

import gzip
import json
from pathlib import Path


def save_snapshot(files, root, destination):
    base = Path(root)
    rows = []
    for item in files:
        try:
            relative = str(Path(item["path"]).relative_to(base))
        except (ValueError, KeyError):
            relative = item.get("path", "")
        rows.append({
            "path": relative.replace("\\", "/"),
            "size": int(item.get("size", 0)),
            "modified": item.get("modified", ""),
        })
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8") as stream:
        json.dump({"root": str(base), "files": rows}, stream, ensure_ascii=False)
    temporary.replace(target)
    return str(target)


def load_snapshot(source):
    with gzip.open(source, "rt", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise ValueError("Snapshot inválido.")
    return data


def compare_snapshots(first_path, second_path):
    first = {row["path"]: row for row in load_snapshot(first_path)["files"]}
    second = {row["path"]: row for row in load_snapshot(second_path)["files"]}
    changes = []
    for path in sorted(first.keys() | second.keys(), key=str.casefold):
        old, new = first.get(path), second.get(path)
        if old is None:
            changes.append({"path": path, "status": "Adicionado", "before": 0,
                            "after": new["size"], "delta": new["size"]})
        elif new is None:
            changes.append({"path": path, "status": "Removido", "before": old["size"],
                            "after": 0, "delta": -old["size"]})
        elif old["size"] != new["size"] or old["modified"] != new["modified"]:
            changes.append({"path": path, "status": "Alterado", "before": old["size"],
                            "after": new["size"], "delta": new["size"] - old["size"]})
    return changes
