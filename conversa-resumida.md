# Handoff técnico: exportação de blueprints Satisfactory (conversa + testes)

> Documento para uma IA que vai trabalhar no código do projeto e não viu esta conversa.
> Não é resumo: reúne factos, evidências, comandos, saídas, decisões implícitas, incógnitas e riscos úteis para decidir/implementar a exportação de blueprints.
> Regra aplicada: não inventar classes/campos/APIs/fontes; suposições marcadas; quando algo não foi tratado, fica "não abordado".

## 1. Veredicto: viabilidade, dificuldade e maiores riscos

**Veredicto (da conversa, relatório inicial):** "Viabilidade: Viável como exportador modular (por blocos/andares), não como gerador automático de megafábricas perfeitas num único clique." / "Dificuldade: Média-alta (a matemática do planeador já existe; o custo está na engenharia reversa dos structs reais do .sbp, routing de belts/pipes e empacotamento)."

**Maiores riscos (relatório inicial):**
1. "Divergência de structs entre a build 1.2 do jogo e o parser."
2. "Splines e ligações inválidas que corrompam ou impeçam a colocação."
3. "Ultrapassar limites dimensionais ou de contagem de entidades do designer."
4. "Atrito no packaging PyInstaller + runtime JS."

**Riscos/evidências adicionais observados nos testes (confirmados por conversa/logs):**
- Compatibilidade parser/jogo não é total na prática: `base_vazio` (1.2.6, saveVersion 60, buildVersion 588266) foi parseado por `Parser.ParseBlueprintFiles`; um blueprint grande `Ballistic Warp Drive (1)` também foi parseado (saveVersion 52, buildVersion 418783, designerDimension 48x48x6, 15646 objetos). Mas "o próprio parser avisa que não migra versões" (relatório inicial) — compatibilidade 100% sem round-trip na build exata é suposição.
- Crashes do jogo ao carregar/colocar blueprints gerados foram reportados várias vezes (logs de crash Unreal Engine 5 / FactoryGame, Version: 588266, Launcher: Steam, Net Mode: Singleplayer, Using Mods: No, Edited Save: No). Exemplo de stack trace inclui `AFGBuildableBlueprintDesigner::OnBlueprintLoaded` / `AFGBlueprintSubsystem::CreateBuildableFromData` / `FObjectInstancingGraph::GetInstancedSubobject` (assertion `!IsGarbageCollecting()`). Causa exata: não confirmada nesta conversa.
- Um teste inicial colocou construtores "no ar" porque a altura foi definida como se já tivessem fundação de 2 metros (feedback do utilizador: "eles estao no ar, porque puseste a altura deles como se ja tivessem uma fonducao de 2 metros"). Ajuste de Z/rotação foi iterado.
- Conectividade de belts/splines: geração de belts foi explicitamente deixada de fora num teste ("Belts Mk.3: ficam de fora desta primeira passagem porque os belts exigem geração de spline + ConveyorBeltSpecialProperties + re-mapeamento bidirecional de mConnectedComponent"). Testes posteriores com belt mostraram necessidade de tratar splines/portas; detalhes completos de implementação final não fechados na conversa.
- Blueprints "gigantes" podem exceder limites do designer vanilla; um exemplo testado (`Ballistic Warp Drive (1)`) tinha `designerDimension: { x: 48, y: 48, z: 6 }` e 15646 objetos — maior/fora do perfil normal de Mk.3 (ver limites). Risco de recusa/corrupção/omissão ao colocar: reportado por fontes no relatório inicial; não revalidado exaustivamente aqui.
- Corromper saves: não abordado diretamente como teste controlado. Risco existe por natureza de ficheiros binários/IDs/refs inválidas (suposição de risco operacional; não comprovado nesta conversa).

## 2. Respostas às 7 perguntas

### 1) Qual é o formato atual de .sbp/.sbpcfg e quais os campos mínimos para o jogo carregar o blueprint? O que se sabe aplica-se à 1.2.6?

**Confirmado (relatório inicial, fontes citadas na conversa: GitHub/npm etothepii4/satisfactory-file-parser, Supercraft hosting, Loafhosts):**
- `.sbp`: "geometria/layout e entidades do blueprint (obrigatório)".
- `.sbpcfg`: "metadados (descrição, ícone e cor; opcional para o jogo carregar, mas sem ele perde ícone/descrição)".
- Parser `@etothepii/satisfactory-file-parser` (TypeScript, npm package.json indexado v4.1.2, licença MIT) "Suporta leitura, edição e escrita de ficheiros .sav, .sbp e .sbpcfg, com compatibilidade declarada até U1.2 (sem migração automática entre versões do jogo)".
- Versão do jogo mencionada no contexto/testes: `FactoryGame+rel-main-1.2.6` (visto no `base_vazio` e nos logs de crash: `Version: 588266`).

**Confirmado por inspeção real com parser (base_vazio, 1.2.6):**
- `Parser.ParseBlueprintFiles(name, sbpArrayBuffer, cfgArrayBuffer)` devolveu objeto com chaves: `name`, `compressionInfo`, `header`, `config`, `objects`.
- `base_vazio.json` (Bytes: 3560): `objects len: 1`.
- `header`: `headerVersion: 2`, `saveVersion: 60`, `buildVersion: 588266`, `designerDimension: { x: 4, y: 4, z: 4 }`, `recipeReferences` inclui `/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x2_01.Recipe_Foundation_8x2_01_C`, `itemCosts` presentes.
- `objectVersionData`: `saveObjectVersionDataVersion: 0`, `packageFileVersion: { ue4Version: 522, ue5Version: 1017 }`, `licenceVersion: 3`, `engineVersion: { major: 5, minor: 6, patch: 1, changelist: 2148071914, branch: '++FactoryGame+rel-main-1.2.6' }`.
- `config`: `configVersion: 6`, `description` presente, `color` RGBA float linear (`r: 0.5583403706550598, g: 0.10702311992645264, b: 0.10702311992645264, a: 1`), `iconID: 17`, `referencedIconLibrary: '/Game/FactoryGame/-Shared/Blueprint/IconLibrary'`, `iconLibraryType: 'IconLibrary'`, `lastEditedBy`.
- `compressionInfo`: `chunkHeaderVersion: 572662306`, `packageFileTag: 2653586369`, `maxUncompressedChunkContentSize: 131072`, `compressionAlgorithm: 3`.
- Objeto SaveEntity (fundação): campos observados `typePath, rootObject, instanceName, flags, properties, specialProperties, trailingData, saveCustomVersion, shouldMigrateObjectRefsToPersistent, parentEntityName, type, needTransform, wasPlacedInLevel, parentObject, transform, components`.
- `transform` observado: `rotation: { x: 0, y: 0, z: -1, w: -5.551115123125783e-17 }, translation: { x: 0, y: 0, z: 100 }, scale3d: { x: 1, y: 1, z: 1 }`. `needTransform: true`. `specialProperties: { type: 'EmptySpecialProperties' }`.

**Campos mínimos para o jogo carregar:** não abordado como especificação formal mínima. A conversa só confirmou estrutura real de um blueprint válido simples e que `.sbpcfg` é opcional para carregar (mas perde ícone/descrição) segundo fontes.

**Aplica-se à 1.2.6?** Parcialmente confirmado: parse de `base_vazio` 1.2.6 funcionou; parse de blueprint mais antigo (saveVersion 52 / buildVersion 418783) também funcionou. Escrita/round-trip funcional no jogo 1.2.6: não confirmado de forma robusta (houve crashes em blueprints gerados).

### 2) Há parser/writer Python fiável para 1.2? Se não, compensa portar, chamar o parser TypeScript ou gerar um JSON intermédio?

**Confirmado (relatório inicial):** "Alternativas nativas em Python: Não foi confirmada nas fontes uma biblioteca Python equivalente, madura e atualizada para escrita completa de .sbp 1.2."

**Confirmado (conversa):** uso prático de `@etothepii/satisfactory-file-parser` via Node.js local funcionou para parse.
- Instalação: `npm init -y`, `npm pkg set type="module"`, `npm install @etothepii/satisfactory-file-parser`, `npm install -D typescript @types/node`.
- Exports relevantes observados: `Parser.ParseBlueprintFiles`, `Parser.WriteBlueprintFiles`, `Parser.ParseSave`, `Parser.WriteSave`, `Parser.JSONStringifyModified`, `BlueprintConfig.Parse`, `BlueprintConfig.Serialize`, `BlueprintReader`, `BlueprintWriter`, `BlueprintConfigReader`, `BlueprintConfigWriter`, classes de propriedades/special properties (`ConveyorSpecialProperties`, `PowerLineSpecialProperties`, etc.).
- Assinatura usada com sucesso: `Parser.ParseBlueprintFiles(name, sbpArrayBuffer, cfgArrayBuffer)` (requer `ArrayBuffer`, não `Uint8Array/Buffer` como primeiro argumento do DataView interno).

**Compensa portar/chamar TS/JSON intermédio:** 
- Recomendação prática da conversa: usar CLI Node.js/TS com `@etothepii/satisfactory-file-parser`, ler/escrever JSON intermédio; chamar via subprocess a partir do PySide6/PyInstaller.
- Portar para Python: não abordado em detalhe; custo/risco alto por formato binário UE/Satisfactory e ausência de lib Python madura confirmada.
- Writer Python fiável para 1.2: não abordado/confirmado.

### 3) Como se representam rotações, posições das portas e ligações de belts, pipes e lifts?

**Rotações/posições (confirmado por base_vazio):**
- `transform.rotation` é quaternion `{x,y,z,w}`; `translation` em cm (UE units); `scale3d`.
- Exemplo fundação 2m: `translation.z = 100` (centro de fundação de 200 cm), rotação 180° em Z observada como quaternion `{x:0,y:0,z:-1,w:~0}`.

**Ligações/portas (parcialmente confirmado por inspeção de blueprints reais):**
- `FGFactoryConnectionComponent` aparece como componente (muito frequente; no `Ballistic Warp Drive (1)` foram 4295 ocorrências). Contém referências de ligação (ex.: `mConnectedComponent` observado em inspeções pontuais na conversa).
- `ConveyorSpecialProperties` existe para conveyors/lifts? (lista de special properties inclui `ConveyorSpecialProperties`; no warp drive: `ConveyorSpecialProperties: 1075` para 1070 belts Mk5 + outros? contagem exata por tipo não decomposta totalmente). 
- Belts/pipes: `mSplineData` / `SplinePointData` observado no warp drive (`"name": "SplinePointData"`, `"subtype": "SplinePointData"`, `"type": "SplinePointData"`). "O traçado fica em properties.mSplineData.values[], onde cada ponto é um SplinePointData com Location, ArriveTangent (e presumivelmente LeaveTangent)."
- Pipes: `FGPipeConnectionComponent` (589 no warp drive, 232 no fuel generators). Ligações a pipes/junctions via componentes de conexão; detalhe completo de campos não mapeado exaustivamente.
- Lifts: não abordado em detalhe de campos específicos além de menção geral.

**Ligações geradas por script vs copiadas:** "Não confirmado nas fontes consultadas o formato literal das referências entre portas ou dos pontos de spline de belts/pipes dentro do .sbp." / "Suposição fundamentada: ... plausível que ligações consistentes ... sejam aceites ... mas não está confirmado que o jogo aceite grafos de ligações construídos do zero sem round-trip de templates reais."

### 4) Como obter e confirmar os class paths e nomes de propriedades (FModel, Docs.json) de edifícios, junctions, belts, pipes, postes e cabos?

**Confirmado na prática desta conversa:**
- Extrair de blueprints reais: parsear `.sbp/.sbpcfg` com `@etothepii/satisfactory-file-parser` e inspecionar `typePath`, `properties`, `specialProperties`, `components`.
- Class paths observados (exemplos reais):
  - `/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x2_01.Build_Foundation_8x2_01_C`
  - `/Script/FactoryGame.FGFactoryConnectionComponent`
  - `/Script/FactoryGame.FGInventoryComponent`
  - `/Script/FactoryGame.FGPipeConnectionComponent`
  - `/Script/FactoryGame.FGPowerConnectionComponent`
  - `/Script/FactoryGame.FGPowerInfoComponent`
  - `/Script/FactoryGame.FGFactoryLegsComponent`
  - `/Script/FactoryGame.FGPipeConnectionFactory`
  - `/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk5/Build_ConveyorBeltMk5.Build_ConveyorBeltMk5_C`
  - `/Game/FactoryGame/Buildable/Factory/PowerLine/Build_PowerLine.Build_PowerLine_C`
  - `/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline.Build_Pipeline_C`
  - `/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipelineSupport.Build_PipelineSupport_C`
  - `/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C`
  - `/Game/FactoryGame/Buildable/Factory/CA_Merger/Build_ConveyorAttachmentMerger.Build_ConveyorAttachmentMerger_C`
  - `/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C`
  - `/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Build_PowerPoleMk3.Build_PowerPoleMk3_C`
  - Recipe/path exemplos: `/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x2_01.Recipe_Foundation_8x2_01_C`, `/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot16.SwatchDesc_Slot16_C`
- Propriedades observadas em fundação: `BuiltBy`, `mCustomizationData.SwatchDesc`, `mBuiltWithRecipe`.
- Para máquinas/receitas/clock: inspeção planeada em testes (`c1_base`, `c1_clock_var` mencionados) mas JSONs/resultados detalhados dessas amostras específicas não estão totalmente presentes nesta conversa exportada; testes posteriores geraram planos com máquinas/splitters/mergers e houve iterações sobre receitas/rotação (`gen_mf_plan_v2.mjs (receitas + rot0 + splitters/mergers com z configurável)` aparece na conversa).

**FModel / Docs.json:** mencionados como fontes possíveis na pergunta do utilizador; não abordado em detalhe nesta conversa (sem procedimento/comandos/fontes confirmadas). 

### 5) Como mapear a planta 2D (metros e andar) para coordenadas 3D e foundations, dentro dos limites de 32/40/48 m?

**Confirmado por dados reais:**
- Coordenadas UE em cm. `translation.z = 100` para fundação de 2m (200 cm de altura) => centro a 100 cm.
- `designerDimension` em `base_vazio`: `{x:4,y:4,z:4}` (Mk.1, coerente com 4x4 foundations de 8m?; o relatório inicial cita 32m x 32m x 32m = 4x4 fundações). 
- `designerDimension` do `Ballistic Warp Drive (1)`: `{x:48,y:48,z:6}` (não corresponde aos limites vanilla Mk.3; indica blueprint oversized/modificado).

**Limites (relatório inicial, fontes citadas: Supercraft hosting / Satisfactory Q&A / comunidade; nota de discrepância):**
- Mk.1 (Tier 4): 32m × 32m × 32m (4×4 fundações).
- Mk.2 (Tier 7): 48m × 48m × 42m (introduzido na 1.1).
- Mk.3 (Tier 8): 56m × 56m × 50m.
- "Nota de discrepância nas fontes: Existem referências comunitárias antigas/conflitantes..." "trate os valores da tabela como referência de guia e valide no jogo."

**Mapeamento planta 2D -> 3D:** não abordado como algoritmo implementado final. Implicações confirmadas: trabalhar em cm; converter rotação 2D (Z) para quaternion; respeitar pivot/centro observado; alinhar por andares/fundações. "Não abordado" para regra exata de snapping/offset de portas por tipo de máquina.

### 6) Que dados mínimos precisam os splines e lifts para não ficarem "encostados mas não ligados"?

**Parcialmente confirmado:**
- Belts/pipes têm componentes de conexão (`FGFactoryConnectionComponent` / `FGPipeConnectionComponent`) e referências `mConnectedComponent`.
- Belts têm `specialProperties` tipo `ConveyorSpecialProperties` (observado em exports do parser e em contagens do warp drive).
- `mSplineData` com pontos `SplinePointData` contendo `Location`, `ArriveTangent` (e presumivelmente `LeaveTangent`) observado no warp drive.
- Power lines têm `PowerLineSpecialProperties` (309 no warp drive).

**Não confirmado / falta:** esquema mínimo completo de campos para spline funcional (belts/pipes/lifts), regras de tangentes, flags, índices de conexão, se é necessário `ConveyorChainActor`/outros objetos auxiliares em todos os casos, e validação no jogo 1.2.6. A conversa conclui: "Portas e splines exatas: ligar FGFactoryConnectionComponent ↔ mConnectedComponent e gerar mSplineData / mWireInstances a partir das posições reais das portas, não de um layout rígido." (nota/objetivo, não implementação validada).

### 7) O primeiro MVP deve gerar um blueprint colocável ou só uma lista/marcação? Qual o risco de corromper saves?

**Não abordado como decisão final.**

**Evidência útil para decisão:**
- Relatório inicial propôs "exportador modular (por blocos/andares)" e PoC mínima incremental.
- Testes reais mostraram que gerar entidades colocáveis é possível de explorar mas houve crashes ao carregar/colocar blueprints gerados; belts/splines/conexões são a parte frágil.
- MVP mais seguro (inferência prática, marcada como suposição): começar por gerar blueprint simples colocável (fundações + máquinas sem belts, ou com templates clonados) OU gerar JSON/plano/marcação para validação; "lista/marcação" reduz risco de ficheiro inválido mas não entrega blueprint utilizável.

**Risco de corromper saves:** não abordado com evidência direta. A conversa focou em ficheiros de blueprint (`.sbp/.sbpcfg`) na pasta de blueprints, não em saves. Copiar blueprints malformados pode causar falha de load/colocação/crash; impacto em save do mundo não foi testado/confirmado.

## 3. Factos confirmados, cada um com o link da fonte

> Nota: a conversa citou fontes por nome (GitHub, npm, Supercraft hosting, Loafhosts, Reddit, Satisfactory Q&A, MineStrator, WinterNode, SatisGrid) mas quase não incluiu URLs completas no texto. Abaixo preservo as fontes tal como citadas; só incluo URL completa quando apareceu explicitamente na conversa.

| Facto confirmado | Fonte (como citada / link) |
|---|---|
| Existe parser TS `@etothepii/satisfactory-file-parser` (repo `etothepii4/satisfactory-file-parser`), suporta `.sav/.sbp/.sbpcfg`, compatibilidade declarada até U1.2, sem migração automática entre versões. | GitHub/npm (citado na conversa: "repositório etothepii4/satisfactory-file-parser (npm @etothepii/satisfactory-file-parser, versão 4.1.2 no package.json indexado)"). URL completa: não abordado. |
| Licença do parser: MIT (confirmado no package.json / npm, conforme conversa). | GitHub/npm (citado). URL completa: não abordado. |
| Parser expõe classes/funções incluindo `Parser.ParseBlueprintFiles`, `Parser.WriteBlueprintFiles`, `Parser.JSONStringifyModified`, `BlueprintConfig.Parse/Serialize` (observado localmente via `Object.keys`). | Observação local na conversa (Node.js v22.23.5 / npm install). |
| `.sbp` contém geometria/layout/entidades; `.sbpcfg` metadados (descrição, ícone, cor), opcional para carregar. | Supercraft hosting / Loafhosts (citados na conversa). URLs completas: não abordado. |
| `Parser.ParseBlueprintFiles` aceita `(name, sbpArrayBuffer, cfgArrayBuffer)` e devolve objeto com `name, compressionInfo, header, config, objects`. | Observação local na conversa (parse bem-sucedido de `base_vazio`). |
| Blueprint `base_vazio` (1.2.6) parseado: `saveVersion 60`, `buildVersion 588266`, `designerDimension {x:4,y:4,z:4}`, `engineVersion ... branch '++FactoryGame+rel-main-1.2.6'`. | Ficheiro local do utilizador parseado na conversa: `C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\base_vazio.sbp/.sbpcfg`. |
| Objeto fundação tem `transform.rotation` quaternion, `translation` cm, `scale3d`, `needTransform`, `specialProperties.type='EmptySpecialProperties'`. | Mesmo parse local (`base_vazio.json`). |
| Cor do `.sbpcfg` é RGBA float linear (ex. #C55C5C -> ~0.558,0.107,0.107,1). | Mesmo parse local (`base_vazio.json`). |
| Blueprint grande `Ballistic Warp Drive (1)` parseado: 28203559 bytes JSON, 15646 objects, `designerDimension {x:48,y:48,z:6}`, `saveVersion 52`, `buildVersion 418783`, `configVersion 0`. | Ficheiro local do utilizador parseado na conversa. |
| Tipos/special properties observados no warp drive incluem `FGFactoryConnectionComponent`, `FGPipeConnectionComponent`, `FGPowerConnectionComponent`, `FGInventoryComponent`, `ConveyorSpecialProperties`, `PowerLineSpecialProperties`, `SplinePointData`. | Mesmo parse local (`warp_drive.json` resumo/inspeções). |
| Caminho de blueprints singleplayer Windows observado: `C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\...` | Ambiente local do utilizador na conversa. |
| URL de blueprint externo mencionada para teste: `https://satisfactory-calculator.com/en/blueprints/index/details/id/4048/name/24+Fuel+generators+%286000MW%29+v1.2` | Mensagem do utilizador na conversa. |
| Restrição do projeto: "não usar código com licença incompatível; não descarregar de static.satisfactory-calculator.com." | Instrução do utilizador (esta tarefa). |

## 4. Suposições e como testar cada uma

| Suposição | Como testar |
|---|---|
| O parser 4.1.2 (declara U1.2) consegue escrever blueprints carregáveis na build 1.2.6 (saveVersion 60 / buildVersion 588266) sem migração. | Round-trip: parsear `base_vazio` 1.2.6 -> serializar com `Parser.WriteBlueprintFiles` -> copiar para pasta de blueprints -> carregar no jogo 1.2.6. Depois repetir com blueprint gerado do zero. |
| IDs/`instanceName` podem ser gerados/renumerados sem colisão desde que únicos. | Gerar dois blueprints com IDs únicos e com IDs duplicados; carregar no jogo e observar crash/comportamento. |
| `designerDimension` pode ser maior que Mk.3 e o jogo ainda carrega (caso warp drive). | Comparar `designerDimension` original vs modificado; testar load/placement na 1.2.6; verificar se jogo recusa/ajusta. |
| Ligações de belts/pipes geradas por script são aceites se referências e splines forem consistentes. | Criar blueprint mínimo com 2 máquinas + 1 belt reto: gerar `FGFactoryConnectionComponent` refs + `ConveyorSpecialProperties` + `mSplineData` coerentes; carregar no jogo e verificar se belt está funcional (não só visual). |
| `SplinePointData` precisa de `Location`, `ArriveTangent`, `LeaveTangent` (LeaveTangent presumido). | Inspecionar belts/lifts/pipes reais no JSON (warp drive/fuel generators) e listar campos exatos; gerar com/sem campo e testar. |
| Cores em `.sbpcfg` devem ser linear RGBA float. | Gerar config com cor linear conhecida e confirmar no jogo; comparar com valor sRGB errado. |
| `config` pode ser omitido? (fontes dizem opcional para carregar). | Remover `.sbpcfg` de um blueprint válido e testar se o jogo carrega. |
| Um blueprint com entidades "no ar" sem fundação pode carregar mas é frágil/indesejado. | Testar mesmo layout com e sem fundações; observar posição/colisão/crash. |
| O crash `OnBlueprintLoaded`/`GetInstancedSubobject` observado foi causado por refs/objetos inconsistentes (não por outra coisa). | Capturar `.dmp`/log completo, comparar objeto gerado com seed válido campo-a-campo; testar remoção incremental de componentes (belts, recipes, directions) até isolar. |
| Python pode orquestrar Node CLI empacotado no PyInstaller. | Prova de empacotamento: incluir `node`/binário standalone + script no build PyInstaller; executar round-trip em máquina limpa Windows. |

## 5. Parser e repositórios: link, versão, licença, estado e o que dá para reaproveitar

| Item | Link | Versão | Licença | Estado (conforme conversa) | O que dá para reaproveitar |
|---|---|---|---|---|---|
| `etothepii4/satisfactory-file-parser` / `@etothepii/satisfactory-file-parser` | não abordado (URL completa não apareceu; citado como GitHub/npm) | 4.1.2 (package.json indexado, citado) | MIT (citado) | "Suporta leitura, edição e escrita de ficheiros .sav, .sbp e .sbpcfg, com compatibilidade declarada até U1.2"; manutenção "Parcialmente confirmada / a verificar em detalhe" | Base principal para parse/write `.sbp/.sbpcfg`; inspeção de estrutura; round-trip; gerar JSON intermédio. |
| `nova-tech-build/bpg-basic-demo` | não abordado | não abordado | não abordado | "Demonstração de geração/manipulação de blueprints..." (citado) | Ideias de manipulação (clonar fundação, mover, aplicar cor) a partir de `.sbp/.sbpcfg` base. |
| `kentskinner/satisfactory-planner` | não abordado | não abordado | não abordado | "Planeamento/otimização... não confirmado como gerador de .sbp funcionais prontos" | Lógica de planeamento/receitas/Docs (referência conceitual). |
| `Zistack/Satisfactory-Optimizer` | não abordado | não abordado | não abordado | "Otimização linear... sem geração de .sbp" | Otimização de produção (não export). |
| Satisfactory-Calculator blueprint (exemplo de teste) | https://satisfactory-calculator.com/en/blueprints/index/details/id/4048/name/24+Fuel+generators+%286000MW%29+v1.2 | não abordado | não abordado | Mencionado para teste manual pelo utilizador | Fonte de amostra para inspeção local (respeitar restrição: não descarregar de static.satisfactory-calculator.com). |

## 6. Guardar e importar blueprints (caminhos, singleplayer, servidor dedicado)

**Confirmado na conversa:**
- Singleplayer Windows (observado): `C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\<Sessao>\` (ex.: sessão `sTRE`).
- Par de ficheiros: `Nome.sbp` + `Nome.sbpcfg`.
- Relatório inicial: "Singleplayer (Windows): %LOCALAPPDATA%\FactoryGame\Saved\SaveGames\blueprints\<Sessao> (requer pelo menos um blueprint criado para gerar a estrutura, e o par .sbp + .sbpcfg com o mesmo nome; recarregar/reiniciar sessão se não aparecer)." (fonte citada: WinterNode)
- Servidor dedicado (relatório inicial): "Em instalações/hospedagens Linux (ex.: SFTP), é comum encontrar em ~/.config/Epic/FactoryGame/Saved/SaveGames/blueprints/<Sessao> (ou caminhos equivalentes sob FactoryGame/Saved/SaveGames/blueprints/)." / "Recomenda-se parar o servidor antes de copiar, respeitar o nome exato da sessão e reiniciar..." (fontes citadas: Supercraft hosting, MineStrator). 
- Relatos de comportamento por cliente/sessão e limites de replicação com centenas de blueprints: citado no relatório inicial (MineStrator + 1).

## 7. Abordagens descartadas, com o motivo

| Abordagem | Motivo / estado |
|---|---|
| Gerar megafábrica perfeita num único clique | Descartada como objetivo realista no relatório inicial; viável apenas como exportador modular por blocos/andares. |
| Usar parser Python nativo maduro para escrita `.sbp` 1.2 | Não confirmado que exista; alternativa prática recomendada foi CLI Node.js + parser TS. |
| Assumir compatibilidade 100% parser 4.1.2 com build 1.2.6 sem teste | Descartado explicitamente ("suposição" / risco de divergência de structs). |
| Construir grafo de belts/pipes/ligações do zero sem templates reais | Não confirmado; abordagem mais segura é clonar/parametrizar a partir de `.sbp` válido e validar round-trip. |
| Gerar belts/splines na primeira passagem do gerador modular | Adiado no teste: "Belts Mk.3: ficam de fora desta primeira passagem..." por exigir `mSplineData`/`ConveyorSpecialProperties`/re-mapeamento bidirecional de `mConnectedComponent`. |
| Usar código com licença incompatível / descarregar de `static.satisfactory-calculator.com` | Proibido por restrição do projeto. |
| `BlueprintConfig.Parse(new ContextReader(cfgAb))` direto no CLI improvisado | Falhou (OOM / uso incorreto de contexto); não necessário porque `ParseBlueprintFiles` já devolve `config`. |

## 8. Prova de conceito mínima, passo a passo

**PoC proposta no relatório inicial (conversa):**
1. "Criar o módulo no jogo dentro do Blueprint Designer (com fundação de referência e belts curtos/retos), guardar e localizar o par .sbp/.sbpcfg."
2. "Parsear o .sbp com @etothepii/satisfactory-file-parser para JSON e inspecionar os nós e ligações."
3. "Clonar o JSON num script externo alterando apenas coordenadas/receita/clock de um Constructor e re-serializar para um novo nome de ficheiro."
4. "Copiar para a pasta da sessão (singleplayer) e validar load no designer + stamp em vanilla."
5. "Só depois ligar o CLI ao QProcess/subprocess do PySide6."

**PoC prática executada/parcialmente executada na conversa (evidência):**
1. Instalar toolchain Node:
   - `mkdir sbp-tool && cd sbp-tool`
   - `npm init -y`
   - `npm pkg set type="module"`
   - `npm install @etothepii/satisfactory-file-parser`
   - `npm install -D typescript @types/node`
2. Confirmar exports:
   - `node -e "import('@etothepii/satisfactory-file-parser').then(m => console.log(Object.keys(m)))"`
   - `node -e "import('@etothepii/satisfactory-file-parser').then(m => { for (const k of ['Parser','BlueprintConfig','BlueprintConfigReader','ContextReader']) { const c=m[k]; if(!c) continue; const proto=Object.getPrototypeOf(c); console.log(k,'static:',Object.getOwnPropertyNames(c),'protoStatic:', proto?Object.getOwnPropertyNames(proto):[]); } })"`
3. Criar `sbp_cli.mjs` (versão funcional para parse-pair):
   - usar `Parser.ParseBlueprintFiles(name, toArrayBuffer(sbp), toArrayBuffer(cfg))`
   - serializar com `Parser.JSONStringifyModified` (fallback `JSON.stringify`)
   - comandos: `parse-pair` e `parse-cfg` (parse-cfg direto mostrou problema; evitar)
4. Parse de amostras:
   - `node sbp_cli.mjs parse-pair base_vazio "C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\base_vazio.sbp" "C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\base_vazio.sbpcfg" base_vazio.json`
   - `node --max-old-space-size=4096 sbp_cli.mjs parse-pair "Ballistic Warp Drive (1)" "...\Ballistic Warp Drive (1).sbp" "...\Ballistic Warp Drive (1).sbpcfg" warp_drive.json`
5. Inspecionar campos críticos:
   - top-level keys, header/config/compressionInfo, `objects.length`, tipos por `typePath`, `specialProperties`.
   - confirmar `transform/needTransform/components`.
6. Gerar blueprint de teste (iterativo, scripts mencionados na conversa): `gen_c1_test` (2 constructors), `gen_modular_frame_plan` (máquinas + splitters/mergers, sem belts), `gen_mf_plan_v2` (receitas + rot0 + z configurável), etc. Copiar para pasta de blueprints e testar no jogo.
7. Validar no jogo 1.2.6 (Steam, singleplayer): carregar/colocar; registar crash stack trace quando ocorrer.
8. Só depois de round-trip estável: adicionar belts/pipes (`mSplineData`, `ConveyorSpecialProperties`/`PowerLineSpecialProperties`, `mConnectedComponent` bidirecional), depois integrar no app Python via subprocess.

## 9. Dados/observações técnicas extra (úteis para implementação)

- **Conversão de cor:** UI hex (#C55C5C) observado como linear float ~0.55834/0.10702/0.10702 no config.
- **Unidades:** cm (UE). Fundação 2m => altura 200cm, centro z=100.
- **Rotação:** quaternion; 180° em Z observado como `(0,0,-1,~0)`.
- **Instance names:** padrão observado `Persistent_Level:PersistentLevel.<Class>_<ID>`.
- **SpecialProperties vistos:** `EmptySpecialProperties`, `ConveyorSpecialProperties`, `PowerLineSpecialProperties`.
- **Componentes de ligação vistos:** `FGFactoryConnectionComponent`, `FGPipeConnectionComponent`, `FGPowerConnectionComponent`, `FGInventoryComponent`, `FGFactoryLegsComponent`, `FGPowerInfoComponent`, `FGPipeConnectionFactory`.
- **Blueprint grande real (stress):** 15646 objetos; muitas conexões/splines; parse ok com Node `--max-old-space-size=4096`.
- **Blueprint de fuel generators (mencionado):** inspeção mostrou muitos `FGPipeConnectionComponent` (232) e presença de pipelines/power info; útil para validar pipes.
- **Crash observado (jogo):** `Version: 588266, Launcher: Steam, Net Mode: Singleplayer, Using Mods: No, Edited Save: No` com stack envolvendo `AFGBuildableBlueprintDesigner::OnBlueprintLoaded` ... `IsGarbageCollecting()` assertion. Causa raiz não isolada.
- **CLI wrapper final útil:** usar `ArrayBuffer` slices (`buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength)`), não passar `Uint8Array` diretamente ao parser.

## 10. Lacunas / "não abordado"

- Mapeamento exato e completo de campos para: receitas em máquinas (`mCurrentRecipe` etc. no contexto 1.2.6), clock/potential, splitters/mergers `mSavedDirections` completo, inventories/ports por tipo de máquina.
- Esquema mínimo validado para `mSplineData` de belts/lifts/pipes (todos os campos obrigatórios).
- Esquema mínimo validado para power wires (`mWireInstances`/PowerLineSpecialProperties) e auto-connect entre blueprints.
- Regras de pivot/ancoragem exatas na 1.2.6 para todos os designers.
- Confirmação de limites reais Mk1/Mk2/Mk3 na 1.2.6 in-game (tabela foi por fontes secundárias/comunidade).
- Writer Python nativo para `.sbp/.sbpcfg`.
- Estratégia final de empacotamento PyInstaller + Node runtime (testada).
- Se o jogo aceita blueprint sem `.sbpcfg` na 1.2.6 (dito por fontes, não testado aqui).
- Impacto real em saves/corrupção de save game (não testado).
- Procedimento com FModel/Docs.json para confirmar class paths/propriedades (mencionado, não detalhado).
- Implementação final de gerador de splines/conexões funcional no jogo.

## 11. Restrições explícitas (repetir no projeto)

- Não usar código com licença incompatível.
- Não descarregar de `static.satisfactory-calculator.com`.
- Não inventar classes, campos, APIs ou fontes.
- Validar tudo por round-trip em build real do jogo (1.2.6 / build 588266 observado).
