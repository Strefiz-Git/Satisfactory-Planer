# Fase 4 — Acessibilidade

A auditoria está em docs/planeamento/melhorias_ui.md (A1 a A11).

## O que mudou
- Atalhos: Ctrl+N/O/S (só modo Produtos), Ctrl+Enter (modo ativo), F1 (lista). Há também o botão «Atalhos».
- Grafo e Planta: + e - fazem zoom, 0 ajusta, setas deslocam.
- Barra alcançável com Tab; Enter carrega nos botões. Passa a duas linhas quando não cabe (já acontece a 1280).
- Remover um cartão ou mudar o recurso de um node já não perde o foco. Na escolha de itens, Enter e seta para baixo funcionam na pesquisa.
- Foco visível em todos os controlos; nomes acessíveis nos que não tinham.
- Contraste: cores de foco, erro, aviso, texto secundário e contorno dos campos ajustadas só quando ficavam abaixo do mínimo.
- Campo inválido: sinal de aviso além do contorno. Planta: ícone do material nos belts e «Entrada», «Armazém», «Excedente» nas peças.
- «i», caixas de seleção e botões com pelo menos 24 px.
- Texto 100/125/150%, guardado em config.json e somado à escala do Windows. A janela já não abre maior que o ecrã.

## Ficheiros
- app/ui/: access.py e shortcuts_dialog.py (novos), main_window.py, theme.py, theme_actions.py, theme_editor.py, widgets.py, option_help.py, outputs_tab.py, inputs_tab.py, options_tab.py, energy_panel.py, energy_results.py, summary_view.py, canvas.py, graph_view.py, plant_view.py, checklist_view.py, item_picker.py, defaults_dialog.py
- app/: appearance.py, main.py, build.py, locales/ui.py, resources/check-dark.png, resources/check-light.png
- tests/: test_access.py (novo), test_validation.py
- README.md, AGENTS.md, docs/planeamento/melhorias_ui.md, _capturas/

## Como testar
1. Descompactar por cima do projeto (com a Fase 3 aplicada).
2. python -m pytest tests -q
3. Sem rato: Tab pela barra, Ctrl+Enter, F1.
4. Escolher texto 150% e percorrer Options e Energia.

## Limitações
- Ctrl+K fica para o Codex (Fase 5).
- Testado em Linux offscreen. Falta: Windows a 125%/150%, leitor de ecrã e gerar o executável (build.py passou a incluir check-*.png).
- O texto dentro do Grafo/Planta acompanha o tamanho até caber; em planos grandes usa o zoom.
- As setas das caixas numéricas têm menos de 24 px; o destaque da cadeia é só com o rato.
