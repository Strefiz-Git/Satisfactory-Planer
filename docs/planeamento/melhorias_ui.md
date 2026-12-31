# Melhorias UI (plano por fases)

> Estado: **PASSO 0 (planeamento)** — aguarda aprovação antes de implementar.
> Regras: seguir [AGENTS.md](../../AGENTS.md). Um commit por fase, testes a passar, sem push. Tudo novo em PT/EN/ES. Não alterar `data/` nem `images/`. Não inventar dados. Testar a 1280×680 e 1400×900, temas claro/escuro/personalizado.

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

## Fase 1 — BUGS em 3 línguas
- [ ] Criar `docs/BUGS.en.md` e `docs/BUGS.es.md` (tradução fiel do conteúdo atual; sem inventar).
- [ ] Copiar os 3 BUGS para a dist no `app/build.py` (manter `BUGS.md` PT e adicionar EN/ES com nomes claros).
- [ ] Registar no `AGENTS.md` que `docs/BUGS*.md` (PT/EN/ES) se atualizam juntos.
- [ ] Atualizar `README.md`/docs se necessário para apontar para as versões.
- [ ] Testes: `python -m pytest tests -q`; confirmar build copy por inspeção do código.

**Ficheiros afetados (previstos):** `docs/BUGS.md` (fonte PT, manter), `docs/BUGS.en.md`, `docs/BUGS.es.md`, `app/build.py`, `AGENTS.md`, possivelmente `README.md`.
**Riscos:** divergência futura entre línguas; nomes dos ficheiros na dist devem ser consistentes.
**Dúvidas:** nome na dist — manter `BUGS.md` (PT) + `BUGS.en.md`/`BUGS.es.md`? (proposta).

## Fase 2 — Separador Options
- [ ] Reorganizar Options em grupos com título: Progresso (Tier, Belt, Pipe, MAM, Smart Splitter), Produção (Otimizar por, Outputs inteiros, Shards, Somersloops, Sem overclock), Planta (tamanho por andar, Máximo de andares), Jogo (multiplicadores) e Receitas alternativas.
- [ ] Colocar "Distribuição" no grupo que corresponder ao que realmente afeta (ver dúvida).
- [ ] Largura e comprimento numa só linha: "Tamanho máx. por andar (largura × comprimento)".
- [ ] Comprimento aceita "Automática" (andares aproximadamente quadrados); valor por omissão continua 12. Rever `fit.py`, `plant.py`, validação/carregamento de projetos; testar combinações.
- [ ] Manter textos novos em PT/EN/ES (`locales/ui.py`/`messages.py` conforme padrão).
- [ ] Testes manuais 1280×680 e 1400×900 (claro/escuro/personalizado).

**Ficheiros afetados (previstos):** `app/ui/options_tab.py`, `app/ui/widgets.py` (se precisar helper de grupo), `app/layout/fit.py`, `app/layout/plant.py`, `app/settings.py` (defaults/semântica), `app/projects.py`/`app/validation.py` (compat/validação), `app/locales/ui.py` (+ help se labels mudarem), testes de layout/plant (`tests/test_layout_*.py`, `tests/test_fit.py`/existentes).
**Riscos:** mudar semântica de `max_depth` pode quebrar projetos/plantas existentes; "Automática" no comprimento exige definir comportamento determinístico (quadrado aproximado) sem alterar rede/checklist; performance em redes grandes (fit já limita candidatos).
**Dúvidas:**
- "Distribuição" (manifold/balancer) afeta rede logística/produção: propor grupo **Produção** (ou subgrupo "Distribuição") — confirmar.
- "Comprimento" corresponde ao atual `max_depth` (profundidade por andar). Confirmar mapeamento e se `0` passa a significar "Automática" mantendo compatibilidade com projetos antigos (hoje 0 não é especial para depth).

## Fase 3 — Informação (botões "i")
- [ ] Trocar modal (`QMessageBox`) por painel/popover junto ao botão, fecha com Esc ou clique fora.
- [ ] Estrutura do painel: título, o que faz, quando usar, valor por omissão e exemplo curto. Nas escolhas (ex.: Manifold/Balancer), comparação lado a lado.
- [ ] Acrescentar "i" a todos os campos do modo Energia e aos separadores Outputs e Inputs.
- [ ] Conteúdo novo em PT/EN/ES (`locales/help.py` ou estrutura nova).

**Ficheiros afetados (previstos):** `app/ui/option_help.py`, `app/ui/widgets.py`/novo widget de popover, `app/ui/options_tab.py`, `app/ui/energy_panel.py`, `app/ui/outputs_tab.py`, `app/ui/inputs_tab.py`, `app/ui/theme.py` (estilo foco/painel), `app/locales/help.py`, `app/locales/ui.py` (títulos/labels novos).
**Riscos:** acessibilidade/foco do popover; fechar ao clicar fora sem interferir com interações; conteúdo pode ficar longo demais.
**Dúvidas:** o popover deve bloquear interação com o resto (modal leve) ou ser não-modal? (proposta: não-modal, fecha com Esc/click fora/foco perdido).

## Fase 4 — Acessibilidade
- [ ] Auditoria primeiro: listar o que falta (teclado, foco, atalhos, nomes acessíveis, tamanho texto, contraste, cor, alvos de clique, janelas pequenas/escala 125%/150%).
- [ ] Implementar correções priorizadas; atalhos (Novo, Abrir, Guardar, Calcular, pesquisar no Codex) e lista de atalhos.
- [ ] Verificar 1280×680/1400×900 e escala Windows 125%/150%.

**Ficheiros afetados (previstos):** `app/ui/main_window.py`, `app/ui/theme.py`, `app/ui/widgets.py`, tabs/painéis (`options_tab.py`, `outputs_tab.py`, `inputs_tab.py`, `energy_panel.py`, views), `app/locales/ui.py`.
**Riscos:** regressões visuais/tema; atalhos em conflito com widgets de texto; "tamanho de texto ajustável" pode exigir decisão (zoom UI vs respeitar OS/fonte).
**Dúvidas:** "tamanho de texto ajustável" = controlo na app ou seguir escala do SO? lista de atalhos = diálogo/overlay acessível por atalho?

## Fase 5 — Codex
- [ ] Antes de implementar: mostrar esboço do layout (categorias à esquerda, lista+ícones+pesquisa ao centro, detalhe à direita).
- [ ] Implementar Codex: detalhe com imagem, descrição, Receitas e "Usado em" (quantidades, /min, tempo, edifício, desbloqueio), inclui edifícios (energia, tamanho, custo).
- [ ] Receitas expansíveis; hover ingrediente mostra resumo; clique abre item; voltar/avançar.
- [ ] Receitas bloqueadas (Tier/alternativas Options) esbatidas com cadeado; opção "só desbloqueadas".
- [ ] Botão "Adicionar aos Outputs" e "Abrir no Codex" a partir do resto da app.
- [ ] Nomes dos itens como vêm nos dados. Abrir depressa com >1000 itens.
- [ ] Textos PT/EN/ES.

**Ficheiros afetados (previstos):** novo `app/ui/codex_view.py` (ou similar), `app/ui/main_window.py` (tab/atalho/ação), `app/ui/outputs_tab.py`/`inputs_tab.py`/views (ações "Abrir no Codex"/"Adicionar"), `app/data_loader.py`/`app/core/*` (consultas/índices), `app/ui/icons.py`, `app/ui/theme.py`, `app/locales/ui.py|messages.py`, testes.
**Riscos:** performance (>1000 itens) — evitar carregar tudo pesado na UI; dados em falta não devem mostrar campos inventados; ligação ao estado de Options (tier/alternativas) sem acoplar modos; nomes "como vêm nos dados" vs tradução da UI.
**Dúvidas:** "Adicionar aos Outputs" atua no modo Produtos atual (lista Outputs) — confirmar; categorias do Codex baseadas em que campo dos dados?; "descrição" existe nos dados atuais?

## Achados extra (registar no ROADMAP)

- [ ] BUGS dist: só PT copiado (`app/build.py` copia `docs/BUGS.md`); EN/ES em falta (tratado na Fase 1).
- [ ] README/README dist têm encoding/mojibake visível em alguns trechos (não tocar sem confirmação).
- [ ] Sem view Codex e sem atalhos/acessibilidade explícita (Fases 4/5).
- [ ] `tests/imagens/` é a pasta de imagens para agentes (confirmado); manter regra de não escrever em `images/`.
