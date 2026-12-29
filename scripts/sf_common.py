#!/usr/bin/env python3
"""Utilitarios comuns e escrita/leitura de colecoes JSON fragmentadas."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMAGES_DIR = ROOT / "images"
CACHE_DIR = ROOT / "scripts" / ".cache"

SITE = "https://satisfactory-calculator.com"
CATEGORIES = [
    "buildings", "architecture", "structures", "items", "tools",
    "vehicles", "fauna", "statues", "ficsmas",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}
MAX_LINES = 2000


def log(msg: str) -> None:
    print(msg, flush=True)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def num(s: Any, default: float | None = None) -> float | None:
    if s is None:
        return default
    try:
        v = float(str(s).strip())
        return int(v) if v.is_integer() else v
    except (ValueError, TypeError):
        return default


def clean_str(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ").replace("\u202f", " ")).strip()


def get_class_from_path(s: str) -> str | None:
    m = re.search(r"/id/([A-Za-z0-9_]+)", s or "")
    if m:
        return m.group(1)
    m = re.search(r"([A-Za-z0-9_]+_C)['\"]?$", s or "")
    return m.group(1) if m else None


def json_lines(obj: Any) -> int:
    return len((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").splitlines())


def split_dict(data: dict[str, Any], max_lines: int = MAX_LINES) -> list[dict[str, Any]]:
    """Divide um dict em partes com <= max_lines linhas cada, sem duplicar chaves."""
    chunks: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    cur_lines = 2  # '{' e '}'
    for key, value in data.items():
        item_lines = len(json.dumps({key: value}, ensure_ascii=False, indent=2).splitlines())
        if cur and cur_lines + item_lines > max_lines:
            chunks.append(cur)
            cur = {}
            cur_lines = 2
        cur[key] = value
        cur_lines += item_lines
    if cur:
        chunks.append(cur)
    return chunks


def clear_json_files(directory: Path) -> None:
    """Apaga JSONs antigos da colecao (incluindo subpastas) antes de regerar."""
    if not directory.is_dir():
        return
    for p in directory.rglob("*.json"):
        p.unlink()


def write_bucket(directory: Path, name: str, data: dict[str, Any],
                 max_lines: int = MAX_LINES) -> dict[str, str]:
    """Escreve 'data' em 1 ou mais ficheiros; devolve chave -> caminho relativo."""
    if not data:
        return {}
    chunks = split_dict(data, max_lines)
    key_to_file: dict[str, str] = {}
    for idx, chunk in enumerate(chunks, 1):
        rel = f"{name}.json" if len(chunks) == 1 else f"{name}.part{idx}.json"
        write_json(directory / rel, chunk)
        for key in chunk:
            key_to_file[key] = rel
    return key_to_file


def write_collection(collection: str, buckets: dict[str, dict[str, Any]],
                     extra_meta: dict[str, Any] | None = None,
                     max_lines: int = MAX_LINES) -> dict[str, Any]:
    """Escreve uma colecao fragmentada em data/<collection>/ com index.json.

    'buckets' mapeia um nome de ficheiro (ex.: 'Build_AssemblerMk1_C' ou
    'alternate/Build_AssemblerMk1_C') para o dict de entradas dessa categoria.
    Cada entry fica num unico ficheiro.
    """
    directory = DATA_DIR / collection
    clear_json_files(directory)
    directory.mkdir(parents=True, exist_ok=True)
    key_to_file: dict[str, str] = {}
    files: list[str] = []
    for name in sorted(buckets):
        mapping = write_bucket(directory, name, buckets[name], max_lines)
        for key, rel in mapping.items():
            if key in key_to_file:
                raise ValueError(f"chave duplicada na colecao {collection}: {key}")
            key_to_file[key] = rel
        files.extend(sorted(set(mapping.values())))
    index: dict[str, Any] = {
        "schema_version": 1,
        "collection": collection,
        "total": len(key_to_file),
        "files": sorted(files),
        "key_to_file": dict(sorted(key_to_file.items())),
    }
    if extra_meta:
        index.update(extra_meta)
    write_json(directory / "index.json", index)
    return index


def read_collection(collection: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Le todas as partes de data/<collection>/ devolvendo (dados, index)."""
    directory = DATA_DIR / collection
    index = read_json(directory / "index.json", {}) or {}
    data: dict[str, Any] = {}
    for rel in index.get("files", []):
        part = read_json(directory / rel, {}) or {}
        if "_meta" in part:
            continue
        data.update(part)
    return data, index
