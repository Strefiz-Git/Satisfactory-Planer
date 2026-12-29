#!/usr/bin/env python3
"""Icones: mapeamento para extracao do jogo com FModel (sem downloads do CDN)."""

from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path
from typing import Any

from sf_common import (
    DATA_DIR, IMAGES_DIR, clean_str, log, read_json, write_collection, write_json,
)


def normalize_stem(name: str) -> str:
    """Normaliza nomes de textura exportados pelo FModel para comparacao."""
    s = Path(name).stem.lower()
    for prefix in ("t_", "icon", "desc_"):
        if s.startswith(prefix):
            s = s[len(prefix):]
    for suffix in ("_256", "_512", "_128", "_icon", "_smallicon", "_persistentbigicon"):
        if s.endswith(suffix):
            s = s[:-len(suffix)]
    return s.strip("_")


def candidate_stems(cn: str, icon_texture: str | None) -> set[str]:
    stems = set()
    if icon_texture:
        stems.add(normalize_stem(icon_texture))
        stems.add(icon_texture.lower())
    if cn.startswith("Desc_"):
        stems.add(normalize_stem("IconDesc_" + cn[5:-2] if cn.endswith("_C") else cn[5:]))
    if cn.startswith("Build_"):
        stems.add(normalize_stem("IconDesc_" + cn[6:-2] if cn.endswith("_C") else cn[6:]))
    return {s for s in stems if s}


def prepare_image_map(items: dict[str, Any], buildings: dict[str, Any],
                      site_count: int) -> dict[str, Any]:
    """Cria o mapa classe -> PNG local e a lista de classes sem imagem."""
    entries: dict[str, Any] = {}
    for cn, o in sorted({**items, **buildings}.items()):
        if o.get("virtual"):
            continue
        cat = o.get("site_category") or "uncategorized"
        entries[cn] = {
            "file": f"{cn}.png",
            "icon_texture": o.get("icon_texture"),
            "name": clean_str(o.get("name", "")),
            "category": cat,
            "site_url": o.get("site_url"),
        }
    buckets: dict[str, dict[str, Any]] = {}
    for cn, e in entries.items():
        buckets.setdefault(str(e["category"]), {})[cn] = e
    present = {p.name for p in IMAGES_DIR.glob("*.png")} if IMAGES_DIR.is_dir() else set()
    missing = sorted(cn for cn, e in entries.items() if e["file"] not in present)
    index = write_collection("image_map", buckets, extra_meta={
        "split_by": "category",
        "source": "Extracao dos assets do jogo com FModel (sem downloads do CDN)",
        "_meta": {
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "total": len(entries),
            "present": len(present),
            "missing": len(missing),
            "naming": "images/<ClasseDoJogo>.png",
        },
    })
    write_json(DATA_DIR / "images_missing.json", missing)
    log(f"[images] mapa preparado: {len(entries)} classes, {len(missing)} sem PNG")
    return index


def import_fmodel_exports(export_dir: str | Path, dry_run: bool = False) -> dict[str, int]:
    """Copia PNGs exportados pelo FModel para images/<ClasseDoJogo>.png, offline."""
    src = Path(export_dir)
    if not src.is_dir():
        raise FileNotFoundError(f"Pasta de exportacao FModel nao encontrada: {src}")
    from sf_common import read_collection
    image_map, _ = read_collection("image_map")
    by_stem: dict[str, list[str]] = {}
    for cn, info in image_map.items():
        for stem in candidate_stems(cn, info.get("icon_texture")):
            by_stem.setdefault(stem, []).append(cn)

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    imported = 0
    unmatched = 0
    for png in sorted(src.rglob("*.png")):
        stems = {normalize_stem(png.stem), png.stem.lower()}
        matches: list[str] = []
        for stem in stems:
            matches.extend(by_stem.get(stem, []))
        matches = list(dict.fromkeys(matches))
        if not matches:
            unmatched += 1
            continue
        for cn in matches:
            dest = IMAGES_DIR / f"{cn}.png"
            if not dry_run:
                shutil.copyfile(png, dest)
            imported += 1
    log(f"[fmodel] {imported} PNGs mapeados, {unmatched} nao reconhecidos"
        + (" (dry-run)" if dry_run else ""))
    return {"imported": imported, "unmatched": unmatched}


def refresh_missing() -> None:
    """Recalcula images_missing.json e _meta apos importar/remover PNGs."""
    from sf_common import read_collection
    image_map, index = read_collection("image_map")
    present = {p.name for p in IMAGES_DIR.glob("*.png")} if IMAGES_DIR.is_dir() else set()
    missing = sorted(cn for cn, info in image_map.items() if info["file"] not in present)
    index.setdefault("_meta", {}).update({
        "present": len(present),
        "missing": len(missing),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
    })
    write_json(DATA_DIR / "image_map" / "index.json", index)
    write_json(DATA_DIR / "images_missing.json", missing)
    log(f"[images] {len(present)} presentes, {len(missing)} em falta")


def print_fmodel_steps() -> None:
    steps = [
        "Extracao manual de icones do jogo (sem downloads do CDN):",
        "1. Instalar FModel seguindo https://docs.ficsit.app/satisfactory-modding/latest/Development/ExtractGameFiles.html",
        "2. FModel -> Settings -> Game Directory: D:\\SteamLibrary\\steamapps\\common\\Satisfactory",
        "   e usar CommunityResources/FactoryGame.usmap e CustomVersions.json (UTF-16 LE).",
        "3. Load -> abrir FactoryGame-Windows.utoc (assets UE5 em .utoc/.ucas).",
        "4. Pesquisar 'IconDesc' (ou 'Texture2D' -> 'IconDesc_*'); os caminhos vem do",
        "   Docs.json (mSmallIcon, mPersistentBigIcon) e da classe do jogo.",
        "5. Select All -> Right-click -> Export -> formato PNG.",
        "6. Escolher uma pasta de saida (ex.: C:\\Temp\\sf_icons) e exportar.",
        "7. Correr: python scripts/satisfactory_data.py fmodel C:\\Temp\\sf_icons",
        "   O script renomeia cada PNG para images/<ClasseDoJogo>.png usando",
        "   data/image_map/index.json (campo icon_texture do Docs.json).",
        "8. Sempre que adicionares/removeres PNGs: python scripts/satisfactory_data.py images",
    ]
    log("\n".join(steps))
