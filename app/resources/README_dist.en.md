# Satisfactory Factory Planner

## Opening

Double-click `SatisfactoryPlaner.exe`. You do not need to install Python.

Keep everything together in the same folder: `SatisfactoryPlaner.exe`, `_internal/`, `data/`,
`images/`, `scripts/` and `config.json`. Your projects are kept in `projects/` and the themes
you create in `themes/`. The language (PT-PT, EN-US or Español) is chosen in the top bar and
applies when you reopen the app.

## Using it

1. **Outputs**: choose the products and the rate per minute. In reverse mode the values are
   ratios and the app produces the maximum from the nodes you list.
2. **Inputs**: add nodes (resource, purity, Miner, clock speed). Without nodes, the plan uses
   generic inputs.
3. **Options**: tier, maximum belt and pipe, Power Shards, Somersloops, optimization,
   manifold or balancer and alternate recipes. The "i" button explains each field.
4. **Calculate**: the status bar shows the current phase. "Cancel" stops it.
   - **Summary**: machines, power, resources and warnings.
   - **Graph**: Realistic or Simple view, left to right or top to bottom. The mouse wheel
     zooms, dragging moves and hovering highlights a material's chain.
   - **Floor plan**: one floor at a time, on the foundation grid.
   - **Checklist**: construction steps and materials.

Top bar: **New**, **Open**, **Save**, **Export PNG** (the floor plan if you are on that tab,
otherwise the graph), **Export text** and **Defaults**.

## If a new game version is out

1. In **Options → Import the game's en-US.json**, pick
   `CommunityResources/Docs/en-US.json` from your installation. No restart is needed.
2. If an icon is missing (initials appear), export the PNG with FModel to
   `images/<ClassName>.png`. Do not download icons from sites that forbid it.
3. With Python installed, check the data with `python scripts/validate_data.py`.

## Limits and licences

Known limits are in `BUGS.en.md`. The code is MIT (`LICENSE`). The game icons belong to
Coffee Stain Studios and are for personal use.
