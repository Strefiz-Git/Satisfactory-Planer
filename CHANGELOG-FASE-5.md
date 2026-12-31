# Fase 5 — Codex (índice do jogo)

Janela não modal com o índice de 491 entradas (1072 itens e 540 edifícios agrupados), ligada ao resto da app.

## O que mudou
- `Ctrl+K` abre o Codex; `Esc` fecha. Três painéis: categorias / lista virtualizada / detalhe, com pesquisa, «Só desbloqueadas», voltar/avançar (`Alt+←` / `Alt+→`) e F1.
- Categorias por `native_class`, sem «Outros»: Peças 175 (inclui 2 `Virtual` e as 16 munições/projectéis), Equipamento 22, Edifícios 286 visíveis (292 no índice, incluindo 6 antigos escondidos; grupos com seletor de variante) e Veículos 8; listas A–Z sem distinção de maiúsculas.
- Receitas expansíveis (closed: ícones com quantidade; open: entradas/saídas, /min, tempo de ciclo, energia e desbloqueio), «Usado em» e «Usado para construir (n)». Hover do ingrediente mostra nome, descrição e receita principal; clique abre a entrada.
- Bloqueio segundo `core.recipes.unlocked` com as Options do modo Produtos: bloqueado só se todas as receitas relevantes estiverem bloqueadas; sem informação é neutro e visível com «Só desbloqueadas». Receitas bloqueadas legíveis, esbatidas e com cadeado desenhado.
- «Adicionar aos Outputs» só para os 127 itens producíveis (`producible_items()`); não duplica e foca a taxa. A partir do modo Energia muda para Produtos sem apagar nada. Geradores não entram em «Usado em» de combustíveis.
- «Abrir no Codex» em Outputs, Inputs e Resumo (botão, menu de contexto e `Shift+F10`), e no Grafo e na Planta (menu de contexto e `Shift+F10` sobre a cadeia ou cartão em destaque).
- Ícones e detalhe só da entrada aberta (lazy); `QListView` com modelo virtualizado. Textos novos em PT/EN/ES. Alvos ≥24 px e nomes acessíveis; campos em falta escondidos.
- `data_loader` expõe `raw_recipes` sem alterar `self.recipes` nem `build_recipes`. Troca de dados e de tema atualizam o Codex.

## Ficheiros
- Novos: `app/codex.py`, `app/ui/codex_view.py`, `app/ui/codex_detail.py`, `app/ui/codex_link.py`, `tests/test_codex.py`, `_capturas/codex_*.png`
- Alterados: `app/data_loader.py`, `app/locales/ui.py`, `app/ui/` (`main_window.py`, `access.py`, `shortcuts_dialog.py`, `outputs_tab.py`, `inputs_tab.py`, `summary_view.py`, `hover.py`, `canvas.py`, `graph_view.py`, `plant_view.py`, `data_actions.py`, `theme_actions.py`, `theme.py`)
- Handoff e referência: `docs/planeamento/fase5_ref/`

## Como testar
1. Aplicar por cima do projeto (com as Fases 0–4); não toca em `data/` nem `images/`.
2. `python -m pytest tests -q` (offscreen): 311 passed; falha conhecida do HEAD em `test_access.py::test_texto_maior_cabe_a_1280[1.25|1.5]`.
3. `Ctrl+K`, pesquisar, abrir uma peça, expandir uma receita, passar o rato por um ingrediente, clicar num ingrediente, «Adicionar aos Outputs», `Alt+←`/`Alt+→`, `Esc`.
4. Testar 1280×680 e 1400×900, temas claro/escuro/personalizado e texto 100/125/150%.

## Limitações
- As 37 receitas de construção sem edifício mapeado ficam de fora de «Usado para construir»; os 34 manuais sem `produced_in` não mostram /min.
- O Codex usa as Options do modo Produtos mesmo quando aberto a partir de Energia; a pesquisa é por nome (não por classe nem descrição).
- Capturas geradas em offscreen com os ícones disponíveis em `tests/imagens/`; `images/` não foi alterado.

## Correção de ícones e descrições (follow-up)
- Causas: 7 ícones não tinham sido extraídos do jogo (`Desc_HardDrive_C`, `Desc_ResourceSinkCoupon_C`, `Build_XmassLightsLine_C`, `Build_PillarTop_C`, `Build_Wall_Conveyor_8x4_04_Steel_C`, `Build_WalkwayTrun_C`, `Build_CatwalkCorner_C`); 3 PNGs eram texturas brancas de 8×8/64×64 (`Build_Wall_Conveyor_8x4_04_C`, `Build_TrainStation_C`, `Build_TruckStation_C`); e 23 entradas tinham o ícone certo em `images/` sob outro nome de classe (`Desc_WalkwayTurn_C`, `Desc_CatwalkTurn_C`, `Desc_Wall_*_8x*_*Tris_C`, `Desc_QuarterPipeMiddle_Ficsit_4x*_C`, `Foundation_ConcretePolished_8x*_C`).
- `app/data_loader.py::image_path` passa a tentar também o nome sem prefixo e os aliases de `Desc_*` com o mesmo `icon_texture`; todas as 491 entradas e variantes resolvem agora para um PNG real (sem iniciais nem imagens em branco).
- Adicionados/substituídos em `images/` apenas os ícones das entradas assinaladas, obtidos da wiki oficial (`satisfactory.wiki.gg`, `robots.txt` permite `/images/`; ícones do jogo, não gerados): `Desc_HardDrive_C.png`, `Desc_ResourceSinkCoupon_C.png`, `Build_XmassLightsLine_C.png`, `Build_PillarTop_C.png` (+ `Desc_PillarTop_C.png`), `Build_Wall_Conveyor_8x4_04_C.png` (+ `Desc_`), `Build_Wall_Conveyor_8x4_04_Steel_C.png` (+ `Desc_`), `Build_TrainStation_C.png` (+ `Desc_`), `Build_TruckStation_C.png` (+ `Desc_`). «Walkway Corner» resolveu por mapeamento para o `Desc_WalkwayTurn_C.png` já existente. `data/` intacto.
- `app/codex.py::description` + `app/locales/ui.py` corrigem em PT/EN/ES as descrições de Hard Drive, AWESOME Coupon (não são «Virtual currency / research item (nao e um item fisico)»; ambos são itens físicos) e Pillar Top (o Docs.json só traz o próprio nome), usadas no detalhe e no tooltip.
- `tests/test_codex.py`: +2 testes (todas as entradas com ícone real; descrições corrigidas e traduzidas). `python -m pytest tests -q`: 313 passed, mesmas 2 falhas pré-existentes do HEAD em `test_access.py::test_texto_maior_cabe_a_1280[1.25|1.5]` (confirmadas num worktree limpo de `HEAD`).
- Limitação: `python scripts/validate_data.py` reporta `images_missing.json diverge (30 vs 25)` porque `data/` não foi alterado; os 5 nomes acrescentados em `images/` continuam listados no `data/images_missing.json` gerado.

## Categorias, nome e ícones segundo o jogo
- As 16 entradas `FGAmmoType*` passaram de Equipamento > «Munições» para Peças (`app/codex.py`), deixando de existir a secção/cabeçalho «Munições» (`app/ui/codex_view.py`, `app/locales/ui.py`). Totais: Peças 175, Equipamento 22 (197 itens), Edifícios 286, Veículos 8.
- Ordem alfabética por `name.casefold()` (com `key` como desempate) nas listas de Peças e Equipamento, com os itens movidos intercalados.
- `Desc_ResourceSinkCoupon_C` passa a mostrar «FICSIT Coupon» (`_NAMES` + `GameData.item_name`, usado no Codex, detalhes e tooltips); `data.items` mantém «AWESOME Coupon» e todas as chaves, receitas, pesquisas e links são inalterados.
- `images/Desc_SpikedRebar_C.png` (Iron Rebar) substituído pelo ícone oficial da wiki (`Iron_Rebar.png`): caixa laranja com varões, confirmado como `Desc_SpikedRebar_C`. `Desc_ResourceSinkCoupon_C.png` e `Desc_HardDrive_C.png` são os ícones oficiais laranjas já presentes (bilhete e disco rígido).
- `python -m pytest tests -q`: 315 passed, mesmas 2 falhas pré-existentes do HEAD em `test_access.py::test_texto_maior_cabe_a_1280[1.25|1.5]`.

## Edifícios iguais ao jogo
- Adicionados ao Codex os 6 edifícios ausentes de `data/buildings`: `Hypertube Entrance`, `Explorer Vehicle Path`, `Factory Cart Vehicle Path`, `Tractor Vehicle Path`, `Truck Vehicle Path`, `Universal Vehicle Path` (`_EXTRA_BUILDINGS` em `app/codex.py`, nomes em `data_loader._NAMES`). Nomes e descrições vêm do `Docs/en-US.json` do jogo; custo e desbloqueio vêm das receitas reais em `data/recipes`; os ícones 512×512 já existiam em `images/` com o `icon_texture` do jogo (nenhum PNG novo foi preciso). Cada um tem uma única variante nos dados.
- Os 6 edifícios antigos/legacy (`Old Jump Pad`, `Old Tilted Jump Pad`, `Perpendicular Wall Conveyor` com 2 variantes, `Pillar Top`, `Stairs Left`, `Stairs Right`) ficam fora da lista e da pesquisa (`CodexIndex.hidden`, `_HIDDEN_BUILDINGS`), mas mantidos em `data/`, `entries` e `entry_of` para não partir referências/blueprints.
- Totais visíveis: Edifícios 286, Veículos 8; nenhum cálculo do planeador foi alterado.
