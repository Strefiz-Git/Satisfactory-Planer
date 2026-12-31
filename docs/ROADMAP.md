# ROADMAP

Levantamento de 30/12/2026. **[V]** = confirmado a correr ou a ler o código neste levantamento.
**[R]** = reportado em `BUGS.md`, `TODO.md` ou `planeamento/`, não reconfirmado.

## Já feito

- Ícone da aplicação (`app/main.py`, `app/build.py`, `app/resources/`). [V]
- `README.md` dentro de `dist/` (copiado de `app/resources/README_dist.md`). [V]
- Barra de estado com a fase e a percentagem, e botão Cancelar. [V]
- Aviso «Ainda não desbloqueado» em belts, pipes e Smart Splitter. [V]
- Saltos nos cruzamentos, no Grafo e na Planta. [V]
- Temas (escuro por defeito e variantes) e editor de temas personalizados (`themes/*.json`). [V]
- i18n PT-PT, EN-US e Español, guardado em `config.json`, com `README_dist` nas três línguas
  e nomes do jogo em espanhol confirmados em `linguas/es-ES.json`. [V]

## P0 — Não perder trabalho

- [x] Checklist: o progresso perde-se quando o plano muda. De 10 para 11 Modular Frames/min
      sobrevive 1 de 229 passos. Os ids incluem número da peça, coordenadas e texto. [V]
- [x] Não há aviso de alterações por guardar em Novo, Abrir e ao fechar. [V]
- [x] Guardar substitui sem perguntar um projeto com o mesmo nome. [V]
- [x] «Exportar texto» não trata erros de escrita. [V]

## P1 — Entradas e mensagens

- [x] Taxa ou clock não numéricos mostram «Invalid literal for Fraction». [V]
- [x] Clock de node aceita 999 % sem aviso (o máximo do jogo é 250 %). [V]
- [x] Power shards dos extratores com clock acima de 100 % não são contados. [V]
- [x] Nodes insuficientes: a mensagem não diz qual recurso falta nem quanto. [V]
- [x] Depois de importar o `en-US.json` é preciso reiniciar a aplicação. [V]

## P2 — Grafo e Planta

- [x] Planta: limite de andares (incluindo 1 andar). [V]
- [x] Planta: limite de largura e comprimento, com erro claro se não couber. [V]
- [ ] Planta: zona Iron Ingot confusa. Causa e opções em «Mergers e zona Iron Ingot». [R]
- [ ] Grafo: mergers ligados pelo lado errado (1 no Heavy, 2 no Fused). Causa, reprodução
      e opções em «Mergers e zona Iron Ingot». [R]
- [ ] Grafo: no Heavy, cerca de 5 % dos cruzamentos sem salto por falta de espaço. [V]
- [ ] Redes muito grandes: o layout melhorou (Heavy 0,6 s; Turbo Motor 4 s), mas falta medir
      o desenho completo e os itens com mais de 5000 ligações. [V]

## P3 — Funcionalidades que faltam (ideias deste levantamento, por decidir)

- [ ] Produção de energia: geradores e respetivo combustível. Os dados já têm os edifícios,
      mas o plano só calcula o consumo. É a maior lacuna.
- [ ] Resíduos nucleares, para fechar as cadeias de Plutonium e Ficsonium.
- [ ] Rede elétrica: postes e cabos na checklist.
- [ ] Atalhos (Ctrl+S, Ctrl+O, Ctrl+N) e lista de projetos recentes. Atalhos: passam para a Fase 4 de UI (ver abaixo).
- [ ] Checklist: mostrar progresso (ex.: 40/229) e realçar na Planta a peça do passo escolhido.
      Ver `MELHORIAS_UX.md` (adiado).
- [x] Testes automáticos no GitHub Actions (`.github/workflows/tests.yml`). Falta confirmar a
      primeira execução no GitHub.

## P4 — Um dia

- [ ] Gerar blueprints (`.sbp`). Ver as notas no `TODO.md`.
- [ ] Bombas e altura nos fluidos; comprimentos reais de belts e lifts.

## Manutenção

- [ ] `BUGS.md`: notas sobre dados e limites por reconfirmar.
- [x] `AGENTS.md` preenchido; `IDEAS.md` removido (vazio). Estrutura do repo reorganizada em `docs/`/`tests/imagens/`/`tools/blueprint/`.

## UI (plano aprovado; uma fase de cada vez)

Revisto a 31/12/2026. Esta secção substitui o adiamento dos atalhos; o resto de `MELHORIAS_UX.md` continua adiado.

Plano detalhado: `docs/planeamento/melhorias_ui.md` (checklist por fases, ficheiros, riscos, dúvidas).
- [x] Fase 1: BUGS em 3 línguas (PT/EN/ES) + cópia para dist.
- [x] Fase 2: Options em grupos; largura×comprimento numa linha; comprimento "Automática".
- [x] Fase 3: painéis "i" (não modal) em Options/Outputs/Inputs/Energia. Entregue, aguarda aprovação.
- [x] Fase 4: auditoria/correções de acessibilidade + atalhos. Entregue, aguarda aprovação.
- [x] Fase 5: Codex (layout aprovado em `docs/planeamento/melhorias_ui.md`). Entregue, aguarda aprovação.

## Mergers e zona Iron Ingot (diagnóstico de 30/12/2026)

> Nota: o utilizador não confirmou visualmente este sintoma; o diagnóstico abaixo
> fica registado, mas não é uma tarefa autorizada sem nova confirmação.

**Reprodução:** em `Desc_ModularFrameHeavy_C` e `Desc_ModularFrameFused_C` a 10/min
(opções por omissão, vista Realista), abrir o Grafo «Para a direita» e procurar as
ligações em que o merger de destino fica à esquerda do nó que o alimenta. Medição
sobre o layout atual (`app/layout/graph_layout.py::_realistic_cards`): Heavy tem
4 ligações `merger → merger` e 23 `splitter → merger` com `col(destino) < col(origem)`;
Fused tem 5 e 35. No Modular Frame simples é 0 (as 21 cascatas de merger ficam
alinhadas na mesma coluna). O mesmo acontece em «Para baixo». O cálculo da rede
está correto (`simulator.check` não reporta erros): é um problema de desenho.

**Causa:** `rows()` (`app/layout/stages.py`) agrupa cada junção pelo nó de máquina/
entrada/saída mais próximo no mesmo ramo (`_nearest_machine`), e `_realistic_cards`
reparte as junções de cada grupo em 1 ou 2 colunas pela posição do alvo (`bases`).
Quando um material intermédio é usado por muitas receitas (Iron Ingot, Screws,
Coal, Concrete, Aluminum Casing), a árvore de mergers/splitters de `app/network/`
cria arestas entre junções de grupos diferentes. A ordem das colunas segue a ordem
dos grupos, não a topologia das arestas: um merger a jusante pode ficar à esquerda
do que o alimenta. Como `_route` força todas as entradas pela face esquerda
(`x1 > x0`), o cabo dá uma volta longa e parece entrar pelo lado errado.

**Protótipo parcial (não aplicado):** ordenar as junções de cada grupo pela
topologia das entradas (`near["back"]`) e obrigar a coluna de cada merger a ser ≥ à
dos seus produtores eliminou todas as ligações `merger → merger` para trás
(4 → 0 no Heavy, 5 → 0 no Fused) e passou os 76 testes de grafo/fluidos/pontes/
hover/large; ficam por resolver as 23/35 `splitter → merger` e por verificar
sobreposições e cruzamentos nas redes grandes. Só aplicar após decisão.

**Zona Iron Ingot na Planta:** os Smelters e os Constructors de Iron Plate/Rod
ficam em duas filas da mesma cor, com ligações horizontais longas (registo em
`planeamento/estado_fase4_2026-12-29.md`). Ligar os mergers em cadeia entre
vizinhos reduziria essas ligações, **mas muda a rede calculada** (que belt alimenta
cada merger e, por isso, o fluxo simulado). Opções:

1. **Só layout (recomendado):** aproximar no desenho as peças do mesmo material,
   na Planta e no Grafo, sem alterar a rede nem os ids da checklist.
2. **Mudança de semântica (só com decisão explícita):** gerar a cadeia de mergers
   por vizinhança física e revalidar simulador, checklist e testes.

## Produção de energia

> **Decisão do utilizador:** a app terá **dois modos separados e exclusivos** —
> `Produtos` (o modo actual, que continua por defeito e inalterado) e `Energia`
> (geradores + combustível). Os dois modos **nunca** são calculados nem misturados
> no mesmo plano, também para não pesar a app. Implementar primeiro o modo Energia
> de forma isolada, reutilizando a infraestrutura de rede/Planta/Checklist.

Valores validados para 1.2.x em `planeamento/energy_data.json` (MW, combustíveis,
consumos, água, resíduos, overclock, Somersloops e Alien Power Augmenter; frações
exatas `50/7` e `25/6` nas notas; todos os números, class names e fórmulas
confirmados na Satisfactory Wiki, SCIM, satisfactorycalculator.net v1.2.3.1 e,
em última instância, diretamente nos `.uasset` / `Docs.json` do build 1.2.6 via
FModel, com zero discrepâncias; propriedades e fórmulas oficiais nas notas do JSON).

Hoje o plano só soma o consumo (`plan.power` em MW). Os geradores já estão em
`data/buildings/` (`Build_GeneratorCoal_C`, `Build_GeneratorFuel_C`,
`Build_GeneratorNuclear_C`, `Build_GeneratorGeoThermal_C`,
`Build_GeneratorBiomass_Automated_C`), mas não entram no cálculo. Ordem proposta:

1. **Carvão e fuel** (tiers 3 e 6): cobrir os MW em falta com o menor número de
   geradores (clock até 250% com shards) e calcular combustível (Coal, Fuel,
   Turbo Fuel) e água necessários.
2. **Margem:** decidir se a UI mostra só o mínimo exato ou permite reserva
   configurável (ex.: «+N MW de margem» ou um gerador extra).
3. **Integração na rede:** o combustível e a água dos geradores passam a ser
   destinos em `planner.plan`, usando os mesmos belts/pipes/junções e entrando na
   Planta e na Checklist; sem isto o plano fica incompleto.
4. **Nuclear e resíduos:** fase seguinte, em conjunto com os resíduos de centrais
   nucleares (ver «Itens sem cadeia automática» em `BUGS.md`).
5. **Testes:** novos casos para consumo, clock, combustível e ausência de ciclos
   entre a fábrica e os geradores.
6. **Cena/grafo de Energia (nota do utilizador):** além do painel de resultados, o modo
   Energia deve ter um **gráfico / cena visual** (à semelhança do Grafo e da Planta do
   modo Produtos) com geradores, combustível, água e resíduos ligados num esquema que
   permita às pessoas organizarem-se e terem um plano/schema do que fazer/construir.

## Repositórios para acompanhar (referência)

Se precisarmos de comparar lógica que também usamos (cálculo de produção, redes de
belts/pipes, layout, etc.), vale a pena rever estes projetos antes de reinventar:

- https://github.com/lostgearstudios/satisfactory-planner
- Outros repos com lógica semelhante que aparecerem — ir acrescentando aqui.

Só consulta/ideias: não copiar código de licença incompatível nem descarregar de
`static.satisfactory-calculator.com` (`robots.txt: Disallow: /`).

## Por onde começar

1. Fazer commit e push, e confirmar que o workflow passa no GitHub.
2. Decidir o que fazer com os mergers (Heavy, Fused) e a zona Iron Ingot (P2).
3. Depois escolher a produção de energia (P3), a maior lacuna.

As restantes melhorias de `MELHORIAS_UX.md` continuam adiadas; o plano por fases está na secção «UI».
