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


---------------------

Um dia verificar se é possivel gerar blueprints

Resposta de outra ia - "es, it is possible to generate Satisfactory blueprints programmatically, though the method depends on whether you want to generate the blueprint files externally via code or create automated logic inside the game.

1. External Code Generation (.sbp and .sbpcfg files)

Because Satisfactory stores blueprints as binary files on PC (.sbp for layout data and .sbpcfg for metadata/icons), you can write scripts to generate or modify them outside the game.
• File Parser Library. The open-source TypeScript/JavaScript library @etothepii/satisfactory-file-parser parses and writes both .sav save files and .sbp/.sbpcfg blueprint files to and from JSON, supporting Satisfactory 1.0, 1.1, and 1.2.
• How it works. You can export a basic template blueprint from the game, parse it into JSON, use loops and math in your script to duplicate and offset machines, belts, and power lines, and serialize it back into binary .sbp and .sbpcfg files.
• File location. Generated files must be placed in your save's blueprint folder (on Windows: %LocalAppData%\FactoryGame\Saved\SaveGames\blueprints\<save_name>\), and the game must be reloaded for them to appear in the build menu.
• Console limitation. This method only works on PC, as console versions bake blueprints directly into save files rather than using standalone directories.

2. In-Game Programming & Logic

If by "programming logic" you mean making the factory itself run code or conditional logic rather than generating the blueprint files:
• FicsIt-Networks (Mod). For actual programming inside Satisfactory, the FicsIt-Networks mod adds programmable computers and networks that you can control using Lua scripts. Note that while it controls factory behavior, it does not natively auto-place blueprints in the world.
• Vanilla Item Logic. Without mods, players build physical logic gates (AND, OR, inverters) inside blueprints using Smart Splitters, Priority Mergers, and conveyor belts where the presence of an item represents 1 and an empty belt represents 0.

Key Caveats for Scripted Blueprints

• Coordinate Math & Connections. Generating buildings via JSON requires accurate 3D coordinates, quaternion rotations, and object reference links for conveyor belts, pipes, and power cables to connect properly rather than just sitting next to each other.
• Designer Boundaries. Unless you use a mod like Blueprint Designer+ to bypass size limits, the game enforces footprint boundaries (32m, 40m, or 48m cubes depending on the Designer Mk.1–Mk.3) when loading or placing the blueprint.
If you'd like to explore this further, let me know:
• Whether you want to generate .sbp files externally (e.g., via TypeScript/Python) or automate logic in-game
• What specific layout or logic you are trying to build (e.g., manifold arrays, railway spirals, or item sorters)
I can provide a code structure or setup steps tailored to your goal."