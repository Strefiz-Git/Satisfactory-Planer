"""Único ponto de acesso a data/ e images/."""
import json
import re
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from . import paths

FLUID_FORMS = {"RF_LIQUID", "RF_GAS"}

# Nomes apresentados na interface que divergem do Docs.json; não altera chaves,
# receitas nem desbloqueios (o FICSIT Coupon continua Desc_ResourceSinkCoupon_C).
# Os 6 edifícios sem entrada em data/buildings têm o nome no Build_* do Docs.json.
_NAMES = {
    "Desc_ResourceSinkCoupon_C": "FICSIT Coupon",
    "Desc_PipeHyperStart_C": "Hypertube Entrance",
    "Desc_VehiclePath_Explorer_C": "Explorer Vehicle Path",
    "Desc_VehiclePath_FactoryCart_C": "Factory Cart Vehicle Path",
    "Desc_VehiclePath_Tractor_C": "Tractor Vehicle Path",
    "Desc_VehiclePath_Truck_C": "Truck Vehicle Path",
    "Desc_VehiclePath_Universal_C": "Universal Vehicle Path",
}


@dataclass
class Recipe:
    key: str
    name: str
    alternate: bool
    inputs: dict
    outputs: dict
    machine: str
    unlocked_by: list = field(default_factory=list)
    power_constant: float = 0
    power_factor: float = 0

    @property
    def event(self) -> bool:
        text = " ".join([self.key, *self.inputs, *self.outputs])
        return any(w in text for w in ("Xmas", "XMas", "Ficsmas", "Desc_Gift", "Desc_Snow", "Snowball", "CandyCane"))


class GameData:
    def __init__(self, data_dir: Path | None = None, images_dir: Path | None = None):
        self.data_dir = Path(data_dir or paths.resolve("data_dir"))
        self.images_dir = Path(images_dir or paths.resolve("images_dir"))
        self.items = self._collection("items")
        self.buildings = self._collection("buildings")
        self.schematics = self._collection("unlocks")
        self.raw_recipes = self._collection("recipes")     # completas, para o Codex
        self.recipes: dict[str, Recipe] = {}
        self.build_recipes: dict[str, list] = {}
        for key, raw in self.raw_recipes.items():
            self._add_recipe(key, raw)

    def _collection(self, name: str) -> dict:
        folder = self.data_dir / name
        index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
        merged = {}
        for filename in index["files"]:
            merged.update(json.loads((folder / filename).read_text(encoding="utf-8")))
        return merged

    def _amount(self, entry: dict) -> Fraction:
        amount = Fraction(str(entry["amount"]))
        return amount / 1000 if self.is_fluid(entry["item"]) else amount

    def _add_recipe(self, key: str, raw: dict) -> None:
        produced = raw.get("produced_in") or []
        if not produced:
            for product in raw.get("products", []):
                cost = [(i["item"], int(i["amount"])) for i in raw.get("ingredients", [])]
                self.build_recipes.setdefault(product["item"], cost)
            return
        rate = Fraction(60) / Fraction(str(raw["duration_s"]))
        self.recipes[key] = Recipe(
            key=key, name=raw["name"], alternate=raw.get("alternate", False),
            inputs={e["item"]: self._amount(e) * rate for e in raw["ingredients"]},
            outputs={e["item"]: self._amount(e) * rate for e in raw["products"]},
            machine=produced[0], unlocked_by=raw.get("unlocked_by") or [],
            power_constant=raw.get("power_constant_mw") or 0,
            power_factor=raw.get("power_factor") or 0)

    def is_fluid(self, item: str) -> bool:
        return self.items.get(item, {}).get("form") in FLUID_FORMS

    def is_resource(self, item: str) -> bool:
        return self.items.get(item, {}).get("native_class") == "FGResourceDescriptor"

    def item_name(self, item: str) -> str:
        return _NAMES.get(item) or self.items.get(item, {}).get("name", item)

    def building_name(self, key: str) -> str:
        return self.buildings.get(key, {}).get("name", key)

    def building_size(self, key: str) -> tuple:
        size = self.buildings.get(key, {}).get("size") or {}
        return size.get("width_m") or 8, size.get("length_m") or 10

    def somersloop_slots(self, key: str) -> int:
        return self.buildings.get(key, {}).get("shard_slot_size") or 0

    def build_cost(self, building: str) -> list:
        """Custo de construção: do edifício ou, se vazio, da receita de construção."""
        own = self.buildings.get(building, {}).get("build_cost")
        if own:
            return [(c["item"], c["amount"]) for c in own]
        return self.build_recipes.get(building.replace("Build_", "Desc_", 1), [])

    # O Docs.json usa por vezes nomes de Desc_* diferentes dos Build_* com o mesmo
    # icon_texture (ver data/image_map); estes são os casos de ordem dos tokens / escala.
    _IMAGE_ALIASES = {
        "Build_Foundation_ConcretePolished_8x2_2_C": "Foundation_ConcretePolished_8x2_C",
        "Build_Foundation_ConcretePolished_8x4_C": "Foundation_ConcretePolished_8x4_C",
        "Build_WalkwayTrun_C": "Desc_WalkwayTurn_C",
        "Build_CatwalkCorner_C": "Desc_CatwalkTurn_C",
    }

    @classmethod
    def _image_candidates(cls, class_name: str) -> list[str]:
        names = [class_name,
                 class_name.replace("Build_", "Desc_", 1),
                 class_name.replace("Desc_", "Build_", 1),
                 class_name.removeprefix("Build_").removeprefix("Desc_")]
        alias = cls._IMAGE_ALIASES.get(class_name)
        if alias:
            names.append(alias)
        # Build_Wall_<Material>_(Flip)Tris_8x<N>_C <-> Desc_Wall_<Material>_8x<N>_(Flip)Tris_C
        wall = re.fullmatch(r"(?:Build|Desc)_Wall_(\w+?)_((?:Flip)?Tris)_8x(\d+)_C", class_name)
        if wall:
            prefix = "Desc" if class_name.startswith("Build_") else "Build"
            names.append(f"{prefix}_Wall_{wall.group(1)}_8x{wall.group(3)}_{wall.group(2)}_C")
        # Build_QuarterPipeMiddle_<Material>_8x<N>_C <-> Desc_QuarterPipeMiddle_<Material>_4x<N>_C
        pipe = re.fullmatch(r"(?:Build|Desc)_QuarterPipeMiddle_(\w+)_([48])x(\d+)_C", class_name)
        if pipe:
            prefix = "Desc" if class_name.startswith("Build_") else "Build"
            other = "4" if pipe.group(2) == "8" else "8"
            names.append(f"{prefix}_QuarterPipeMiddle_{pipe.group(1)}_{other}x{pipe.group(3)}_C")
        return names

    def image_path(self, class_name: str) -> Path | None:
        for name in self._image_candidates(class_name):
            path = self.images_dir / f"{name}.png"
            if path.exists():
                return path
        return None

    def producible_items(self) -> list:
        found = {i for r in self.recipes.values() if not r.event for i in r.outputs}
        return sorted((i for i in found if not self.is_resource(i)), key=self.item_name)

    def resources(self) -> list:
        return sorted((i for i in self.items if self.is_resource(i)), key=self.item_name)

    def alternates(self) -> list:
        return sorted((r for r in self.recipes.values() if r.alternate and not r.event), key=lambda r: r.name)
