# Fase 5 Codex ? handoff curto (para continuar)

## Estado
- Repo: Satisfactory-Planer (Satisfactory 1.2.6, PySide6/Qt). Sem commit/push. N?o tocar `data/` nem `images/`.
- Tentativa anterior (sandbox) criou os 4 ficheiros do Codex + patches, mas ficou sem tokens. C?digo de refer?ncia est? nesta pasta: `codex.py`, `codex_link.py`, `codex_detail.py`, `codex_view.py` (copiar para `app/` e `app/ui/`).
- Falhas dessa tentativa (3): `AttributeError: 'OptionsTab' object has no attribute 'tier'` em `MainWindow.open_codex` ao ligar sinais. Causa: usou `self.options.tier/mam/alternates...` errado.

## Corre??o obrigat?ria (bug que bloqueou)
Em `main_window.open_codex`, ligar sinais assim:
```py
for signal in (self.options.widgets["tier"].valueChanged,
               self.options.widgets["mam"].toggled,
               self.options.alternates.itemChanged):
    signal.connect(self.codex.options_changed)
```
(`OptionsTab` guarda widgets em `self.widgets[...]`; a lista ? `self.alternates`.)

## Spec aprovada (n?o redesenhar)
- Janela Codex N?O modal. 3 pain?is: categorias / lista / detalhe. Pesquisa. Voltar/avan?ar. Receitas expans?veis. Hover ingrediente = nome+descri??o+receita principal. Clique abre item. Esc fecha. Ctrl+K abre. F1 lista.
- Categorias por `native_class` (sem "Outros"): Pe?as (restantes n?o-edif?cio, inclui 2 Virtual)=159; Equipamento=`FGEquipmentDescriptor`+`FGConsumableDescriptor`+`FGAmmoType*` (sec??o ?Muni??es?)=38; Ve?culos=`FGVehicleDescriptor`=8; Edif?cios=`data/buildings` agrupados por `name` + seletor variante=286. Total 491.
- Bloqueio: `app.core.recipes.unlocked(data, recipe, options)` com Options do modo Produtos. Bloqueado s? se TODAS as receitas relevantes bloqueadas. Sem info = neutro (n?o bloqueado) e VIS?VEL com ?s? desbloqueadas?. Receitas bloqueadas leg?veis, esbatidas, cadeado.
- ?Adicionar aos Outputs? s? produc?veis (`data.producible_items()`); se j? existe foca taxa. A partir de Energia muda para Produtos sem apagar nada.
- Codex usa Options do modo Produtos. Geradores N?O entram em ?Usado em? de combust?veis (n?o cruzar energy_data.json).
- `data_loader`: expor `raw_recipes` para o Codex, mas N?O mudar `self.recipes`/`build_recipes`.
- Performance: >1000 itens; `QListView`+modelo virtualizado, ?cones lazy, detalhe lazy. Alvos >=24px, nomes acess?veis, campos em falta escondidos.
- Textos novos PT/EN/ES. Testar 1280?680 e 1400?900, temas claro/escuro/personalizado.

## Integra??o (pontos m?nimos)
- `app/data_loader.py`: guardar `self.raw_recipes = self._collection("recipes")` e iterar sobre ele.
- `app/ui/main_window.py`: importar `CodexWindow`, `QApplication`, `Target`; `self.codex=None`; `self.config_tabs=tabs`; m?todos `open_codex(key=None, origin=None)` e `add_to_outputs(item)` (ignora se n?o produc?vel/UI bloqueada; troca para Produtos; n?o duplica; foca taxa; limpa `codex.origin`); fechar codex no `closeEvent`; ligar sinais options com o fix acima.
- `app/ui/access.py`: `Ctrl+K` -> `open_codex()`.
- `app/ui/shortcuts_dialog.py`: adicionar Ctrl+K, Alt+?/Alt+?, Shift+F10.
- `app/ui/outputs_tab.py` / `inputs_tab.py`: bot?o Codex + `link(...)` nos cart?es.
- `app/ui/summary_view.py`: labels de item focus?veis + `link()` (import limpo, sem duplicar).
- `app/ui/hover.py`: `self.codex={}` no reset; `move()` usa `at()`; `at()` retorna hit. ?ncora neste repo tem mojibake no coment?rio (`ret?ngulo`) ? usar match est?vel.
- `app/ui/canvas.py`: `codex_key()`, `contextMenuEvent`, Shift+F10 no keyPressEvent.
- `app/ui/graph_view.py` / `plant_view.py`: preencher `hover.codex` para links/cards.
- `app/ui/data_actions.py`: `if self.codex: self.codex.data = data` ap?s set_data.
- `app/ui/theme_actions.py`: refresh codex em `_redraw_all`.
- `app/ui/theme.py`: seletores `QListWidget` -> `QListView` (seguro, heran?a) + estilos `codexLink`/`codexDetail`/`codexSection`/`codexRecipe`/`locked`.
- `app/locales/ui.py`: chaves PT/EN/ES (Abrir no Codex, Adicionar aos Outputs, Voltar/Avan?ar, Procurar?, S? desbloqueadas, Categorias, Entradas do Codex, Detalhe, Pe?as/Equipamento/Edif?cios/Ve?culos, Muni??es, {name} ({count}), Escolhe uma entrada da lista., Bloqueado, Receitas, Usado em, Usado para construir ({n}), Variante, Energia/Tamanho/Custo de constru??o/Desbloqueio, atalhos). Manter forma do ficheiro.

## Factos dados (n?o re-sondar)
- items=1072 recipes=872 (291 produced_in, 581 build) alternates=107 buildings=540 schematics=574.
- Manuais sem produced_in: 26 BP_WorkshopComponent_C + 8 BP_BuildGun_C (dura??o; sem /min).
- 547 build recipes; 510 mapeiam a building; 37 sem mapeamento (ignorar).
- unlocked(): sem unlocked_by e n?o alt=True; alt=options.alternates; EST_Tutorial=True; EST_Milestone=tier<=options.tier; outros (incl. EST_Custom/MAM)=options.mam.
- Neutro sem info => vis?vel com ?s? desbloqueadas?.

## Testes/capturas/entrega
- N?O refazer baseline completo. Dirigidos por bloco; no fim 1 corrida completa `pytest -q` (2? s? se corrigir regress?o tua). Offscreen: `$env:QT_QPA_PLATFORM='offscreen'` (Windows) / `QT_QPA_PLATFORM=offscreen` (Linux).
- Baseline conhecido (n?o regress?o): `tests/test_access.py::test_texto_maior_cabe_a_1280[1.25|1.5]` falha no HEAD.
- `validate_data.py`/`build.py` s? se relevante; sem `images/` validate_data d? erro esperado de images_missing ? n?o mexer em data.
- Entregar `.zip` (caminhos `/`) com c?digo+`CHANGELOG-FASE-5.md`+`_capturas/` (3-5 imagens 1280?680; claro/escuro). Sem commit/push.
