#!/usr/bin/env python3
"""Extrai itens, receitas, edificios e unlocks do Docs.json e grava em colecoes fragmentadas."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from sf_common import (
    DATA_DIR, SITE, clean_str, log, num, read_json, write_collection, write_json,
)
from sf_docs import (
    DESCRIPTOR_CLASSES, ITEM_CLASSES, game_version, group_classes, load_docs,
    parse_amount_pairs, parse_class_list, parse_produced_in, texture_stem,
)
from sf_images import prepare_image_map


def is_alternate(cn: str, recipe: dict[str, Any], unlocks: dict[str, Any]) -> bool:
    """Alternativa: nome/classe de alternativa E desbloqueada por um schematic EST_Alternate.

    Ha receitas Recipe_Alternate_* que se desbloqueiam na MAM (ex.: Turbofuel).
    """
    named = recipe["name"].startswith("Alternate:") or cn.startswith("Recipe_Alternate_")
    return named and any(unlocks.get(u, {}).get("type") == "EST_Alternate"
                         for u in recipe["unlocked_by"])


def extract_all(docs_path: Path, site_catalog: dict[str, Any]) -> dict[str, Any]:
    """Converte Docs.json + catalogo do site nas 4 tabelas normalizadas pela classe do jogo."""
    groups = group_classes(load_docs(docs_path))
    exe = docs_path.parents[2] / "FactoryGameSteam.exe"
    ver, build = game_version(exe)

    descriptors: dict[str, dict[str, Any]] = {}
    for nc in DESCRIPTOR_CLASSES:
        for o in groups.get(nc, []):
            cn = o.get("ClassName")
            if cn:
                descriptors[cn] = o

    # --- items ------------------------------------------------------------
    items: dict[str, dict[str, Any]] = {}
    for cn, d in descriptors.items():
        site = site_catalog.get(cn) or {}
        tex = texture_stem(d.get("mSmallIcon") or d.get("mPersistentBigIcon") or "")
        image_key = site.get("class_id") or cn
        items[cn] = {
            "name": site.get("name") or clean_str(d.get("mDisplayName", "")),
            "description": "",
            "native_class": "FGBuildingDescriptor",
            "stack_size": num(d.get("mCachedStackSize"), 100),
            "form": "RF_INVALID",
            "energy_value": 0,
            "radioactive_decay": 0,
            "sink_points": 0,
            "fluid_color": "",
            "icon_texture": tex,
            "image": f"{image_key}.png",
            "site_url": site.get("site_url"),
            "site_category": site.get("category"),
            "building": None,
            "recipes_produced_by": [],
            "recipes_consumed_by": [],
        }
    for nc in sorted(ITEM_CLASSES):
        for o in groups.get(nc, []):
            cn = o.get("ClassName")
            if not cn:
                continue
            name = clean_str(o.get("mDisplayName", ""))
            if not name:
                continue
            tex = texture_stem(o.get("mSmallIcon") or o.get("mPersistentBigIcon") or "")
            site = site_catalog.get(cn) or {}
            items[cn] = {
                "name": name,
                "description": clean_str(o.get("mDescription", "")),
                "native_class": nc,
                "stack_size": num(o.get("mCachedStackSize") or o.get("mStackSize"), 0),
                "form": o.get("mForm", ""),
                "energy_value": num(o.get("mEnergyValue"), 0),
                "radioactive_decay": num(o.get("mRadioactiveDecay"), 0),
                "sink_points": num(o.get("mResourceSinkPoints"), 0),
                "fluid_color": o.get("mFluidColor", ""),
                "icon_texture": tex,
                "image": f"{cn}.png",
                "site_url": site.get("site_url"),
                "site_category": site.get("category"),
                "recipes_produced_by": [],
                "recipes_consumed_by": [],
            }

    # --- buildings --------------------------------------------------------
    buildings: dict[str, dict[str, Any]] = {}
    for nc, objs in groups.items():
        if not nc.startswith("FGBuildable") and nc != "FGCentralStorageContainer":
            continue
        for o in objs:
            cn = o.get("ClassName")
            name = clean_str(o.get("mDisplayName", ""))
            if not cn or not name:
                continue
            desc_cn = "Desc_" + cn[6:] if cn.startswith("Build_") else None
            d = descriptors.get(desc_cn, {}) if desc_cn else {}
            tex = texture_stem(d.get("mSmallIcon") or d.get("mPersistentBigIcon") or "")
            site = site_catalog.get(desc_cn) or site_catalog.get(cn) or {}
            image_key = site.get("class_id") or desc_cn or cn
            b = {
                "name": name,
                "description": clean_str(o.get("mDescription", "")),
                "native_class": nc,
                "descriptor": desc_cn if desc_cn in descriptors else None,
                "power_consumption_mw": num(o.get("mPowerConsumption")),
                "power_consumption_exponent": num(o.get("mPowerConsumptionExponent")),
                "manufacturing_speed": num(o.get("mManufacturingSpeed")),
                "min_potential": num(o.get("mMinPotential")),
                "max_potential": num(o.get("mMaxPotential")),
                "shard_slots": num(o.get("mPotentialShardSlots")),
                "shard_slot_size": num(o.get("mProductionShardSlotSize")),
                "belt_speed_cm_s": num(o.get("mSpeed")),
                "flow_limit_m3_min": (num(o.get("mFlowLimit")) * 60
                                      if o.get("mFlowLimit") is not None else None),
                "extract_cycle_time_s": num(o.get("mExtractCycleTime")),
                "extractor_type": o.get("mExtractorTypeName"),
                "max_sort_rules": num(o.get("mMaxNumSortRules")),
                "size": site.get("size"),
                "ports": site.get("ports"),
                "power_used_mw_site": site.get("power_used_mw"),
                "build_cost": site.get("ingredients"),
                "icon_texture": tex,
                "image": f"{image_key}.png",
                "site_url": site.get("site_url"),
                "site_category": site.get("category"),
            }
            if desc_cn and desc_cn in items:
                items[desc_cn]["building"] = cn
                if not items[desc_cn]["description"]:
                    items[desc_cn]["description"] = clean_str(o.get("mDescription", ""))
            buildings[cn] = b

    # Custos virtuais de schematics (sem classe em Docs.json)
    for cn, label in (("Desc_ResourceSinkCoupon_C", "AWESOME Coupon"),
                      ("Desc_HardDrive_C", "Hard Drive")):
        items.setdefault(cn, {
            "name": label, "description": "Virtual currency / research item (nao e um item fisico).",
            "native_class": "Virtual", "stack_size": 0, "form": "RF_INVALID",
            "energy_value": 0, "radioactive_decay": 0, "sink_points": 0,
            "fluid_color": "", "icon_texture": None, "image": f"{cn}.png",
            "site_url": None, "site_category": None, "virtual": True,
            "recipes_produced_by": [], "recipes_consumed_by": [],
        })

    # --- recipes ----------------------------------------------------------
    recipes: dict[str, dict[str, Any]] = {}
    building_speeds = {
        cn: b["manufacturing_speed"] for cn, b in buildings.items()
        if b.get("manufacturing_speed")
    }
    for o in groups.get("FGRecipe", []):
        cn = o.get("ClassName")
        name = clean_str(o.get("mDisplayName", ""))
        if not cn or not name:
            continue
        duration = num(o.get("mManufactoringDuration"), 0) or 0
        ingredients = parse_amount_pairs(o.get("mIngredients", ""), num)
        products = parse_amount_pairs(o.get("mProduct", ""), num)
        produced_in = parse_produced_in(o.get("mProducedIn", ""))
        produced_in_known = [c for c in produced_in if c in buildings]
        speed = 1.0
        for c in produced_in_known:
            if building_speeds.get(c):
                speed = building_speeds[c]
                break
        for entry in ingredients + products:
            entry["per_min"] = round(entry["amount"] * 60.0 / duration * speed, 6) if duration else 0
        recipes[cn] = {
            "name": name,
            "alternate": False,  # decidido depois de ler os schematics
            "duration_s": duration,
            "ingredients": ingredients,
            "products": products,
            "produced_in": produced_in_known,
            "crafted_in": produced_in,
            "manual_manufacturing_multiplier": num(o.get("mManualManufacturingMultiplier"), 1),
            "variable_power": o.get("mVariablePowerConsumptionFactor") not in (None, "0.000000", "0"),
            "power_constant_mw": num(o.get("mVariablePowerConsumptionConstant"), 0),
            "power_factor": num(o.get("mVariablePowerConsumptionFactor"), 0),
            "unlocked_by": [],
        }
        for e in products:
            if e["item"] in items:
                items[e["item"]]["recipes_produced_by"].append(cn)
        for e in ingredients:
            if e["item"] in items:
                items[e["item"]]["recipes_consumed_by"].append(cn)

    # --- schematics / unlocks ---------------------------------------------
    unlocks: dict[str, dict[str, Any]] = {}
    for o in groups.get("FGSchematic", []):
        cn = o.get("ClassName")
        if not cn:
            continue
        u_recipes: list[str] = []
        u_buildings: list[str] = []
        u_items: list[str] = []
        for entry in o.get("mUnlocks", []) or []:
            cls = entry.get("Class", "")
            if cls == "BP_UnlockRecipe_C":
                u_recipes.extend(parse_class_list(entry.get("mRecipes", "")))
            elif cls == "BP_UnlockBuildable_C" or "mBuildables" in entry:
                u_buildings.extend(parse_class_list(entry.get("mBuildables", "")))
            elif cls == "BP_UnlockItem_C" or "mItems" in entry:
                u_items.extend(parse_class_list(entry.get("mItems", "")))
        u_recipes = [r for r in dict.fromkeys(u_recipes) if r in recipes]
        unlocks[cn] = {
            "name": clean_str(o.get("mDisplayName", "")),
            "description": clean_str(o.get("mDescription", "")),
            "type": o.get("mType", ""),
            "tier": num(o.get("mTechTier"), 0),
            "cost": parse_amount_pairs(o.get("mCost", ""), num),
            "unlocked_recipes": u_recipes,
            "unlocked_buildings": u_buildings,
            "unlocked_items": u_items,
        }
        for r in u_recipes:
            recipes[r]["unlocked_by"].append(cn)

    for cn, r in recipes.items():
        r["alternate"] = is_alternate(cn, r, unlocks)

    return {
        "items": items, "recipes": recipes, "buildings": buildings,
        "unlocks": unlocks, "site_catalog": site_catalog,
        "game_version": ver, "game_build": build, "docs_source": str(docs_path),
    }


def bucketize(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Distribui entradas por categoria, dividindo em partes se necessario."""
    out: dict[str, dict[str, Any]] = {}
    for key, value in sorted(data.items()):
        cat = value.get("site_category") or value.get("category") or "uncategorized"
        out.setdefault(str(cat), {})[key] = value
    return out


def bucketize_recipes(recipes: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Uma receita fica num unico ficheiro: maquina / alternate/ / other."""
    out: dict[str, dict[str, Any]] = {}
    for cn, r in sorted(recipes.items()):
        machine = (r.get("produced_in") or [None])[0]
        bucket = machine or "other"
        if r.get("alternate"):
            bucket = "alternate/" + bucket
        out.setdefault(bucket, {})[cn] = r
    return out


def write_all(docs_path: Path, site_catalog: dict[str, Any]) -> dict[str, Any]:
    d = extract_all(docs_path, site_catalog)
    items, recipes, buildings, unlocks = (
        d["items"], d["recipes"], d["buildings"], d["unlocks"]
    )

    idx_items = write_collection("items", bucketize(items))
    idx_recipes = write_collection(
        "recipes", bucketize_recipes(recipes),
        extra_meta={"layout": "uma receita por maquina; alternativas em alternate/; resto em other"},
    )
    idx_buildings = write_collection("buildings", bucketize(buildings))
    unlock_buckets: dict[str, dict[str, Any]] = {}
    for cn, u in sorted(unlocks.items()):
        unlock_buckets.setdefault(str(u.get("type") or "unknown"), {})[cn] = u
    idx_unlocks = write_collection("unlocks", unlock_buckets, extra_meta={"split_by": "type"})
    idx_catalog = write_collection("site_catalog", bucketize(site_catalog))
    img_index = prepare_image_map(items, buildings, idx_catalog["total"])

    meta = {
        "schema_version": 1,
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "game_version": d["game_version"],
        "game_build": d["game_build"],
        "docs_source": d["docs_source"],
        "site_source": SITE,
        "counts": {
            "items": len(items),
            "recipes": len(recipes),
            "alternate_recipes": sum(1 for r in recipes.values() if r["alternate"]),
            "buildings": len(buildings),
            "schematics": len(unlocks),
            "site_entries": len(site_catalog),
            "mapped_images": img_index["_meta"]["total"],
            "missing_images": img_index["_meta"]["missing"],
        },
        "notes": [
            "per_min calculado a 100% de clock e velocidade base da maquina; "
            "overclock, somersloops e potencia variavel nao estao incluidos.",
            "size e ports vem de satisfactory-calculator.com quando disponivel; "
            "Docs.json nao contem dimensoes nem posicoes das portas.",
            "Dados fragmentados: ver data/index.json e <colecao>/index.json; "
            "icones obtidos por extracao do jogo com FModel (sem downloads do CDN).",
        ],
    }
    write_json(DATA_DIR / "meta.json", meta)
    write_json(DATA_DIR / "index.json", {
        "schema_version": 1,
        "counts": meta["counts"],
        "collections": {
            c: {"index": f"{c}/index.json", "total": idx["total"], "files": len(idx["files"])}
            for c, idx in [
                ("items", idx_items), ("recipes", idx_recipes),
                ("buildings", idx_buildings), ("unlocks", idx_unlocks),
                ("site_catalog", idx_catalog), ("image_map", img_index),
            ]
        },
        "root_files": ["meta.json", "images_missing.json"],
    })
    log(f"[build] {meta['counts']}")
    return meta
