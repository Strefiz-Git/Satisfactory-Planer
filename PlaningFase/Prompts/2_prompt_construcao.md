# Tarefa: criar um planeador de fábricas de Satisfactory para Windows

Trabalha de forma autónoma, pela checklist, sem pedir confirmação a cada passo. Lê primeiro `pesquisa.md`, se existir. Não inventes dados do jogo.

## O problema a resolver
Os planeadores atuais mostram divisões abstratas, como um splitter a dividir 15/min em 12 e 3. No jogo isso não existe. Quero um plano que eu consiga construir peça por peça.

## Regras do jogo (obrigatórias)
- Splitter: 1 entrada, até 3 saídas, divisão igual pelas ligadas; se uma enche, o excesso vai para as outras.
- Smart/Programmable Splitter filtram itens e fazem overflow. Não definem quantidades.
- Merger: até 3 entradas, 1 saída, soma.
- Belts: Mk1 60, Mk2 120, Mk3 270, Mk4 480, Mk5 780, Mk6 1200 por minuto. Nenhum troço pode exceder a Mk escolhida.
- Divisões como 1 para 5: dividir por 6 e devolver uma saída (ex.: 60/min precisa de 72/min no troço após o retorno).

## Entradas do utilizador
- [ ] Vários produtos alvo, com /min
- [ ] Modo inverso: dados os nodes disponíveis, calcular o máximo produzível
- [ ] Lista de nodes: recurso, pureza, Mk do miner (um a um, não um valor global)
- [ ] O que está desbloqueado: tier/milestones, Mk de belt e pipe, smart, programmable, priority merger, receitas alternativas
- [ ] Power shards, somersloops, opção "sem overclock", opção "preferir outputs inteiros"
- [ ] Multiplicadores de custo e de energia
- [ ] Otimizar por: menos recursos, menos máquinas, menos energia ou menos splitters
- [ ] Modo de distribuição: manifold (por omissão) ou balancer exato
- [ ] Reutilizar edifícios, direção do grafo, estilo das ligações, vista simples ou realista

## Saídas
- [ ] Grafo com cada splitter, merger e máquina, e o /min real em cada belt
- [ ] Vista 2D de cima em foundations, com zoom, andares e poucos cruzamentos
- [ ] Checklist de construção passo a passo, com caixas que ficam guardadas
- [ ] Material total de construção, energia, clock de cada máquina
- [ ] Avisos: belt excedida, falta de minério, sobras, peça ainda não desbloqueada
- [ ] Exportar PNG e checklist em texto; guardar e abrir projetos

## Técnica
- Python 3 e PySide6; empacotar em .exe com PyInstaller.
- Na mesma pasta do .exe: `config.json`, `data/` (itens, receitas, edifícios), `images/` (nome = classe do jogo), `projects/`.
- Botão para importar `CommunityResources/Docs/en-US.json` e gerar `data/`.
- Se faltar uma imagem, mostrar um ícone com o nome. Não falhar.
- Interface em português europeu, tema escuro, sem emojis.

## Fases (não avançar sem os testes passarem)
1. [ ] Importar dados e calcular produção
2. [ ] Gerar redes de splitters e mergers, com testes
3. [ ] Interface e grafo
4. [ ] Vista 2D e checklist de construção
5. [ ] Gerar o .exe e um README
Depois, opcional: ler o .sav para saber o que está desbloqueado; usar blueprints próprias.

## Testes de aceitação
- [ ] 3 x 5/min para 5 x 3/min
- [ ] 4 x 15/min para 5 x 12/min, com belts Mk1 (manifold) e Mk2 (balancer)
- [ ] 10 Modular Frames/min: 240 minério, nenhum troço acima de 120 com Mk2
- [ ] 210 quartz/min em Silica e Quartz Crystal sem overclock
- [ ] Em todos: fluxo que entra = fluxo que sai em cada nó

## Imagens (PNG)
Fontes a usar:
- https://satisfactory-calculator.com/en/buildings
- https://satisfactory-calculator.com/en/architecture
- https://satisfactory-calculator.com/en/structures
- https://satisfactory-calculator.com/en/items
- https://satisfactory-calculator.com/en/tools
- https://satisfactory-calculator.com/en/vehicles
- https://satisfactory-calculator.com/en/fauna
- https://satisfactory-calculator.com/en/statues
- https://satisfactory-calculator.com/en/ficsmas

- [ ] Script que descarrega cada PNG uma só vez para `images/`, com pausas entre pedidos, para uso pessoal
- [ ] Respeitar o robots.txt e os termos do site; se não permitir, avisar e usar os ícones da instalação do jogo
- [ ] Gerar um ficheiro que liga cada classe do jogo ao nome da imagem e listar as que faltam

## Referência visual e de informação
Base: https://satisfactory-calculator.com/en/planners/production
- [ ] Abrir a página e registar o que mostra: separadores Outputs, Inputs e Options, cartões de máquina com imagem, /min em cada ligação e os painéis de resumo
- [ ] Ficar bastante parecido no aspeto e nas informações, com código próprio
- [ ] Única diferença de fundo: nada de splitters abstratos; cada splitter e merger segue as regras do jogo
