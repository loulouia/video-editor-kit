# Layouts do padrão amanda-dinamico — base da montagem

Material de referência do padrão: **não apagar**. O `PLAYBOOK.md` e o `padrao.json` do padrão partem daqui.

| Arquivo | O que é |
|---|---|
| `prova_<video>.jpg` | Folha de prova de cada um dos 6 editados (`marcas/amanda/meus-editados/`): todos os quadros, 1 por segundo, com o segundo e o código do layout atribuído. Aprovadas pela Amanda em 2026-10-27 |
| `por_segundo.txt` | Layout de cada segundo (fonte dos tempos em `../analise.md` e das folhas de prova) |
| `catalogo.json` | Bases (B1–B4) e layouts de inserção (L01–L18): nome, placeholders e exemplos (vídeo + segundo) |
| `layouts_1.jpg`, `_2.jpg`, `_3.jpg` | Catálogo em imagem: exemplos reais de cada base e de cada layout |
| `resumo.json` | Quantos segundos cada vídeo usa de cada layout |

Os quadros originais (1 por segundo) ficam em `../<video>/1s/` (gerados por `motor/analisar_referencias.py`).

Depois de corrigir `por_segundo.txt` ou `catalogo.json`, gerar tudo de novo (de dentro da pasta do projeto):

```
~/.video-skill/bin/python -I motor/layouts.py padroes/amanda-dinamico/analise --tabela
```
