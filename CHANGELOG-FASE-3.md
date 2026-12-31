# Fase 3 — Ajuda «i»

## O que mudou
- O botão «i» abre um painel não modal junto ao botão, em vez da janela modal.
- Abre com clique, Espaço ou Enter. Fecha com Esc, «×», novo clique no «i», clique ou roda fora, ou Tab para fora.
- Ao fechar, o foco volta ao «i»; se clicaste noutro campo, fica nesse campo.
- Teclado dentro do painel: setas deslocam o texto, Tab vai ao «×», Tab seguinte sai.
- No diálogo «Predefinições», Esc fecha primeiro o painel e Enter no painel não carrega em «Guardar».
- Cada painel tem: título, o que faz, quando usar, valor por omissão, exemplo e, nas escolhas, comparação lado a lado.
- As comparações de belts, pipes, pureza, miners, geradores, combustíveis e géiseres usam os valores do código.
- «i» novos: Outputs (modo inverso, produto, quantidade), Inputs (recurso, pureza, miner, clock) e os 9 campos de Energia.
- Em Outputs e Inputs os «i» ficam numa linha por cima dos cartões, para não se repetirem em cada produto ou node.
- «Clock» passa a ter tradução («Clock speed», «Velocidad de reloj») no modo Energia.

## Sobre a tentativa anterior
O zip recebido não trazia nenhuma alteração dela: era o estado da Fase 2. A implementação foi feita a partir daí.

## Ficheiros
- app/ui/option_help.py, app/ui/options_tab.py, app/ui/outputs_tab.py, app/ui/inputs_tab.py, app/ui/energy_panel.py, app/ui/theme.py
- app/locales/help.py, app/locales/ui.py, app/i18n.py
- tests/test_help_panel.py (novo), tests/test_options.py, tests/test_i18n.py
- README.md, AGENTS.md, docs/ROADMAP.md, docs/planeamento/melhorias_ui.md
- _capturas/

## Como testar
1. Descompactar por cima do projeto (com a Fase 2 aplicada).
2. python -m pytest tests -q
3. Na app: Options, «Distribuição», carregar no «i»; fechar com Esc.
4. Só com o teclado: Tab até um «i», Enter, Tab, Tab.
5. Em «Predefinições»: abrir um «i», carregar em Esc duas vezes.

## Limitações e notas
- Testado em Linux com ecrã offscreen; falta confirmar no Windows (foco, escala 125%/150%, leitor de ecrã).
- Mudar o tamanho da janela ou rodar a roda fora do painel fecha-o.
- Os textos sobre o comportamento do jogo (por exemplo, o manifold demorar a estabilizar) vêm da ajuda anterior e não foram verificados no jogo.
- No tema escuro, a caixa desmarcada quase não se vê (já era assim); fica para a Fase 4.
