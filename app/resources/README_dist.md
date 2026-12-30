# Planeador de fábricas de Satisfactory

## Abrir

Faz duplo clique em `SatisfactoryPlaner.exe`. Não precisas de instalar Python.

Mantém tudo junto, na mesma pasta: `SatisfactoryPlaner.exe`, `_internal/`, `data/`,
`images/`, `scripts/` e `config.json`. Os teus projetos ficam em `projects/` e os temas
que criares em `themes/`. A língua (PT-PT, EN-US ou Español) escolhe-se na barra
de cima e aplica-se ao reabrir.

## Usar

1. **Outputs**: escolhe os produtos e a taxa por minuto. No modo inverso, os valores são
   proporções e a app produz o máximo com os nodes que indicares.
2. **Inputs**: acrescenta nodes (recurso, pureza, miner, clock). Sem nodes, o plano usa
   entradas genéricas.
3. **Options**: tier, belt e pipe máximos, power shards, somersloops, otimização,
   manifold ou balancer e receitas alternativas. O botão «i» explica cada campo.
4. **Calcular**: a barra de estado mostra a fase em curso. «Cancelar» interrompe.
   - **Resumo**: máquinas, energia, recursos e avisos.
   - **Grafo**: vista Realista ou Simples, para a direita ou para baixo. A roda do rato
     faz zoom, arrastar move e passar o rato destaca a cadeia de um material.
   - **Planta**: um andar de cada vez, sobre a grelha de foundations.
   - **Checklist**: passos de construção e materiais.

Na barra de cima: **Novo**, **Abrir**, **Guardar**, **Exportar PNG** (a planta, se
estiveres nesse separador; senão o grafo), **Exportar texto** e **Predefinições**.

## Se saiu uma versão nova do jogo

1. Em **Options → Importar en-US.json do jogo**, escolhe
   `CommunityResources/Docs/en-US.json` da tua instalação. Não é preciso reiniciar.
2. Se faltar um ícone (aparecem as iniciais), exporta o PNG com o FModel para
   `images/<ClassName>.png`. Não descarregues ícones de sites que o proíbem.
3. Com Python instalado, confirma os dados com `python scripts/validate_data.py`.

## Limites e licenças

Os limites conhecidos estão em `BUGS.md`. O código é MIT (`LICENSE`). Os ícones do jogo
pertencem à Coffee Stain Studios e destinam-se a uso pessoal.
