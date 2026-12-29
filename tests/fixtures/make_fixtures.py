"""Recria os dados mínimos de teste a partir de data/ (só o que os testes usam)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "data"
RECIPES = ["IngotIron", "IronPlate", "IronRod", "Screw", "IronPlateReinforced", "ModularFrame",
           "Silica", "QuartzCrystal", "ConveyorAttachmentSplitter", "ConveyorAttachmentMerger",
           "ConveyorBeltMk1", "ConveyorBeltMk2", "Foundation_8x1_01"]


def read(collection):
    folder, merged = ROOT / "data" / collection, {}
    for name in json.loads((folder / "index.json").read_text("utf-8"))["files"]:
        merged.update(json.loads((folder / name).read_text("utf-8")))
    return merged


def write(collection, content):
    folder = OUT / collection
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.json").write_text(json.dumps({"files": ["all.json"]}), "utf-8")
    (folder / "all.json").write_text(json.dumps(content, indent=1, ensure_ascii=False), "utf-8")


def main():
    recipes, items, buildings, unlocks = map(read, ("recipes", "items", "buildings", "unlocks"))
    chosen = {f"Recipe_{n}_C": recipes[f"Recipe_{n}_C"] for n in RECIPES}
    used = {e["item"] for r in chosen.values() for e in r["ingredients"] + r["products"]}
    machines = {p for r in chosen.values() for p in r["produced_in"]} | {
        "Build_MinerMk1_C", "Build_MinerMk2_C"}
    schematics = {s for r in chosen.values() for s in r["unlocked_by"]}
    write("recipes", chosen)
    write("items", {k: {"name": v["name"], "form": v["form"], "native_class": v["native_class"]}
                    for k, v in items.items() if k in used})
    write("buildings", {k: {f: v for f, v in buildings[k].items() if f not in
                            ("description", "site_url")} for k, v in buildings.items() if k in machines})
    write("unlocks", {k: v for k, v in unlocks.items() if k in schematics})


if __name__ == "__main__":
    main()
