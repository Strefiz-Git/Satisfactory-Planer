# Planeador de fábricas de Satisfactory

Planos que se constroem peça por peça: máquinas, splitters, mergers e belts reais.

## Correr

    pip install -r app/requirements.txt
    python -m app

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

## Testes

    python -m pytest tests

Os testes usam `tests/fixtures/` e, se existir, também `data/`.
Para recriar as fixtures: `python tests/fixtures/make_fixtures.py`.

## Criar o .exe (no Windows)

    python app/build.py

O resultado fica em `dist/SatisfactoryPlaner/`, com `data/`, `images/`, `scripts/`,
`config.json` e `projects/` ao lado do executável. Os ícones não vão dentro do .exe.
Para partilhar, envia a pasta inteira (e tem em conta que os ícones são da Coffee Stain).

## Utilização

1. Outputs: escolhe os produtos e o /min. No modo inverso os valores são proporções.
2. Inputs: acrescenta os nodes (recurso, pureza, miner, clock). Sem nodes, o plano
   usa entradas genéricas.
3. Options: tier, belts, pipes, shards, somersloops, otimização, manifold ou balancer,
   receitas alternativas e importação do en-US.json.
4. Calcular: vê o Resumo, o Grafo, a Planta e a Checklist.

Na vista gráfica, a roda do rato faz zoom e arrastar move. O PNG exportado é o da
planta se estiveres nesse separador; caso contrário é o do grafo.

## Como funciona

| Pasta ou módulo | Responsabilidade |
|---|---|
| `data_loader.py` | único acesso a `data/` e `images/` |
| `core/` | programação linear exata, máquinas, clocks e energia |
| `network/` | manifold e balancer exato com loopback |
| `simulator.py` | verificação independente do fluxo |
| `layout/` | grafo em camadas e planta em foundations |
| `ui/` | interface PySide6 |

## Limites conhecidos

Ver `../docs/BUGS.md` (`BUGS.en.md` em inglês, `BUGS.es.md` em espanhol).

## Licença de terceiros

Não foi copiado código de outros projetos. A ideia do loopback e da matriz vem da
pesquisa em `docs/planeamento/pesquisa.md`.
