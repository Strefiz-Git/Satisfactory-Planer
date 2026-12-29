# Dados do jogo para a app

Ficheiros gerados automaticamente por `scripts/satisfactory_data.py` a partir de:

1. `CommunityResources/Docs/en-US.json` da instalacao local de Satisfactory (fonte primaria, versao em `meta.json`).
2. `https://satisfactory-calculator.com` (complemento: imagens PNG, dimensoes, nº de portas, custo de construcao).

Todos os ficheiros estao em UTF-8, com `ensure_ascii=False`, e usam **o nome da classe do jogo como chave**.

| Ficheiro | Chave | Conteudo |
|---|---|---|
| `meta.json` | - | versao do jogo, build, datas, contagens, notas |
| `items.json` | `Desc_*_C` | nome, descricao, stack, forma, energia, sink points, cor de fluido, `icon_texture`, `image`, `site_category`, `recipes_produced_by`, `recipes_consumed_by`; descritores de edificios incluem `building` |
| `recipes.json` | `Recipe_*_C` | nome, `alternate`, `duration_s`, `ingredients` e `products` (`item`, `amount`, `per_min` a 100% de clock), `produced_in` (maquinas `Build_*_C`), `crafted_in` (todas as bancadas), potencia variavel, `unlocked_by` |
| `buildings.json` | `Build_*_C` | nome, descricao, `native_class`, `descriptor`, potencia e expoente, `manufacturing_speed`, `belt_speed_cm_s`, `flow_limit_m3_min`, `extract_cycle_time_s`, `shard_slots`, `size` (m), `ports`, `build_cost`, `image` |
| `unlocks.json` | `Schematic_*_C` / `Research_*_C` | nome, `tier`, `cost`, `unlocked_recipes`, `unlocked_buildings`, `unlocked_items` |
| `site_catalog.json` | classe do site | catalogo bruto do satisfactory-calculator (URLs, categorias, tamanhos, portas) |
| `image_map.json` | classe do jogo | `file`, `url`, `category`, `name`; `_meta` com contagens |
| `images_missing.json` | lista | classes sem imagem mapeada (a app deve mostrar icone com o nome) |
| `image_dead_urls.json` | lista | classes cujo URL PNG do site devolveu 404 (legado 1.0); ignoradas no mapeamento |

`images/<ClasseDoJogo>.png` contem os PNG 256x256 (uma descarga por classe, com resume).
Os icones pertencem a Coffee Stain Studios e sao para uso pessoal.

## Regenerar

```powershell
python scripts/satisfactory_data.py all
```

Opcoes uteis: `--docs CAMINHO`, `--delay 4` (respeita Crawl-delay do site),
`--image-delay 0.1`, `--details-all` (inclui detalhes de arquitetura/estruturas,
~500 paginas adicionais), `--limit N` para testes.

O script guarda o HTML em `scripts/.cache/` para nao repetir pedidos; pode apagar
essa pasta para refrescar os dados do site.

## Notas

- `per_min` e calculado para 100% de clock e velocidade base da maquina;
  overclock, somersloops e potencia variavel sao aplicados pela app.
- `mSpeed` esta em cm/s (ex.: 120 cm/s = 60 itens/min); `mFlowLimit` esta em
  m3/s (ex.: 5.0 = 300 m3/min).
- `size` e `ports` nao existem no Docs.json e vem do satisfactory-calculator;
  quando ausentes ficam a `null` (ou `{}` parcial).
