# TODO

## README.md dentro de `dist/` (futuro, para distribuição)

Quando o pacote for entregue a utilizadores, trazer um `README.md` para dentro de
`dist/SatisfactoryPlaner/` (ao lado de `SatisfactoryPlaner.exe`), e fazer
`app/build.py` o copiar/gerar automaticamente. Deve explicar:
- como usar o programa (Outputs, Inputs, Options, Calcular, Grafo/Planta/Checklist,
  projetos, exportações) e que `data/`, `images/`, `scripts/` e `config.json`
  têm de ficar ao lado do `.exe`;
- se estiver desatualizado face ao jogo: importar o `en-US.json` pelo botão de
  *Options*, acrescentar/repor ícones `images/<ClassName>.png` via FModel (não
  descarregar do CDN), validar com `python scripts/validate_data.py`;
- limites/avisos (`BUGS.md`) e licença de terceiros (`LICENSE`).
Registo correspondente na secção «Nota para o futuro: README.md dentro de dist/»
do `README.md` da raiz.

## Ícone da aplicação (estudado, ainda não implementado)

Fonte atual (fora do projeto): `C:\Users\Strefiz\Downloads\SatisIcon\`
- `icon.ico` (92 KB; tamanhos 16, 32, 48, 64, 128, 256) e `icon.png` (1024×1024 RGBA, 627 KB).
- `miner.png`, `make_icon.py`, `render_miner.py`: geradores (Blender + Pillow). `render_miner.py` indica modelo 3D **original**, pelo que o icon é compatível com o `LICENSE` MIT do projeto (ao contrário dos PNGs de `images/`, que são da Coffee Stain).

### Onde colocar
- Copiar apenas `icon.ico` e `icon.png` para `app/resources/`.
- Não pôr em `images/` (está em `.gitignore` e é para ícones de itens do jogo).
- `app/resources/` não está em ignore, é versionável; `miner.png` e os scripts de geração não são necessários (opcional: reduzir `icon.png` a 256² para ~100 KB).

### Implementação
1. **Janela/taskbar (PySide6)** — em `app/main.py`:
   - adicionar `from PySide6.QtGui import QIcon`;
   - `application.setWindowIcon(QIcon(...))` antes de criar a janela;
   - resolver o caminho com `getattr(sys, "frozen", False)`: em congelado `Path(sys._MEIPASS) / "app" / "resources" / "icon.png"`, em desenvolvimento `Path(__file__).resolve().parent / "resources" / "icon.png"`.
   - `MainWindow` herda o `windowIcon` do `QApplication`; `app/ui/icons.py` (ícones de itens) não se altera.
2. **Executável (PyInstaller)** — em `app/build.py`, acrescentar à lista de argumentos:
   - `"--icon", str(ROOT / "app" / "resources" / "icon.ico")` (embute o ICO no recurso PE do `.exe`);
   - `"--add-data", f"{ROOT / 'app' / 'resources' / 'icon.png'}{os.pathsep}app/resources"` (`;` no Windows) para o `QIcon` funcionar no bundle.
   - Manter `--windowed`, `--paths`, `--distpath`, `--workpath`, `--specpath`; `build/SatisfactoryPlaner.spec` é regenerado automaticamente (hoje `datas=[]`, `icon=None`, não editar à mão).
   - `dist/SatisfactoryPlaner/` mantém-se sem ficheiros de ícone soltos ao lado do `.exe`.

### Verificação (após implementar)
- `python -m pytest tests` (o `test_window_smoke` já cria `QApplication`/`MainWindow`); opcionalmente adicionar teste de que `QPixmap("app/resources/icon.png")` não é nulo.
- `python app/build.py` e confirmar no Explorer o icon do `dist/SatisfactoryPlaner/SatisfactoryPlaner.exe` e da janela.

### Não mexer
- `config.json`, `app/paths.py`, `data/`, `scripts/`, `app/ui/icons.py`, `.gitignore`.
