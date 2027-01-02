# Plano de melhorias da interface (Satisfactory-Planer)

**Estado:** Fase 1 aprovada. Fase 2 anulada: o utilizador prefere as barras de scroll anteriores. Fase 3 aprovada. Fase 4 aprovada. Fase 5 aprovada. Fase 10 aprovada. Fase 6 feita (2027-01-01), à espera do «ok»; menus simples (pedido do utilizador) e listas pendentes já sem nomes cortados. A seguir: 7, 8, 11, 9. Decisões: aceites as propostas da tabela «Decisões tuas».

Notas da Fase 1: além de `app/ui/outputs_tab.py`, mudou `scroll()` em `app/ui/widgets.py`; a lista impõe a largura mínima dos cartões, por isso o painel esquerdo alarga a 960 px com texto a 100% (294 para 342 px em PT). Testes: 332 passam, 2 falham em `tests/test_codex.py` (sem `images/`).

## 0. Regras para todas as fases

Valem para qualquer agente que trabalhe neste plano.

- Uma fase de cada vez. Só passo à seguinte com o teu «ok».
- Usar estilos e cores do tema que já existem, sem cores fixas. Os temas de utilizador têm de funcionar.
- Textos novos em PT, EN e ES (`app/locales/`).
- Não mudar IDs da checklist nem a semântica da rede (`AGENTS.md`).
- Não escrever em `data/` nem `images/`. Sem commits nem push sem pedires.
- Atualizar `README.md` e os três `README_dist` quando o comportamento mudar.
- Manter atualizado o **Estado** no topo deste ficheiro, para outro agente saber onde continuar.

### Entrega obrigatória de cada fase

**Antes de alterar:** tirar os PNGs do «antes».

**No fim da fase, entregar sempre:**

1. **Zip** `fase_N_nome.zip`, com os ficheiros alterados nessa fase e os caminhos do projeto, para extrair por cima. Indicar também ficheiros apagados ou renomeados.
2. **PNGs** `fase_N_antes_*.png` e `fase_N_depois_*.png`, como ficheiros separados, com o mesmo projeto, tamanho de janela, zoom e tema, para serem comparáveis. Temas: escuro, claro e um de utilizador.
3. **O que testar:** passos numerados e curtos, cada um com o que se deve ver se estiver certo. Incluir os comandos a correr.
4. **Resumo** do que mudou, resultado dos testes e o que não foi possível verificar.

**Depois parar** e esperar pelo «ok». Se for apontado um problema, corrigir e voltar a entregar tudo antes de avançar.

**Verificações de cada fase:** `pytest tests`; janela a 1280×800 e 960×640; texto a 100% e 150%; uso só com teclado; modos Produtos e Energia.

**Ponto de partida:** 332 testes passam e 2 falham em `tests/test_codex.py` por não existir `images/`.

**Já feito:** filtro da Planta; bordas de 2 px para 1 px (o Qt não desenha 1,3 px).

---

## Fase 1: lista de Outputs cortada (bug)

**Problema:** cada produto está numa só linha. A 1280 px o «Remover» fica cortado, a 960 px desaparece, «/ min» parte em duas linhas e surge scroll horizontal.

**Mudanças** (`app/ui/outputs_tab.py`):
- Cartão em duas linhas: (1) ícone e nome; (2) quantidade, «/min», Codex, Remover.
- Nomes longos passam para a linha seguinte, sem alargar o cartão.
- Os cabeçalhos «Produto» e «Quantidade por minuto» ficam alinhados com o cartão novo.
- A ordem do Tab e o modo inverso mantêm-se.

**Pronto quando:** a 960 px e texto a 150% os dois botões veem-se inteiros, sem scroll horizontal.

## Fase 2: barras de scroll

**Problema:** não têm estilo no tema; aparecem com contornos claros e destoam.

**Mudanças** (`app/ui/theme.py`):
- Regra única para barras verticais e horizontais: finas (cerca de 10 px), sem setas, pega arredondada com as cores de borda e de destaque do tema.
- Aplica-se a painéis, Grafo, Planta, Codex, Checklist, diálogos e menu do filtro.

**Pronto quando:** se veem e arrastam em todos os temas; a roda do rato e o teclado funcionam como antes.

## Fase 3: Checklist, estrutura nova

**Problema:** lista corrida com dezenas de linhas quase iguais, sem progresso, sem ícones, andares misturados dentro de cada tipo.

**Aspeto proposto:**

    Progresso  ███████░░░░░░  48 / 212 (23%)
    ▾ Andar 1                                        30 / 96
      ▾ Foundations                                    1 / 1
      ▾ Máquinas                                       8 / 13
        ▸ [ícone] 8× Constructor · Iron Rod · 93,75%   4 / 8
        ▸ [ícone] 4× Smelter · Iron Ingot · 93,75%     4 / 4
      ▸ Splitters e mergers                           12 / 40
      ▸ Belts e pipes (por material)                   9 / 42
    ▸ Andar 2                                        18 / 116

**Mudanças:**
- Organização: andar → categoria (Foundations, Extratores, Máquinas, Splitters e mergers, Pipeline Junctions, Belts e pipes) → grupo → passo.
- Grupo de máquinas: mesmo edifício, receita e clock. Belts e pipes: mesmo material.
- Cada passo mostra o número (`#23`) e, em texto secundário, a posição (`x 6 m, y 63 m`).
- Um belt entre andares aparece no andar de partida, com «sobe/desce para o andar N».
- Grupos concluídos ficam recolhidos e esbatidos. Abre o primeiro grupo por fazer.
- Ao recalcular ou mudar de tema, mantém-se o que estava aberto e a posição do scroll.

**Ficheiros:** `app/checklist.py` (guarda andar, edifício e material de cada passo à parte), `app/ui/checklist_view.py`, `app/export_text.py`.

**Cuidado:** os IDs e o texto em português de cada passo não mudam, porque os projetos antigos dependem deles.

**Pronto quando:** um projeto guardado antes abre com exatamente as mesmas caixas marcadas; `tests/test_checklist_ids.py` passa; há testes novos para o agrupamento e a contagem.

## Fase 4: Checklist, uso

**Mudanças:**
- Marcar um grupo, categoria ou andar marca tudo o que está dentro; fica em estado parcial se só parte estiver feita.
- Ao marcar vários de uma vez (mais de 10), há «Anular».
- «Esconder concluídos».
- Pesquisa por máquina, material ou número.
- «Ver na Planta» (botão e tecla Enter): abre a Planta no andar certo, centra e destaca a peça. Se o filtro a esconder, volta a mostrar esse material.
- Painel recolhível com os materiais de construção totais (já calculados pela app).

**Pronto quando:** funciona nos modos Produtos e Energia, com rato e teclado, e marcar uma categoria grande não bloqueia a janela.

## Fase 5: Grafo legível ao abrir

**Problema:** um grafo largo abre ajustado à janela e não se lê nada.

**Mudanças** (`app/ui/graph_view.py`, `canvas.py`):
- Ao calcular, abrir com um zoom mínimo legível (a afinar nas capturas), no início da cadeia: à esquerda ou em cima, conforme a direção.
- Grafos pequenos continuam a caber inteiros.
- «Ajustar à janela» e a tecla 0 continuam a mostrar tudo.
- Exportar PNG continua a exportar o grafo inteiro.

**Pronto quando:** o exemplo Rotor + Plastic abre com os nomes legíveis.

## Fase 6: topo numa só linha

**Problema:** duas barras, com opções que raramente se mudam a ocupar uma inteira.

**Mudanças** (`app/ui/main_window.py`, `theme_actions.py`):
- Menu «Definições»: Tema, Criar tema…, Língua, Tamanho do texto.
- Visíveis: Novo, Abrir, Guardar, Exportar PNG, Exportar texto, Predefinições, Nome, Modo, Atalhos, Definições.
- A 960 px, o que não couber vai para o menu «»» da barra.

**Pronto quando:** tudo continua acessível por teclado e os atalhos não mudam.

## Fase 7: Resumo e números

**Mudanças** (`app/ui/summary_view.py`, `app/formatting.py`):
- Esconder os cartões Pipeline Junctions, Power shards e Somersloops quando são zero.
- Clock com no máximo 2 casas no Resumo, Checklist e Exportar texto (89,29%); o valor exato fica na dica. A Planta e o Grafo já usam 1 casa nos cartões.
- A formatação nova é só para mostrar, para não afetar os IDs antigos da checklist.

**Pronto quando:** os cálculos não mudam, só a apresentação.

## Fase 8: modo Energia

**Problema:** o painel esquerdo não tem a moldura nem a disposição do modo Produtos.

**Mudanças** (`app/ui/energy_panel.py`):
- Mesma moldura, margens e posição do «Calcular» (em baixo).
- Aviso «Carrega em Calcular» junto do botão.
- Ao mudar de modo, limpar a mensagem temporária da barra de estado.

**Pronto quando:** alternar entre modos não faz saltar o botão «Calcular» nem a divisão dos painéis.

## Fase 9: botões «i»

**Problema:** um círculo grande antes de cada campo compete com os nomes.

**Mudanças** (`app/ui/option_help.py`, `theme.py`):
- «i» depois do nome, mais pequeno e discreto; realça com rato ou foco.
- Área de clique de pelo menos 24 px; Espaço, Enter, Esc e F1 como agora.

**Pronto quando:** os nomes ficam alinhados à esquerda em Outputs, Inputs, Options e Energia.

---

## Decisões depois das maquetas (2027-01-01)

Aprovado o que está nas imagens «agora / proposta», com estas notas:

- **Fase 6:** menus simples, iguais ao resto da app, sem enfeites; nada de listas estreitas a cortar palavras. «Modo» no início, «Exportar» agrupado, «Predefinições» dentro de «Definições», «Nome» elástico. «Definições» fica junto do «Exportar», à esquerda do nome: o menu abre por baixo do botão e os submenus à direita.
- **Fase 7:** não arredondar os clocks; ficam as 4 casas, como no jogo. Esconder os cartões a zero e acabar com o scroll horizontal do Resumo a 960 px.
- **Fase 9:** os «i» ficam sempre o mais à direita possível, em todos os campos.
- **Fase 10 (nova):** aviso de resultados desatualizados junto do «Calcular».
- **Fase 11 (nova):** a Planta abre legível, como o Grafo.

---

## Fora do plano

- Codex: fica como está.
- Os 2 testes de ícones que falham no CI: posso fazê-los saltar quando não há `images/`.

## Decisões tuas

| # | Pergunta | Proposta (usada se disseres só «ok») |
|---|----------|--------------------------------------|
| 1 | Ordem das fases? | 1 a 9 |
| 2 | Checklist por andar ou por tipo? | Por andar |
| 3 | Exportar texto segue a organização nova? | Sim, na fase 3 |
| 4 | Progresso da Checklist conta todos os passos por igual? | Sim |
| 5 | Os 2 testes de ícones? | Ficam de fora |