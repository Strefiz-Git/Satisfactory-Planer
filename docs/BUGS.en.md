
# Missing or unexpected data (for whoever maintains data/)

- Fluids: `amount` and `per_min` are in litres and the README does not say so. The app divides by 1000.
- `shard_slots` is 0 on machines and the somersloop slots are in `shard_slot_size`.
  The app uses `shard_slot_size`.
- Smelter: `shard_slot_size` is 0, but the wiki says 1 (see the research). It stays 0.
- Extractors: `items_per_cycle` is missing. Miners: the app assumes 1 item per cycle. Water,
  oil and nitrogen: fixed values in `app/rules.py`.
- `build_cost` is empty for splitters, mergers, belts, pipes and foundations: the app uses the
  building recipe in `recipes/other.*.json`.
- `ports` only has counts, no positions. The floor plan spreads the connections over the sides.
- `images/` is not under version control (`.gitignore`): without the PNGs the app shows icons with initials. To get them with FModel, see the README.

# App limits

- Networks with more than 2500 pieces are not simulated (a warning appears).
- Nuclear Pasta and Ballistic Warp Drive give flow warnings from the simulator with Mk6 belts:
  those networks should not be built without review.
- Splits between belts into more than 600 equal parts are not exact (a warning appears).
- Manifold with split sources uses at most 99% of each belt, so that the merger does not
  unbalance the split. Not confirmed in game, and neither are the loopbacks.
- Shards and somersloops are set per machine; there is no limit on the total available.
- The Programmable Splitter is not used; the Smart Splitter only on the surplus.
- Fluids use a pipe manifold with Pipeline Junctions only; there are no pumps or height.
- The simulator treats a junction as a splitter/joiner of equal parts; it does not simulate
  pressure. When a fluid needs more than one pipe, it may fail to confirm the flow rates
  (warning in the plan). Confirm in game.
- Items that can only be picked up by hand (wood, creature remains) and nuclear power plant
  waste have no automatic chain.
- Reverse mode without partial clock: only for products made directly from resources.
- Floor plan: it is a schematic. Crossings get bridges in the drawing but are not solved in
  height, belt lengths are approximate and lifts count as belt in the materials.
  Each lift takes its own column (1.5 m between columns), without checking the real base
  of the conveyor lift or the minimum height in game. Plans with many floors (e.g.
  Packaged Ionized Fuel) end up with long horizontal runs and many crossings.
- Floor plan and graph: large networks have overlapping labels and lines.
- Graph (Heavy/Fused): some connections between mergers/splitters enter from the side
  opposite to the flow because of the column order in the layout, not the network. Cause,
  measurements and options in `ROADMAP.md` («Mergers e zona Iron Ingot», in Portuguese).
- The .exe has to be built on Windows (`python app/build.py`); it was not tested here.

# Items without an automatic chain

Confirmed by `test_every_machine_item_has_a_chain`, with everything unlocked.

- They depend on items picked up by hand (creature remains, leaves, wood, mycelia):
  Alien Protein, Alien DNA Capsule, Biomass, Solid Biofuel, Liquid Biofuel,
  Packaged Liquid Biofuel and Gas Nobelisk.
- They depend on nuclear power plant waste, which the app does not model (it cannot be picked
  up by hand): Non-Fissile Uranium, Plutonium Pellet, Encased Plutonium Cell,
  Plutonium Fuel Rod, Ficsonium and Ficsonium Fuel Rod.
