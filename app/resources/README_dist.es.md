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
     arrastrar mueve y pasar el ratón resalta la cadena de un material.
   - **Plano**: una planta cada vez, sobre la cuadrícula de cimientos.
   - **Lista de construcción**: pasos para construir y materiales.

Barra superior: **Nuevo**, **Abrir**, **Guardar**, **Exportar PNG** (el plano si estás en esa
pestaña; si no, el grafo), **Exportar texto** y **Predeterminados**.

## Si sale una versión nueva del juego

1. En **Opciones → Importar el en-US.json del juego**, elige
   `CommunityResources/Docs/en-US.json` de tu instalación. No hace falta reiniciar.
2. Si falta un icono (aparecen las iniciales), exporta el PNG con FModel a
   `images/<ClassName>.png`. No descargues iconos de sitios que lo prohíban.
3. Con Python instalado, comprueba los datos con `python scripts/validate_data.py`.

## Límites y licencias

Los límites conocidos están en `BUGS.es.md`. El código es MIT (`LICENSE`). Los iconos del juego
pertenecen a Coffee Stain Studios y son para uso personal.
