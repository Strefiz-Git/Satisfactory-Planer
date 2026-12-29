#!/usr/bin/env python3
"""Valida as colecoes JSON fragmentadas em data/ e os PNG em images/."""

from __future__ import annotations

import json
from pathlib import Path

from sf_common import DATA_DIR, IMAGES_DIR, MAX_LINES, read_collection, read_json

COLLECTIONS = ("items", "recipes", "buildings", "unlocks", "site_catalog", "image_map")


def load(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def check_collection(name: str, errors: list[str], stats: list[str]) -> dict:
    directory = DATA_DIR / name
    index = load(f"{name}/index.json")
    data: dict = {}
    seen_files: set[str] = set()
    if not (directory / "index.json").is_file():
        errors.append(f"{name}: falta index.json")
        return {}
    for rel in index.get("files", []):
        path = directory / rel
        if not path.is_file():
            errors.append(f"{name}/{rel}: ficheiro listado nao existe")
            continue
        nlines = len(path.read_text(encoding="utf-8").splitlines())
        if nlines > MAX_LINES:
            errors.append(f"{name}/{rel}: {nlines} linhas (> {MAX_LINES})")
        part = json.loads(path.read_text(encoding="utf-8"))
        for key, value in part.items():
            if key == "_meta":
                continue
            if key in data:
                errors.append(f"{name}: chave duplicada {key} em {rel}")
            data[key] = value
        seen_files.add(rel)
        stats.append(f"{name}/{rel}={nlines}L")

    on_disk = {p.relative_to(directory).as_posix() for p in directory.rglob("*.json")}
    on_disk.discard("index.json")
    if on_disk != seen_files:
        errors.append(f"{name}: ficheiros sem index {sorted(on_disk - seen_files)} "
                      f"ou em falta {sorted(seen_files - on_disk)}")
    k2f = index.get("key_to_file", {})
    if set(k2f) != set(data):
        errors.append(f"{name}: key_to_file diverges dos dados "
                      f"({len(k2f)} vs {len(data)})")
    if set(k2f.values()) != seen_files:
        errors.append(f"{name}: key_to_file referencia ficheiros diferentes de files")
    if index.get("total") != len(data):
        errors.append(f"{name}: total={index.get('total')} mas dados={len(data)}")
    nlines = len((directory / "index.json").read_text(encoding="utf-8").splitlines())
    if nlines > MAX_LINES:
        errors.append(f"{name}/index.json: {nlines} linhas (> {MAX_LINES})")
    stats.append(f"{name}/index.json={nlines}L")
    return data


def main() -> None:
    errors: list[str] = []
    stats: list[str] = []
    loaded = {c: check_collection(c, errors, stats) for c in COLLECTIONS}
    items = loaded["items"]
    recipes = loaded["recipes"]
    buildings = loaded["buildings"]
    unlocks = loaded["unlocks"]
    catalog = loaded["site_catalog"]
    image_map = loaded["image_map"]

    meta = load("meta.json")
    root_index = load("index.json")
    for key, expected in root_index["counts"].items():
        if meta["counts"].get(key) != expected:
            errors.append(f"meta.json vs index.json: contagem {key} diverge")
    expected_counts = {
        "items": len(items), "recipes": len(recipes), "buildings": len(buildings),
        "schematics": len(unlocks), "site_entries": len(catalog),
    }
    for key, actual in expected_counts.items():
        if root_index["counts"].get(key) != actual:
            errors.append(f"contagem {key}: index.json={root_index['counts'].get(key)}, dados={actual}")

    for rkey, r in recipes.items():
        for e in r["ingredients"] + r["products"]:
            if e["item"] not in items:
                errors.append(f"{rkey}: item desconhecido {e['item']}")
        for b in r["produced_in"]:
            if b not in buildings:
                errors.append(f"{rkey}: maquina desconhecida {b}")
        for u in r["unlocked_by"]:
            if u not in unlocks:
                errors.append(f"{rkey}: schematic desconhecido {u}")
    for ukey, u in unlocks.items():
        for r in u["unlocked_recipes"]:
            if r not in recipes:
                errors.append(f"{ukey}: recipe desconhecida {r}")
        for e in u["cost"]:
            if e["item"] not in items:
                errors.append(f"{ukey}: custo com item desconhecido {e['item']}")

    present = {p.name for p in IMAGES_DIR.glob("*.png")} if IMAGES_DIR.is_dir() else set()
    expected_missing = sorted(cn for cn, info in image_map.items()
                              if info["file"] not in present)
    missing = read_json(DATA_DIR / "images_missing.json", [])
    if missing != expected_missing:
        errors.append(f"images_missing.json diverge ({len(missing)} vs {len(expected_missing)})")
    for cn, o in {**items, **buildings}.items():
        if o.get("virtual"):
            continue
        if cn not in image_map:
            errors.append(f"{cn}: classe sem entrada em image_map")

    print(f"versao={meta['game_version']} itens={len(items)} receitas={len(recipes)} "
          f"alternativas={meta['counts']['alternate_recipes']} edificios={len(buildings)} "
          f"schematics={len(unlocks)} site={len(catalog)} "
          f"imagens={len(present)} em_falta={len(missing)}")
    print(f"ficheiros={len(stats)} max_linhas={max(int(s.split('=')[-1][:-1]) for s in stats)}")
    print(f"erros={len(errors)}")
    for e in errors[:25]:
        print("  !", e)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
