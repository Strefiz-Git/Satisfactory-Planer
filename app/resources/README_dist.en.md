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
     zooms, dragging moves and hovering highlights a material's chain. A large graph opens at
     the start of the chain; key 0 shows it all.
   - **Floor plan**: one floor at a time, on the foundation grid. “Filter” hides belts and pipes, all or by material.
   - **Checklist**: construction steps by floor and group, with progress.
     You can tick a whole group (and undo), search, hide completed steps, show a step on the
     floor plan (Enter) and check the materials.

Top bar: **New**, **Open**, **Save**, **Export** (**PNG image**: the floor plan if you are on
that tab, otherwise the graph; or **Text**) and **Settings** (theme, language, text size and
defaults).

## If a new game version is out

1. In **Options → Import the game's en-US.json**, pick
   `CommunityResources/Docs/en-US.json` from your installation. No restart is needed.
2. If an icon is missing (initials appear), follow **Icons (FModel)** below.
3. With Python installed, check the data with `python scripts/validate_data.py`.

## Icons (FModel)

The icons are not in the repository: they belong to Coffee Stain Studios, are for personal
use and must not be redistributed. Extract them from your own copy of the game. Do not
download them from sites that forbid it.

You need Satisfactory installed, [FModel](https://fmodel.app/) and Python 3. The commands
are for PowerShell, **in the folder that contains `data/` and `scripts/`**. First install
the script's dependencies:

```powershell
pip install requests beautifulsoup4
```

1. In FModel, open `Directory` > `Selector`. Under “Add Undetected Game”, name
   `Satisfactory`, directory = the game's install folder. Press the **+** button (not OK),
   choose `GAME_UE5_6` in “UE Versions”, then `OK`.
2. `Settings` > `General` > `Custom Versions`: replace all the text with the contents of
   `<game>\CommunityResources\CustomVersions.json` (the file is UTF-16 LE).
3. On the same screen, tick `Local Mapping File` and choose
   `<game>\CommunityResources\FactoryGame.usmap`.
4. `Settings` > `Models`: `Texture Format` = `PNG`. Press `OK` and restart FModel.
5. In the `Archives` tab, select `FactoryGame-Windows.utoc` and press `Load`.
6. In `Folders`, right-click `FactoryGame/Content/FactoryGame` >
   `Save Folder's Packages Textures`. This exports every texture, so it takes a while and
   uses a lot of disk space. The output folder is in `Settings` > `General`
   (`Output Directory`).
7. Copy only the textures that are icons and import them. Replace `<FModel output folder>` with the
   output folder:

   ```powershell
   $nomes = Select-String -Path data\image_map\*.json -Pattern '"icon_texture":\s*"([^"]+)"' |
       ForEach-Object { $_.Matches[0].Groups[1].Value } | Sort-Object -Unique
   New-Item -ItemType Directory -Force C:\Temp\sf_icons | Out-Null
   Get-ChildItem "<FModel output folder>" -Recurse -Filter *.png |
       Where-Object { $nomes -contains $_.BaseName } | Copy-Item -Destination C:\Temp\sf_icons
   python scripts/satisfactory_data.py fmodel C:\Temp\sf_icons
   ```

   The filter is needed: without it, other textures with similar names can overwrite
   icons. Do not filter by `IconDesc` only: icons would be missing, including the belts.
8. Restart the app. The script puts the files in `images/<ClassName>.png`.

In the Codex, these 7 have no texture recorded in `data/image_map/`, so step 7 does not create them:
`Build_BlueprintDesigner_Mk3_C`, `Build_PillarTop_C`,
`Build_Wall_Conveyor_8x4_04_Steel_C`, `Build_XmassLightsLine_C`, `Build_XmassTree_C`,
`Desc_HardDrive_C`, `Desc_ResourceSinkCoupon_C`.
For each one, find the icon in FModel and save it by hand as `images/<ClassName>.png`.
Without them the app shows initials.

Step 7 also updates `data/images_missing.json` and `data/image_map/index.json`
(local state: do not commit those changes).

## Limits and licences

Known limits are in `BUGS.en.md`. The code is MIT (`LICENSE`). The game icons belong to
Coffee Stain Studios and are for personal use.
