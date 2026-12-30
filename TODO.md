# TODO

Lista completa e prioridades em `ROADMAP.md`. O ícone, o README de `dist/`, a barra de estado
e os saltos nos cruzamentos já estão feitos.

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


---

## Geração de blueprints (ideia para um dia, por verificar)

Verificar se é possível gerar blueprints.

Notas de uma resposta de outra IA (não confirmadas):

É possível gerar blueprints do Satisfactory por programação. O método depende de se querem gerar os ficheiros fora do jogo ou criar lógica automática dentro dele.

### 1. Geração externa (ficheiros `.sbp` e `.sbpcfg`)

No PC, os blueprints são ficheiros binários (`.sbp` com o layout, `.sbpcfg` com metadados e ícones), que podem ser gerados ou alterados por scripts fora do jogo.

- **Biblioteca de leitura e escrita:** `@etothepii/satisfactory-file-parser` (TypeScript/JavaScript, open source) converte ficheiros `.sav`, `.sbp` e `.sbpcfg` de e para JSON; suporta Satisfactory 1.0, 1.1 e 1.2.
- **Como funciona:** exportar do jogo um blueprint base, convertê-lo para JSON, duplicar e deslocar máquinas, belts e cabos de energia com código, e voltar a gravar em `.sbp`/`.sbpcfg`.
- **Localização (Windows):** `%LocalAppData%\FactoryGame\Saved\SaveGames\blueprints\<nome_do_save>\`. É preciso recarregar o jogo para aparecerem no menu de construção.
- **Consolas:** este método só funciona no PC; nas consolas os blueprints ficam dentro dos saves.

### 2. Lógica dentro do jogo

Se o objetivo for a própria fábrica executar lógica, e não gerar ficheiros:

- **FicsIt-Networks (mod):** computadores e redes programáveis em Lua. Controla a fábrica, mas não coloca blueprints no mundo.
- **Sem mods:** portas lógicas (AND, OR, inversores) com Smart Splitters, Priority Mergers e belts, em que a presença de um item vale 1 e a belt vazia vale 0.

### Cuidados com blueprints gerados

- **Coordenadas e ligações:** são precisas coordenadas 3D exatas, rotações em quaterniões e referências entre objetos para belts, pipes e cabos ficarem ligados, e não apenas encostados.
- **Limites do Designer:** sem mods como o Blueprint Designer+, o jogo limita o tamanho a cubos de 32 m, 40 m ou 48 m (Designer Mk.1 a Mk.3).

### Por decidir

- Gerar ficheiros `.sbp` fora do jogo (TypeScript/Python) ou automatizar lógica dentro do jogo.
- Que layout ou lógica construir (ex.: manifolds, espirais ferroviárias, separadores de itens).

---

## Barra de estado durante o cálculo (pedido)

Ao clicar em **Calcular**, a barra de estado não deve mostrar só "A calcular...".
- À esquerda: manter "A calcular..." (ou equivalente curto).
- À direita: mostrar exatamente o que está a acontecer no painel de resultados / no cálculo, por fase (ex.: "a resolver produção", "a construir rede", "a calcular layout do grafo", "a gerar planta", "a desenhar grafo/planta", "a montar checklist"), com percentagem quando for possível/fiável.
- A mensagem deve atualizar à medida que as fases avançam e voltar ao estado normal no fim/erro.

- [ ] (não prioritário) Acrescentar nas definições/Options um limite para o número de andares da planta (máx. andares), incluindo permitir planear **apenas 1 andar**. Quando o limite for 1 (ou baixo), o layout da planta deve caber num único andar (ajustar largura/organização conforme necessário) e a UI/checklist devem refletir isso claramente.

- [ ] (não prioritário) Permitir limitar também a área do andar (largura × comprimento / footprint) para tentar um layout mais compacto. Se, mesmo encolhendo ao máximo possível, a lógica não couber nessa área, a app deve avisar o utilizador com erro claro e sugerir/tentar aumentar até caber (comportamento final a ajustar conforme interpretação/UX pretendida).
- [x] Quando dois cabos/belts (ou pipes) da mesma cor passam um pelo outro ou se tocam num ponto, acrescentar um indicador visual para os distinguir nesse ponto (ex.: jump/bridge num dos cabos). Ajustar a solução conforme o tipo de situação; o utilizador vai enviar foto de referência.
## Temas e idiomas (futuro, não prioritário)

- [ ] Acrescentar mais temas à app (além do tema atual por defeito): um mais escuro, um claro, um roxo, um azul e um rosa. Manter o tema atual como default.
- [ ] Suporte a línguas (i18n): PT-PT, EN-US e Espanhol (no máximo estas línguas para já). Permitir escolher a língua nas definições/Options e persistir a escolha.
