# Tarefa: pesquisa para um planeador de fábricas de Satisfactory

Faz a pesquisa sozinho, do início ao fim, sem me fazer perguntas. Entrega um único ficheiro `pesquisa.md`.

## Regras
- Versão atual do jogo (indica qual é). Ignora informação de Early Access que tenha mudado.
- Fontes, por ordem: ficheiro `CommunityResources/Docs/en-US.json` do jogo, wiki oficial (satisfactory.wiki.gg), patch notes, código aberto.
- Cada facto com link. O que não confirmares fica marcado como NÃO CONFIRMADO.

## Checklist
- [ ] Splitter, Smart Splitter, Programmable Splitter: comportamento exato, incluindo saídas cheias, filtros, Overflow, e como se desbloqueiam
- [ ] Merger e Priority Merger: ordem de entrada e o que acontece quando uma belt satura
- [ ] Capacidade de belts, lifts e pipes por Mk, e respetivo desbloqueio
- [ ] Miners por Mk e pureza, extratores de água e petróleo, overclock e somersloops
- [ ] Todas as receitas (normais e alternativas), máquinas, consumo, tamanho e posição das portas
- [ ] Estrutura do en-US.json: como extrair itens, receitas, edifícios e desbloqueios
- [ ] Manifold vs load balancer; divisões por 5, 7 e outros números com loopback; capacidade necessária no troço do loopback
- [ ] Algoritmos para gerar redes de splitters e mergers com o mínimo de peças e sem exceder belts
- [ ] Algoritmos de disposição em grelha 2D e de desenho de belts com poucos cruzamentos
- [ ] Formato dos ficheiros .sav e .sbp e bibliotecas que os leem
- [ ] Como obter os ícones a partir da instalação do jogo, para uso pessoal
- [ ] Ferramentas existentes: satisfactory-calculator, satisfactorytools.com, sf-balancer (github.com/AdolfoCarneiro/sf-balancer), rebenitez1802/satisfactory-tools, satisfactory.gg/balancer. Para cada uma: o que faz, o que falta, licença, o que se pode reutilizar

## Formato
Resumo de uma página, depois uma secção por ponto, e no fim "Recomendações para a implementação".
