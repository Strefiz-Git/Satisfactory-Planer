#!/usr/bin/env python3
"""Valida os JSON gerados em data/ e os PNG em images/."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMAGES = ROOT / "images"


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def main() -> None:
    items = load("items.json")
    recipes = load("recipes.json")
    buildings = load("buildings.json")
    unlocks = load("unlocks.json")
    image_map = load("image_map.json")
    missing = json.loads((DATA / "images_missing.json").read_text(encoding="utf-8"))
    meta = load("meta.json")

    errors: list[str] = []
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
    for key, entry in {**items, **buildings}.items():
        img = entry.get("image")
        if img and key in image_map and not (IMAGES / img).is_file():
            errors.append(f"{key}: imagem mapeada {img} ainda nao descarregada")
        if img and key not in image_map and key not in missing:
            errors.append(f"{key}: sem imagem e nao listado em images_missing.json")

    present = len(list(IMAGES.glob("*.png")))
    print(f"versao={meta['game_version']} itens={len(items)} receitas={len(recipes)} "
          f"alternativas={meta['counts']['alternate_recipes']} edificios={len(buildings)} "
          f"schematics={len(unlocks)} imagens={present} em_falta={len(missing)}")
    print(f"erros={len(errors)}")
    for e in errors[:20]:
        print("  !", e)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
