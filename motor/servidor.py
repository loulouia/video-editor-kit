#!/usr/bin/env python3
"""Servidor local do dashboard de edição. Porta 8787 por padrão.

Uso:
    python motor/servidor.py           # porta 8787
    python motor/servidor.py 3000      # porta customizada
"""
import glob, http.server, json, os, shutil, sys, mimetypes, re, subprocess, threading, time, urllib.parse
CAPCUT_RODANDO = set()
_ccm_tv = lambda: __import__("trava")   # trava.py: um CapCut rodando fora do botão (Claude no chat) também conta    # vídeos com o projeto do CapCut sendo preparado agora (some se o servidor reinicia)

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RECORTANDO = set()     # (vídeo, lugar) com o recorte da prévia sendo feito agora
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from painel import escolhas_valendo, trabalho_vivo   # trabalho_vivo: andamento real da entrega (2026-11-19)
import armazem                        # modo local (pastas no Mac) ou modo Drive (Drive da pessoa + cópia de trabalho no Mac)

_BLOCOS_CACHE = {}
_ULTIMA_INS = {}     # quando as inserções de cada vídeo foram trazidas do Drive pela última vez
_TRAZENDO_INS = set()     # vídeos com as inserções sendo trazidas do Drive agora (por trás: a página nunca espera)


def blocos_previa(pv, pd, pid, var):
    """os blocos da legenda em blocos (Elegante; Blocos 2/3 linhas do Amanda 2 e do Shelby Sapp) da frase do celular, feitos
    pelo MOTOR (legendas.py --json: legendas_texto.dividir, a mesma divisão e os mesmos destaques do vídeo; 2026-11-19), sobre a fala inteira
    e recortados no trecho do celular: [[i, j, {"linhas", "destaques", "sozinha"}]] com índices nas palavras do celular.
    None quando a frase do celular não é do vídeo cortado (aí a página usa a aproximação de antes)."""
    pf = pv.get("palavras") or []
    if not pf:
        return None
    # a fala de onde saiu a frase do celular: o vídeo cortado ou, antes do corte, o bruto (2026-11-19: antes do corte o
    # celular usava a divisão aproximada da página)
    fw = os.path.join(pd, "transcricao", "aroll.words.json" if "aroll" in str(pv.get("fonte") or "") else "bruto.words.json")
    fp = os.path.join(RAIZ, "padroes", pid, "padrao.json")
    mb = os.path.join(RAIZ, "motor", "legendas.py")
    mt = os.path.join(RAIZ, "motor", "legendas_texto.py")
    try:
        chave = (pd, pid, var, fw, json.dumps(pf), pv.get("inicio"), *(round(os.path.getmtime(f), 3) for f in (fw, fp, mb, mt)))
    except OSError:
        return None
    if chave in _BLOCOS_CACHE:
        return _BLOCOS_CACHE[chave]
    if len(_BLOCOS_CACHE) > 50:
        _BLOCOS_CACHE.clear()
    try:
        with open(fw, encoding="utf-8") as fh:
            W = json.load(fh)
        t1 = float(pv.get("inicio") or 0) + pf[0][0]
        i0 = next(i for i, w in enumerate(W) if abs(w["s"] - t1) < 0.2 and w["w"] == pf[0][1]
                  and [x["w"] for x in W[i:i + len(pf)]] == [p[1] for p in pf])
        env = dict(os.environ, VE_PADRAO_FIXO=fp, VE_LEGENDA_ESTILO=var or "", VE_PALAVRAS=fw)
        r = subprocess.run([sys.executable, "-I", mb, pd, "--json"], capture_output=True, text=True, env=env, timeout=60)
        todos = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        _BLOCOS_CACHE[chave] = None
        return None
    n, out = len(pf), []
    for item in todos:
        if len(item) < 4:
            continue
        txt, i, j, m = item
        if j < i0 or i > i0 + n - 1:
            continue
        toks = txt.split()
        toks = toks if len(toks) == j - i + 1 else [W[k]["w"].strip() for k in range(i, j + 1)]   # como a composição (gerar_layouts.tok_de)
        dentro = lambda k: i0 <= k <= i0 + n - 1
        linhas = [[k - i0 for k in ln if dentro(k)] for ln in m.get("linhas") or []]
        linhas = [ln for ln in linhas if ln]
        a_, b_ = max(i, i0), min(j, i0 + n - 1)
        out.append([a_ - i0, b_ - i0,
                    {"tok": toks[a_ - i:b_ - i + 1], "linhas": linhas, "destaques": [k - i0 for k in m.get("destaques", []) if dentro(k)],
                     "sozinha": [k - i0 for k in m.get("sozinha", []) if dentro(k)]}])
    _BLOCOS_CACHE[chave] = out
    return out


_GRUPOS_CACHE = {}


def grupos_previa(pv, L, pd):
    """(guardado: a página pergunta a cada 2 s; só refaz quando a fala, a frase ou a legenda do estilo mudam)"""
    try:
        fw = os.path.join(pd, "transcricao", "aroll.words.json" if "aroll" in str(pv.get("fonte") or "") else "bruto.words.json")
        chave = (pd, json.dumps(pv.get("palavras")), pv.get("inicio"), json.dumps(L, sort_keys=True, default=str), os.path.getmtime(fw))
    except Exception:
        return _grupos_previa(pv, L, pd)
    if chave not in _GRUPOS_CACHE:
        _GRUPOS_CACHE.clear() if len(_GRUPOS_CACHE) > 50 else None
        _GRUPOS_CACHE[chave] = _grupos_previa(pv, L, pd)
    return _GRUPOS_CACHE[chave]


def _grupos_previa(pv, L, pd):
    """os blocos da legenda da frase do celular, divididos pelo MOTOR (legendas_texto.dividir) sobre a fala INTEIRA, como
    o vídeo faz, e recortados no trecho do celular (2026-11-19: dividindo só o trecho, o último bloco saía diferente).
    Devolve [[texto, i, j]] com i, j contados nas palavras do celular."""
    import legendas_texto
    pf = pv.get("palavras") or []
    ws = [{"w": w} for _, w in pf]
    try:
        rel = "transcricao/aroll.words.json" if "aroll" in str(pv.get("fonte") or "") else "transcricao/bruto.words.json"
        with open(os.path.join(pd, rel), encoding="utf-8") as fh:
            W = json.load(fh)
        t1 = float(pv.get("inicio") or 0) + pf[0][0]
        i0 = next(i for i, w in enumerate(W) if abs(w["s"] - t1) < 0.2 and w["w"] == pf[0][1]
                  and [x["w"] for x in W[i:i + len(pf)]] == [p[1] for p in pf])
    except Exception:
        return legendas_texto.dividir(ws, L)
    n, out = len(pf), []
    for _, i, j in legendas_texto.dividir(W, L):  # noqa
        a, b = max(i, i0), min(j, i0 + n - 1)
        if a <= b:
            out.append([legendas_texto.fmt(W[a:b + 1], L).rstrip(","), a - i0, b - i0])
    return out
   # perguntas da aba Escolhas que valem pro padrão marcado
# uma gravação do painel.json por vez (Amanda, 2026-11-15: "Aprovei o preview" e a aprovação sumiu): o botão de aprovar
# manda duas gravações juntas (a aprovação e a espera provisória); as duas liam o arquivo antigo e a última apagava a outra
PAINEL_LOCK = threading.RLock()

PREVIA_TEXTO = {}     # texto na hora no Ajuste fino: {slug: {rodando, de_novo, chave, erro}}, uma cópia por vez por vídeo


def _previa_texto_rodar(slug, pd):
    st = PREVIA_TEXTO[slug]
    while True:
        st["de_novo"] = False
        try:
            with open(os.path.join(pd, "painel.json"), encoding="utf-8") as fh:
                a = json.load(fh).get("ajuste") or {}
            if a.get("estado") == "refazendo":       # nunca junto com o Salvar e refazer
                st["erro"] = None
            else:
                r = subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "motor", "ajuste.py"), pd, "previa_texto"]
                                   + (["--som"] if st.get("som") else []),          # o "Ouvir agora" (2026-12-08)
                                   capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
                st["erro"] = (r.stderr or r.stdout)[-300:] if r.returncode else None
                if not r.returncode:
                    st["chave"] = (r.stdout.strip().splitlines() or [""])[-1] or None
        except Exception as e:  # noqa: BLE001
            st["erro"] = str(e)
        if not st["de_novo"]:
            break
    st["rodando"] = False
PORTA = 8787          # a porta de fábrica; outra porta só no comando que liga o servidor (abaixo)

_jobs = {}
_jobs_lock = threading.Lock()
ATRAS_PREVIA = {}      # o efeito atrás dela feito pra prévia: pedido -> {"fazendo": True, "segundos"} | {"url"} | {"error"}




def efeitos_de_agora(sb, pd=None):
    """a fileira Efeitos com os efeitos de agora (2026-12-03): a lista do vídeo refeita do catálogo (efeito novo aparece
    num vídeo de antes, com as cores e fontes dele) e o código de cada efeito do arquivo dele, na hora (um efeito
    consertado chega na prévia sem refazer o storyboard). Vídeo sem efeitos (Narrado, Caderno) continua sem."""
    try:
        import efeitos_visuais as _ev
        if pd and (sb or {}).get("efeitos_disponiveis"):
            from config import Projeto
            P_ = Projeto(pd)
            sb["efeitos_disponiveis"] = _ev.disponiveis(P_)
            # storyboard de antes de 2026-12-03 sem o lugar dos efeitos em todo zoom: calculado agora, pela mesma conta
            falta = [m for m in sb.get("momentos") or [] if m.get("so_falando")
                     and not ("caixa_efeito" in m and "caixa_efeito_sem_zoom" in m and "rosto_efeito" in m)]
            if falta:
                rs, lg = _ev._rostos(P_), _ev._legendas(P_)
                for m in falta:
                    m.update(_ev.lugares(P_, m["de"], m["ate"], rs, lg))
        cat = _ev.catalogo()
        for e in (sb or {}).get("efeitos_disponiveis") or []:
            c = cat.get(e.get("id"))
            if c:
                e["js"] = open(os.path.join(_ev.PASTA, c["js"]), encoding="utf-8").read()
                e["pasta"] = os.path.dirname(c["js"]).replace(os.sep, "/")
    except Exception:
        pass
    return sb


def preview_pronto(pd):
    """o preview já saiu? (composicao/preview.json, gravado pelo preview.py; ou um preview.mp4 de antes de 2026-11-17)"""
    return os.path.isfile(os.path.join(pd, "composicao", "preview.json")) or os.path.isfile(os.path.join(pd, "composicao", "preview.mp4"))

def titulo_de(S):
    """medidas do título do começo de um estilo pra prévia da aba Escolhas (as mesmas do vídeo): padrao.json -> titulo, um
    título só com a forma dele (config.titulo_do_estilo: encher, bloco ou alto); dentro da área segura do editor."""
    from config import tela_segura, titulo_do_estilo, tem_titulo_proprio, caixa_do_titulo, caixa_da_legenda, pct
    if not tem_titulo_proprio(S):
        return None
    t = titulo_do_estilo(S)
    num = lambda v: float(str(v).replace("em", "") or 0)
    if t["forma"] == "alto":          # no alto da tela, no tamanho fixo (estilo Amanda)
        g = {"px": t["tamanho_px"], "topo": pct(t["posicao"]), "lados": pct(t["lados"]), "entrelinha": t["entrelinha"],
             "espacamento": num(t["espacamento"])}
        if t.get("peso"):
            g["peso"] = t["peso"]
        if caixa_do_titulo(t) == "maiusculas":
            g["maiusculas"] = True
    else:
        g = {"px": t.get("tamanho_px", 60), "topo": round((t.get("topo_letras") or t.get("posicao") or .3) * 100, 1),
             "entrelinha": t.get("entrelinha", 1.05), "espacamento": num(t.get("espacamento", 0))}
        if t.get("peso"):
            g["peso"] = t["peso"]
        # maiúsculas: o título do estilo pede, ou a legenda dele é em maiúsculas (amanda: PLAYBOOK "3 linhas em maiúsculas")
        if caixa_do_titulo(t) == "maiusculas" or caixa_da_legenda(S.get("legenda")) == "maiusculas":
            g["maiusculas"] = True
        if t["forma"] == "encher":           # título no tamanho fixo das letras (topo-livre), até 18 letras por linha
            g["encher"] = {"alvo": t["largura_alvo"], "letras": t.get("altura_letras", .047), "topo": t.get("topo_letras", t.get("posicao", .27)),
                           "entre": t.get("entrelinha_letras", 1.28), "chars": t.get("caracteres_por_linha", 99),
                           # Shelby Sapp (2026-11-19): uma linha só enquanto couber, a letra mais larga, a colagem e o subtítulo
                           "min": t.get("uma_linha_min", 0), "largura": t.get("largura_fonte")}
            if t.get("colagem"):
                g["colagem"] = t["colagem"]
            if t.get("subtitulo_largura"):
                g["sub"] = {"largura": t["subtitulo_largura"], "folga": t.get("subtitulo_folga", .009), "peso": t.get("subtitulo_peso", 300),
                            "ref": t.get("subtitulo_referencia", "")}
    if not g:
        return None
    tl = tela_segura(S)
    import regras
    # acima do coração do Reels o título vai até a margem simétrica da esquerda (regras.direita_texto): onde ele termina,
    # como o motor estima (a composição: o título em bloco, topo + altura; o gancho no alto, até 3 linhas)
    fim = ((t.get("posicao") or .3) + t.get("altura", .15)) if t["forma"] != "alto" \
        else g.get("topo", 15) / 100 + 3 * g.get("px", 76) * g.get("entrelinha", 1.08) / 1920
    if g.get("encher"):        # título que enche a largura (topo-livre): nunca passa da área segura (regras.largura_titulo_centrado)
        E = g["encher"]
        E["alvo"] = regras.largura_titulo_centrado(tl, E["alvo"], E["topo"] + 3 * E["letras"] * E["entre"])
    g["esq"] = max(g.get("lados", 9), tl["seguro_esquerda"] * 100)
    g["dir"] = max(g.get("lados", 9), (1 - regras.direita_texto(tl, fim)) * 100)
    # a grossura do título no vídeo: a dele, ou a do texto que ele herda (2026-12-09, "Grossura só do título": a prévia
    # desenhava 800 quando o estilo não dizia, e o cartão mostra a grossura de onde o − e o + partem)
    from config import peso_do_titulo
    g.setdefault("peso", peso_do_titulo(S))
    return g


def titulo_com_escalas(S):
    """titulo_de + o mesmo título em cada tamanho do cartão "Tamanho e grossura do título" (2026-12-09, "Opção na
    página"): as medidas do estilo escalado pela conta do vídeo (config.escalar_titulo), inclusive o lugar e a margem que
    mudam com a altura; a página escolhe pelo tamanho marcado ("escalas" -> "0.6" … "1.6")."""
    from config import escalar_titulo, TITULO_ESCALA_MIN, TITULO_ESCALA_MAX, TITULO_ESCALA_PASSO
    g = titulo_de(S)
    if g:
        n = int(round((TITULO_ESCALA_MAX - TITULO_ESCALA_MIN) / TITULO_ESCALA_PASSO))
        ks = [round(TITULO_ESCALA_MIN + i * TITULO_ESCALA_PASSO, 2) for i in range(n + 1)]
        g["escalas"] = {f"{k:.1f}": titulo_de(escalar_titulo(S, k)) for k in ks if k != 1.0}
    return g

def _run_compor(slug, job_id):
    proj_dir = os.path.join(RAIZ, "projetos", slug)
    compor = os.path.join(RAIZ, "motor", "compor_camadas.py")
    try:
        r = subprocess.run(
            [sys.executable, compor, proj_dir],
            capture_output=True, text=True, timeout=600, cwd=RAIZ)
        with _jobs_lock:
            if r.returncode == 0:
                _jobs[job_id] = {"status": "done", "msg": r.stdout.strip()[-200:]}
            else:
                _jobs[job_id] = {"status": "error", "error": r.stderr.strip()[-500:]}
    except subprocess.TimeoutExpired:
        with _jobs_lock:
            _jobs[job_id] = {"status": "error", "error": "Timeout (>10min)"}
    except Exception as e:
        with _jobs_lock:
            _jobs[job_id] = {"status": "error", "error": str(e)}



def meus_videos():
    """Lista da página "Meus vídeos": cada vídeo com a etapa (1–12), quem tem que agir (ela ou o Claude), o que falta
    e a aba da página do vídeo que resolve. Novos = brutos ainda sem projeto (motor/registro.py)."""
    def ler(pd, rel):
        f = os.path.join(pd, rel)
        try:
            with open(f, encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None
    aprov = lambda x: bool(x) and not str(x).startswith("com comentários")
    coment = lambda x: bool(x) and str(x).startswith("com comentários")
    videos = []
    pr = os.path.join(RAIZ, "projetos")
    for slug in sorted(os.listdir(pr)) if os.path.isdir(pr) else []:
        if slug.startswith("zz-"):     # cópia de teste do Claude nunca aparece como vídeo dela (2026-12-09: "um vídeo só")
            continue
        pd = os.path.join(pr, slug)
        pj = ler(pd, "projeto.json")
        if not pj:
            continue
        pn = ler(pd, "painel.json") or {}
        md = ler(pd, "midias.json") or {}
        sb = os.path.isfile(os.path.join(pd, "storyboard", "momentos.json"))
        pv = preview_pronto(pd)
        pl, st, pw, en = pn.get("plano") or {}, pn.get("storyboard") or {}, pn.get("preview") or {}, pn.get("entrega") or {}
        ent = pj.get("entregas") or []
        capa = (ent[-1].get("capa") or {}).get("arquivo") if ent else None
        if ent:
            if capa and not aprov(en.get("aprovado")):
                v = (12, "voce", "Aprovar a capa e a legenda do post", "entrega", "Abrir a entrega") if not coment(en.get("aprovado")) else \
                    (12, "eu", "Estou ajustando a capa com o seu comentário", "entrega", "Ver a entrega")
            else:
                v = (12, "entregue", "Vídeo e legenda na pasta editados", "entrega", "Abrir")
        elif pv:
            v = (12, "eu", "Estou montando o vídeo final", "preview", "Ver a prévia") if aprov(pw.get("aprovado")) else \
                (11, "eu", "Estou ajustando a prévia com os seus comentários", "preview", "Ver a prévia") if coment(pw.get("aprovado")) else \
                (11, "voce", "Assistir a prévia e aprovar (ou comentar)", "preview", "Abrir a prévia")
        elif sb:
            v = (11, "eu", "Estou montando a prévia", "storyboard", "Ver o storyboard") if aprov(st.get("aprovado")) else \
                (10, "eu", "Estou ajustando o storyboard com as suas mudanças", "storyboard", "Ver o storyboard") if coment(st.get("aprovado")) else \
                (10, "voce", "Aprovar o storyboard (ou mandar comentários)", "storyboard", "Abrir o storyboard")
        elif md.get("lugares"):
            v = (10, "eu", "Estou montando o storyboard", "midias", "Ver as mídias") if md.get("enviado") else \
                (9, "voce", "Escolher as fotos e os vídeos", "midias", "Abrir as mídias")
        elif pl:
            v = (9, "eu", "Estou montando o plano e buscando as mídias", "plano", "Ver as escolhas") if aprov(pl.get("aprovado")) else \
                (8, "eu", "Estou ajustando as escolhas com os seus comentários", "plano", "Ver as escolhas") if coment(pl.get("aprovado")) else \
                (8, "voce", "Responder as escolhas", "plano", "Abrir as escolhas")
        else:
            v = (6, "eu", "Estou preparando o vídeo (cortes e velocidade)", "plano", "Abrir")
        tb = trabalho_vivo(pd, pn.get("trabalhando"))   # com o andamento real do render da entrega (2026-11-19)
        if tb and tb.get("texto") and (not ent or tb.get("render")):     # -v2: a lista também diz que está fazendo         # Claude trabalhando: o vídeo está com ele, e a lista diz em quê
            v = (v[0], "eu", "Estou " + tb["texto"] + (f" ({tb['tempo']})" if tb.get("tempo") else ""), tb.get("aba") or v[3], v[4])
        foto = capa if capa and os.path.isfile(os.path.join(pd, capa)) else None
        if not foto:
            for rel in ("storyboard/q", "entrega", "escolhas/filtros"):
                d = os.path.join(pd, rel)
                fs = sorted(f for f in os.listdir(d) if f.lower().endswith((".png", ".jpg"))) if os.path.isdir(d) else []
                if fs:
                    foto = f"{rel}/{fs[0]}"
                    break
        gancho = __import__("painel").titulo_escolhido(pl)[0]   # a mesma conta da página e do storyboard (2026-12-09)
        if not gancho and ent:              # vídeo de antes da aba Escolhas: o título da capa
            gancho = (ent[-1].get("capa") or {}).get("titulo") or ""
        videos.append({"slug": slug, "titulo": pj.get("titulo") or slug, "gancho": gancho.strip("“”\""), "padrao": pj.get("padrao"),
                       "etapa": v[0], "quem": v[1], "falta": v[2], "aba": v[3], "botao": v[4], "foto": foto,
                       "trabalhando": tb,   # o que o Claude está fazendo agora (pílula de cima), com o andamento real
                       "fundo": pn.get("fundo"),
                       "estilo_novo": pn.get("estilo_novo"),   # criando um estilo com ela pelo chat (painel.py estilo-novo)   # o que o Claude faz por trás SEM travar a aba (painel.py fundo)
                       "entregue_em": (ent[-1].get("data") or "")[:10] if ent else None,
                       # quadradinhos da Semana: vídeo entregue · capa aprovada · legenda aprovada (o "postado" vem do semana.json)
                       "entregue": bool(ent), "capa_ok": bool(capa) and aprov(en.get("aprovado")),
                       "legenda_ok": bool(ent and (ent[-1].get("legenda") or {}).get("arquivo")) and aprov(en.get("aprovado"))})
    novos = []
    try:
        sys.path.insert(0, os.path.join(RAIZ, "motor"))
        import registro
        for l in registro.situacao()[0]:
            if l["etapa"] == "novo":
                f = os.path.join(RAIZ, "brutos", l["bruto"])
                d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                   capture_output=True, text=True).stdout.strip() if os.path.exists(f) else ""
                novos.append({"nome": l["bruto"], "duracao": float(d) if d else None, "suspeito_broll": l["suspeito_broll"],
                              "tamanho_mb": l.get("tamanho_mb")})   # modo Drive: ainda no Drive, a duração aparece depois de baixar
    except Exception:
        pass
    marcas = []
    pm = os.path.join(RAIZ, "marcas")
    for m in sorted(os.listdir(pm)) if os.path.isdir(pm) else []:
        mj = ler(os.path.join(pm, m), "marca.json")
        if mj:
            marcas.append(mj.get("nome") or m)
    try:
        import abandonar
        abandonados = abandonar.abandonados()
    except Exception:
        abandonados = []
    return {"videos": videos, "novos": novos, "marcas": marcas, "abandonados": abandonados}

# PALETA DA MARCA (Amanda, 2026-11-10): cores e fontes que ela cria na aba Escolhas ficam na marca e valem pra todos
# os vídeos ("set once, used everywhere"); cada vídeo escolhe as suas. marca.json -> "cores": [{"nome", "hex"}],
# "fontes": [{"nome", "arquivo": "fontes/<arquivo>.otf"}] (arquivos em marcas/<marca>/fontes/).
CORES_INICIAIS = [{"nome": "Osso", "hex": "#F4F1EA"}, {"nome": "Tinta", "hex": "#141414"}, {"nome": "Vermelho", "hex": "#E0302E"},
                  {"nome": "Manteiga", "hex": "#F2E59B"}, {"nome": "Areia", "hex": "#CDBFAE"}, {"nome": "Cacau", "hex": "#6B4D3C"}]


def marca_ler(m):
    f = os.path.join(RAIZ, "marcas", m, "marca.json")
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def velocidades(pd):
    """a velocidade sugerida por cada estilo pra fala dela (motor/velocidade.py, a mesma conta do vídeo)."""
    try:
        import velocidade
        return velocidade.de_cada_estilo(pd)
    except Exception:
        return {}


def previa_velocidade(pd):
    """a velocidade em que o vídeo do celular das Escolhas já está (o vídeo cortado já vem acelerado; o bruto, 1×):
    a página toca a prévia na velocidade escolhida dividindo por esta."""
    try:
        pv = json.load(open(os.path.join(pd, "escolhas", "previa.json"), encoding="utf-8"))
        if pv.get("velocidade_fonte"):
            return pv["velocidade_fonte"]
        if str(pv.get("fonte", "")).endswith("aroll.mp4"):
            return json.load(open(os.path.join(pd, "timeline.json"), encoding="utf-8")).get("speed") or 1.0
    except Exception:
        pass
    return 1.0


def estilos_salvos(m):
    """estilos salvos da marca ("Salvar minhas escolhas como estilo", motor/estilos.py); nunca quebra a página."""
    try:
        import estilos
        return estilos.listar(m) if m else []
    except Exception:
        return []


def marca_paleta(m):
    mj = marca_ler(m) or {}
    return {"slug": m, "cores": CORES_INICIAIS + [dict(c, marca=True) for c in mj.get("cores", []) if c.get("hex", "").lower() not in
                                                 {x["hex"].lower() for x in CORES_INICIAIS}],     # marca: a cor é dela (tem lixeira)
            "fontes": [f for f in mj.get("fontes", []) if os.path.isfile(os.path.join(RAIZ, "marcas", m, f.get("arquivo", "-")))]}


def info_fonte(arq, url_base, raiz, S=None):
    """grossura e itálico que a fonte tem (aba Escolhas, cartão "Grossura da fonte", 2026-11-16): a faixa do arquivo,
    o peso da legenda no padrão (base dos − e +) e a irmã itálica/normal, com o endereço pra prévia carregar."""
    try:
        from config import opcoes_fonte
        o = opcoes_fonte(arq)
    except Exception:
        return None
    url = lambda f: url_fonte(f, url_base, raiz)
    lg = (S or {}).get("legenda") or {}
    base = lg.get("peso") or ((S or {}).get("fonte") or {}).get("peso") or o["min"]
    from config import familia_fonte, prender_peso, faixa_familia
    # família de arquivos (Regular, Bold...): cada grossura com o seu arquivo, nos dois estilos, pra prévia desenhar igual
    faces = []
    fx_ = faixa_familia(arq)
    if not fx_["variavel"]:
        # cada grossura de 100 em 100, nos dois estilos: a página só baixa a que usa (/fonte-peso faz igual ao motor)
        u = url(arq).replace("/fonte/", "/fonte-peso/padroes/", 1).replace("/marca-fonte/", "/fonte-peso/marcas/", 1) \
            .replace("/fonte-sistema/", "/fonte-peso/sistema/_/", 1)
        for it in (False, True):
            if it and not o["pode_italico"]:
                continue
            if not it and not o["pode_normal"]:
                continue
            faces += [{"peso": w, "italico": it, "url": f"{u}?w={w}&it={int(it)}"}
                      for w in (fx_["pesos"] or range(fx_["min"], fx_["max"] + 1, 100))]
    return {"min": o["min"], "max": o["max"], "pesos": o["pesos"], "base": prender_peso(base, faixa_familia(arq)),
            "italico": o["italico"], "pode_normal": o["pode_normal"], "url_italico": url(o["irma_italico"]),
            "url_normal": url(o["irma_normal"]), "faces": faces, "familia": nome_familia_bonito(arq)}


def nome_familia_bonito(arq):
    try:
        from fontTools.ttLib import TTFont
        import re as _re
        from config import sem_peso_no_fim
        f = TTFont(arq, lazy=True)
        nm = f["name"].getDebugName(16) or f["name"].getDebugName(1) or ""
        f.close()
        # só as palavras de grossura do FIM ("Montserrat ExtraBold Italic" -> "Montserrat"); no meio elas são parte do
        # nome ("Shadows Into Light Two" fica inteiro: Amanda, 2026-11-27)
        return sem_peso_no_fim(nm)
    except Exception:
        return ""


PESO_NOMES_S = {100: "Fininha", 200: "Extraleve", 300: "Leve", 400: "Normal", 500: "Média", 600: "Seminegrito",
                700: "Negrito", 800: "Extranegrito", 900: "Preta"}
FONTE_MAX_MB = 60       # um pacote inteiro (18 arquivos da Helvetica Now Display ~ 3 MB; famílias grandes com .otf ~ 20 MB)


def guardar_fontes(mslug, nome, body):
    """grava na pasta de fontes da marca um .otf/.ttf ou as fontes de dentro de um .zip (o pacote da fonte), cada família
    na sua pasta (fontes/<família>/). Devolve os caminhos gravados. Nunca grava outra coisa do .zip."""
    import io, zipfile
    from config import nome_familia
    if not body or len(body) > FONTE_MAX_MB * 1_000_000:
        raise ValueError(f"o arquivo tem que ter até {FONTE_MAX_MB} MB")
    if body[:4] == b"PK\x03\x04":
        z = zipfile.ZipFile(io.BytesIO(body))
        itens = [(os.path.basename(i.filename), z.read(i)) for i in z.infolist()
                 if not i.is_dir() and i.filename.lower().endswith((".otf", ".ttf")) and "__MACOSX" not in i.filename
                 and not os.path.basename(i.filename).startswith(".") and i.file_size < 15_000_000]
    else:
        if not nome.lower().endswith((".otf", ".ttf")):
            raise ValueError("mande o pacote da fonte (.zip) ou um arquivo .otf ou .ttf")
        itens = [(nome, body)]
    pasta_m = os.path.join(RAIZ, "marcas", mslug, "fontes")
    out = []
    for n, dados in itens:
        if dados[:4] not in (b"OTTO", b"\x00\x01\x00\x00", b"true"):
            continue
        base_, ext = os.path.splitext(n)
        seguro = re.sub(r"[^A-Za-z0-9._-]+", "-", base_).strip("-") or "fonte"
        os.makedirs(pasta_m, exist_ok=True)
        tmp = os.path.join(pasta_m, f".{seguro}{ext.lower()}.parte")
        with open(tmp, "wb") as fh:
            fh.write(dados)
        try:
            fam = nome_familia_bonito(tmp) or "fonte"
            nome_familia(tmp)
        except Exception:
            os.remove(tmp)
            continue
        pasta = os.path.join(pasta_m, re.sub(r"[^A-Za-z0-9._-]+", "-", fam).strip("-") or "fonte")
        os.makedirs(pasta, exist_ok=True)
        destino = os.path.join(pasta, f"{seguro}{ext.lower()}")
        os.replace(tmp, destino)
        out.append(destino)
    return out


def _fsis():
    from config import fontes_sistema       # Montserrat, TikTok Sans, Instrument Serif, Inter (2026-11-18), Playfair Display, Shadows Into Light Two (2026-11-27); motor/fontes
    return fontes_sistema()


JEITOS_ATUALIZANDO = set()
PREVIA_SOM = set()
REFAZENDO_SB = set()   # vídeos com os quadros do storyboard sendo refeitos no "Quero mexer" (2026-12-08)
VIDEO_PREVIA = {}   # o pedaço de vídeo da prévia do Ajuste fino sendo baixado: destino -> "baixando" | "erro:<motivo>"


def hora_do_arquivo(f, padrao=None):
    """a hora de um arquivo, ou `padrao` se ele sumiu entre a lista e a leitura (uma atualização trocando os arquivos, um
    download terminando, a entrega renomeando). TODA leitura de hora ou tamanho de arquivo numa rota ou no vigia do servidor
    passa por aqui ou por um try: nunca um erro no meio (2026-11-30, regra de sistema)."""
    try:
        return os.path.getmtime(f)
    except OSError:
        return padrao


def _hora_da_pagina():
    """a hora do video.html, ou None no instante em que uma atualização troca o arquivo (a página só espera a próxima pergunta)"""
    return hora_do_arquivo(os.path.join(RAIZ, "motor", "video.html"))


def versao_do_video(pd):
    """a "versão" da página do vídeo: a data do arquivo mais novo que ela mostra. Mudou = a página baixa tudo de novo.
    A MESMA conta na resposta inteira (/api/video/<slug>) e na pergunta leve "mudou?" (/api/video/<slug>/mudou)."""
    vigiar = ["painel.json", "midias.json", "edicao.json", "projeto.json", "storyboard/momentos.json",
              "entrega/capa.jpg", "entrega/legenda.txt",
              "composicao/index.html", "composicao/preview.mp4", "composicao/preview.json", "transcricao/aroll.words.json"]
    _mt = lambda f: hora_do_arquivo(f, 0)     # arquivo que sumiu entre a lista e a leitura: não conta
    versao = max((_mt(os.path.join(pd, r)) for r in vigiar if os.path.isfile(os.path.join(pd, r))), default=0)
    md = os.path.join(pd, "cache", "midias")
    if os.path.isdir(md):
        versao = max([versao] + [_mt(os.path.join(md, f)) for f in os.listdir(md)])
    # quadros do storyboard refeitos (ou que voltaram) também atualizam a página aberta
    for r in ("storyboard/q", "composicao/assets/aroll_comp_leve.mp4"):
        if os.path.exists(os.path.join(pd, r)):
            versao = max(versao, _mt(os.path.join(pd, r)))
    return versao


def previa_com_som(slug, pd):
    """prévia do celular das Escolhas sem som (vídeo feito antes de 2026-11-13; Amanda 2026-11-18: "ouvir sua fala com a
    legenda não está funcionando"): refaz com som em segundo plano (motor/previa_som.py, ~3 s), uma vez por vídeo; as
    respostas dela continuam e a página pega os vídeos novos sozinha."""
    if slug in PREVIA_SOM:
        return
    PREVIA_SOM.add(slug)
    def faz():
        try:
            import previa_som
            if previa_som.precisa(pd):
                previa_som.consertar(pd, PAINEL_LOCK)
        except Exception as e:
            print("[previa_som]", repr(e), flush=True)
    threading.Thread(target=faz, daemon=True).start()


ESTILOS_EM_DIA = set()


def plano_em_dia(pd):
    """o plano de antes do plano único (cartões, "gancho") vira o plano de todo estilo uma vez, ao abrir a página do
    vídeo (config.plano_unico pelo Projeto.edicao, que grava sob a trava): a página e o motor leem o mesmo formato."""
    try:
        f = os.path.join(pd, "edicao.json")
        if os.path.isfile(f):
            with open(f, encoding="utf-8") as fh:
                velho = __import__("config").plano_antigo(json.load(fh))
            if velho:
                from config import Projeto
                Projeto(pd).edicao()
    except Exception:  # noqa: BLE001 — a página abre do mesmo jeito; o próximo programa do motor converte
        pass


def estilos_em_dia(slug, pd):
    """estilo novo do editor num vídeo cuja aba Escolhas foi montada antes dele (Amanda, 2026-11-18: o C0290 só tinha 3
    dos 5 estilos): acrescenta em segundo plano o estilo, a miniatura e as perguntas dele (motor/estilos_em_dia.py), uma
    vez por vídeo enquanto o servidor está ligado; as respostas dela e a etapa ficam como estão."""
    if slug in ESTILOS_EM_DIA:
        return
    ESTILOS_EM_DIA.add(slug)
    def faz():
        try:
            import estilos_em_dia as _ed
            if _ed.faltam(pd) or _ed.miniaturas_velhas(pd) or _ed.legendas_faltando(pd) or _ed.filtros_vazios(pd):   # filtro vazio (2026-12-02)
                _ed.completar(pd, PAINEL_LOCK)
        except Exception as e:
            print("[estilos_em_dia]", repr(e), flush=True)
    threading.Thread(target=faz, daemon=True).start()


def jeitos_em_dia(slug, D):
    """jeito de mostrar novo do editor (Topo mesclado, Tela dividida…) num vídeo cuja aba Mídias foi montada antes
    (Amanda, 2026-11-18: "não está aparecendo a opção de tela dividida aqui"): ao abrir a aba, se algum lugar não tem
    um jeito que o estilo oferece, o motor completa a lista em segundo plano (midias_quadros.py --jeitos, ~2 s; não
    mexe nas escolhas) e a página se atualiza sozinha."""
    try:
        pd = os.path.join(RAIZ, "projetos", slug)
        pid = json.load(open(os.path.join(pd, "projeto.json"), encoding="utf-8")).get("padrao")
        S = json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8"))
        if S.get("modo") == "narrado":
            return
        from config import estilos_de
        quer = {e["codigo"] for e in estilos_de(S) if not e.get("pendente")}
        falta = set().union(*[quer - {e.get("codigo") for e in L.get("estilos") or []} for L in D.get("lugares", []) if L.get("estilos")] or [set()])
        chave = (slug, frozenset(falta))      # uma vez por jeito que falta (nunca em laço, mesmo se um não entrar)
        # sem os pontos do "+ Inserir só uma mídia aqui" (vídeo montado antes dele, 2026-11-24): o mesmo --jeitos faz
        _pts = D.get("pontos_insert")       # pelo id do momento (os de antes eram tempos: refaz)
        if (not falta and isinstance(_pts, list) and all(isinstance(x, str) for x in _pts)) or chave in JEITOS_ATUALIZANDO:
            return
        JEITOS_ATUALIZANDO.add(chave)
        threading.Thread(target=lambda: subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "motor", "midias_quadros.py"), pd, "--jeitos"],
                                                       capture_output=True, timeout=300), daemon=True).start()
    except Exception:
        pass


def url_fonte(f, url_base, raiz):
    """endereço de um arquivo de fonte pra página: dentro de um padrão (/fonte/<padrão>/...) ou de uma marca
    (/marca-fonte/<marca>/...) — as grossuras que ela manda ficam na pasta de fontes da marca."""
    if not f:
        return None
    q = lambda rel: "/".join(urllib.parse.quote(x) for x in rel.replace(os.sep, "/").split("/"))
    rf = os.path.abspath(f)
    fs = os.path.join(RAIZ, "motor", "fontes") + os.sep      # fontes do sistema (2026-11-18)
    if rf.startswith(fs):
        return "/fonte-sistema/" + q(os.path.relpath(rf, fs))
    for tipo, pre in (("padroes", "/fonte/"), ("marcas", "/marca-fonte/")):
        b = os.path.join(RAIZ, tipo) + os.sep
        if rf.startswith(b):
            nome, rel = os.path.relpath(rf, b).split(os.sep, 1)
            return pre + urllib.parse.quote(nome) + "/" + q(rel)
    return url_base + q(os.path.relpath(f, raiz))


# MÚSICA ENVIADA NAS ESCOLHAS (Amanda, 2026-11-16): "Com música" + "+ Enviar música". O arquivo vai pra biblioteca
# (_audio/musicas/, a mesma de todos os vídeos) e fica escolhido neste vídeo. Limite de 50 MB: uma faixa de 4 min tem
# ~10 MB em mp3 (320 kbps) e ~40 MB em wav (16 bits, 44,1 kHz, estéreo); o Reels tem no máximo alguns minutos.
MUSICA_EXT = (".mp3", ".m4a", ".aac", ".wav", ".flac")
MUSICA_MAX_MB = 50
IMAGEM_EFEITO_MAX_MB = 30   # a imagem de um campo "imagem" de efeito (a foto do celular passa folgada; o motor reduz)


def lugar_previa(pd, padroes):
    """o que o celular das Escolhas precisa pro Lugar da legenda (Amanda, 2026-12-01), as mesmas contas do motor
    (config.mover_bloco_legenda): quais estilos deixam, a área segura, o passo e onde o rosto dela costuma ficar neste vídeo
    (a mediana do mapa do rosto: o topo da cabeça e o queixo; sem mapa ainda, o lugar de sempre da prévia)."""
    import config as _c
    A = _c.AREA_SEGURA
    rosto = None
    try:
        R = _c.mapa_do_rosto(pd)      # o mesmo mapa da montagem e da aba Mídias
    except Exception:
        R = []
    if R:
        md = lambda xs: sorted(xs)[len(xs) // 2]
        rosto = {"topo": round(md([r[2] for r in R]), 4), "queixo": round(md([r[4] for r in R]), 4)}
    return {"padroes": padroes, "rosto": rosto or {"topo": 0.24, "queixo": 0.46}, "seguro_topo": A["seguro_topo"],
            "base": round(A["seguro_base"] - A.get("folga_base_texto", 0), 4), "folga": A["folga_rosto"],
            "passo": _c.LEGENDA_DESLOCA_PASSO, "max": _c.LEGENDA_DESLOCA_MAX, "cabelo": _c.LEGENDA_CABELO}


def estilos_info_do_video(pd, lug):
    """o que cada estilo mostra no celular das Escolhas (motor/estilo_info.py), com o Cartão do estilo no rosto deste vídeo
    pela MESMA conta do vídeo (config.caixa_cartao: a legenda logo embaixo do queixo e o cartão embaixo dela, ou no alto
    no estilo cujo lugar das inserções é o alto): a prévia nunca põe o "sua foto aqui" no rosto dela (2026-12-04)."""
    import estilo_info, config as _c
    I = estilo_info.todos()
    R = lug.get("rosto") or {"topo": 0.24, "queixo": 0.46}
    for pid, inf in I.items():
        A = inf.get("amostra") or {}
        j = A.get("jeito")
        if not j or j.get("codigo") != "CARD":
            continue
        try:
            S = json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8"))
        except Exception:
            continue
        cx, est, leg = _c.caixa_cartao(S, R["topo"], R["queixo"])
        inf["amostra"] = dict(A, jeito=dict(j, caixa=cx, raio_pct=est["raio"], sombra=est["sombra"], cartao=True), leg_cartao=leg / 100)
    return I


def musicas_biblioteca():
    pasta = os.path.join(RAIZ, "_audio", "musicas")
    return sorted(f for f in os.listdir(pasta) if f.lower().endswith(MUSICA_EXT) and not f.startswith(".")) if os.path.isdir(pasta) else []


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write(f"  {args[0]} {args[1]}\n")

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path):
        # página do editor sumida um instante (a atualização trocando os atalhos): espera voltar antes do "404"
        # (Amanda, 2026-11-30: trocou a fonte e a página virou "Error response 404")
        for _ in range(15 if path.endswith(".html") and os.path.dirname(path) == os.path.join(RAIZ, "motor") else 0):
            if os.path.isfile(path):
                break
            time.sleep(0.2)
        if not os.path.isfile(path):
            self.send_error(404)
            return
        mime, _ = mimetypes.guess_type(path)
        if path.endswith(".webm"):
            mime = "video/webm"
        mime = mime or "application/octet-stream"
        size = os.path.getsize(path)

        range_header = self.headers.get("Range")
        if range_header:
            m = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if m:
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else min(start + 2 * 1024 * 1024, size - 1)
                end = min(end, size - 1)
                length = end - start + 1
                self.send_response(206)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Content-Length", length)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                with open(path, "rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(length))
                return

        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", size)
        self.send_header("Cache-Control", "no-cache")   # arquivo refeito com o mesmo nome aparece novo
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    _HF_POLYFILL = '<script>window.__timelines=window.__timelines||{}</script>\n'
    _HF_STYLE = '<style>html,body{height:100%;width:100%}</style>\n'

    def _serve_composition(self, path):
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        html = html.replace("<script", self._HF_POLYFILL + "<script", 1)
        html = html.replace("</head>", self._HF_STYLE + "</head>", 1)
        if "viva=1" in (urllib.parse.urlparse(self.path).query or ""):   # aba Preview: montagem viva (motor/montagem_viva.js)
            html = html.replace("</body>", '<script src="/montagem_viva.js"></script>\n</body>', 1)
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _seguro(self, full, base):
        return os.path.realpath(full).startswith(os.path.realpath(base))

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path

        if path in ("/", ""):        # dashboard único: a lista "Meus vídeos" do lado + o vídeo escolhido (Amanda, 2026-11-10)
            self._file(os.path.join(RAIZ, "motor", "video.html"))   # a mesma página do vídeo, sem vídeo escolhido
            return
        if path in ("/semana", "/semana/"):      # o quadro da semana (a mesma página, etapa Semana)
            self._file(os.path.join(RAIZ, "motor", "video.html"))
            return
        if path == "/api/semana":              # semana.json (motor/semana.py) + os vídeos com o que já está pronto
            try:
                with open(os.path.join(RAIZ, "semana.json"), encoding="utf-8") as fh:
                    sem = json.load(fh)
            except Exception:
                sem = {}
            self._json({"semana": sem, "videos": meus_videos()["videos"]})
            return
        if path == "/api/meus-videos":
            self._json(meus_videos())
            return

        if path == "/api/projetos":
            d = os.path.join(RAIZ, "projetos")
            reg_path = os.path.join(RAIZ, "registro.json")
            reg = {}
            if os.path.isfile(reg_path):
                with open(reg_path, encoding="utf-8") as f:
                    reg_data = json.load(f)
                for v in reg_data.get("videos", []):
                    if v.get("slug"):
                        reg[v["slug"]] = v
            ps = []
            if os.path.isdir(d):
                for slug in sorted(os.listdir(d)):
                    pj = os.path.join(d, slug, "projeto.json")
                    if os.path.isfile(pj):
                        with open(pj, encoding="utf-8") as f:
                            data = json.load(f)
                        data["slug"] = slug
                        has_video = os.path.isfile(os.path.join(d, slug, "composicao", "assets", "aroll.mp4"))
                        data["tem_video"] = has_video
                        rv = reg.get(slug, {})
                        data["etapa"] = rv.get("etapa", "novo")
                        data["inicio"] = rv.get("inicio")
                        data["tem_composicao"] = os.path.isfile(
                            os.path.join(d, slug, "composicao", "index.html"))
                        ps.append(data)
            self._json(ps)
            return

        m = re.match(r"/api/projeto/([^/]+)$", path)
        if m:
            slug = m.group(1)
            proj_dir = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(proj_dir):
                self._json({"error": "Projeto não encontrado"}, 404)
                return
            result = {"slug": slug}
            for nome in ["projeto", "edicao", "cortes"]:
                fp = os.path.join(proj_dir, f"{nome}.json")
                if os.path.isfile(fp):
                    with open(fp, encoding="utf-8") as f:
                        result[nome] = json.load(f)
            trans = os.path.join(proj_dir, "transcricao", "aroll.words.json")
            if os.path.isfile(trans):
                with open(trans, encoding="utf-8") as f:
                    result["transcricao"] = json.load(f)
            padrao_nome = result.get("projeto", {}).get("padrao")
            pf = os.path.join(RAIZ, "padroes", padrao_nome, "padrao.json") if padrao_nome else ""
            if pf and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as f:
                    result["padrao_config"] = json.load(f)
            marca_nome = result.get("projeto", {}).get("marca")
            mf = os.path.join(RAIZ, "marcas", marca_nome, "marca.json") if marca_nome else ""
            if mf and os.path.isfile(mf):
                with open(mf, encoding="utf-8") as f:
                    result["marca_config"] = json.load(f)
            img_dir = os.path.join(proj_dir, "composicao", "assets", "img")
            if os.path.isdir(img_dir):
                result["imagens"] = sorted([f for f in os.listdir(img_dir)
                                    if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif'))])
            result["tem_video"] = {}
            assets = os.path.join(proj_dir, "composicao", "assets")
            for vf in ["aroll.mp4", "aroll_comp.mp4"]:
                if os.path.isfile(os.path.join(assets, vf)):
                    result["tem_video"][vf] = True
            result["tem_composicao"] = os.path.isfile(
                os.path.join(proj_dir, "composicao", "index.html"))
            self._json(result)
            return

        # ditado por voz nos comentários (botão 🎤 em cada caixa de comentário das páginas)
        if path in ("/favicon.ico", "/favicon.png", "/apple-touch-icon.png"):   # ícone da aba (o "L" do LOULOU)
            self._file(os.path.join(RAIZ, "motor", path.lstrip("/")))
            return
        if path == "/api/pasta":             # de qual pasta do editor é este painel (Amanda, 2026-12-01: "você falou que a
            # aba Escolhas já está aberta, mas não estava" — o painel na porta 8787 era o de outra pasta do editor)
            self._json({"pasta": os.path.realpath(RAIZ)})
            return
        if path == "/api/pagina":            # quando a página muda (motor/video.html), as abas abertas recarregam sozinhas
            # vale também pro painel de mídias embutido e pro player: mudou qualquer um, a página recarrega
            # algum sumido um instante (a atualização trocando os atalhos): "não sei" (None), e a página não recarrega no meio
            _pg = [os.path.join(RAIZ, "motor", f) for f in ("video.html", "midias.html", "player.js", "meus-arquivos.js")]
            _hs = [hora_do_arquivo(f) for f in _pg]
            self._json({"pagina": None if None in _hs else max(_hs)})
            return
        if path == "/autora-amanda.png":     # foto da Amanda (autora do LOULOU Studios) no canto do cabeçalho
            self._file(os.path.join(RAIZ, "motor", "autora-amanda.png"))
            return
        if path == "/logo-loulou.png":      # logo LOULOU Studios do cabeçalho
            self._file(os.path.join(RAIZ, "motor", "logo-loulou.png"))
            return
        if path == "/janela.js":            # janelas de aviso/confirmação no visual do sistema (nunca as do navegador)
            self._file(os.path.join(RAIZ, "motor", "janela.js"))
            return
        if path == "/ditado.js":
            self._file(os.path.join(RAIZ, "motor", "ditado.js"))
            return
        if path == "/montagem_viva.js":     # toca a composição do vídeo ao vivo na aba Preview (Ajuste fino)
            self._file(os.path.join(RAIZ, "motor", "montagem_viva.js"))
            return
        if path == "/meus-arquivos.js":     # a janela "Meus arquivos" da marca (2026-12-12)
            self._file(os.path.join(RAIZ, "motor", "meus-arquivos.js"))
            return
        if path == "/player.js":            # player das mídias na tela inteira (painel de mídias e página do vídeo)
            self._file(os.path.join(RAIZ, "motor", "player.js"))
            return
        m = re.match(r"/efeito-arquivo/(.+\.(wav|mp3))$", path)   # o som de um efeito, na prévia da fileira Efeitos
        if m:
            base = os.path.join(RAIZ, "motor", "efeitos_visuais")
            full = os.path.join(base, urllib.parse.unquote(m.group(1)))
            if self._seguro(full, base) and os.path.isfile(full):
                self._file(full)
                return
            self.send_error(404)
            return

        # PÁGINA DO VÍDEO: uma só por vídeo, abas Plano · Mídias · Storyboard · Preview · Entrega (motor/video.html)
        m = re.match(r"/video/([^/]+)/?$", path)
        if m:
            self._file(os.path.join(RAIZ, "motor", "video.html"))
            return

        # a pergunta leve "mudou?" da página do vídeo, a cada 2 s (Amanda, 2026-11-23: "precisa perguntar 'mudou?' a cada 2
        # segundos?"): só a versão, a data da página e o que anda sem mudar a versão (o andamento do vídeo final e a lista
        # do que segue por trás, cache/andamento.json e cache/guardar.json). Mudou a versão: a página pede tudo
        # (/api/video/<slug>), uma vez. Antes eram 76 a 200 mil letras a cada 2 s, quase sempre iguais.
        m = re.match(r"/api/video/([^/]+)/mudou$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                self._json({"error": "vídeo não encontrado"}, 404)
                return
            vivo = {}
            try:
                with open(os.path.join(pd, "painel.json"), encoding="utf-8") as fh:
                    tb = (json.load(fh) or {}).get("trabalhando")
                tbv = trabalho_vivo(pd, tb) if tb else None
                if tbv:
                    vivo["trabalhando"] = tbv
                gf = os.path.join(pd, "cache", "guardar.json")
                if os.path.isfile(gf):
                    with open(gf, encoding="utf-8") as fh:
                        gd = json.load(fh)
                    if isinstance(gd, dict):
                        vivo["guardar"] = gd
            except (OSError, ValueError):
                pass       # arquivo sendo gravado agora: a próxima pergunta pega
            self._json({"versao": versao_do_video(pd), "pagina": _hora_da_pagina(),
                        "painel": vivo})
            return

        m = re.match(r"/api/video/([^/]+)$", path)
        if m:
            slug = m.group(1)
            pd = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(pd):
                self._json({"error": "vídeo não encontrado"}, 404)
                return
            previa_com_som(slug, pd)
            estilos_em_dia(slug, pd)
            plano_em_dia(pd)
            def ler(rel):
                f = os.path.join(pd, rel)
                if os.path.isfile(f):
                    with open(f, encoding="utf-8") as fh:
                        return json.load(fh)
                return None
            versao = versao_do_video(pd)
            pj = ler("projeto.json") or {}
            ed_dir = os.path.join(RAIZ, "editados")
            # vídeos entregues: o que o entregar.py registrou em projeto.json (o nome vem do bruto, que pode não ter o slug)
            # + arquivos de editados/ com o slug no nome
            # NA ORDEM EM QUE FORAM ENTREGUES (2026-11-26, Amanda: "O vídeo entregue nao é a ultima versao que fiz"): em
            # ordem alfabética "<nome>.mp4" vinha depois de "<nome>-v2.mp4" e a página mostrava/baixava a 1ª versão
            _reg = {os.path.basename(e["arquivo"]): 1 for e in pj.get("entregas", []) if e.get("arquivo")
                    and (armazem.modo() == "drive" or os.path.isfile(os.path.join(ed_dir, os.path.basename(e["arquivo"]))))}
            _reg = list(_reg)     # na ordem das entregas, sem repetir (o dicionário guarda a ordem)
            _sol = sorted(({f for f in os.listdir(ed_dir) if slug.lower() in f.lower()} if os.path.isdir(ed_dir) else set()) - set(_reg),
                          key=lambda f: hora_do_arquivo(os.path.join(ed_dir, f), 0))
            entregues = list(dict.fromkeys(_sol + _reg))     # o último = a entrega mais nova
            # o vídeo final ficou atrás das mudanças salvas depois dele (Amanda, 2026-11-26: "não tem a opção de eu já
            # querer que você refaça a nova versão"): a Preview oferece fazer a versão nova e a Entrega avisa
            _velho = entregues and __import__("ajuste").final_velho(pd, os.path.join(ed_dir, entregues[-1]))
            nomes, titulos, falas, tela_verde, com_recorte, jeitos_estilo = {}, {}, [], [], set(), []
            pf = os.path.join(RAIZ, "padroes", pj.get("padrao", ""), "padrao.json")
            if pj.get("padrao") and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as fh:
                    lays = __import__("config").layouts_de(json.load(fh))   # a tabela única de jeitos
                for g in ("bases", "insercao"):
                    for v in (lays.get(g) or []) if isinstance(lays, dict) else []:
                        nomes[v.get("codigo")] = v.get("nome_simples") or v.get("nome")
                        if v.get("recorte"):
                            com_recorte.add(v.get("codigo"))
                        if any(c.get("tipo") == "recorte" and c.get("altura_pct") for c in v.get("camadas", [])):
                            tela_verde.append(v.get("codigo"))   # aba Escolhas: escolher onde ela fica
            if pj.get("padrao") and os.path.isfile(pf):   # "Outro jeito de mostrar" do storyboard = os jeitos da aba Mídias
                from config import estilos_de as _est_de, layouts_de as _lay_de
                with open(pf, encoding="utf-8") as fh:
                    _S_ = json.load(fh)
                _cods = {v.get("codigo") for g in ("bases", "insercao") for v in _lay_de(_S_).get(g) or []}
                jeitos_estilo = [(e["codigo"], e.get("curto") or e["nome"]) for e in _est_de(_S_)
                                 if e.get("codigo") in _cods and not e.get("pendente")]
                if _S_.get("modo") == "narrado":   # o Narrado troca o jeito só na aba Mídias (o narrado.py trocas aplica só fotos)
                    jeitos_estilo = []
            for l in (ler("midias.json") or {}).get("lugares", []):
                if l.get("escolha") is not None:
                    o = l["opcoes"][l["escolha"]]
                    if o.get("arquivo"):
                        titulos["img/" + o["arquivo"]] = o.get("titulo", "")
            # capa e legenda do post (motor/post.py), da última entrega
            ult = (pj.get("entregas") or [{}])[-1]
            leg = ult.get("legenda", {}).get("arquivo")
            post = {"capa": ult.get("capa", {}).get("arquivo") if os.path.isfile(os.path.join(pd, ult.get("capa", {}).get("arquivo", "-"))) else None,
                    "titulo": ult.get("capa", {}).get("titulo"),
                    "legenda": open(os.path.join(pd, leg), encoding="utf-8").read() if leg and os.path.isfile(os.path.join(pd, leg)) else None,
                    "prompt_legenda": os.path.isfile(os.path.join(RAIZ, "marcas", pj.get("marca", "-"), "legenda.md")),
                    "n": ult.get("capa", {}).get("n"), "cor": ult.get("capa", {}).get("cor"),
                    "candidatos": ler("entrega/candidatos.json") or [], "cores": []}
            if pj.get("padrao") and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as fh:
                    _cp_ = json.load(fh).get("capa")
                post["cores"] = list((_cp_ or {}).get("cores", {}))
                post["sem_capa"] = not _cp_        # estilo sem capa: a Entrega nunca fica "preparando" a capa (2026-12-09)
            # "Outras opções" de cada quadro do storyboard: as outras mídias que o Claude achou pro mesmo lugar
            # (midias.json) e os outros layouts que ele considerou pro trecho (edicao.json -> trechos[i].alternativas)
            alternativas = {}
            _ed, _sb, _md = ler("edicao.json") or {}, ler("storyboard/momentos.json") or {}, ler("midias.json") or {}
            # layout com recorte (tela verde) só aparece como alternativa se ela pediu a tela verde (já tem no plano
            # ou marcou o opcional nas Escolhas) — nunca oferecer o que ela não pediu
            _pn_ = ler("painel.json") or {}
            _pediu_tv = any(t.get("layout") in com_recorte for t in _ed.get("trechos", [])) or any(   # só as perguntas do padrão marcado
                q.get("id") == "opcionais" and "tela_verde" in (q.get("resposta") or []) for q in escolhas_valendo(_pn_.get("plano"))[1])
            _por_arq = {}
            for L in _md.get("lugares", []):
                if L.get("escolha") is not None and L["escolha"] < len(L.get("opcoes", [])):
                    a_ = L["opcoes"][L["escolha"]].get("arquivo")
                    if a_:
                        _por_arq["img/" + a_] = L
            for m_ in _sb.get("momentos", []):
                meio = (m_["de"] + m_["ate"]) / 2
                tr = next((t for t in _ed.get("trechos", []) if t["de"] - 0.01 <= meio < t["ate"] + 0.01), None)
                if not tr:
                    continue
                meds = []
                for v in (tr.get("midias") or {}).values():
                    arq_ = v if isinstance(v, str) else (v or {}).get("arquivo")
                    L = _por_arq.get(arq_)
                    for j, o in enumerate((L or {}).get("opcoes", [])):
                        if j != L["escolha"] and o.get("tipo") not in ("voce", "claude") and o.get("thumb"):
                            meds.append({"lugar": L["id"], "opcao": j, "titulo": o.get("titulo", ""), "thumb": o["thumb"], "tipo": o.get("tipo"),
                                         "nova": str(o.get("pedido_de", "")) == str(m_["n"]),   # achada pelo comentário dela
                                         "lugar_fala": (L["opcoes"][L["escolha"]].get("titulo") or L.get("fala") or L["id"]).strip()[:40]})   # o que está lá hoje
                meds.sort(key=lambda x: not x["nova"])
                lays = [{"layout": x.get("layout"), "nome": nomes.get(x.get("layout"), x.get("layout")), "por_que": x.get("por_que", ""),
                         "nova": bool(x.get("nova"))}
                        for x in tr.get("alternativas", []) if x.get("layout") and x.get("layout") != tr.get("layout")
                        and (_pediu_tv or x.get("layout") not in com_recorte)]
                lays.sort(key=lambda x: not x["nova"])
                # quadro com imagem: depois dos jeitos que o Claude planejou, todos os outros jeitos de mostrar do estilo
                # (Amanda, 2026-12-03: "por que só 3? Pode colocar todos os jeitos de mostrar"; tela verde só se ela pediu)
                # (Amanda, 2026-12-03: "Tem coisas diferentes do que os 'jeitos de mostrar' reais do sistema, que são os
                # mesmos que aparecem na aba Mídias"): a lista é a MESMA da aba Mídias (config.estilos_de, os nomes curtos
                # dela, sem os "em breve"), e o que o plano guardou fora dela não aparece
                if jeitos_estilo:   # em todo quadro, o que o plano guardou: só os da aba Mídias, com os nomes dela
                    _nm = dict(jeitos_estilo)
                    lays = [dict(x, nome=_nm[x["layout"]]) for x in lays if x["layout"] in _nm]
                if tr.get("midias") and jeitos_estilo:
                    _ja = {x["layout"] for x in lays} | {tr.get("layout")}
                    lays += [{"layout": c, "nome": n_, "por_que": "", "nova": False} for c, n_ in jeitos_estilo if c not in _ja]
                if meds or lays:
                    alternativas[str(m_["n"])] = {"midias": meds, "layouts": lays}
            # prévia da aba Escolhas: um quadro limpo dela (o filtro escolhido troca a imagem) e a fonte do padrão
            quadro_base = None
            # (nos primeiros segundos, antes dos filtros, a miniatura do padrão: o celular nunca fica preto)
            for rel in (f"escolhas/padroes/{pj.get('padrao')}.jpg", "escolhas/quadro.png",
                        "escolhas/filtros/original.jpg", f"escolhas/filtros/{pj.get('padrao')}/original.jpg"):
                if os.path.isfile(os.path.join(pd, rel)):
                    quadro_base = rel
            if not quadro_base:
                for pasta_, pref in (("entrega", "candidato_"), ("storyboard/q", "base-"), ("storyboard/q", "frame-")):
                    dd = os.path.join(pd, pasta_)
                    fs = sorted(f for f in os.listdir(dd) if f.startswith(pref)) if os.path.isdir(dd) else []
                    if fs:
                        quadro_base = f"{pasta_}/{fs[len(fs) // 3]}"
                        break
            fonte_padrao, titulo_estilo = None, None
            if pj.get("padrao") and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as fh:
                    _pjson = json.load(fh)
                _fa = (_pjson.get("fonte") or {}).get("arquivo")
                # medidas do título do começo no vídeo: a prévia das Escolhas desenha igual (Amanda, 2026-11-11)
                titulo_estilo = titulo_com_escalas(_pjson)
                if _fa:
                    fonte_padrao = f"/fonte/{pj['padrao']}/{_fa}"
            # aba Escolhas com a escolha do padrão: a fonte de cada padrão (a prévia escreve o gancho na do padrão marcado)
            fontes_padroes, fontes_info = {}, {}
            legendas_simples, titulos_padroes = {}, {}
            legendas_padroes = {}   # padrão com legenda palavra por palavra (basico): a prévia do celular desenha o bloco dele
            cartoes_padroes = {}    # os cartões visuais que cada estilo mostra (config.cartoes_visuais, pela tabela)
            telas_cor_padroes = {}  # padrão narrado (produzido): a cor da tela com a data/valor, trocável nas Escolhas
            narrados_padroes = {}
            cadernos_padroes = {}   # modo caderno (Tutorial Caderno, 2026-12-02): a folha do celular, das contas do motor/caderno.py
            zooms_padroes = {}      # zooms dinâmicos de cada estilo: sempre / escolha / nao
            efeitos_padroes = {}    # glow / negativo que cada estilo sabe fazer
            lugar_padroes = {}      # o estilo deixa escolher o lugar da legenda? (config.tem_lugar_legenda, 2026-12-01)
            destaque_padroes = {}   # o estilo tem palavras em destaque? (o estilo Amanda e o narrado não)
            bordas_padroes = {}     # cantos das fotos de cada padrão: a escolha vem marcada com o do padrão (2026-11-17)
            for _pf in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
                try:
                    with open(_pf, encoding="utf-8") as fh:
                        _sj = json.load(fh)
                    _pid = os.path.basename(os.path.dirname(_pf))
                    _fa = (_sj.get("fonte") or {}).get("arquivo")
                    if _fa:
                        fontes_padroes[_pid] = f"/fonte/{_pid}/{_fa}"
                        fontes_info[_pid] = info_fonte(os.path.join(RAIZ, "padroes", _pid, _fa), f"/fonte/{_pid}/",
                                                       os.path.join(RAIZ, "padroes", _pid), _sj)
                    titulos_padroes[_pid] = titulo_com_escalas(_sj)
                    from config import bordas_padrao
                    bordas_padroes[_pid] = bordas_padrao(_sj)
                    destaque_padroes[_pid] = __import__("config").tem_palavras_destaque(_sj)   # palavras em destaque (2026-11-19)
                    efeitos_padroes[_pid] = __import__("config").efeitos_legenda(_sj)        # efeitos da legenda (2026-11-19)
                    lugar_padroes[_pid] = __import__("config").tem_lugar_legenda(_sj)        # lugar da legenda (2026-12-01)
                    zooms_padroes[_pid] = __import__("config").zooms_dinamicos_de(_sj)       # zooms dinâmicos (2026-11-19)
                    cartoes_padroes[_pid] = __import__("config").cartoes_visuais(_sj)       # título, destaque, movimento (2026-12-05)
                    if (_sj.get("tela_cor") or {}).get("cor"):
                        telas_cor_padroes[_pid] = _sj["tela_cor"]["cor"]
                    if _sj.get("modo") == "caderno":      # prévia do celular do modo caderno (video.html -> cadernoPrevia)
                        try:
                            sys.path.insert(0, os.path.join(RAIZ, "motor"))
                            import caderno as _cad
                            _mn = ""
                            try:
                                with open(os.path.join(RAIZ, "marcas", pj.get("marca") or "-", "marca.json"), encoding="utf-8") as _fm:
                                    _mn = json.load(_fm).get("nome", "")
                            except (OSError, ValueError):
                                pass
                            cadernos_padroes[_pid] = _cad.previa_dados(_sj, _pid, pd, _mn)
                        except Exception as _e:   # noqa: BLE001
                            print(f"caderno {_pid}: {_e}", file=sys.stderr)
                    if _sj.get("modo") == "narrado":      # prévia do celular do padrão narrado (video.html -> legNarradoPrevia)
                        from config import tela_segura
                        _ts, _lg = tela_segura(_sj), _sj.get("legenda") or {}
                        narrados_padroes[_pid] = {
                            "px": round((_lg.get("tamanho_pct_altura") or 0.0208) * 1920), "posicao": _lg.get("posicao", 0.49),
                            "peso": (_sj.get("fonte") or {}).get("peso", 500), "espacamento": _lg.get("espacamento", "0"),
                            "palavras_max": _lg.get("palavras_max", 3), "fps": (_sj.get("travado") or {}).get("fps_efetivo", 12),
                            "esq": _ts["seguro_esquerda"] * 100, "dir": _ts["seguro_direita"] * 100,
                            "cor": (_sj.get("tela_cor") or {}).get("cor"), "sep": ((_sj.get("tela_cor") or {}).get("contador") or {}).get("separador_milhar", "."),
                            "cor_de": 6.0, "cor_ate": 7.6,   # = motor/previa_narrado.py PV_COR_DE / PV_COR_ATE
                            "papel": _sj.get("papel") and {"troca": _sj["papel"].get("troca_por_segundo", 4),
                                                           "n": _sj["papel"].get("variacoes", 4),
                                                           "freq": (_sj["papel"].get("ondula") or {}).get("frequencia", 0.05),
                                                           "forca": (_sj["papel"].get("ondula") or {}).get("forca_px", 2.8)}}
                    # o estilo da legenda (a lista única do editor, config.LEGENDA_OPCOES; Amanda, 2026-12-05: "Uma lista
                    # só"): cada opção com os valores dela, pela mesma conta do motor (config.legenda_da_opcao). As opções
                    # em blocos vão pra prévia palavra por palavra; a frase curta (ou a legenda de tipo fixo do estilo) pra
                    # prévia da legenda do jeito simples
                    _C = __import__("config")
                    _lg = _sj.get("legenda") or {}
                    _ops = [q_["id"] for q_ in ((_C.pergunta_legenda(_sj) or {}).get("opcoes") or [])]
                    _res = {o: (_C.legenda_da_opcao(_sj, o).get("legenda") or {}) for o in _ops}
                    _vpp = [o for o in _ops if _res[o].get("palavra_por_palavra")]
                    _pad = (_C.pergunta_legenda(_sj) or {}).get("resposta")
                    _lg_base_pp = bool(not _ops and _lg.get("palavra_por_palavra"))      # legenda fixa palavra por palavra
                    _lgpp = _res[_pad if _pad in _vpp else _vpp[0]] if _vpp else (_lg if _lg_base_pp else None)
                    if _lgpp:
                        # a prévia do celular desenha cada bloco pelo encaixe do vídeo (/legenda-previa.png); daqui só vão o
                        # jeito de dividir, a entrada das palavras e os blocos que o MOTOR fez pra frase do celular (a mesma
                        # divisão e os mesmos destaques do vídeo, um por opção em blocos; 2026-11-19)
                        legendas_padroes[_pid] = {"pp_vars": _vpp if _ops else [None], "estilo_padrao": _pad,
                            "apelidos": _lg.get("estilos_apelidos") or {},
                            "entrada": (_lgpp.get("palavra_por_palavra") or {}).get("entrada") or {},
                            "variacoes": {o: {"linha_inteira": bool(_res[o].get("linha_inteira"))} for o in _ops}}
                        _pv = ler("escolhas/previa.json") or {}
                        _bl = {}
                        for _v in (_vpp or [None]):
                            _it = blocos_previa(_pv, pd, _pid, _v)
                            if _it is not None:
                                _bl[_v or ""] = {"itens": _it, "linha_inteira": bool((_res.get(_v) or _lgpp).get("linha_inteira"))}
                        legendas_padroes[_pid]["blocos"] = _bl
                    # a frase curta da lista (ou a legenda fixa do estilo): a prévia da legenda do jeito simples
                    _lg = _res.get("frase") or (None if _lg_base_pp else _lg)
                    if _lg is not None:
                        # os outros padrões: a prévia do celular desenha a legenda do jeito dele (Amanda, 2026-11-13:
                        # "o player da miniatura mostra uma prévia de cada opção selecionada na aba Escolhas")
                        from config import tela_segura
                        _ts = tela_segura(_sj)
                        _bs = __import__("config").layouts_de(_sj)["bases"]
                        _cp, _kw, _fo = _lg.get("composta") or {}, __import__("config").palavras_chave_de(_sj), _sj.get("fonte") or {}
                        _lar = str(_lg.get("largura", "100%"))
                        legendas_simples[_pid] = {
                            "px": _lg.get("tamanho_px", 48), "peso": _lg.get("peso") or _fo.get("peso") or 700,
                            "variavel": bool(_fo.get("pesos")),
                            "posicao": _lg["posicao"] if _lg.get("posicao") is not None else (_bs[0].get("legenda_centro") or 67) / 100,
                            "largura": float(_lar.rstrip("%")) if _lar.endswith("%") else 100,
                            "entrelinha": _lg.get("entrelinha", 1.1), "espacamento": _lg.get("espacamento", "0"),
                            "sombra": _lg.get("sombra") if isinstance(_lg.get("sombra"), str) else
                                      (f"0 {(_lg['sombra'].get('desce_px') or 3)}px {(_lg['sombra'].get('desfoque_px') or 6)}px rgba(0,0,0,{_lg['sombra'].get('opacidade', .35)})"
                                       if isinstance(_lg.get("sombra"), dict) else ""),
                            "caixa": __import__("config").caixa_da_legenda(_lg), "desenhada": True, "niveis": bool(_lg.get("composta")), "linhas_max": _lg.get("linhas_max") or 1,
                            "palavras_max": _lg.get("palavras_max") or 6, "caracteres": _lg.get("caracteres_por_linha") or 30,
                            "equilibrar": bool(_lg.get("equilibrar_linhas")), "cor": _sj.get("cor_texto") or "#fff",
                            "esq": _ts["seguro_esquerda"] * 100, "dir": _ts["seguro_direita"] * 100, "base": _ts["seguro_base"] - _ts.get("folga_base_texto", 0),
                            "dir_alto": _ts.get("seguro_direita_alto", _ts["seguro_direita"]) * 100, "icones": _ts.get("icones_topo", 0),
                            # legenda composta (amanda-dinamico): palavras pequenas + uma grande
                            "composta": {"pequena_px": _cp.get("pequena_px", _lg.get("tamanho_px", 62)), "razao": _cp.get("razao", 2.1),
                                         "esp_grande": _cp.get("espacamento_grande", -0.045)} if _cp else None,
                            # palavras-chave (opcional): uma linha pequena e a palavra grande, na cor de destaque
                            "kw": {"posicao": _kw.get("posicao", .47), "pequena_px": _kw.get("pequena_px", 44),
                                   "min": _kw.get("principal_min_px", 100), "max": _kw.get("principal_max_px", 220),
                                   "alvo": _kw.get("largura_alvo_px", 680), "esp_p": _kw.get("espacamento_pequena", "0"),
                                   "esp_g": _kw.get("espacamento_principal", "0"), "sombra": _kw.get("sombra", "")} if _kw else None}
                        # os blocos da frase do celular divididos pelo MOTOR (legendas_texto.dividir, a mesma conta do vídeo;
                        # 2026-11-19: a cópia em JavaScript da página dividia diferente)
                        _pv = ler("escolhas/previa.json") or {}
                        _pf = _pv.get("palavras") or []
                        if _pf:
                            legendas_simples[_pid]["grupos"] = grupos_previa(_pv, _lg, pd)
                except Exception:
                    pass
            # fotos e vídeos dela pra este vídeo (insercoes/<nome do bruto>/): a aba Escolhas mostra quantos já tem
            pins = os.path.join(RAIZ, "insercoes", os.path.splitext(pj.get("bruto") or slug)[0])
            n_ins = len([f for f in os.listdir(pins) if not f.startswith(".") and os.path.isfile(os.path.join(pins, f))]) if os.path.isdir(pins) else 0
            ws = ler("transcricao/aroll.words.json") or []
            _pn = ler("painel.json") or {}
            _cc = _pn.get("capcut")
            if _cc:   # projeto do CapCut: ficou velho (o vídeo mudou depois) ou parou no meio (o servidor reiniciou)?
                try:
                    sys.path.insert(0, os.path.join(RAIZ, "motor"))
                    import capcut as _ccm
                    if _cc.get("estado") == "pronto" and not os.path.exists(os.path.join(pd, _cc.get("arquivo") or "-")):
                        _pn["capcut"] = _cc = {"apagado": True}    # o .zip saiu (limpeza de 1 dia ou à mão): o botão prepara de novo
                    elif _cc.get("estado") == "pronto":
                        _cc["velho"] = bool(_cc.get("assinatura")) and _cc["assinatura"] != _ccm.assinatura(pd)
                    elif _cc.get("estado") == "gerando" and slug not in CAPCUT_RODANDO and _ccm_tv().quem(pd) != "capcut":
                        _cc.update(estado="erro", erro="parou no meio (o computador ou o dashboard reiniciou)")
                except Exception:
                    pass
            _ccx = {}   # o que trava o botão do CapCut e o "Salvar e refazer" (motor/trava.py; Amanda, 2026-11-12)
            try:
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import capcut as _ccm, trava as _tv
                _ccx = {"nao_serve": _ccm.serve(_ccm.Projeto(pd)), "trava": _tv.quem(pd) or ("capcut" if slug in CAPCUT_RODANDO else None),
                        "previsao": _ccm.previsao(pd) if not (_cc or {}).get("estado") == "gerando" else None}
            except Exception:
                pass
            # ENTREGA (2026-11-19): o andamento do render e o que segue por trás ficam em arquivos próprios (fora da
            # "versão", que redesenharia a página inteira a cada 10 s); entram aqui na resposta. Entrega que morreu no
            # meio (a trava sumiu) nunca deixa a página presa em "fazendo o seu vídeo final".
            if (_pn or {}).get("trabalhando"):
                _tbv = trabalho_vivo(pd, _pn["trabalhando"])
                _pn = dict(_pn, trabalhando=_tbv) if _tbv else {k: v for k, v in _pn.items() if k != "trabalhando"}
            _gd = ler("cache/guardar.json")
            if isinstance(_gd, dict):
                _pn = dict(_pn, guardar=_gd)
            try:    # a pergunta Filtro sempre com resposta; com a cor presa, só o filtro do vídeo (2026-12-07)
                import aplicar_filtro as _af
                _pn = _af.pergunta_na_pagina(pd, pj, _pn)
            except Exception:
                pass
            self._json({"slug": slug, "versao": versao, "painel": _pn, "projeto": pj,
                        "pagina": _hora_da_pagina(),
                        "layouts": nomes, "tela_verde": tela_verde, "capcut_info": _ccx, "titulos": titulos, "palavras": [[w["s"], w["w"]] for w in ws],
                        "edicao": ler("edicao.json"), "storyboard": efeitos_de_agora(ler("storyboard/momentos.json"), pd),
                        "plano_md": open(os.path.join(pd, "plano.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(pd, "plano.md")) else None,
                        "preview": os.path.isfile(os.path.join(pd, "composicao", "index.html")),
                        "preview_mp4": preview_pronto(pd), "entregues": entregues, "post": post, "final_velho": bool(_velho), "insercoes": n_ins,   # preview_mp4 = nome antigo: o preview está pronto (com ou sem mp4)
                        "quadro_base": quadro_base, "fonte_padrao": fonte_padrao, "titulo_estilo": titulo_estilo, "fontes_padroes": fontes_padroes, "fontes_info": fontes_info, "musicas": musicas_biblioteca(), "musica_max_mb": MUSICA_MAX_MB, "fontes_sistema": _fsis(), "fontes_marca_info": {**{f["arquivo"]: info_fonte(os.path.join(RAIZ, "motor", "fontes", f["arquivo"][len("sistema/"):]), "/fonte-sistema/", os.path.join(RAIZ, "motor", "fontes")) for f in _fsis()}, **{f["arquivo"]: info_fonte(os.path.join(RAIZ, "marcas", pj.get("marca") or "", f["arquivo"]), f"/marca-fonte/{pj.get('marca') or ''}/", os.path.join(RAIZ, "marcas", pj.get("marca") or "")) for f in marca_paleta(pj.get("marca") or "")["fontes"]}}, "legendas_padroes": legendas_padroes, "telas_cor_padroes": telas_cor_padroes, "narrados_padroes": narrados_padroes, "cadernos_padroes": cadernos_padroes, "bordas_padroes": bordas_padroes, "destaque_padroes": destaque_padroes, "efeitos_padroes": efeitos_padroes, "lugar_legenda": lugar_previa(pd, lugar_padroes), "zooms_padroes": zooms_padroes, "cartoes_padroes": cartoes_padroes, "estilos_info": estilos_info_do_video(pd, lugar_previa(pd, lugar_padroes)), "sem_estilo": __import__("sem_estilo").opcoes(), "legendas_simples": legendas_simples, "titulos_padroes": titulos_padroes,
                        "previa_frase": (ler("escolhas/previa.json") or {}).get("palavras") or [], "palavras_amostra": [] if ws else [w["w"] for w in (ler("transcricao/bruto.words.json") or [])[:400]],"paleta": marca_paleta(pj.get("marca") or ""), "estilos_salvos": estilos_salvos(pj.get("marca") or ""), "velocidades": velocidades(pd), "previa_velocidade": previa_velocidade(pd), "alternativas": alternativas,
                        "midias": os.path.isfile(os.path.join(pd, "midias.json")),
                        "midias_enviado": bool(_md.get("enviado")),
                        "abas_velhas": __import__("pedidos").abas_velhas(pd),   # storyboard/preview de antes das Escolhas/Mídias de agora (2026-12-02)
                        "desistir": __import__("ajuste").marca_mexer(pd),   # o "Desistir das mudanças" (2026-11-26)
                        "min_etapas": __import__("painel").minutos_etapas(pd),   # o aviso de mexer numa aba de antes
                        "midias_pedidos": len(__import__("midias_pedidos").pendentes(_md)),   # comentários da aba Mídias ainda sem resposta
                        "disco_gb": round(shutil.disk_usage(os.path.expanduser("~")).free / 1e9, 1)})   # bolinha verde da etapa Mídias na pílula
            return

        # prévia da legenda desenhada (amanda-dinamico) na aba Escolhas: o bloco com o código do motor (previa_legenda.py)
        if path == "/legenda-previa.png":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            g = lambda k: (qs.get(k) or [""])[0]
            try:
                pid = g("padrao")
                pbase = os.path.join(RAIZ, "padroes", pid)
                with open(os.path.join(pbase, "padrao.json"), encoding="utf-8") as fh:
                    _S = json.load(fh)
                from config import legenda_da_opcao    # o estilo da legenda escolhido (a lista única): a mesma conta do config.Projeto
                _S = legenda_da_opcao(_S, g("var") or None)
                from config import escalar_legenda      # tamanho da legenda escolhido nas Escolhas (a mesma conta do motor)
                _S = escalar_legenda(_S, g("esc") or 1)
                fonte = os.path.join(pbase, (_S.get("fonte") or {}).get("arquivo", ""))
                if g("fonte_marca"):
                    from config import arquivo_fonte_escolhida
                    fm = arquivo_fonte_escolhida(g("fonte_marca"), os.path.join(RAIZ, "marcas", g("marca") or "_"))
                    if fm:
                        fonte = fm
                if not self._seguro(fonte, pbase) and not fonte.startswith((os.path.join(RAIZ, "marcas"), os.path.join(RAIZ, "motor", "fontes"))):
                    raise ValueError("fonte")
                # grossura e itálico das Escolhas (2026-11-16): a mesma conta do motor (config.Projeto)
                from config import resolver_fonte, faixa_familia, ajustar_pesos, passo_peso, arquivo_tela
                _it = {"1": True, "0": False}.get(g("it"))
                fonte, _incl = resolver_fonte(fonte, _it)
                if passo_peso(g("pd")) or _it is not None:
                    _S = ajustar_pesos(_S, passo_peso(g("pd")), faixa_familia(fonte))
                _lg = _S.get("legenda") or {}
                fonte = arquivo_tela(fonte, _lg.get("peso") or (_S.get("fonte") or {}).get("peso"), _incl)   # como o vídeo desenha
                import previa_legenda
                _tx = g("txt")[:200]
                if g("cx") in ("normal", "maiusculas", "minusculas"):     # maiúsculas/minúsculas (Detalhes da fonte)
                    from config import caixa_txt
                    _tx = caixa_txt(_tx, g("cx"))
                    _S = dict(_S, legenda=dict(_S.get("legenda") or {}, caixa="normal"))
                body = previa_legenda.png(_S, _tx, fonte, g("cor") or None, g("dest") or None,
                                          int(g("so")) if g("so").isdigit() else None)   # só a palavra n (a entrada palavra por palavra)
            except Exception as e:
                self.send_error(400, str(e)[:80])
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", len(body))
            self.send_header("Cache-Control", "max-age=3600")
            self.end_headers()
            self.wfile.write(body)
            return

        # fontes da marca (as que ela subiu na aba Escolhas)
        # A FONTE NUMA GROSSURA (Escolhas, 2026-11-16): o arquivo da grossura (da família, ou feito pelo motor engrossando
        # ou afinando o traço) e o itálico (a irmã, ou inclinada), a mesma conta do motor (config.arquivo_peso), pra prévia
        # do celular desenhar igual ao vídeo. /fonte-peso/<padroes|marcas>/<nome>/<arquivo>?w=600&it=1
        m = re.match(r"/fonte-peso/(padroes|marcas|sistema)/([^/]+)/(.+)$", path)
        if m:
            base = os.path.join(RAIZ, "motor", "fontes") if m.group(1) == "sistema" else \
                os.path.join(RAIZ, m.group(1), urllib.parse.unquote(m.group(2)))
            full = os.path.join(base, urllib.parse.unquote(m.group(3)))
            try:
                if not (self._seguro(full, base) and os.path.isfile(full)):
                    raise ValueError("fonte")
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                w = int((qs.get("w") or ["400"])[0])
                it = (qs.get("it") or ["0"])[0] == "1"
                from config import resolver_fonte, arquivo_peso, faixa_fonte
                arq, incl = resolver_fonte(full, it) if it != faixa_fonte(full)["italico"] else (full, False)
                self._file(arquivo_peso(arq, w, incl))
            except Exception:
                self.send_error(404)
            return

        m = re.match(r"/estilo-exemplo/([^/]+)/(exemplo\.(?:mp4|jpg))$", path)   # vídeo de exemplo de cada estilo (2026-11-19)
        if m:
            nome = urllib.parse.unquote(m.group(1))
            estilo = os.path.join(RAIZ, "padroes", nome)   # conferido dentro do estilo: o estilo pode ser um link (Editor Reels)
            full = os.path.join(estilo, "exemplo", m.group(2))
            if nome not in (".", "..") and self._seguro(full, estilo) and os.path.isfile(full):
                self._file(full)
            else:
                self.send_error(404)
            return

        m = re.match(r"/fonte-sistema/(.+)$", path)       # fontes do sistema (motor/fontes, 2026-11-18)
        if m:
            base = os.path.join(RAIZ, "motor", "fontes")
            full = os.path.join(base, urllib.parse.unquote(m.group(1)))
            if self._seguro(full, base) and os.path.isfile(full):
                self._file(full)
            else:
                self.send_error(404)
            return

        m = re.match(r"/marca-fonte/([^/]+)/(.+)$", path)
        if m:
            base = os.path.join(RAIZ, "marcas", urllib.parse.unquote(m.group(1)))
            full = os.path.join(base, urllib.parse.unquote(m.group(2)))
            if self._seguro(full, base) and os.path.isfile(full):
                self._file(full)
            else:
                self.send_error(404)
            return

        # fontes de um padrão (aba Escolhas: cada opção de fonte aparece escrita nela)
        m = re.match(r"/fonte/([^/]+)/(.+)$", path)
        if m:
            base = os.path.join(RAIZ, "padroes", urllib.parse.unquote(m.group(1)))
            full = os.path.join(base, urllib.parse.unquote(m.group(2)))
            if self._seguro(full, base) and os.path.isfile(full):
                self._file(full)
                return
            self.send_error(404)
            return

        # músicas da biblioteca (_audio/musicas/), pra ouvir as sugestões na aba Escolhas
        m = re.match(r"/musica/(.+)$", path)
        if m:
            base = os.path.join(RAIZ, "_audio", "musicas")
            full = os.path.join(base, urllib.parse.unquote(m.group(1)))
            if self._seguro(full, base) and os.path.isfile(full):
                self._file(full)
                return
            self.send_error(404)
            return

        m = re.match(r"/editados/(.+)$", path)
        if m:
            full = os.path.join(RAIZ, "editados", urllib.parse.unquote(m.group(1)))
            if self._seguro(full, os.path.join(RAIZ, "editados")):
                if not os.path.isfile(full) and armazem.modo() == "drive":   # já liberado do Mac: baixa do Drive pra tocar
                    try:
                        armazem.garantir("editados/" + os.path.basename(full))
                    except Exception:
                        pass
                self._file(full)
                return
            self.send_error(403)
            return

        # painel de mídias (opções de imagem/vídeo de cada lugar do plano; a pessoa escolhe)
        m = re.match(r"/midias/([^/]+)/?$", path)
        if m:
            self._file(os.path.join(RAIZ, "motor", "midias.html"))
            return

        m = re.match(r"/api/projeto/([^/]+)/midias/versao$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            arqs = [os.path.join(pd, "midias.json")]
            md = os.path.join(pd, "cache", "midias")
            if os.path.isdir(md):
                arqs += [os.path.join(md, f) for f in os.listdir(md)]
            self._json({"versao": max((hora_do_arquivo(f, 0) for f in arqs), default=0)})
            return

        m = re.match(r"/api/projeto/([^/]+)/midias$", path)
        if m:
            fp = os.path.join(RAIZ, "projetos", m.group(1), "midias.json")
            if not os.path.isfile(fp):
                self._json({"error": "midias.json não encontrado"}, 404)
                return
            with open(fp, encoding="utf-8") as f:
                D = json.load(f)
            jeitos_em_dia(m.group(1), D)
            try:     # o jeito que um "Só você falando" ganha com a mídia: o do estilo (config.jeito_imagem_nova, 2026-12-05)
                D["jeito_imagem_nova"] = __import__("config").jeito_imagem_nova(__import__("config").Projeto(os.path.dirname(fp)).S)
            except Exception:
                pass
            self._json(D)
            return

        # a conta da animação de UM momento, quando ela escolhe a animação na aba Mídias (Amanda, 2026-11-23: "só se o
        # usuário clicar na opção de animação para visualizar"): a mesma conta da montagem, com o rosto que a prévia usa
        # o vídeo trocado tocando na prévia do Ajuste fino (Amanda, 2026-11-23: "Sim, tocar na hora"): o vídeo já no
        # computador toca do ponto; senão o pedaço é baixado em segundo plano (o servidor atende um pedido por vez: nunca
        # baixar dentro do pedido) e a página pergunta de novo até ele chegar
        m = re.match(r"/api/projeto/([^/]+)/ajuste/video$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import ajuste as _AJ
                from config import Projeto
                ini = q.get("ini")
                dur = max(0.5, float(q.get("dur") or 3))
                tipo, cam, comeco = _AJ.video_previa(Projeto(pd), q.get("lugar"), q.get("de_lugar"), q.get("link", ""),
                                                     int(float(ini)) if ini not in (None, "", "null") else None, dur)
                if tipo == "arquivo":
                    real = os.path.realpath(cam)
                    if real.startswith(os.path.realpath(pd) + os.sep):
                        url = f"/projeto/{m.group(1)}/" + urllib.parse.quote(os.path.relpath(real, os.path.realpath(pd)))
                    else:
                        url = "/insercoes/" + urllib.parse.quote(os.path.relpath(real, os.path.realpath(os.path.join(RAIZ, "insercoes"))))
                    self._json({"url": url, "inicio": comeco})
                elif tipo == "baixar":
                    st = VIDEO_PREVIA.get(cam)
                    if st and st.startswith("erro"):
                        self._json({"erro": st[5:]})
                    else:
                        if st is None:
                            VIDEO_PREVIA[cam] = "baixando"
                            def _baixa(dest=cam, link=q.get("link", ""), a=comeco, z=comeco + int(round(dur + 1))):
                                import midias_trecho as _MT
                                os.makedirs(os.path.dirname(dest), exist_ok=True)
                                e = _MT._baixar(link, a, z, dest + ".parte.mp4")
                                if not e and os.path.exists(dest + ".parte.mp4"):
                                    os.replace(dest + ".parte.mp4", dest)
                                    VIDEO_PREVIA.pop(dest, None)
                                else:
                                    VIDEO_PREVIA[dest] = "erro:" + (e or "não baixou")
                            threading.Thread(target=_baixa, daemon=True).start()
                        self._json({"baixando": True})
                else:
                    self._json({"nada": cam})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # O TIKTOK NO PLAYER É SEMPRE A CÓPIA DO EDITOR (Amanda, 2026-12-08: o mesmo vídeo que abriu de manhã mostrou
        # "Assista a este vídeo no TikTok"; "não tem critério hoje de quando o TikTok abre e quando não" → "Sempre a cópia"):
        # o editor baixa uma cópia leve uma vez (cache/tiktok/<id>.mp4, em segundo plano) e o player toca ela, contando o
        # tempo; só se não baixar o passo a passo do ssstik aparece
        m = re.match(r"/api/projeto/([^/]+)/tiktok-local$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            link = (urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("link") or [""])[0]
            tid = (re.search(r"tiktok\.com/@[\w.-]+/video/(\d+)", link) or [None, None])[1]
            if not tid or not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                self._json({"erro": "vídeo não encontrado"})
                return
            dest = os.path.join(pd, "cache", "tiktok", tid + ".mp4")
            if os.path.exists(dest):
                self._json({"url": f"/projeto/{m.group(1)}/cache/tiktok/{tid}.mp4"})
                return
            st = VIDEO_PREVIA.get(dest)
            if st and st.startswith("erro"):
                self._json({"erro": st[5:]})
                return
            if st is None:
                VIDEO_PREVIA[dest] = "baixando"
                def _baixa(dest=dest, link=link):
                    sys.path.insert(0, os.path.join(RAIZ, "motor"))
                    import midias_trecho as _MT
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    e = _MT._baixar(link, 0, None, dest + ".parte.mp4", leve=True)
                    if not e and os.path.exists(dest + ".parte.mp4"):
                        os.replace(dest + ".parte.mp4", dest)
                        VIDEO_PREVIA.pop(dest, None)
                    else:
                        VIDEO_PREVIA[dest] = "erro:" + (e or "não baixou")
                threading.Thread(target=_baixa, daemon=True).start()
            self._json({"baixando": True})
            return

        m = re.match(r"/api/projeto/([^/]+)/meus-arquivos$", path)
        if m:   # "Ver meus arquivos" (Amanda, 2026-12-12): a pasta da marca do vídeo, os mais usados primeiro
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                import meus_arquivos
                marca = meus_arquivos.marca_do_projeto(pd)
                self._json(meus_arquivos.listar(marca) if marca else {"marca": "", "itens": [], "tamanho_mb": 0})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/meus-arquivos/([^/]+)/(.+)$", path)
        if m:   # as fotos, os vídeos e as miniaturas da pasta da marca (só o que está dentro dela)
            base = os.path.join(RAIZ, "marcas", urllib.parse.unquote(m.group(1)), "meus-arquivos")
            full = os.path.join(base, urllib.parse.unquote(m.group(2)))
            if os.path.isdir(base) and self._seguro(full, base) and self._seguro(base, os.path.join(RAIZ, "marcas")):
                self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/insercoes/(.+)$", path)
        if m:   # os arquivos das inserções (só pra tocar na prévia do Ajuste fino)
            full = os.path.join(RAIZ, "insercoes", urllib.parse.unquote(m.group(1)))
            if self._seguro(full, os.path.join(RAIZ, "insercoes")):
                self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/api/projeto/([^/]+)/efeito-se-falar$", path)   # vídeo de antes: o lugar do efeito na hora da troca
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import efeitos_visuais as _EVs
                from config import Projeto
                with open(os.path.join(pd, "storyboard", "momentos.json"), encoding="utf-8") as fh:
                    mq = next((x for x in json.load(fh).get("momentos", []) if str(x.get("n")) == (q.get("n") or [""])[0]), None)
                if not mq:
                    raise ValueError("quadro não encontrado")
                P_ = Projeto(pd)
                self._json(_EVs.se_falar(P_, P_.edicao() or {}, float(mq["de"]), float(mq["ate"]), mq.get("fala", "")))
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return
        m = re.match(r"/api/projeto/([^/]+)/midias/animacao$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import animacoes
                from config import Projeto, tela_segura
                P_ = Projeto(pd)
                tipo, lid = (q.get("tipo") or [""])[0], (q.get("lugar") or [""])[0]
                if tipo not in animacoes.POR_ID:
                    raise ValueError("animação desconhecida")
                with open(os.path.join(pd, "midias.json"), encoding="utf-8") as fh:
                    l = next((x for x in json.load(fh).get("lugares", []) if x.get("id") == lid), None)
                if not l or l.get("de") is None or l.get("ate") is None:
                    raise ValueError("momento não encontrado")
                du = max(l["ate"] - l["de"], 0.5)
                rosto = animacoes.rosto_do_lugar(pd, l, P_.S, P_.edicao() if os.path.exists(os.path.join(pd, "edicao.json")) else {})
                self._json({"planos": animacoes.planos(tipo, rosto, tela_segura(P_.S), du), "dur": round(du, 2)})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/projeto/([^/]+)/(.+)$", path)
        if m:
            slug, ap = m.group(1), urllib.parse.unquote(m.group(2))
            full = os.path.join(RAIZ, "projetos", slug, ap)
            if self._seguro(full, os.path.join(RAIZ, "projetos", slug)):
                self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/assets/([^/]+)/(.+)$", path)
        if m:
            slug, ap = m.group(1), urllib.parse.unquote(m.group(2))
            full = os.path.join(RAIZ, "projetos", slug, "composicao", "assets", ap)
            if self._seguro(full, os.path.join(RAIZ, "projetos", slug)):
                self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/marca/([^/]+)/(.+)$", path)
        if m:
            marca, ap = m.group(1), urllib.parse.unquote(m.group(2))
            full = os.path.join(RAIZ, "marcas", marca, ap)
            if self._seguro(full, os.path.join(RAIZ, "marcas", marca)):
                self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/api/projeto/([^/]+)/ajuste/previa-texto$", path)     # texto na hora: pronto? qual a chave?
        if m:
            st = PREVIA_TEXTO.get(m.group(1)) or {}
            existe = os.path.isfile(os.path.join(RAIZ, "projetos", m.group(1), "cache", "_sombra", "composicao", "index.html"))
            self._json({"rodando": bool(st.get("rodando")), "chave": st.get("chave") if existe else None, "erro": st.get("erro")})
            return

        m = re.match(r"/previa-texto/([^/]+)/(.+)$", path)     # a composição da cópia com o texto novo (Ajuste fino)
        if m:
            slug, cp = m.group(1), urllib.parse.unquote(m.group(2))
            base = os.path.join(RAIZ, "projetos", slug, "cache", "_sombra", "composicao")
            full = os.path.join(base, cp)
            if self._seguro(full, base):
                if cp == "index.html" and os.path.isfile(full):
                    self._serve_composition(full)
                else:
                    self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/composicao/([^/]+)/(.+)$", path)
        if m:
            slug, cp = m.group(1), urllib.parse.unquote(m.group(2))
            full = os.path.join(RAIZ, "projetos", slug, "composicao", cp)
            if self._seguro(full, os.path.join(RAIZ, "projetos", slug)):
                if cp == "index.html" and os.path.isfile(full):
                    self._serve_composition(full)
                else:
                    self._file(full)
                return
            self.send_error(403)
            return

        m = re.match(r"/api/insercoes/([^/]+)$", path)
        if m:
            slug = m.group(1)
            proj_dir = os.path.join(RAIZ, "projetos", slug)
            pj_file = os.path.join(proj_dir, "projeto.json")
            result = {"local": []}
            img_dir = os.path.join(proj_dir, "composicao", "assets", "img")
            if os.path.isdir(img_dir):
                for f in sorted(os.listdir(img_dir)):
                    if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')):
                        fp = os.path.join(img_dir, f)
                        result["local"].append({"nome": f, "tamanho": os.path.getsize(fp)})
            ins_dir = os.path.join(RAIZ, "insercoes")
            if os.path.isfile(pj_file):
                with open(pj_file, encoding="utf-8") as fh:
                    pj = json.load(fh)
                bruto_nome = pj.get("bruto", "")
                nome_sem_ext = os.path.splitext(bruto_nome)[0]
                ins_local = os.path.join(ins_dir, nome_sem_ext)
                # POR TRÁS (Amanda, 2026-11-26: "ficaram trabalhando por 4h"): o servidor atende um pedido por vez; trazer
                # as fotos do Drive aqui dentro parava a página inteira enquanto o Drive demorava (até 30 min)
                # (as duas linhas registradas das clientes ficam iguais: a condição e o garantir_pasta)
                if armazem.modo() == "drive" and time.time() - _ULTIMA_INS.get(nome_sem_ext, 0) > 20:
                    _ULTIMA_INS[nome_sem_ext] = time.time()
                    if nome_sem_ext not in _TRAZENDO_INS:
                        _TRAZENDO_INS.add(nome_sem_ext)

                        def _traz(nome_sem_ext=nome_sem_ext):
                            try:
                                armazem.garantir_pasta("insercoes/" + nome_sem_ext)
                            except Exception:
                                pass
                            finally:
                                _TRAZENDO_INS.discard(nome_sem_ext)
                                _ULTIMA_INS[nome_sem_ext] = time.time()
                        threading.Thread(target=_traz, daemon=True).start()
                result["trazendo_do_drive"] = nome_sem_ext in _TRAZENDO_INS
                if os.path.isdir(ins_local):
                    result["insercoes_pasta"] = ins_local
                    result["insercoes_arquivos"] = sorted(os.listdir(ins_local))
            self._json(result)
            return

        if path == "/api/padroes":
            padroes_dir = os.path.join(RAIZ, "padroes")
            result = []
            if os.path.isdir(padroes_dir):
                for nome in sorted(os.listdir(padroes_dir)):
                    pd = os.path.join(padroes_dir, nome)
                    if not os.path.isdir(pd) or nome.startswith('.'):
                        continue
                    info = {"slug": nome, "pronto": False}
                    pj = os.path.join(pd, "padrao.json")
                    if os.path.isfile(pj):
                        with open(pj, encoding="utf-8") as f:
                            data = json.load(f)
                        info.update(data)
                        info["pronto"] = os.path.isfile(os.path.join(pd, "PLAYBOOK.md")) and data.get("status") != "em criação"  # padrão incompleto não aparece como pronto
                    result.append(info)
            self._json(result)
            return

        m = re.match(r"/api/padrao/([^/]+)$", path)
        if m:
            nome = m.group(1)
            pd = os.path.join(RAIZ, "padroes", nome)
            if not os.path.isdir(pd):
                self._json({"error": "Estilo não encontrado"}, 404)
                return
            result = {"slug": nome}
            pj = os.path.join(pd, "padrao.json")
            if os.path.isfile(pj):
                with open(pj, encoding="utf-8") as f:
                    result.update(json.load(f))
            result["pronto"] = os.path.isfile(os.path.join(pd, "PLAYBOOK.md")) and result.get("status") != "em criação"
            result["fontes"] = []
            fd = os.path.join(pd, "fontes")
            if os.path.isdir(fd):
                result["fontes"] = [f for f in os.listdir(fd) if f.endswith(('.ttf', '.otf', '.woff2'))]
            self._json(result)
            return

        m = re.match(r"/padrao/([^/]+)/(.+)$", path)
        if m:
            padrao, ap = m.group(1), urllib.parse.unquote(m.group(2))
            full = os.path.join(RAIZ, "padroes", padrao, ap)
            if self._seguro(full, os.path.join(RAIZ, "padroes", padrao)):
                self._file(full)
                return
            self.send_error(403)
            return

        if path == "/api/varrer":
            VIDEO_EXT = ('.mp4', '.mov', '.m4v', '.mkv', '.avi', '.webm')
            brutos_dir = os.path.join(RAIZ, "brutos")
            proj_dir = os.path.join(RAIZ, "projetos")
            edit_dir = os.path.join(RAIZ, "editados")
            brutos = {b["nome"] for b in armazem.listar_brutos()}
            projetos_slugs = set()
            proj_brutos = {}
            if os.path.isdir(proj_dir):
                for slug in os.listdir(proj_dir):
                    pj_file = os.path.join(proj_dir, slug, "projeto.json")
                    if os.path.isfile(pj_file):
                        projetos_slugs.add(slug)
                        with open(pj_file, encoding="utf-8") as fh:
                            pj = json.load(fh)
                        proj_brutos[slug] = pj.get("video_bruto") or pj.get("bruto", "")
            editados = {f for f in armazem.listar("editados") if f.lower().endswith(VIDEO_EXT)}
            brutos_com_projeto = {v for v in proj_brutos.values() if v}
            novos = sorted(brutos - brutos_com_projeto)
            self._json({
                "brutos": len(brutos),
                "projetos": len(projetos_slugs),
                "editados": len(editados),
                "novos": novos,
                "novos_count": len(novos)
            })
            return

        if path == "/api/brutos":
            brutos_dir = os.path.join(RAIZ, "brutos")
            result = [{"nome": b["nome"], "tamanho_mb": round(b["tamanho"] / 1e6, 1)}
                      for b in sorted(armazem.listar_brutos(), key=lambda b: b["nome"])]
            self._json(result)
            return

        m = re.match(r"/api/projeto/([^/]+)/ajuste$", path)
        if m:   # aba Preview · Ajuste fino: a linha do tempo do vídeo (motor/ajuste.py linha)
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            r = subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "motor", "ajuste.py"), pd, "linha"],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            if r.returncode:
                self._json({"error": (r.stderr or r.stdout)[-400:]}, 500)
                return
            body = r.stdout.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", len(body))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(body)
            return

        m = re.match(r"/api/compor/([^/]+)/status$", path)
        if m:
            slug = m.group(1)
            with _jobs_lock:
                active = {k: v for k, v in _jobs.items() if k.startswith(f"compor-{slug}-")}
            if not active:
                self._json({"status": "idle"})
            else:
                latest = max(active.keys())
                self._json(active[latest])
            return

        self.send_error(404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if re.match(r"/api/projeto/[^/]+/musica$", path) and int(self.headers.get("Content-Length", 0)) > MUSICA_MAX_MB * 1024 * 1024:
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            self._json({"error": f"a música passa de {MUSICA_MAX_MB} MB: mande em mp3 ou m4a"}, 400)
            return
        if re.match(r"/api/projeto/[^/]+/efeito-imagem$", path) and int(self.headers.get("Content-Length", 0)) > IMAGEM_EFEITO_MAX_MB * 1024 * 1024:
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            self._json({"error": f"a imagem passa de {IMAGEM_EFEITO_MAX_MB} MB: mande uma foto, não um vídeo"}, 400)
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))

        # "Ver meus arquivos" (Amanda, 2026-12-12): o arquivo escolhido da pasta da marca entra no vídeo pelo MESMO caminho
        # do "+ Mandar foto ou vídeo seu" (aba Mídias e Ajuste fino): o servidor lê ele da pasta no lugar do que viria da
        # página. Sem isso, todo arquivo que ela manda pelo "+" vai também pra pasta da marca (motor/meus_arquivos.py).
        DA_PASTA = DA_PASTA_ARQ = None
        m_up = re.match(r"/api/projeto/([^/]+)/(?:(?:midias/[^/]+|ajuste)/arquivo|efeito-imagem)$", path)
        if m_up and self.headers.get("X-Meu-Arquivo"):
            try:
                import meus_arquivos
                _pd = os.path.join(RAIZ, "projetos", m_up.group(1))
                if not os.path.isdir(_pd) or not self._seguro(_pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                _f = meus_arquivos.caminho(meus_arquivos.marca_do_projeto(_pd), urllib.parse.unquote(self.headers["X-Meu-Arquivo"]))
                if path.endswith("/efeito-imagem"):     # a foto do efeito é reduzida a partir dos bytes (é pequena)
                    with open(_f, "rb") as fh:
                        body = fh.read()
                DA_PASTA, DA_PASTA_ARQ = os.path.basename(_f), _f
            except Exception as e:
                self._json({"error": str(e)}, 400)
                return

        def _gravar_envio(dest):      # o arquivo que chegou, no vídeo; o da pasta vai ligado, sem ocupar o dobro do disco
            if DA_PASTA_ARQ:
                import meus_arquivos
                meus_arquivos.ligar(DA_PASTA_ARQ, dest)
            else:
                with open(dest, "wb") as fh:
                    fh.write(body)

        def _na_pasta_da_marca(pd, arquivo, nome, dados=None):     # por trás: a resposta não espera a cópia nem a miniatura
            import meus_arquivos
            if DA_PASTA:
                threading.Thread(target=meus_arquivos.usou, args=(pd, DA_PASTA), daemon=True).start()
            elif dados is not None:
                threading.Thread(target=meus_arquivos.guardar_dados, args=(pd, dados, nome), daemon=True).start()
            else:
                threading.Thread(target=meus_arquivos.guardar, args=(pd, arquivo, nome), daemon=True).start()

        m = re.match(r"/api/projeto/([^/]+)/meus-arquivos/tirar$", path)
        if m:   # "Tirar da minha pasta" (clique dela, confirmado na página): sai da pasta da marca; nos vídeos em que ela
            # usou, continua (cada vídeo tem a sua cópia em insercoes/)
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                import meus_arquivos
                meus_arquivos.tirar(meus_arquivos.marca_do_projeto(pd), str(json.loads(body or b"{}").get("arquivo") or ""))
                self._json({"ok": True})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/musica$", path)
        if m:   # "+ Enviar música" da aba Escolhas: guarda na biblioteca e devolve o nome (a página marca como escolhida)
            try:
                nome = os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "musica.mp3")))
                base_, ext = os.path.splitext(nome)
                if ext.lower() not in MUSICA_EXT or not body:
                    raise ValueError("mande a música em mp3, m4a, aac, wav ou flac")
                pasta = os.path.join(RAIZ, "_audio", "musicas")
                os.makedirs(pasta, exist_ok=True)
                seguro = re.sub(r"[^\w.-]+", "-", base_, flags=re.UNICODE).strip("-") or "musica"
                arq, n = f"{seguro}{ext.lower()}", 2
                while os.path.exists(os.path.join(pasta, arq)):
                    if os.path.getsize(os.path.join(pasta, arq)) == len(body):
                        break          # a mesma música enviada de novo: usa a que já está lá
                    arq, n = f"{seguro}-{n}{ext.lower()}", n + 1
                destino = os.path.join(pasta, arq)
                if not os.path.exists(destino):
                    with open(destino + ".parte", "wb") as fh:
                        fh.write(body)
                    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", destino + ".parte"], capture_output=True, text=True)
                    try:
                        dur = float(pr.stdout.strip() or 0)
                    except ValueError:
                        dur = 0
                    if pr.returncode or dur <= 0:
                        os.remove(destino + ".parte")
                        raise ValueError("esse arquivo não parece uma música")
                    os.replace(destino + ".parte", destino)
                self._json({"ok": True, "arquivo": arq, "musicas": musicas_biblioteca()})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/marca/([^/]+)/cor-tirar$", path)
        if m:   # a lixeira de uma cor da marca na aba Escolhas (Amanda, 2026-12-06: a marca só muda pela mão dela; JSON {"hex"})
            mslug = urllib.parse.unquote(m.group(1))
            fj = os.path.join(RAIZ, "marcas", mslug, "marca.json")
            mj = marca_ler(mslug)
            if mj is None or not self._seguro(fj, os.path.join(RAIZ, "marcas")):
                self._json({"error": "marca não encontrada"}, 404)
                return
            try:
                hx = str(json.loads(body or b"{}").get("hex", "")).strip().lower()
                antes = mj.get("cores", [])
                mj["cores"] = [c for c in antes if c.get("hex", "").lower() != hx]
                if len(mj["cores"]) == len(antes):
                    raise ValueError("essa cor não está na sua marca")
                with open(fj, "w", encoding="utf-8") as fh:
                    json.dump(mj, fh, ensure_ascii=False, indent=2)
                self._json({"ok": True, "paleta": marca_paleta(mslug)})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/marca/([^/]+)/(cor|fonte|grossura)$", path)
        if m:   # paleta da marca: "+ nova cor" (JSON {"hex", "nome"}) ou fonte .otf/.ttf enviada (corpo = o arquivo)
            mslug = urllib.parse.unquote(m.group(1))
            fj = os.path.join(RAIZ, "marcas", mslug, "marca.json")
            mj = marca_ler(mslug)
            if mj is None or not self._seguro(fj, os.path.join(RAIZ, "marcas")):
                self._json({"error": "marca não encontrada"}, 404)
                return
            try:
                if m.group(2) == "cor":
                    c = json.loads(body)
                    hx = str(c.get("hex", "")).strip()
                    if not re.fullmatch(r"#[0-9a-fA-F]{6}", hx):
                        raise ValueError("cor inválida")
                    cs = mj.setdefault("cores", [])
                    if hx.lower() not in {x["hex"].lower() for x in cs + CORES_INICIAIS}:
                        cs.append({"nome": (c.get("nome") or hx.upper())[:30], "hex": hx.upper()})
                    novo = {"hex": hx.upper()}
                else:
                    # FONTE E PACOTE DA FONTE (Amanda, 2026-11-16: "as grossuras vão no pacote da fonte"): um .otf/.ttf ou o
                    # .zip do pacote inteiro (Thin, Regular, Bold, Italic...). Cada família vira UMA fonte da lista; os outros
                    # arquivos dela são as grossuras do cartão "Grossura da fonte" (config.familia_fonte).
                    # "grossura" = só arquivos da família pedida (X-Familia), sem fonte nova na lista.
                    nome = os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "fonte.otf")))
                    fam_q = urllib.parse.unquote(self.headers.get("X-Familia", "")).strip() if m.group(2) == "grossura" else ""
                    novos = guardar_fontes(mslug, nome, body)
                    from config import nome_familia, faixa_fonte
                    fora = [f for f in novos if fam_q and nome_familia(f) != fam_q.lower()]
                    for f in fora:
                        os.remove(f)
                    novos = [f for f in novos if f not in fora]
                    if not novos:
                        raise ValueError(f"esse arquivo é de outra fonte ({nome_familia_bonito(fora[0])}), não da {fam_q}" if fora
                                         else "não achei nenhuma fonte (.otf ou .ttf) nesse arquivo")
                    mbase = os.path.join(RAIZ, "marcas", mslug)
                    fs = mj.setdefault("fontes", [])
                    rel = lambda f: os.path.relpath(f, mbase).replace(os.sep, "/")
                    arquivo = None
                    if m.group(2) == "fonte":
                        fams = {}
                        for f in novos:
                            fams.setdefault(nome_familia(f), []).append(f)
                        for fam, arqs in fams.items():
                            ja = next((x for x in fs if os.path.isfile(os.path.join(mbase, x.get("arquivo", "-")))
                                       and nome_familia(os.path.join(mbase, x["arquivo"])) == fam), None)
                            if ja:
                                arquivo = ja["arquivo"]
                                continue
                            # a da lista = a normal (sem itálico) mais perto do 400; as outras viram as grossuras dela
                            esc_ = min(arqs, key=lambda f: (faixa_fonte(f)["italico"], abs(faixa_fonte(f)["padrao"] - 400)))
                            fs.append({"nome": (nome_familia_bonito(esc_) or os.path.splitext(nome)[0])[:40], "arquivo": rel(esc_)})
                            arquivo = rel(esc_)
                    novo = {"arquivo": arquivo, "grossuras": len(novos),
                            "nomes": sorted({PESO_NOMES_S.get(faixa_fonte(f)["padrao"], str(faixa_fonte(f)["padrao"]))
                                             + (" itálico" if faixa_fonte(f)["italico"] else "") for f in novos})}
                with open(fj, "w", encoding="utf-8") as fh:
                    json.dump(mj, fh, ensure_ascii=False, indent=2)
                self._json({"ok": True, "paleta": marca_paleta(mslug), **novo})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/estilos$", path)
        if m:   # ESTILOS SALVOS (Amanda, 2026-11-18; motor/estilos.py): {"acao": "salvar", "nome"} salva as escolhas de
            # agora do vídeo (lidas do painel.json gravado); "atualizar"/"renomear"/"apagar" com "id"
            try:
                import estilos
                c = json.loads(body or b"{}")
                slug_ = urllib.parse.unquote(m.group(1))
                pd_ = os.path.join(RAIZ, "projetos", slug_)
                if not self._seguro(pd_, os.path.join(RAIZ, "projetos")) or not os.path.isfile(os.path.join(pd_, "projeto.json")):
                    raise ValueError("vídeo não encontrado")
                with open(os.path.join(pd_, "projeto.json"), encoding="utf-8") as fh:
                    marca_ = json.load(fh).get("marca") or ""
                with PAINEL_LOCK:
                    try:
                        with open(os.path.join(pd_, "painel.json"), encoding="utf-8") as fh:
                            plano_ = json.load(fh).get("plano")
                    except Exception:
                        plano_ = None
                    acao = c.get("acao")
                    if acao == "salvar":
                        r_ = estilos.salvar(marca_, c.get("nome"), plano_, slug_)
                    elif acao == "atualizar":
                        r_ = estilos.atualizar(marca_, c.get("id"), plano_)
                    elif acao == "renomear":
                        r_ = estilos.renomear(marca_, c.get("id"), c.get("nome"))
                    elif acao == "apagar":
                        r_ = estilos.apagar(marca_, c.get("id"))
                    else:
                        raise ValueError("pedido desconhecido")
                self._json({"ok": True, "estilo": r_, "estilos_salvos": estilos.listar(marca_)})
            except (ValueError, RuntimeError) as e:
                self._json({"error": str(e)}, 400)
            except Exception as e:
                self._json({"error": "não consegui guardar o estilo agora; tente de novo, e se continuar me conte no chat"}, 500)
                print("[estilos]", repr(e), flush=True)
            return

        m = re.match(r"/api/projeto/([^/]+)/abandonar$", path)
        if m:   # ABANDONAR UM VÍDEO (Amanda, 2026-11-15; motor/abandonar.py): {"ver": true} = o que sai e o que fica;
            # {"confirmar": true} = projeto e fotos pra Lixeira, o bruto marcado pra não voltar como novo
            try:
                import abandonar
                c = json.loads(body or b"{}")
                slug_ = urllib.parse.unquote(m.group(1))
                with PAINEL_LOCK:
                    self._json({"ok": True, **(abandonar.abandonar(slug_) if c.get("confirmar") else abandonar.ver(slug_))})
            except (ValueError, RuntimeError) as e:
                self._json({"error": str(e)}, 400)
            except Exception as e:
                self._json({"error": "não consegui tirar o vídeo agora; tente de novo, e se continuar me conte no chat"}, 500)
                print("[abandonar]", repr(e), flush=True)
            return

        if path == "/api/abandonados/voltar":   # "Trazer de volta" da gaveta: o bruto volta pra lista como novo
            try:
                import abandonar
                self._json({"ok": True, **abandonar.voltar(str(json.loads(body or b"{}").get("bruto") or ""))})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/midias/([^/]+)/recorte$", path)
        if m:   # ela escolheu tela verde ou topo mesclado num lugar (2026-11-18): o motor recorta UM quadro dela pra prévia
            # (~10 s, em segundo plano: motor/midias_quadros.py --so <lugar>); a página se atualiza sozinha quando fica pronto
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            lid = urllib.parse.unquote(m.group(2))
            chave = (m.group(1), lid)
            if not os.path.isfile(os.path.join(pd, "midias.json")) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                self._json({"error": "vídeo não encontrado"}, 404)
                return
            if chave not in RECORTANDO:
                RECORTANDO.add(chave)

                def _rodar(pd=pd, lid=lid, chave=chave):
                    try:
                        subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "motor", "midias_quadros.py"), pd, "--so", lid],
                                       capture_output=True, timeout=300)
                    finally:
                        RECORTANDO.discard(chave)
                threading.Thread(target=_rodar, daemon=True).start()
            self._json({"ok": True, "recortando": True})
            return

        m = re.match(r"/api/projeto/([^/]+)/midias/([^/]+)/arquivo$", path)
        if m:   # "+" da aba Mídias (Amanda, 2026-11-11): ela manda a foto/vídeo dela pra um lugar; o arquivo vai pra
            # insercoes/<nome do bruto>/ e vira uma opção daquele lugar, já escolhida (o Claude usa direto, sem ela mandar no chat)
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            fp, lid = os.path.join(pd, "midias.json"), urllib.parse.unquote(m.group(2))
            try:
                if not os.path.isfile(fp) or not self._seguro(fp, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                nome = os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "arquivo")))
                base_, ext = os.path.splitext(nome)
                ext = ext.lower()
                IMG, VID = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic"), (".mp4", ".mov", ".m4v", ".webm")
                if ext not in IMG + VID or not (body or DA_PASTA_ARQ):
                    raise ValueError("mande uma foto (jpg, png, webp, heic) ou um vídeo (mp4, mov)")
                with open(fp, encoding="utf-8") as fh:
                    D = json.load(fh)
                L = next((x for x in D.get("lugares", []) if x.get("id") == lid), None)
                if L is None:
                    raise ValueError("lugar não encontrado")
                pj = json.load(open(os.path.join(pd, "projeto.json"), encoding="utf-8")) if os.path.isfile(os.path.join(pd, "projeto.json")) else {}
                pasta = D.get("pasta_insercoes") or os.path.splitext(os.path.basename(pj.get("bruto") or m.group(1)))[0]
                pasta = pasta.replace("\\", "/").split("insercoes/", 1)[-1].strip("/")   # aceita "C0290" ou "insercoes/C0290"
                dest_dir = os.path.join(RAIZ, "insercoes", pasta)
                os.makedirs(dest_dir, exist_ok=True)
                seguro = re.sub(r"[^A-Za-z0-9._-]+", "-", base_).strip("-")[:60] or "arquivo"
                arq, k = f"{seguro}{ext}", 1
                while os.path.exists(os.path.join(dest_dir, arq)):
                    k += 1
                    arq = f"{seguro}-{k}{ext}"
                _gravar_envio(os.path.join(dest_dir, arq))
                _na_pasta_da_marca(pd, os.path.join(dest_dir, arq), nome)
                rel = os.path.relpath(os.path.join(dest_dir, arq), RAIZ).replace(os.sep, "/")    # com "/" em todo computador (o player e a rota /insercoes/)
                armazem.enviar_fundo(f"insercoes/{pasta}/{arq}")      # modo Drive: sobe pro Drive sem travar a página
                j = len(L.get("opcoes", []))
                import hashlib   # nome pelo arquivo dela, nunca pelo número da opção (a lista muda; 2026-11-21)
                th = os.path.join(pd, "cache", "midias", f"{lid}_seu_{hashlib.md5(rel.encode()).hexdigest()[:10]}.jpg")
                os.makedirs(os.path.dirname(th), exist_ok=True)
                origem = os.path.join(RAIZ, rel)
                if ext == ".heic" and shutil.which("sips"):
                    subprocess.run(["sips", "-s", "format", "jpeg", origem, "--out", th], capture_output=True)
                    origem = th
                vertical = None
                if ext in VID:
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", origem, "-frames:v", "1",
                                    "-vf", "scale='min(600,iw)':-2", th], capture_output=True)
                    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                        "-of", "csv=p=0", origem], capture_output=True, text=True).stdout.strip().split(",")
                    if len(r) == 2 and r[0].isdigit():
                        vertical = int(r[1]) > int(r[0])
                else:
                    from PIL import Image
                    im = Image.open(origem).convert("RGB")
                    vertical = im.height > im.width
                    im.thumbnail((600, 600))
                    im.save(th, quality=88)
                o = {"tipo": "video" if ext in VID else "imagem", "titulo": base_[:80] or "Seu arquivo", "fonte": "Seu arquivo",
                     "seu": True, "local": rel, "link": rel, "thumb": os.path.relpath(th, pd), "thumb_de": rel, "vertical": vertical}
                if ext not in VID:
                    o["link_imagem"] = rel
                L.setdefault("opcoes", []).append(o)
                L["escolha"] = j            # mandou pra este lugar = é a escolha dela
                D["enviado"] = None
                import midias_arquivo
                with PAINEL_LOCK:   # relê o de agora (ela pode ter clicado enquanto a miniatura era feita) e põe só a opção nova
                    D2 = midias_arquivo.ler(fp)
                    L2 = next((x for x in D2.get("lugares", []) if x.get("id") == lid), None)
                    if L2 is not None:
                        j = len(L2.get("opcoes", []))
                        L2.setdefault("opcoes", []).append(o)
                        L2["escolha"] = j
                        D2["enviado"] = None
                        _jn = __import__("config").jeito_imagem_nova(__import__("config").Projeto(pd).S)            # o jeito do estilo (2026-12-05)
                        if midias_arquivo.sem_midia(L2) and midias_arquivo.jeito_com_midia(L2, _jn):   # "Só você falando" ganhou
                            L2["jeito_auto"] = L2.get("estilo_escolhido") or ""                         # mídia (2026-11-23);
                            L2["estilo_escolhido"] = midias_arquivo.jeito_com_midia(L2, _jn)          # desmarcar volta (jeito_auto)
                        D = D2
                    midias_arquivo.gravar(fp, D)
                self._json({"ok": True, "opcao": j, "arquivo": rel})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # PEDIDOS (Amanda, 2026-11-22: "o chat aqui no claude app ... ser o principal"): avançar, enviar e refazer viram um
        # pedido que ela confirma no chat do Claude (motor/pedidos.py); a página congela a aba e mostra o botão de cancelar
        m = re.match(r"/api/projeto/([^/]+)/pedido$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import pedidos
                q = json.loads(body or b"{}")
                with PAINEL_LOCK:
                    if q.get("acao") == "cancelar":
                        p = pedidos.cancelar(pd, str(q.get("id") or ""))
                    else:
                        extra = {k: q[k] for k in ("comentarios",) if isinstance(q.get(k), int)}
                        p = pedidos.criar(pd, str(q.get("tipo") or ""), extra)
                self._json({"ok": True, "pedido": p})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # "Quero mexer em …" numa aba de antes (Amanda, 2026-11-23): com o preview já feito, o vídeo de agora vira versão
        # antes de qualquer mudança (motor/ajuste.py versao_antes_de_mexer); sem preview, nada a guardar
        m = re.match(r"/api/projeto/([^/]+)/mexer$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import ajuste
                with PAINEL_LOCK:
                    _q = json.loads(body or b"{}")
                    n = ajuste.versao_antes_de_mexer(pd, str(_q.get("aba") or ""), str(_q.get("etapa") or "") or None)
                # o Preview mudou coisas depois dos quadros (painel.json -> storyboard_desatualizado): refaz os quadros com
                # o vídeo de agora ANTES de ela mexer, depois da cópia do "Desistir" e da versão (Amanda, 2026-12-08)
                try:
                    _pnd = json.load(open(os.path.join(pd, "painel.json"), encoding="utf-8"))
                except (OSError, ValueError):
                    _pnd = {}
                refaz = _q.get("aba") == "storyboard" and bool(_pnd.get("storyboard_desatualizado"))
                if refaz and pd not in REFAZENDO_SB:
                    REFAZENDO_SB.add(pd)
                    def _refaz_sb(pd=pd):
                        import painel as _pn
                        from config import Projeto as _Pj
                        try:
                            _pn.trabalhando(pd, "storyboard", "refazendo os quadros com o vídeo de agora", "uns 30 s",
                                           passos=["Refazendo os quadros com o vídeo de agora"])
                            ajuste.storyboard_em_dia(_Pj(pd), forcar=True)
                        finally:
                            _pn.trabalhando(pd, "storyboard", "")
                            REFAZENDO_SB.discard(pd)
                    threading.Thread(target=_refaz_sb, daemon=True).start()
                self._json({"ok": True, "versao": n, "refazendo": refaz})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/efeito-atras$", path)
        if m:   # a prévia de um efeito de camada pronta (atrás dela ou no fundo): o mesmo arquivo do vídeo, feito em segundo plano (Amanda, 2026-12-03)
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                q = json.loads(body or b"{}")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import efeitos_visuais as _EVs
                from config import Projeto
                with open(os.path.join(pd, "storyboard", "momentos.json"), encoding="utf-8") as fh:
                    mq = next((x for x in json.load(fh).get("momentos", []) if str(x.get("n")) == str(q.get("n"))), None)
                if not mq or q.get("id") not in _EVs.catalogo():
                    raise ValueError("quadro ou efeito não encontrado")
                js_ = os.path.join(_EVs.PASTA, _EVs.catalogo()[q["id"]]["js"])      # efeito mudou: faz de novo
                chave = json.dumps([m.group(1), mq["de"], mq["ate"], q["id"], q.get("params") or {}, hora_do_arquivo(js_),
                                    hora_do_arquivo(_EVs.__file__)], sort_keys=True, ensure_ascii=False)
                with _jobs_lock:
                    st = ATRAS_PREVIA.get(chave)
                    if st is None:          # primeira vez (ou depois de um erro): faz em segundo plano
                        P_ = Projeto(pd)
                        base = _EVs.base_da_montagem(P_)
                        ja = base and os.path.exists(_EVs.caminho_recorte(P_, base, float(mq["de"]), float(mq["ate"])))
                        # quanto leva: ~45 s o desenho; na 1ª vez do quadro, mais o recorte (~1 min a cada 3 s)
                        ATRAS_PREVIA[chave] = st = {"fazendo": True, "segundos": round(45 + (0 if ja else 45 + (mq["ate"] - mq["de"]) * 26))}
                        def _faz(P_=P_, chave=chave, mq=mq, q=q):
                            try:
                                nome = _EVs.pronto_pra_previa(P_, q["id"], q.get("params") or {}, float(mq["de"]), float(mq["ate"]))
                                r = {"url": f"/composicao/{m.group(1)}/assets/efeitos/{nome}"}
                            except Exception as e:     # noqa: BLE001  (a página diz que avisou o Claude e oferece tentar de novo)
                                r = {"error": str(e)[-200:], "claude": True}
                                try:     # o erro vai pro Claude, nunca pra ela (2026-12-11): ele lê no `pedidos.py ver`
                                    import pedidos as _pdc
                                    _nome = _EVs.catalogo()[q["id"]].get("nome", q["id"])
                                    _pdc.erro_pro_claude(P_.dir, f"a prévia do efeito {_nome} no quadro {mq['n']} ({mq['de']:.1f} s)",
                                                         _EVs._motivo_curto(e))
                                except Exception:      # noqa: BLE001  (guardar o erro nunca derruba a página)
                                    pass
                            with _jobs_lock:
                                ATRAS_PREVIA[chave] = r
                        threading.Thread(target=_faz, daemon=True).start()
                    elif st.get("error"):   # o erro é dito uma vez; o próximo pedido tenta de novo
                        del ATRAS_PREVIA[chave]
                self._json(st)
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return
        m = re.match(r"/api/projeto/([^/]+)/efeito-imagem$", path)
        if m:   # campo "imagem" de um efeito (Amanda, 2026-12-06): o corpo é a imagem; o motor reduz, comprime e devolve o nome
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import efeitos_visuais as _EVs
                from config import Projeto
                e = _EVs.catalogo().get(self.headers.get("X-Efeito", ""))
                c = next((x for x in (e or {}).get("campos") or [] if x["tipo"] == "imagem" and x["chave"] == self.headers.get("X-Campo")), None)
                if not c:
                    raise ValueError("esse efeito não tem campo de imagem")
                if not body:
                    raise ValueError("a imagem chegou vazia: tente de novo")
                nome = _EVs.guardar_imagem(Projeto(pd), body, c.get("lado"))
                # a foto original também fica na pasta da marca (a foto de perfil dos efeitos; 2026-12-12)
                _na_pasta_da_marca(pd, None, os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "") or "imagem.jpg")), body)
                self._json({"ok": True, "arquivo": nome, "kb": round(os.path.getsize(os.path.join(pd, _EVs.IMAGENS, nome)) / 1024)})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return
        m = re.match(r"/api/projeto/([^/]+)/efeito-campos$", path)
        if m:   # os campos do efeito de um quadro conferidos pelo motor (a mesma conta do vídeo): a página guarda e a prévia usa
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                q = json.loads(body or b"{}")
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import efeitos_visuais as _EVs
                from config import Projeto
                with open(os.path.join(pd, "storyboard", "momentos.json"), encoding="utf-8") as fh:
                    mq = next((x for x in json.load(fh).get("momentos", []) if str(x.get("n")) == str(q.get("n"))), None)
                if not mq or q.get("id") not in _EVs.catalogo():
                    raise ValueError("quadro ou efeito não encontrado")
                self._json({"params": _EVs.limpar_params(q["id"], q.get("params"), mq.get("fala", ""), Projeto(pd))})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return
        m = re.match(r"/api/projeto/([^/]+)/painel$", path)
        if m:   # comentários/aprovação da página do vídeo: mescla só as chaves enviadas (plano, storyboard, preview)
            fp = os.path.join(RAIZ, "projetos", m.group(1), "painel.json")
            try:
              import json_seguro
              juntou = False
              with PAINEL_LOCK, json_seguro.trava(fp):
                novo = json.loads(body)
                d = json_seguro.ler(fp)
                base = novo.get("_base") or {}
                for k in ("plano", "storyboard", "preview", "entrega"):
                    if k in novo:
                        _antes = (d.get(k) or {}).get("aprovado")
                        if k in base and isinstance(novo[k], dict):
                            # vale o que a página mudou desde a última vez que gravou; o que o Claude pôs enquanto isso fica
                            # (2026-11-21: o título sugerido e os estilos novos sumiam com um clique numa cor)
                            d[k] = json_seguro.juntar3(base[k], novo[k], d.get(k) or {})
                            juntou = juntou or d[k] != novo[k]
                        else:
                            d[k] = novo[k]
                        if isinstance(d.get(k), dict):
                            __import__("pedidos").lembrar_aprovacao(d[k], _antes)
                json_seguro.gravar(fp, d)
              self._json({"ok": True, "juntou": juntou})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # Ajuste fino: "+ Mandar foto ou vídeo seu" em qualquer momento (Amanda, 2026-11-12: na tela preta não dava pra pôr mídia).
        # O arquivo vai pra insercoes/<nome do bruto>/ (como na aba Mídias) e pra composicao/assets/img/; a página põe no rascunho.
        m = re.match(r"/api/projeto/([^/]+)/ajuste/arquivo$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                if not os.path.isdir(pd) or not self._seguro(pd, os.path.join(RAIZ, "projetos")):
                    raise ValueError("vídeo não encontrado")
                nome = os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "arquivo")))
                base_, ext = os.path.splitext(nome)
                ext = ext.lower()
                IMG, VID = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic"), (".mp4", ".mov", ".m4v", ".webm")
                if ext not in IMG + VID or not (body or DA_PASTA_ARQ):
                    raise ValueError("mande uma foto (jpg, png, webp, heic) ou um vídeo (mp4, mov)")
                pj = json.load(open(os.path.join(pd, "projeto.json"), encoding="utf-8"))
                pasta = os.path.splitext(os.path.basename(pj.get("bruto") or m.group(1)))[0]
                dest_dir = os.path.join(RAIZ, "insercoes", pasta)
                os.makedirs(dest_dir, exist_ok=True)
                seguro = re.sub(r"[^A-Za-z0-9._-]+", "-", base_).strip("-")[:60] or "arquivo"
                arq, k = f"{seguro}{ext}", 1
                while os.path.exists(os.path.join(dest_dir, arq)):
                    k += 1
                    arq = f"{seguro}-{k}{ext}"
                _gravar_envio(os.path.join(dest_dir, arq))
                armazem.enviar_fundo(f"insercoes/{pasta}/{arq}")      # modo Drive: sobe pro Drive sem travar a página
                origem = os.path.join(dest_dir, arq)
                _na_pasta_da_marca(pd, origem, nome)
                img_dir = os.path.join(pd, "composicao", "assets", "img")
                os.makedirs(img_dir, exist_ok=True)
                th = os.path.join(pd, "cache", "midias", f"ajuste_{os.path.splitext(arq)[0]}.jpg")
                os.makedirs(os.path.dirname(th), exist_ok=True)
                if ext == ".heic" and shutil.which("sips"):          # o motor não lê heic: vira jpg
                    final = os.path.splitext(arq)[0] + ".jpg"
                    subprocess.run(["sips", "-s", "format", "jpeg", origem, "--out", os.path.join(img_dir, final)], capture_output=True)
                else:
                    final = arq
                    shutil.copy2(origem, os.path.join(img_dir, final))
                if ext in VID:
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", origem, "-frames:v", "1",
                                    "-vf", "scale='min(600,iw)':-2", th], capture_output=True)
                else:
                    from PIL import Image
                    im = Image.open(os.path.join(img_dir, final)).convert("RGB")
                    im.thumbnail((600, 600))
                    im.save(th, quality=88)
                self._json({"ok": True, "arquivo": "img/" + final, "thumb": os.path.relpath(th, pd), "video": ext in VID})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # TEXTO NA HORA no Ajuste fino (Amanda, 2026-11-18): refaz só a camada de texto numa cópia do projeto (motor/ajuste.py
        # previa_texto), ~3 s; a página troca o vídeo pela composição da cópia (/previa-texto/<slug>/index.html). Um por
        # vez por vídeo; nunca durante o Salvar e refazer.
        m = re.match(r"/api/projeto/([^/]+)/ajuste/previa-texto$", path)
        if m:      # o servidor atende uma página por vez: o trabalho roda à parte e a página pergunta quando ficou pronto
            slug = m.group(1)
            pd = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(pd):
                self._json({"error": "vídeo não encontrado"}, 404); return
            st = PREVIA_TEXTO.setdefault(slug, {"rodando": False, "de_novo": False, "chave": None, "erro": None})
            st["som"] = "som=1" in (urllib.parse.urlparse(self.path).query or "")     # o "Ouvir agora": o som entra na cópia
            if st["rodando"]:
                st["de_novo"] = True
            else:
                st["rodando"] = True
                threading.Thread(target=_previa_texto_rodar, args=(slug, pd), daemon=True).start()
            self._json({"ok": True})
            return

        # aba Preview · Ajuste fino: rascunho (nada é processado), "Salvar e refazer" e "voltar pra versão N". Os dois últimos
        # viram um PEDIDO que ela confirma no chat (Amanda, 2026-11-22: "quem manda o computador fazer é o claude"); o Claude
        # roda motor/ajuste.py executar, que faz o mesmo de antes e, se ela descartar, para na hora e põe a cópia de antes no lugar
        m = re.match(r"/api/projeto/([^/]+)/ajuste/(rascunho|refazer|voltar)$", path)
        if m:
            slug, acao = m.group(1), m.group(2)
            pd = os.path.join(RAIZ, "projetos", slug)
            fp = os.path.join(pd, "painel.json")
            PAINEL_LOCK.acquire()
            import json_seguro   # trava entre programas: um script do Claude gravando o painel.json espera a vez (2026-11-21)
            _tr = json_seguro.trava(fp); _tr.__enter__()
            try:
                q = json.loads(body or b"{}")
                with open(fp, encoding="utf-8") as fh:
                    d = json.load(fh)
                a = d.setdefault("ajuste", {})
                import pedidos
                if acao != "rascunho" and (a.get("estado") == "refazendo" or any(p["tipo"] in ("refazer", "voltar") for p in pedidos.abertos(pd, d))):
                    self._json({"error": "já estou refazendo — espere terminar"}, 409)
                    return
                import trava as _tv
                if acao != "rascunho" and (slug in CAPCUT_RODANDO or _tv.quem(pd) == "capcut"):
                    self._json({"error": "espere o projeto do CapCut ficar pronto: ele está lendo o vídeo agora. Suas mudanças ficam guardadas"}, 409)
                    return
                if acao == "rascunho":
                    # página atrasada (Amanda, 2026-11-26: "algumas coisas mudaram sem eu pedir"): a lista veio de uma
                    # página que ainda não viu a última versão; o que já entrou no vídeo nela não volta (ajuste.py →
                    # ultimas_aplicadas) e a página recarrega a linha do tempo
                    # e o que entrou na última versão nunca volta pra "Falta salvar" (ajuste.rascunho_da_pagina)
                    import ajuste as _aj
                    r, velha = _aj.rascunho_da_pagina(a, q.get("rascunho") or [], q.get("base"))
                    a["rascunho"] = r
                    json_seguro.gravar(fp, d)
                    self._json({"ok": True, "velha": velha})
                    return
                # um botão só (Amanda, 2026-12-01: "tudo o que mudar na página entra para o salvar e refazer"): as mudanças
                # da linha do tempo E os comentários pro Claude; só comentários também vale
                _com = len([n for n in (d.get("preview") or {}).get("notas") or [] if not n.get("feito")])
                if acao == "refazer" and not a.get("rascunho") and not _com:
                    self._json({"error": "nenhuma mudança pra pôr no vídeo"}, 400)
                    return
                import ajuste as _aj
                a["previsto"] = _aj.previsao(a.get("rascunho"), voltar=acao == "voltar")
                json_seguro.gravar(fp, d)
            except Exception as e:
                self._json({"error": str(e)}, 400)
                return
            finally:
                _tr.__exit__(None, None, None)
                PAINEL_LOCK.release()
            try:               # o pedido grava o painel.json sob a mesma trava (por isso depois de soltar a de cima)
                import pedidos
                with PAINEL_LOCK:
                    p = pedidos.criar(pd, acao, {"n": int(q["n"])} if acao == "voltar" else ({"comentarios": _com} if acao == "refazer" and _com else None))
                self._json({"ok": True, "pedido": p})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # aba Preview: "Baixar pro CapCut" (Amanda, 2026-11-12) -> motor/capcut.py em segundo plano; o estado fica em
        # painel.json -> "capcut" {estado: gerando|pronto|erro, arquivo, quando, erro} e a página baixa o .zip quando fica pronto
        m = re.match(r"/api/projeto/([^/]+)/capcut(/pasta)?$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            if m.group(2):      # abre a pasta de projetos do CapCut no Finder/Explorer dela
                try:
                    sys.path.insert(0, os.path.join(RAIZ, "motor"))
                    import capcut as _cc
                    pasta = _cc.pasta_capcut()
                    os.makedirs(pasta, exist_ok=True)
                    abrir = ["open", pasta] if sys.platform == "darwin" else (["explorer", pasta] if os.name == "nt" else ["xdg-open", pasta])
                    subprocess.Popen(abrir, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self._json({"ok": True})
                except Exception as e:
                    self._json({"error": str(e)}, 400)
                return
            fp = os.path.join(pd, "painel.json")

            def marcar(**k):
              import json_seguro
              with PAINEL_LOCK, json_seguro.editar(fp) as d:   # sob a trava entre programas (2026-11-21)
                d["capcut"] = dict(d.get("capcut") or {}, **k)
            try:
                slug_ = m.group(1)
                if slug_ in CAPCUT_RODANDO:   # só conta como "preparando" o que está rodando de verdade neste servidor
                    self._json({"error": "já estou preparando o projeto do CapCut"}, 409)
                    return
                sys.path.insert(0, os.path.join(RAIZ, "motor"))
                import capcut as _ccm, trava as _tv
                _nao = _ccm.serve(_ccm.Projeto(pd))
                if _nao:
                    self._json({"error": _nao}, 409)
                    return
                with open(fp, encoding="utf-8") as fh:
                    _aj = (json.load(fh).get("ajuste") or {})
                if _tv.quem(pd) == "ajuste" or _aj.get("estado") == "refazendo":
                    self._json({"error": "espere o Salvar e refazer terminar: o projeto do CapCut sai do vídeo já refeito"}, 409)
                    return
                CAPCUT_RODANDO.add(slug_)
                marcar(estado="gerando", desde=time.time(), erro=None, avisos=[], previsto=_ccm.previsao(pd))

                def rodar():
                    try:
                        r = subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "motor", "capcut.py"), pd],
                                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
                        res = None
                        try:
                            res = json.loads((r.stdout or "").strip().splitlines()[-1])
                        except Exception:
                            pass
                        if r.returncode == 0 and res and os.path.exists(res.get("zip", "")):
                            marcar(estado="pronto", arquivo=os.path.relpath(res["zip"], pd).replace(os.sep, "/"),
                                   quando=time.strftime("%d/%m %H:%M"), avisos=res.get("avisos") or [],
                                   assinatura=_ccm.assinatura(pd), erro=None)
                        else:
                            err = (r.stderr or r.stdout or "").strip().splitlines()
                            marcar(estado="erro", erro=(err[-1] if err else "erro desconhecido")[-300:])
                    finally:
                        CAPCUT_RODANDO.discard(slug_)
                threading.Thread(target=rodar, daemon=True).start()
                self._json({"ok": True})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # aba Escolhas: "Abrir a pasta" -> cria insercoes/<nome do bruto>/ (se faltar) e abre no Finder/Explorer dela
        m = re.match(r"/api/projeto/([^/]+)/pasta$", path)
        if m:
            try:
                pfj = os.path.join(RAIZ, "projetos", m.group(1), "projeto.json")
                with open(pfj, encoding="utf-8") as fh:
                    pj = json.load(fh)
                rel = "insercoes/" + os.path.splitext(pj.get("bruto") or m.group(1))[0]
                if armazem.modo() == "drive":     # a pasta de verdade fica no Drive: abre ela no navegador
                    u = armazem.abrir(rel)
                    self._json({"ok": bool(u), "drive": True, "url": u})
                    return
                pasta = os.path.join(RAIZ, *rel.split("/"))
                os.makedirs(pasta, exist_ok=True)
                abrir = ["open", pasta] if sys.platform == "darwin" else (["explorer", pasta] if os.name == "nt" else ["xdg-open", pasta])
                subprocess.Popen(abrir, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self._json({"ok": True})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        # capa: ela escolhe o quadro e a cor da caixa na aba Entrega -> refaz a capa na hora (motor/post.py)
        m = re.match(r"/api/projeto/([^/]+)/capa$", path)
        if m:
            pd = os.path.join(RAIZ, "projetos", m.group(1))
            try:
                q = json.loads(body)
                cmd = [sys.executable, "-I", os.path.join(RAIZ, "motor", "post.py"), pd, "capa"]
                if q.get("n"):
                    cmd.append(str(int(q["n"])))
                if q.get("cor"):
                    cmd += ["--cor", str(q["cor"])]
                r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
                if r.returncode:
                    self._json({"error": (r.stderr or r.stdout)[-400:]}, 400)
                    return
                aviso = [l.replace("⚠️", "").strip() for l in r.stdout.splitlines() if "⚠️" in l]
                self._json({"ok": True, "aviso": aviso})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/(edicao|projeto|midias)$", path)
        if m:
            slug, tipo = m.group(1), m.group(2)
            fp = os.path.join(RAIZ, "projetos", slug, f"{tipo}.json")
            if not os.path.isfile(fp):
                self._json({"error": f"{tipo}.json não encontrado"}, 404)
                return
            try:
                import json_seguro
                data = json.loads(body)
                juntou = False
                with PAINEL_LOCK, json_seguro.trava(fp):
                    if isinstance(data, dict) and "doc" in data and "base" in data:
                        # a página manda o que ela tem E o que tinha quando leu (2026-11-21, revisão das perdas): vale o que
                        # ela mudou; o que o Claude ou outro programa gravou enquanto isso fica (json_seguro.juntar3)
                        atual = json_seguro.ler(fp)
                        doc = json_seguro.juntar3(data["base"], data["doc"], atual)
                        juntou = doc != data["doc"]
                    else:
                        doc = data
                        if tipo == "midias":   # página antiga (sem a base): ao menos o que é do Claude fica
                            import midias_arquivo
                            doc = midias_arquivo.juntar_claude(data, json_seguro.ler(fp))
                    json_seguro.gravar(fp, doc)
                self._json({"ok": True, "juntou": juntou, "doc": doc if juntou else None})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/compor/([^/]+)$", path)
        if m:
            slug = m.group(1)
            proj_dir = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(proj_dir):
                self._json({"error": "Projeto não encontrado"}, 404)
                return
            with _jobs_lock:
                running = any(
                    v.get("status") == "running"
                    for k, v in _jobs.items()
                    if k.startswith(f"compor-{slug}-"))
            if running:
                self._json({"error": "Já existe um job em andamento"}, 409)
                return
            job_id = f"compor-{slug}-{int(time.time())}"
            with _jobs_lock:
                _jobs[job_id] = {"status": "running"}
            t = threading.Thread(target=_run_compor, args=(slug, job_id), daemon=True)
            t.start()
            self._json({"ok": True, "job_id": job_id})
            return

        m = re.match(r"/api/gerar/([^/]+)$", path)
        if m:
            slug = m.group(1)
            proj_dir = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(proj_dir):
                self._json({"error": "Projeto não encontrado"}, 404)
                return
            gerar = os.path.join(RAIZ, "motor", "gerar.py")
            try:
                r = subprocess.run(
                    [sys.executable, gerar, proj_dir],
                    capture_output=True, text=True, timeout=30,
                    cwd=RAIZ)
                if r.returncode == 0:
                    self._json({"ok": True, "msg": r.stdout.strip()})
                else:
                    self._json({"ok": False, "error": r.stderr.strip()}, 500)
            except subprocess.TimeoutExpired:
                self._json({"ok": False, "error": "Timeout (>30s)"}, 500)
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 500)
            return

        self.send_error(404)


SERVIDOR = [None]     # o servidor HTTP, pro vigia soltar a porta antes de reiniciar


def vigiar_codigo(intervalo=3):
    """o servidor se reinicia sozinho quando o código dele muda (2026-11-19: o servidor velho continuou rodando depois de
    uma mudança e a página da Amanda mostrou o subtítulo enorme de antes; numa atualização da cliente seria igual).
    Confere o servidor.py e os arquivos do motor que ele carregou; só reinicia com o código novo sem erro e sem nenhum
    trabalho rodando por dentro (Salvar e refazer, CapCut, prévias: as linhas de trabalho em segundo plano)."""
    import py_compile
    motor = os.path.join(RAIZ, "motor")

    def vistos():
        fs = {os.path.abspath(__file__)}
        for m in list(sys.modules.values()):
            f = getattr(m, "__file__", None) or ""
            if f.endswith(".py") and os.path.abspath(f).startswith(motor):
                fs.add(os.path.abspath(f))
        return {f: h for f, h in ((f, hora_do_arquivo(f)) for f in fs) if h is not None}
    base = vistos()
    while True:
        time.sleep(intervalo)
        try:
            agora = {f: os.path.getmtime(f) for f in base if os.path.exists(f)}
        except OSError:
            continue
        if agora == base:
            base.update({f: m for f, m in vistos().items() if f not in base})   # módulo carregado depois
            continue
        if len(agora) < len(base):
            continue    # arquivo sumiu um instante (a atualização trocando os atalhos): espera voltar (2026-11-29)
        outros = [t for t in threading.enumerate() if t is not threading.current_thread() and t is not threading.main_thread()]
        if outros:
            continue                                  # tem trabalho rodando: espera terminar
        try:
            for f in agora:
                if agora[f] != base[f]:
                    py_compile.compile(f, doraise=True)
        except Exception as e:                        # código com erro (alguém editando): fica no de antes
            print(f"  (código novo com erro, continuo no de antes: {str(e)[:120]})")
            base = agora
            continue
        print("  código novo: reiniciando o servidor")
        sys.stdout.flush()
        try:                       # solta a porta antes (no Windows o execv abre outro processo antes de fechar este)
            SERVIDOR[0].socket.close()
        except Exception:
            pass
        os.execv(sys.executable, sys.orig_argv)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        PORTA = int(sys.argv[1])
    class _Servidor(http.server.HTTPServer):
        # um pedido por vez, como sempre, mas com fila: a aba Storyboard pede centenas de miniaturas de uma vez e a fila
        # de fábrica (5) transbordava, cortando as conexões (miniaturas pretas, efeito sem prévia; 2026-12-03, conserto)
        request_queue_size = 256
    server = _Servidor(("127.0.0.1", PORTA), Handler)
    SERVIDOR[0] = server
    threading.Thread(target=vigiar_codigo, daemon=True).start()
    print(f"\n  Dashboard de edição")
    print(f"  http://localhost:{PORTA}\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Servidor parado.\n")
