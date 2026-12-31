# Pesquisa: Planeador de Fábricas de Satisfactory

Data da pesquisa: 29 de dezembro de 2026.

## Resumo (1 página)

**Versão do jogo.** A versão estável mais recente encontrada é a **1.2.5.3** (build 588266, 15 de dezembro de 2026), um hotfix do FICSMAS ([Patch 1.2.5.3](https://satisfactory.wiki.gg/wiki/Patch_1.2.5.3)).

**De onde vêm os dados.** Os ficheiros locais referidos no briefing não existiam no ambiente de pesquisa, e o zip do projeto não os contém. Foram obtidos de repositórios públicos:

| Ficheiro | Origem (commit) | Versão |
|---|---|---|
| `docs-en.json` | [rockfactory/satisfactory-logistics](https://github.com/rockfactory/satisfactory-logistics) `bbd951f` | o sf-balancer descreve-o como 1.1 (`scripts/gamedata.mjs`) |
| `registry.json` | [dberlin/factorio-lab-to-satisfactory-blueprint](https://github.com/dberlin/factorio-lab-to-satisfactory-blueprint) `9c85ad6` | 1.2, build 502094 |

As **291 receitas de máquinas são idênticas** nas duas fontes (ingredientes, produtos e duração). A diferença de versão não as afeta. **NÃO CONFIRMADO:** comparação com o `en-US.json` do build 588266. Importar o ficheiro da tua instalação resolve isto.

**Principais conclusões**

1. O modelo físico é simples: splitter 1→3 em partes iguais com redistribuição quando uma saída enche; merger 3→1; belts de 60 a 1200/min. Smart e Programmable filtram e fazem overflow, **não definem rácios**.
2. Divisões com fatores primos diferentes de 2 e 3 precisam de loopback (ou sink). O troço depois do merger de retorno leva `entrada × n/p`.
3. **Há redes com menos peças do que as óbvias.** 1→8 faz-se com 4 splitters + 1 merger (dividir por 9 e devolver 1), em vez de 7 splitters, à custa de 12,5% de carga extra no troço inicial (secção 8).
4. Já existem ferramentas com redes reais de splitters: o sf-balancer (MIT, TS) é a melhor referência. Para Python, o que se reutiliza são algoritmos e testes, não código direto.
5. **Um dos teus testes de aceitação é mais permissivo do que parece:** 4×15 → 5×12 também admite um balancer exato só com Mk1 (secção 7).

**Maiores riscos e incertezas**

- Slots de somersloop do Smelter: o Docs.json diz 0, o wiki diz 1.
- Ordem exata item a item de splitters e mergers, e comportamento transitório dos loopbacks: não verificado em jogo.
- Ícones: são da Coffee Stain. **Não encontrei permissão para descarregar os do satisfactory-calculator.com**; usa os da tua instalação.
- O Docs.json não traz posições de portas. Vêm do `registry.json`, de um repositório **sem licença**.
- Encontrar a rede com o mínimo absoluto de peças é um problema de pesquisa; na prática usam-se construções e heurísticas.

## 1. Splitter, Smart Splitter e Programmable Splitter

| | Splitter | Smart | Programmable |
|---|---|---|---|
| Entradas / saídas | 1 / até 3 | 1 / até 3 | 1 / até 3 |
| Desbloqueio | Tier 1, Logistics | MAM, Caterium | MAM, Caterium |
| Construção | 2 Iron Plate, 2 Cable | 2 Reinforced Iron Plate, 2 Rotor, 1 AI Limiter | 1 Heavy Modular Frame, 2 Computer, 5 AI Limiter |
| Custo da pesquisa MAM | n/a | 10 AI Limiter, 50 Reinforced Iron Plate | 100 AI Limiter, 50 Computer, 50 Heavy Modular Frame |
| Filtros | nenhum | 1 regra por saída | várias por saída, máx. 64 no total |

Fontes: [Conveyor Splitter](https://satisfactory.wiki.gg/wiki/Conveyor_Splitter), [Smart Splitter](https://satisfactory.wiki.gg/wiki/Smart_Splitter), [Programmable Splitter](https://satisfactory.wiki.gg/wiki/Programmable_Splitter); o limite de 64 vem de uma [página espelho do wiki](https://satisfactory.wiki.gg/wiki/Pogger); receitas e unlocks em `docs-en.json` (`FGRecipe`, `FGSchematic`).

**Comportamento**

- Distribui em sequência pelas saídas **ligadas** (2 ligadas = metades). Se uma saída está cheia, reparte pelas restantes.
- Se todas estão cheias, enche um buffer interno de 9 itens e depois para a entrada.
- Processa 2000 itens/min segundo o wiki, acima do belt mais rápido (1200). Não é o estrangulamento.
- O buffer sai em ordem first-in, last-out. O wiki também regista que um save pode duplicar um item lá dentro, o que afeta montagens que contam itens exatos.

**Regras do Smart/Programmable**

| Regra | Efeito |
|---|---|
| Any | como um splitter normal (por omissão na saída central) |
| None | saída desligada (por omissão nas laterais) |
| Any Undefined | só itens sem regra própria noutra saída |
| Overflow | só quando nenhuma outra saída pode receber; várias saídas Overflow repartem por igual |
| Item | só esse item; a receita tem de estar desbloqueada |

Com Overflow ligado, ficam sempre 2 itens retidos no buffer. Um item sem saída possível além do overflow pode ficar preso ([Smart Splitter](https://satisfactory.wiki.gg/wiki/Smart_Splitter)).

**Para o planeador:** Overflow é uma prioridade (`saída_principal = min(entrada, procura)`, `overflow = resto`), nunca uma quantidade escolhida pelo utilizador.

## 2. Merger e Priority Merger

| | Merger | Priority Merger |
|---|---|---|
| Entradas / saídas | até 3 / 1 | até 3 / 1 |
| Desbloqueio | Tier 1, Logistics | MAM Quartz, "Material Resonance Screening" (15 Crystal Oscillator, 100 Reinforced Iron Plate) |
| Construção | 2 Iron Plate, 2 Iron Rod | 2 Reinforced Iron Plate, 1 Modular Frame, 1 Crystal Oscillator |

- **Merger normal:** alterna entre as entradas com itens. Quando a saída satura, cada entrada recebe parte igual. O exemplo do wiki: um belt com 80/min junto a um de 400/min pode tirar até 120/min e acumular a produção local.
- **Priority Merger:** três níveis (baixo, médio, alto). Enquanto a entrada de maior prioridade tiver itens, só ela passa. Entradas com o mesmo nível alternam. Introduzido na 1.1.
- **Modelo de cálculo (inferência, confirmar em jogo):** merger normal saturado = partilha *max-min* da capacidade; quem pede menos que a sua quota passa tudo e o resto é repartido. Priority = encher por ordem de prioridade.

Fonte: [Priority Merger](https://satisfactory.wiki.gg/wiki/Priority_Merger). A página [Conveyor Merger](https://satisfactory.wiki.gg/wiki/Conveyor_Merger) não foi lida. **NÃO CONFIRMADO:** ordem exata de arranque do round-robin.

## 3. Capacidades de belts, lifts e pipes

| Mk | Belt e lift (itens/min) | `mSpeed` | Desbloqueio | Belt (por segmento) | Lift (por segmento) |
|---|---|---|---|---|---|
| 1 | 60 | 120 | belt: HUB Upgrade 4; lift: Tier 1 Logistics | 1 Iron Plate | 2 Iron Plate |
| 2 | 120 | 240 | Tier 2, Logistics Mk.2 | 1 Reinforced Iron Plate | 2 Reinforced Iron Plate |
| 3 | 270 | 540 | Tier 4, Logistics Mk.3 | 1 Steel Beam | 2 Steel Beam |
| 4 | 480 | 960 | Tier 5, Logistics Mk.4 | 1 Encased Industrial Beam | 2 Encased Industrial Beam |
| 5 | 780 | 1560 | Tier 7, Logistics Mk.5 | 1 Alclad Aluminum Sheet | 2 Alclad Aluminum Sheet |
| 6 | 1200 | 2400 | Tier 9, Peak Efficiency | 1 Ficsite Trigon, 1 Time Crystal | 2 de cada |

`itens/min = mSpeed / 2`.

| Pipe | Caudal (m³/min) | Desbloqueio | Custo (por segmento) | Bomba: altura (máx.) | Energia da bomba | Custo da bomba |
|---|---|---|---|---|---|---|
| Mk.1 | 300 (`mFlowLimit` 5) | Tier 3, Coal Power | 1 Copper Sheet | 20 m (22) | 4 MW | 2 Copper Sheet, 2 Rotor |
| Mk.2 | 600 (`mFlowLimit` 10) | Tier 6, Pipeline Engineering Mk.2 | 2 Copper Sheet, 1 Plastic | 50 m (55) | 8 MW | 1 Heavy Modular Frame, 2 Motor, 10 Plastic |

No `registry.json`, o segmento de custo é de 2 m para belts e lifts e 4 m para pipes (`length_per_cost_cm`). A altura das bombas não acumula ([Pipeline Manual](https://satisfactory.wiki.gg/images/3/39/Pipeline_Manual.pdf), `mDesignPressure`/`mMaxPressure`). Há também pipes "Clean" (sem indicador) com os mesmos caudais.

Limites geométricos úteis para a vista 2D (`registry.json`, `limits`): belt entre 1 m e 56 m, raio de curva 1,99 m, inclinação máxima 35°; lift entre 4 m e 48 m.

## 4. Extração, overclock e somersloops

| Edifício | Base (pureza normal, 100%) | Energia | Notas |
|---|---|---|---|
| Miner Mk.1 | 60/min | 5 MW | 1 item / 1 s |
| Miner Mk.2 | 120/min | 15 MW | 1 item / 0,5 s; Tier 4 |
| Miner Mk.3 | 240/min | 45 MW | 1 item / 0,25 s; Tier 8 |
| Water Extractor | 120 m³/min | 20 MW | sem pureza; Tier 3 |
| Oil Extractor | 120 m³/min | 40 MW | Tier 5 |
| Resource Well Pressurizer | não extrai | 150 MW | Tier 8 |
| Resource Well Extractor (satélite) | 60 m³/min | 0 MW | Tier 8 |

Pureza: impure ×0,5, normal ×1, pure ×2 (dados do FactorioLab 1.2 incluídos no repositório do dberlin, e `PURITY` no sf-balancer; confirmar no [wiki](https://satisfactory.wiki.gg/wiki/Miner)). Taxas e energia: `docs-en.json`, `mExtractCycleTime`, `mItemsPerCycle` (fluidos em litros), `mPowerConsumption`.

`taxa = base × pureza × clock`. Um Miner Mk.3 em pure a 250% dá 1200/min, o limite do Mk6.

No poço, o clock define-se no Pressurizer e vale para os satélites (modelo usado pelo [planejador-satisfactory](https://github.com/Felipe-Meneguzzi/planejador-satisfactory); confirmar em [Resource Well Pressurizer](https://satisfactory.wiki.gg/wiki/Resource_Well_Pressurizer)).

**Clock speed** ([Clock speed](https://satisfactory.wiki.gg/wiki/Clock_speed))

- Entre 1% e 250%, até 4 casas decimais. Abaixo de 100% não gasta shards.
- Cada Power Shard sobe o máximo em 50 pontos (3 shards = 250%).
- Produção e consumo de materiais são lineares. Energia de produção e extração: `P = P_base × clock^1,321928`. Geradores escalam linearmente.

**Somersloops** ([Production amplifier](https://satisfactory.wiki.gg/wiki/Production_amplifier))

- `saída = saída_base × clock × (1 + usados/slots)`. As entradas **não** aumentam.
- `P = P_base × (1 + usados/slots)² × clock^1,321928`.

| Slots | Edifícios |
|---|---|
| 1 | Smelter (ver conflito), Constructor |
| 2 | Assembler, Foundry, Refinery, Converter |
| 4 | Manufacturer, Blender, Particle Accelerator, Quantum Encoder |
| 0 | Packager, extratores |

**Conflito:** `docs-en.json` e `registry.json` dão `mProductionShardSlotSize = 0` ao Smelter, com `mCanChangeProductionBoost = True`. O wiki e os dados do FactorioLab dão 1 slot. A regra "Docs primeiro" daria 0, mas recomendo usar 1 como exceção documentada e confirmar em jogo.

**Multiplicadores de modo de jogo** (custo de peças e energia, 1.2): o teu screenshot do SCIM mostra ambos. **NÃO CONFIRMADO:** regra de arredondamento das receitas com multiplicador.

## 5. Receitas, máquinas, consumo, tamanhos e portas

`FGRecipe` tem **856** entradas (inclui construção e oficina). Com `mProducedIn` numa das 11 máquinas há **291** receitas, das quais **111** marcadas como alternativas e **12** de evento (FICSMAS).

| Máquina | Receitas | Alternativas | Evento | Energia a 100% | Slots no Docs |
|---|---|---|---|---|---|
|Smelter|6|1|2|4 MW|0|
|Foundry|16|12|2|16 MW|2|
|Constructor|48|11|5|4 MW|1|
|Assembler|66|32|3|15 MW|2|
|Manufacturer|37|17|0|55 MW|4|
|Refinery|34|21|0|30 MW|2|
|Packager|24|0|0|10 MW|0|
|Blender|17|8|0|75 MW|4|
|Particle Accelerator|12|7|0|variável: 250 a 1500 MW|4|
|Converter|25|2|0|variável: 100 a 400 MW|2|
|Quantum Encoder|6|0|0|variável: 0 a 2000 MW|4|

Nas máquinas de energia variável, cada receita dá `mVariablePowerConsumptionConstant` (mínimo) e `Factor` (amplitude); a média é `constante + fator/2`.

**Como identificar alternativas.** O critério fiável é o unlock: receita presente num `FGSchematic` com `mType = EST_Alternate` (109). O nome e a classe falham em casos isolados: `Recipe_PureAluminumIngot_C` não tem `_Alternate_` na classe; `Recipe_Alternate_Turbofuel_C` não tem "Alternate:" no nome e desbloqueia via MAM. `Recipe_Alternate_EnrichedCoal_C`, `Silica_Distilled` e `PolyesterFabric` também chegam por outras vias.

**Dimensões e portas** (`registry.json`; metros, relativas ao centro; `bi/bo` = belt entrada/saída, `pi/po` = pipe; o último número é o yaw em graus). Largura × comprimento × altura é a caixa que envolve as *clearances* não "soft", não a malha visual.

| Edifício | L × C × A (m) | Portas `nome:tipo(x,y,z;yaw)` |
|---|---|---|
|Smelter|5 × 10 × 8.5|Input0:bi(0,-3,1;-90)<br>Output2:bo(0,2,1;90)|
|Foundry|10 × 10 × 9|Input0:bi(2,-3,1;-90)<br>Input1:bi(-2,-3,1;-90)<br>Output2:bo(-2,2,1;90)|
|Constructor|8 × 10 × 6|Input0:bi(0,-3,1;-90)<br>Output0:bo(0,3,1;90)|
|Assembler|9 × 16 × 8|Input0:bi(2,-6,1;-90)<br>Input1:bi(-2,-6,1;-90)<br>Output0:bo(0,5,1;90)|
|Manufacturer|18 × 20 × 11|Input0:bi(6,-8.75,1;-90)<br>Input1:bi(2,-8.75,1;-90)<br>Input2:bi(-2,-8.75,1;-90)<br>Input3:bi(-6,-8.75,1;-90)<br>Output0:bo(0,8,1;90)|
|Refinery|10 × 22 × 30|Input0:bi(2,9,1;90)<br>Output1:bo(2,-9,1;-90)<br>PipeInputFactory:pi(-2,9,1.75;90)<br>PipeOutputFactory:po(-2,-9,1.75;-90)|
|Packager|8 × 8 × 12|Input0:bi(0,-3,1;-90)<br>Output1:bo(0,3,1;90)<br>PipeInputFactory:pi(0,-3.8,3.75;-90)<br>PipeOutputFactory:po(0,3.5,3.75;90)|
|Blender|18 × 16 × 13.8|Input0:bi(2,-7,1;-90)<br>Input1:bi(6,-7,1;-90)<br>Output1:bo(-2,7,1;90)<br>PipeInputFactory1:pi(-6,-7,1.75;-90)<br>PipeInputFactory:pi(-2,-7,1.75;-90)<br>PipeOutputFactory:po(-6,7.4,1.75;90)|
|Particle Accelerator|53 × 27 × 45.5|FGPipeConnectionFactory:pi(2,9.9,1.75;90)<br>Input0:bi(-6,9,1;90)<br>Input1:bi(-2,9,1;90)<br>Output0:bo(-4,-13.1,1;-90)|
|Converter|16 × 16 × 17.5|FGPipeConnectionFactory:po(-2,7,1.75;90)<br>Input0:bi(-2,-6.8,1;-90)<br>Input1:bi(2,-6.8,1;-90)<br>Output0:bo(2,6.6,1;90)|
|Quantum Encoder|22 × 50 × 14|Input1:bi(2,-24.6,1;-90)<br>Input2:bi(-2,-24.6,1;-90)<br>Input3:bi(-6,-21,1;-90)<br>Output0:bo(-2,21,1;90)<br>PipeInput1:pi(6,-20.9,1.75;-90)<br>PipeOutput1:po(2,21.6,1.75;90)|
|Miner Mk.1|6 × 14 × 16.3|Output0:bo(0,8,1;90)|
|Miner Mk.2|6 × 14 × 17.5|Output0:bo(0,8,1;90)|
|Miner Mk.3|6 × 14 × 17.5|Output0:bo(0,8,1;90)|
|Water Extractor|20 × 18 × 23|FGPipeConnectionFactory:po(0,-4.6,2.4;270)|
|Oil Extractor|8 × 13 × 18|FGPipeConnectionFactory:po(0,7.6,1.75;90)|
|Resource Well Pressurizer|15 × 15 × 22.5|sem portas|
|Resource Well Extractor|5 × 5 × 5.7|FGPipeConnectionFactory:po(1,0,3.75;0)|
|Conveyor Splitter|4 × 4 × 2.6|Input1:bi(-1,0,0;180)<br>Output1:bo(1,0,0;0)<br>Output2:bo(0,1,0;90)<br>Output3:bo(0,-1,0;-90)|
|Smart Splitter|4 × 4 × 2.6|Input1:bi(-1,0,0;180)<br>Output1:bo(1,0,0;0)<br>Output2:bo(0,1,0;90)<br>Output3:bo(0,-1,0;-90)|
|Programmable Splitter|4 × 4 × 2.6|Input1:bi(-1,0,0;180)<br>Output1:bo(1,0,0;0)<br>Output2:bo(0,1,0;90)<br>Output3:bo(0,-1,0;-90)|
|Conveyor Merger|4 × 4 × 2.6|Input1:bi(-1,0,0;180)<br>Input2:bi(0,1,0;90)<br>Input3:bi(0,-1,0;-90)<br>Output1:bo(1,0,0;0)|
|Priority Merger|4 × 4 × 2.6|Input1:bi(-1,0,0;180)<br>Input2:bi(0,1,0;90)<br>Input3:bi(0,-1,0;-90)<br>Output1:bo(1,0,0;0)|
|Pipeline Pump Mk.1|3.8 × 1.2 × 1.2|Connection0:pi(-1.5,0,0;180)<br>Connection1:po(1.95,0,0;0)|
|Pipeline Pump Mk.2|5 × 1.2 × 1.2|Connection0:pi(-2,0,0;-180)<br>Connection1:po(2,0,0;0)|

Notas: nos splitters e mergers a entrada/saída em x é o eixo do fluxo, e a clearance é "soft" (4 × 4 m). Os Generators não estão nesta tabela; estão no `registry.json` e em `FGBuildableGenerator*`.

**Cobertura total.** Todas as receitas, portas e clearances estão nos dois ficheiros fonte; o script da secção 6 extrai-as.

**Lista das alternativas por máquina** (nomes sem o prefixo "Alternate:"):

- **Smelter (1):** Pure Aluminum Ingot.
- **Foundry (12):** Basic Iron Ingot, Coke Steel Ingot, Compacted Steel Ingot, Copper Alloy Ingot, Fused Quartz Crystal, Iron Alloy Ingot, Molded Beam, Molded Steel Pipe, Solid Steel Ingot, Steel Cast Plate, Tempered Caterium Ingot, Tempered Copper Ingot.
- **Constructor (11):** Aluminum Beam, Aluminum Rod, Biocoal, Cast Screws, Caterium Wire, Charcoal, Iron Pipe, Iron Wire, Steel Canister, Steel Rod, Steel Screws.
- **Assembler (32):** Adhered Iron Plate, Alclad Casing, Automated Miner, Bolted Frame, Bolted Iron Plate, Caterium Circuit Board, Cheap Silica, Coated Iron Canister, Coated Iron Plate, Compacted Coal, Copper Rotor, Crystal Computer, Electric Motor, Electrode Circuit Board, Electromagnetic Connection Rod, Encased Industrial Pipe, Fine Black Powder, Fine Concrete, Fused Quickwire, Fused Wire, Heat Exchanger, Insulated Cable, OC Supercomputer, Plastic AI Limiter, Plutonium Fuel Unit, Quickwire Cable, Quickwire Stator, Rubber Concrete, Silicon Circuit Board, Steel Rotor, Steeled Frame, Stitched Iron Plate.
- **Manufacturer (17):** Automated Speed Wiring, Caterium Computer, Classic Battery, Flexible Framework, Heavy Encased Frame, Heavy Flexible Frame, Infused Uranium Cell, Insulated Crystal Oscillator, Plastic Smart Plating, Radio Connection Unit, Radio Control System, Rigor Motor, Silicon High-Speed Connector, Super-State Computer, Turbo Electric Motor, Turbo Pressure Motor, Uranium Fuel Unit.
- **Refinery (21):** Coated Cable, Diluted Packaged Fuel, Electrode Aluminum Scrap, Heavy Oil Residue, Leached Caterium Ingot, Leached Copper Ingot, Leached Iron Ingot, Polyester Fabric, Polymer Resin, Pure Caterium Ingot, Pure Copper Ingot, Pure Iron Ingot, Pure Quartz Crystal, Quartz Purification, Recycled Plastic, Recycled Rubber, Sloppy Alumina, Steamed Copper Sheet, Turbo Heavy Fuel, Turbofuel, Wet Concrete.
- **Blender (8):** Cooling Device, Diluted Fuel, Distilled Silica, Fertile Uranium, Heat-Fused Frame, Instant Scrap, Nitro Rocket Fuel, Turbo Blend Fuel.
- **Particle Accelerator (7):** Cloudy Diamonds, Dark Matter Crystallization, Dark Matter Trap, Instant Plutonium Cell, Oil-Based Diamonds, Petroleum Diamonds, Turbo Diamonds.
- **Converter (2):** Dark-Ion Fuel, Pink Diamonds.

## 6. Estrutura do en-US.json (Docs.json)

Caminho na instalação: `<jogo>/CommunityResources/Docs/en-US.json`, em UTF-16 LE com BOM. A cópia usada aqui está em UTF-8, por isso o leitor deve detetar o BOM.

É um array de grupos `{ "NativeClass": "...FGRecipe'", "Classes": [ ... ] }` (112 grupos). Quase todos os valores são **strings**, incluindo números, booleanos e listas, que usam o formato de texto do Unreal.

| NativeClass | Conteúdo | Campos importantes |
|---|---|---|
| `FGRecipe` | receitas e construção | `mIngredients`, `mProduct`, `mManufactoringDuration` (grafia do jogo), `mProducedIn`, `mRelevantEvents` |
| `FGItemDescriptor` | itens | `mDisplayName`, `mForm` (`RF_SOLID`, `RF_LIQUID`, `RF_GAS`), `mStackSize`, `mResourceSinkPoints`, `mSmallIcon` |
| `FGResourceDescriptor` | recursos naturais | os mesmos |
| `FGItemDescriptorBiomass`, `FGItemDescriptorNuclearFuel`, `FGPowerShardDescriptor`, `FGAmmoType*`, `FGEquipmentDescriptor`, `FGConsumableDescriptor` | outros itens | **também têm de ser lidos**, senão faltam ingredientes |
| `FGBuildableManufacturer`, `...VariablePower` | máquinas | `mPowerConsumption`, `mPowerConsumptionExponent`, `mManufacturingSpeed`, `mProductionShardSlotSize` |
| `FGBuildableResourceExtractor`, `...WaterPump`, `...Fracking*` | extratores | `mExtractCycleTime`, `mItemsPerCycle`, `mAllowedResources` |
| `FGBuildableConveyorBelt`, `...Lift`, `...Pipeline` | transporte | `mSpeed`, `mFlowLimit` |
| `FGSchematic` | marcos, MAM, alternativas, loja | `mType`, `mTechTier`, `mCost`, `mUnlocks[].mRecipes`, `mSchematicDependencies` |

Cuidados:

- Fluidos vêm em litros: dividir por 1000 para m³.
- O edifício de uma receita de construção é um `Desc_X_C`; o objeto colocado é `Build_X_C`.
- `mTechTier` só é o tier do jogo para marcos (`EST_Milestone`).
- Filtrar de `mProducedIn` a oficina e a Build Gun.
- Valor por minuto: `quantidade × 60 / duração`, depois × clock.

Exemplos reais (abreviados):

```json
{"ClassName": "Recipe_IronPlate_C",
 "mDisplayName": "Iron Plate",
 "mIngredients": "((ItemClass=\"...Desc_IronIngot_C'\",Amount=3))",
 "mProduct": "((ItemClass=\"...Desc_IronPlate_C'\",Amount=2))",
 "mManufactoringDuration": "6.000000",
 "mProducedIn": "(\"...Build_ConstructorMk1_C\",\"...BP_WorkBenchComponent_C\",...)"}

{"ClassName": "Build_ConstructorMk1_C",
 "mDisplayName": "Constructor",
 "mPowerConsumption": "4.000000",
 "mManufacturingSpeed": "1.000000",
 "mProductionShardSlotSize": "1"}

{"ClassName": "Schematic_1-2_C",
 "mDisplayName": "Logistics", "mType": "EST_Milestone", "mTechTier": "1",
 "mUnlocks": [{"Class": "BP_UnlockRecipe_C",
   "mRecipes": "(\"...Recipe_ConveyorAttachmentSplitter_C'\",\"...Recipe_ConveyorAttachmentMerger_C'\",\"...Recipe_ConveyorLiftMk1_C'\")"}]}
```

Extração mínima em Python:

```python
import json, re

def load(path):
    raw = open(path, 'rb').read()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
    groups = json.loads(raw.decode(enc))
    return {g['NativeClass'].split('.')[-1].strip("'"): g['Classes'] for g in groups}

def stacks(text):   # ingredientes, produtos, custos
    return [(c, int(n)) for c, n in re.findall(r"\.(\w+_C)'?\"?'?,Amount=(\d+)", text or '')]

def classes(text):  # mProducedIn, mRecipes
    return re.findall(r'\.(\w+_C)', text or '')
```

`scripts/gamedata.mjs` do sf-balancer e [Docs.json.ts](https://github.com/satisfactory-dev) mostram o mesmo em JS/TS (o segundo não foi revisto).

## 7. Manifold, load balancer, divisões por 5 e 7, loopback

**Manifold:** um belt passa por todas as máquinas, com um splitter à frente de cada uma. As primeiras enchem, o excesso segue. Em regime permanente todas recebem a sua taxa, desde que o belt leve o total. Vantagens: compacto, fácil de expandir. Desvantagem: tempo de enchimento.

**Load balancer:** cada saída recebe a mesma parte desde o início. Útil para arranque imediato ou para repartir entre comboios, camiões ou fábricas.

Fontes: [Manifold](https://satisfactory.wiki.gg/wiki/Manifold), [Balancer](https://satisfactory.wiki.gg/wiki/Balancer), [satisfactory.gg/balancer](https://www.satisfactory.gg/balancer). Para fluidos não há balancer com splitters; usam-se junções.

**Porquê só 2 e 3.** Cada splitter divide por 2 ou 3, por isso uma árvore só produz frações com denominador `2^a × 3^b`.

**Loopback** ([Tutorial:Prime splitter arrays](https://satisfactory.wiki.gg/wiki/Tutorial:Prime_splitter_arrays)). Para `p` saídas: escolher `n ≥ p` da forma `2^a3^b`, dividir por `n` e devolver `n − p` saídas a um merger à entrada.

- Em regime permanente: `troço = entrada × n / p`, cada saída = `entrada / p`.
- **Condição:** `troço ≤ capacidade do belt`. Logo `entrada ≤ capacidade × p / n`.
- Exemplo: 60/min em 5 → 72/min no troço (Mk2). Num Mk5 (780), a entrada máxima para 1→5 é 650/min.

**Oversplit + sink:** as `n − p` saídas vão para o AWESOME Sink. Não há sobrecarga, mas cada saída recebe `entrada / n` e perde-se material. Só sólidos.

**Várias entradas, N→M** (designs do sf-balancer):

- *Funil:* juntar tudo e dividir por M. O belt comum leva o total.
- *Matriz:* dividir cada entrada em M e juntar uma parte de cada em cada saída. Mais peças, belts menos carregados.

**O teu teste 4×15 → 5×12.** O funil junta 60/min e o loopback precisa de 72, logo exige Mk2. Mas a matriz (cada entrada ÷6 com 1 retorno) leva só 18/min no troço e cabe em Mk1: 16 splitters e 14 mergers. O teste deve dizer que rede é esperada, ou aceitar qualquer rede exata que respeite a Mk.

**Outros testes.**
- 3×5 → 5×3: cabe em Mk1 mesmo em funil (troço de 18/min).
- 10 Modular Frames/min com receitas normais: 240 minério de ferro, confirmado pelas receitas. Com Mk2 são precisos pelo menos 2 belts de minério.
- 210 quartz/min sem overclock: a 100%, Silica pede 22,5/min e Quartz Crystal 37,5/min. Soluções inteiras exatas: 1 + 5 ou 6 + 2 máquinas. Outras repartições exigem underclock.

Balancers de Factorio servem só como **princípio geral** (entradas/saídas, "throughput unlimited"); a peça base lá é 2→2 ([Balancer mechanics](https://wiki.factorio.com/Balancer_mechanics)).

## 8. Algoritmos para redes de splitters e mergers

**8.1 Árvore direta (M = 2^a·3^b).** Aplicar primeiro os divisores por 2 e depois os por 3 minimiza os splitters: cada nível custa o produto dos fatores anteriores. 6 = 2×3 dá 3 splitters; 3×2 dá 4. O satisfactory.gg mostra 4 para 1→5 e 1→6, ou seja, não é mínimo.

**8.2 Loopback e sink.** Como na secção 7. Não escolher só o menor `n`: **testar todos os `n = 2^a3^b ≥ p`** até ao limite do belt.

| Divisão | Opção óbvia | Alternativa | Carga no troço |
|---|---|---|---|
| 1→8 | árvore 8: 7 splitters | 9 com 1 retorno: 4 splitters + 1 merger | 1,125× |
| 1→7 | 8 com 1 retorno: 7 + 1 | 9 com 2 retornos: 4 + 1 | 1,286× |

(Contagens calculadas pela fórmula; validar no simulador.)

**8.3 Mergers.** Para juntar `k` belts: `⌈(k−1)/2⌉` mergers. Em cascata, verificar a capacidade de cada troço, não só o total.

**8.4 Rácios desiguais.** [rebenitez1802/satisfactory-tools](https://github.com/rebenitez1802/satisfactory-tools) reduz os rácios a inteiros com soma N, escolhe o menor `B = 2^a3^b ≥ N`, devolve `B − N` unidades e divide o tronco recursivamente, cortando só onde uma saída atravessa a fronteira de um ramo. É compacto e verificado por simulação, mas o autor avisa que não é mínimo.

**8.5 Como o sf-balancer resolve** (commit `d8d7bd7`):

- `src/logic/splitters.js`: `isDirect`, `nextDirect`, `splitTree` (2 antes de 3), opções loop/sink, contagem de mergers e junções.
- `src/logic/balancers.js`: gera candidatos (matriz, funil, *butterfly* em base mista, variantes com loop ou sink, matriz com entradas a metade quando o loop rebenta o belt), valida cada troço contra a capacidade e conta peças. Aceita blueprints do jogador como caixa N→M.
- `src/logic/ranking.js`: ordenação dos candidatos (deduzido pelo nome; não lido).
- `src/logic/flownet.js`: expande os nós ideais em peças reais ligadas por belts.
- `src/planner/model/solve.ts`: fluxo da fábrica; corre num Web Worker (`src/planner/solver.ts` é só essa ponte).

**8.6 Busca do mínimo.** Para casos pequenos: busca em profundidade iterativa sobre o número de peças, ou ILP/SAT, com o fluxo resolvido como sistema linear (os loops impedem uma simples propagação). O custo cresce de forma exponencial; usar limite de tempo e recorrer à construção 8.1–8.4.

**Pipeline recomendado:** (1) gerar vários candidatos; (2) resolver o fluxo estacionário com `fractions.Fraction`; (3) rejeitar os que excedem a Mk, considerando a redistribuição quando há bloqueios; (4) ordenar por (splitters + mergers, mergers, carga máxima).

## 9. Disposição 2D e belts com poucos cruzamentos

**Camadas (método de Sugiyama):** (1) remover temporariamente as arestas de retorno; (2) coluna = maior distância desde a origem; (3) ordenar cada coluna por baricentro ou mediana, em várias passagens; (4) atribuir coordenadas; (5) encaminhar os belts.

**Grelha:** foundations de 8 × 8 m; splitters e mergers ocupam 4 × 4 m; máquinas conforme a secção 5. Usar células de 1 m (a grelha do holograma) e respeitar portas, comprimento e raio de curva.

**Encaminhamento:** A* Manhattan com custo por comprimento, curva, cruzamento e subida de nível; encaminhar primeiro os belts longos e fazer *rip-up and reroute* dos conflituosos. Um cruzamento resolve-se passando um belt a outra altura.

**O que fazem os projetos:**

| Projeto | Abordagem |
|---|---|
| sf-balancer (`flowlayout.js`) | coluna por profundidade, linha por baricentro dos vizinhos, escolha do lado da porta conforme o sentido vertical, retornos fora do cálculo de profundidade; `layout3d.js` põe cada camada num andar, ligado por lifts |
| ficsit-bottleneck | `@dagrejs/dagre` para o grafo; planta própria com filas de máquinas em manifold (`src/core/layout.ts`) |
| SFTools | `elkjs`, `@antv/layout` e X6 |
| rebenitez1802 | dagre; atribuição gulosa de "faixas" para separar belts sobrepostos (`beltRouting.ts`) |

Para Python/PySide6: implementar camadas + baricentro (o grafo é pequeno) ou usar `grandalf`; desenhar com `QGraphicsScene`. O ELK exige JavaScript ou Java. **NÃO CONFIRMADO:** adequação atual do `grandalf`.

## 10. Ficheiros .sav e .sbp

**.sav** ([Save files](https://satisfactory.wiki.gg/wiki/Save_files), [Save file format](https://satisfactory.wiki.gg/wiki/Save_file_format)):

- Cabeçalho não comprimido com versões; desde a 1.1.1.1 a versão do cabeçalho é 14 e inclui o nome do save.
- Corpo em blocos **zlib**, com até 131 072 bytes descomprimidos cada; cada bloco tem cabeçalho próprio com tamanhos.
- Lá dentro estão objetos Unreal serializados (atores, componentes, propriedades).
- Localização no Windows: `%LOCALAPPDATA%\FactoryGame\Saved\SaveGames\`.

**.sbp + .sbpcfg** ([Blueprint](https://satisfactory.wiki.gg/wiki/Blueprint)): o `.sbp` tem cabeçalho e corpo em blocos comprimidos; o `.sbpcfg` guarda descrição e ícone. O leitor de referência é `src/parser/satisfactory/blueprint/` na biblioteca abaixo.

| Biblioteca | Lê | Licença |
|---|---|---|
| [@etothepii/satisfactory-file-parser](https://github.com/etothepii4/satisfactory-file-parser) (TS) | `.sav`, `.sbp`, `.sbpcfg`; lê e escreve | MIT (`LICENCE.md`) |
| Goz3rr/SatisfactorySaveEditor (C#) | `.sav` | **NÃO CONFIRMADO** (não revisto; pode estar desatualizado) |

Para o teu objetivo (saber o que está desbloqueado), basta descomprimir e encontrar o gestor de schematics e a sua lista de schematics comprados. Opções: chamar o parser TS num processo Node auxiliar, ou portar só o necessário. **NÃO CONFIRMADO:** nome exato da propriedade no save e suporte declarado do parser para 1.2 (o README publicado lista até 1.1).

## 11. Ícones a partir da instalação do jogo

1. Instalar [FModel](https://docs.ficsit.app/satisfactory-modding/latest/Development/ExtractGameFiles.html).
2. Apontar para a pasta do jogo; usar `CommunityResources/FactoryGame.usmap` e `CustomVersions.json` (este está em UTF-16 LE).
3. Carregar `FactoryGame-Windows.utoc` (os assets UE5 estão em `.utoc/.ucas`; há também `.pak`).
4. Texturas em PNG. Os caminhos vêm do Docs.json (`mSmallIcon`, `mPersistentBigIcon`) e da classe, por exemplo `FactoryGame/Content/FactoryGame/Resource/Parts/<Item>/UI/`.
5. Guardar em `images/<ClassName>.png` e listar as que faltam.

**Aspetos legais (não sou advogado):**

- A documentação de modding diz que redistribuir os assets exige permissão; são da Coffee Stain.
- Para uso pessoal, extrai-os na tua máquina e **não os metas no repositório nem no .exe**. O teu repositório é MIT; essa licença não pode cobrir os ícones. "Fair use" não é uma autorização garantida.
- **satisfactory-calculator.com:** o repositório do mapa proíbe reutilizar código e dados ([SC-InteractiveMap](https://github.com/AnthorNet/SC-InteractiveMap)). **NÃO CONFIRMADO:** `robots.txt` e termos do site para imagens. O teu prompt de construção manda respeitá-los e usar os ícones do jogo se não permitirem: recomendo ir logo pelos do jogo.
- `scripts/icons.mjs` do sf-balancer descarrega ícones de um commit do satisfactory-logistics; não os extrai do jogo. Os ícones continuam a ser da Coffee Stain.

A página [Reusing Game Files](https://docs.ficsit.app/satisfactory-modding/latest/Development/ReuseGameFiles.html) trata de reutilização dentro de mods, não fora do jogo.

## 12. Ferramentas existentes

| Ferramenta | O que faz | O que te falta nela | Licença | Reutilizável |
|---|---|---|---|---|
| [satisfactory-calculator.com](https://satisfactory-calculator.com/en/planners/production) (SCIM) | planeador, mapa, editor de saves, blueprints | divisões abstratas (o problema que descreves); não testei a opção "Implements splitters/mergers" visível no teu screenshot | proprietário; reutilização proibida no repositório do mapa | só referência visual, com código próprio |
| [satisfactorytools.com](https://www.satisfactorytools.com) / [SFTools](https://github.com/SatisfactoryTools/SFTools) | planeador com LP (HiGHS), grafo editável, codex, mapa | **NÃO CONFIRMADO** se gera splitters reais | MIT; os ícones são usados com permissão dada a eles | modelo LP, ideias de UI |
| [greeny/SatisfactoryTools](https://github.com/greeny/SatisfactoryTools) | antecessor | descontinuado | código MIT; ícones restritos ao repositório original | formato de dados |
| [sf-balancer](https://github.com/AdolfoCarneiro/sf-balancer) ([site](https://sf-balancer.vercel.app)) | fábrica por blocos, balancers com peças reais, planta à escala em foundations, vista 3D | é web; o Build não é um otimizador a partir de um alvo como o teu (avaliado pelo README) | MIT | **algoritmos, casos de teste, extrator** |
| [rebenitez1802/satisfactory-tools](https://github.com/rebenitez1802/satisfactory-tools) | balancer de rácios arbitrários, planeador | não garante mínimo | **sem LICENSE**: todos os direitos reservados | só ideias |
| [satisfactory.gg/balancer](https://www.satisfactory.gg/balancer) | balancer N→M desenhado, aviso de Mk insuficiente; o site tem também planeador, mapa e editor de saves | contagens nem sempre mínimas (1→5) | sem licença publicada na página | só para comparar resultados |

**Bónus, não pedidos:**

| Projeto | Nota | Licença |
|---|---|---|
| [satisfactory-logistics](https://github.com/rockfactory/satisfactory-logistics) | planeador; fonte do `docs-en.json` | MIT |
| [ficsit-bottleneck](https://github.com/bartasos/ficsit-bottleneck) | planeador com planta, suporta mods | GPL-3.0-or-later (copiar código obriga a GPL) |
| [Satisfactory-Forge](https://github.com/drakkhis/Satisfactory-Forge) | simulador de fluxo web. O briefing descreve uma versão Go+Wails, que não localizei | sem LICENSE |
| [satisplanner (lfals)](https://github.com/lfals/satisplanner) | manifold ou árvore com recirculação. Há vários projetos com este nome | sem LICENSE |
| [planejador-satisfactory](https://github.com/Felipe-Meneguzzi/planejador-satisfactory) | diagrama manual e gerador com LP | sem LICENSE |

## Recomendações para a implementação

**Arquitetura de dados**

- Importador: `en-US.json` → `data/items.json`, `recipes.json`, `buildings.json`, `unlocks.json`, com a versão e o hash do ficheiro de origem.
- Chaves = `ClassName`. Nomes só para mostrar.
- Portas e dimensões num ficheiro separado, escrito por ti. O `registry.json` não tem licença: usa a tabela da secção 5 como valores de referência e confirma-os em jogo.
- Exceções explícitas num `overrides.json` (slot do Smelter, purezas).

**Motor de cálculo**

- Programação linear: uma variável por receita, balanço por item, limites por node. `scipy.optimize.milp` (HiGHS) serve e permite contar máquinas inteiras.
- Objetivos separados: recursos, máquinas, energia. O de "menos splitters" não é linear: resolver primeiro a produção, gerar várias soluções e comparar as redes.
- Modo inverso: maximizar a saída com os limites dos nodes (cada node com pureza, Mk e clock).
- Guardar taxas como `Fraction`; converter só para apresentar.

**Solver de splitters**

- Começar por manifold, depois árvore direta, loopback, sink e matriz (secção 8).
- Um simulador de fluxo independente valida cada rede: entrada = saída em cada nó, nenhuma aresta acima da Mk, e a regra de redistribuição quando há bloqueios.
- Filtrar candidatos pelo que está desbloqueado.

**UI e grelha**

- PySide6, `QGraphicsView`, tema escuro, português europeu, sem emojis.
- Separadores Outputs, Inputs e Options como nos teus screenshots; grafo e planta como duas vistas do mesmo modelo.
- A checklist de construção sai por ordem topológica, com ids estáveis para guardar as caixas marcadas.

**Importar e exportar**

- Projetos em JSON com versão de esquema. PNG e checklist em texto.
- `.sav` como fase opcional e apenas de leitura.

**Riscos legais**

- Sem ícones nem `en-US.json` no repositório ou no `.exe`.
- Copiar código só de projetos MIT, mantendo o aviso de copyright.
- Nada de GPL nem de repositórios sem licença.

**Próximos passos**

1. Importar o teu `en-US.json` e comparar as 291 receitas.
2. Confirmar em jogo: slot do Smelter; partilha do merger saturado; um loopback 1→5 e o 1→8 via 9.
3. Escrever o simulador de fluxo antes do gerador de redes.
4. Corrigir o teste 4×15 → 5×12 (secção 7).
5. Extrair os ícones com o FModel.

## Fontes

**Wiki e web:** [Patch 1.2.5.3](https://satisfactory.wiki.gg/wiki/Patch_1.2.5.3), [Conveyor Splitter](https://satisfactory.wiki.gg/wiki/Conveyor_Splitter), [Smart Splitter](https://satisfactory.wiki.gg/wiki/Smart_Splitter), [Programmable Splitter](https://satisfactory.wiki.gg/wiki/Programmable_Splitter), [Priority Merger](https://satisfactory.wiki.gg/wiki/Priority_Merger), [Balancer](https://satisfactory.wiki.gg/wiki/Balancer), [Manifold](https://satisfactory.wiki.gg/wiki/Manifold), [Prime splitter arrays](https://satisfactory.wiki.gg/wiki/Tutorial:Prime_splitter_arrays), [Clock speed](https://satisfactory.wiki.gg/wiki/Clock_speed), [Production amplifier](https://satisfactory.wiki.gg/wiki/Production_amplifier), [Pipeline Manual](https://satisfactory.wiki.gg/images/3/39/Pipeline_Manual.pdf), [Save files](https://satisfactory.wiki.gg/wiki/Save_files), [Extracting Game Files](https://docs.ficsit.app/satisfactory-modding/latest/Development/ExtractGameFiles.html), [satisfactory.gg/balancer](https://www.satisfactory.gg/balancer), [SC-InteractiveMap](https://github.com/AnthorNet/SC-InteractiveMap), [Balancer mechanics (Factorio)](https://wiki.factorio.com/Balancer_mechanics).

Várias destas páginas foram consultadas por excertos de pesquisa e não na íntegra (Programmable, Balancer, Manifold, Clock speed, Production amplifier, Save files, docs.ficsit). Em integral: Splitter, Smart Splitter, Priority Merger, satisfactory.gg. Não foram abertas as páginas Conveyor_Merger, Conveyor_Belts, Conveyor_Lift, Pipeline, Pipeline_Pump, Miner, Water_Extractor, Oil_Extractor, Resource_Well_*, Power_Shard, Somersloop e Blueprint: esses números vêm do Docs.json.

**Código e dados:** satisfactory-logistics `bbd951f` (`data/docs-en.json`); factorio-lab-to-satisfactory-blueprint `9c85ad6` (`sfy/data/registry.json`, `lab/vendored/sfy/data.json`); sf-balancer `d8d7bd7`; rebenitez1802/satisfactory-tools `ebc0b4b`; SFTools `2864fe6`; greeny `fb43f81`; satisfactory-file-parser `9574911`; ficsit-bottleneck `b963d62`.

**Projeto:** `docs/planeamento/Prompts/1_prompt_pesquisa.md`, `2_prompt_construcao.md` e as imagens em `docs/planeamento/ImagesForReference/`.
