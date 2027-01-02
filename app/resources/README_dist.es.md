# Planificador de fábricas de Satisfactory

## Abrir

Haz doble clic en `SatisfactoryPlaner.exe`. No hace falta instalar Python.

Mantén todo junto en la misma carpeta: `SatisfactoryPlaner.exe`, `_internal/`, `data/`,
`images/`, `scripts/` y `config.json`. Tus proyectos quedan en `projects/` y los temas que
crees en `themes/`. El idioma (PT-PT, EN-US o Español) se elige en la barra superior y se
aplica al volver a abrir la app.

## Usar

1. **Salidas**: elige los productos y la cantidad por minuto. En el modo inverso los valores
   son proporciones y la app produce el máximo con los nodos que indiques.
2. **Entradas**: añade nodos (recurso, pureza, taladro, velocidad de reloj). Sin nodos, el plan usa entradas
   genéricas.
3. **Opciones**: tier, cinta transportadora y tubería máximas, Esquirlas de energía, Somertocs,
   optimización, manifold o balanceador y recetas alternativas. El botón «i» explica cada campo.
4. **Calcular**: la barra de estado muestra la fase en curso. «Cancelar» la interrumpe.
   - **Resumen**: máquinas, energía, recursos y avisos.
   - **Grafo**: vista Realista o Simple, hacia la derecha o hacia abajo. La rueda hace zoom,
     arrastrar mueve y pasar el ratón resalta la cadena de un material. Un grafo grande se abre
     al inicio de la cadena; la tecla 0 lo muestra entero.
   - **Plano**: una planta cada vez, sobre la cuadrícula de cimientos. «Filtrar» oculta cintas y tuberías, todas o por material.
   - **Lista de construcción**: pasos para construir por planta y por grupo, con el progreso.
     Puedes marcar un grupo entero (y deshacer), buscar, ocultar los completados, ver un paso en
     el plano (Enter) y consultar los materiales.

Barra superior: **Nuevo**, **Abrir**, **Guardar**, **Exportar** (**Imagen PNG**: el plano si
estás en esa pestaña, si no, el grafo; o **Texto**) y **Ajustes** (tema, idioma, tamaño del
texto y predeterminados).

## Si sale una versión nueva del juego

1. En **Opciones → Importar el en-US.json del juego**, elige
   `CommunityResources/Docs/en-US.json` de tu instalación. No hace falta reiniciar.
2. Si falta un icono (aparecen las iniciales), sigue **Iconos (FModel)**, abajo.
3. Con Python instalado, comprueba los datos con `python scripts/validate_data.py`.

## Iconos (FModel)

Los iconos no vienen en el repositorio: son de Coffee Stain Studios, para uso personal y
sin redistribución. Cada persona los extrae de su copia del juego. No los descargues de
sitios que lo prohíban.

Necesitas Satisfactory instalado, [FModel](https://fmodel.app/) y Python 3. Los comandos
son para PowerShell, **en la carpeta que contiene `data/` y `scripts/`**. Instala primero
las dependencias del script:

```powershell
pip install requests beautifulsoup4
```

1. En FModel, abre `Directory` > `Selector`. En «Add Undetected Game», nombre
   `Satisfactory`, directorio = carpeta de instalación del juego. Pulsa el botón **+** (no
   OK), elige `GAME_UE5_6` en «UE Versions» y después `OK`.
2. `Settings` > `General` > `Custom Versions`: sustituye todo el texto por el contenido de
   `<juego>\CommunityResources\CustomVersions.json` (el archivo es UTF-16 LE).
3. En la misma pantalla, activa `Local Mapping File` y elige
   `<juego>\CommunityResources\FactoryGame.usmap`.
4. `Settings` > `Models`: `Texture Format` = `PNG`. Pulsa `OK` y reinicia FModel.
5. En la pestaña `Archives`, selecciona `FactoryGame-Windows.utoc` y pulsa `Load`.
6. En `Folders`, clic derecho en `FactoryGame/Content/FactoryGame` >
   `Save Folder's Packages Textures`. Exporta todas las texturas, así que tarda y ocupa
   bastante espacio. La carpeta de salida está en `Settings` > `General`
   (`Output Directory`).
7. Copia solo las texturas que son iconos e impórtalas. Cambia `<carpeta de salida de FModel>` por la carpeta
   de salida:

   ```powershell
   $nomes = Select-String -Path data\image_map\*.json -Pattern '"icon_texture":\s*"([^"]+)"' |
       ForEach-Object { $_.Matches[0].Groups[1].Value } | Sort-Object -Unique
   New-Item -ItemType Directory -Force C:\Temp\sf_icons | Out-Null
   Get-ChildItem "<carpeta de salida de FModel>" -Recurse -Filter *.png |
       Where-Object { $nomes -contains $_.BaseName } | Copy-Item -Destination C:\Temp\sf_icons
   python scripts/satisfactory_data.py fmodel C:\Temp\sf_icons
   ```

   El filtro es necesario: sin él, otras texturas con nombres parecidos pueden sustituir
   iconos. No filtres solo por `IconDesc`: faltarían iconos, incluidas las cintas.
8. Reinicia la app. El script deja los archivos en `images/<ClassName>.png`.

En el Codex, estos 7 no tienen textura registrada en `data/image_map/`, así que el paso 7 no los crea:
`Build_BlueprintDesigner_Mk3_C`, `Build_PillarTop_C`,
`Build_Wall_Conveyor_8x4_04_Steel_C`, `Build_XmassLightsLine_C`, `Build_XmassTree_C`,
`Desc_HardDrive_C`, `Desc_ResourceSinkCoupon_C`.
Para cada uno, busca el icono en FModel y guárdalo a mano como `images/<ClassName>.png`.
Sin ellos la app muestra las iniciales.

El paso 7 también actualiza `data/images_missing.json` y `data/image_map/index.json`
(estado local: no hagas commit de esos cambios).

## Límites y licencias

Los límites conocidos están en `BUGS.es.md`. El código es MIT (`LICENSE`). Los iconos del juego
pertenecen a Coffee Stain Studios y son para uso personal.
