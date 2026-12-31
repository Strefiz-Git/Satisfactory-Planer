
# Dados em falta ou inesperados (para quem trata de data/)

- Fluidos: `amount` e `per_min` vêm em litros e o README não o diz. A app divide por 1000.
- `shard_slots` vem a 0 nas máquinas e os slots de somersloop estão em `shard_slot_size`.
  A app usa `shard_slot_size`.
- Smelter: `shard_slot_size` é 0, mas o wiki indica 1 (ver pesquisa). Fica 0.
- Extratores: falta `items_per_cycle`. Miners: a app assume 1 item por ciclo. Água,
  petróleo e nitrogénio: valores fixos em `app/rules.py`.
- `build_cost` vazio em splitters, mergers, belts, pipes e foundations: a app usa a
  receita de construção em `recipes/other.*.json`.
- `ports` só tem contagens, sem posições. A planta distribui as ligações pelos lados.
- `images/` não é versionada (`.gitignore`): sem os PNGs a app mostra ícones com iniciais. Para os obter com o FModel, ver o README.

# Limites da app

- Redes com mais de 2500 peças não são simuladas (aparece um aviso).
- Nuclear Pasta e Ballistic Warp Drive dão avisos de fluxo do simulador com belts Mk6:
  essas redes não devem ser construídas sem revisão.
- Divisões entre belts com mais de 600 partes iguais não são exatas (aparece um aviso).
- Manifold com fontes repartidas usa no máximo 99% de cada belt, para o merger não
  desequilibrar a divisão. Não confirmado em jogo, tal como os loopbacks.
- Shards e somersloops definem-se por máquina; não há limite ao total disponível.
- O Programmable Splitter não é usado; o Smart Splitter só no excedente.
- Fluidos usam um coletor de pipes só com Pipeline Junctions; não há bombas nem altura.
- O simulador trata a junção como divisor/juntor de partes iguais; não simula pressão.
  Quando um fluido precisa de mais de um pipe, pode não confirmar os caudais (aviso no plano).
  Confirmar em jogo.
- Itens que só se apanham à mão (madeira, restos de criaturas) e resíduos de centrais
  nucleares não têm cadeia automática.
- Modo inverso sem clock parcial: só para produtos feitos diretamente de recursos.
- Planta: é um esquema. Os cruzamentos levam saltos no desenho, mas não são resolvidos em altura,
  os comprimentos de belts são aproximados e os lifts contam como belt nos materiais.
  Cada lift ocupa uma coluna própria (1,5 m entre colunas), sem verificar a base real
  do conveyor lift nem a altura mínima em jogo. Planos com muitos andares (ex.:
  Packaged Ionized Fuel) ficam com troços horizontais longos e muitos cruzamentos.
- Planta e grafo: em redes grandes há etiquetas e linhas sobrepostas.
- Grafo (Heavy/Fused): algumas ligações entre mergers/splitters entram pelo lado
  oposto ao fluxo por causa da ordem das colunas no layout, não da rede. Causa,
  medições e opções em `ROADMAP.md` («Mergers e zona Iron Ingot»).
- O .exe tem de ser gerado no Windows (`python app/build.py`); não foi testado aqui.

# Itens sem cadeia automática

Confirmado por `test_every_machine_item_has_a_chain`, com tudo desbloqueado.

- Dependem de itens apanhados à mão (restos de criaturas, folhas, madeira, micélio):
  Alien Protein, Alien DNA Capsule, Biomass, Solid Biofuel, Liquid Biofuel,
  Packaged Liquid Biofuel e Gas Nobelisk.
- Dependem de resíduos de centrais nucleares, que a app não modela (não se apanham à mão):
  Non-Fissile Uranium, Plutonium Pellet, Encased Plutonium Cell, Plutonium Fuel Rod,
  Ficsonium e Ficsonium Fuel Rod.
