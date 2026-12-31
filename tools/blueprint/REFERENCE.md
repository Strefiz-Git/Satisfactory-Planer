# Referência técnica (confirmada por blueprints reais / parser)

> Base: `conversa-resumida.md` (testes reais com `@etothepii/satisfactory-file-parser` v4.1.2) + parse local do `base_vazio` (1.2.6). Só factos observados; o que falta está marcado.

## Ambiente testado

- Jogo: Satisfactory 1.2.6 (Steam), build `588266`, `CL#2148071914`, `++FactoryGame+rel-main-1.2.6`, UE 5.6.1 (package 522/1017).
- Parser: `@etothepii/satisfactory-file-parser` 4.1.2 (TS/JS, npm). Declara suporte até U1.2; **sem migração automática entre versões**.
- Node local: v22.23.5.

## Ficheiros

- `.sbp` = layout/entidades do blueprint (**obrigatório**).
- `.sbpcfg` = metadados (descrição, ícone, cor). Fontes secundárias dizem opcional; **não testado aqui**.

Pasta real de blueprints (Steam): `%LocalAppData%\FactoryGame\Saved\SaveGames\blueprints\<sessão>\`.

## Estrutura top-level (observada)

`ParseBlueprintFiles(name, sbpArrayBuffer, cfgArrayBuffer)` devolve:
`name`, `compressionInfo`, `header`, `config`, `objects`.

### `header` (base_vazio)
- `headerVersion: 2`, `saveVersion: 60`, `buildVersion: 588266`
- `designerDimension: {x:4,y:4,z:4}` (Mk.1)
- `recipeReferences: ["/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x2_01.Recipe_Foundation_8x2_01_C"]`
- `itemCosts`: lista de `{itemClass, amount}`

### `config`
- `configVersion: 6`, `description`, `color` RGBA float linear (ex. #C55C5C → ~0.55834/0.10702/0.10702/1), `iconID`, `referencedIconLibrary`, `iconLibraryType`, `lastEditedBy`.

### `compressionInfo`
- `chunkHeaderVersion: 572662306`, `packageFileTag: 2653586369`, `maxUncompressedChunkContentSize: 131072`, `compressionAlgorithm: 3`.

### Objeto (SaveEntity, observado em fundação)
Campos: `typePath, rootObject, instanceName, flags, properties, specialProperties, trailingData, saveCustomVersion, shouldMigrateObjectRefsToPersistent, parentEntityName, type, needTransform, wasPlacedInLevel, parentObject, transform, components`.
- `transform`: `rotation {x,y,z,w}` (quaternion), `translation {x,y,z}` em cm, `scale3d`.
- Fundação 2 m: `translation.z = 100` (centro), rotação 180° Z observada como `{x:0,y:0,z:-1,w~-5.55e-17}`.
- `instanceName`: padrão `Persistent_Level:PersistentLevel.<Class>_<ID>`.

## Class paths / componentes observados (de blueprints reais)

- Fundação: `/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x2_01.Build_Foundation_8x2_01_C`
- Constructor: `/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C`
- Belt Mk5: `/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk5/Build_ConveyorBeltMk5.Build_ConveyorBeltMk5_C`
- Power line: `/Game/FactoryGame/Buildable/Factory/PowerLine/Build_PowerLine.Build_PowerLine_C`
- Pipeline: `/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline.Build_Pipeline_C`
- Pipeline support: `/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipelineSupport.Build_PipelineSupport_C`
- Splitter: `/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C`
- Merger: `/Game/FactoryGame/Buildable/Factory/CA_Merger/Build_ConveyorAttachmentMerger.Build_ConveyorAttachmentMerger_C`
- Power pole Mk3: `/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Build_PowerPoleMk3.Build_PowerPoleMk3_C`
- Componentes: `/Script/FactoryGame.FGFactoryConnectionComponent`, `FGPipeConnectionComponent`, `FGPowerConnectionComponent`, `FGInventoryComponent`, `FGFactoryLegsComponent`, `FGPowerInfoComponent`, `FGPipeConnectionFactory`.
- Propriedades observadas em fundação: `BuiltBy`, `mCustomizationData.SwatchDesc`, `mBuiltWithRecipe`.
- Special properties observados: `EmptySpecialProperties`, `ConveyorSpecialProperties`, `PowerLineSpecialProperties`.

## Belts / conexões / splines (parcial)

- Belts/pipes têm componentes de conexão e referências `mConnectedComponent`.
- `ConveyorSpecialProperties` existe; `mSplineData` com pontos `SplinePointData` (`Location`, `ArriveTangent`, `LeaveTangent` presumido) observado em blueprint real grande.
- Power lines: `PowerLineSpecialProperties` / instâncias de wire.
- **Não confirmado:** esquema mínimo completo para spline/belt/lift funcional, flags/índices de conexão, necessidade de objetos auxiliares (`ConveyorChainActor` etc.), validação em 1.2.6.

## Limites do Blueprint Designer (correção do utilizador)

- **Mk.1 32×32×32 m**
- **Mk.2 40×40×40 m**
- **Mk.3 48×48×48 m**

(Existe discrepância em fontes comunitárias; validar no jogo. A tabela antiga no resumo foi marcada para ignorar.)

## Padrão usado nos scripts experimentais (`gen_*.mjs`)

Observado nos testes (não garantido como estável):
- Clonar um "cluster" de objetos de um seed real: root `SaveEntity` + objetos cujo `instanceName` começa por `<root>.` ou `parentEntityName == root`.
- Reescrever strings/IDs (`rewriteStrings`) para um novo `instanceName` (novo ID numérico).
- Ajustar `transform.translation/rotation` na entidade.
- Limpar refs externas inválidas (`sanitizeRefs` devolve `{levelName:"",pathName:""}` quando a ref aponta para objeto inexistente) e remover propriedades ligadas a conexões/cabos quando se clona sem as ligações.
- Receitas: `mCurrentRecipe` como `ObjectProperty` com `value.pathName` para o path da receita.

## Riscos / falhas observadas

- Crashes do jogo ao carregar/colocar blueprints gerados (UE5 FactoryGame, 588266): stack inclui `AFGBuildableBlueprintDesigner::OnBlueprintLoaded` / `AFGBlueprintSubsystem::CreateBuildableFromData` / `FObjectInstancingGraph::GetInstancedSubobject` (assertion `!IsGarbageCollecting()`). **Causa não isolada.**
- Objetos "no ar" quando Z foi calculado como se já houvesse fundação.
- Belts exigem spline + propriedades especiais + mapeamento bidirecional de conexões; tentativa incompleta = risco alto.
- Blueprints oversized/modded podem exceder limites vanilla.

## Não confirmado / falta

- Campos mínimos completos por tipo de máquina (receita/clock/potencial/inventários/ports) para 1.2.6.
- Esquema mínimo de `mSplineData` para belts/lifts/pipes e de wires.
- Pivots/ancoragem exatos por designer.
- Writer Python nativo.
- Se `.sbpcfg` é opcional no load 1.2.6.
- Impacto em save game (não testado).
