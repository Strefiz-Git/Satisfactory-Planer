# Estado da Fase 4 (2026-12-29)

Nota de pausa: o Claude da Fase 4 parou por agora. Este ficheiro resume o que foi feito, o que ficou por resolver e o que foi verificado localmente (só leitura/testes; **nenhum código foi alterado por esta sessão**).

## Base / repo

- Repo: `C:\Users\Strefiz\Documents\GitHub\Satisfactory-Planer` (branch `main`).
- Commits mais recentes: `e90d1ad Fase 4b`, `6f5b004 fASE 4`, `707244c/ f9780da Fase 3`.
- Testes no estado atual: `114 passed` (`python -m pytest tests -q`).
- Build existente: `dist/SatisfactoryPlaner/SatisfactoryPlaner.exe` (29/12/2026 21:29:09, 1,94 MB) com `_internal` completo.
- O Claude trabalhou a partir do zip extraído; os zips atualizados foram deixados por ele (ver conversa/log). O `Satisfactory-Planer.zip` na raiz do repo é o anterior (9,4 MB) — confirmar qual é o zip mais recente antes de continuar.

## O que o Claude reportou como aplicado (Fase 4 / 4b)

1. **Nitidez dos ícones no zoom** (Prioridade 1)
   - Ícones (Grafo/Planta/legenda) escolhem variante por degraus (1x, 1.5x, 2x, 3x, 4x, …) sem ultrapassar o PNG recortado; cache LRU de variantes (48 MB). Geometria não muda; `export_png()` beneficia.
   - Ficheiros: `app/ui/icons.py`, `app/ui/draw.py`, `app/ui/theme.py`, `app/ui/graph_view.py`, `tests/test_icons.py`.
2. **`readable()`** (DESIGN §1.4): cores de itens com luminância < 0,35 clareadas.
3. **Legenda do Grafo**: «Tracejado: realimentação» só quando há ciclos.
4. **Correções de desempenho/layout (4b)**
   - Congelamento em redes grandes (Heavy/Fused Modular Frame): acelerada a colocação de etiquetas; já termina (mas ainda lento no Realista).
   - Mergers em série: quando um alimenta outro, passam a ficar em colunas sucessivas com entrada à esquerda e saída à direita (Modular Frame: 21/21; Heavy: falha 1; Fused: falham 2).
   - Splitters em série: mantêm-se na mesma coluna; percurso alterado para entrar pela esquerda e sair pela direita; ligações que andam para trás também entram pela esquerda. (Há um teste que exigia a disposição anterior — foi ajustado/considerado pelo Claude; confirmar.)
   - Linha estranha do Iron Rod (Modular Frame): já não contorna o grafo todo por baixo; segue por corredor entre cartões (melhorou), mas o caso não ficou totalmente “fechado” segundo o log.
   - Afastamento de cabos colados / espaçamento de colunas de junções ajustado; depois revertido parcialmente noutro ponto (ver log). Cascata de mergers/junções voltou a ficar na mesma coluna (um por baixo do outro), encurtando a “escada” e reduzindo largura do Modular Frame (7253 → 4240 no relato).
5. **Borda dupla “manifold/splitter especial”** (pedido do utilizador)
   - Etiquetas das saídas de um splitter simples com valores diferentes recebem borda dupla (Grafo), com tooltip a explicar: valor da linha estabilizada; splitter divide por igual; quando uma saída enche o excesso segue pelas outras. Legenda: «Borda dupla: o splitter divide por igual até uma saída encher». Só quando saídas diferentes.
6. **Planta mais legível** (modular frame)
   - Uma fila por material; junções alinhadas com a máquina que servem; materiais diferentes ligeiramente desviados para evitar sobreposição de cabos verticais. Zona Iron Ingot (Smelters → Constructors) ainda confusa (duas filas da mesma cor/material, ligações horizontais longas). Mudança para “cadeia entre vizinhos” foi proposta mas **não aplicada** (altera rede calculada).
7. **Options: botões “i” + validação**
   - Cada campo do separador Options (incl. receitas alternativas e importar) tem botão redondo «i» com explicação detalhada.
   - Correção: multiplicadores inválidos (`abc`, `0`, `-1`, negativos) passaram a dar mensagem clara em vez de erro técnico/crash (custo 0/-1 rebentava; energia dava 0/MW negativos).
   - Balanceador exato já existia em «Distribuição → Balancer exato».
8. **Avisos de desbloqueio (tiers/belts/pipes/MAM)** — em curso no log
   - Objetivo: texto amarelo “Ainda não desbloqueado” para belts/pipes/itens supostamente não desbloqueados no tier (sem impedir seleção). O Claude encontrou implementação parcial já começada (`locked.py` com nomes diferentes) e ia repor/alinhar.

## Ficou de fora / não confirmado (segundo o Claude)

- Bordas semânticas completas e portas/slots vazios (parcial/não fechado).
- Hover: animação fluido vs. sólido distinta, cursor pointer/grab, tooltip em zoom afastado (não implementado como pedido completo).
- Routing: anti-duplicação de rótulos (sameLabelNearby), espaçamento/LOD/agrupar portas — não concluído.
- Renders de referência (3 pares / 4×4) e validação visual com Selawik/Segoe UI não feitos.
- Testes novos pedidos (padrão fluido/sólido, legenda, sobreposições, readable, resolução adaptativa) — só `tests/test_icons.py` foi mencionado como novo; restantes não confirmados.
- Confirmação visual no ecrã (bordas duplas, zona da água/Copper Ore, escada das Pipeline Junctions, alinhamento dos “i” no Options).

## Bugs / problemas em aberto (reportados pelo utilizador + Claude)

1. **“Crash” ao selecionar Heavy Modular Frame / Fused Modular Frame (e outros grandes)** — verificação local abaixo: na prática é **congelamento/freeze** (UI “Não responde”) por custo de layout/render Realista, não exceção Python nos casos testados.
2. **Linha estranha no Modular Frame** (Iron Rod, splitter→splitter colocado em coluna anterior) — melhorou mas o utilizador voltou a reportar cabos juntos/sobrepostos em casos específicos (imagens 1-3 do log).
3. **Mergers com inputs/outputs pelo lado errado** — corrigido na maioria; **ainda falha 1 no Heavy e 2 no Fused** (relato do Claude). Splitters em série: comportamento mudou para entrar esquerda/sair direita mas há compromisso de layout/teste.
4. **Etiqueta “Reinforced Iron Plate (3/min)” longe da linha** — teste a falhar (116 passam, 1 falha no relato do Claude; no repo atual `pytest` dá 114 passed — pode depender do zip/estado exato). Confirmar.
5. **Cabos muito juntos / “escada” longa / espaço excessivo entre junções** — várias iterações feitas; utilizador confirmou grafo “parece-me bem” mas Planta “meio confusa”.
6. **Planta confusa** (Iron Ingot / misturas de filas da mesma cor, ligações horizontais longas). Proposta não aplicada: ligar mergers em cadeia entre vizinhos (muda a rede).
7. **Options/tiers**: falta confirmar aviso amarelo “Ainda não desbloqueado” para belts/pipes/tiers conforme dados do jogo (texto de milestones colado pelo utilizador); implementação estava a meio.

## Verificação local (esta sessão, só diagnóstico, sem alterar código)

Ambiente: Windows, Python do sistema, `QT_QPA_PLATFORM=offscreen`, `images/` local (real) + `data/` real.

### Planeamento (rápido) vs render Realista (lento)

Medição com `planner.plan()` + `checklist.build()` + `GraphView.show_plan()` (offscreen, fonte Segoe UI carregada):

| Item | Nós | Arestas | plan+checklist | Grafo Realista dir. | Grafo Realista baixo | itens cena (dir.) | Simples |
|---|---:|---:|---:|---:|---:|---:|---:|
| Modular Frame | 97 | 131 | ~0,18s | ~0,25s (combos) | — | — | — |
| Heavy Modular Frame (`Desc_ModularFrameHeavy_C`) | 974 | 1357 | ~2,41s | **12,74s** | **15,87s** | 14390 | 0,20s |
| Fused Modular Frame (`Desc_ModularFrameFused_C`) | 1200 | 1689 | ~7,31s | **26,31s** | **21,00s** | 17910 | 0,34s |

Conclusão: o “crash” reportado no Heavy/Fused é, nos casos medidos, um **freeze longo** (cálculo+layout+desenho Realista) — a janela pode ficar “Não responde”. O modo **Simples** é rápido.

### Itens com redes muito grandes (scan `plan()` sem alternates, top por arestas)

| Arestas | Nós | Tempo plan | Item |
|---:|---:|---:|---|
| 12536 | 8785 | 0,15s | Ballistic Warp Drive |
| 8207 | 5776 | 0,08s | Assembly Director System |
| 7609 | 5353 | 0,08s | Thermal Propulsion Rocket |
| 4959 | 3524 | 0,04s | Nuclear Pasta |
| 3095 | 2193 | 0,13s | Adaptive Control Unit |
| 3063 | 2153 | 0,11s | AI Expansion Server |
| 2804 | 1972 | 0,14s | Turbo Motor |
| 2684 | 1898 | 0,09s | Pressure Conversion Cube |
| 2114 | 1504 | 0,07s | Biochemical Sculptor |
| 2076 | 1457 | 0,08s | Neural-Quantum Processor |
| 1878 | 1316 | 0,08s | Supercomputer |
| 1818 | 1266 | 0,05s | Alien Power Matrix |
| 1689 | 1200 | 0,06s | Fused Modular Frame |
| 1357 | 974 | 0,05s | Heavy Modular Frame |
| 1332 | 924 | 0,03s | Uranium Fuel Rod |
| 958 | 689 | 0,04s | Modular Engine |

(127 itens producíveis no total.)

### Caso patológico observado

- **Ballistic Warp Drive** (`Desc_SpaceElevatorPart_11_C`, 12536 edges / 8785 nodes): `planner.plan()` rápido, mas `GraphView.show_plan()` (Realista) ficou preso >45s; `faulthandler` mostrou stack em `app/layout/routing.py` (genexpr, linha ~68 no momento da amostra). Isto é um **hang/freeze prático** para redes extremas no modo Realista (risco real de “não responde” muito prolongado / potencial pressão de memória ao criar itens de cena).

## O que fazer a seguir (sugestão objetiva)

1. Reproduzir/confirmar no zip/estado mais recente do Claude: teste que falha (etiqueta Reinforced Iron Plate) e os 1+2 mergers ainda errados em Heavy/Fused.
2. Decidir comportamento de UX para redes grandes: avisar/confirmar antes de render Realista acima de N arestas; fallback para Simples; barra de progresso/cancelamento; ou otimização forte do routing/label placement para O(n log n) em redes grandes.
3. Corrigir os 1+2 mergers (Heavy/Fused) e a etiqueta distante sem reintroduzir sobreposições.
4. Fechar a questão visual dos cabos sobrepostos na zona reportada (imagens do utilizador) com teste de regressão.
5. Planta: avaliar “mergers em cadeia entre vizinhos” (muda rede) como opção separada/decisão explícita.
6. Confirmar tiers/belts/pipes “Ainda não desbloqueado” contra `data/`/milestones e terminar `locked.py`/UI.
7. Só depois: renders de referência (3 pares, 4×4), validação de nitidez do zoom, e atualizar zip/build.

## Restrições a manter

- Não alterar `data/` nem `images/`.
- Não fazer commit.
- Módulos Python ≤ ~300 linhas.
- `python -m pytest tests` tem de passar.
- Usar `imagesForAgentTests/` para renders/agente; `images/` real só local.
- Gerar zip por `make_agent_zip.bat` (Windows) / comando equivalente em Linux com as mesmas exclusões.
