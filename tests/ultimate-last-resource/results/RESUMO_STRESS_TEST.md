# Resumo stress test (planeador)

- **Data deste resumo:** 2027-01-02
- **Relatório de origem:** `results/2027-01-01_20-36-27/relatorio.json`
- **Configuração usada (neste relatório):** timeout 300 s, heap `separate`, `quick: false`, seed 12345, categorias: complicados, energia, maximo, mistos, semelhantes, simples.
- **Estado:** repetição dos 24 timeouts em curso (noutro PC, com `--retry` e outra configuração). Não alterar/parar essa execução.

## 1) Totais e tempos (por categoria e por fase)

| Categoria | Casos | OK | Erro | Timeout | Crash | Tempo total (s) | CPU (s) | Fase plan (s) | Fase checklist_build (s) | Fase graph_prepare (s) | Pico RSS (MB) | Pico heap (MB) | Máx máquinas | Máx nós | Máx ligações (edges) | Mais lento |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| simples | 1850 | 1850 | 0 | 0 | 0 | 150.171 | 144.328 | 11.837 | 14.505 | 123.829 | 71.95 | 11.72 | 156 | 716 | 1056 | Time Crystal 490/min (6.085 s) |
| energia | 301 | 300 | 0 | 1 | 0 | 1589.054 | 1240.438 | 27.323 | 448.024 | 824.081 | 236.5 | 87.21 | 14298 | 66132 | 93020 | extremo: Nuclear / Uranium Fuel Rod x1000 @ 250% (300.008 s) |
| mistos | 20 | 17 | 0 | 3 | 0 | 1138.731 | 229.172 | 14.701 | 199.971 | 36.884 | 199.17 | 90.09 | 24995 | 93110 | 133092 | misto 17 (300.010 s) |
| semelhantes | 10 | 10 | 0 | 0 | 0 | 90.219 | 86.172 | 0.885 | 80.222 | 9.112 | 139.8 | 87.89 | 3055 | 11425 | 16464 | eletronica (53.675 s) |
| complicados | 750 | 731 | 0 | 19 | 0 | 13285.842 | 7299.031 | 115.385 | 6576.505 | 958.477 | 354.22 | 107.68 | 24497 | 86690 | 123180 | Nuclear Pasta 90/min (300.015 s) |
| maximo | 1 | 0 | 0 | 1 | 0 | 300.009 | 0 | 8.869 | 0 | 0 | null | null | 24497 | 86690 | 123180 | Ballistic Warp Drive 100/min (300.009 s) |
| **TOTAL** | **2932** | **2908** | **0** | **24** | **0** | **16554.025** | **8999.141** | **179.0** | **7319.226** | **1952.383** | **354.22** | **107.68** | **24995** | **93110** | **133092** | **Nuclear Pasta 90/min (300.015 s)** |

## 2) Casos com status != "ok" (para repetir com timeout maior)

Todos os 24 são `timeout` na fase `checklist_build` (o `plan` completou; `checklist_build`/`graph_prepare` não ficaram registados como concluídos). "Ligações" = edges da rede (graph_links/cards/floors/steps ficaram `None` nestes casos).

| Categoria | Nome | Fase falhada | Fases concluídas | Tempo (s) | Máquinas | Nós | Ligações (edges) |
|---|---|---|---|---:|---:|---:|---:|
| energia | extremo: Nuclear / Uranium Fuel Rod x1000 @ 250% | checklist_build | plan=10.383s | 300.008 | 14298 | 66132 | 93020 |
| mistos | misto 10 | checklist_build | plan=2.663s | 300.004 | 11423 | 40054 | 56870 |
| mistos | misto 14 | checklist_build | plan=8.477s | 300.005 | 24995 | 93110 | 133092 |
| mistos | misto 17 | checklist_build | plan=1.703s | 300.010 | 9742 | 34407 | 48703 |
| complicados | Ballistic Warp Drive 40/min | checklist_build | plan=1.428s | 300.002 | 9802 | 33880 | 47899 |
| complicados | Ballistic Warp Drive 50/min | checklist_build | plan=2.355s | 300.015 | 12256 | 43362 | 61606 |
| complicados | Ballistic Warp Drive 60/min | checklist_build | plan=3.298s | 300.007 | 14697 | 52036 | 73948 |
| complicados | Ballistic Warp Drive 70/min | checklist_build | plan=4.510s | 300.001 | 17152 | 61161 | 87223 |
| complicados | Ballistic Warp Drive 80/min | checklist_build | plan=5.313s | 300.004 | 19597 | 70698 | 100899 |
| complicados | Ballistic Warp Drive 90/min | checklist_build | plan=7.002s | 300.014 | 22045 | 77863 | 110705 |
| complicados | Ballistic Warp Drive 100/min | checklist_build | plan=8.789s | 300.008 | 24497 | 86690 | 123180 |
| complicados | Assembly Director System 60/min | checklist_build | plan=1.639s | 300.013 | 9861 | 35566 | 50718 |
| complicados | Assembly Director System 70/min | checklist_build | plan=2.188s | 300.015 | 11507 | 39931 | 56517 |
| complicados | Assembly Director System 80/min | checklist_build | plan=2.873s | 300.000 | 13150 | 47461 | 67729 |
| complicados | Assembly Director System 90/min | checklist_build | plan=3.557s | 300.014 | 14791 | 52503 | 74809 |
| complicados | Assembly Director System 100/min | checklist_build | plan=4.396s | 300.006 | 16437 | 58796 | 83690 |
| complicados | Thermal Propulsion Rocket 70/min | checklist_build | plan=2.323s | 300.007 | 10697 | 38137 | 54324 |
| complicados | Thermal Propulsion Rocket 80/min | checklist_build | plan=2.742s | 300.010 | 12221 | 42163 | 59866 |
| complicados | Thermal Propulsion Rocket 90/min | checklist_build | plan=3.779s | 300.007 | 13744 | 49634 | 70901 |
| complicados | Thermal Propulsion Rocket 100/min | checklist_build | plan=4.631s | 300.011 | 15274 | 54913 | 78415 |
| complicados | Nuclear Pasta 80/min | checklist_build | plan=1.091s | 300.012 | 8205 | 29234 | 41288 |
| complicados | Nuclear Pasta 90/min | checklist_build | plan=1.195s | 300.015 | 9229 | 31199 | 43556 |
| complicados | Nuclear Pasta 100/min | checklist_build | plan=1.592s | 300.013 | 10256 | 34796 | 48754 |
| maximo | Ballistic Warp Drive 100/min | checklist_build | plan=8.869s | 300.009 | 24497 | 86690 | 123180 |

## 3) Casos `ok` mas com `heap_error` (falhou só a medição de memória)

39 casos (a 2ª passagem do tracemalloc/heap deu timeout; o cálculo principal foi `ok`). O `--retry` não os repete porque o status é `ok`.

| Categoria | Nome | Tempo (s) | heap_error |
|---|---|---:|---|
| energia | extremo: Biomass_Automated / Leaves x1000 @ 250% | 90.679 | timeout: mais de 300 s |
| energia | extremo: Biomass_Automated / Wood x1000 @ 250% | 143.977 | timeout: mais de 300 s |
| energia | extremo: Fuel / Liquid Biofuel x1000 @ 250% | 257.489 | timeout: mais de 300 s |
| energia | extremo: Nuclear / Plutonium Fuel Rod x200 @ 250% | 76.051 | timeout: mais de 300 s |
| energia | extremo: Nuclear / Plutonium Fuel Rod x1000 @ 250% | 72.887 | timeout: mais de 300 s |
| energia | extremo: Nuclear / Ficsonium Fuel Rod x200 @ 250% | 75.322 | timeout: mais de 300 s |
| mistos | misto 08 | 89.372 | timeout: mais de 300 s |
| complicados | Supercomputer 100/min | 83.341 | timeout: mais de 300 s |
| complicados | Turbo Motor 70/min | 114.965 | timeout: mais de 300 s |
| complicados | Turbo Motor 80/min | 127.172 | timeout: mais de 300 s |
| complicados | Turbo Motor 90/min | 155.815 | timeout: mais de 300 s |
| complicados | Turbo Motor 100/min | 213.643 | timeout: mais de 300 s |
| complicados | Pressure Conversion Cube 80/min | 78.182 | timeout: mais de 300 s |
| complicados | Pressure Conversion Cube 90/min | 103.312 | timeout: mais de 300 s |
| complicados | Pressure Conversion Cube 100/min | 134.948 | timeout: mais de 300 s |
| complicados | Superposition Oscillator 70/min | 66.734 | timeout: mais de 300 s |
| complicados | Biochemical Sculptor 100/min | 81.409 | timeout: mais de 300 s |
| complicados | Ballistic Warp Drive 20/min | 102.456 | timeout: mais de 300 s |
| complicados | Ballistic Warp Drive 30/min | 206.508 | timeout: mais de 300 s |
| complicados | AI Expansion Server 70/min | 84.473 | timeout: mais de 300 s |
| complicados | AI Expansion Server 80/min | 103.282 | timeout: mais de 300 s |
| complicados | AI Expansion Server 90/min | 113.979 | timeout: mais de 300 s |
| complicados | AI Expansion Server 100/min | 157.887 | timeout: mais de 300 s |
| complicados | Adaptive Control Unit 70/min | 76.199 | timeout: mais de 300 s |
| complicados | Adaptive Control Unit 80/min | 85.684 | timeout: mais de 300 s |
| complicados | Adaptive Control Unit 90/min | 119.861 | timeout: mais de 300 s |
| complicados | Adaptive Control Unit 100/min | 130.685 | timeout: mais de 300 s |
| complicados | Assembly Director System 30/min | 81.285 | timeout: mais de 300 s |
| complicados | Assembly Director System 40/min | 166.766 | timeout: mais de 300 s |
| complicados | Assembly Director System 50/min | 241.349 | timeout: mais de 300 s |
| complicados | Thermal Propulsion Rocket 30/min | 71.117 | timeout: mais de 300 s |
| complicados | Thermal Propulsion Rocket 40/min | 115.313 | timeout: mais de 300 s |
| complicados | Thermal Propulsion Rocket 50/min | 201.217 | timeout: mais de 300 s |
| complicados | Thermal Propulsion Rocket 60/min | 297.648 | timeout: mais de 300 s |
| complicados | Nuclear Pasta 40/min | 115.942 | timeout: mais de 300 s |
| complicados | Nuclear Pasta 50/min | 148.850 | timeout: mais de 300 s |
| complicados | Nuclear Pasta 60/min | 170.917 | timeout: mais de 300 s |
| complicados | Nuclear Pasta 70/min | 290.586 | timeout: mais de 300 s |
| complicados | Neural-Quantum Processor 100/min | 98.298 | timeout: mais de 300 s |

## 4) 10 casos `ok` mais lentos (e fase dominante)

| Categoria | Nome | Tempo (s) | Fase dominante | plan (s) | checklist_build (s) | graph_prepare (s) | Máquinas | Nós | Ligações (edges) | graph_links |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| complicados | Thermal Propulsion Rocket 60/min | 297.648 | checklist_build (294.450s) | 1.743 | 294.450 | 1.454 | 9164 | 33419 | 47981 | 80 |
| complicados | Nuclear Pasta 70/min | 290.586 | checklist_build (289.065s) | 0.845 | 289.065 | 0.677 | 7180 | 24448 | 34341 | 56 |
| energia | extremo: Fuel / Liquid Biofuel x1000 @ 250% | 257.489 | graph_prepare (254.025s) | 0.099 | 3.365 | 254.025 | 1000 | 2304 | 2372 | 2372 |
| complicados | Assembly Director System 50/min | 241.349 | checklist_build (239.944s) | 1.192 | 239.944 | 0.213 | 8220 | 28900 | 41175 | 52 |
| complicados | Turbo Motor 100/min | 213.643 | checklist_build (211.235s) | 0.997 | 211.235 | 1.411 | 5619 | 20972 | 30309 | 58 |
| complicados | Ballistic Warp Drive 30/min | 206.508 | checklist_build (201.460s) | 0.907 | 201.460 | 4.141 | 7355 | 25790 | 36578 | 103 |
| complicados | Thermal Propulsion Rocket 50/min | 201.217 | checklist_build (198.568s) | 1.217 | 198.568 | 1.432 | 7643 | 27392 | 39113 | 80 |
| complicados | Nuclear Pasta 60/min | 170.917 | checklist_build (169.631s) | 0.564 | 169.631 | 0.722 | 6152 | 20425 | 28405 | 56 |
| complicados | Assembly Director System 40/min | 166.766 | checklist_build (165.786s) | 0.770 | 165.786 | 0.210 | 6576 | 23722 | 33838 | 52 |
| complicados | AI Expansion Server 100/min | 157.887 | checklist_build (155.301s) | 0.657 | 155.301 | 1.929 | 6068 | 22682 | 32715 | 81 |

## 5) Padrões (tamanhos/fase dos timeouts)

- **Fase dos timeouts:** 24/24 timeouts falharam em `checklist_build` (todos com `plan` concluído; nenhum chegou a concluir `graph_prepare`).
- **Tamanho dos timeouts:** máquinas 8 205–24 995; nós 29 234–93 110; edges 41 288–133 092.
- **Limiar observado:** o menor timeout é `Nuclear Pasta 80/min` (8 205 máquinas, 29 234 nós, 41 288 edges). O maior caso `ok` por máquinas é `Thermal Propulsion Rocket 60/min` (9 164 máquinas, 33 419 nós, 47 981 edges, 297.648 s) — confirmado no JSON (é o topo por máquinas entre os casos `ok`). Entre ~8k–10k máquinas / ~29k–36k nós / ~41k–54k edges os casos ficam na fronteira (alguns `ok` muito lentos, outros timeout em `checklist_build`).
- **Exceção de padrão:** o único timeout fora dos "complicados/mistos/maximo" grandes é `energia/extremo: Nuclear / Uranium Fuel Rod x1000 @ 250%` (14 298 máquinas, 66 132 nós, 93 020 edges), também em `checklist_build`.
- **Fase dominante nos lentos `ok`:** 9/10 dominados por `checklist_build`; a exceção é `energia/extremo: Fuel / Liquid Biofuel x1000 @ 250%` (dominado por `graph_prepare`, 254.025 s, com grafo 2372 links).
- **Heap errors (39):** todos são `timeout` na medição de heap (2ª passagem) em casos cujo cálculo principal foi `ok`; concentram-se em casos já pesados (muitos perto do limite de 300 s).

## Notas

- Os 39 casos com `heap_error` têm status `ok`, por isso o `--retry` não os repete.
- O tempo total inclui os 24 timeouts de 300 s (cerca de 7 200 s dentro do total de 16 554.025 s).
- Acima de 6000 ligações o `graph_prepare` usa a vista Simples (`graph_forced_simple`). Confirmado no JSON: o campo `graph_forced_simple` existe; nos casos `ok` com `graph_links > 6000` não há nenhum com `graph_forced_simple` falso (e há 132 casos `ok` com `graph_forced_simple: true`). Comparar tempos de grafo entre casos pequenos e grandes exige ter isto em conta.
- "Maior caso ok por máquinas" confirmado no JSON: `Thermal Propulsion Rocket 60/min` (complicados, 9 164 máquinas, 33 419 nós, 47 981 edges, 297.648 s).

## Repetição (a preencher)
