# Planeador de fábricas de Satisfactory

Planos que se constroem peça por peça: máquinas, splitters, mergers e belts reais.

## Correr

    pip install -r app/requirements.txt
    python -m app

## Testes

    python -m pytest tests

Os testes usam `tests/fixtures/` e, se existir, também `data/`.
Para recriar as fixtures: `python tests/fixtures/make_fixtures.py`.

## Criar o .exe (no Windows)

    python app/build.py

O resultado fica em `dist/SatisfactoryPlaner/`, com `data/`, `images/`, `scripts/`,
`config.json` e `projects/` ao lado do executável. Os ícones não vão dentro do .exe.
Para partilhar, envia a pasta inteira (e tem em conta que os ícones são da Coffee Stain).

## Utilização

1. Outputs: escolhe os produtos e o /min. No modo inverso os valores são proporções.
2. Inputs: acrescenta os nodes (recurso, pureza, miner, clock). Sem nodes, o plano
   usa entradas genéricas.
3. Options: tier, belts, pipes, shards, somersloops, otimização, manifold ou balancer,
   receitas alternativas e importação do en-US.json.
4. Calcular: vê o Resumo, o Grafo, a Planta e a Checklist.

Na vista gráfica, a roda do rato faz zoom e arrastar move. O PNG exportado é o da
planta se estiveres nesse separador; caso contrário é o do grafo.

## Como funciona

| Pasta ou módulo | Responsabilidade |
|---|---|
| `data_loader.py` | único acesso a `data/` e `images/` |
| `core/` | programação linear exata, máquinas, clocks e energia |
| `network/` | manifold e balancer exato com loopback |
| `simulator.py` | verificação independente do fluxo |
| `layout/` | grafo em camadas e planta em foundations |
| `ui/` | interface PySide6 |

## Limites conhecidos

Ver `../docs/BUGS.md` (`BUGS.en.md` em inglês, `BUGS.es.md` em espanhol).

## Licença de terceiros

Não foi copiado código de outros projetos. A ideia do loopback e da matriz vem da
pesquisa em `docs/planeamento/pesquisa.md`.
