# Melhorias UI (plano por fases)

> Estado: **Fase 2 entregue** (31/12/2026), aguarda aprovação. Passo 0 e Fase 1 aprovados.
> Regras: seguir [AGENTS.md](../../AGENTS.md). Uma fase de cada vez, só com aprovação. Sem commit nem push: cada fase é entregue num `.zip` (ficheiros novos/alterados, `CHANGELOG-FASE-X.md` e capturas em `_capturas/` quando houver mudanças visuais). Testes a passar. Tudo novo em PT/EN/ES. Não alterar `data/` nem `images/`. Não inventar dados. Testar a 1280×680 e 1400×900, temas claro/escuro/personalizado.

## Contexto confirmado (código atual)

- Options: `app/ui/options_tab.py` — um `QFormLayout` plano (sem grupos). Campos atuais: `tier`, `shards`, `sloops`, `max_depth` ("Profundidade por andar (foundations)"), `max_floors`, `max_width` (`0` = "Automática"), `belt`, `pipe`, `optimise`, `layout` ("Distribuição"), `cost_multiplier`, `energy_multiplier`, checkboxes `mam`, `smart_splitter`, `no_overclock`, `integer_outputs`, lista de alternativas + import.
- "Distribuição" (`layout`: manifold/balancer) está no form principal, depois de "Otimizar por" (`app/ui/options_tab.py`).
- Planta/tamanho: `app/layout/fit.py` e `app/layout/plant.py` usam `max_depth` (limite de comprimento/profundidade por andar, foundations), `max_width` (0 = automática) e `max_floors` (0 = sem limite). Não existe modo "comprimento automático/quadrado".
- Validação/carregamento: `app/projects.py` funde defaults + opções do projeto (`schema_version==1`); `app/validation.py` valida só rate/clock/multiplicadores/pureza/miner — **não valida** `max_depth/max_width/max_floors`. `app/settings.py` define defaults (`max_depth=12`, `max_floors=0`, `max_width=0`).
- Ajuda "i": `app/ui/option_help.py` + `app/locales/help.py` (PT/EN/ES); modal `QMessageBox.information`. Usado em Options (`options_tab.py`); **não usado** em `energy_panel.py`, `outputs_tab.py`, `inputs_tab.py`.
- Idiomas: `app/i18n.py` + `app/locales/messages.py|ui.py|help.py` (PT fonte, EN/ES).
- Build dist: `app/build.py` copia `docs/BUGS.md` para `dist/BUGS.md` (só PT) e READMEs dist; não copia outros docs.
- BUGS: `docs/BUGS.md` existe só em PT.
- Codex: não existe código/view de Codex em `app/ui`/`app/` (confirmado por pesquisa).
- Acessibilidade/atalhos: sem `QShortcut`/acessibilidade explícita no main window; há foco/hover no tema (`app/ui/theme.py`) e tooltips/validação (`widgets.py`).

Confirmado a 31/12/2026:
- `python -m pytest tests -q`: 247 passed (Python 3.12.3, ecrã offscreen; o projeto usa 3.13).
- Codificação: os `.md` e `.py` lidos como UTF-8 não têm mojibake. Não se altera nada.
- `app/ui/defaults_dialog.py` («Predefinições») reutiliza `OptionsTab`: as mudanças das Fases 2 e 3 aparecem também aí. O diálogo abre a 480×760, mais alto do que a janela de teste de 680.
- O modo Energia usa as predefinições globais (`defaults.load()`) na Planta, por isso `max_depth` também o afeta.
- Os `README_dist.en.md` e `README_dist.es.md` apontam para `BUGS.md` (PT).

## Decisões (obrigatórias)
- Dist: `BUGS.md` (PT), `BUGS.en.md` e `BUGS.es.md`, como os README.
- «Distribuição» fica em **Produção**, porque muda a rede; a ajuda diz isso.
- «Comprimento» é o atual `max_depth`; `0` passa a ser «Automática». Default 12; projetos antigos abrem igual; resultado determinístico.
- Ajuda: painel não modal, abre por clique ou teclado, fecha com Esc ou clique fora, devolve o foco ao «i».
- Texto: controlo na app (100/125/150%), além de respeitar a escala do Windows.
- Atalhos: Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Enter (Calcular), Ctrl+K (pesquisar no Codex), F1 (lista de atalhos).
- «Adicionar aos Outputs» atua no modo Produtos; a partir do modo Energia muda para Produtos sem apagar nada.

Confirmado na aprovação do plano:
- Projetos antigos abrem igual; `0` só é gravado quando escolhido explicitamente. Abrir um projeto novo numa versão antiga é um risco aceite.
- A Fase 2 inclui o ajuste de altura do diálogo «Predefinições».
- Fase 5: não inventar categorias; o esboço propõe «Outros/sem categoria» com base nos dados.

## Fase 1 — BUGS em 3 línguas
- [x] Criar `docs/BUGS.en.md` e `docs/BUGS.es.md` (tradução fiel do conteúdo atual; sem inventar).
- [x] Copiar os 3 BUGS para a dist no `app/build.py` (`BUGS.md`, `BUGS.en.md`, `BUGS.es.md`).
- [x] Apontar `README_dist.en.md`/`.es.md` para o BUGS da respetiva língua.
- [x] Registar no `AGENTS.md` que `docs/BUGS*.md` (PT/EN/ES) se atualizam juntos.
- [x] Atualizar `README.md`/docs se necessário para apontar para as versões.
- [x] Testes: `python -m pytest tests -q`; confirmar build copy por inspeção do código.

**Ficheiros afetados (previstos):** `docs/BUGS.md` (fonte PT, manter), `docs/BUGS.en.md`, `docs/BUGS.es.md`, `app/build.py`, `app/resources/README_dist.en.md`, `app/resources/README_dist.es.md`, `AGENTS.md`, `README.md`.
**Riscos:** divergência futura entre línguas.

## Fase 2 — Separador Options
- [x] Reorganizar Options em grupos com título: Progresso (Tier, Belt, Pipe, MAM, Smart Splitter), Produção (Otimizar por, Distribuição, Outputs inteiros, Shards, Somersloops, Sem overclock), Planta (tamanho por andar, Máximo de andares), Jogo (multiplicadores) e Receitas alternativas.
- [x] A ajuda de «Distribuição» diz que muda a rede.
- [x] Largura e comprimento numa só linha: "Tamanho máx. por andar (largura × comprimento)".
- [x] Comprimento (`max_depth`) aceita `0` = «Automática»; default 12. Os valores 1 a 3 não são permitidos (mínimo manual continua 4). Rever `fit.py`, `plant.py`, `settings.py`, `validation.py`, `projects.py`.
- [x] Regra aprovada para «Automática» (determinística): experimentar uma lista fixa de larguras e escolher o andar com os lados mais próximos (empate: menor área, depois menor largura). `max_floors` e `max_width` continuam a ter prioridade. Em redes com mais de 600 ligações há menos candidatos, por isso o quadrado é mais aproximado.
- [x] «Predefinições»: confirmar os grupos no diálogo e ajustar a altura para caber em 680.
- [x] Manter textos novos em PT/EN/ES (`locales/ui.py`/`messages.py` conforme padrão).
- [x] Testes manuais 1280×680 e 1400×900 (claro/escuro/personalizado).
- [ ] **Por decidir:** em fábricas pequenas, «lados mais parecidos» pode preferir vários andares minúsculos (Iron Plate 40/min: 4 andares em vez de 1). Proposta: tratar proporções até 1,5 como equivalentes e preferir menos andares.

**Ficheiros afetados (previstos):** `app/ui/options_tab.py`, `app/ui/widgets.py` (se precisar helper de grupo), `app/layout/fit.py`, `app/layout/plant.py`, `app/settings.py` (defaults/semântica), `app/projects.py`/`app/validation.py` (compat/validação), `app/locales/ui.py` (+ help se labels mudarem), testes de layout/plant (`tests/test_layout_*.py`, `tests/test_fit.py`/existentes).
**Riscos:** um projeto aberto numa versão anterior da app não entende `max_depth=0`; mudar semântica de `max_depth` pode quebrar projetos/plantas existentes; "Automática" no comprimento exige definir comportamento determinístico (quadrado aproximado) sem alterar rede/checklist; performance em redes grandes (fit já limita candidatos).
## Fase 3 — Informação (botões "i")
- [ ] Trocar modal (`QMessageBox`) por painel não modal junto ao botão; abre por clique ou teclado, fecha com Esc ou clique fora e devolve o foco ao «i».
- [ ] No diálogo «Predefinições», Esc fecha primeiro o painel e só depois o diálogo.
- [ ] Estrutura do painel: título, o que faz, quando usar, valor por omissão e exemplo curto. Nas escolhas (ex.: Manifold/Balancer), comparação lado a lado.
- [ ] Acrescentar "i" a todos os campos do modo Energia e aos separadores Outputs e Inputs.
- [ ] Conteúdo novo em PT/EN/ES (`locales/help.py` ou estrutura nova).

**Ficheiros afetados (previstos):** `app/ui/option_help.py`, `app/ui/widgets.py`/novo widget de popover, `app/ui/options_tab.py`, `app/ui/energy_panel.py`, `app/ui/outputs_tab.py`, `app/ui/inputs_tab.py`, `app/ui/theme.py` (estilo foco/painel), `app/locales/help.py`, `app/locales/ui.py` (títulos/labels novos).
**Riscos:** acessibilidade/foco do popover; fechar ao clicar fora sem interferir com interações; conteúdo pode ficar longo demais.

## Fase 4 — Acessibilidade
- [ ] Auditoria primeiro: listar o que falta (teclado, foco, atalhos, nomes acessíveis, tamanho texto, contraste, cor, alvos de clique, janelas pequenas/escala 125%/150%).
- [ ] Implementar correções priorizadas; atalhos Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Enter, F1 (Ctrl+K fica ativo com o Codex, na Fase 5).
- [ ] Ctrl+N/O/S seguem as ações atuais (inativas no modo Energia); Ctrl+Enter calcula o modo ativo.
- [ ] Controlo de tamanho de texto (100/125/150%).
- [ ] Verificar 1280×680/1400×900 e escala Windows 125%/150%.

**Ficheiros afetados (previstos):** `app/ui/main_window.py`, `app/ui/theme.py`, `app/ui/widgets.py`, tabs/painéis (`options_tab.py`, `outputs_tab.py`, `inputs_tab.py`, `energy_panel.py`, views), `app/locales/ui.py`.
**Riscos:** regressões visuais/tema; atalhos em conflito com widgets de texto; "tamanho de texto ajustável" pode exigir decisão (zoom UI vs respeitar OS/fonte).

## Fase 5 — Codex
- [ ] Antes de implementar: mostrar esboço do layout (categorias à esquerda, lista+ícones+pesquisa ao centro, detalhe à direita).
- [ ] Implementar Codex: detalhe com imagem, descrição, Receitas e "Usado em" (quantidades, /min, tempo, edifício, desbloqueio), inclui edifícios (energia, tamanho, custo).
- [ ] Receitas expansíveis; hover ingrediente mostra resumo; clique abre item; voltar/avançar.
- [ ] Receitas bloqueadas (Tier/alternativas Options) esbatidas com cadeado; opção "só desbloqueadas".
- [ ] Botão "Adicionar aos Outputs" e "Abrir no Codex" a partir do resto da app.
- [ ] Nomes dos itens como vêm nos dados. Abrir depressa com >1000 itens.
- [ ] A partir do modo Energia, «Adicionar aos Outputs» muda para Produtos sem apagar nada.
- [ ] Textos PT/EN/ES.

**Ficheiros afetados (previstos):** novo `app/ui/codex_view.py` (ou similar), `app/ui/main_window.py` (tab/atalho/ação), `app/ui/outputs_tab.py`/`inputs_tab.py`/views (ações "Abrir no Codex"/"Adicionar"), `app/data_loader.py`/`app/core/*` (consultas/índices), `app/ui/icons.py`, `app/ui/theme.py`, `app/locales/ui.py|messages.py`, testes.
**Riscos:** performance (>1000 itens) — evitar carregar tudo pesado na UI; dados em falta não devem mostrar campos inventados; ligação ao estado de Options (tier/alternativas) sem acoplar modos; nomes "como vêm nos dados" vs tradução da UI.
**Dados (31/12/2026):** 1077 entradas em `data/items` (inclui descritores de edifícios) e 545 em `data/buildings`. Nos itens, `category` está vazio em todos, `site_category` existe em 520 e `description` em 715.
**Por decidir no esboço:** como formar as categorias, dado que os campos de categoria estão incompletos.

## Achados extra (registar no ROADMAP)

- [x] BUGS dist: PT, EN e ES copiados por `app/build.py` (Fase 1).
- [x] Mojibake em README/README dist: não se confirma ao ler como UTF-8 (31/12/2026). Nada alterado.
- [ ] Sem view Codex e sem atalhos/acessibilidade explícita (Fases 4/5).
- [ ] `tests/imagens/` é a pasta de imagens para agentes (confirmado); manter regra de não escrever em `images/`.
