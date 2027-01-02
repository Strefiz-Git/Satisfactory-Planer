# Teste de stress do planeador

- Início: 2027-01-01T20:29:01+00:00
- Estado: concluído
- Sistema: Windows-11-10.0.26300-SP0; CPU: Intel64 Family 6 Model 186 Stepping 2, GenuineIntel (16 lógicos); Python 3.14.7; RSS: Windows WorkingSetSize
- Seed: 12345; timeout: 300 s; heap: off; quick: True
- Duração total do script: 445.2 s

- Simples: profundidade <= 2 (37 itens); complicados: 75 itens.
- Mais complicado: Ballistic Warp Drive (maior profundidade, depois receitas e recursos).
- Excluídos (sem cadeia): Alien DNA Capsule, Alien Protein, Biomass, Dissolved Silica, Encased Plutonium Cell, Ficsonium, Ficsonium Fuel Rod, Gas Nobelisk, Liquid Biofuel, Non-Fissile Uranium, Packaged Liquid Biofuel, Plutonium Fuel Rod, Plutonium Pellet, Portable Miner, Solid Biofuel.

## Totais

Timeouts e crashes contam o tempo gasto até o processo ser morto.

| categoria | casos | ok | erro | timeout | crash | plan s | checklist s | grafo s | total s | CPU s | RSS pico MB | heap pico MB | mais lento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| simples | 5 | 5 | 0 | 0 | 0 | 0.02 | 0.02 | 0.05 | 0.10 | 0.08 | 49.29 | - | Rubber 380/min (0.042 s) |
| energia | 5 | 5 | 0 | 0 | 0 | 0.02 | 0.02 | 0.08 | 0.12 | 0.16 | 50.86 | - | menos splitters: Coal / Petroleum Coke x8 @ 100% (0.051 s) |
| mistos | 5 | 5 | 0 | 0 | 0 | 0.54 | 61.81 | 4.86 | 67.21 | 65.84 | 139.66 | - | misto 01 (49.284 s) |
| semelhantes | 5 | 5 | 0 | 0 | 0 | 0.43 | 52.11 | 1.36 | 53.91 | 53.23 | 138.07 | - | eletronica (51.832 s) |
| complicados | 5 | 5 | 0 | 0 | 0 | 0.14 | 2.40 | 21.05 | 23.59 | 23.11 | 86.68 | - | Nuke Nobelisk 50/min (17.901 s) |
| maximo | 1 | 0 | 0 | 1 | 0 | 8.55 | 0.00 | 0.00 | 300.01 | 0.00 | - | - | Ballistic Warp Drive 100/min (300.006 s) |
| TOTAL | 26 | 25 | 0 | 1 | 0 | 9.70 | 116.36 | 27.42 | 444.94 | 142.42 | 139.66 | - | Ballistic Warp Drive 100/min (300.006 s) |

## simples

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Alumina Solution 10/min | ok | 0.004 | 0.001 | 0.001 | 0.006 | 0.000 | 48.24 | 48.45 | - | 1 | 5 | 4 | 0 | 0 | 1.12 | True | 1 | 24 | 6 | 5 |
| Fabric 130/min | ok | 0.004 | 0.004 | 0.007 | 0.016 | 0.000 | 48.45 | 48.73 | - | 10 | 30 | 41 | 16 | 0 | 248.29 | True | 2 | 140 | 69 | 30 |
| Iron Plate 250/min | ok | 0.004 | 0.004 | 0.005 | 0.013 | 0.016 | 48.73 | 48.91 | - | 26 | 52 | 63 | 24 | 0 | 98.75 | True | 1 | 152 | 114 | 52 |
| Rubber 380/min | ok | 0.006 | 0.010 | 0.026 | 0.042 | 0.031 | 48.91 | 49.26 | - | 19 | 76 | 111 | 54 | 0 | 570.0 | True | 3 | 513 | 187 | 76 |
| Wire 500/min | ok | 0.005 | 0.006 | 0.012 | 0.023 | 0.031 | 49.26 | 49.29 | - | 26 | 76 | 99 | 48 | 0 | 98.76 | True | 1 | 264 | 174 | 76 |

## energia

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base: Biomass_Automated / Leaves x1 @ 50% | ok | 0.004 | 0.000 | 0.000 | 0.005 | 0.016 | 49.27 | 49.27 | - | 1 | 2 | 1 | 0 | 1 | 0.0 | True | 1 | 12 | 3 | 2 |
| base: Biomass_Automated / Solid Biofuel x32 @ 100% | ok | 0.004 | 0.006 | 0.006 | 0.016 | 0.016 | 49.27 | 49.27 | - | 32 | 64 | 63 | 31 | 1 | 0.0 | True | 2 | 459 | 128 | 64 |
| menos splitters: Coal / Petroleum Coke x8 @ 100% | ok | 0.004 | 0.004 | 0.043 | 0.051 | 0.062 | 49.27 | 50.86 | - | 14 | 46 | 59 | 27 | 0 | 201.45 | True | 3 | 390 | 106 | 46 |
| base: Fuel / Ionized Fuel x8 @ 100% | ok | 0.007 | 0.004 | 0.030 | 0.041 | 0.047 | 50.84 | 50.86 | - | 22 | 43 | 47 | 12 | 0 | 529.32 | True | 4 | 925 | 86 | 43 |
| base: GeoThermal / pure x200 @ 100% | ok | 0.000 | 0.006 | 0.003 | 0.010 | 0.016 | 50.84 | 50.84 | - | 200 | 200 | 0 | 0 | 0 | 0.0 | True | 1 | 5050 | 201 | 200 |

## mistos

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| misto 01 | ok | 0.219 | 46.587 | 2.478 | 49.284 | 48.359 | 49.84 | 139.66 | - | 3435 | 12062 | 16944 | 8550 | 11 | 86355.53 | False | 11 | 2496552 | 28940 | 63 |
| misto 06 | ok | 0.176 | 14.592 | 1.062 | 15.831 | 15.562 | 58.66 | 114.02 | - | 2741 | 10226 | 14770 | 7386 | 8 | 289258.04 | False | 11 | 2191840 | 24908 | 56 |
| misto 11 | ok | 0.010 | 0.028 | 0.202 | 0.240 | 0.219 | 62.04 | 62.39 | - | 80 | 242 | 322 | 151 | 0 | 533.05 | True | 4 | 2418 | 557 | 242 |
| misto 15 | ok | 0.013 | 0.041 | 0.114 | 0.168 | 0.172 | 59.07 | 59.09 | - | 112 | 333 | 443 | 211 | 0 | 831.43 | True | 5 | 4032 | 771 | 333 |
| misto 20 | ok | 0.118 | 0.562 | 1.008 | 1.688 | 1.531 | 55.07 | 65.22 | - | 430 | 1418 | 1967 | 971 | 7 | 4352.83 | True | 7 | 29400 | 3375 | 1418 |

## semelhantes

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ferro | ok | 0.087 | 0.604 | 0.797 | 1.488 | 1.391 | 60.23 | 65.25 | - | 427 | 1384 | 1895 | 949 | 8 | 2282.03 | True | 6 | 28273 | 3277 | 1384 |
| cobre | ok | 0.015 | 0.039 | 0.092 | 0.147 | 0.141 | 61.25 | 61.59 | - | 100 | 328 | 450 | 220 | 0 | 999.38 | True | 4 | 2883 | 774 | 328 |
| petroleo | ok | 0.006 | 0.007 | 0.114 | 0.126 | 0.125 | 58.57 | 58.59 | - | 17 | 69 | 95 | 44 | 0 | 427.25 | True | 2 | 468 | 158 | 69 |
| aluminio | ok | 0.007 | 0.014 | 0.296 | 0.318 | 0.312 | 55.57 | 55.59 | - | 45 | 152 | 208 | 97 | 0 | 385.65 | True | 5 | 1058 | 355 | 152 |
| eletronica | ok | 0.317 | 51.450 | 0.066 | 51.832 | 51.266 | 55.57 | 138.07 | - | 3055 | 11425 | 16464 | 8297 | 8 | 44592.24 | False | 7 | 3038382 | 27823 | 21 |

## complicados

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Alien Power Matrix 10/min | ok | 0.053 | 0.472 | 4.445 | 4.970 | 4.859 | 61.84 | 65.88 | - | 355 | 1266 | 1818 | 895 | 0 | 37588.25 | True | 11 | 39236 | 3079 | 1266 |
| Electromagnetic Control Rod 80/min | ok | 0.036 | 0.147 | 0.396 | 0.580 | 0.578 | 58.2 | 59.79 | - | 254 | 846 | 1177 | 586 | 0 | 1812.97 | True | 6 | 12936 | 2023 | 846 |
| Nuke Nobelisk 50/min | ok | 0.033 | 1.762 | 16.106 | 17.901 | 17.547 | 58.0 | 86.68 | - | 833 | 3086 | 4531 | 2233 | 1 | 14357.09 | False | 6 | 185496 | 7603 | 3086 |
| SAM Fluctuator 30/min | ok | 0.005 | 0.007 | 0.017 | 0.029 | 0.031 | 63.57 | 63.57 | - | 25 | 74 | 98 | 44 | 0 | 283.83 | True | 3 | 476 | 170 | 74 |
| Packaged Turbofuel 100/min | ok | 0.008 | 0.008 | 0.090 | 0.107 | 0.094 | 57.57 | 57.57 | - | 25 | 83 | 118 | 53 | 0 | 405.71 | True | 5 | 640 | 201 | 83 |

## maximo

| caso | estado | plan s | checklist s | grafo s | total s | CPU s | RSS antes MB | RSS pico MB | heap MB | máquinas | nós | ligações | junções | avisos | MW consumo | simulado | andares | foundations | passos | cartões grafo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ballistic Warp Drive 100/min | timeout | 8.555 | - | - | 300.006 | - | - | - | - | 24497 | 86690 | 123180 | 61627 | 20 | 769117.13 | False | - | - | - | - |

## Falhas

- [maximo] Ballistic Warp Drive 100/min (fase checklist_build): mais de 300 s
