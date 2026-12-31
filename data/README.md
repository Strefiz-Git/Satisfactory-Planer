# Dados do jogo para a app

Ficheiros gerados automaticamente por `scripts/satisfactory_data.py` a partir de:

1. `CommunityResources/Docs/en-US.json` da instalacao local de Satisfactory (fonte primaria, versao em `meta.json`).
2. `https://satisfactory-calculator.com` (complemento: dimensoes, nº de portas, custo de construcao; **sem download de imagens**).

Todos os ficheiros estao em UTF-8 (`ensure_ascii=False`), usam **o nome da classe do jogo como chave** e tem no maximo ~2000 linhas. Nenhuma entrada e duplicada entre ficheiros.

## Estrutura fragmentada

`data/index.json` e o ponto de entrada global (contagens e lista de colecoes). Cada colecao tem `index.json` com `total`, `files` e `key_to_file` (classe -> ficheiro relativo), para a app carregar so o que precisa.

| Colecao | Divisao | Conteudo |
|---|---|---|
| `data/items/` | por `site_category` (`items`, `architecture`, `tools`, `ficsmas`, `vehicles`, `structures`, `buildings`, `uncategorized`) | nome, descricao, stack, forma, energia, sink points, cor de fluido, `icon_texture`, `image`, `site_url`, `recipes_produced_by`, `recipes_consumed_by`; descritores ligam-se ao edificio por `building` |
| `data/recipes/` | **um ficheiro por maquina de producao** (`Build_AssemblerMk1_C.json`, ...), alternativas em `alternate/`, resto em `other.json` | nome, `alternate`, `duration_s`, `ingredients`/`products` (`item`, `amount`, `per_min` a 100% de clock), `produced_in`, `crafted_in`, potencia variavel, `unlocked_by` |
| `data/buildings/` | por `site_category` | nome, descricao, `native_class`, `descriptor`, potencia e expoente, `manufacturing_speed`, `belt_speed_cm_s`, `flow_limit_m3_min`, `extract_cycle_time_s`, `shard_slots`, `size` (m), `ports`, `build_cost`, `icon_texture`, `image` |
| `data/unlocks/` | por `type` (`EST_MAM`, `EST_Milestone`, `EST_Alternate`, `EST_ResourceSink`, `EST_Custom`, `EST_Customization`, `EST_Tutorial`, `EST_HardDrive`) | nome, `tier`, `cost`, `unlocked_recipes`, `unlocked_buildings`, `unlocked_items` |
| `data/site_catalog/` | por `category` (9 categorias do site) | catalogo bruto do satisfactory-calculator (URLs, tamanhos, portas, custos) |
| `data/image_map/` | por `category` | classe -> `file` (`images/<ClasseDoJogo>.png`), `icon_texture` (textura no Docs.json), `name`, `category`; `index.json` contem `_meta` |

Ficheiros na raiz: `meta.json` (versao/build/contagens), `index.json` (indice global), `images_missing.json` (classes sem PNG; a app deve mostrar um icone com o nome).

Se uma divisao ultrapassar ~2000 linhas, e fatiada em `.<nome>.part1.json`, `.part2.json`, ... A atribuicao de uma receita e unica: `alternate/<maquina>` se for alternativa, `<maquina>` se tiver maquina de producao conhecida, caso contrario `other`.

## Regenerar

```powershell
python scripts/satisfactory_data.py all       # scrape (cache) + build + preparar mapa de imagens
python scripts/satisfactory_data.py build     # so regenera os JSON a partir do Docs.json + site_catalog
python scripts/satisfactory_data.py images    # recalcula images_missing.json e mostra passos FModel
python scripts/validate_data.py               # valida contagens, indices, duplicados e referencias
```

Opcoes uteis: `--docs CAMINHO`, `--delay 4` (respeita `Crawl-delay` do site),
`--details-all` (inclui detalhes de arquitetura/estruturas, ~500 paginas adicionais),
`--limit N` para testes no scrape.

O script guarda HTML em `scripts/.cache/` para nao repetir pedidos; essa pasta esta em `.gitignore`.

## Ícones: extrair do jogo com FModel

Os ícones não vêm no repositório: são da Coffee Stain Studios, para uso pessoal e sem
redistribuição. Cada pessoa extrai-os da sua cópia do jogo. Não os descarregues de sites
que o proíbem.

Precisas do Satisfactory instalado, do [FModel](https://fmodel.app/) e do Python 3. Os
comandos são para PowerShell, **na pasta que tem `data/` e `scripts/`**. Instala primeiro
as dependências do script:

```powershell
pip install requests beautifulsoup4
```

1. No FModel, abre `Directory` > `Selector`. Em «Add Undetected Game», nome `Satisfactory`,
   diretório = pasta de instalação do jogo. Carrega no botão **+** (não em OK), escolhe
   `GAME_UE5_6` em «UE Versions» e depois `OK`.
2. `Settings` > `General` > `Custom Versions`: substitui o texto todo pelo conteúdo de
   `<jogo>\CommunityResources\CustomVersions.json` (o ficheiro é UTF-16 LE).
3. No mesmo ecrã, ativa `Local Mapping File` e escolhe
   `<jogo>\CommunityResources\FactoryGame.usmap`.
4. `Settings` > `Models`: `Texture Format` = `PNG`. Confirma com `OK` e reinicia o FModel.
5. No separador `Archives`, seleciona `FactoryGame-Windows.utoc` e carrega em `Load`.
6. Em `Folders`, clica com o botão direito em `FactoryGame/Content/FactoryGame` >
   `Save Folder's Packages Textures`. Exporta todas as texturas, por isso demora e ocupa
   bastante espaço. A pasta de saída está em `Settings` > `General` (`Output Directory`).
7. Copia só as texturas que são ícones e importa-as. Troca `<pasta de saída do FModel>` pela pasta de saída:

   ```powershell
   $nomes = Select-String -Path data\image_map\*.json -Pattern '"icon_texture":\s*"([^"]+)"' |
       ForEach-Object { $_.Matches[0].Groups[1].Value } | Sort-Object -Unique
   New-Item -ItemType Directory -Force C:\Temp\sf_icons | Out-Null
   Get-ChildItem "<pasta de saída do FModel>" -Recurse -Filter *.png |
       Where-Object { $nomes -contains $_.BaseName } | Copy-Item -Destination C:\Temp\sf_icons
   python scripts/satisfactory_data.py fmodel C:\Temp\sf_icons
   ```

   O passo do filtro é necessário: sem ele, outras texturas com nomes parecidos podem
   substituir ícones. Não filtres só por `IconDesc`: faltariam ícones, incluindo os belts.
8. Reinicia a app. O script põe os ficheiros em `images/<ClassName>.png`.

No Codex, estes 7 não têm textura registada em `data/image_map/`, por isso o passo 7 não os cria:
`Build_BlueprintDesigner_Mk3_C`, `Build_PillarTop_C`,
`Build_Wall_Conveyor_8x4_04_Steel_C`, `Build_XmassLightsLine_C`, `Build_XmassTree_C`,
`Desc_HardDrive_C`, `Desc_ResourceSinkCoupon_C`.
Para cada um, procura o ícone no FModel e guarda-o à mão como `images/<ClassName>.png`.
Sem eles a app mostra as iniciais.

O passo 7 também atualiza `data/images_missing.json` e `data/image_map/index.json`
(estado local: não faças commit dessas alterações).

## Notas

- `per_min` e calculado para 100% de clock e velocidade base da maquina;
  overclock, somersloops e potencia variavel sao aplicados pela app.
- `mSpeed` esta em cm/s (ex.: 120 cm/s = 60 itens/min); `mFlowLimit` esta em
  m3/s (ex.: 5.0 = 300 m3/min).
- `size` e `ports` nao existem no Docs.json e vem do satisfactory-calculator;
  quando ausentes ficam a `null` (ou `{}` parcial).
