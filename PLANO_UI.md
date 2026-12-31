# Plano de melhorias da interface

Estado: **à espera de confirmação**. Nenhuma fase começou.

## Regras para todas as fases

- Uma fase de cada vez. No fim: testes, capturas, zip, e só avanço com o teu «ok».
- Usar os estilos e as cores do tema que já existem. Verificar em todos os temas e num tema de utilizador.
- Textos novos em PT, EN e ES.
- Não mudar os IDs da checklist nem a semântica da rede (regra do `AGENTS.md`).
- Testar a 1280×800 e 960×640, e com o texto a 100% e 150%.

## Já feito

- [x] Filtro da Planta.
- [x] Bordas de 2 px para 1 px.

## Fase 1: Outputs cortados

- [ ] Cada produto passa a ter duas linhas: ícone e nome; quantidade, «/min», Codex e Remover.
- [ ] «/min» nunca parte.

**Pronto quando:** não há corte nem scroll horizontal a 960 px, com texto a 150%.

## Fase 2: barras de scroll

- [ ] Barras finas, com as cores do tema, em todas as janelas (incluindo o menu do filtro e o Codex).

**Pronto quando:** se veem e se conseguem arrastar em todos os temas.

## Fase 3: Checklist, estrutura nova

- [ ] Barra de progresso geral e contador por grupo (ex.: `12/48`).
- [ ] Organizar por **andar** e, dentro dele, pela ordem de construção: Foundations, Extratores e máquinas, Splitters/mergers/junctions, Belts e pipes.
- [ ] Juntar passos iguais: `8× Constructor · Iron Rod · 93,75%`, que abre para ver cada um.
- [ ] Belts e pipes agrupados por material.
- [ ] Ícones de edifícios e materiais. Coordenadas em texto secundário.
- [ ] Um belt entre andares aparece no andar de onde sai, com a indicação do destino.

**Pronto quando:** um projeto já guardado abre com as mesmas caixas marcadas.

## Fase 4: Checklist, uso

- [ ] Marcar um grupo marca todos os passos (com estado parcial).
- [ ] «Esconder concluídos» e pesquisa.
- [ ] «Ver na Planta»: muda de andar e destaca a peça. Se o filtro a esconder, volta a mostrá-la.
- [ ] Painel com o total de materiais de construção.

**Pronto quando:** funciona nos modos Produtos e Energia, e por teclado.

## Fase 5: Grafo legível ao abrir

- [ ] Abrir num zoom legível, no início da cadeia.
- [ ] «Ajustar à janela» continua a mostrar tudo.

## Fase 6: topo numa só linha

- [ ] Menu «Definições» com tema, criar tema, língua e tamanho do texto.
- [ ] «Modo», «Nome» e os botões de ficheiro continuam visíveis.

## Fase 7: Resumo

- [ ] Esconder os cartões a zero (Pipeline Junctions, Power shards, Somersloops).
- [ ] Clock com o mesmo formato no Resumo, na Planta e na Checklist (máximo 2 casas).

## Fase 8: modo Energia

- [ ] Mesma moldura e disposição do painel esquerdo do modo Produtos.
- [ ] A barra de estado deixa de mostrar o estado do outro modo.

## Fase 9: botões «i»

- [ ] Depois do nome do campo, mais pequenos e discretos, ainda acessíveis por teclado.

## Fora do plano

- Codex: fica como está.
- Os 2 testes de ícones que falham sem `images/`: posso tratar disso à parte, se quiseres.

## Para confirmares

1. A ordem das fases serve? Proposta: a de cima.
2. Na Checklist, organizar por andar (proposta) ou por tipo de peça, como agora?
3. O «Exportar texto» deve seguir a organização nova? Proposta: sim, na fase 3.
