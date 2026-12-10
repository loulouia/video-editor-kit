"""Gera <projeto>/composicao/index.html (HyperFrames) a partir de edicao.json + transcricao/aroll.words.json, com os
valores do ESTILO (padroes/<nome>/padrao.json) e da MARCA (marcas/<nome>/marca.json).

A composição é uma só em todo estilo (unificação, parte 2b, 2026-12-04): motor/gerar_layouts.py, por cima do vídeo
montado pelo motor/montar_layouts.py (o Narrado, pelo motor/montar_narrado.py; o Tutorial Caderno, pelo motor/caderno.py,
que também põe a folha como uma camada); depois, os efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py).

Uso: python motor/gerar.py projetos/<video>
"""
import os, runpy, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto

AQUI = os.path.dirname(os.path.abspath(__file__))
P = Projeto(sys.argv[1])

runpy.run_path(os.path.join(AQUI, "gerar_layouts.py"), run_name="__main__")
for _av in __import__("efeitos_visuais").aplicar(P):      # efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py)
    print("⚠️ ", _av)
