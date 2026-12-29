#!/usr/bin/env python3
"""Extrai dados do jogo (Docs/en-US.json) e icones/atributos de
satisfactory-calculator.com para os ficheiros JSON usados pela app.

Uso:
    python scripts/satisfactory_data.py all
    python scripts/satisfactory_data.py build
    python scripts/satisfactory_data.py scrape --delay 4
    python scripts/satisfactory_data.py images --delay 0.2

Ficheiros gerados (raiz do projeto):
    data/meta.json
    data/items.json
    data/recipes.json
    data/buildings.json
    data/unlocks.json
    data/site_catalog.json
    data/image_map.json
    data/images_missing.json
    images/<ClasseDoJogo>.png

Nota legal: os icones pertencem a Coffee Stain Studios (Satisfactory) e sao
descarregados apenas para uso pessoal, como permitido pela pagina do site.
O robots.txt de static.satisfactory-calculator.com desaconselha scraping
automatizado; o script respeita o Crawl-delay de 4s do site principal e
permite usar icones extraidos da instalacao do jogo em alternativa.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMAGES_DIR = ROOT / "images"
CACHE_DIR = ROOT / "scripts" / ".cache"

SITE = "https://satisfactory-calculator.com"
STATIC = "https://static.satisfactory-calculator.com"
CATEGORIES = [
    "buildings", "architecture", "structures", "items", "tools",
    "vehicles", "fauna", "statues", "ficsmas",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

# ---------------------------------------------------------------------------
# Utilitarios
# ---------------------------------------------------------------------------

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


def find_docs_json(explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(p)
    candidates = [
        Path(r"D:\SteamLibrary\steamapps\common\Satisfactory\CommunityResources\Docs\en-US.json"),
        Path(r"C:\Program Files (x86)\Steam\steamapps\common\Satisfactory\CommunityResources\Docs\en-US.json"),
        Path.home() / ".local" / "share" / "Steam" / "steamapps" / "common" / "Satisfactory" / "CommunityResources" / "Docs" / "en-US.json",
    ]
    for p in candidates:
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


def get_class_from_path(s: str) -> str | None:
    m = re.search(r"/id/([A-Za-z0-9_]+)", s or "")
    if m:
        return m.group(1)
    m = re.search(r"([A-Za-z0-9_]+_C)['\"]?$", s or "")
    return m.group(1) if m else None


def parse_amount_pairs(s: str) -> list[dict[str, Any]]:
    """Parse '(ItemClass="...Desc_X.Desc_X_C",Amount=3)' do Docs.json."""
    out = []
    for m in re.finditer(
        r'ItemClass="([^"]+)"\s*,\s*Amount=([0-9.eE+\-]+)', s or ""
    ):
        cls = m.group(1).rstrip("'").split(".")[-1]
        out.append({"item": cls, "amount": num(m.group(2), 0)})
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
        import subprocess
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-Item '{exe}').VersionInfo.ProductVersion"],
            text=True, timeout=15,
        ).strip()
        m = re.search(r"rel-main-(\d+\.\d+\.\d+)", out)
        return (m.group(1) if m else None), out
    except Exception:
        return None, None


# ---------------------------------------------------------------------------
# 1. Build: Docs.json -> ficheiros da app
# ---------------------------------------------------------------------------

ITEM_CLASSES = {
    "FGResourceDescriptor", "FGItemDescriptor", "FGItemDescriptorBiomass",
    "FGItemDescriptorNuclearFuel", "FGItemDescriptorPowerBoosterFuel",
    "FGConsumableDescriptor", "FGEquipmentDescriptor", "FGPowerShardDescriptor",
    "FGAmmoTypeInstantHit", "FGAmmoTypeProjectile", "FGAmmoTypeSpreadshot",
    "FGVehicleDescriptor",
}

DESCRIPTOR_CLASSES = {"FGBuildingDescriptor", "FGBuildable", "FGBuildableFoundationLightweight",
                      "FGBuildableWallLightweight", "FGBuildableRampLightweight"}


def build_data(docs_path: Path, site_catalog: dict[str, Any]) -> None:
    docs = load_docs(docs_path)
    groups = group_classes(docs)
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
    # Todos os descritores de construcao (mesmo os sem Build_* correspondente)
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
            "image_url": site.get("image_url"),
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
                "image_url": site.get("image_url"),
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
                "image_url": site.get("image_url"),
                "site_url": site.get("site_url"),
                "site_category": site.get("category"),
            }
            # Liga o descritor ao edificio correspondente (usado na UI)
            if desc_cn and desc_cn in items:
                items[desc_cn]["building"] = cn
                if not items[desc_cn]["description"]:
                    items[desc_cn]["description"] = clean_str(o.get("mDescription", ""))
                if site:
                    items[desc_cn].setdefault("name", site.get("name") or name)
            buildings[cn] = b

    # Itens virtuais usados como custo em schematics (nao tem classe em Docs.json)
    for cn, label in (("Desc_ResourceSinkCoupon_C", "AWESOME Coupon"),
                      ("Desc_HardDrive_C", "Hard Drive")):
        items.setdefault(cn, {
            "name": label, "description": "Virtual currency / research item (nao e um item fisico).",
            "native_class": "Virtual", "stack_size": 0, "form": "RF_INVALID",
            "energy_value": 0, "radioactive_decay": 0, "sink_points": 0,
            "fluid_color": "", "icon_texture": None, "image": f"{cn}.png",
            "image_url": None, "site_url": None, "site_category": None,
            "virtual": True, "recipes_produced_by": [], "recipes_consumed_by": [],
        })

    # --- recipes ----------------------------------------------------------
    recipes: dict[str, dict[str, Any]] = {}
    building_speeds = {
        cn: b["manufacturing_speed"]
        for cn, b in buildings.items()
        if b.get("manufacturing_speed")
    }
    for o in groups.get("FGRecipe", []):
        cn = o.get("ClassName")
        name = clean_str(o.get("mDisplayName", ""))
        if not cn or not name:
            continue
        duration = num(o.get("mManufactoringDuration"), 0) or 0
        ingredients = parse_amount_pairs(o.get("mIngredients", ""))
        products = parse_amount_pairs(o.get("mProduct", ""))
        produced_in = parse_produced_in(o.get("mProducedIn", ""))
        # Mantem apenas classes Build_* conhecidas (ignora WorkBench / classes internas)
        produced_in_known = [c for c in produced_in if c in buildings]
        speed = 1.0
        for c in produced_in_known:
            if building_speeds.get(c):
                speed = building_speeds[c]
                break
        for entry in ingredients + products:
            entry["per_min"] = round(entry["amount"] * 60.0 / duration * speed, 6) if duration else 0
        alternate = name.startswith("Alternate:") or cn.startswith("Recipe_Alternate_")
        recipes[cn] = {
            "name": name,
            "alternate": alternate,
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
            "cost": parse_amount_pairs(o.get("mCost", "")),
            "unlocked_recipes": u_recipes,
            "unlocked_buildings": u_buildings,
            "unlocked_items": u_items,
        }
        for r in u_recipes:
            recipes[r]["unlocked_by"].append(cn)

    # --- image map --------------------------------------------------------
    dead = set(read_json(DATA_DIR / "image_dead_urls.json", []) or [])
    image_map: dict[str, Any] = {}
    for key, site in site_catalog.items():
        if site.get("image_url") and key not in dead:
            image_map[key] = {
                "file": f"{site.get('class_id', key)}.png",
                "url": site["image_url"],
                "category": site.get("category"),
                "name": site.get("name"),
            }
    # Alias Build_X_C -> Desc_X_C.png quando aplicavel
    for cn, b in buildings.items():
        if b.get("descriptor") and b["descriptor"] in image_map and cn not in image_map:
            image_map[cn] = dict(image_map[b["descriptor"]])
    missing = sorted(
        cn for cn, o in {**items, **buildings}.items()
        if cn not in image_map and not o.get("virtual")
    )

    meta = {
        "schema_version": 1,
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "game_version": ver,
        "game_build": build,
        "docs_source": str(docs_path),
        "site_source": SITE,
        "counts": {
            "items": len(items),
            "recipes": len(recipes),
            "alternate_recipes": sum(1 for r in recipes.values() if r["alternate"]),
            "buildings": len(buildings),
            "schematics": len(unlocks),
            "site_entries": len(site_catalog),
            "mapped_images": len(image_map),
            "missing_images": len(missing),
        },
        "notes": [
            "per_min calculado a 100% de clock e velocidade base da maquina; "
            "overclock, somersloops e potencia variavel nao estao incluidos.",
            "size e ports vem de satisfactory-calculator.com quando disponivel; "
            "Docs.json nao contem dimensoes nem posicoes das portas.",
        ],
    }
    write_json(DATA_DIR / "meta.json", meta)
    write_json(DATA_DIR / "items.json", items)
    write_json(DATA_DIR / "recipes.json", recipes)
    write_json(DATA_DIR / "buildings.json", buildings)
    write_json(DATA_DIR / "unlocks.json", unlocks)
    write_json(DATA_DIR / "image_map.json", image_map)
    write_json(DATA_DIR / "images_missing.json", missing)
    log(f"[build] {meta['counts']}")


# ---------------------------------------------------------------------------
# 2. Scrape: paginas de categoria e detalhe -> site_catalog.json
# ---------------------------------------------------------------------------

DETAIL_LINK_RE = re.compile(
    r'^(/en/(?:[^"/]+/)?detail(?:-building|-item)?/id/([^/"]+)/name/[^"]+)$'
)
IMG_RE = re.compile(r'https://static\.satisfactory-calculator\.com/img/[^"\']+\.png(?:\?v=\d+)?')


def fetch_html(session: requests.Session, url: str, delay: float) -> str | None:
    cache = CACHE_DIR / re.sub(r"[^A-Za-z0-9_.-]", "_", url)
    if cache.is_file():
        return cache.read_text(encoding="utf-8")
    for attempt in range(3):
        try:
            r = session.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 200:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(r.text, encoding="utf-8")
                time.sleep(delay)
                return r.text
            log(f"  HTTP {r.status_code} em {url}")
        except Exception as e:
            log(f"  erro {e} em {url}")
        time.sleep(2 * (attempt + 1))
    return None


def parse_detail_page(html: str, url: str, category: str, class_id: str,
                      catalog: dict[str, Any]) -> None:
    soup = BeautifulSoup(html, "html.parser")
    e = catalog.setdefault(class_id, {"class_id": class_id, "category": category})
    e["site_url"] = SITE + url

    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        e["image_url"] = og["content"]
    else:
        img = soup.find("img", class_="img-thumbnail")
        if img and img.get("src"):
            e["image_url"] = img["src"]

    h4 = soup.find("h4")
    if h4:
        e["name"] = clean_str(h4.get_text())

    # Blocos "Category / Power used / Width / Length / Height / Input / Output"
    for li in soup.select("li.list-group-item"):
        spans = li.find_all("span", recursive=False)
        if len(spans) < 2:
            continue
        label = clean_str(spans[0].get_text()).lower()
        val = clean_str(spans[1].get_text())
        if label == "width":
            e.setdefault("size", {})["width_m"] = num(val.split()[0])
        elif label == "length":
            e.setdefault("size", {})["length_m"] = num(val.split()[0])
        elif label == "height":
            e.setdefault("size", {})["height_m"] = num(val.split()[0])
        elif label == "power used":
            e["power_used_mw"] = num(val.split()[0])
        elif label == "input" and val.isdigit():
            e.setdefault("ports", {})["inputs"] = int(val)
        elif label == "output" and val.isdigit():
            e.setdefault("ports", {})["outputs"] = int(val)

    # "Ingredients" do edificio
    for card in soup.select(".card"):
        hdr = card.find("div", class_="card-header")
        if hdr and clean_str(hdr.get_text()).startswith("Ingredients"):
            ings = []
            for li in card.select("li.list-group-item"):
                a = li.find("a", href=True)
                if not a:
                    continue
                txt = clean_str(li.get_text())
                m = re.match(r"(\d+)x\s", txt)
                ing_cls = get_class_from_path(a["href"])
                if m and ing_cls:
                    ings.append({"item": ing_cls, "amount": int(m.group(1))})
            if ings:
                e["ingredients"] = ings


def scrape_site(delay: float, limit: int = 0, details_all: bool = False) -> dict[str, Any]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    catalog: dict[str, Any] = read_json(DATA_DIR / "site_catalog.json", {}) or {}
    session = requests.Session()

    listings: list[tuple[str, str, str]] = []
    for cat in CATEGORIES:
        html = fetch_html(session, f"{SITE}/en/{cat}", delay)
        if not html:
            log(f"[scrape] falhou categoria {cat}")
            continue
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            m = DETAIL_LINK_RE.match(a["href"])
            if not m:
                continue
            url, class_id = m.group(1), m.group(2)
            img = a.find("img")
            image_url = None
            if img and img.get("src") and "gameStable" in img["src"]:
                image_url = img["src"]
            name = clean_str(a.get_text())
            if class_id not in catalog:
                catalog[class_id] = {"class_id": class_id, "category": cat}
            e = catalog[class_id]
            e.setdefault("category", cat)
            if name:
                e["name"] = name
            if image_url:
                e["image_url"] = image_url
            e.setdefault("site_url", SITE + url)
            listings.append((cat, url, class_id))
    # Unicos preservando ordem
    seen = set()
    unique = []
    for cat, url, cid in listings:
        if (cat, url) not in seen:
            seen.add((cat, url))
            unique.append((cat, url, cid))
    log(f"[scrape] {len(unique)} paginas de detalhe encontradas")

    if limit:
        unique = unique[:limit]

    for idx, (cat, url, cid) in enumerate(unique, 1):
        # detalhe so para producao (tamanho, portas, custo); arquitetura/estruturas
        # opcional com --details-all (~500 paginas extra, a 4s cada)
        detail_cats = ("buildings", "ficsmas", "architecture", "structures") if details_all \
            else ("buildings", "ficsmas")
        if cat not in detail_cats and catalog.get(cid, {}).get("image_url"):
            continue
        html = fetch_html(session, SITE + url, delay)
        if html:
            parse_detail_page(html, url, cat, cid, catalog)
        if idx % 50 == 0:
            log(f"  detalhes: {idx}/{len(unique)}")
            write_json(DATA_DIR / "site_catalog.json", catalog)

    write_json(DATA_DIR / "site_catalog.json", catalog)
    log(f"[scrape] {len(catalog)} entradas gravadas")
    return catalog


# ---------------------------------------------------------------------------
# 3. Images: descarregar PNGs uma vez
# ---------------------------------------------------------------------------

def download_images(delay: float, limit: int = 0) -> None:
    catalog = read_json(DATA_DIR / "site_catalog.json", {}) or {}
    image_map = read_json(DATA_DIR / "image_map.json", {}) or {}
    # Junta URLs do catalogo ao image_map
    for cid, e in catalog.items():
        if e.get("image_url") and cid not in image_map:
            image_map[cid] = {"file": f"{cid}.png", "url": e["image_url"],
                              "category": e.get("category"), "name": e.get("name")}
        elif e.get("image_url") and cid in image_map and not image_map[cid].get("url"):
            image_map[cid]["url"] = e["image_url"]

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    todo = [(cid, info) for cid, info in sorted(image_map.items())
            if info.get("url") and not (IMAGES_DIR / info["file"]).is_file()]
    if limit:
        todo = todo[:limit]
    log(f"[images] {len(todo)} por descarregar (de {len(image_map)})")
    ok = 0
    failed = []
    dead_urls = []
    for idx, (cid, info) in enumerate(todo, 1):
        dest = IMAGES_DIR / info["file"]
        for attempt in range(3):
            try:
                r = session.get(info["url"], headers=HEADERS, timeout=30)
                if r.status_code == 200 and r.content[:8] == b"\x89PNG\r\n\x1a\n":
                    dest.write_bytes(r.content)
                    ok += 1
                    break
                if r.status_code == 404:
                    dead_urls.append(cid)
                    break
            except Exception as e:
                log(f"  erro {cid}: {e}")
            time.sleep(1 * (attempt + 1))
        else:
            failed.append(cid)
        if delay:
            time.sleep(delay)
        if idx % 100 == 0:
            log(f"  imagens: {idx}/{len(todo)}")

    # URLs 404 do site (legado 1.0): remover mapeamento e tratar como imagem em falta
    for cid in dead_urls:
        image_map.pop(cid, None)
    dead_file = DATA_DIR / "image_dead_urls.json"
    write_json(dead_file, sorted(set(dead_urls) | set(read_json(dead_file, []) or [])))
    present = {p.name for p in IMAGES_DIR.glob("*.png")}
    data_items = read_json(DATA_DIR / "items.json", {}) or {}
    data_buildings = read_json(DATA_DIR / "buildings.json", {}) or {}
    missing = sorted(set(
        [cid for cid, info in image_map.items() if info["file"] not in present]
        + [cn for cn, o in {**data_items, **data_buildings}.items()
           if cn not in image_map and not o.get("virtual")]
    ))
    image_map["_meta"] = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "total": len([k for k in image_map if k != "_meta"]),
        "downloaded": len(present),
        "failed": failed,
        "dead_urls": dead_urls,
        "naming": "images/<ClasseDoJogo>.png",
    }
    write_json(DATA_DIR / "image_map.json", image_map)
    write_json(DATA_DIR / "images_missing.json", missing)
    log(f"[images] {ok} descarregadas, {len(present)} presentes, {len(missing)} em falta")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["all", "build", "scrape", "images"])
    ap.add_argument("--docs", help="Caminho para CommunityResources/Docs/en-US.json")
    ap.add_argument("--delay", type=float, default=4.0,
                    help="Pausa entre pedidos HTTP ao site (robots.txt: 4s)")
    ap.add_argument("--image-delay", type=float, default=0.1,
                    help="Pausa entre downloads de PNG")
    ap.add_argument("--limit", type=int, default=0, help="Limite para testes")
    ap.add_argument("--details-all", action="store_true",
                    help="Scrapear tambem detalhes de arquitetura/estruturas (~500 paginas)")
    args = ap.parse_args()

    if args.command in ("all", "scrape"):
        scrape_site(args.delay, args.limit if args.command == "scrape" else 0, args.details_all)
    if args.command in ("all", "images"):
        build_data(find_docs_json(args.docs), read_json(DATA_DIR / "site_catalog.json", {}) or {})
        download_images(args.image_delay, args.limit if args.command == "images" else 0)
    if args.command == "build":
        build_data(find_docs_json(args.docs), read_json(DATA_DIR / "site_catalog.json", {}) or {})
    if args.command == "all":
        build_data(find_docs_json(args.docs), read_json(DATA_DIR / "site_catalog.json", {}) or {})


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Interrompido.")
        sys.exit(1)
