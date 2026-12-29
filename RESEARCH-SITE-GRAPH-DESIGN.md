O que é o "design" do grafo do SCIM (e por que ele funciona)
O grafo da página não usa uma biblioteca de grafos (nada de D3, vis.js, Cytoscape ou Mermaid). Ele usa Canvas 2D desenhado à mão (Renderer.js) com um layout em camadas próprio (Layout.js).
Isso foi uma escolha de design muito consciente, com 4 princípios centrais:
1. Semântica do domínio antes da estética genérica: um nó não é só "uma caixa com um nome". Ele representa uma máquina com um número físico de entradas e saídas, um item, um splitter/merger ou o objetivo final (mainNode). O design visual comunica o que a coisa faz numa fábrica, não apenas a conectividade.
2. Portas (slots) como cidadãos de primeira classe: os encaixes de entrada/saída têm posição física nas laterais do card, mostram slots vazios (capacidade ociosa da máquina), carregam o ícone do item e ficam ancorados às linhas. As linhas não entram "na caixa", elas entram na porta exata.
3. Reduzir ruído cognitivo quando o grafo cresce: grafos de Satisfactory chegam fácil a centenas de nós. O design tem vários mecanismos para não virar "espaguete ilegível": foco por vizinhança (hover highlight), ocultação de rótulos redundantes, ajuste de textos conforme zoom (Level of Detail) e linhas que não se raspam.
4. Performance e nitidez: renderização imediata (retained data, immediate mode painting), redesenho só quando necessário (requestDraw), culling do que está fora da tela, caches de imagem/texto e respeito ao devicePixelRatio.
Licença útil de saber: o repositório declara "license": "ISC" no package.json (licença permissiva, parecida com MIT — permite usar/copiar/modificar, mantendo o aviso de copyright do AnthorNet). Os ícones/nomes do jogo pertencem à Coffee Stain Studios.
1. Design visual: paleta, formas, tipografia e anatomia
1.1 Tokens exatos extraídos do código (THEME e SIZES)
Token	Valor	Uso
card	#22272e	Fundo de cards de máquina/logística
cardItem	#1b1f24	Fundo de cards de item (um pouco mais escuros)
cardBorder	#444c56	Borda padrão neutra
mainBorder	#fa9549	Borda laranja dos outputs pedidos (mainNode)
edge	#2b7ce9	Azul padrão das linhas de fluxo
text / textMuted	#ffffff / #adbac7	Texto principal / texto secundário
labelBackground	rgba(22,27,34,0.85)	Fundo translúcido das etiquetas de porta
portEmpty	#545d68	Anel de slot vazio
Overlay clicado	rgba(0, 255, 0, 0.35)	Marcação verde semitransparente no card
Overlay Somersloop	rgba(166, 113, 166, 0.45)	Brilho roxo em máquinas amplificadas
Tamanhos-base (em "coordenadas de mundo", não pixels de tela):
- Máquina (productionBuilding): 230 × 230 (sempre quadrada, mas cresce se tiver muitas portas).
- Item / saída (mainNode, lastNodeItem, byProductItem): 200 × 200 (quadrada).
- Logística (merger, splitter): 96 × 96, passo mínimo entre slots pitch = 32.
- Raio de canto do card: 18px (logística: 12px).
- Ícone principal da máquina: até 112px.
- Portas: raio 18px em máquinas (slotRadius), 7px em mergers/splitters e linhas sem item (portRadius).
- Arestas: espessura 4px, cantos com raio 14px, seta 16px.
1.2 Anatomia de um card (a ordem de pintura importa)
No drawNode, o card é pintado em camadas:
1. Fundo arredondado: card para máquina/logística, cardItem para itens.
2. Overlays de estado (pintados por cima do fundo, abaixo do conteúdo):
- isProductionBoosted → overlay roxo de Somersloop.
- wasClicked → overlay verde translúcido (alternado por clique).
3. Borda que codifica estado sem precisar ler texto (códigos redundantes: cor + espessura + tracejado):
- Normal: #444c56, espessura mínima de 3 mundo-px (ou 1.5 / k para nunca sumir quando afasta o zoom).
- Saída pedida (mainNode): laranja #fa9549, espessura 5px (max(5, 2/k)). Você bate o olho e vê onde a fábrica termina.
- Máquina com performance (performanceColor): a borda assume a cor de performance e engrossa conforme borderWidth / power shards. Overclock maior = borda mais grossa e colorida.
- Subproduto (byProductItem): borda tracejada (dash [10, 8]). Sinal visual imediato de "isso sobra, não é o alvo principal".
- Se data.color vier no nó (e não for máquina), usa essa cor na borda.
4. Imagem + rótulo centralizados em bloco: o tamanho do ícone encolhe se o texto tiver várias linhas para caber tudo dentro do quadrado. Se a imagem ainda não carregou, desenha um quadrado cinza placeholder (#2d333b) em vez de buraco vazio.
5. Rótulo do card (labelLines / wrapLabel):
- 1ª linha: bold 17px, cor branca (normalmente Nome (100%)).
- Linhas seguintes (receita, shards, somersloops): 14px, cor textMuted (#adbac7).
- Quebra por palavras dentro de node.width - 20, e o que passar da borda inferior do card simplesmente é omitido (clipping lógico por posição y).
1.3 Anatomia das portas e suas etiquetas (port labels)
É o detalhe que mais diferencia esse grafo de um node-editor genérico:
- Slots vazios: desenhados menores (radius * 0.6), preenchidos com a cor do card e anel fino #545d68. Mostram a capacidade física da máquina (ex.: uma Refinery mostra suas entradas/saídas disponíveis mesmo quando subutilizadas).
- Slots em uso em máquinas/itens:
- Círculo de raio cheio (18px), fundo #1b1f24, ícone do item no centro (tamanho 1.45 × raio, visível se k >= 0.15) e anel de 3px na cor da aresta ao redor. Se não houver ícone, preenche o círculo com a cor do fluxo e põe anel branco.
- Slots de merger/splitter: pequenos (7px), sem ícone dentro; ficam com fundo do card e anel colorido de 2px.
- Etiqueta ao lado da porta (drawPortLabel):
- Caixinha com fundo rgba(22,27,34,0.85), canto raio 6px, padding de 6px.
- Em cima: nome do item em 12px textMuted (largura máx ~110px).
- Embaixo: quantidade formatada em bold 13px branco.
- Sólidos: qty/min arredondado a 2 casas (45,25/min conforme locale).
- Fluidos/gases: divide por 1000 e mostra m³/min (porque internamente fluidos são guardados ×1000).
- Posicionamento geométrico: em fluxo horizontal (port.dx != 0), a etiqueta fica acima da linha, deslocada para fora da seta (gap = raio_da_porta + tamanho_da_seta + 8 nas entradas). Em fluxo vertical, fica centrada na linha e alterna entre duas linhas conforme port.index % 2 para vizinhos não colidirem.
- Etiqueta compacta em merger/splitter (drawCompactPortLabel): como a porta tem só 7px, não cabe ícone nela — então a caixinha mostra ícone 16px + quantidade lado a lado, altura de 20px.
1.4 Contraste automático: a função readable()
Cores de itens do jogo como Copper Ingot ou Crude Oil são quase pretas — num fundo escuro #22272e sumiriam. O SCIM resolve isso na pintura (tanto em arestas quanto em bordas de portas):
- Converte cor para RGB e calcula luminância ponderada: L = (0.2126*R + 0.7152*G + 0.0722*B) / 255.
- Se L < 0.35, mistura com branco o suficiente para atingir luminância 0.35: mix = (0.35 - L) / (1 - L), novo valor = v + (255 - v) * mix.
- Guarda o resultado num Map (memoização) para não recalcular.
Isso é um padrão de design ótimo para dark mode: você aceita a cor oficial do item como identidade visual, mas garante um piso de contraste perceptual. Em Python é trivial replicar.
2. Features do design (e a lógica interna de cada uma)
2.1 Estilos de linha: ortogonal vs oblíquo (edgeStyle)
O grafo oferece duas geometrias de linha, ambas partindo de rotas ortogonais:
- orthogonal (padrão nas novas versões): cantos retos arredondados (corner = 14px), curvas via arcTo cujo raio nunca passa da metade do menor segmento adjacente (assim nunca faz loop de sí mesmo).
- oblique (slantJogs): cada "jog" (trecho perpendicular ao fluxo entre duas retas paralelas) vira uma diagonal de 30° ou 45° — apenas esses dois ângulos. A regra é rígida para manter o desenho geométrico e limpo:
- Tenta 30°; se não couber sem invadir nós ou raspar outra linha, tenta 45°; se ainda falhar, mantém o jog quadrado (90°).
- Mantém um trecho reto mínimo antes/depois da porta (stub na origem e arrow + raio_porta + 12 no destino) para que a linha sempre entre e saia perpendicularmente da porta.
- Pode cruzar outra linha em X (cruzamentos limpos são bons para distinguir duas rotas trocando de faixa), mas não pode ficar paralela/grudada a menos de SLANT_SPACING.
- No grafo inteiro, faz até 3 rodadas (shapeAll): primeiro inclina todas olhando só os nós; depois verifica conflitos de raspagem com as outras linhas já desenhadas e re-inclina as conflitantes de forma conservadora.
2.2 Setas e terminação das linhas
As linhas não terminam no centro da porta nem cobrem a porta:
- A linha para um pouco antes: recua (arrow + slot_radius) * 0.9 do ponto da porta.
- A ponta do triângulo (tip) recua exatamente slot_radius — ou seja, encosta na borda externa do círculo da porta.
- As dimensões da seta crescem com a espessura da linha quando destacada: arrow = max(16, width * 3).
2.3 Highlight por vizinhança + Dimming + Animação de fluxo
Esta é provavelmente a feature mais útil para navegar grafos grandes. Ao passar o mouse sobre um nó (this.hovered):
- Constrói highlighted = conjunto das arestas ligadas a ele, e neighbours = todos os nós ligados por essas arestas.
- Três níveis de destaque:
- Arestas não conectadas: desenhadas com alpha = 0.15 (quase fantasmas).
- Arestas conectadas: desenhadas primeiro com alpha 1, depois redesenhadas por cima com espessura 1.8× e animação.
- Nós: quem não é vizinho nem o nó sob o mouse recebe ctx.globalAlpha = 0.35; o nó sob o mouse e seus vizinhos recebem 1.0.
- A animação comunica física do material:
- Item sólido: lineDash = [1, 17] com lineCap = 'round' → desenha "contas" (pontos redondos) se movendo pela esteira. lineWidth = width * 0.8.
- Líquido / gás (category === 'liquid' || 'gas'): lineDash = [16, 10] → desenha um filete tracejado contínuo fluindo no tubo, mais fino (lineWidth = width * 0.45).
- Velocidade: lineDashOffset = -(tempo_em_segundos * 48) % período_do_dash (48 unidades de mundo por segundo).
- Cor da animação: branco a 80% (rgba(255,255,255,0.8)) por cima da linha azul/cor do item.
- Loop de animação inteligente: o loop contínuo de requestDraw só fica ativo enquanto houver algo em highlight e this.animate for verdadeiro. Quando o mouse sai do nó, a animação para de consumir CPU/GPU. E this.animate respeita prefers-reduced-motion.
2.4 Level of Detail (LOD): o grafo muda de forma conforme o zoom
Em vez de apenas encolher tudo como uma foto, o design adapta o conteúdo ao nível de zoom (k = fator de escala):
Zoom (k)	Comportamento do design
k >= 0.12	Mostra rótulos de texto dentro dos cards (acima disso eles já sumiriam mesmo).
k < 0.12	Esconde texto dos cards: só sobra o card, ícone e portas.
k < 0.15	Para de desenhar ícones dentro das portas (só fica o anel colorido).
k < 0.08	Se não há imagem carregada, nem placeholder desenha; foca na topologia.
k < 0.45 com hover	Mostra um tooltip flutuante em coordenadas de tela abaixo do card com o label completo (como o texto do card foi escondido, o hover devolve a informação!).
Zoom-out boost (textos que crescem ao afastar a câmera):
- Quando você afasta, 1 / k aumenta. O método textBoost(maximum) calcula round(min(maximum, max(1, 1/k)) * 10) / 10 — ou seja, aumenta o tamanho da fonte no mundo para compensar o zoom, com passo de 0.1 (para permitir cache de quebra de linha por nível).
- Nós chegam a 2.2× (nodeTextBoost) e, quando boost > 1, a porcentagem (100%) sai da primeira linha e ganha linha própria maior e em destaque.
- Portas chegam a 2.0× (portTextBoost), mas com teto geométrico (portLabelBoost): o boost real é limitado pelo espaço livre entre o pitch da porta e as portas vizinhas da mesma lateral. Ou seja: cresce o máximo que puder sem encostar no vizinho.
2.5 Anti-duplicação de rótulos (sameLabelNearby)
Se uma saída tem exatamente uma aresta indo para uma entrada que também tem exatamente uma aresta, ambas com o mesmo item, e estão a menos de 700px de distância: só desenha o rótulo na ponta de entrada e esconde o da ponta de saída.
Por quê? Numa linha curta e limpa "Constructor → Assembler" de Ferro, ver "Iron Ingot 30/min" escrito duas vezes em cada ponta da mesma linha é redundante. E se você passar o mouse para destacar aquela linha, o rótulo escondido reaparece.
2.6 Pan, Zoom, Fit e Viewport Culling
- Mundo vs Tela: todo o desenho usa coordenadas de mundo. A transformação ativa é T(screen) = world * k + (view.x, view.y) (com multiplicação extra pelo devicePixelRatio no canvas real).
- toWorld(sx, sy) → x = (sx - view.x) / k, y = (sy - view.y) / k.
- Zoom no cursor (zoomAt): mantém o ponto sob a seta do mouse parado na tela:
x' = sx - (sx - x) * (k'/k). Limites de zoom: k entre 0.02 e 4.
- Fit automático (fit(padding=40)): calcula os bounds (menor X/Y até maior X/Y de nós e pontos de aresta), escolhe k = min((w - 80)/bw, (h - 80)/bh, 1.5) (nunca dá zoom maior que 1.5 automaticamente para não ampliar 2 nós enormes na tela) e centraliza. Chamado no fim de setGraph.
- Culling (desenho seletivo): calcula o retângulo visível em mundo (toWorld(0,0) até toWorld(clientWidth, clientHeight)) e pula o desenho de qualquer nó ou aresta cujos bounds não intersectam esse retângulo. Labels só são desenhados para nós visíveis e relacionados ao hover (quando há hover).
- HiDPI: no resize, canvas.width = clientWidth * devicePixelRatio e transforma multiplicando por ratio, evitando texto/linha borrados em telas 125%/150% do Windows (muito comum em laptops Windows!).
2.7 Clique, Drag com Grade, Re-roteamento e "Home"
- Clique vs Drag: distância movida menor que 4px conta como clique → alterna wasClicked (exceto em mainNode, que não pode ser marcado) e dispara onNodeClick.
- Arrastar nó:
- Durante o arraste, desenha uma grade de pontos (drawGrid) atrás do grafo — só visível enquanto arrasta — alinhada ao nó em movimento.
- Posição do nó é ajustada à grade (SIZES.grid = 32).
- Re-roteamento adiado por frame (pendingDrag): pointermove não recalcula rotas imediatamente; guarda o alvo em pendingDrag e deixa o próximo requestAnimationFrame executar dragNode uma vez. Isso evita travar a UI com mouses de 500–1000Hz.
- As portas do nó movem junto (deslocamento relativo) e as arestas ligadas a ele têm seu caminho recalculado.
- Roteamento em 2 estágios:
1. Barato e imediato (routeBetween): heurística rápida sem A*:
- Se alinhado e alvo à frente: linha reta.
- Se alvo à frente (com espaço ≥ 2*stub): um único jog ortogonal no ponto médio.
- Se alvo está atrás da origem: sai stub (28px) da origem, atravessa transversalmente e entra de fora para dentro no alvo (contorna os cards). Testa colisão com obstáculos (crossesObstacle); se colidir, usa routeAround.
2. Definitivo ao soltar o mouse (routeAround, A)*: procura rota ortogonal que desvia de todos os cards (com margem de 14px) e das outras linhas (espaçamento mínimo de 16px), com penalidade por curva (BEND = 60) para preferir poucas curvas, penalidade por correr colada a outra linha (ALONG = 4) e stubs obrigatórios de saída/entrada para não sair da porta de lado.
- Memória "Home": guarda node.home e edge.home no setGraph. Se você arrastar um nó de volta para perto da posição original dele, restaura a posição e as rotas originais do layout.
3. Como aplicar isso num app Windows em Python
Pesquisei as opções atuais de ecossistema Python/Qt para esse tipo de canvas. Existem 4 caminhos, com custo e fidelidade muito diferentes:
Abordagem	Fidelidade ao design do SCIM	Esforço	Quando escolher
A. PySide6 QWidget + QPainter manual (recomendado nativo)	Muito alta (você controla cada pixel como no Canvas 2D)	Médio	Quer app 100% Python nativo, leve, rápido e com o visual/LOD do SCIM
B. PySide6 QGraphicsView + QGraphicsScene	Média (dá zoom/pan/drag de graça, mas LOD/tooltip de tela exigem gambiarras com mapToScene)	Médio-baixo no início, sobe no LOD	Protótipos rápidos de editores de nós arrastáveis
C. NodeGraphQt (biblioteca pronta)	Baixa para o estilo SCIM (visual de node-editor com curvas Bézier e títulos coloridos, não cards quadrados com portas na borda)	Baixo	Quer um editor de pipeline com menus de criação de nós prontos
D. Python (UI + lógica) + WebView embutindo o Renderer.js original	100% idêntica (é o mesmo código JS)	Muito baixa	Quer o design e todas as features exatas do SCIM rodando dentro de um .exe Python no Windows
Vou detalhar o caminho A (nativo em PySide6) por completo, e mostrar resumidamente como fazer o caminho D (híbrido, fidelidade 100% imediata).
4. Caminho A: Replicando o design e as features em PySide6 (QPainter)
4.1 Por que QWidget + QPainter combina tanto com esse design?
Porque a técnica do SCIM é immediate mode: a cada frame você apaga a tela, aplica uma transformação de câmera e desenha nós/arestas na ordem certa. No Qt isso é exatamente o modelo do paintEvent:
Conceito do Canvas 2D (JS)	Equivalente PySide6 (QtGui)
ctx.save() / ctx.restore()	painter.save() / painter.restore()
ctx.setTransform(k,0,0,k,vx,vy)	painter.setTransform(QTransform().translate(vx, vy).scale(k, k))
devicePixelRatio	self.devicePixelRatioF() (no Qt, pinte em coordenadas lógicas do widget, ele trata o DPI!)
ctx.globalAlpha = a	painter.setOpacity(a)
ctx.fillStyle / ctx.strokeStyle	painter.setBrush(QBrush(QColor(...))) / QPen
ctx.setLineDash([16,10])	pen.setDashPattern([16, 10]) (muda automaticamente para dash customizado)
ctx.lineDashOffset = x	pen.setDashOffset(x) (existe direto no Qt!)
ctx.lineCap = 'round'	pen.setCapStyle(Qt.PenCapStyle.RoundCap)
ctx.arcTo(...) (cantos redondos de polilinha)	Não existe igual ao JS — usar path.quadTo(vertex, end) (ver 4.3 abaixo)
ctx.measureText(t).width	QFontMetricsF(font).horizontalAdvance(t)
ctx.fillText(...)	painter.drawText(...)
new Image() + onload	QPixmap cacheado num dict + carregamento assíncrono por sinal
requestAnimationFrame	self.update() + QTimer rodando só durante animações/drag
4.2 Estrutura de projeto recomendada
Separe modelo/layout (Python puro, testável sem Qt) de renderização (PySide6). É a mesma separação que o SCIM tem entre Solver/Layout e Renderer.
meu_planner/
  theme.py      # THEME, SIZES, readable_color(), text_boost()
  model.py      # dataclasses Node, Edge, Port, GraphData
  layout.py     # ranks, dummies, ordem (barycenter), portas, posições, rotas ortogonais
  router.py     # route_between() (rápido) + route_around() (A* p/ drag manual)
  canvas.py     # GraphCanvas(QWidget): paintEvent, eventos de mouse, QTimer de animação
  solver.py     # LP de produção com scipy.optimize.linprog(method="highs") (opcional)
  worker.py     # QThread / ThreadPoolExecutor p/ rodar solver+layout sem congelar UI
  main.py       # QMainWindow, painel lateral de opções, listas de itens/edifícios, botão Fit
Sobre o solver em Python: se você também quiser recriar a parte do planejador, não precisa escrever um algoritmo Simplex do zero — use scipy.optimize.linprog(c, A_eq=..., b_eq=..., bounds=..., method="highs"). O HiGHS é um solver LP moderno e rápido que já vem embalado no wheel do SciPy para Windows. Rode-o dentro de um QThread (ou concurrent.futures.ThreadPoolExecutor devolvendo resultado via Signal), cumprindo exatamente o papel que o Web Worker cumpre no SCIM.
4.3 Tradução fiel dos tokens e da cor legível para Python (theme.py)
# theme.py
import re

THEME = {
    "card": "#22272e", "card_border": "#444c56", "card_item": "#1b1f24",
    "main_border": "#fa9549", "clicked": "rgba(0,255,0,0.35)",
    "somersloop": "rgba(166,113,166,0.45)", "text": "#ffffff",
    "text_muted": "#adbac7", "edge": "#2b7ce9", "port_empty": "#545d68",
    "label_bg": "rgba(22,27,34,0.85)",
    # No Windows, use "Segoe UI" (nativa e excelente no Qt); Helvetica Neue não existe no Windows
    "font_family": "Segoe UI",
}

SIZES = {
    "building": (230, 230), "item": (200, 200), "logistic": (96, 96),
    "radius": 18, "logistic_radius": 12, "image": 112,
    "port_radius": 7, "slot_radius": 18,
    "edge_width": 4, "corner": 14, "arrow": 16, "grid": 32, "stub": 28,
    "same_label_distance": 700, "node_text_boost": 2.2, "port_text_boost": 2.0,
}

_readable_cache: dict[str, str] = {}

def parse_rgba(color: str) -> tuple[int, int, int, float]:
    """Converte hex ou rgba(...) do tema para (r, g, b, a)."""
    if color.startswith("#"):
        h = color[1:]
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0
    nums = [float(n) for n in re.findall(r"[\d.]+", color)]
    r, g, b = nums[:3]
    a = nums[3] if len(nums) > 3 else 1.0
    return int(r), int(g), int(b), a

def readable_color(color: str) -> str:
    """Clareia cores escuras ate luminancia 0.35 (igual ao SCIM)."""
    if color in _readable_cache:
        return _readable_cache[color]
    r, g, b, a = parse_rgba(color)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    if lum < 0.35:
        mix = (0.35 - lum) / (1.0 - lum)
        r = round(r + (255 - r) * mix)
        g = round(g + (255 - g) * mix)
        b = round(b + (255 - b) * mix)
    out = f"rgba({r},{g},{b},{a})"
    _readable_cache[color] = out
    return out

def text_boost(k: float, maximum: float) -> float:
    return round(min(maximum, max(1.0, 1.0 / k)) * 10) / 10
4.4 Dados do grafo (model.py)
O design depende muito de saber quais arestas passam por cada porta. Modele isso explicitamente:
# model.py
from dataclasses import dataclass, field

@dataclass
class Port:
    side: str                  # "in" ou "out"
    index: int
    count: int
    x: float = 0.0
    y: float = 0.0
    dx: float = 1.0            # vetor unitario saindo da porta
    dy: float = 0.0
    radius: float = 18.0
    item: str | None = None
    edges: list["Edge"] = field(default_factory=list)
    offset: float = 0.0        # deslocamento em relacao ao centro do node no eixo transversal

@dataclass
class Node:
    id: str
    node_type: str             # productionBuilding, mainNode, byProductItem, merger, splitter...
    x: float
    y: float
    width: float
    height: float
    label: str = ""
    image_path: str | None = None
    performance_color: str | None = None
    border_width: float = 15
    is_boosted: int = 0
    was_clicked: bool = False
    in_ports: list[Port] = field(default_factory=list)
    out_ports: list[Port] = field(default_factory=list)
    home_x: float = 0.0
    home_y: float = 0.0

@dataclass
class Edge:
    id: str
    source: str
    target: str
    item: str | None
    qty: float
    points: list[tuple[float, float]]      # rota do layout
    draw_points: list[tuple[float, float]] # rota efetivamente desenhada (muda no drag/oblique)
    home_points: list[tuple[float, float]] = field(default_factory=list)
    source_port: Port | None = None
    target_port: Port | None = None
    color: str | None = None
4.5 Polilinha com cantos arredondados e seta (rounded_path + draw_edge)
No browser, ctx.arcTo(bx, by, cx, cy, r) corta a quina. No Qt, a forma mais limpa e robusta de obter o exato visual é cortar r pixels antes e depois do vértice e ligar com quadTo(vértice) — para ângulos de 90° o resultado é visualmente indistinguível de um arco circular, e nunca faz loops em segmentos curtos:
import math
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF, QBrush, QTransform
from theme import THEME, SIZES, parse_rgba, readable_color, text_boost

def qcolor(css: str) -> QColor:
    r, g, b, a = parse_rgba(css)
    return QColor(r, g, b, round(a * 255))

def rounded_polyline(points: list[tuple[float, float]], radius: float) -> QPainterPath:
    path = QPainterPath(QPointF(*points[0]))
    n = len(points)
    for i in range(1, n - 1):
        px, py = points[i - 1]
        vx, vy = points[i]
        nx, ny = points[i + 1]
        d1 = math.hypot(px - vx, py - vy) or 1.0
        d2 = math.hypot(nx - vx, ny - vy) or 1.0
        r = min(radius, d1 / 2, d2 / 2)
        ax, ay = vx + (px - vx) / d1 * r, vy + (py - vy) / d1 * r
        bx, by = vx + (nx - vx) / d2 * r, vy + (ny - vy) / d2 * r
        path.lineTo(QPointF(ax, ay))
        path.quadTo(QPointF(vx, vy), QPointF(bx, by))
    path.lineTo(QPointF(*points[-1]))
    return path

def draw_edge(p: QPainter, edge, target_port_radius: float, k: float, item_is_fluid: bool,
              alpha: float = 1.0, width_factor: float = 1.0, animated: bool = False, time_s: float = 0.0):
    pts = edge.draw_points
    color = qcolor(readable_color(edge.color or THEME["edge"]))
    width = max(SIZES["edge_width"], 1.2 / k) * width_factor

    p.save()
    p.setOpacity(alpha)
    p.setBrush(Qt.BrushStyle.NoBrush)

    # 1) Ajusta o fim para a linha parar atras da seta, e a seta encostar na porta
    lx, ly = pts[-1]
    bx, by = pts[-2]
    length = math.hypot(lx - bx, ly - by) or 1.0
    ux, uy = (lx - bx) / length, (ly - by) / length
    arrow = max(SIZES["arrow"], width * 3)
    slot = target_port_radius
    end = (lx - ux * (arrow + slot) * 0.9, ly - uy * (arrow + slot) * 0.9)

    draw_pts = list(pts[:-1]) + [end]
    path = rounded_polyline(draw_pts, SIZES["corner"])

    pen = QPen(color, width)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawPath(path)

    # 2) Animacao semantica: solido = "contas", fluido = filete continuo
    if animated:
        apen = QPen(QColor(255, 255, 255, 204), width * (0.45 if item_is_fluid else 0.8))
        apen.setCapStyle(Qt.PenCapStyle.RoundCap)
        dash = [16, 10] if item_is_fluid else [1, 17]
        apen.setDashPattern(dash)
        period = sum(dash)
        apen.setDashOffset(-(time_s * 48) % period)
        p.setPen(apen)
        p.drawPath(path)

    # 3) Ponta da seta encosta na borda da porta
    tip_x, tip_y = lx - ux * slot, ly - uy * slot
    poly = QPolygonF([
        QPointF(tip_x, tip_y),
        QPointF(tip_x - ux * arrow - uy * arrow * 0.55, tip_y - uy * arrow + ux * arrow * 0.55),
        QPointF(tip_x - ux * arrow + uy * arrow * 0.55, tip_y - uy * arrow - ux * arrow * 0.55),
    ])
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(color))
    p.drawPolygon(poly)
    p.restore()
4.6 Card, portas, labels e estados (draw_node + draw_port_label)
Aqui entram as features de overlays de estado, bordas semânticas, slots vazios vs ocupados, LOD e boost limitado por pitch:
def draw_rounded_card(p: QPainter, rect: QRectF, radius: float, fill_css: str):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(qcolor(fill_css)))
    p.drawRoundedRect(rect, radius, radius)

def port_amount(port, items_meta: dict, fmt=lambda v: f"{v:.2f}") -> str:
    qty = sum(e.qty for e in port.edges)
    meta = items_meta.get(port.item, {})
    if meta.get("category") in ("liquid", "gas"):
        return f"{round(round(qty) / 1000.0)} m³/min"
    return f"{fmt(round(qty * 100) / 100)}/min"

def draw_node(p: QPainter, node, k: float, pixmaps: dict, items_meta: dict):
    is_building = node.node_type == "productionBuilding"
    is_logistic = node.node_type in ("merger", "splitter")
    radius = SIZES["logistic_radius"] if is_logistic else SIZES["radius"]
    rect = QRectF(node.x, node.y, node.width, node.height)
    saved_alpha = p.opacity()

    # 1) Card + overlays de estado (roxo somersloop / verde clicado)
    draw_rounded_card(p, rect, radius, THEME["card"] if (is_building or is_logistic) else THEME["card_item"])
    if node.is_boosted:
        draw_rounded_card(p, rect, radius, THEME["somersloop"])
    if node.was_clicked:
        draw_rounded_card(p, rect, radius, THEME["clicked"])

    # 2) Borda semantica (performance / output principal / subproduto tracejado)
    pen = QPen(qcolor(THEME["card_border"]), max(3.0, 1.5 / k))
    if is_building and node.performance_color:
        pen.setColor(qcolor(node.performance_color))
        pen.setWidthF(max(3.0 + max(0.0, node.border_width / 15.0 - 1.0) * 3.0, 1.5 / k))
    if node.node_type == "mainNode":
        pen.setColor(qcolor(THEME["main_border"]))
        pen.setWidthF(max(5.0, 2.0 / k))
    if node.node_type == "byProductItem":
        pen.setDashPattern([10, 8])
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(rect, radius, radius)
    pen.setDashPattern([])

    # 3) Imagem (ou placeholder) - escondendo textos em zoom out
    pix = pixmaps.get(node.image_path)
    if pix is not None and not pix.isNull():
        size = node.width * 0.7 if is_logistic else min(SIZES["image"], node.width - 40)
        x = node.x + (node.width - size) / 2
        y = node.y + (node.height - size) / 2
        p.drawPixmap(QRectF(x, y, size, size), pix, QRectF(pix.rect()))

    # 4) Portas (slots vazios menores, ocupados com icone/anel colorido)
    for port in node.in_ports + node.out_ports:
        used = len(port.edges) > 0
        r = port.radius if used or is_logistic else port.radius * 0.6
        port_rect = QRectF(port.x - r, port.y - r, 2 * r, 2 * r)
        if used:
            color = qcolor(readable_color(port.edges[0].color or THEME["edge"]))
            p.setBrush(QBrush(qcolor(THEME["card_item"])))
            p.setPen(QPen(color, 2.0 if is_logistic else 3.0))
        else:
            p.setBrush(QBrush(qcolor(THEME["card"])))
            p.setPen(QPen(qcolor(THEME["port_empty"]), 2.0))
        p.drawEllipse(port_rect)

    p.setOpacity(saved_alpha)
E a etiqueta de porta com boost limitado pelo pitch entre vizinhos (uma das features mais inteligentes do design):
def port_label_boost(port, node, width: float, height: float, k: float) -> float:
    boost = text_boost(k, SIZES["port_text_boost"])
    if boost == 1.0:
        return 1.0
    side = node.in_ports if port.side == "in" else node.out_ports
    pitch = float("inf")
    for other in side:
        if other is port or not other.edges:
            continue
        pitch = min(pitch, abs(other.y - port.y) if port.dx != 0 else abs(other.x - port.x))
    if pitch == float("inf"):
        return boost
    room = ((pitch - 4) / height) if port.dx != 0 else ((2 * pitch - 6) / width)
    return max(1.0, min(boost, room))

def draw_port_label(p: QPainter, port, node, k: float, items_meta: dict):
    amount = port_amount(port, items_meta)
    name = items_meta.get(port.item, {}).get("name", port.item or "")
    is_logistic = node.node_type in ("merger", "splitter")

    font_name = QFont(THEME["font_family"], 12)
    font_qty = QFont(THEME["font_family"], 13)
    font_qty.setBold(True)

    if is_logistic:
        w = QFontMetricsF(font_qty).horizontalAdvance(amount) + 10
        h = 20
    else:
        wn = min(110, QFontMetricsF(font_name).horizontalAdvance(name))
        wq = QFontMetricsF(font_qty).horizontalAdvance(amount)
        w = max(wn, wq) + 12
        h = 34

    boost = port_label_boost(port, node, w, h, k)
    gap = (port.radius + SIZES["arrow"] + 8) if port.side == "in" else (port.radius + 7)
    if port.dx != 0:
        x = port.x - gap - w * boost if port.dx < 0 else port.x + gap
        y = port.y - h * boost - 4
    else:
        extra = (port.index % 2) * (h + 6)
        x = port.x - (w * boost) / 2
        y = port.y - gap - extra - h * boost if port.dy < 0 else port.y + gap + extra

    p.save()
    p.translate(x, y)
    p.scale(boost, boost)
    draw_rounded_card(p, QRectF(0, 0, w, h), 5 if is_logistic else 6, THEME["label_bg"])
    p.setPen(qcolor(THEME["text_muted"]))
    if not is_logistic:
        p.setFont(font_name)
        p.drawText(QPointF(6, 15), name)
    p.setPen(qcolor(THEME["text"]))
    p.setFont(font_qty)
    p.drawText(QPointF(6, 15 if is_logistic else 31), amount)
    p.restore()
4.7 Interação: pan/zoom, hover highlight, tooltip e render sob demanda
Para reproduzir fielmente o comportamento do SCIM, um QWidget precisa de:
- setMouseTracking(True) (para o hover funcionar sem segurar botão);
- Pan/zoom com QTransform manual (recomendado para manter o controle do k e do LOD);
- Um único QTimer de ~16–30ms que só fica rodando quando há hover highlight ativo (para animar o fluxo) ou durante o arraste. Nos demais momentos, a janela fica totalmente parada (consumo de CPU ~0%).
import time
from PySide6.QtCore import QRectF, QTimer, QPointF, Qt
from PySide6.QtGui import QPainter, QTransform, QFont, QColor, QFontMetricsF
from PySide6.QtWidgets import QWidget

class GraphCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)               # hover sem botao pressionado!
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self.nodes: list = []
        self.edges: list = []
        self.nodes_by_id: dict[str, object] = {}
        self.edges_by_node: dict[str, list] = {}

        self.view = {"x": 0.0, "y": 0.0, "k": 1.0}
        self.hovered = None
        self.dragging = None
        self._pan_start = None
        self._drag_origin = None
        self._press_pos = None
        self._t0 = time.perf_counter()

        # Timer sob demanda: so roda quando precisa animar algo
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(25)           # ~40 fps basta para o fluxo
        self.anim_timer.timeout.connect(self._on_anim_tick)

        self.pixmaps: dict = {}
        self.items_meta: dict = {}
        self.pending_drag = None                  # adia rerouting para o proximo paint

    # ---------- camera ----------
    def to_world(self, sx: float, sy: float) -> tuple[float, float]:
        return (sx - self.view["x"]) / self.view["k"], (sy - self.view["y"]) / self.view["k"]

    def to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        return wx * self.view["k"] + self.view["x"], wy * self.view["k"] + self.view["y"]

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        mx, my = event.position().x(), event.position().y()
        old_k = self.view["k"]
        new_k = min(4.0, max(0.02, old_k * factor))
        r = new_k / old_k
        self.view["x"] = mx - (mx - self.view["x"]) * r
        self.view["y"] = my - (my - self.view["y"]) * r
        self.view["k"] = new_k
        self.update()

    def fit(self, padding: float = 40.0):
        if not self.nodes:
            return
        xs0 = [n.x for n in self.nodes]
        ys0 = [n.y for n in self.nodes]
        xs1 = [n.x + n.width for n in self.nodes]
        ys1 = [n.y + n.height for n in self.nodes]
        bx, by = min(xs0), min(ys0)
        bw, bh = max(xs1) - bx, max(ys1) - by
        k = min((self.width() - 2 * padding) / max(1, bw),
                (self.height() - 2 * padding) / max(1, bh), 1.5)
        self.view = {
            "k": k,
            "x": (self.width() - bw * k) / 2 - bx * k,
            "y": (self.height() - bh * k) / 2 - by * k,
        }
        self.update()

    # ---------- hit-test & interacao ----------
    def node_at(self, sx: float, sy: float):
        wx, wy = self.to_world(sx, sy)
        # Inverso da ordem de desenho: quem foi desenhado por ultimo fica por cima
        for n in reversed(self.nodes):
            if n.x <= wx <= n.x + n.width and n.y <= wy <= n.y + n.height:
                return n
        return None

    def mousePressEvent(self, event):
        pos = event.position()
        self._press_pos = (pos.x(), pos.y())
        self._pan_start = (pos.x(), pos.y(), self.view["x"], self.view["y"])
        node = self.node_at(pos.x(), pos.y())
        self.dragging = node
        self._drag_origin = (node.x, node.y) if node else None
        if node:
            # Move para o fim da lista para desenhar por cima durante o drag
            self.nodes.remove(node)
            self.nodes.append(node)

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self._press_pos is None:
            node = self.node_at(pos.x(), pos.y())
            if node is not self.hovered:
                self.hovered = node
                self.update()
                self._sync_animation_timer()
            return

        if self.dragging is not None:
            dx = (pos.x() - self._press_pos[0]) / self.view["k"]
            dy = (pos.y() - self._press_pos[1]) / self.view["k"]
            nx, ny = self._drag_origin[0] + dx, self._drag_origin[1] + dy
            # Snap na grade de 32px (igual SIZES.grid do SCIM)
            nx = round(nx / SIZES["grid"]) * SIZES["grid"]
            ny = round(ny / SIZES["grid"]) * SIZES["grid"]
            self.pending_drag = (self.dragging, nx, ny)
        else:
            self.view["x"] = self._pan_start[2] + (pos.x() - self._pan_start[0])
            self.view["y"] = self._pan_start[3] + (pos.y() - self._pan_start[1])
        self.update()

    def mouseReleaseEvent(self, event):
        moved = False
        if self._press_pos is not None:
            moved = (abs(event.position().x() - self._press_pos[0]) +
                     abs(event.position().y() - self._press_pos[1])) > 4

        if not moved:
            node = self.node_at(event.position().x(), event.position().y())
            if node and node.node_type != "mainNode":
                node.was_clicked = not node.was_clicked   # toggle verde

        self.pending_drag = None
        self.dragging = None
        self._press_pos = None
        self.update()

    def leaveEvent(self, event):
        self.hovered = None
        self.update()
        self._sync_animation_timer()

    # ---------- loop de animacao sob demanda ----------
    def _sync_animation_timer(self):
        if self.hovered is not None:
            if not self.anim_timer.isActive():
                self.anim_timer.start()
        else:
            self.anim_timer.stop()

    def _on_anim_tick(self):
        if self.hovered is not None:
            self.update()
        else:
            self.anim_timer.stop()

    # ---------- pintura principal ----------
    def paintEvent(self, event):
        # 1) Processa drag adiado (reroute) antes de desenhar
        if self.pending_drag is not None:
            node, nx, ny = self.pending_drag
            self.pending_drag = None
            self.move_node_with_reroute(node, nx, ny)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.fillRect(self.rect(), QColor("#161b22"))    # fundo escuro do app

        k = self.view["k"]
        p.setTransform(QTransform().translate(self.view["x"], self.view["y"]).scale(k, k))

        # Culling: retangulo visivel no espaco do mundo
        wx0, wy0 = self.to_world(0, 0)
        wx1, wy1 = self.to_world(self.width(), self.height())
        visible = lambda x, y, w, h: (x + w >= wx0 and x <= wx1 and y + h >= wy0 and y <= wy1)

        # Highlight: arestas conectadas e nos vizinhos do hovered
        highlighted = set(self.edges_by_node.get(self.hovered.id, [])) if self.hovered else None
        neighbours = set()
        if highlighted:
            for e in highlighted:
                neighbours.add(e.source)
                neighbours.add(e.target)

        if self.dragging is not None:
            self.draw_grid(p, wx0, wy0, wx1, wy1)

        # 2) Arestas: primeiro as normais (ou apagadas), depois as destacadas por cima
        t = time.perf_counter() - self._t0
        for e in self.edges:
            if highlighted and e in highlighted:
                continue
            xs = [pt[0] for pt in e.draw_points]
            ys = [pt[1] for pt in e.draw_points]
            bx, by, bw, bh = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
            if visible(bx, by, bw, bh):
                draw_edge(p, e, e.target_port.radius if e.target_port else 18, k, False,
                          alpha=0.15 if highlighted else 1.0)

        for e in (highlighted or []):
            draw_edge(p, e, e.target_port.radius if e.target_port else 18, k, self.is_fluid(e.item),
                      alpha=1.0, width_factor=1.8, animated=True, time_s=t)

        # 3) Nos com dimming de alpha nos nao vizinhos
        for n in self.nodes:
            if not visible(n.x, n.y, n.width, n.height):
                continue
            related = highlighted is None or n is self.hovered or n.id in neighbours
            p.setOpacity(1.0 if related else 0.35)
            draw_node(p, n, k, self.pixmaps, self.items_meta)
        p.setOpacity(1.0)

        # 4) Port labels por ultimo (para nunca ficarem por baixo das linhas)
        for n in self.nodes:
            if not visible(n.x - 200, n.y - 60, n.width + 400, n.height + 120):
                continue
            if neighbours and n.id not in neighbours and n is not self.hovered:
                continue
            for port in n.in_ports + n.out_ports:
                if not port.edges:
                    continue
                if self.same_label_nearby(port) and not (highlighted and port.edges[0] in highlighted):
                    continue
                draw_port_label(p, port, n, k, self.items_meta)

        # 5) Tooltip em espaco de TELA quando zoomed out (k < 0.45)
        if self.hovered is not None and k < 0.45:
            self.draw_tooltip(p, self.hovered)
Para completar os métodos auxiliares (same_label_nearby, draw_tooltip, draw_grid e move_node_with_reroute), as regras são exatamente as descritas na seção 2:
    def is_fluid(self, item_id) -> bool:
        return self.items_meta.get(item_id, {}).get("category") in ("liquid", "gas")

    def same_label_nearby(self, port) -> bool:
        if len(port.edges) != 1:
            return False
        edge = port.edges[0]
        tp = edge.target_port
        if tp is None or len(tp.edges) != 1:
            return False
        return math.hypot(tp.x - port.x, tp.y - port.y) < SIZES["same_label_distance"]

    def draw_grid(self, p: QPainter, x0, y0, x1, y1):
        # Grade pontilhada alinhada ao nó que está sendo arrastado
        step = 32
        ox = self.dragging.x % step
        oy = self.dragging.y % step
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(255, 255, 255, 30)))
        size = max(2.0, 1.5 / self.view["k"])
        x = math.floor((x0 - ox) / step) * step + ox
        while x <= x1:
            y = math.floor((y0 - oy) / step) * step + oy
            while y <= y1:
                p.drawRect(QRectF(x - size / 2, y - size / 2, size, size))
                y += step
            x += step

    def draw_tooltip(self, p: QPainter, node):
        # Importante: reseta para coordenadas de tela (sem escala k do mundo)
        p.setTransform(QTransform())
        font = QFont(THEME["font_family"], 13)
        p.setFont(font)
        lines = [l for l in node.label.split("\n") if l]
        fm = QFontMetricsF(font)
        w = max((fm.horizontalAdvance(l) for l in lines), default=80) + 16
        h = len(lines) * 18 + 10
        sx, sy = self.to_screen(node.x + node.width / 2, node.y + node.height)
        x = max(4, min(sx - w / 2, self.width() - w - 4))
        y = min(sy + 8, self.height() - h - 4)
        draw_rounded_card(p, QRectF(x, y, w, h), 6, THEME["label_bg"])
        p.setPen(qcolor(THEME["text"]))
        for i, line in enumerate(lines):
            p.drawText(QPointF(x + 8, y + 18 + i * 18), line)

    def move_node_with_reroute(self, node, nx: float, ny: float):
        dx, dy = nx - node.x, ny - node.y
        node.x, node.y = nx, ny
        for port in node.in_ports + node.out_ports:
            port.x += dx
            port.y += dy

        # Se voltou perto da posicao original ("home"), restaura rotas originais
        if math.hypot(node.x - node.home_x, node.y - node.home_y) < SIZES["grid"]:
            node.x, node.y = node.home_x, node.home_y
            # ... restaure e.home_points das arestas conectadas ...
        else:
            for e in self.edges_by_node.get(node.id, []):
                # Fase rapida durante o drag: rota simples com desvio (Router.routeBetween)
                # Ao soltar o mouse: chame route_around() (A*) definitivo
                e.draw_points = route_between_simple(e.source_port, e.target_port)
        self.update()
4.8 Como implementar as portas e o layout (layout.py)
Para o grafo ficar com a cara do SCIM, o layout precisa entregar posição de porta (port.x, port.y, port.dx, port.dy) e rotas por pontos (points). Não adianta só posicionar os nós e ligar centro-com-centro.
Você tem duas opções realistas:
1. Portar o Layout.js para Python (recomendado para fidelidade):
- O arquivo é JS puro, sem bibliotecas externas, ~1.100 linhas, e as funções são sequenciais e puras (recebem graph, mutam e passam para a próxima).
- Ordem de tradução sugerida:
- breakCycles (DFS com pilha explícita → reversed nas back edges);
- assignRanks (Kahn + maior caminho; puxar fontes para perto do consumidor; mainNode na última camada);
- insertDummies (nós fantasma de 0×0 por camada cruzada);
- orderLayers (ordem inicial DFS + barycenter sort estável + transpose de vizinhos; contar inversões com árvore de Fenwick — em Python são 25 linhas);
- assignPorts (agrupar arestas por itemId — ou por aresta para splitter/merger — ordenar grupos por barycenter dos vizinhos, distribuir nos slots disponíveis do edifício e calcular port.offset = -cross/2 + (index + 0.5) * cross / count);
- assignPositions (média ponderada dos vizinhos + regressão isotônica por pool adjacent violators com shift mínimo entre nós — ~30 linhas em Python);
- straightenChains e routeEdges (union-find por chave de porta para compartilhar track de canal) + toScreen (converter (a, c) para (x, y) conforme direction).
- Tudo isso roda rápido em Python puro (grafos de algumas centenas de nós levam milissegundos).
- Lembrete de licença: como o pacote é ISC, você pode portar o código desde que mantenha o cabeçalho de copyright/licença original nos arquivos derivados.
2. Usar networkx + Graphviz dot só para posição inicial (mais rápido, menos fiel):
- G = nx.DiGraph() para gerar o layout, mas não desenhe o networkx direto (o desenho padrão dele é um padrão de grafos matemáticos, sem relação com o design do SCIM).
- Use dot (rankdir=LR ou TB, splines=ortho) para posicionar os nós, e pós-processe você mesmo atribuindo as portas nas laterais dos nós e recalculando os vértices das polilinhas para terminarem nos seus in_ports/out_ports.
- Desvantagem para o Windows: precisa empacotar os binários do Graphviz (dot.exe + DLLs/plugins) junto no seu .exe, o que aumenta complexidade. Por isso, para um app Windows limpo, portar o layout próprio costuma compensar mais.
4.9 Imagens (ícones) no PySide6 — cache assíncrono como o SCIM
No SCIM, this.image(url) faz lazy-load e pede requestDraw no onload. No PySide6, faça o equivalente para não travar a UI baixando ícones:
- Mantenha self.pixmaps: dict[str, QPixmap] = {} no canvas.
- Para caminhos locais: QPixmap(resource_path(path)) direto (é instantâneo).
- Para URLs (https://satisfactory-calculator.com/...): use urllib.request ou requests numa QThreadPool (QRunnable) que emite um Signal(str, bytes) ao baixar; no slot da thread principal, carregue com pix.loadFromData(data), guarde em self.pixmaps[url] e chame self.update().
- Guarde em disco um cache persistente em %APPDATA%\SeuApp\icons (use QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)), nunca na pasta temporária do .exe.
5. Caminho D: App Windows em Python reutilizando o visual JS (fidelidade 100%)
Se o que você mais quer é exatamente o design e as features do SCIM (inclusive animações, oblique, A* de drag, LOD, etc.) num app Windows escrito em Python, você pode não reescrever o renderer.
Os 3 arquivos em src/Renderer/ (Renderer.js, Layout.js, Router.js) não dependem de nenhuma biblioteca externa nem do jQuery do SCIM — só usam document, canvas.getContext('2d') e ResizeObserver.
Com pywebview (ou QWebEngineView do PySide6):
1. Página local (planner.html): contém um <div id="network"> ocupando 100% da janela e carrega o Renderer.js (você remove a palavra export/import ou usa <script type="module"> via servidor local).
2. Python calcula os dados (seu solver em Python com scipy.optimize.linprog, leitura de JSON de receitas, etc.) e chama JS pela ponte nativa do WebView.
3. Exemplo com pywebview:
import webview

class Api:
    def __init__(self):
        self.window = None

    def render_plan(self, nodes: list, edges: list, direction: str = "RIGHT", edge_style: str = "orthogonal"):
        # Chamado pelo Python quando o usuario muda filtros no form Tk/Qt
        js = f"""
            window.renderer.setGraph(
                {webview.util.escape_json(nodes) if hasattr(webview, 'util') else __import__('json').dumps(nodes)},
                {__import__('json').dumps(edges)},
                {__import__('json').dumps(direction)},
                {__import__('json').dumps(edge_style)}
            );
            true;
        """
        self.window.evaluate_js(js)

api = Api()
window = webview.create_window(
    "Meu Production Planner",
    url="planner.html",
    js_api=api,
    width=1440, height=900,
)
api.window = window
webview.start()
E no planner.html basta instanciar e expor globalmente:
<div id="network" style="position:fixed; inset:0; background:#161b22;"></div>
<script type="module">
  import Renderer from './Renderer.js'; // ajuste os imports relativos de './Layout.js' e './Router.js'
  window.renderer = new Renderer(document.getElementById('network'), {
    buildings: window.BUILDINGS || {},
    items: window.ITEMS || {},
    language: 'pt-BR',
    onNodeClick: (data) => window.pywebview?.api.on_node_click(data)
  });
</script>
Vantagem: tudo que descrevi na seção 1 e 2 funciona sem adaptação nenhuma, inclusive para portar novas melhorias do autor depois.
Desvantagem: o instalador embute um runtime de WebView (no Windows 10/11 atuais o WebView2 já vem pré-instalado, então o .exe continua pequeno!). Em termos de engenharia de UI Windows em Python, essa abordagem híbrida é muito usada e muito sólida.
6. Empacotando para Windows (.exe) sem dores de cabeça
Baseado na documentação atual do PyInstaller:
1. Comece com --onedir, teste, e só depois faça --onefile:
python -m PyInstaller --noconfirm --clean --windowed --name MeuPlanner --onedir main.py
- --onedir abre muito mais rápido e é mais fácil de depurar (a pasta dist/MeuPlanner mostra todas as DLLs).
- --onefile gera um único .exe portátil, mas extrai tudo para %TEMP%\_MEIxxxx a cada abertura (abertura mais lenta, maior chance de antivírus reclamar).
2. Inclua assets (--add-data): no PyInstaller 6+, o separador : funciona em todos os sistemas (e ; continua aceito no Windows legado):
python -m PyInstaller --noconfirm --windowed --name MeuPlanner `
  --add-data "assets:assets" `
  --add-data "planner.html:." `
  --add-data "Renderer.js:." --add-data "Layout.js:." --add-data "Router.js:." `
  main.py
3. Ache os arquivos corretamente em runtime (resource_path): dentro de um bundle PyInstaller, os recursos embutidos ficam na pasta base do pacote (sys._MEIPASS em --onefile, ou a pasta do bundle _internal em versões recentes de --onedir). Não use os.getcwd() (muda conforme de onde o usuário abriu o app):
import sys
from pathlib import Path

def resource_path(rel: str) -> str:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / rel)
- Arquivos graváveis (configurações, último estado salvo, cache de ícones baixados) devem ir para %APPDATA%, nunca para dentro de resource_path().
4. Ícones de DPI no Windows: garanta que o PySide6 esteja numa versão atual (Qt6 já ativa High-DPI por padrão). Evite redimensionar fontes manualmente por QFont com pixelSize vs pointSize sem testar em 100% e 150% de escala do Windows — use QFont.setPointSizeF() para textos de UI e, no canvas do grafo, defina fontes proporcionais ao zoom (setPixelSize(int(round(base_px)))).
5. Formato de instalação profissional (opcional): se distribuir para usuários finais, --onedir + instalador Inno Setup (gratuito) dá atalho no Menu Iniciar, ícone na área de trabalho, desinstalador limpo e associação de arquivos .json de fábrica.
7. Referências que valem a leitura para implementar
- PySide6 QWidget + QPainter: documentação oficial do Qt for Python (doc.qt.io/qtforpython-6 → QPainter, QTransform, QPen [seção Dash Pattern / Dash Offset], QPainterPath).
- Exemplos oficiais do Qt (ótima base de código PySide6 real):
- Diagram Scene Example (example_widgets_graphicsview_diagramscene.html): mostra como criar nós customizados (QGraphicsItem) e setas entre portas.
- Elastic Nodes Example (example_widgets_graphicsview_elasticnodes.html): mostra zoom no cursor via wheelEvent (self.scale(...)), timer de física/layout (startTimer) e RenderHint.Antialiasing.
- Networkx viewer Example (example_external_networkx.html): mostra exatamente como desenhar um networkx.Graph dentro de um QGraphicsView com layout escolhido no Python.
- NodeGraphQt: se optar por um editor de grafo pronto em vez de canvas próprio (chantonic.com/NodeGraphQt). Permite customizar o desenho dos ports com painter_func.
- scipy.optimize.linprog (method 'highs'): para resolver o modelo de balanço de produção por minuto sem implementar Simplex.
- PyInstaller: pyinstaller.org/en/stable/usage.html e o tutorial pythonguis.com de empacotamento PySide6 no Windows (explica bem o ciclo --onedir → --onefile e resource_path).
Sugestão de ordem de implementação (MVP incremental)
1. Passo 1 (Canvas + Tema): QWidget com QPainter, pan/zoom no cursor, fit() e desenho de rounded_polyline + seta ancorada na porta. Dados mockados em Python.
2. Passo 2 (Design visual dos cards e ports): draw_node com cores THEME, overlays, bordas por nodeType/performanceColor, slots vazios vs com item, e draw_port_label (com readable_color).
3. Passo 3 (Features de foco): hover com highlighted/neighbours, dimming (0.15/0.35), QTimer condicional para a animação sólido/fluido, same_label_nearby e tooltip quando k < 0.45.
4. Passo 4 (Layout e portas): layout.py (ranks → dummies → ordem por barycenter → atribuição de portas → posições por molas + isotonic regression → rotas por canais). Aplicar LOD (textBoost, limites 0.12/0.15).
5. Passo 5 (Drag inteligente): route_between rápido + route_around (A*) ao soltar, grid pontilhado, snap de 32px e memória home.
6. Passo 6 (Integração e .exe): ligar seu solver (scipy.optimize.linprog numa thread), carregar dados de itens/ícones com cache em %APPDATA%, e empacotar com PyInstaller.