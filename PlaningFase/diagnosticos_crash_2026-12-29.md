# Diagnóstico de crash/freeze (2026-12-29)

Ambiente: Linux, 1 CPU, Python 3.12, `QT_QPA_PLATFORM=offscreen`, `data/` real e ícones de `imagesForAgentTests/` (sem `images/`). Os tempos não são comparáveis diretamente com os do Windows. Pedido: 10/min, Options de origem.

## Conclusão

- Não apareceu nenhuma exceção real. O que há é freeze.
- Dois gargalos independentes: etiquetas do grafo Realista (`graph_routing.py`, `_labels`/`_distance`) e routing da Planta (`routing.py`, `_column`, linha 68).
- A Planta é calculada no worker (a janela responde, mas fica em «A calcular»). O grafo é calculado e desenhado na thread da interface (janela «Não responde»).

## Tempos

`>N` = interrompido ao fim de N segundos.

| Item | Nós / arestas | plan | Planta | Layout grafo (dir.) | show_plan total (dir.) |
|---|---|---:|---:|---:|---:|
| Modular Frame | 97 / 131 | 0,02 s | 0,01 s | 0,01 s | 0,22 s |
| Modular Engine | 689 / 958 | 0,04 s | 1,0 s | 3,1 s | 9,5 s |
| Heavy Modular Frame | 974 / 1357 | 0,07 s | 2,5 s | 6,5 s | 19,9 s |
| Fused Modular Frame | 1200 / 1689 | 0,09 s | 5,2 s | 14,9 s | 33,8 s |
| Turbo Motor | 1972 / 2804 | 0,12 s | 24,9 s | 57,6 s | >60 s |
| AI Expansion Server | 2153 / 3063 | 0,16 s | >38 s | >58 s | >58 s |
| Adaptive Control Unit | 2193 / 3095 | 0,14 s | >38 s | 56,4 s | >60 s |
| Nuclear Pasta | 3524 / 4959 | 0,05 s | >64 s | >64 s | >64 s |
| Thermal Propulsion Rocket | 5353 / 7609 | 0,08 s | >64 s | >64 s | >64 s |
| Assembly Director System | 5776 / 8207 | 0,09 s | >64 s | >64 s | >64 s |
| Ballistic Warp Drive | 8785 / 12536 | 0,17 s | >64 s | >64 s | >64 s |

Para baixo: Heavy 21,4 s, Fused 39,6 s. Vista Simples (Frames): cerca de 0,1 s.

No layout >= 1000 nós, o tempo entre o fim do layout e o fim de `show_plan` (setas, hover, cena) é mais de metade do total no Heavy e no Fused: otimizar só o layout não chega.

## Todas as alternates (otimizar por recursos)

| Item | Nós / arestas | Planta | Layout | show_plan |
|---|---|---:|---:|---:|
| Modular Frame | 46 / 62 | <0,01 s | 0,01 s | 0,16 s |
| Heavy Modular Frame | 347 / 509 | 0,13 s | 2,4 s | 4,4 s |
| Fused Modular Frame | 493 / 726 | 0,22 s | 5,8 s | 9,6 s |

Os 18 s / 33 s relatados antes não se reproduziram neste ambiente.

## Caminho UI (worker + show_plan)

- Heavy: 22,4 s; Fused: 37,5 s; sem exceções.
- Itens com até 400 nós: 95 corridos sem alternates (17 saltados) e 99 com todas (15 saltados), sem exceções.
- Alguns itens dão `Infeasible: Sem receita disponível` (Biomass, Ficsonium, Plutonium Fuel Rod, etc.). É um erro tratado, mostrado como aviso.
- Itens acima de 400 nós não passaram por esta varredura; os maiores estão na tabela acima, por fases.

## Reprodução

```python
import faulthandler, sys
from app import checklist, planner
from app.data_loader import GameData
from app.settings import Project, Target

faulthandler.dump_traceback_later(60, exit=True)
data = GameData()
project = Project(targets=[Target("Desc_SpaceElevatorPart_11_C", "10")])  # Ballistic Warp Drive
plan = planner.plan(data, project)                  # rápido
checklist.build(data, plan, project.options)        # preso no routing da Planta
```

Para o grafo, trocar a última linha por `app.layout.graph_layout.layout(data, plan, False, False)`.
