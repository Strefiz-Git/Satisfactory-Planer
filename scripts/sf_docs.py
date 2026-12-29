#!/usr/bin/env python3
"""Leitura e parsing do CommunityResources/Docs/en-US.json do jogo."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

ITEM_CLASSES = {
    "FGResourceDescriptor", "FGItemDescriptor", "FGItemDescriptorBiomass",
    "FGItemDescriptorNuclearFuel", "FGItemDescriptorPowerBoosterFuel",
    "FGConsumableDescriptor", "FGEquipmentDescriptor", "FGPowerShardDescriptor",
    "FGAmmoTypeInstantHit", "FGAmmoTypeProjectile", "FGAmmoTypeSpreadshot",
    "FGVehicleDescriptor",
}

DESCRIPTOR_CLASSES = {
    "FGBuildingDescriptor", "FGBuildable", "FGBuildableFoundationLightweight",
    "FGBuildableWallLightweight", "FGBuildableRampLightweight",
}

DOC_CANDIDATES = [
    Path(r"D:\SteamLibrary\steamapps\common\Satisfactory\CommunityResources\Docs\en-US.json"),
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Satisfactory\CommunityResources\Docs\en-US.json"),
    Path.home() / ".local" / "share" / "Steam" / "steamapps" / "common"
    / "Satisfactory" / "CommunityResources" / "Docs" / "en-US.json",
]


def find_docs_json(explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(p)
    for p in DOC_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("CommunityResources/Docs/en-US.json nao encontrado; usa --docs CAMINHO")


def load_docs(path: Path) -> list[dict[str, Any]]:
    with path.open("rb") as f:
        head = f.read(4)
    encoding = "utf-16" if head[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    with path.open("r", encoding=encoding) as f:
        return json.load(f)


def group_classes(docs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for g in docs:
        nc = g["NativeClass"].split(".")[-1].rstrip("'")
        c = g.get("Classes", [])
        out[nc] = list(c.values()) if isinstance(c, dict) else c
    return out


def parse_amount_pairs(s: str, num_fn) -> list[dict[str, Any]]:
    """Parse '(ItemClass="...Desc_X.Desc_X_C",Amount=3)' do Docs.json."""
    out = []
    for m in re.finditer(r'ItemClass="([^"]+)"\s*,\s*Amount=([0-9.eE+\-]+)', s or ""):
        cls = m.group(1).rstrip("'").split(".")[-1]
        out.append({"item": cls, "amount": num_fn(m.group(2), 0)})
    return out


def parse_class_list(s: str) -> list[str]:
    """Parse '("/Script/...Build_X.Build_X_C",...)' do Docs.json."""
    return [m.group(1) for m in re.finditer(r"([A-Za-z0-9_]+_C)(?=['\"]|[,)]|$)", s or "")]


def parse_produced_in(s: str) -> list[str]:
    """Todas as maquinas/bancadas onde a receita pode ser feita."""
    out: list[str] = []
    for part in re.findall(r'"([^"]+)"', s or ""):
        t = part.strip().rstrip("'").strip()
        t = re.split(r"[./]", t)[-1].rstrip("'")
        if t and t not in out:
            out.append(t)
    for t in re.findall(r"/Script/[A-Za-z0-9_]+\.([A-Za-z0-9_]+)", s or ""):
        if t not in out:
            out.append(t)
    return out


def texture_stem(s: str) -> str | None:
    m = re.search(r"([A-Za-z0-9_]+)\.[A-Za-z0-9_]+$", s or "")
    return m.group(1) if m else None


def game_version(exe: Path | None) -> tuple[str | None, str | None]:
    if exe is None or not exe.is_file():
        return None, None
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-Item '{exe}').VersionInfo.ProductVersion"],
            text=True, timeout=15,
        ).strip()
        m = re.search(r"rel-main-(\d+\.\d+\.\d+)", out)
        return (m.group(1) if m else None), out
    except Exception:
        return None, None
