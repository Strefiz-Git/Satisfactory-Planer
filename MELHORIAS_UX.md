# Plano de melhoria da interface (adiado)

Análise de 30/12/2026. **Nada disto está implementado.** Fica para mais tarde, por decisão do utilizador.

## Como foi visto

- App a correr em Linux, sem ecrã (`QT_QPA_PLATFORM=offscreen`), tema Escuro, PT-PT, a 1400×900 e 1280×680.
- Plano de exemplo: 10 Modular Frame/min + 30 Cable/min; nodes de Iron Ore (puro, Mk2) e Copper Ore (normal, Mk1); 37 máquinas, 4 andares.
- Ícones de `imagesForAgentTests/`, copiados para uma pasta temporária (nunca para `images/`).
  Os edifícios precisam de uma cópia `Desc_X.png` -> `Build_X.png`. Sem ícone aparecem iniciais (ex.: Cable).
- Antes de capturar, processar os eventos várias vezes: uma captura imediata mostrou o Resumo
  esmagado, o que era **falso alarme** (com o layout assente faz scroll bem).

Três olhares: **programador** (estado, erros, atalhos), **designer** (hierarquia e convenções),
**utilizador** (o que se clica mais e onde está).

**Não visto:** editor de temas, Predefinições e restantes diálogos, temas claros, EN/ES em janela
pequena, modo inverso, planos com fluidos, Windows.

## O que manter

Configuração à esquerda, resultados à direita, um só botão principal (Calcular), botões «i»
(o texto explica bem), destaque da cadeia ao passar o rato.

## Problemas

### Geral

| # | Problema | Onde mexer |
|---|---|---|
| G1 | Depois de calcular, mudar produtos, nodes ou options não avisa que os resultados ficaram **desatualizados**. Risco: construir pelo plano antigo. É o mais importante. | `ui/main_window.py` |
| G2 | Sem atalhos (Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Enter). | `ui/main_window.py` |
| G3 | O título não mostra o nome do projeto nem «por guardar». | `ui/main_window.py`, `ui/unsaved.py` |
| G4 | A barra mistura ficheiro, exportações, nome e preferências raras (tema, língua, predefinições) com o mesmo peso. | `ui/main_window.py`, `ui/theme_actions.py` |
| G5 | Em PT-PT os separadores continuam «Outputs / Inputs / Options». | `locales/`, `ui/main_window.py` (e textos que citam «Options») |
| G6 | Os ícones recortados não são quadrados: linhas do Resumo com alturas diferentes e nomes desalinhados no seletor de itens. | `ui/icons.py` (`trim` + `KeepAspectRatio`) |

### Produtos, Recursos e Options

| # | Problema |
|---|---|
| O1 | «Adicionar produto» (e «Adicionar node») fica no fundo do painel, longe de onde se começa; a app vazia é quase só espaço. |
| O2 | No seletor de itens, Enter na pesquisa não escolhe o único ou primeiro resultado (`ui/item_picker.py`). |
| O3 | Options: cerca de 16 campos seguidos, sem grupos. |
| O4 | A lista de receitas alternativas mostra só 4 linhas e não diz quantas estão ativas. |
| O5 | «Importar en-US.json» é uma ação rara, no meio das opções do projeto. |
| O6 | «Sem overclock» anula os power shards sem sinal no campo (só a ajuda o diz). |

### Resultados

| # | Problema |
|---|---|
| R1 | Resumo: nome numa ponta, valor na outra. |
| R2 | Resumo: cartões a zero (Junctions, shards, somersloops) ocupam espaço. |
| R3 | Grafo: num plano grande abre com a primeira máquina **cortada à esquerda** e um grande vazio em baixo (`ui/graph_view.py`, fim do desenho: escala 0,75 e `centerOn(x + 400)`; o separador pode ainda estar escondido). Confirmar no Windows. |
| R4 | Grafo: ícones das máquinas minúsculos dentro dos cartões. |
| R5 | Grafo: «Ajustar à janela» num plano grande fica ilegível; faltam botões de zoom e pesquisa de item. |
| R6 | Planta: máquinas iguais com receitas diferentes (Smelter de cobre e de ferro) só se distinguem com o rato. |
| R7 | Planta: legenda pequena, dentro do desenho, encolhe com o zoom. |
| R8 | Checklist: lista longa, sem progresso, sem esconder os feitos, sem ligação à Planta. |

## Esboço

```
Ficheiro   Definições                     ● Fábrica de Frames
┌ Produtos | Recursos | Opções ┐ ┌ Resumo | Grafo | Planta | Checklist 12/229 ┐
│ [+ Adicionar produto]        │ │ ⚠ Plano desatualizado      [Recalcular]    │
│  Modular Frame   10 /min  ✕  │ │                                            │
│  Cable           30 /min  ✕  │ │                                            │
│ [        Calcular          ] │ │                                            │
└──────────────────────────────┘ └────────────────────────────────────────────┘
```

## Fases

### Fase 1: rápido e de maior ganho
- [ ] G1: aviso com «Recalcular»; desaparece ao recalcular ou ao voltar aos valores calculados. Marcar a checklist não conta.
- [ ] G6: caixa quadrada fixa nos ícones de listas e cartões, sem mudar a geometria dos ícones no Grafo e na Planta.
- [ ] R3: abrir com os cartões de entrada inteiros, nas duas direções.
- [ ] O1: botão de adicionar no topo.
- [ ] G2: atalhos.
- [ ] G3: título com nome e marca de alterações.
- [ ] G5: «Produtos / Recursos / Opções», incluindo os textos que os citam.
- [ ] O2: Enter escolhe.

### Fase 2: reorganizar
- [ ] G4, O5: menus Ficheiro (novo, abrir, guardar, exportar) e Definições (tema, língua, predefinições, importar).
- [ ] O3, O6: secções que abrem e fecham: Desbloqueios (tier, belt, pipe, MAM, Smart Splitter, receitas), Otimização (otimizar, distribuição, overclock, shards, somersloops, outputs inteiros), Planta (profundidade, andares, largura), Jogo (multiplicadores).
- [ ] O4: janela própria para as receitas, com contador.
- [ ] R6: ícone do produto no canto de cada máquina da Planta.
- [ ] R4: ícones maiores nos cartões do Grafo.

### Fase 3: funcionalidades
- [ ] R8: progresso na checklist, esconder feitos, clicar num passo realça a peça na Planta.
- [ ] R1, R2: Resumo em colunas, sem cartões a zero.
- [ ] R5: botões de zoom e pesquisa no Grafo.
- [ ] R7: legenda num painel fixo.

## Regras ao implementar

- Textos novos com `tr()` e entrada em `app/locales/` (o teste `tests/test_i18n.py` falha se faltar).
- Módulos até cerca de 300 linhas; `main_window.py` deve delegar em módulos novos.
- Manter 0 belts sobre cartões, 0 cartões e 0 etiquetas sobrepostas.
- Não mudar ids da checklist nem o formato dos projetos.
- Correr `python -m pytest tests` e rever capturas a 1400×900 e 1280×680.
