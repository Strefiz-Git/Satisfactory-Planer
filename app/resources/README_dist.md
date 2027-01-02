# Planeador de fábricas de Satisfactory

## Abrir

Faz duplo clique em `SatisfactoryPlaner.exe`. Não precisas de instalar Python.

Mantém tudo junto, na mesma pasta: `SatisfactoryPlaner.exe`, `_internal/`, `data/`,
`images/`, `scripts/` e `config.json`. Os teus projetos ficam em `projects/` e os temas
que criares em `themes/`. A língua (PT-PT, EN-US ou Español) escolhe-se na barra
de cima e aplica-se ao reabrir.

## Usar

1. **Outputs**: escolhe os produtos e a taxa por minuto. No modo inverso, os valores são
   proporções e a app produz o máximo com os nodes que indicares.
2. **Inputs**: acrescenta nodes (recurso, pureza, miner, clock). Sem nodes, o plano usa
   entradas genéricas.
3. **Options**: tier, belt e pipe máximos, power shards, somersloops, otimização,
   manifold ou balancer e receitas alternativas. O botão «i» explica cada campo.
4. **Calcular**: a barra de estado mostra a fase em curso. «Cancelar» interrompe.
   - **Resumo**: máquinas, energia, recursos e avisos.
   - **Grafo**: vista Realista ou Simples, para a direita ou para baixo. A roda do rato
     faz zoom, arrastar move e passar o rato destaca a cadeia de um material. Um grafo grande
     abre no início da cadeia; a tecla 0 mostra tudo.
   - **Planta**: um andar de cada vez, sobre a grelha de foundations. «Filtrar» esconde belts e pipes, todos ou por material.
   - **Checklist**: passos de construção por andar e por grupo, com progresso.
     Podes marcar um grupo inteiro (e anular), pesquisar, esconder os concluídos, ver um passo
     na Planta (Enter) e consultar os materiais.

Na barra de cima: **Novo**, **Abrir**, **Guardar**, **Exportar** (**Imagem PNG**: a planta,
se estiveres nesse separador, senão o grafo; ou **Texto**) e **Definições** (tema, língua,
tamanho do texto e predefinições).

## Se saiu uma versão nova do jogo

1. Em **Options → Importar en-US.json do jogo**, escolhe
   `CommunityResources/Docs/en-US.json` da tua instalação. Não é preciso reiniciar.
2. Se faltar um ícone (aparecem as iniciais), segue a secção **Ícones (FModel)**, abaixo.
3. Com Python instalado, confirma os dados com `python scripts/validate_data.py`.

## Ícones (FModel)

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

## Limites e licenças

Os limites conhecidos estão em `BUGS.md`. O código é MIT (`LICENSE`). Os ícones do jogo
pertencem à Coffee Stain Studios e destinam-se a uso pessoal.
