"""Deixa um vídeo pronto pra ser montado de novo, mesmo depois da entrega (que apaga os arquivos grandes).

Uso: python motor/restaurar.py projetos/<slug>            (só confere e refaz o que falta)
     python motor/restaurar.py projetos/<slug> --montar   (e depois monta: montar_layouts.py + gerar.py)

O que confere e refaz, sem tocar no que existe:
  - o vídeo dela cortado (composicao/assets/aroll.mp4): motor/cortes.py a partir do bruto e do cortes.json;
  - o mapa do rosto (cache/rosto.json ou rosto_rapido.json): motor/rosto.py --rapido;
  - cada imagem/vídeo do edicao.json em composicao/assets/img: copia do insercoes/<bruto>/ ou da opção guardada
    no midias.json (ajuste._arquivo_local); vídeo escolhido que não está no computador é baixado de novo;
  - o recorte dela (cache/subject.webm), só se algum trecho usa a tela verde.
Usado pelo Ajuste fino (ajuste.py) e pelo projeto do CapCut (capcut.py) — Amanda, 2026-11-12.
"""
import glob, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, HYPERFRAMES_VERSION, hyperframes

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = [sys.executable, "-I"]


def _dur(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _achar_midia(P, nome, MJ, dur=None):
    """onde está, no computador, o arquivo que o edicao.json chama de img/<nome>. Ordem (2026-11-12, C0290): primeiro o
    arquivo de MESMO NOME em insercoes/<bruto>/ — é exatamente o que ela aprovou (vídeo já cortado no trecho, print
    em tamanho cheio); depois a cópia guardada da opção; só por último baixar de novo pelo link. Baixar primeiro
    trocava um trecho de 4 s pelo vídeo inteiro do YouTube e um print pela miniatura do painel."""
    import ajuste
    base = os.path.basename(nome)
    bruto = os.path.splitext(P.p.get("bruto", ""))[0]
    for d in (os.path.join(RAIZ, "insercoes", bruto), os.path.join(RAIZ, "insercoes", P.p.get("bruto", ""))):
        for f in sorted(glob.glob(os.path.join(d, "**", base), recursive=True), key=lambda f: "outras-opcoes" in f):
            return f
    opcoes = [o for L in MJ.get("lugares") or [] for o in L.get("opcoes") or [] if o.get("arquivo") in (base, nome)]
    for o in opcoes:
        for k in ("local", "guardada"):
            f = o.get(k) and (o[k] if os.path.isabs(o[k]) else os.path.join(RAIZ, o[k]))
            if f and os.path.exists(f):
                return f
    # um PEDAÇO de vídeo que ela escolheu (aba Mídias ou Ajuste fino, "_a<seg>s" no nome): baixa de novo só aquele pedaço,
    # nunca o vídeo inteiro do começo (Amanda, 2026-11-24: revisão pra todo projeto futuro; nas clientes com Drive o
    # pedaço pode ter saído do Mac)
    mm = re.search(r"_a(\d+)s\.\w+$", base)
    for o in opcoes:
        ini = next((o[k] for k in ("trecho_baixado", "inicio_dela") if isinstance(o.get(k), (int, float))), None)
        ini = ini if ini is not None else (int(mm.group(1)) if mm else None)
        if o.get("link") and ini is not None:
            import midias_trecho as MT
            dest = P.path("composicao", "assets", "img", base)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            fim = ini + int(round(max(dur or 14, 0.5) + 1))
            return dest if not MT._baixar(o["link"], ini, fim, dest) else None
    for o in opcoes:
        if o.get("link") and ajuste._baixar(P, o, P.path("composicao", "assets", "img", base)):
            return P.path("composicao", "assets", "img", base)
    return None


def usa_tela_verde(P):
    """algum trecho do vídeo usa layout com ela recortada (tela verde)?"""
    LS = P.S.get("layouts") or {}
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in LS.get(g, [])} if isinstance(LS, dict) else {}
    return any(c.get("tipo") == "recorte" for t in P.edicao().get("trechos", [])
               for c in LAY.get(t.get("layout"), {}).get("camadas", []))


def precisa_recorte(P):
    """o vídeo precisa do recorte dela: tela verde (padrão com layouts) ou fundo mesclado / texto atrás (padrões antigos,
    compor_camadas.py)"""
    if usa_tela_verde(P):
        return True
    E = P.edicao()
    if "trechos" in E or not (E.get("topo_mesclado") or E.get("texto_atras")):
        return False
    comp = P.path("composicao", "assets", "aroll_comp.mp4")     # já juntado e a edição não mudou depois: não precisa
    return not os.path.exists(comp) or os.path.getmtime(P.path("edicao.json")) > os.path.getmtime(comp) + 2


def restaurar(pj, avisar=print):
    """refaz o que falta. Devolve a lista do que não deu pra refazer (em português claro)."""
    P = Projeto(pj)
    E = P.edicao()
    falta = []
    assets = P.path("composicao", "assets")
    os.makedirs(os.path.join(assets, "img"), exist_ok=True)
    os.makedirs(P.path("cache"), exist_ok=True)
    import armazem
    if armazem.modo() == "drive":    # depois da entrega as cópias do Mac podem ter sido apagadas: as inserções voltam do Drive
        try:
            armazem.garantir_pasta(f"insercoes/{os.path.splitext(P.p.get('bruto', ''))[0]}")
        except Exception as e:
            falta.append(f"não consegui trazer as imagens do Drive ({str(e)[:100]})")

    aroll = os.path.join(assets, "aroll.mp4")
    if not os.path.exists(aroll) or abs(_dur(aroll) - E.get("duracao", 0)) > 0.5:
        if armazem.modo() == "drive":   # o bruto volta do Drive (todas as partes)
            try:
                for b in P.p.get("brutos") or [P.p.get("bruto")]:
                    if b:
                        avisar(f"baixando do Drive o vídeo gravado ({b})…")
                        armazem.garantir(f"brutos/{b}")
            except Exception as e:
                return [f"não consegui baixar do Drive o vídeo gravado ({str(e)[:100]})"]
        bruto = os.path.join(RAIZ, "brutos", P.p.get("bruto", ""))
        if not P.p.get("brutos") and not os.path.exists(bruto):
            return [f"o vídeo gravado ({P.p.get('bruto')}) não está mais na pasta brutos"]
        avisar("refazendo o vídeo cortado a partir do bruto…")
        subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, bruto], check=True, capture_output=True)
        if abs(_dur(aroll) - E.get("duracao", 0)) > 0.5:
            falta.append(f"o vídeo cortado saiu com {_dur(aroll):.1f} s, e a edição tem {E.get('duracao', 0):.1f} s")

    # tela verde (estilos com layouts): a montagem recorta só os momentos que pedem (montar_layouts.recorte_trecho); o
    # vídeo inteiro aqui levava ~9 min a cada Salvar e refazer que tirava um trecho (Amanda, 2026-11-24: "15min só para
    # incluir na frente de um dos momentos uma palavra que foi cortada?")
    if precisa_recorte(P) and not usa_tela_verde(P) and not os.path.exists(P.path("cache", "subject.webm")):
        avisar("refazendo o seu recorte…")
        subprocess.run([*hyperframes(), "remove-background", aroll,
                        "-o", P.path("cache", "subject.webm")], check=True, capture_output=True)
        if os.path.exists(P.path("cache", "rosto.json")):     # só ela no recorte (o remove-background pega todo mundo)
            subprocess.run(PY + [os.path.join(AQUI, "recorte_pessoa.py"), P.dir], capture_output=True)

    if not any(os.path.exists(P.path("cache", f)) for f in ("rosto.json", "rosto_rapido.json")):
        avisar("refazendo o mapa do rosto…")
        sub = P.path("cache", "subject.webm")
        if os.path.exists(sub):     # com o recorte: o mapa completo (como no preview) e só ela no recorte
            subprocess.run(PY + [os.path.join(AQUI, "rosto.py"), aroll, sub, P.path("cache", "rosto.json")],
                           check=True, capture_output=True)
            subprocess.run(PY + [os.path.join(AQUI, "recorte_pessoa.py"), P.dir], capture_output=True)
        else:
            subprocess.run(PY + [os.path.join(AQUI, "rosto.py"), aroll, "--rapido", P.path("cache", "rosto_rapido.json")],
                           check=True, capture_output=True)

    MJ = {}
    if os.path.exists(P.path("midias.json")):
        MJ = json.load(open(P.path("midias.json"), encoding="utf-8"))
    for t in E.get("trechos", []):
        for src in (t.get("midias") or {}).values():
            a = src if isinstance(src, str) else (src or {}).get("arquivo")
            if not a or a == "aroll" or os.path.exists(os.path.join(assets, a)):
                continue
            f = _achar_midia(P, a, MJ, t.get("ate", 0) - t.get("de", 0))
            if f:
                if os.path.abspath(f) != os.path.abspath(os.path.join(assets, a)):
                    os.makedirs(os.path.dirname(os.path.join(assets, a)), exist_ok=True)
                    shutil.copy2(f, os.path.join(assets, a))
            else:
                falta.append(f"{int(t['de'] // 60)}:{int(t['de'] % 60):02d}: não achei a imagem {os.path.basename(a)}")

    return falta


def montar(pj, capcut=False):
    """monta de novo: padrão com layouts = montar_layouts.py; padrões antigos = compor_camadas.py (fundo mesclado, texto
    atrás); depois o gerar.py. capcut=True (só o botão do CapCut): nos antigos o gerar.py também grava os dados do projeto
    do CapCut (VE_CAPCUT=1)"""
    _p = Projeto(pj)
    from config import passos_montagem
    env = dict(os.environ, VE_CAPCUT="1") if capcut else None
    for passo in passos_montagem(_p.S, _p.edicao()):
        r = subprocess.run(PY + [os.path.join(AQUI, passo), os.path.abspath(pj)], capture_output=True, text=True, env=env)
        if r.returncode:
            raise RuntimeError(f"{passo}: {(r.stderr or r.stdout)[-600:]}")


if __name__ == "__main__":
    pj = sys.argv[1]
    f = restaurar(pj)
    for x in f:
        print("⚠️ ", x)
    if f:
        sys.exit(1)       # falta algo: montar agora quebraria no meio (ex.: imagem que não está em lugar nenhum)
    if "--montar" in sys.argv:
        montar(pj)
        print("montado")
