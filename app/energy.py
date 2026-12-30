"""Cálculo isolado do modo Energia (não usado pelo modo Produtos)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from .i18n import tr

DATA_FILE = Path(__file__).parent / "resources" / "energy_data.json"
GEOTHERMAL = "Build_GeneratorGeoThermal_C"
WATER = "Desc_Water_C"


def exact(value) -> Fraction:
    """Recupera a fração exata das dízimas do JSON (50/7, 25/6)."""
    return Fraction(str(value)).limit_denominator(1000)


@lru_cache(maxsize=1)
def load() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class EnergyResult:
    power_mw: Fraction
    inputs: dict[str, Fraction]   # item -> por minuto (fluidos em m³/min)
    outputs: dict[str, Fraction]  # resíduos por minuto


def calculate(generator: str, fuel: str | None = None, count: int = 1,
              clock: float = 100, purity: str = "normal") -> EnergyResult:
    spec = load()["generators"].get(generator)
    if spec is None:
        raise ValueError(tr("Gerador desconhecido: {name}", name=generator))
    if count < 0:
        raise ValueError(tr("O número de geradores não pode ser negativo"))
    if generator == GEOTHERMAL:
        if clock != 100:
            raise ValueError(tr("O geotérmico não aceita overclock"))
        average = exact(spec["power_mw"][purity]["average"])
        return EnergyResult(average * count, {}, {})
    if not 1 <= clock <= spec["max_clock_percent"]:
        raise ValueError(tr("O clock tem de estar entre 1% e 250%"))
    row = next((f for f in spec["fuels"] if f["item"] == fuel), None)
    if row is None:
        raise ValueError(tr("Combustível não aceite: {name}", name=fuel))
    factor = Fraction(str(round(clock, 4))) / 100 * count
    inputs = {fuel: exact(row["fuel_per_min"]) * factor}
    if row["water_m3_per_min"]:
        inputs[WATER] = exact(row["water_m3_per_min"]) * factor
    outputs = {}
    if row["waste_item"]:
        outputs[row["waste_item"]] = exact(row["waste_per_min"]) * factor
    return EnergyResult(exact(spec["power_mw"]) * factor, inputs, outputs)


def shards_needed(clock: float) -> int:
    """Shards por gerador: um por cada +50% acima de 100%."""
    return sum(clock > limit for limit in (100, 150, 200))


def augmented_power(production_mw, unfueled: int = 0, fueled: int = 0):
    """Devolve (produção na rede, Alien Power Matrix por minuto)."""
    apa = load()["alien_power_augmenter"]
    base = Fraction(production_mw) + (unfueled + fueled) * exact(apa["independent_power_mw"])
    boost = (unfueled * exact(apa["grid_boost_percent_unfueled"])
             + fueled * exact(apa["grid_boost_percent_fueled"])) / 100
    return base * (1 + boost), fueled * exact(apa["fuel_per_min"])
