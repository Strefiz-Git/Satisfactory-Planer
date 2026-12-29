A feature de hover no SCIM é toda local ao renderer Canvas (src/Renderer/Renderer.js). Não há CSS :hover nem biblioteca de grafo: o renderer deteta qual nó está sob o cursor, guarda esse nó em estado (this.hovered) e, no próximo desenho, recalcula o destaque de arestas/nós/rótulos.
1) Como o hover é detetado
Coordenadas do ponteiro
Os eventos usam Pointer Events (pointerdown/move/up/leave/cancel) + wheel + dblclick.
A posição local no canvas é calculada assim:
const rect = this.canvas.getBoundingClientRect();
return { x: e.clientX - rect.left, y: e.clientY - rect.top };
Ou seja, o hover trabalha em pixels do elemento canvas (espaço de ecrã do componente), não em coordenadas do mundo do grafo.
Hit-test (qual nó está por baixo)
nodeAt(screenX, screenY) faz:
1. Se não há layout, devolve null.
2. Converte ecrã → mundo com a câmara atual:
- toWorld: x = (screenX - this.view.x) / this.view.k, y = (screenY - this.view.y) / this.view.k
- Isto faz o hover funcionar corretamente com pan e zoom.
3. Percorre layout.nodes de trás para a frente (for (i = length-1; i >= 0; i--)).
4. Devolve o primeiro nó cuja caixa retangular contém o ponto:
- x >= node.x && x <= node.x + node.width && y >= node.y && y <= node.y + node.height
Percorrer de trás para a frente é importante: os nós são desenhados pela ordem do array (os últimos ficam por cima), portanto o hit-test devolve o nó visualmente superior.
Nota: o teste é pela caixa do card (retângulo do nó). Não há hit-test separado por porta. Isto vale igual para productionBuilding, merger, splitter, item, etc., porque todos estão em layout.nodes.
2) Máquina de estados do ponteiro (quando o hover muda)
O estado relevante:
- this.hovered = nó sob o rato (ou null)
- pointers (Map de ponteiros ativos) e gesture (pan/drag/pinch)
- this.canvas.style.cursor
Caso A — mover o rato sem botão pressionado (hover puro)
No pointermove, se o pointerId não está no pointers (não há gesto ativo capturado):
const node = this.nodeAt(point.x, point.y);
if (node !== this.hovered) {
    this.hovered = node;
    this.canvas.style.cursor = (node !== null) ? 'pointer' : 'grab';
    this.requestDraw();
}
- Só atualiza quando o alvo muda (evita redesenhos desnecessários).
- Cursor:
- sobre nó → pointer
- fora de nó → grab
- Pede redesenho (requestDraw() é limitado por requestAnimationFrame, coalescendo eventos).
Caso B — pointerdown (começar clique/arrasto)
No primeiro ponteiro:
- faz hit-test do nó;
- cria gesture com start/last/moved/node/origin;
- se caiu num nó: this.hovered = node (o nó fica destacado imediatamente);
- cursor:
- nó → move (preparado para arrastar)
- vazio → grabbing (preparado para pan)
Durante o movimento com ponteiro ativo, o código segue o ramo de gesto (pan/drag/pinch), não o ramo de “hover only”. Por isso o destaque não “salta” para outros nós a meio de um drag; fica ancorado ao gesto iniciado.
Caso C — pointerleave
if (this.hovered !== null && pointers.size === 0) {
    this.hovered = null;
    this.requestDraw();
}
Só limpa o hover quando não há ponteiros ativos (não interfere durante gestos).
Caso D — fim do gesto (pointerup/pointercancel)
- se não houve movimento, trata como clique (click(nodeAt(point)));
- quando já não há ponteiros, repõe cursor = 'grab' e limpa estado de drag;
- não faz uma lógica especial de “recalcular hover aqui”; o próximo pointermove (hover-only) volta a atualizar hovered.
3) O que o hover muda no desenho (o efeito visual)
O trabalho acontece em draw(). Quando this.hovered existe, o renderer calcula dois conjuntos:
const highlighted = (this.hovered !== null) ? new Set(this.edgesByNode.get(this.hovered.id)) : null;
const neighbours  = (this.hovered !== null) ? new Set([...highlighted].flatMap(edge => [edge.source, edge.target])) : null;
- edgesByNode foi construído no setGraph() (cada nó conhece as arestas onde é source ou target).
- highlighted = todas as ligações diretas do nó (entradas + saídas).
- neighbours = IDs dos nós ligados por essas arestas (inclui o próprio nó hovered, porque ele é source/target dessas arestas).
3.1 Arestas (2 passagens)
Passagem 1 — contexto apagado:
- percorre todas as arestas;
- salta as que estão em highlighted (ficam para a 2ª passagem) e as que estão fora do ecrã (culling por bounds);
- desenha as restantes com:
- alpha = (highlighted !== null) ? 0.15 : 1
- widthFactor = 1
Ou seja: se há hover, tudo o que não está ligado ao nó fica a 15% de opacidade (quase fantasma). Sem hover, tudo normal.
Passagem 2 — ligações do nó em foco (por cima):
- se há highlighted, desenha essas arestas com:
- alpha = 1
- widthFactor = 1.8 (mais grossas)
- animated = this.animate (animação ligada, salvo prefers-reduced-motion)
Desenhar por cima garante que as ligações do nó nunca ficam escondidas por outras linhas.
3.2 Nós (dimming por vizinhança)
Para cada nó visível:
ctx.globalAlpha = (neighbours === null || neighbours.has(node.id) || node === this.hovered) ? 1 : 0.35;
this.drawNode(node, k);
Depois repõe globalAlpha = 1.
- Sem hover: todos a 100%.
- Com hover: o nó hovered e os vizinhos diretos ficam a 100%; os restantes ficam a 35%.
- O nó não “desaparece”, apenas perde protagonismo (mantém contexto espacial).
3.3 Etiquetas das portas (menos ruído durante hover)
As etiquetas são desenhadas no fim (para nunca ficarem por baixo das linhas). Com hover ativo:
- o renderer calcula uma margem visível expandida (porque os textos crescem quando se afasta o zoom);
- salta nós que não são vizinhos nem o hovered (if (neighbours !== null && neighbours.has(node.id) === false && node !== this.hovered) continue;);
- portas de entrada com arestas: desenha etiqueta;
- portas de saída: só desenha se
- sameLabelNearby(port) === false ou
- a aresta dessa porta está destacada (highlighted?.has(...) === true)
O detalhe importante: sameLabelNearby() esconde o rótulo de saída quando há 1 única linha curta (< 700px) entre uma saída e uma entrada com o mesmo item/quantidade (evita repetir o mesmo texto nas duas pontas). Mas, se essa linha estiver destacada pelo hover, o rótulo volta a aparecer — útil para ler o fluxo exato da ligação em foco.
4) A animação das arestas em hover (e o que significa)
drawEdge(...) desenha a linha base (polilinha ortogonal com cantos arredondados) e a seta. A seta é posicionada para a ponta encostar na borda do círculo da porta (tip recua slot), e a linha para antes da cabeça da seta.
Quando animated === true:
- obtém o item da aresta (this.items[edge.data.itemId]);
- decide se é fluido: category === 'liquid' || category === 'gas';
- escolhe o padrão:
- fluido → dash [16, 10], traço mais fino (lineWidth * 0.45) = aspeto de “fluxo/tubo”;
- sólido → dash [1, 17] com lineCap = 'round', traço mais “cheio” (lineWidth * 0.8) = “contas” a andar na correia;
- cor da animação: branco semitransparente rgba(255,255,255,0.8);
- movimento: lineDashOffset = -((performance.now() / 1000) * 48) % (dash[0] + dash[1])
- isto dá ~48 unidades de mundo/segundo no sentido da seta.
Loop contínuo só durante hover
No fim de draw():
if (highlighted !== null && this.animate) {
    this.requestDraw();
}
Enquanto houver um nó hovered (e animações permitidas), o renderer agenda novo frame continuamente. Assim o performance.now() faz o traço “andar”. Quando o hover sai (pointerleave põe hovered = null) e não há outra razão para redesenhar, o loop para — poupando CPU/GPU.
Se o utilizador tiver prefers-reduced-motion: reduce, this.animate fica false: o destaque (dimming + espessura) mantém-se, mas sem movimento.
5) Tooltip quando está muito afastado (zoom out)
O rótulo interno do card só é desenhado quando k >= 0.12 e o nó não é logístico. Para não perder identificação ao afastar:
if (this.hovered !== null && k < 0.45) {
    this.drawTooltip(this.hovered);
}
drawTooltip:
- muda para transform de ecrã (setTransform(ratio,0,0,ratio,0,0)), logo o tooltip não escala com o mundo;
- mede linhas de node.data.label;
- posiciona abaixo do nó hovered, centrado, e faz clamp para ficar dentro da área visível do container;
- desenha caixa arredondada com fundo THEME.labelBackground e texto (1ª linha branca, restantes muted).
Isto é especialmente útil em grafos grandes e também em mergers/splitters (pequenos, sem label textual no card).
6) O que isto significa na prática para máquina vs splitter/merger
O mecanismo é o mesmo, mas o efeito é muito informativo:
- Máquina (productionBuilding): destaca todas as belts de entrada/saída da receita; vês imediatamente de onde vêm os insumos e para onde vai a produção, mesmo num grafo denso. O card e os vizinhos ficam nítidos; o resto apaga para 35%/15%.
- Splitter: destaca a 1 entrada e as (até 3) saídas; consegues seguir visualmente a divisão de uma belt em ramos. Como o splitter é pequeno (96×96) e portas de 7px, o dimming + animação tornam o ramo óbvio.
- Merger: o inverso (várias entradas → 1 saída).
Em todos os casos, como as etiquetas de nós não-relacionados são suprimidas durante o hover e as linhas não-relacionadas ficam a 15%, o caminho local “acende” sem precisares de mexer no layout. Clicar num nó é uma ação separada (toggle de wasClicked/overlay verde), mas o pointerdown já ativa o hover desse nó antes do clique ser confirmado no pointerup.