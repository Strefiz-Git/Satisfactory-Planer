# Satisfactory-Planer

Planeador de fábricas para **Satisfactory 1.2.6** (Python 3.13 + PySide6/Qt).
A partir dos produtos pretendidos, calcula máquinas, clocks, energia, recursos,
rede física (belts, pipes, splitters, mergers e Pipeline Junctions), planta em
foundations por andar e checklist de construção.

## Começar

### Usar o executável (sem Python)

Abre `dist/SatisfactoryPlaner/SatisfactoryPlaner.exe`. Para ver os ícones, segue antes
[Obter os ícones](#obter-os-ícones-com-o-fmodel). Na pasta ao lado do `.exe`
estão `config.json`, `data/`, `images/`, `scripts/` e `projects/` — **não os
apagues nem os separes do executável**. `config.json` indica onde a app procura
esses dados:

```json
{"data_dir": "data", "images_dir": "images", "projects_dir": "projects"}
```

### Correr a partir do código-fonte

```powershell
pip install -r app/requirements.txt
python -m app
```

## Obter os ícones com o FModel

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

## Como usar

Cada campo tem um botão **i** com a explicação. Abre com clique, Espaço ou Enter e fecha
com Esc ou clique fora. **F1** mostra os atalhos de teclado; o tamanho do texto (100/125/150%)
escolhe-se na barra.

1. **Outputs**: escolhe os produtos e a taxa (/min). No modo inverso os valores
   são proporções a partir dos nodes de recursos.
2. **Inputs**: acrescenta nodes (recurso, pureza, miner, clock). Sem nodes, a
   app usa entradas genéricas por belt/pipe.
3. **Options**: tier desbloqueado, belt/pipe máximos, power shards, somersloops,
   otimização (recursos, máquinas, energia, menos splitters), manifold ou
   balancer exato, receitas alternativas e importação do `en-US.json` do jogo.
   A Planta compara dois layouts (o habitual e um com os splitters mais cedo) em
   belts, cruzamentos, profundidade e lifts; a **Prioridade da planta** decide os
   casos com ganhos e perdas.
4. **Calcular**: consulta os separadores **Resumo**, **Grafo**, **Planta** e
   **Checklist**.
   - No **Grafo**: `Realista / Simples` e `Para a direita / Para baixo`,
     zoom com a roda do rato, arrastar para mover, `Ajustar à janela`.
     Um grafo grande abre ampliado no início da cadeia; `Ajustar à janela` (ou 0)
     mostra tudo.
   - Se mudares o pedido depois de calcular, aparece um aviso junto do `Calcular`.
   - No **Grafo** e na **Planta**, passa o rato sobre uma ligação ou um cartão:
     a cadeia do material fica destacada (até à máquina anterior e seguinte), o
     resto esbate e o tracejado e as bolinhas andam no sentido do fluxo.
   - Na **Planta**: escolhe o andar no seletor; a escala é em metros sobre a
     grelha de foundations.
     **Filtrar** esconde belts e pipes, todos ou por material.
   - Na **Checklist**: passos por andar, categoria e grupo (máquinas iguais;
     belts e pipes por material), com contagens e barra de progresso. Um grupo
     concluído recolhe-se e abre o seguinte. Um belt entre andares aparece no
     andar de partida. Marcar um grupo, categoria ou andar marca tudo o que está
     dentro (acima de 10 passos há `Anular`). Há `Esconder concluídos`, pesquisa
     por máquina, material ou número, `Ver na Planta` (ou Enter) e os `Materiais`
     de construção.
   - Barra superior: modo, `Novo`, `Abrir`, `Guardar` (JSON em `projects/`),
     `Exportar` > `Imagem PNG` (planta se estiveres nesse separador; caso contrário
     grafo) ou `Texto` (plano + checklist), `Definições` (tema, língua, tamanho do
     texto e predefinições), nome do projeto e `Atalhos`.

Mais detalhes em `app/README.md`. Limites conhecidos e avisos em
`docs/BUGS.md` ([English](docs/BUGS.en.md), [Español](docs/BUGS.es.md)); na pasta do
executável são `BUGS.md`, `BUGS.en.md` e `BUGS.es.md`.

## Atualizar o jogo (receitas, imagens e etc.)

Os dados não são escritos à mão: vêm do `CommunityResources/Docs/en-US.json` da
instalação local do jogo e são gerados em `data/` por `scripts/satisfactory_data.py`.
Quando sair uma versão nova de Satisfactory (ou faltar uma receita ou ícone):

1. **Receitas / itens / edifícios / desbloqueios**: no separador *Options* usa
   **«Importar en-US.json do jogo»** (ou, na raiz do projeto,
   `python scripts/satisfactory_data.py build --docs "<caminho>\Docs\en-US.json"`).
   Confirma a versão em `data/meta.json`.
2. **Ícones**: segue a secção [Obter os ícones](#obter-os-ícones-com-o-fmodel).
3. **Validar e testar**:

```powershell
python scripts/validate_data.py
python -m pytest tests
```

Os testes usam `tests/fixtures/` e também `data/` se existir. O GitHub Actions
(`.github/workflows/tests.yml`) corre-os em cada push e pull request.

## Gerar o executável

```powershell
python app/build.py
```

Cria/Atualiza `dist/SatisfactoryPlaner/` com `SatisfactoryPlaner.exe` (ícone
`app/resources/icon.ico` embutido), `data/`, `images/`, `scripts/`, `config.json`
e `projects/`. Para partilhar, envia a pasta inteira. Os ícones pertencem à
Coffee Stain Studios e destinam-se a uso pessoal; o código do projeto é MIT
(`LICENSE`).

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `app/` | código Python da aplicação, `requirements.txt` e `resources/` (ícone) |
| `data/` | coleções JSON fragmentadas do jogo e `data/README.md` (geração e ícones) |
| `images/` | PNGs de itens e edifícios do jogo, indexados por nome de classe |
| `scripts/` | extração de dados, mapa de imagens e validação |
| `projects/` | projetos guardados pelo utilizador |
| `dist/SatisfactoryPlaner/` | pacote distribuível gerado por `app/build.py` |
| `docs/` | roadmap, TODO, bugs, notas de pesquisa e planeamento |
| `tools/blueprint/` | tool experimental de blueprints `.sbp/.sbpcfg` (não integrada na app) |
| `tests/` | testes automatizados |
