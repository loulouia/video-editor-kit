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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from painel import escolhas_valendo   # perguntas da aba Escolhas que valem pro padrão marcado
import armazem                        # modo local (pastas no Mac) ou modo Drive (Drive da pessoa + cópia de trabalho no Mac)
# uma gravação do painel.json por vez (Amanda, 2026-11-15: "Aprovei o preview" e a aprovação sumiu): o botão de aprovar
# manda duas gravações juntas (a aprovação e a espera provisória); as duas liam o arquivo antigo e a última apagava a outra
PAINEL_LOCK = threading.RLock()
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8787

_jobs = {}
_ULTIMA_INS = {}     # quando as inserções de cada vídeo foram trazidas do Drive pela última vez
_jobs_lock = threading.Lock()



def gancho_de(S):
    """medidas do título do começo de um padrão pra prévia da aba Escolhas (as mesmas do vídeo): textos.gancho, ou o
    "titulo" nos padrões sem layouts (amanda, topo-livre); dentro da área segura do editor."""
    from config import tela_segura
    g = dict(((S.get("textos") or {}).get("gancho")) or {})
    t = S.get("titulo") or {}
    if not g and t:
        num = lambda v: float(str(v).replace("em", "") or 0)
        g = {"px": t.get("tamanho_px", 60), "topo": round((t.get("topo_letras") or t.get("posicao") or .3) * 100, 1),
             "entrelinha": t.get("entrelinha", 1.05), "espacamento": num(t.get("espacamento", 0))}
        if t.get("peso"):
            g["peso"] = t["peso"]
        # maiúsculas: o título do padrão pede, ou a legenda dele é em maiúsculas (amanda: PLAYBOOK "3 linhas em maiúsculas")
        if t.get("maiusculas") or (S.get("legenda") or {}).get("maiusculas", True):
            g["maiusculas"] = True
        if t.get("largura_alvo"):            # título no tamanho fixo das letras (topo-livre), até 18 letras por linha
            g["encher"] = {"alvo": t["largura_alvo"], "letras": t.get("altura_letras", .047), "topo": t.get("topo_letras", t.get("posicao", .27)),
                           "entre": t.get("entrelinha_letras", 1.28), "chars": t.get("caracteres_por_linha", 99)}
    if not g:
        return None
    tl = tela_segura(S)
    import regras
    # acima do coração do Reels o título vai até a margem simétrica da esquerda (regras.direita_texto): onde ele termina,
    # como o motor estima (gerar.py: topo + altura do título; gerar_layouts.py: até 3 linhas)
    fim = ((t.get("posicao") or .3) + t.get("altura", .15)) if not (S.get("textos") or {}).get("gancho") and t \
        else g.get("topo", 15) / 100 + 3 * g.get("px", 76) * g.get("entrelinha", 1.08) / 1920
    if g.get("encher"):        # título que enche a largura (topo-livre): nunca passa da área segura (regras.largura_titulo_centrado)
        E = g["encher"]
        E["alvo"] = regras.largura_titulo_centrado(tl, E["alvo"], E["topo"] + 3 * E["letras"] * E["entre"])
    g["esq"] = max(g.get("lados", 9), tl["seguro_esquerda"] * 100)
    g["dir"] = max(g.get("lados", 9), (1 - regras.direita_texto(tl, fim)) * 100)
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
        pd = os.path.join(pr, slug)
        pj = ler(pd, "projeto.json")
        if not pj:
            continue
        pn = ler(pd, "painel.json") or {}
        md = ler(pd, "midias.json") or {}
        sb = os.path.isfile(os.path.join(pd, "storyboard", "momentos.json"))
        pv = os.path.isfile(os.path.join(pd, "composicao", "preview.mp4"))
        pl, st, pw, en = pn.get("plano") or {}, pn.get("storyboard") or {}, pn.get("preview") or {}, pn.get("entrega") or {}
        ent = pj.get("entregas") or []
        capa = (ent[-1].get("capa") or {}).get("arquivo") if ent else None
        if ent:
            if capa and not aprov(en.get("aprovado")):
                v = (12, "voce", "Aprovar a capa e a legenda do post", "entrega", "Abrir a entrega") if not coment(en.get("aprovado")) else \
                    (12, "eu", "Estou ajustando a capa com o seu comentário", "entrega", "Ver a entrega")
            else:
                v = (12, "entregue", "Vídeo, capa e legenda na pasta editados", "entrega", "Abrir")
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
        tb = pn.get("trabalhando")
        if tb and tb.get("texto") and not ent:         # Claude trabalhando: o vídeo está com ele, e a lista diz em quê
            v = (v[0], "eu", "Estou " + tb["texto"] + (f" ({tb['tempo']})" if tb.get("tempo") else ""), tb.get("aba") or v[3], v[4])
        foto = capa if capa and os.path.isfile(os.path.join(pd, capa)) else None
        if not foto:
            for rel in ("storyboard/q", "entrega", "escolhas/filtros"):
                d = os.path.join(pd, rel)
                fs = sorted(f for f in os.listdir(d) if f.lower().endswith((".png", ".jpg"))) if os.path.isdir(d) else []
                if fs:
                    foto = f"{rel}/{fs[0]}"
                    break
        gancho = next((q.get("texto") or next((o["texto"] for o in q.get("opcoes", []) if o["id"] == q.get("resposta")), "")
                       for q in pl.get("perguntas", []) if q.get("id") == "gancho" and q.get("resposta") not in (None, "sem")), "")
        if not gancho and ent:              # vídeo de antes da aba Escolhas: o título da capa
            gancho = (ent[-1].get("capa") or {}).get("titulo") or ""
        videos.append({"slug": slug, "titulo": pj.get("titulo") or slug, "gancho": gancho.strip("“”\""), "padrao": pj.get("padrao"),
                       "etapa": v[0], "quem": v[1], "falta": v[2], "aba": v[3], "botao": v[4], "foto": foto,
                       "trabalhando": pn.get("trabalhando"),   # o que o Claude está fazendo agora (pílula de cima)
                       "fundo": pn.get("fundo"),   # o que o Claude faz por trás SEM travar a aba (painel.py fundo)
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


def marca_paleta(m):
    mj = marca_ler(m) or {}
    return {"slug": m, "cores": CORES_INICIAIS + [c for c in mj.get("cores", []) if c.get("hex", "").lower() not in
                                                 {x["hex"].lower() for x in CORES_INICIAIS}],
            "fontes": [f for f in mj.get("fontes", []) if os.path.isfile(os.path.join(RAIZ, "marcas", m, f.get("arquivo", "-")))]}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write(f"  {args[0]} {args[1]}\n")

    def _origem(self):
        """Só a página do próprio editor pode chamar o servidor (http://localhost:<porta> ou 127.0.0.1). Um site qualquer
        aberto no navegador não consegue mandar comandos pra cá (antes: Access-Control-Allow-Origin "*")."""
        return f"http://localhost:{PORTA}"

    def _permitido(self):
        host = (self.headers.get("Host") or "").lower()
        if host not in (f"localhost:{PORTA}", f"127.0.0.1:{PORTA}", "localhost", "127.0.0.1"):
            return False                                       # protege contra "DNS rebinding"
        origem = self.headers.get("Origin")
        if origem and origem.lower() not in (f"http://localhost:{PORTA}", f"http://127.0.0.1:{PORTA}"):
            return False
        return True

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", self._origem())
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path):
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
                self.send_header("Access-Control-Allow-Origin", self._origem())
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
        self.send_header("Access-Control-Allow-Origin", self._origem())
        self.end_headers()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_OPTIONS(self):
        if not self._permitido():
            self.send_error(403); return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self._origem())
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
        self.send_header("Access-Control-Allow-Origin", self._origem())
        self.end_headers()
        self.wfile.write(body)

    def _seguro(self, full, base):
        return os.path.realpath(full).startswith(os.path.realpath(base))

    def do_GET(self):
        if not self._permitido():
            self.send_error(403); return
        path = urllib.parse.urlparse(self.path).path

        if path in ("/", ""):        # dashboard único: a lista "Meus vídeos" do lado + o vídeo escolhido (Amanda, 2026-11-10)
            self._file(os.path.join(RAIZ, "motor", "video.html"))   # a mesma página do vídeo, sem vídeo escolhido
            return
        if path in ("/antigo", "/antigo/"):   # a página de edição antiga continua aqui
            self._file(os.path.join(RAIZ, "motor", "dashboard.html"))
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
        if path == "/api/pagina":            # quando a página muda (motor/video.html), as abas abertas recarregam sozinhas
            # vale também pro painel de mídias embutido e pro player: mudou qualquer um, a página recarrega
            self._json({"pagina": max(os.path.getmtime(os.path.join(RAIZ, "motor", f)) for f in ("video.html", "midias.html", "player.js")
                                      if os.path.exists(os.path.join(RAIZ, "motor", f)))})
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
        if path == "/player.js":            # player das mídias na tela inteira (painel de mídias e página do vídeo)
            self._file(os.path.join(RAIZ, "motor", "player.js"))
            return

        # PÁGINA DO VÍDEO: uma só por vídeo, abas Plano · Mídias · Storyboard · Preview · Entrega (motor/video.html)
        m = re.match(r"/video/([^/]+)/?$", path)
        if m:
            self._file(os.path.join(RAIZ, "motor", "video.html"))
            return

        m = re.match(r"/api/video/([^/]+)$", path)
        if m:
            slug = m.group(1)
            pd = os.path.join(RAIZ, "projetos", slug)
            if not os.path.isdir(pd):
                self._json({"error": "vídeo não encontrado"}, 404)
                return
            def ler(rel):
                f = os.path.join(pd, rel)
                if os.path.isfile(f):
                    with open(f, encoding="utf-8") as fh:
                        return json.load(fh)
                return None
            vigiar = ["painel.json", "midias.json", "edicao.json", "projeto.json", "storyboard/momentos.json",
                      "entrega/capa.jpg", "entrega/legenda.txt",
                      "composicao/index.html", "composicao/preview.mp4", "transcricao/aroll.words.json"]
            versao = max((os.path.getmtime(os.path.join(pd, r)) for r in vigiar if os.path.isfile(os.path.join(pd, r))), default=0)
            md = os.path.join(pd, "cache", "midias")
            if os.path.isdir(md):
                versao = max([versao] + [os.path.getmtime(os.path.join(md, f)) for f in os.listdir(md)])
            # quadros do storyboard refeitos (ou que voltaram) também atualizam a página aberta
            for r in ("storyboard/q", "composicao/assets/aroll_comp_leve.mp4"):
                if os.path.exists(os.path.join(pd, r)):
                    versao = max(versao, os.path.getmtime(os.path.join(pd, r)))
            pj = ler("projeto.json") or {}
            ed_dir = os.path.join(RAIZ, "editados")
            # vídeos entregues: o que o entregar.py registrou em projeto.json (o nome vem do bruto, que pode não ter o slug)
            # + arquivos de editados/ com o slug no nome
            entregues = sorted({os.path.basename(e["arquivo"]) for e in pj.get("entregas", []) if e.get("arquivo")
                                and (armazem.modo() == "drive" or os.path.isfile(os.path.join(ed_dir, os.path.basename(e["arquivo"]))))}
                               | ({f for f in os.listdir(ed_dir) if slug.lower() in f.lower()} if os.path.isdir(ed_dir) else set()))
            nomes, titulos, falas, tela_verde, com_recorte = {}, {}, [], [], set()
            pf = os.path.join(RAIZ, "padroes", pj.get("padrao", ""), "padrao.json")
            if pj.get("padrao") and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as fh:
                    lays = json.load(fh).get("layouts", {})
                for g in ("bases", "insercao"):
                    for v in (lays.get(g) or []) if isinstance(lays, dict) else []:
                        nomes[v.get("codigo")] = v.get("nome_simples") or v.get("nome")
                        if v.get("recorte"):
                            com_recorte.add(v.get("codigo"))
                        if any(c.get("tipo") == "recorte" and c.get("altura_pct") for c in v.get("camadas", [])):
                            tela_verde.append(v.get("codigo"))   # aba Plano: escolher onde ela fica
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
                    post["cores"] = list((json.load(fh).get("capa") or {}).get("cores", {}))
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
            fonte_padrao, gancho_estilo = None, None
            if pj.get("padrao") and os.path.isfile(pf):
                with open(pf, encoding="utf-8") as fh:
                    _pjson = json.load(fh)
                _fa = (_pjson.get("fonte") or {}).get("arquivo")
                # medidas do título do começo no vídeo: a prévia das Escolhas desenha igual (Amanda, 2026-11-11)
                gancho_estilo = gancho_de(_pjson)
                if _fa:
                    fonte_padrao = f"/fonte/{pj['padrao']}/{_fa}"
            # aba Escolhas com a escolha do padrão: a fonte de cada padrão (a prévia escreve o gancho na do padrão marcado)
            fontes_padroes = {}
            legendas_simples, ganchos_padroes = {}, {}
            legendas_padroes = {}   # padrão com legenda palavra por palavra (basico): a prévia do celular desenha o bloco dele
            telas_cor_padroes = {}  # padrão narrado (produzido): a cor da tela com a data/valor, trocável nas Escolhas
            narrados_padroes = {}
            for _pf in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
                try:
                    with open(_pf, encoding="utf-8") as fh:
                        _sj = json.load(fh)
                    _pid = os.path.basename(os.path.dirname(_pf))
                    _fa = (_sj.get("fonte") or {}).get("arquivo")
                    if _fa:
                        fontes_padroes[_pid] = f"/fonte/{_pid}/{_fa}"
                    ganchos_padroes[_pid] = gancho_de(_sj)
                    if (_sj.get("tela_cor") or {}).get("cor"):
                        telas_cor_padroes[_pid] = _sj["tela_cor"]["cor"]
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
                    _lg = _sj.get("legenda") or {}
                    if _lg.get("palavra_por_palavra"):
                        from config import tela_segura
                        _ts = tela_segura(_sj)
                        legendas_padroes[_pid] = {
                            "px": _lg.get("tamanho_px", 99), "posicao": _lg.get("posicao", 0.65), "espacamento": _lg.get("espacamento", "0"),
                            "escala": (_lg.get("destaque") or {}).get("escala", 1), "sombra": _lg.get("sombra", ""), "glow": _lg.get("glow", ""),
                            "entrada": (_lg.get("palavra_por_palavra") or {}).get("entrada") or {}, "cor": _sj.get("cor_texto") or "#fff",
                            "estilo_padrao": _lg.get("estilo_padrao"), "esq": _ts["seguro_esquerda"] * 100, "dir": _ts["seguro_direita"] * 100,
                            "base": _ts["seguro_base"] - _ts.get("folga_base_texto", 0), "topo": _ts["seguro_topo"],
                            "dir_alto": _ts.get("seguro_direita_alto", _ts["seguro_direita"]) * 100, "icones": _ts.get("icones_topo", 0),
                            "variacoes": {k: {"linhas_max": v.get("linhas_max"), "linha_inteira": bool(v.get("linha_inteira"))}
                                          for k, v in (_lg.get("variacoes") or {}).items()}}
                    else:
                        # os outros padrões: a prévia do celular desenha a legenda do jeito dele (Amanda, 2026-11-13:
                        # "o player da miniatura mostra uma prévia de cada opção selecionada na aba Escolhas")
                        from config import tela_segura
                        _ts = tela_segura(_sj)
                        _bs = ((_sj.get("layouts") or {}).get("bases") or [{}])
                        _cp, _kw, _fo = _lg.get("composta") or {}, _sj.get("palavras_chave") or {}, _sj.get("fonte") or {}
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
                            "maiusculas": bool(_lg.get("maiusculas", True)), "desenhada": bool((_sj.get("layouts") or {}).get("bases")), "linhas_max": _lg.get("linhas_max") or 1,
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
            self._json({"slug": slug, "versao": versao, "painel": _pn, "projeto": pj,
                        "pagina": os.path.getmtime(os.path.join(RAIZ, "motor", "video.html")),
                        "layouts": nomes, "tela_verde": tela_verde, "capcut_info": _ccx, "titulos": titulos, "palavras": [[w["s"], w["w"]] for w in ws],
                        "edicao": ler("edicao.json"), "storyboard": ler("storyboard/momentos.json"),
                        "plano_md": open(os.path.join(pd, "plano.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(pd, "plano.md")) else None,
                        "preview": os.path.isfile(os.path.join(pd, "composicao", "index.html")),
                        "preview_mp4": os.path.isfile(os.path.join(pd, "composicao", "preview.mp4")), "entregues": entregues, "post": post, "insercoes": n_ins,
                        "quadro_base": quadro_base, "fonte_padrao": fonte_padrao, "gancho_estilo": gancho_estilo, "fontes_padroes": fontes_padroes, "legendas_padroes": legendas_padroes, "telas_cor_padroes": telas_cor_padroes, "narrados_padroes": narrados_padroes, "legendas_simples": legendas_simples, "ganchos_padroes": ganchos_padroes,
                        "previa_frase": (ler("escolhas/previa.json") or {}).get("palavras") or [], "palavras_amostra": [] if ws else [w["w"] for w in (ler("transcricao/bruto.words.json") or [])[:400]],"paleta": marca_paleta(pj.get("marca") or ""), "alternativas": alternativas,
                        "midias": os.path.isfile(os.path.join(pd, "midias.json")),
                        "midias_enviado": bool(_md.get("enviado")),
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
                from config import escalar_legenda      # tamanho da legenda escolhido nas Escolhas (a mesma conta do motor)
                _S = escalar_legenda(_S, g("esc") or 1)
                fonte = os.path.join(pbase, (_S.get("fonte") or {}).get("arquivo", ""))
                if g("marca") and g("fonte_marca"):
                    mb = os.path.join(RAIZ, "marcas", g("marca"))
                    fm = os.path.join(mb, g("fonte_marca"))
                    if self._seguro(fm, mb) and os.path.isfile(fm):
                        fonte = fm
                if not self._seguro(fonte, pbase) and not fonte.startswith(os.path.join(RAIZ, "marcas")):
                    raise ValueError("fonte")
                import previa_legenda
                body = previa_legenda.png(_S, g("txt")[:200], fonte, g("cor") or None, g("dest") or None)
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

        # músicas da biblioteca (_audio/musicas/), pra ouvir as sugestões na aba Plano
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
            self._json({"versao": max((os.path.getmtime(f) for f in arqs if os.path.isfile(f)), default=0)})
            return

        m = re.match(r"/api/projeto/([^/]+)/midias$", path)
        if m:
            fp = os.path.join(RAIZ, "projetos", m.group(1), "midias.json")
            if not os.path.isfile(fp):
                self._json({"error": "midias.json não encontrado"}, 404)
                return
            with open(fp, encoding="utf-8") as f:
                self._json(json.load(f))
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
                if armazem.modo() == "drive" and time.time() - _ULTIMA_INS.get(nome_sem_ext, 0) > 20:
                    _ULTIMA_INS[nome_sem_ext] = time.time()
                    try:
                        armazem.garantir_pasta("insercoes/" + nome_sem_ext)
                    except Exception:
                        pass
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
                self._json({"error": "Padrão não encontrado"}, 404)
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
        if not self._permitido():
            self.send_error(403); return
        path = urllib.parse.urlparse(self.path).path
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))

        m = re.match(r"/api/marca/([^/]+)/(cor|fonte)$", path)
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
                    nome = os.path.basename(urllib.parse.unquote(self.headers.get("X-Nome", "fonte.otf")))
                    base_, ext = os.path.splitext(nome)
                    if ext.lower() not in (".otf", ".ttf") or not body or len(body) > 15_000_000:
                        raise ValueError("mande um arquivo .otf ou .ttf")
                    if body[:4] not in (b"OTTO", b"\x00\x01\x00\x00", b"true"):
                        raise ValueError("esse arquivo não parece uma fonte")
                    seguro = re.sub(r"[^A-Za-z0-9._-]+", "-", base_).strip("-") or "fonte"
                    pasta = os.path.join(RAIZ, "marcas", mslug, "fontes")
                    os.makedirs(pasta, exist_ok=True)
                    arq = f"{seguro}{ext.lower()}"
                    with open(os.path.join(pasta, arq), "wb") as fh:
                        fh.write(body)
                    fs = mj.setdefault("fontes", [])
                    if not any(f.get("arquivo") == f"fontes/{arq}" for f in fs):
                        fs.append({"nome": base_.replace("-", " ").replace("_", " ")[:40], "arquivo": f"fontes/{arq}"})
                    novo = {"arquivo": f"fontes/{arq}"}
                with open(fj, "w", encoding="utf-8") as fh:
                    json.dump(mj, fh, ensure_ascii=False, indent=2)
                self._json({"ok": True, "paleta": marca_paleta(mslug), **novo})
            except Exception as e:
                self._json({"error": str(e)}, 400)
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
                if ext not in IMG + VID or not body:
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
                with open(os.path.join(dest_dir, arq), "wb") as fh:
                    fh.write(body)
                rel = os.path.relpath(os.path.join(dest_dir, arq), RAIZ)
                armazem.enviar_fundo(f"insercoes/{pasta}/{arq}")      # modo Drive: sobe pro Drive sem travar a página
                j = len(L.get("opcoes", []))
                th = os.path.join(pd, "cache", "midias", f"{lid}_seu{j}.jpg")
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
                with open(fp, "w", encoding="utf-8") as fh:
                    json.dump(D, fh, ensure_ascii=False, indent=1)
                self._json({"ok": True, "opcao": j, "arquivo": rel})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            return

        m = re.match(r"/api/projeto/([^/]+)/painel$", path)
        if m:   # comentários/aprovação da página do vídeo: mescla só as chaves enviadas (plano, storyboard, preview)
            fp = os.path.join(RAIZ, "projetos", m.group(1), "painel.json")
            try:
              with PAINEL_LOCK:
                novo = json.loads(body)
                d = {}
                if os.path.isfile(fp):
                    with open(fp, encoding="utf-8") as f:
                        d = json.load(f)
                for k in ("plano", "storyboard", "preview", "entrega"):
                    if k in novo:
                        d[k] = novo[k]
                # ela enviou/aprovou: a página já marca a espera (provisória) pra a etapa ficar travada na hora, sem
                # esperar o Claude (Amanda, 2026-11-14); a espera de verdade do Claude (painel.py trabalhando) não é trocada
                if isinstance(novo.get("trabalhando"), dict) and (not d.get("trabalhando") or d["trabalhando"].get("provisorio")):
                    d["trabalhando"] = dict(novo["trabalhando"], provisorio=True)
                with open(fp, "w", encoding="utf-8") as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
                self._json({"ok": True})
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
                if ext not in IMG + VID or not body:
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
                with open(os.path.join(dest_dir, arq), "wb") as fh:
                    fh.write(body)
                armazem.enviar_fundo(f"insercoes/{pasta}/{arq}")      # modo Drive: sobe pro Drive sem travar a página
                origem = os.path.join(dest_dir, arq)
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

        # aba Preview · Ajuste fino (Amanda, 2026-11-12): rascunho (nada é processado), "Salvar e refazer" e "voltar pra versão N"
        # — a própria página manda o motor remontar (motor/ajuste.py), sem esperar o Claude; o Claude só entra nos comentários
        m = re.match(r"/api/projeto/([^/]+)/ajuste/(rascunho|refazer|voltar)$", path)
        if m:
            slug, acao = m.group(1), m.group(2)
            pd = os.path.join(RAIZ, "projetos", slug)
            fp = os.path.join(pd, "painel.json")
            PAINEL_LOCK.acquire()
            try:
                q = json.loads(body or b"{}")
                with open(fp, encoding="utf-8") as fh:
                    d = json.load(fh)
                a = d.setdefault("ajuste", {})
                if a.get("estado") == "refazendo" and acao != "rascunho":
                    self._json({"error": "já estou refazendo — espere terminar"}, 409)
                    return
                import trava as _tv
                if acao != "rascunho" and (slug in CAPCUT_RODANDO or _tv.quem(pd) == "capcut"):
                    self._json({"error": "espere o projeto do CapCut ficar pronto: ele está lendo o vídeo agora. Suas mudanças ficam no rascunho"}, 409)
                    return
                if acao == "rascunho":
                    a["rascunho"] = q.get("rascunho") or []
                    with open(fp, "w", encoding="utf-8") as fh:
                        json.dump(d, fh, ensure_ascii=False, indent=1)
                    self._json({"ok": True})
                    return
                if acao == "refazer" and not a.get("rascunho"):
                    self._json({"error": "nenhuma mudança no rascunho"}, 400)
                    return
                a["estado"] = "refazendo"
                import ajuste as _aj
                a["previsto"] = _aj.previsao(a.get("rascunho"), voltar=acao == "voltar")
                with open(fp, "w", encoding="utf-8") as fh:
                    json.dump(d, fh, ensure_ascii=False, indent=1)
                cmd = [sys.executable, "-I", os.path.join(RAIZ, "motor", "ajuste.py"), pd, acao] + ([str(int(q["n"]))] if acao == "voltar" else [])

                def rodar():
                    pn = [sys.executable, "-I", os.path.join(RAIZ, "motor", "painel.py"), pd]
                    subprocess.run(pn + ["trabalhando", "ajuste", "refazendo o vídeo com as suas mudanças", a["previsto"]],
                                   capture_output=True, stdin=subprocess.DEVNULL)
                    subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL)
                    subprocess.run(pn + ["trabalhando", "", ""], capture_output=True, stdin=subprocess.DEVNULL)
                threading.Thread(target=rodar, daemon=True).start()
                self._json({"ok": True})
            except Exception as e:
                self._json({"error": str(e)}, 400)
            finally:
                PAINEL_LOCK.release()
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
              with PAINEL_LOCK:
                with open(fp, encoding="utf-8") as fh:
                    d = json.load(fh)
                d["capcut"] = dict(d.get("capcut") or {}, **k)
                with open(fp, "w", encoding="utf-8") as fh:
                    json.dump(d, fh, ensure_ascii=False, indent=1)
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
                data = json.loads(body)
                with open(fp, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=1)
                self._json({"ok": True})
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


if __name__ == "__main__":
    server = http.server.HTTPServer(("127.0.0.1", PORTA), Handler)
    print(f"\n  Dashboard de edição")
    print(f"  http://localhost:{PORTA}\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Servidor parado.\n")
