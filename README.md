# Satisfactory-Planer

Planeador de fábricas para **Satisfactory 1.2.6** (Python 3.13 + PySide6/Qt).
A partir dos produtos pretendidos, calcula máquinas, clocks, energia, recursos,
rede física (belts, pipes, splitters, mergers e Pipeline Junctions), planta em
foundations por andar e checklist de construção.

## Começar

### Usar o executável (sem Python)

Abre `dist/SatisfactoryPlaner/SatisfactoryPlaner.exe`. Na pasta ao lado do `.exe`
estão `config.json`, `data/`, `images/`, `scripts/` e `projects/` — **não os
apagues nem os separes do executável**. `config.json` indica onde a app procura
esses dados:

```json
{"data_dir": "data", "images_dir": "images", "projects_dir": "projects"}
```

### Correr a partir do código-fonte

```powershell
pip install -r app/requirements.txt
python -m app
```

## Como usar

1. **Outputs**: escolhe os produtos e a taxa (/min). No modo inverso os valores
   são proporções a partir dos nodes de recursos.
2. **Inputs**: acrescenta nodes (recurso, pureza, miner, clock). Sem nodes, a
   app usa entradas genéricas por belt/pipe.
3. **Options**: tier desbloqueado, belt/pipe máximos, power shards, somersloops,
   otimização (recursos, máquinas, energia, menos splitters), manifold ou
   balancer exato, receitas alternativas e importação do `en-US.json` do jogo.
4. **Calcular**: consulta os separadores **Resumo**, **Grafo**, **Planta** e
   **Checklist**.
   - No **Grafo**: `Realista / Simples` e `Para a direita / Para baixo`,
     zoom com a roda do rato, arrastar para mover, `Ajustar à janela`.
   - No **Grafo** e na **Planta**, passa o rato sobre uma ligação ou um cartão:
     a cadeia do material fica destacada (até à máquina anterior e seguinte), o
     resto esbate e o tracejado e as bolinhas andam no sentido do fluxo.
   - Na **Planta**: escolhe o andar no seletor; a escala é em metros sobre a
     grelha de foundations.
   - Barra superior: `Novo`, `Abrir`, `Guardar` (JSON em `projects/`),
     `Exportar PNG` (planta se estiveres nesse separador; caso contrário grafo)
     e `Exportar texto` (plano + checklist).

Mais detalhes em `app/README.md`. Limites conhecidos e avisos em `BUGS.md`.

## Atualizar o jogo (receitas, imagens e etc.)

Os dados não são escritos à mão: vêm do `CommunityResources/Docs/en-US.json` da
instalação local do jogo e são gerados em `data/` por `scripts/satisfactory_data.py`.
Quando sair uma versão nova de Satisfactory (ou faltar uma receita ou ícone):

1. **Receitas / itens / edifícios / desbloqueios**: no separador *Options* usa
   **«Importar en-US.json do jogo»** (ou, na raiz do projeto,
   `python scripts/satisfactory_data.py build --docs "<caminho>\Docs\en-US.json"`).
   Confirma a versão em `data/meta.json`.
2. **Ícones**: os PNGs ficam em `images/<ClassName>.png` (ex.:
   `Build_AssemblerMk1_C.png`, `Build_PipelineJunction_T_C.png`, `Desc_OreIron_C.png`).
   Se faltar um PNG, a app mostra um placeholder com iniciais — não é um erro de
   código. Os ícones são extraídos dos assets do jogo com FModel (sem downloads do
   CDN; `static.satisfactory-calculator.com` tem `Disallow: /`); o guia passo a
   passo está em `data/README.md`, secção «Ícones».
3. **Validar e testar**:

```powershell
python scripts/validate_data.py
python -m pytest tests
```

A base de testes é 65 passed (usa `tests/fixtures/` e também `data/` se existir).

## Gerar o executável

```powershell
python app/build.py
```

Cria/Atualiza `dist/SatisfactoryPlaner/` com `SatisfactoryPlaner.exe` (ícone
`app/resources/icon.ico` embutido), `data/`, `images/`, `scripts/`, `config.json`
e `projects/`. Para partilhar, envia a pasta inteira. Os ícones pertencem à
Coffee Stain Studios e destinam-se a uso pessoal; o código do projeto é MIT
(`LICENSE`).

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `app/` | código Python da aplicação, `requirements.txt` e `resources/` (ícone) |
| `data/` | coleções JSON fragmentadas do jogo e `data/README.md` (geração e ícones) |
| `images/` | PNGs de itens e edifícios do jogo, indexados por nome de classe |
| `scripts/` | extração de dados, mapa de imagens e validação |
| `projects/` | projetos guardados pelo utilizador |
| `dist/SatisfactoryPlaner/` | pacote distribuível gerado por `app/build.py` |
| `PlaningFase/` | pesquisa, referências visuais e registo da refatoração do grafo |
| `tests/` | testes automatizados |

## Nota para o futuro: `README.md` dentro de `dist/`

Quando o pacote distribuível for preparado para utilizadores finais, **acrescentar
um `README.md` dentro de `dist/SatisfactoryPlaner/` (ao lado do `.exe`)**, e fazer
`app/build.py` copiá-lo/gerá-lo automaticamente nessa pasta. Esse ficheiro deve
explicar, sem exigir o repositório:

- como abrir e usar o programa (Outputs, Inputs, Options, Calcular, Grafo,
  Planta, Checklist, projetos e exportações);
- que `data/`, `images/`, `scripts/` e `config.json` têm de ficar ao lado do
  `.exe`, e que `projects/` é onde os projetos são guardados;
- **o que fazer se o programa estiver desatualizado** face a uma versão nova do
  jogo: importar o `en-US.json` pelo botão *Options → Importar en-US.json do
  jogo*, adicionar/repor PNGs em `images/<ClassName>.png` via FModel (sem
  descarregar do CDN), e validar com `python scripts/validate_data.py`;
- onde ver limites e avisos (`BUGS.md`) e a licença/terceiros (`LICENSE`).
