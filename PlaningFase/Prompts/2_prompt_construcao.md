# Tarefa: construir a aplicação do planeador de fábricas de Satisfactory

Trabalha de forma autónoma, pela checklist, sem pedir confirmação a cada passo. Lê primeiro `PlaningFase/pesquisa.md` e `data/README.md`.

## Divisão de trabalho (obrigatória)
Outra IA está, ao mesmo tempo, a tratar dos dados no mesmo repositório.

NÃO cries, edites, movas nem apagues nada em:
- `data/`, `images/`, `scripts/`, `.gitignore`

NÃO faças: extração do en-US.json, scraping, download ou extração de ícones, fragmentação de ficheiros, commits.

A tua parte é só a aplicação, em `app/`, e os testes, em `tests/`.

## Como consumir os dados
- `data/` está a ser dividido em vários ficheiros (pastas recipes, items, buildings, unlocks). Lê o formato em `data/README.md`.
- [ ] Todo o acesso a dados passa por um único módulo `app/data_loader.py`
- [ ] Enquanto o formato não estabilizar, testa com dados mínimos em `tests/fixtures/`
- [ ] Antes da fase 3, reler `data/README.md` e ligar os dados reais
- [ ] Imagens: ler `images/<ClassName>.png`; se faltar, mostrar um ícone com o nome
- [ ] Se faltar um dado, anota em `BUGS.md`; não o inventes nem corrijas `data/`

## O problema a resolver
Os planeadores atuais mostram divisões abstratas, como um splitter a dividir 15/min em 12 e 3. No jogo isso não existe. Quero um plano que eu consiga construir peça por peça.

## Regras do jogo
- Splitter: 1 entrada, até 3 saídas, divisão igual pelas ligadas; se uma enche, o excesso vai para as outras.
- Smart/Programmable Splitter filtram itens e fazem overflow. Não definem quantidades.
- Merger: até 3 entradas, 1 saída, soma.
- Belts: Mk1 60, Mk2 120, Mk3 270, Mk4 480, Mk5 780, Mk6 1200 por minuto. Nenhum troço pode exceder a Mk escolhida.
- Loopback: 1 para 5 divide por 6 e devolve uma saída.

## Funcionalidades
- [ ] Vários produtos alvo com /min; modo inverso a partir dos nodes disponíveis
- [ ] Nodes um a um: recurso, pureza, Mk do miner, clock
- [ ] Desbloqueios: tier, belts, pipes, splitters especiais, receitas alternativas
- [ ] Power shards, somersloops, sem overclock, preferir outputs inteiros, multiplicadores de custo e energia
- [ ] Otimizar por recursos, máquinas, energia ou menos splitters
- [ ] Manifold (por omissão) ou balancer exato
- [ ] Grafo com cada splitter, merger e máquina, e o /min em cada belt
- [ ] Planta 2D em foundations, com andares e poucos cruzamentos
- [ ] Checklist de construção com caixas guardadas, materiais, energia, clocks e avisos
- [ ] Guardar e abrir projetos em `projects/`; exportar PNG e texto

## Aspeto
- Referência: https://satisfactory-calculator.com/en/planners/production e as capturas em `PlaningFase/ImagesForReference/`
- Bastante parecido (separadores Outputs, Inputs, Options, cartões com imagem, painéis de resumo), com código próprio
- Python 3 e PySide6, tema escuro, português europeu, sem emojis
- Ficheiros pequenos: um módulo por responsabilidade, cerca de 300 linhas no máximo

## Fases (não avançar sem os testes passarem)
1. [ ] Cálculo de produção
2. [ ] Simulador de fluxo e depois o gerador de redes de splitters e mergers
3. [ ] Interface e grafo
4. [ ] Planta 2D e checklist de construção
5. [ ] .exe com PyInstaller (data/, images/, config.json e projects/ ao lado do .exe, sem ícones dentro) e README da app
O botão de importar o en-US.json só chama o script existente; fica para o fim.

Código reutilizado só de projetos MIT (ex.: sf-balancer), mantendo o aviso de copyright.

## Testes de aceitação
- [ ] 3 x 5/min para 5 x 3/min
- [ ] 4 x 15/min para 5 x 12/min: qualquer rede exata que respeite a Mk (em Mk1: manifold, ou matriz com cada entrada dividida por 6 e 1 retorno)
- [ ] 10 Modular Frames/min: 240 minério, nenhum troço acima de 120 com Mk2
- [ ] 210 quartz/min em Silica e Quartz Crystal sem overclock
- [ ] Em todos: fluxo que entra = fluxo que sai em cada nó