# Grafo da rede — refatoração concluída e continuação

Data: 2026-12-29 · Jogo: Satisfactory 1.2.6 · Sem alterações em `data/` nem `images/`.

## O que foi aplicado ao código atual

O grafo deixou de usar `layers()` (profundidade = caminho mais longo, que transformava
cada splitter/merger de um manifold numa coluna nova) e passou a assentar em `rows()`
(`app/layout/stages.py`).

| Ficheiro | Alteração |
| --- | --- |
| `app/layout/graph_layout.py` | Layout sem Qt por etapas e por receita: para cada `(etapa, receita)` há um bloco com colunas `splitters \| máquinas \| mergers`, na mesma altura. Máquinas da mesma receita numa só coluna, com espaçamento fixo de 130 px. Junções densas (modo `balancer`) são repartidas por colunas paralelas para não sobrepor cartões. Vista simples (`simple=True`) com um cartão por receita (`x8 Smelter`) e fluxos agregados por item a partir de `production`/`groups`. Coordenadas calculadas no eixo do fluxo `u` e transversal `v`; `downwards` troca os eixos. |
| `app/layout/graph_routing.py` | Roteamento ortogonal com portas distribuídas pela altura de cada cartão, faixas próprias por corredor entre colunas, corredores horizontais entre linhas de cartões e contorno inferior para arestas de retorno (`loop`). Colocação de etiquetas `/min` por tentativa ao longo das belts, com reserva de pontos livres entre colunas; nunca sobre cartões nem outras etiquetas. |
| `app/ui/graph_view.py` | Desenho a partir do `Graph` devolvido por `layout()`; cor estável por item (`theme.item_colour`), tracejado para loops, tooltips com item e taxa, vista realista/simples e direção direita/baixo. |
| `app/ui/theme.py` | Paleta `ITEM_COLORS` + `item_colour(item)` (CRC32 estável entre execuções). |
| `app/ui/main_window.py` | Novo seletor `Realista / Simples` ao lado de `Para a direita / Para baixo`; `_with_bar` aceita vários controlos. |
| `tests/test_graph.py` | 8 testes geométricos (realista e simples, direita e baixo, `balancer`, controlos da janela). |

## Revisão visual (2026-12-29)

Os testes geométricos passavam, mas o desenho tinha defeitos visíveis nos PNG:

- `graph_view.py` usava o centro devolvido por `card_box` como canto do cartão, pelo que
  os cartões ficavam deslocados e soltos das belts. Corrigido.
- "Para baixo": os cartões e as reservas das etiquetas rodavam com os eixos. Ficam agora
  horizontais; espaçamento entre colunas do ecrã de 150 px (realista) e 190 px (simples).
  Junções emparelhadas ficam 24 px ao lado do centro da máquina (14 px para a direita).
- Cartões 130×92 (simples 150×92); o corte aos 24 caracteres deu lugar a quebra em duas
  linhas medida em píxeis (`draw.wrap`), com o texto completo no tooltip.
- Etiquetas a 10 px, na cor do item. O recurso sem lugar livre usa o ponto mais próximo
  da própria belt (antes podia ficar a mais de 2000 px).
- Testes novos: desenho igual ao layout, texto dentro dos cartões, etiquetas junto da belt.
- `python -m pytest tests` → **40 passed**. PNG gerados em offscreen com `images/` vazia
  (ícones de iniciais). Os casos grandes listados abaixo não foram repetidos.

Em aberto (não é só polimento):

- Vista realista densa: belts do mesmo item muito juntas e longos contornos por baixo.
- A única aresta `loop` deste plano (6/min Iron Ingot) liga junções da mesma coluna: é
  tracejada, mas faz um desvio curto em vez de contornar por baixo.
- Há itens diferentes com a mesma cor (CRC32 sobre 12 cores).

## Verificação feita

- `python -m pytest tests` → **36 passed**.
- `10 Modular Frames/min` (`belt=2`, manifold): 107 cartões, 148 ligações,
  3266 × 1309 px. Máquinas de cada receita com o mesmo `x` e espaçamento 130 px;
  splitters `49..54` do manifold de Iron Rod alinhados com as máquinas `7..12` e
  todos na mesma coluna; **0** segmentos de belt sobre cartões; **0** etiquetas
  sobrepostas ou sobre cartões.
- Vista simples: 8 cartões (6 receitas + entrada + armazém), sem splitters/mergers,
  `x8 Smelter` presente, `240/min` de Iron Ore e `10/min` de Modular Frame.
- Outros casos validados (`Computer`, `ModularFrameHeavy`, `Plastic`, `balancer`,
  ambos os sentidos): 0 cruzamentos em cartões e 0 sobreposições de etiquetas;
  plano balancer de 681 nós em ~1,3 s.
- Casos complexos validados: `somersloops`, `integer_outputs`, múltiplos alvos
  (`ModularFrame + Computer`), modo inverso, e planos grandes
  (1916 nós manifold em 1,1 s; 3432 nós balancer em 19 s): 0 belts sobre
  cartões, 0 cartões sobrepostos, 0 etiquetas sobrepostas, 0 taxas <= 0.
