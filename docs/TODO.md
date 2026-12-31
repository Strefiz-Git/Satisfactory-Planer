# TODO

Lista completa e prioridades em `ROADMAP.md`.

## Já feito

- [x] Ícone da aplicação (janela, barra de tarefas e `.exe`).
- [x] `README.md` dentro de `dist/`, copiado por `app/build.py`.
- [x] Barra de estado com a fase e a percentagem durante o cálculo.

---

## Planta

- [x] (não prioritário) Acrescentar nas definições/Options um limite para o número de andares da planta (máx. andares), incluindo permitir planear **apenas 1 andar**. Quando o limite for 1 (ou baixo), o layout da planta deve caber num único andar (ajustar largura/organização conforme necessário) e a UI/checklist devem refletir isso claramente.

- [x] (não prioritário) Permitir limitar também a área do andar (largura × comprimento / footprint) para tentar um layout mais compacto. Se, mesmo encolhendo ao máximo possível, a lógica não couber nessa área, a app deve avisar o utilizador com erro claro e sugerir/tentar aumentar até caber (comportamento final a ajustar conforme interpretação/UX pretendida).
- [x] Quando dois cabos/belts (ou pipes) da mesma cor passam um pelo outro ou se tocam num ponto, acrescentar um indicador visual para os distinguir nesse ponto (ex.: jump/bridge num dos cabos). Ajustar a solução conforme o tipo de situação; o utilizador vai enviar foto de referência.
- [ ] Adicionar modo de para a direita ao andar, não só para baixo.

## Temas e idiomas (futuro, não prioritário)

- [x] Acrescentar mais temas à app (além do tema atual por defeito): um mais escuro, um claro, um roxo, um azul e um rosa. Manter o tema atual como default.
- [x] Suporte a línguas (i18n): PT-PT, EN-US e Espanhol; seletor na barra, guardado em `config.json`, aplica-se ao reabrir. Textos em `app/locales/`.
- [x] i18n: `README_dist` também em inglês e espanhol. A saída técnica de `scripts/satisfactory_data.py` fica em português (só aparece como detalhe de um erro de importação, que já tem título traduzido).
- [x] i18n: nomes do jogo em espanhol confirmados em `linguas/es-ES.json` (Divisor de cinta transportadora, Unión de cintas transportadoras, Divisor inteligente, Unión de tuberías, Esquirla de energía, Somertoc, Cimientos, Cinta transportadora, Tubería, Cinta elevadora, Taladro, Presurizador de pozo de recursos, Disco duro, velocidad de reloj, hitos). Aplicados à UI, ajudas, mensagens e `README_dist.es.md`.
- [x] Editor de temas personalizados (ficheiros `.json` em `themes/`).

---

## Modo Energia

- [ ] Modo Energia: acrescentar um **gráfico / cena visual** (geradores, combustível, água e
      resíduos ligados) para servir de plano/schema ao utilizador, além do painel de resultados;
      integrar depois no Grafo, Planta e Checklist sem alterar o modo Produtos.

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

## Melhorias da interface (adiadas)

Análise completa, evidências, fases e critérios em [`MELHORIAS_UX.md`](MELHORIAS_UX.md).

- [ ] Fase 1: aviso de plano desatualizado, ícones em caixa fixa, enquadramento inicial do Grafo, botão de adicionar no topo, atalhos, título com o projeto, «Produtos / Recursos / Opções», Enter no seletor.
- [ ] Fase 2: menus Ficheiro e Definições, Options por secções, janela de receitas, ícone do produto na Planta, ícones maiores no Grafo.
- [ ] Fase 3: progresso na Checklist ligado à Planta, Resumo em colunas, zoom e pesquisa no Grafo, legenda fixa.
