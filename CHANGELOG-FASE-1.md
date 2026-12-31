# Fase 1 — BUGS em 3 línguas

## O que mudou
- Novos docs/BUGS.en.md e docs/BUGS.es.md (tradução de docs/BUGS.md, que não mudou).
- app/build.py copia os três para a dist.
- README_dist.en/es apontam para o BUGS da sua língua.
- README.md, app/README.md e AGENTS.md atualizados; os três BUGS atualizam-se juntos.
- Novo tests/test_docs.py: mesmas secções, pontos e referências de código nas 3 línguas.

## Ficheiros
- docs/BUGS.en.md, docs/BUGS.es.md
- app/build.py, app/README.md
- app/resources/README_dist.en.md, app/resources/README_dist.es.md
- README.md, AGENTS.md
- tests/test_docs.py
- docs/planeamento/melhorias_ui.md, docs/ROADMAP.md

## Como testar
1. Descompactar por cima do projeto.
2. python -m pytest tests -q
3. python app/build.py e confirmar BUGS.md, BUGS.en.md e BUGS.es.md em dist/SatisfactoryPlaner/.

## Limitações e notas
- O .exe não foi gerado (ambiente Linux); a cópia foi verificada com o PyInstaller simulado.
- O BUGS refere o ROADMAP.md, que só existe em português e não vai para a dist (já era assim).
- Nomes de itens e peças do jogo ficaram em inglês, como no original.
- Testes em Python 3.12.3 (o projeto usa 3.13).
- Sem capturas: não há mudanças visuais.
