# Fase 2 — Options e comprimento «Automática»

## O que mudou
- Options em grupos (Progresso, Produção, Planta, Jogo, Receitas alternativas), com deslocamento.
- «Distribuição» está em Produção; a ajuda diz que muda a rede.
- Largura e comprimento numa linha. Comprimento 0 = «Automática»; default 12; 1 a 3 não existem.
- Automática: larguras fixas; ganha o andar mais comprido com lados mais parecidos, depois menor área e menor largura. Largura e máximo de andares têm prioridade. Acima de 600 ligações testa 3 larguras.
- Um projeto sem comprimento guardado nunca herda «Automática» das Predefinições.
- A roda do rato só altera um campo das Options se ele tiver o foco.
- Diálogo Predefinições: 480×760, ou menor se o ecrã não chegar.

## Ficheiros
- app/settings.py, app/defaults.py, app/projects.py
- app/layout/fit.py, app/layout/plant.py
- app/ui/options_tab.py, app/ui/widgets.py, app/ui/option_help.py, app/ui/defaults_dialog.py, app/ui/theme.py
- app/locales/ui.py, app/locales/help.py
- tests/test_floor_size.py (novo), tests/test_options.py
- AGENTS.md, docs/planeamento/melhorias_ui.md, docs/ROADMAP.md
- _capturas/ (20 imagens)

## Como testar
1. Descompactar por cima do projeto (Fase 1 já aplicada).
2. python -m pytest tests -q
3. Abrir um projeto antigo: a Planta fica igual.
4. Pôr o comprimento em «Automática» e Calcular.

## Limitações e notas
- Em fábricas pequenas, a Automática pode dar vários andares minúsculos (Iron Plate 40/min: 4 andares de cerca de 4×4, em vez de 1). Segue a regra aprovada; ver proposta em melhorias_ui.md. Contorno: Máximo de andares = 1.
- Automática é mais lenta: Modular Frame Heavy 0,8 s contra 0,2 s (medido em Linux).
- validation.py não mudou: 1 a 3 passam a 4 ao carregar, sem erro.
- Capturas em ecrã offscreen (Linux), sem escala do Windows. Nas capturas 1280×680 das Predefinições a altura reserva a barra de tarefas.
- No tema escuro, a caixa desmarcada quase não se vê (já era assim); fica para a Fase 4.
