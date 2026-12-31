# Ferramenta de blueprints (`.sbp` / `.sbpcfg`)

Ferramenta **experimental** para ler/escrever blueprints do Satisfactory 1.2.x fora do jogo, usando o parser TypeScript `@etothepii/satisfactory-file-parser`.

> Estado: **não integrada na app**. Fluxo de trabalho: uma alteração de cada vez, com teste no jogo entre cada passo.

## Pré-requisitos

- Node.js instalado (testado com `v22.23.5`).
- Dependências instaladas nesta pasta:

```powershell
cd tools/blueprint
npm install
```

O pacote usado é `@etothepii/satisfactory-file-parser` (v4.1.2 no `package.json`).

> 
ode_modules/ fica **na pasta do projeto** (	ools/blueprint/node_modules/) para a tool funcionar localmente, mas está **ignorado pelo git** (	ools/blueprint/.gitignore). Não apagar; se faltar, correr 
pm install.

## Ficheiros

| Ficheiro | Papel |
| --- | --- |
| `sbp_cli.mjs` | CLI principal (uso real). |
| `roundtrip_test.mjs` | Script antigo/hardcoded de round-trip (lê `base_vazio.json` da pasta atual). Preferir `sbp_cli.mjs roundtrip`. |
| `gen_*.mjs` / `sbp_cli_tool.mjs` | Scripts históricos de experiências (gerar layouts/máquinas). Não são CLI geral; têm caminhos/ficheiros hardcoded e assumem seeds/JSONs específicos na pasta atual. Mantidos como referência de tentativas, não como interface estável. |
| `package.json` / `package-lock.json` | Dependências Node. |
| `node_modules/` | Dependências instaladas (não versionar). |

## Utilização (CLI)

Correr a partir de `tools/blueprint/` (para resolver o `node_modules` local):

```powershell
# Ver informação resumida de um blueprint real
node sbp_cli.mjs info <nome> <in.sbp> <in.sbpcfg>

# Parse para JSON (inspeção)
node sbp_cli.mjs parse-pair <nome> <in.sbp> <in.sbpcfg> <out.json>

# Round-trip sem alterações (ler -> escrever)
node sbp_cli.mjs roundtrip <nome> <in.sbp> <in.sbpcfg> <out.sbp> <out.sbpcfg> [--report <out.json>]
```

`<nome>` é o nome lógico do blueprint (ex.: `base_vazio`). O parser usa-o ao ler o par.

### Exemplo (base real do jogo)

```powershell
node sbp_cli.mjs info base_vazio "C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\base_vazio.sbp" "C:\Users\Strefiz\AppData\Local\FactoryGame\Saved\SaveGames\blueprints\sTRE\base_vazio.sbpcfg"

node sbp_cli.mjs roundtrip base_vazio `
  "...\sTRE\base_vazio.sbp" "...\sTRE\base_vazio.sbpcfg" `
  "C:\Temp\base_vazio_roundtrip.sbp" "C:\Temp\base_vazio_roundtrip.sbpcfg"
```

## Lógica / como funciona

1. **Leitura**: lê os bytes de `.sbp` e `.sbpcfg` e converte para `ArrayBuffer` (`buffer.slice(byteOffset, byteOffset+byteLength)`). Isto é obrigatório: passar `Uint8Array/Buffer` diretamente falha no `DataView` interno.
2. **Parse**: `Parser.ParseBlueprintFiles(nome, sbpArrayBuffer, cfgArrayBuffer)` devolve o objeto em memória (`header`, `config`, `objects`, `compressionInfo`, ...).
3. **Escrita**: `Parser.WriteBlueprintFiles(parsed, onHeader, onChunk)` escreve o binário por chunks; o `.sbpcfg` vem em `res.configFileBinary`.
4. **Round-trip**: não altera `parsed`; apenas reescreve. O comando `roundtrip` faz ainda um re-parse do resultado e reporta `sameBytes`/contagens.

Formato observado (confirmado pelo parse):
- `.sbp` = layout/entidades (obrigatório). `.sbpcfg` = metadados/ícone/cor/descrição.
- Top-level: `name`, `compressionInfo`, `header`, `config`, `objects`.
- `header`: `saveVersion`/`buildVersion`/`designerDimension`/`recipeReferences`/`itemCosts`.
- `config`: `configVersion`, descrição, cor RGBA float, `iconID`, `iconLibraryType`.
- Objetos: `SaveEntity`/`SaveComponent` com `typePath`, `instanceName`, `transform` (quaternion `rotation`, `translation` cm, `scale3d`), `properties`, `components`, etc.

## Evidência confirmada (round-trip)

Base real `base_vazio` (Satisfactory 1.2.6, saveVersion 60, buildVersion 588266, 1 fundação, 4x4x4):
- parse OK;
- escrita OK;
- re-parse OK (`objects=1`, mesmos metadados);
- **bytes idênticos ao original** (`sameBytes.sbp=true`, `sameBytes.cfg=true`, 895/261 bytes).

Isto confirma o round-trip técnico do parser; **a confirmação final é carregar/colocar no jogo**.

## Limites e regras (não inventar)

- Designer (confirmado pelo utilizador): **Mk.1 32×32×32 m, Mk.2 40×40×40 m, Mk.3 48×48×48 m**. Não usar a tabela antiga do resumo.
- Não inventar campos/classes/APIs: tirar campos de blueprints reais parseados.
- Alterações ao formato: **uma de cada vez**, com teste no jogo entre cada.
- Riscos conhecidos: structs diferirem entre versões, splines/conexões (`mConnectedComponent`, `mSplineData`, `ConveyorSpecialProperties`) inválidas, crash ao carregar (já observado em testes anteriores, causa não isolada).
- O parser declara compatibilidade até U1.2 sem migração automática entre versões.

## Próximos passos (ordem)

1. Round-trip do `base_vazio` testado no jogo. *(feito tecnicamente; falta confirmação no jogo)*
2. Mover um objeto.
3. Adicionar um Constructor com receita.
4. Ligar um belt reto.

Se um passo falhar: isolar a causa antes de avançar.

