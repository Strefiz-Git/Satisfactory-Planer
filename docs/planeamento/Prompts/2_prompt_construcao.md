# Tarefa: construir a aplicação do planeador de fábricas de Satisfactory

Trabalha de forma autónoma, pela checklist, sem pedir confirmação a cada passo. Lê primeiro `docs/planeamento/pesquisa.md` e `data/README.md`.

## Dados (prontos e validados)
Recebes o projeto em zip. `data/` está pronto (jogo 1.2.6, 872 receitas), dividido em vários JSON.

NÃO cries, edites nem apagues nada em `data/`, `images/`, `scripts/` ou `.gitignore`. Não faças scraping, downloads de ícones nem commits.

A tua parte é só a aplicação, em `app/`, e os testes, em `tests/`. No fim, entrega essas pastas e os ficheiros novos da raiz.

- [ ] Começar em `data/index.json` e `data/README.md`
- [ ] Cada coleção tem `index.json` com `total`, `files` e `key_to_file`; ler também os ficheiros `.partN.json`
- [ ] Todo o acesso a dados passa por `app/data_loader.py`
- [ ] `images/` está vazia: ler `images/<ClassName>.png` e, se faltar, mostrar um ícone com o nome
- [ ] Se faltar um dado, anotar em `BUGS.md`; não o inventar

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
- Referência: https://satisfactory-calculator.com/en/planners/production e as capturas em `docs/planeamento/ImagesForReference/`
- Bastante parecido (separadores Outputs, Inputs, Options, cartões com imagem, painéis de resumo), com código próprio
- Python 3 e PySide6, tema escuro, português europeu, sem emojis
- Ficheiros pequenos: um módulo por responsabilidade, cerca de 300 linhas no máximo

## Fases (não avançar sem os testes passarem)
1. [ ] Cálculo de produção
2. [ ] Simulador de fluxo e depois o gerador de redes de splitters e mergers
3. [ ] Interface e grafo
4. [ ] Planta 2D e checklist de construção
5. [ ] .exe com PyInstaller (data/, images/, config.json e projects/ ao lado do .exe, sem ícones dentro) e README da app
O botão de importar o en-US.json só chama `scripts/satisfactory_data.py`; fica para o fim.
Se não conseguires gerar o .exe no teu ambiente, entrega o ficheiro .spec e os passos para Windows.

Código reutilizado só de projetos MIT (ex.: sf-balancer), mantendo o aviso de copyright.

## Testes de aceitação
- [ ] 3 x 5/min para 5 x 3/min
- [ ] 4 x 15/min para 5 x 12/min: qualquer rede exata que respeite a Mk (em Mk1: manifold, ou matriz com cada entrada dividida por 6 e 1 retorno)
- [ ] 10 Modular Frames/min: 240 minério, nenhum troço acima de 120 com Mk2
- [ ] 210 quartz/min em Silica e Quartz Crystal sem overclock
- [ ] Em todos: fluxo que entra = fluxo que sai em cada nó