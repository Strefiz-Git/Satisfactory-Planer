"""Índice do Codex (sem Qt): entradas, receitas, «Usado em» e bloqueios, feito uma vez por GameData."""
from dataclasses import dataclass
from fractions import Fraction

from .core.recipes import unlocked
from .i18n import tr

CATEGORIES = ("parts", "equipment", "buildings", "vehicles")
EQUIPMENT = ("FGEquipmentDescriptor", "FGConsumableDescriptor")
BUILDING_CLASS = "FGBuildingDescriptor"
CRAFTERS = {"BP_WorkBenchComponent_C": "Crafting Bench", "BP_WorkshopComponent_C": "Equipment Workshop",
            "BP_BuildGun_C": "Build Gun", "FGBuildGun": "Build Gun"}

# Textos gerados em scripts/sf_build.py para a classe «Virtual» estão errados
# (ambos são itens físicos) e o Pillar Top só traz o próprio nome no Docs.json.
# Corrigidos cá sem alterar data/.
_DESCRIPTIONS = {
    "Desc_HardDrive_C":
        "Contém dados FICSIT. Encontra-se em locais de acidente e analisa-se no MAM "
        "para obter receitas alternativas e pesquisas.",
    "Desc_ResourceSinkCoupon_C":
        "Cupão especial obtido ao depositar itens no AWESOME Sink. "
        "Usado para comprar planos e recompensas na Loja AWESOME.",
    "Build_PillarTop_C":
        "Topo decorativo de pilar, removido do jogo na Update 5 e substituído "
        "pelo Suporte de Pilar Grande.",
}

# Estes 6 edifícios do jogo não têm entrada em data/buildings (o extractor saltou-os),
# mas têm descriptor em data/items, receita de construção em data/recipes, nome em
# data/site_catalog e ícone em images/. Nomes e descrições abaixo vêm do
# CommunityResources/Docs/en-US.json do próprio jogo (Build_*).
_PATH_DESC = ("Vehicle Paths define roads that the vehicles can drive on to "
              "automatically transfer resources across the vehicle stations.")
_EXTRA_BUILDINGS = {
    "Desc_PipeHyperStart_C": "Powers up a Hypertube system and allows it to be entered.",
    "Desc_VehiclePath_Explorer_C": _PATH_DESC + "\n\nVehicle: Explorer",
    "Desc_VehiclePath_FactoryCart_C": _PATH_DESC + "\n\nVehicle: Factory Cart",
    "Desc_VehiclePath_Tractor_C": _PATH_DESC + "\n\nVehicle: Tractor",
    "Desc_VehiclePath_Truck_C": _PATH_DESC + "\n\nVehicle: Truck/Fluid Truck",
    "Desc_VehiclePath_Universal_C": _PATH_DESC + "\n\nVehicle: Universal (Tractor/Truck/Fluid Truck/Explorer)",
}

# Edifícios antigos/legacy que não constam da lista do jogo; mantêm-se em data/ e
# em entry_of para não partir referências, mas ficam fora da lista e da pesquisa.
_HIDDEN_BUILDINGS = frozenset({
    "Build_JumpPad_C", "Build_JumpPadTilted_C", "Build_PillarTop_C",
    "Build_Stairs_Left_01_C", "Build_Stairs_Right_01_C",
    "Build_Wall_Conveyor_8x4_04_C", "Build_Wall_Conveyor_8x4_04_Steel_C",
})


def description(data, key: str) -> str:
    """Descrição da entrada no Codex; `tr` mantém PT/EN/ES nas chaves corrigidas."""
    if key in _DESCRIPTIONS:
        return tr(_DESCRIPTIONS[key])
    if key in _EXTRA_BUILDINGS:
        return _EXTRA_BUILDINGS[key]
    info = data.items.get(key) or data.buildings.get(key, {})
    return info.get("description", "")


@dataclass(frozen=True)
class Entry:
    key: str
    name: str
    category: str
    variants: tuple = ()          # só nos edifícios: chaves de data.buildings


@dataclass(frozen=True)
class CodexRecipe:
    key: str
    name: str
    alternate: bool
    kind: str                     # "machine" | "manual" | "build"
    inputs: tuple                 # ((item, quantidade por ciclo), ...)
    outputs: tuple
    duration: Fraction | None     # None: os dados não a têm
    machine: str
    crafted_in: tuple
    unlocked_by: tuple
    power_constant: float = 0
    power_factor: float = 0

    def per_min(self, amount):
        """Só nas receitas de máquina; as manuais e de construção não têm /min."""
        return amount * 60 / self.duration if self.kind == "machine" and self.duration else None


class CodexIndex:
    def __init__(self, data):
        self.data = data
        self.entries, self.entry_of, self.hidden = {}, {}, frozenset()
        self.producers, self.consumers = {}, {}      # item -> [receitas de máquina e manuais]
        self.builds, self.built_with = {}, {}        # edifício -> receita; item -> {entradas}
        self.producible = frozenset(data.producible_items())
        self._add_items()
        self._add_buildings()
        self._add_recipes()
        for entry in self.entries.values():
            for variant in entry.variants:
                for item, _ in self.cost(variant):
                    self.built_with.setdefault(item, set()).add(entry.key)

    @classmethod
    def of(cls, data) -> "CodexIndex":
        if getattr(data, "_codex", None) is None:
            data._codex = cls(data)
        return data._codex

    def _add_items(self):
        for key, item in self.data.items.items():
            native = item.get("native_class") or ""
            if native == BUILDING_CLASS:
                continue
            # No jogo, munições/projectéis aparecem nas Peças, tal como os outros itens.
            category = ("equipment" if native in EQUIPMENT else
                        "vehicles" if native == "FGVehicleDescriptor" else "parts")
            self.entries[key] = Entry(key, self.data.item_name(key), category)
            self.entry_of[key] = key

    def _add_buildings(self):
        groups = {}
        for key, building in self.data.buildings.items():
            groups.setdefault(building.get("name") or key, []).append(key)
        for name, keys in groups.items():
            keys.sort()
            self.entries[keys[0]] = Entry(keys[0], name, "buildings", variants=tuple(keys))
            for key in keys:
                self.entry_of[key] = keys[0]
                descriptor = self.data.buildings[key].get("descriptor")
                if descriptor:
                    self.entry_of.setdefault(descriptor, keys[0])
        for key, item in self.data.items.items():
            if item.get("building") in self.data.buildings:
                self.entry_of.setdefault(key, self.entry_of[item["building"]])
        for key in _EXTRA_BUILDINGS:
            if key not in self.data.items:
                continue
            self.entries[key] = Entry(key, self.data.item_name(key), "buildings", variants=(key,))
            self.entry_of[key] = key
            self.entry_of.setdefault(key.replace("Desc_", "Build_", 1), key)
        self.hidden = frozenset(_HIDDEN_BUILDINGS & set(self.entries))

    def _building_of(self, product: str):
        building = self.data.items.get(product, {}).get("building")
        if building in self.data.buildings:
            return building
        return self._descriptors.get(product)

    def _add_recipes(self):
        # o campo `descriptor` manda; sem ele, Build_X corresponde a Desc_X
        self._descriptors = {k.replace("Build_", "Desc_", 1): k for k in self.data.buildings}
        self._descriptors.update({b["descriptor"]: k for k, b in self.data.buildings.items()
                                  if b.get("descriptor")})
        self._descriptors.update({k: k for k in _EXTRA_BUILDINGS})
        for key, raw in self.data.raw_recipes.items():
            products = raw.get("products") or []
            if not products:
                continue
            produced = raw.get("produced_in") or []
            first = products[0]["item"]
            building = None if produced else self._building_of(first)
            is_building = building or self.data.items.get(first, {}).get("native_class") == BUILDING_CLASS
            kind = "machine" if produced else "build" if is_building else "manual"
            amounts = lambda rows: tuple((e["item"], self.data._amount(e)) for e in rows)
            duration = raw.get("duration_s")
            recipe = CodexRecipe(
                key=key, name=raw.get("name") or key, alternate=raw.get("alternate", False),
                kind=kind, inputs=amounts(raw.get("ingredients") or []), outputs=amounts(products),
                duration=Fraction(str(duration)) if duration else None,
                machine=produced[0] if produced else "",
                crafted_in=tuple(raw.get("crafted_in") or ()),
                unlocked_by=tuple(raw.get("unlocked_by") or ()),
                power_constant=raw.get("power_constant_mw") or 0,
                power_factor=raw.get("power_factor") or 0)
            if kind == "build":
                if building:                       # as sem edifício ficam de fora
                    self.builds.setdefault(building, recipe)
                continue
            for item, _ in recipe.outputs:
                self.producers.setdefault(item, []).append(recipe)
            for item, _ in recipe.inputs:
                self.consumers.setdefault(item, []).append(recipe)
        for item, found in self.producers.items():   # principal primeiro, alternativas no fim
            found.sort(key=lambda r: (r.alternate, r.outputs[0][0] != item,
                                      r.kind != "machine", r.name))
        for found in self.consumers.values():
            found.sort(key=lambda r: (r.alternate, r.name))

    def cost(self, building: str) -> list:
        """Como `data.build_cost`: o próprio; senão a receita de construção mapeada."""
        own = self.data.buildings.get(building, {}).get("build_cost")
        if own:
            return [(c["item"], c["amount"]) for c in own]
        recipe = self.builds.get(building)
        return list(recipe.inputs) if recipe else []

    def recipe_locked(self, recipe, options) -> bool:
        return not unlocked(self.data, recipe, options)

    def locked(self, entry: Entry, options) -> bool:
        """Só com informação: há receitas e estão todas bloqueadas."""
        if entry.variants:
            found = [self.builds[v] for v in entry.variants if v in self.builds]
        elif self.data.is_resource(entry.key):
            return False                  # vêm de extratores; as receitas são só conversões
        else:
            found = self.producers.get(entry.key, [])
        return bool(found) and all(self.recipe_locked(r, options) for r in found)

    def crafters(self, recipe) -> list:
        """Nomes de onde a receita se faz (a bancada automática antiga não se mostra)."""
        names = []
        for key in recipe.crafted_in or ((recipe.machine,) if recipe.machine else ()):
            if key == "FGBuildableAutomatedWorkBench":
                continue
            name = CRAFTERS.get(key) or self.data.building_name(key)
            if name not in names:
                names.append(name)
        return names

    def power(self, recipe) -> tuple:
        """(mínimo, máximo) em MW; () sem máquina ou sem dado."""
        if recipe.kind != "machine":
            return ()
        fixed = self.data.buildings.get(recipe.machine, {}).get("power_consumption_mw") or 0
        low = fixed or recipe.power_constant
        high = fixed or recipe.power_constant + recipe.power_factor
        return (low, high) if high else ()
