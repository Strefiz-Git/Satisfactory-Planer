# ROADMAP

Levantamento de 30/12/2026. **[V]** = confirmado a correr ou a ler o código neste levantamento.
**[R]** = reportado em `BUGS.md`, `TODO.md` ou `PlaningFase/`, não reconfirmado.

## Já feito (o README ainda dá o `dist/README.md` como futuro)

- Ícone da aplicação (`app/main.py`, `app/build.py`, `app/resources/`). [V]
- `README.md` dentro de `dist/` (copiado de `app/resources/README_dist.md`). [V]
- Barra de estado com a fase e a percentagem, e botão Cancelar. [V]
- Aviso «Ainda não desbloqueado» em belts, pipes e Smart Splitter. [V]
- Saltos nos cruzamentos, no Grafo e na Planta. [V]

## P0 — Não perder trabalho

- [x] Checklist: o progresso perde-se quando o plano muda. De 10 para 11 Modular Frames/min
      sobrevive 1 de 229 passos. Os ids incluem número da peça, coordenadas e texto. [V]
- [x] Não há aviso de alterações por guardar em Novo, Abrir e ao fechar. [V]
- [x] Guardar substitui sem perguntar um projeto com o mesmo nome. [V]
- [x] «Exportar texto» não trata erros de escrita. [V]

## P1 — Entradas e mensagens

- [x] Taxa ou clock não numéricos mostram «Invalid literal for Fraction». [V]
- [x] Clock de node aceita 999 % sem aviso (o máximo do jogo é 250 %). [V]
- [x] Power shards dos extratores com clock acima de 100 % não são contados. [V]
- [x] Nodes insuficientes: a mensagem não diz qual recurso falta nem quanto. [V]
- [x] Depois de importar o `en-US.json` é preciso reiniciar a aplicação. [V]

## P2 — Grafo e Planta

- [x] Planta: limite de andares (incluindo 1 andar). [V]
- [x] Planta: limite de largura e comprimento, com erro claro se não couber. [V]
- [ ] Planta: zona Iron Ingot confusa. Ligar mergers em cadeia muda a rede: decidir antes. [R]
- [ ] Grafo: mergers ligados pelo lado errado (1 no Heavy, 2 no Fused). [R]
- [ ] Grafo: no Heavy, cerca de 5 % dos cruzamentos sem salto por falta de espaço. [V]
- [ ] Redes muito grandes: o layout melhorou (Heavy 0,6 s; Turbo Motor 4 s), mas falta medir
      o desenho completo e os itens com mais de 5000 ligações. [V]

## P3 — Funcionalidades que faltam (ideias deste levantamento, por decidir)

- [ ] Produção de energia: geradores e respetivo combustível. Os dados já têm os edifícios,
      mas o plano só calcula o consumo. É a maior lacuna.
- [ ] Resíduos nucleares, para fechar as cadeias de Plutonium e Ficsonium.
- [ ] Rede elétrica: postes e cabos na checklist.
- [ ] Atalhos (Ctrl+S, Ctrl+O, Ctrl+N) e lista de projetos recentes.
- [ ] Checklist: mostrar progresso (ex.: 40/229) e realçar na Planta a peça do passo escolhido.
- [ ] Testes automáticos no GitHub Actions.

## P4 — Um dia

- [ ] Gerar blueprints (`.sbp`). Ver as notas no `TODO.md`.
- [ ] Bombas e altura nos fluidos; comprimentos reais de belts e lifts.

## Manutenção

- [ ] `BUGS.md` diz que os cruzamentos não são resolvidos e mistura dados antigos: rever.
- [ ] `IDEAS.md` e `AGENTS.md` estão vazios.

## Por onde começar

1. Testar os saltos na app no Windows e fazer commit.
2. **Aviso de alterações por guardar e confirmação ao substituir.** Pequeno e evita perdas.
3. **Ids estáveis na checklist.** Identificar cada passo pelo que é (receita, material,
   ordem dentro do grupo) e não pelas coordenadas; migrar os projetos já guardados.
4. Validação das entradas (P1), numa só passagem.
5. Depois decidir entre limite de andares (P2) e produção de energia (P3).