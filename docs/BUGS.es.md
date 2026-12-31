
# Datos que faltan o inesperados (para quien se ocupa de data/)

- Fluidos: `amount` y `per_min` vienen en litros y el README no lo dice. La app divide entre 1000.
- `shard_slots` vale 0 en las máquinas y las ranuras de somertoc están en `shard_slot_size`.
  La app usa `shard_slot_size`.
- Smelter: `shard_slot_size` es 0, pero la wiki indica 1 (ver la investigación). Se queda en 0.
- Extractores: falta `items_per_cycle`. Miners: la app supone 1 objeto por ciclo. Agua,
  petróleo y nitrógeno: valores fijos en `app/rules.py`.
- `build_cost` está vacío en divisores, combinadores, cintas, tuberías y cimientos: la app usa
  la receta de construcción de `recipes/other.*.json`.
- `ports` solo tiene cantidades, sin posiciones. El plano reparte las conexiones por los lados.
- `images/` no está versionada (`.gitignore`): sin los PNG la app muestra iconos con iniciales. Para obtenerlos con FModel, ver el README.

# Límites de la app

- Las redes con más de 2500 piezas no se simulan (aparece un aviso).
- Nuclear Pasta y Ballistic Warp Drive dan avisos de flujo del simulador con cintas Mk6:
  esas redes no deben construirse sin revisarlas.
- Las divisiones entre cintas en más de 600 partes iguales no son exactas (aparece un aviso).
- El manifold con fuentes repartidas usa como máximo el 99% de cada cinta, para que el
  combinador no desequilibre la división. No confirmado en el juego, igual que los loopbacks.
- Las esquirlas y los somertocs se definen por máquina; no hay límite al total disponible.
- El Programmable Splitter no se usa; el Smart Splitter solo en el excedente.
- Los fluidos usan un colector de tuberías solo con Pipeline Junctions; no hay bombas ni altura.
- El simulador trata la unión como un divisor/combinador de partes iguales; no simula presión.
  Cuando un fluido necesita más de una tubería, puede que no confirme los caudales (aviso en
  el plan). Confirmar en el juego.
- Los objetos que solo se recogen a mano (madera, restos de criaturas) y los residuos de las
  centrales nucleares no tienen cadena automática.
- Modo inverso sin reloj parcial: solo para productos hechos directamente a partir de recursos.
- Plano: es un esquema. Los cruces llevan saltos en el dibujo, pero no se resuelven en altura,
  las longitudes de las cintas son aproximadas y los elevadores cuentan como cinta en los
  materiales. Cada elevador ocupa una columna propia (1,5 m entre columnas), sin comprobar la
  base real del conveyor lift ni la altura mínima en el juego. Los planes con muchas plantas
  (p. ej., Packaged Ionized Fuel) quedan con tramos horizontales largos y muchos cruces.
- Plano y grafo: en redes grandes hay etiquetas y líneas superpuestas.
- Grafo (Heavy/Fused): algunas conexiones entre combinadores/divisores entran por el lado
  opuesto al flujo por el orden de las columnas en la disposición, no por la red. Causa,
  mediciones y opciones en `ROADMAP.md` («Mergers e zona Iron Ingot», en portugués).
- El .exe tiene que generarse en Windows (`python app/build.py`); no se ha probado aquí.

# Objetos sin cadena automática

Confirmado por `test_every_machine_item_has_a_chain`, con todo desbloqueado.

- Dependen de objetos recogidos a mano (restos de criaturas, hojas, madera, micelio):
  Alien Protein, Alien DNA Capsule, Biomass, Solid Biofuel, Liquid Biofuel,
  Packaged Liquid Biofuel y Gas Nobelisk.
- Dependen de residuos de centrales nucleares, que la app no modela (no se recogen a mano):
  Non-Fissile Uranium, Plutonium Pellet, Encased Plutonium Cell, Plutonium Fuel Rod,
  Ficsonium y Ficsonium Fuel Rod.
