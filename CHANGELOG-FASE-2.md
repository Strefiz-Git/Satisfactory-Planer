# Fase 2 — Options e comprimento «Automática»

## O que mudou
- Options em grupos (Progresso, Produção, Planta, Jogo, Receitas alternativas), com deslocamento.
- «Distribuição» está em Produção; a ajuda diz que muda a rede.
- Largura e comprimento numa linha. Comprimento 0 = «Automática»; default 12; 1 a 3 não existem.
- Automática: larguras fixas; primeiro os limites de largura e andares; depois prefere proporção até 1,5, menos andares, menor área, menor proporção e menor largura. Acima de 600 ligações testa 3 larguras.
- Modo Energia: sem controlos novos; a Planta segue as Predefinições, incluindo «Automática» (testado).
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
- _capturas/ (32 imagens: Options, Predefinições, Planta e Energia)

## Como testar
1. Descompactar por cima do projeto (Fase 1 já aplicada).
2. python -m pytest tests -q
3. Abrir um projeto antigo: a Planta fica igual.
4. Pôr o comprimento em «Automática» e Calcular.

## Limitações e notas
- Quando o andar único é muito alongado, a regra pode preferir dois: 8 Biomass Burners dão 8×2 e 8×7 (com o comprimento 12: um andar de 13×4).
- A proporção é medida no andar mais comprido; o último andar pode ser mais curto.
- Um esquema de Energia já calculado só reflete novas Predefinições depois de Calcular de novo.
- Automática é mais lenta: Modular Frame Heavy cerca de 0,8 s contra 0,2 s (medido em Linux).
- validation.py não mudou: 1 a 3 passam a 4 ao carregar, sem erro.
- Capturas em ecrã offscreen (Linux), sem escala do Windows. Nas capturas 1280×680 das Predefinições a altura reserva a barra de tarefas.
- No tema escuro, a caixa desmarcada quase não se vê (já era assim); fica para a Fase 4.
