Source (how this was extracted)
The live page (https://satisfactory-calculator.com/en/planners/production) is behind a Cloudflare challenge, so its rendered/runtime assets couldn't be fetched directly from this environment. The logic below was extracted from the public repository that implements this planner: AnthorNet/SC-ProductionPlanner (JS), especially:
- src/SCPP.js (UI/controller)
- src/Worker/Wrapper.js, src/Worker/{Simple,Realistic}.js, src/ProductionWorker.js (worker pipeline)
- src/Solver/{Simple,Realistic}.js (plan -> graph data)
- src/LinearProgram/{GameData,Solver,Flows,Simplex}.js (game-data normalization + LP planning + flow graph)
- src/Renderer/{Layout,Renderer,Router}.js (graph layout + Canvas rendering + manual rerouting)
Logic behind the production graphs
1) High-level pipeline
1. Load game data (SCPP.start)
- Fetches .../{language}/api/game?v=... (buildings, items/tools, recipes).
- Optionally merges activated mod data into the same maps.
- Stores buildingsData, itemsData, recipesData.
2. Create the renderer (SCPP.initiateGraph)
- new Renderer(#productionNetwork, { buildings, items, language }).
- Renderer owns a <canvas>, view transform (pan/zoom), image cache, hit-testing, drag state.
3. On form change / calculate (SCPP.calculate)
- Collects form state into formData (requested outputs/inputs, recipe selections, view, extraction settings, overclock/somersloop options, max belt/pipe, direction, edge style, etc.).
- Resets graph/lists, spawns a Web Worker (SCPP-Simple.js or SCPP-Realistic.js).
- Worker is same-origin-blob loading the built script (or a module worker in unbundled mode).
4. Worker computes a plan and emits messages
- Worker_Wrapper parses form data, normalizes options, builds a solver request, posts updateUrl.
- Concrete solver (Simple or Realistic) runs the LP, converts the result into graph nodes/edges, posts:
- updateGraphNetwork (nodes, edges, direction, edgeStyle)
- updateTreeList / updateItemsList / updateBuildingsList
- updateRequiredPower, selectAltRecipes, updateRequestedQuantities (maximize flow), done, notices/loader updates.
5. Main thread renders
- SCPP.updateGraphNetwork -> renderer.setGraph(nodes, edges, direction, edgeStyle).
- Layout is computed, then drawn on Canvas; loader hidden after the next animation frame.
2) Graph data model (what the renderer receives)
Both views emit the same shape:
graphNodes.push({ data: { ... } });
graphEdges.push({ data: { id, source, target, itemId, qty } });
Common node kinds (data.nodeType):
- productionBuilding — a recipe/extractor machine node (has buildingType, recipe, itemOut, qtyProducedDefault, qtyUsed, clockSpeed, image, optionally isProductionBoosted).
- mainNode — a requested output item node (itemId, qty).
- lastNodeItem / byProductItem — raw/input/missing/surplus item nodes (itemId, neededQty).
- merger / splitter — logistic nodes (itemId), used by the Realistic view.
Edges carry item flow: source node id -> target node id, for a specific itemId and qty (per minute; see units below).
3) Game-data normalization (LinearProgram/GameData.js)
prepareGameData({buildings,items,recipes}, {partsCostMultiplier}) builds a solver-friendly model:
- Units: all rates are per minute at 100% clock. Fluids (liquid/gas) are converted to m³ (game stack amounts / 1000) internally.
- Items: keeps name/category/fluid/image/color/sink points; builds className lookup.
- Buildings: keeps power/extraction/overclock exponent/image/category; assigns amplifierSlots (somersloop slots) per building type.
- Recipes:
- Drops non-automated producers (build gun, workbench, etc.) and non-automated categories.
- Resolves ingredient/product class names to item ids; applies partsCostMultiplier to ingredient amounts (rounded to whole game units, min 1), not to products/duration.
- Extraction recipes (item -> itself, extraction producers) become resources entries (item -> extractors/recipes) instead of normal recipes.
- Normal recipes store ingredients/products as per-minute rates and a power value (MW at 100%; generators negative; variable-power buildings use average).
- Classifies recipes as standard / alternate / conversion (with specific TurboFuel/EnrichedCoal exceptions treated as standard).
Also exports extractionRateFor(building, purity) (falls back to RP_Normal, important for water).
4) Production planning = linear program (LinearProgram/Solver.js)
The planner computes what to build with an LP (solved lexicographically).
Variables (all >= 0, per minute)
- x_r — machines-equivalent running recipe r at 100% clock (fractional).
- s_i — raw resource i extracted.
- u_i — provided input i used (bounded by available input).
- e_i — surplus/by-product left over.
- d_i — deficit (unproducible/missing) item amount (should be 0).
- λ — output scale (only in maximize mode).
- z_i — extra output above the requested ratio in maximize mode.
- y_rk — machines of recipe r running with k somersloops (amplification).
Per-item balance constraint
For each item i:
Σ_r rate_ir * x_r  +  s_i  +  u_i  +  d_i  −  e_i  =  target_i
(or ratio_i * λ + z_i in maximize mode)
Objectives (lexicographic priority)
- Deficits are handled first so impossible requests still return a usable/diagnosable plan.
- Then objectives by chosen mode (optimizeFor): e.g. resources, buildings (default), or power, resources, buildings, etc. (alternates forces selected alternates; see below).
- In maximize mode, scale λ is maximized, then extra output use, then normal cost objectives.
Important request/solver behaviors
- Targets vs maximize: normal mode uses fixed targets; "Maximize" passes ratios (maximize) and caps/can restrict inputs (capInputs) so outputs are scaled from provided inputs.
- Alternate handling:
- forceOutputs/forceAll can force selected alternates to be the one making relevant items.
- If forcing makes the plan infeasible/missing, it retries by completing with needed alternates (a few rounds), else relaxes forcing and returns a warning (alternates_not_forced / alternates_added).
- Extraction: resource supply uses selected extractor building + purity (extractionRateFor); default extraction choices differ by view.
- Somersloops (amplification):
- LP can place amplified machines fractionally; post-processing rounds to whole amplified machines (greedy) then refines with a small branch-and-bound (node/time limited) because somersloops are discrete per machine.
- Can be restricted to recipes (amplifiable) and respects max belt/pipe rate constraints.
- maxLevel interaction (Realistic): if a limited-level plan amplified recipes beyond the kept depth, it re-solves allowing amplification only within the kept recipes.
The solver returns a structured plan (status, recipes with machines/clock/amplified splits, resources, inputs, outputs, surplus, missing, power, warnings, etc.) plus flows built from balances.
5) Balances -> flow graph (LinearProgram/Flows.js)
buildFlows(plan) converts the solved per-item balances into a graph of material movements:
- Creates nodes for: recipe:*, resource:*, input:*, missing:*, output:*, surplus:*.
- For each item, collects producers (positive net/output side) and consumers (negative/input side).
- Matches producers to consumers with a greedy north-west-corner rule (deterministic for a given plan).
- Emits one edge per matched chunk: source -> target with item and qty.
- Property: at most roughly (producers + consumers - 1) edges per item, which keeps graphs readable and reduces crossings/split complexity.
This plan.flows is the logical flow graph; views may transform it further.
6) Turning a plan into drawable graph nodes/edges
A. Simple view (Solver/Simple.js)
- Uses fastest extraction defaults (ignores Realistic extraction picks).
- Calls solveProduction(...). Handles "maximize" button special case (sendMaximizedQuantities: fills quantities and asks UI to rerun normal calc, or retries/falls back).
- buildGraph(game, plan):
- Maps flow node ids (recipe:..., resource:...) to graph node ids.
- For each plan.flows.nodes:
- recipe -> productionBuilding node (main product, machines-equivalent qty, 100% clock, building image).
- resource -> extractor productionBuilding if known rate/building exists, else plain item node.
- missing -> lastNodeItem; input/surplus -> byProductItem; output -> mainNode (skips zero outputs).
- For each plan.flows.edges -> graph edge with same source/target/item/qty.
- Quantities are converted to "internal" display units for graph (fluids * 1000, i.e. back to litres-like internal units used by the UI/graph).
- Also computes building/power totals for lists; tree traversal guards against cycles (treePath).
B. Realistic view (Solver/Realistic.js)
Realistic builds a physical manufacturable graph (machines/belts/ports/manifolds).
1. Solve LP with selected extraction, somersloops, max belt/pipe rates (maxRates).
2. maxLevel cut (optional): computes recipe depths from requested outputs over flows; keeps demand only up to maxLevel (amplified machines first when partially kept). Items beyond the limit become "last node" inputs; raw resources remain extractors.
3. buildPhysicalGraph(game, plan, flows):
- Converts units to internal graph units; knows fluid vs solid belt/pipe max.
- For each flow node creates physical units:
- Recipe nodes -> machine groups (base + amplified parts, net rates per machine, belt clock limit).
- Resource nodes -> extractor units (or plain item node if unknown).
- Output/input/surplus/missing/lastNode -> item nodes, splitting outputs/inputs into belt-sized chunks.
- Power shards allocation (allocatePowerShards): distributes available shards to eligible groups (respecting overclock options and belt/pipe cap, max 250%) to reduce building count, prioritizing cheapest shard savings.
- Instantiate buildings: emits productionBuilding nodes per actual machine (split by clock/belt limits; amplified machines keep somersloops and boosted rates).
- Wire physically item-by-item using north-west-corner matching between physical producer/consumer units that appear in plan flows. This yields contiguous connections and minimizes split/merge points. Edges get stable ids source_target_item.
4. buildManifolds() (when enabled):
- Mergers: groups edges with same target + itemId into merger nodes (respecting max belt/pipe). Builds 2-input merger chains (merger_k nodes/edges), rewires sources through mergers.
- Splitters: groups edges with same source + itemId into splitter nodes similarly, rewiring to targets.
- Removes merged/split original edges and inserts logistic nodes/edges.
5. Cleans undefined holes, posts graph/lists/power.
7) Layout algorithm (Renderer/Layout.js, computeLayout)
The layout is a custom layered (Sugiyama-style) DAG layout implemented without a layout library. It computes node positions and orthogonal edge routes in a canonical flow frame, then rotates/flips to the chosen direction.
Input/options
- dataNodes/dataEdges in {data} form.
- Options: direction (RIGHT/LEFT/DOWN/UP), spacing, nodeSize(data), nodeSlots(data), portPerEdge(data), etc.
- Uses a canonical coordinate system: a = along-flow axis, c = cross-flow axis.
Steps
 1. Build internal graph
- Dedup nodes by id, copy size/slot/per-edge metadata.
- Create edges between existing distinct nodes; store adjacency (in/out) and reverse flag support.
 2. Cycle breaking (breakCycles)
- Iterative DFS from sources; edges encountered to a stack-active node are marked reversed (back edges). This makes ranking acyclic while preserving natural flow direction.
 3. Rank assignment (assignRanks)
- Longest-path layering from sources on the acyclic view (Kahn/topological order).
- Pull pure sources close to their first consumers (so raw resources don't float far left unnecessarily).
- Force mainNode outputs with no successors onto the last layer.
- Normalize isolated nodes to first layer.
 4. Dummy nodes for long edges (insertDummies)
- Edges spanning multiple ranks get dummy nodes per crossed layer (chain), so routing/ordering works layer-by-layer.
- Reversed edges get a special chain path that goes out and back across layers appropriately.
 5. Ordering to reduce crossings (orderLayers)
- Builds layer link pairs between adjacent layers.
- Initial order: DFS grouping from the last layer to keep suppliers grouped.
- Repeated barycenter sweeps (down/up, 24 iterations max or until 0 crossings), keeping best crossing count.
- transpose pass swaps adjacent nodes while it reduces crossings.
- Crossing count uses inversion counting (Fenwick tree) per adjacent-layer pair.
 6. Port assignment (assignPorts)
- For each real node side (in/out): groups connected edges by item id (or per-edge for splitters/mergers).
- Orders ports by barycenter of neighbor positions to reduce local crossings.
- Creates fixed slot arrays (at least as many as building slots / used ports); spreads used ports across slots.
- Stores port metadata (node, side, index, count, item, edges, offset) and links edges to sourcePort/targetPort.
- Grows node cross-size to fit port pitch; keeps square nodes square when needed.
- Runs twice (before/after positioning) so ports reflect final neighbor positions.
 7. Positioning (assignPositions)
- Objective: align connected ports across layers while preserving layer order and minimum spacing.
- Builds weighted springs between consecutive points along each edge path (real node ports and dummy chain points). Dummies get stronger weights to straighten lines.
- Initializes/keeps packed coordinates per layer.
- Iterative sweeps (forward/backward): for each node computes weighted desired position from springs, then solves a constrained placement.
- Constrained placement uses weighted isotonic regression (pool adjacent violators) on q_i = c_i - S_i to keep non-decreasing order with minimum gaps.
- Normalizes top bound to 0.
 8. Straighten long chains (straightenChains)
- Post-process for long edges: replaces staircase dummy drift with as few straight horizontal/vertical runs as possible.
- For each chain segment, finds the longest run sharing a free interval in all involved layers, clamps to source/target port level when possible.
 9. Orthogonal channel routing (routeEdges / assignTracks)
- Space between layers is a "channel"; each edge is segmented per channel crossing.
- Segments that jog get a track; straight segments may get a tiny jog in channel middle when nearly aligned.
- Backward/reversed edges are routed with U-turn semantics.
- Segments sharing the same port are unioned to share a track (reduces visual clutter).
- Tracks are ordered/packed to avoid crossings and keep distance (trackSpacing), with special ordering for descending/rising/U-turn segments.
10. Project to screen (toScreen)
- Computes layer/channel along-positions from node thickness and required track/label space.
- Converts canonical (a,c) to screen (x,y) based on direction (RIGHT direct, LEFT mirrored, DOWN/UP axis-swapped/mirrored).
- Emits final nodes with absolute bounds and port screen coords + outward direction (dx,dy).
- Emits edges as simplified polylines (points), with source/target ids and reversed flag.
- Returns nodes, edges, direction, bounds.
8) Canvas rendering & interaction (Renderer/Renderer.js + Router.js)
Rendering
- Canvas 2D, DPR-aware resize via ResizeObserver.
- setGraph() stores layout, builds lookup maps (nodesById, edgesByNode, edge-to-port links), computes edge bounds, shapes oblique lines, stores "home" positions/routes for drag reset.
- fit() computes scale/offset to fit graph bounds with padding.
- Draw order (draw()): grid -> edges -> nodes. Highlighted edges (hovered node connections) are drawn stronger/animated; others dimmed.
- Nodes:
- Rounded card (square for building/item/logistic; logistic smaller).
- Image (or centered label if no image) and name; building nodes show performance % (from qtyUsed/qtyProducedDefault).
- Ports drawn as circles on node sides; logistic ports small, item ports larger with item icon.
- Port labels (when enabled) show item name + rounded qty (from connected edge qty); labels avoid overlapping and can be hidden near opposite port labels for same-labelled short edges.
- Label/port text scales up when zoomed out (capped) for readability.
- Edges:
- Orthogonal polylines by default; edgeStyle='oblique' slants jogs (30°/45° when feasible) via slanted(), with collision checks against other segments.
- Optional flow animation (moving dashes) for highlighted edges when motion not reduced.
- Arrowhead at target.
- End-labels near ports (hidden if both ends same-labeled and close, or if colliding badly).
Interaction
- Pan: pointer drag on empty space.
- Zoom: mouse wheel zoom-at-cursor; pinch gesture supported.
- Hover: hit-tests node rectangles; highlights connected edges.
- Click: selects node and calls onNodeClick if no drag movement occurred.
- Drag nodes:
- Node follows pointer, snapped to a grid.
- Dragging is deferred to animation frame (pendingDrag) because rerouting is expensive.
- On move (moveNode): node and its ports shift; connected edges are rerouted.
- Edge reroute strategy:
- If endpoints not axis-aligned, try a simple straight L/Z candidate; accept it if it doesn't cross node obstacles.
- Otherwise call Router.routeAround(sourcePort,targetPort,obstacles,otherLines) to find an orthogonal obstacle-avoiding path (A* on sparse grid; costs include bends and proximity to existing lines; tries local region first, then full bounds).
- If node is dragged back near its original "home" position, restore home position and original edge routes.
- On drag end, final reroute is applied.
Manual rerouter (Renderer/Router.js)
- Builds candidate X/Y grid lines from port stubs, obstacle margins, region bounds, and nearby existing segments.
- Blocks moves crossing inflated obstacles; adds penalty for running near existing lines.
- A* search (binary heap) minimizes path length + bend penalty (+ near-line penalty), with directional stub constraints (must leave/enter ports outward).
- Returns simplified orthogonal polyline; falls back to null if no path.
9) Practical mental model
- Solver decides production math (recipes, rates, resources, power, alternates, somersloops).
- Flow builder decides logical item connections.
- Simple/Realistic solver adapters decide graph semantics (logical plan nodes vs physical machines/manifolds).
- Layout decides where nodes/ports/lines go (layered DAG layout + orthogonal channel routing).
- Renderer draws and makes it interactive (Canvas, pan/zoom/drag, labels, highlight, optional oblique edges and reroute-around-obstacles on manual moves).