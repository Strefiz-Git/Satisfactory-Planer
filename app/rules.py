"""Regras do jogo que não vêm de data/ (fonte: docs/planeamento/pesquisa.md)."""
from fractions import Fraction

BELT_CAPACITY = {1: 60, 2: 120, 3: 270, 4: 480, 5: 780, 6: 1200}
BELT_TIER = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9}
PIPE_CAPACITY = {1: 300, 2: 600}
PIPE_TIER = {1: 3, 2: 6}
SMART_SPLITTER_TIER = 3     # pesquisa no MAM
MINER_TIER = {1: 0, 2: 4, 3: 8}
PURITY = {"impure": Fraction(1, 2), "normal": Fraction(1), "pure": Fraction(2)}
PURITY_LABEL = {"impure": "Impuro", "normal": "Normal", "pure": "Puro"}
# data/ não traz itens por ciclo dos extratores de fluidos (ver BUGS.md)
FLUID_EXTRACTORS = {
    "Desc_Water_C": ("Build_WaterPump_C", 120),
    "Desc_LiquidOil_C": ("Build_OilPump_C", 120),
    "Desc_NitrogenGas_C": ("Build_FrackingExtractor_C", 60),
}
POWER_EXPONENT = 1.321928
MIN_CLOCK, MAX_CLOCK = 1, 250   # percentagem
MAX_RATE = 100_000              # /min; acima disto a rede não é calculável
BELT_SEGMENT_M = 2
PIPE_SEGMENT_M = 4
FOUNDATION_M = 8
SPLITTER_SIZE_M = 4
