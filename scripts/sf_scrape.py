#!/usr/bin/env python3
"""Scrape de metadados do satisfactory-calculator (HTML apenas; sem downloads de imagens)."""

from __future__ import annotations

import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup

from sf_common import (
    CACHE_DIR, CATEGORIES, DATA_DIR, HEADERS, SITE, clean_str, get_class_from_path,
    log, num, read_collection, write_collection,
)

DETAIL_LINK_RE = re.compile(
    r'^(/en/(?:[^"/]+/)?detail(?:-building|-item)?/id/([^/"]+)/name/[^"]+)$'
)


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
    catalog, _ = read_collection("site_catalog")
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
            e = catalog.setdefault(class_id, {"class_id": class_id, "category": cat})
            e.setdefault("category", cat)
            if name:
                e["name"] = name
            if image_url:
                e["image_url"] = image_url
            e.setdefault("site_url", SITE + url)
            listings.append((cat, url, class_id))
    seen: set[tuple[str, str]] = set()
    unique = []
    for cat, url, cid in listings:
        if (cat, url) not in seen:
            seen.add((cat, url))
            unique.append((cat, url, cid))
    log(f"[scrape] {len(unique)} paginas de detalhe encontradas")
    if limit:
        unique = unique[:limit]

    detail_cats = (("buildings", "ficsmas", "architecture", "structures")
                   if details_all else ("buildings", "ficsmas"))
    for idx, (cat, url, cid) in enumerate(unique, 1):
        if cat not in detail_cats and catalog.get(cid, {}).get("image_url"):
            continue
        html = fetch_html(session, SITE + url, delay)
        if html:
            parse_detail_page(html, url, cat, cid, catalog)
        if idx % 50 == 0:
            log(f"  detalhes: {idx}/{len(unique)}")
    write_catalog(catalog)
    log(f"[scrape] {len(catalog)} entradas gravadas")
    return catalog


def write_catalog(catalog: dict[str, Any]) -> dict[str, Any]:
    buckets: dict[str, dict[str, Any]] = {}
    for cid, e in sorted(catalog.items()):
        buckets.setdefault(str(e.get("category") or "uncategorized"), {})[cid] = e
    return write_collection("site_catalog", buckets, extra_meta={"split_by": "category"})
