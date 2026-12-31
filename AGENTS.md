# AGENTS.md

Guia curto para agentes a trabalhar neste repo (Satisfactory 1.2.6). Confirma no código antes de assumir; não copies docs para aqui — liga para a fonte.

## O que é

Planeador de fábricas Satisfactory (Python 3.13 + PySide6/Qt): calcula máquinas/clocks/energia/recursos, rede física (belts/pipes/splitters/mergers/junções), planta por andares e checklist. Ver [README.md](README.md) e [app/README.md](app/README.md).

## Mapa de pastas

- `app/` — código da app (`core/`, `network/`, `layout/`, `ui/`, `resources/`). Entrada: `python -m app`.
- `data/` — dados do jogo (JSONs gerados). Ver [data/README.md](data/README.md). **Não alterar.**
- `images/` — ícones do jogo (local, pode não existir; não versionado). **Não alterar.** Como obtê-los: [data/README.md](data/README.md#ícones-extrair-do-jogo-com-fmodel).
- `scripts/` — extração/validação/build de dados (`satisfactory_data.py`, `validate_data.py`).
- `tests/` — pytest + `tests/fixtures/`. `tests/imagens/` tem capturas/ícones para agentes (copiar para pasta temporária, nunca para `images/`).
- `tools/blueprint/` — tool experimental `.sbp/.sbpcfg` (Node.js). **Não integrada na app.** Ver [tools/blueprint/README.md](tools/blueprint/README.md) e [tools/blueprint/REFERENCE.md](tools/blueprint/REFERENCE.md).
- `docs/` — `ROADMAP.md`, `TODO.md`, `BUGS.md` (+ `.en.md`/`.es.md`), `MELHORIAS_UX.md`, `research/`, `planeamento/` (inclui `energy_data.json` de referência).
- `projects/` — projetos do utilizador (local). `dist/`/`build/` — artefactos gerados (não versionar).

## Comandos (confirmados)

```powershell
pip install -r app/requirements.txt
python -m app                                   # GUI
python -m pytest tests -q                        # testes (303 passed)
python scripts/validate_data.py                  # valida dados (erros=0)
python app/build.py                              # gera dist/SatisfactoryPlaner/
```

- Python: 3.13 (testado com 3.13.5). Dependência: PySide6.
- Em ambiente sem ecrã/headless, usar `QT_QPA_PLATFORM=offscreen` (ex.: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests -q`).
- Build PyInstaller: `python app/build.py` (gera `dist/SatisfactoryPlaner/`).

## Dados, imagens e proibições

- **Não alterar** `data/` nem `images/`.
- `images/` pode não existir localmente. Para testes/capturas usar `tests/imagens/` (ou copiar para uma pasta temporária) — **nunca** escrever em `images/`.
- **Não descarregar** de `static.satisfactory-calculator.com` (`Disallow: /`). Ícones: guia em [data/README.md](data/README.md).
- Não usar código com licença incompatível (projeto MIT).
- Não inventar campos/APIs/classes; basear em dados reais do jogo/parser.
- **Não fazer push** sem pedido explícito do utilizador. Não fazer commit quando o pedido disser para não commitar.

## Regras da app

- Modos **Produtos** e **Energia** são separados; não os misturar.
- A **Planta** é um esquema (não layout físico real).
- Não mudar **IDs da checklist** nem a **semântica da rede** sem aprovação explícita.
- `PlaningFase/energy_data.json` foi movido para `docs/planeamento/energy_data.json` (fonte de referência); a app usa `app/resources/energy_data.json` e `tests/test_energy.py` exige que seja byte-a-byte igual à referência validada.

## Tool de blueprints (`.sbp/.sbpcfg`)

- Ler antes: [tools/blueprint/README.md](tools/blueprint/README.md) + [tools/blueprint/REFERENCE.md](tools/blueprint/REFERENCE.md).
- Uma alteração de cada vez, **testada no jogo** entre passos. Round-trip byte-idêntico ≠ prova no jogo.
- Não apagar `tools/blueprint/node_modules/` (local, ignorado pelo git). Se faltar: `cd tools/blueprint; npm install`.
- Limites designer (confirmados): Mk.1 32×32×32 m, Mk.2 40×40×40 m, Mk.3 48×48×48 m.

## Fluxo de trabalho

- Commits pequenos e lógicos; **testes a passar antes de cada commit**.
- Atualizar documentação afetada (`README.md`, `docs/*`, `tools/blueprint/*`) quando mudares comportamento/estrutura.
- `docs/BUGS.md` (PT), `docs/BUGS.en.md` e `docs/BUGS.es.md` atualizam-se **juntos**.
- Preferir `git mv` para reorganizações. Não reverta mudanças do utilizador.

## Checklist antes de dar por concluído

- [ ] Mudança mínima e consistente com o código existente.
- [ ] `python -m pytest tests -q` passou.
- [ ] `python scripts/validate_data.py` ok (se mexeste em dados/scripts relacionados).
- [ ] Não tocaste em `data/`/`images/` nem adicionaste downloads proibidos.
- [ ] Docs/refs atualizados se caminhos/comportamento mudaram.
- [ ] Sem push; sem commit se não foi pedido.
- [ ] Limitações/assunções não verificadas foram ditas explicitamente.

