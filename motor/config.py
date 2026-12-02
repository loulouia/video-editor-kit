"""Carrega a configuração de um projeto: projeto.json + padrão (padroes/<nome>/padrao.json) + marca (marcas/<nome>/marca.json).

Motor = como editar (igual pra todos). Padrão = o visual. Marca = o criador (só o nome é obrigatório; logo opcional).
"""
import json, os, platform, shutil, sys

RAIZ = os.environ.get("VE_RAIZ") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HYPERFRAMES_VERSION = "0.8.192"
IS_WINDOWS = platform.system() == "Windows"


# ---- HyperFrames sem esperar a internet (Amanda, 2026-11-17: a órbita "levava 20 min") ----
# `npx -y hyperframes@<versão>` consulta o registro do npm a cada chamada: no teste, o mesmo recorte de 4,6 s levou de
# 1 a 8 min pelo npx (a máquina parada esperando a rede) e 35 s chamando a cópia que o npx já baixou. Então: se essa
# versão já está no cache do npx, roda direto com o node; senão (primeira vez), usa o npx, que baixa e guarda.
_HF_CMD = None


def hyperframes():
    """o começo do comando do HyperFrames da versão do editor: ["node", ".../hyperframes.mjs"] ou ["npx", "-y", ...]."""
    global _HF_CMD
    if _HF_CMD:
        return list(_HF_CMD)
    import glob
    caches = [os.environ.get("npm_config_cache") or "", os.path.join(os.path.expanduser("~"), ".npm"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "npm-cache")]
    node = shutil.which("node") or shutil.which("node.exe")
    for c in [c for c in caches if c]:
        for pj in glob.glob(os.path.join(c, "_npx", "*", "node_modules", "hyperframes", "package.json")):
            try:
                if json.load(open(pj, encoding="utf-8")).get("version") == HYPERFRAMES_VERSION:
                    bin_ = os.path.join(os.path.dirname(pj), "bin", "hyperframes.mjs")
                    if node and os.path.exists(bin_):
                        _HF_CMD = [node, bin_]
                        return list(_HF_CMD)
            except (OSError, ValueError):
                continue
    npx = shutil.which("npx") or shutil.which("npx.cmd") or "npx"
    return [npx, "-y", f"hyperframes@{HYPERFRAMES_VERSION}"]


def node_modules_hyperframes():
    """a pasta node_modules do HyperFrames da versão do editor (tem o puppeteer-core): pelo mesmo caminho do
    hyperframes() (2026-11-22: o print_site perguntava ao npx a cada print, ~28 s). None se ainda não está instalado."""
    cmd = hyperframes()
    if len(cmd) == 2 and cmd[1].endswith("hyperframes.mjs"):
        return os.path.dirname(os.path.dirname(os.path.dirname(cmd[1])))
    return None


def chrome_sem_janela():
    """um Chrome sem janela pra tirar print de site: o do HyperFrames (~/.cache/hyperframes/chrome, onde a versão do
    editor guarda o dele), o do puppeteer ou o Chrome instalado (2026-11-22: só olhava o do puppeteer, que numa
    instalação nova pode nem existir)."""
    import glob
    achados = []
    for base in ("~/.cache/hyperframes/chrome", "~/.cache/puppeteer"):
        achados += sorted(glob.glob(os.path.expanduser(base + "/chrome-headless-shell/*/*/chrome-headless-shell*")))
    achados = [a for a in achados if os.path.isfile(a) and os.access(a, os.X_OK)]
    for c in achados + ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                        shutil.which("google-chrome") or "", shutil.which("chromium") or "",
                        r"C:\Program Files\Google\Chrome\Application\chrome.exe"]:
        if c and os.path.isfile(c):
            return c
    return None


def render_env(base=None):
    """o ambiente de todo render do HyperFrames (porta única: entrega e preview em mp4). Vários workers mandando cada
    quadro direto pro vídeo (HF_CAPTURE_PARALLEL_STREAM), sem guardar os quadros como imagens no disco. Medido do zero
    no C0290 (3:16): o mesmo vídeo byte a byte, a mesma velocidade dos vários workers, ~1,2 GB no pico em vez de ~4 GB;
    no Narrado idêntico; no Elegante, diferença invisível só nos quadros com zoom andando (GUIA-DO-ESPACO.md). Se o render
    cair no caminho que ainda guarda os quadros (vídeo HDR, transição com shader) e faltar disco, quem chama tenta de novo
    com 1 worker (regras.falta_disco_render)."""
    e = dict(os.environ if base is None else base)
    e["HF_CAPTURE_PARALLEL_STREAM"] = "true"
    return e


def python_bin():
    """Caminho do interpretador Python dentro do venv do projeto."""
    home = os.path.expanduser("~")
    if IS_WINDOWS:
        return os.path.join(home, ".video-skill", "Scripts", "python.exe")
    return os.path.join(home, ".video-skill", "bin", "python")


# ---- ffmpeg e ffprobe (a skill /video-editor-configurar instala; 2026-11-21, Amanda: "Sim, faça") ----
# O motor chama "ffmpeg"/"ffprobe" pelo nome: as pastas onde o editor instala as ferramentas entram no PATH de todo
# programa que importa o config (e dos que ele chama), sem mexer na configuração do computador.
def pastas_ferramentas():
    return [os.path.join(os.path.expanduser("~"), ".local", "bin"), os.path.dirname(python_bin())]


def garantir_path():
    atual = os.environ.get("PATH", "").split(os.pathsep)
    novas = [d for d in pastas_ferramentas() if os.path.isdir(d) and d not in atual]
    if novas:
        os.environ["PATH"] = os.pathsep.join(atual + novas)   # no fim: o que a pessoa já tinha vem antes


def _baixar(url, destino, tempo=600):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (editor de video)"})
    with urllib.request.urlopen(req, timeout=tempo) as r, open(destino, "wb") as f:
        shutil.copyfileobj(r, f)
    return destino


def _texto(url):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        return open(_baixar(url, os.path.join(d, "t"), 60), encoding="utf-8", errors="replace").read()


def _sha256(arq):
    import hashlib
    h = hashlib.sha256()
    with open(arq, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _sha_de(texto, nome=None):
    """o SHA256 publicado: a linha do arquivo `nome` (checksums.sha256) ou o primeiro código do texto."""
    import re
    for linha in texto.splitlines():
        m = re.match(r"\s*([0-9a-fA-F]{64})\b\s*\*?(\S*)", linha)
        if m and (not nome or m.group(2).endswith(nome)):
            return m.group(1).lower()
    return None


def fontes_ffmpeg(sistema=None, maquina=None):
    """de onde baixar, em ordem (cada fonte publica o SHA256 de cada arquivo): lista de
    {"nome", "arquivos": [(url, url_do_sha, nome_no_sha)]}. Sem fonte pro sistema → lista vazia."""
    import re
    sistema = sistema or platform.system()
    maquina = (maquina or platform.machine()).lower()
    fs = []
    if sistema == "Darwin":
        arq = "arm64" if maquina in ("arm64", "aarch64") else "amd64"
        def mac():
            base = "https://ffmpeg.martin-riedl.de"
            html = _texto(base + "/")
            # versão estável (pasta "<número>_<versão>", não a de testes "N-…"), a mais nova primeiro
            links = re.findall(r'href="(/download/macos/%s/\d+_\d+(?:\.\d+)*/(?:ffmpeg|ffprobe)\.zip)"' % arq, html)
            ff = next((l for l in links if l.endswith("/ffmpeg.zip")), None)
            fp = next((l for l in links if l.endswith("/ffprobe.zip") and ff and l.rsplit("/", 1)[0] == ff.rsplit("/", 1)[0]), None)
            if not (ff and fp):
                raise RuntimeError("não achei a versão estável no site")
            return [(base + ff, base + ff + ".sha256", None), (base + fp, base + fp + ".sha256", None)]
        fs.append({"nome": "ffmpeg.martin-riedl.de (" + arq + ")", "arquivos": mac})
    elif sistema == "Windows":
        b = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
        fs.append({"nome": "BtbN (GitHub)", "arquivos": [(b + "ffmpeg-master-latest-win64-gpl.zip", b + "checksums.sha256",
                                                          "ffmpeg-master-latest-win64-gpl.zip")]})
        g = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
        fs.append({"nome": "gyan.dev", "arquivos": [(g, g + ".sha256", None)]})
    elif sistema == "Linux":
        b = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
        n = "ffmpeg-master-latest-%s-gpl.tar.xz" % ("linuxarm64" if maquina in ("arm64", "aarch64") else "linux64")
        fs.append({"nome": "BtbN (GitHub)", "arquivos": [(b + n, b + "checksums.sha256", n)]})
    return fs


def instalar_ffmpeg(destino=None, forcar=False, avisar=print):
    """baixa o ffmpeg e o ffprobe de uma fonte oficial, confere o SHA256 publicado de cada arquivo, põe em
    ~/.local/bin (ou `destino`) e confere que rodam. Tenta a fonte seguinte se uma falhar. Devolve True se ficou pronto."""
    import subprocess, tempfile, zipfile, tarfile
    exe = ".exe" if IS_WINDOWS else ""
    destino = destino or pastas_ferramentas()[0]
    garantir_path()
    if not forcar and shutil.which("ffmpeg") and shutil.which("ffprobe"):
        avisar(f"já instalado: {shutil.which('ffmpeg')}")
        return True
    fontes = fontes_ffmpeg()
    if not fontes:
        avisar(f"ERRO: não tenho fonte do ffmpeg pra {platform.system()} {platform.machine()}")
        return False
    for f in fontes:
        try:
            arquivos = f["arquivos"]() if callable(f["arquivos"]) else f["arquivos"]
            with tempfile.TemporaryDirectory() as tmp:
                achados = {}
                for i, (url, url_sha, nome_sha) in enumerate(arquivos):
                    esperado = _sha_de(_texto(url_sha), nome_sha)
                    if not esperado:
                        raise RuntimeError("a fonte não publicou o SHA256")
                    pacote = _baixar(url, os.path.join(tmp, f"p{i}_" + url.rsplit("/", 1)[-1]))
                    if _sha256(pacote) != esperado:
                        raise RuntimeError("o arquivo baixado não bate com o SHA256 publicado (não instalei nada)")
                    pasta = os.path.join(tmp, f"x{i}")
                    if pacote.endswith(".zip"):
                        zipfile.ZipFile(pacote).extractall(pasta)
                    else:
                        with tarfile.open(pacote) as tf:
                            tf.extractall(pasta)
                    for raiz, _, nomes in os.walk(pasta):
                        for nome in ("ffmpeg", "ffprobe"):
                            if nome + exe in nomes and nome not in achados:
                                achados[nome] = os.path.join(raiz, nome + exe)
                if set(achados) != {"ffmpeg", "ffprobe"}:
                    raise RuntimeError("o pacote não tinha o ffmpeg e o ffprobe")
                os.makedirs(destino, exist_ok=True)
                for nome, origem in achados.items():
                    alvo = os.path.join(destino, nome + exe)
                    shutil.copy2(origem, alvo + ".novo")
                    os.chmod(alvo + ".novo", 0o755)
                    if subprocess.run([alvo + ".novo", "-version"], capture_output=True, timeout=60).returncode != 0:
                        os.remove(alvo + ".novo")
                        raise RuntimeError(f"o {nome} baixado não rodou neste computador")
                    os.replace(alvo + ".novo", alvo)
            garantir_path()
            avisar(f"ffmpeg e ffprobe instalados em {destino} (fonte: {f['nome']}, SHA256 conferido)")
            return True
        except Exception as e:
            avisar(f"a fonte {f['nome']} falhou: {str(e)[:200]}; tentando a próxima")
    avisar("ERRO: não consegui instalar o ffmpeg por nenhuma fonte")
    return False


def ytdlp_bin():
    """o yt-dlp (baixa vídeos das redes): no Python do editor, no PATH, em ~/.local/bin ou no Homebrew. None se não está
    instalado: quem chama segue sem ele (fica sem miniatura; o Claude pede o arquivo na pasta de inserções). Veio do
    pacote das clientes (2026-11-21, Amanda: "PRECISO QUE ISSO ESTEJA À PROVA DE BALAS"): numa cliente o yt-dlp pode não
    estar no PATH, e chamar "yt-dlp" solto derrubava o programa."""
    nome = "yt-dlp.exe" if IS_WINDOWS else "yt-dlp"
    for c in (os.path.join(os.path.dirname(python_bin()), nome), shutil.which("yt-dlp") or "",
              os.path.expanduser(os.path.join("~", ".local", "bin", nome)), "/opt/homebrew/bin/yt-dlp", "/usr/local/bin/yt-dlp"):
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def venv_exists():
    return os.path.exists(python_bin())


def ensure_dirs():
    """Cria as pastas locais se não existirem."""
    for d in ("brutos", "editados", "insercoes", "projetos", "_backup",
              os.path.join("_audio", "musicas"), os.path.join("_audio", "efeitos"), "_transicoes"):
        os.makedirs(os.path.join(RAIZ, d), exist_ok=True)


# ---- tamanho da legenda por vídeo (Amanda, 2026-11-14) ----------------------------------------------------------------
# Aba Escolhas, "Tamanho da legenda": botões − e + mudam a PROPORÇÃO de 10% em 10%, de 50% a 150% do tamanho do padrão.
# Tudo do padrão continua igual (destaque na mesma proporção, espaçamento, linhas, quebra, posição, área segura); só os
# tamanhos da LEGENDA são multiplicados. Título, palavras-chave, etiquetas e capa não mudam. Grava em projeto.json ->
# "legenda_escala" (1 = o padrão; sem a chave = 1). Os valores ficam só no vídeo: o padrão nunca muda.
LEGENDA_ESCALA_MIN, LEGENDA_ESCALA_MAX, LEGENDA_ESCALA_PASSO = 0.5, 1.5, 0.1
LEGENDA_TAMANHOS = ("tamanho_px", "tamanho_pct_altura", "altura", "gigante_px")      # em legenda
LEGENDA_TAMANHOS_COMPOSTA = ("pequena_px",)                                           # em legenda.composta


def escala_legenda(v):
    """o valor válido mais perto: entre 0,5 e 1,5, em passos de 0,1 (qualquer outra coisa = 1)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    if v != v:
        return 1.0
    return round(min(LEGENDA_ESCALA_MAX, max(LEGENDA_ESCALA_MIN, round(v / LEGENDA_ESCALA_PASSO) * LEGENDA_ESCALA_PASSO)), 2)


def escalar_legenda(S, k):
    """cópia do padrão com os tamanhos da legenda × k (só a proporção; nada mais muda). k = 1 devolve o mesmo dict."""
    k = escala_legenda(k if k is not None else 1)
    if k == 1.0:
        return S
    import copy
    S = copy.deepcopy(S)
    leg = S.get("legenda")
    if not isinstance(leg, dict):
        return S
    for c in LEGENDA_TAMANHOS:
        if isinstance(leg.get(c), (int, float)) and not isinstance(leg.get(c), bool):
            leg[c] = round(leg[c] * k, 4) if c in ("tamanho_pct_altura", "altura") else round(leg[c] * k)
    comp = leg.get("composta")
    if isinstance(comp, dict):
        for c in LEGENDA_TAMANHOS_COMPOSTA:
            if isinstance(comp.get(c), (int, float)):
                comp[c] = round(comp[c] * k)
    return S


# ---- cantos das fotos e vídeos por vídeo (Amanda, 2026-11-17) --------------------------------------------------------
# Aba Escolhas, cartão "Fotos e vídeos no seu vídeo?": cantos "arredondada" ou "reta", em todo padrão. Sem escolha = o
# do padrão (bordas_padrao). Vale pras mídias à frente (layouts: camadas e fila; padrões de cards: cards); o celular
# (moldura) continua com os cantos de celular. Grava em projeto.json -> "bordas". O padrão nunca muda.
BORDAS = ("arredondada", "reta")
BORDA_RAIO_PCT, BORDA_RAIO_PX, BORDA_RAIO_NOTICIA_PX = 3, 26, 22     # quando o padrão é reto e ela pede arredondada


def _camadas_midia(S):
    for l in ((S.get("layouts") or {}).get("insercao") or []) if isinstance(S.get("layouts"), dict) else []:
        if isinstance(l.get("fila"), dict):           # fotos em fila embaixo do rosto: os cantos vêm da fila
            yield l["fila"]
        for c in l.get("camadas") or []:
            if c.get("tipo") == "midia" and not c.get("moldura_pct"):
                yield c
            if isinstance(c.get("fila"), dict):
                yield c["fila"]


def bordas_padrao(S):
    """os cantos que o padrão usa nas mídias: "arredondada" se alguma mídia tem raio, senão "reta"; None quando o padrão
    não tem mídia à frente (o narrado do produzido: imagens em tela cheia) — aí a escolha não aparece."""
    cams = list(_camadas_midia(S))
    cards = S.get("cards") if isinstance(S.get("cards"), dict) else {}
    if not cams and not cards:
        return None
    if any((c.get("raio_pct") or 0) > 0 for c in cams):
        return "arredondada"
    return "arredondada" if (cards.get("raio_px") or 0) > 0 else "reta"


def aplicar_bordas(S, escolha):
    """cópia do padrão com os cantos das mídias escolhidos ("arredondada"/"reta"); sem escolha ou igual ao padrão = o
    mesmo dict. Arredondada num padrão reto usa BORDA_RAIO_*; reta zera os raios."""
    if escolha not in BORDAS or escolha == bordas_padrao(S) or bordas_padrao(S) is None:
        return S
    import copy
    S = copy.deepcopy(S)
    for c in _camadas_midia(S):
        c["raio_pct"] = 0 if escolha == "reta" else (c.get("raio_pct") or BORDA_RAIO_PCT)
    cards = S.get("cards")
    if isinstance(cards, dict):
        if escolha == "reta":
            cards["raio_px"], cards["raio_noticia_px"] = 0, 0
        else:
            cards["raio_px"] = cards.get("raio_px") or BORDA_RAIO_PX
            cards["raio_noticia_px"] = cards.get("raio_noticia_px") or BORDA_RAIO_NOTICIA_PX
    return S


# ---- zoom no storyboard em todo padrão (Amanda, 2026-11-17, item 10) ----------------------------------------------
# Opções iguais pra todos: sem zoom, médio e forte (os do amanda-dinamico, onde nasceram: ritmo.zooms.enquadramentos) e
# o zoom animado (in/out, ganho do mesmo padrão). Padrão com o próprio zoom diferente desses (ex.: amanda 1,12×) ganha
# mais uma opção, "Zoom do padrão" — o padrão não muda pra caber nas 6.
ZOOM_UNIVERSAL = {"medio": 1.35, "forte": 1.7, "ganho_animado": 0.15}
# movimento da FOTO da mídia (Amanda, 2026-11-26: "quando a mídia for foto, quero ter a opção de escolher zoom in ou zoom
# out leve NA IMAGEM DA MÍDIA"): no Ajuste fino, a foto cresce (in) ou diminui (out) até este tanto ao longo do momento,
# dentro da própria caixa (o lugar e o tamanho da caixa não mudam). Vale pra todo estilo com montagem de imagens.
MOV_FOTO_ZOOM = 1.08


def niveis_zoom(S):
    """{"sem": 1.0, "medio": x, "forte": y[, "padrao": z]} do padrão S."""
    zm = (S.get("ritmo") or {}).get("zooms") or {}
    en = zm.get("enquadramentos") or []
    n = {"sem": 1.0, "medio": en[1] if len(en) > 2 else ZOOM_UNIVERSAL["medio"], "forte": en[-1] if len(en) > 2 else ZOOM_UNIVERSAL["forte"]}
    zp = (S.get("zoom") or {}).get("escala")
    if isinstance(zp, (int, float)) and zp > 1.001 and all(abs(zp - v) > 0.01 for v in n.values()):
        n["padrao"] = zp
    return n


def ganho_zoom_animado(S):
    return (((S.get("ritmo") or {}).get("zooms") or {}).get("animado") or {}).get("ganho") or ZOOM_UNIVERSAL["ganho_animado"]

# ---- som em todo padrão (Amanda, 2026-11-17, item 11 + música nos padrões de cartões) --------------------------------
def audio_de(S):
    """padrao.json -> audio do padrão, completo com o universal (motor/audio_universal.json) no que faltar: volume final
    (lufs), música (abaixo da voz, fade) e efeitos sonoros (gatilhos, limites)."""
    U = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio_universal.json"), encoding="utf-8"))["audio"]
    A = dict(U)
    for k, v in (S.get("audio") or {}).items():
        A[k] = dict(U.get(k) or {}, **v) if isinstance(v, dict) and isinstance(U.get(k), dict) else v
    return A

# ---- palavras em destaque em todo estilo (Amanda, 2026-11-19) ---------------------------------------------------------
def largura_texto_fn(arq, peso, largura_fonte=None, letras_px=90):
    """função s -> largura em px de s numa fonte com as letras maiúsculas de `letras_px` de altura, na grossura `peso` e,
    em fonte variável, na largura de letra `largura_fonte` (eixo wdth, %). Usada pra decidir as linhas do título."""
    from PIL import ImageFont
    f = ImageFont.truetype(arq, 100)
    try:
        val = {b"Weight": peso, b"Width": largura_fonte}
        # eixo que não foi pedido fica no de fábrica; o tamanho óptico no maior (o título é grande, como no navegador)
        f.set_variation_by_axes([val.get(x["name"]) or (x["maximum"] if x["name"] == b"Optical size" else x["default"])
                                 for x in f.get_variation_axes()])
    except Exception:  # noqa: BLE001 — fonte sem eixos: a de arquivo
        pass
    cap = f.getbbox("H")[3] - f.getbbox("H")[1]
    k = letras_px / max(1, cap)
    return lambda s: f.getlength(s) * k


def e_caderno(S):
    """estilo de modo caderno (Tutorial Caderno, 2026-12-02): ela no quadro de cima, a folha com o esquema embaixo.
    Sem fotos e vídeos (a folha é o esquema), sem zoom, sem palavras em destaque, sem efeitos da legenda nem sons."""
    return (S or {}).get("modo") == "caderno"


def tem_palavras_destaque(S):
    """o estilo desenha palavras em destaque? Só os estilos de cartão (gerar.py). O estilo Amanda (layouts próprios) e o
    narrado não têm: Amanda, 2026-11-19, "Amanda fica sem" (o motor dela não muda)."""
    return not tem_layouts_proprios(S) and S.get("modo") not in ("narrado", "caderno")


# a legenda nunca atrasa a fala (Amanda, 2026-11-30: "a palavra criada aparece na tela depois de eu já ter falado"):
# segurar a última palavra de um bloco nunca empurra o bloco seguinte mais que isto (segundos; o olho não percebe).
# Estilo pode apertar em `legenda.atraso_max_s`. Porta única do gerar.py.
LEGENDA_ATRASO_MAX = 0.08


def legenda_atraso_max(S):
    return min(LEGENDA_ATRASO_MAX, float((S.get("legenda") or {}).get("atraso_max_s", LEGENDA_ATRASO_MAX)))


# a palavra começa a surgir um tiquinho antes da fala (Amanda, 2026-12-01: "a legenda está atrasada. tudo, do início
# ao fim."): o fade da entrada começava no instante da fala e ela só ficava legível ~0,1 s depois. Com isto ela está
# pela metade quando a voz começa, como os movimentos de texto (suave, palavra) já faziam. Porta única do gerar.py.
LEGENDA_ENTRADA_ANTES = 0.06


def falta_palavra_grande(S, E):
    """estilo com legenda composta (os com layouts próprios, hoje o estilo Amanda) sem nenhuma palavra grande ou média
    marcada (|1/|2) — a marcação é editorial, do Claude (PLAYBOOK §3.1), e nenhum motor faz sozinho (Amanda, 2026-12-01:
    "o vídeo veio sem nenhuma palavra grande [...] que é algo que o estilo deveria entregar"). Vídeo curto (menos de 10
    legendas) não conta."""
    L = (E or {}).get("legendas") or []
    return tem_layouts_proprios(S) and S.get("modo") != "narrado" and len(L) >= 10 and not any("|" in (l[0] or "") for l in L)


def legenda_entrada_antes(duracao):
    """quanto o fade de uma palavra começa antes da fala: nunca mais que metade do fade (palavra que entra sem fade
    continua entrando no instante da fala, nunca antes). Vale pra legenda e palavras em destaque, em todo estilo."""
    return round(min(LEGENDA_ENTRADA_ANTES, max(0.0, float(duracao)) / 2), 3)


# Efeitos da legenda (Amanda, 2026-11-19): Glow e Negativo em todo estilo de cartão. O estilo Amanda (layouts próprios)
# tem só o negativo (o motor dela não muda); o narrado não tem nenhum.
GLOW_UNIVERSAL = "0 0 4px rgba(255,255,255,.9), 0 0 12px rgba(255,255,255,.65), 0 0 26px rgba(255,255,255,.4)"   # o do Elegante
OPCAO_GLOW = {"id": "glow", "texto": "Glow na legenda", "explica": "um brilho branco leve em volta das letras"}
OPCAO_NEGATIVO = {"id": "efeito_negativo", "texto": "Efeito negativo", "explica": "letras que invertem a cor do vídeo atrás"}


# LUGAR DA LEGENDA (Amanda, 2026-12-01: "isso precisa ser possível fazer ... subir a legenda para acima da cabeça de quem
# está falando" + "mais uma opção com botão cima e baixo, pra deslocar a legenda aos pouquinhos"): uma escolha de cada
# vídeo, nunca do estilo. projeto.json -> "legenda_lugar": "acima" (sem a chave = embaixo do queixo, o de fábrica) e
# "legenda_desloca": fração da altura do vídeo (negativo = mais pra cima), de LEGENDA_DESLOCA_PASSO em passo, até
# ±LEGENDA_DESLOCA_MAX. Nada cobre o rosto e a área segura vale sempre: o deslocamento para no limite. Porta única do
# gerar.py (lugar_legenda) e da prévia do celular (a mesma conta no video.html: lugarLeg).
# CORTAR RESPIROS E PAUSAS (aba Escolhas, Amanda 2026-12-02: "Liga/desliga"): "Não" = a fala natural: ficam os respiros e as
# pausas curtas, e só os silêncios acima de PAUSA_NATURAL_S saem (sem eles o vídeo ficaria com buracos mortos). Porta
# única pros três que cortam pausa: energia.py --sugerir, cortar_pausas.py (estilo pelo tom) e respiros.py. Sem a escolha
# (ou "Sim") vale o do estilo, como sempre.
PAUSA_NATURAL_S = 0.8


def pausas_do_video(P):
    """{"natural", "limite" (respiros.py), "manter" (pausas de efeito), "min_energia" (energia.py --sugerir), "min_tom"
    (cortar_pausas.py)} deste vídeo: o do estilo, ou o natural quando ela escolheu não cortar (projeto.json -> respiros)."""
    if (P.p or {}).get("respiros") is False:
        n = PAUSA_NATURAL_S
        return {"natural": True, "limite": n, "manter": 0, "min_energia": n, "min_tom": n}
    R = dict(P.S.get("aceleracao") or {}, **(P.S.get("ritmo") or {}))
    return {"natural": False, "limite": R.get("pausa_corte_s", 0.3), "manter": R.get("pausas_mantidas_max", 0),
            "min_energia": 0.25, "min_tom": (P.S.get("cortes") or {}).get("pausa_min_s", 0.2)}


LEGENDA_DESLOCA_PASSO = 0.01
LEGENDA_DESLOCA_MAX = 0.15
# Acima da cabeça, o Baixo pode descer por cima do cabelo (Amanda, 2026-12-01: "precisa deixar mover para cima e para
# baixo quando eu seleciono acima da cabeça" → "Pode cobrir o cabelo"): o pé do bloco desce até esta fração da altura da
# cabeça (do alto do cabelo ao queixo, o mapa do rosto), a linha do cabelo, e para antes da testa. Só no "acima".
LEGENDA_CABELO = 0.25


def tem_lugar_legenda(S):
    """o Lugar da legenda em cada estilo (todos têm, Amanda 2026-12-01: "quero que apareça em todos os estilos, inclusive
    quando o usuário não escolhe nenhum estilo"): "completo" (Embaixo do queixo · Acima da cabeça + Cima/Baixo) onde ela
    aparece; "desloca" (só Cima/Baixo) no narrado, que é só a voz (não há cabeça)."""
    return "desloca" if S.get("modo") in ("narrado", "caderno") else "completo"   # caderno: a legenda é do quadro dela


def desloca_legenda(v):
    """o deslocamento escolhido, preso ao passo e aos limites (None/0 = sem deslocamento)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.0
    v = round(round(v / LEGENDA_DESLOCA_PASSO) * LEGENDA_DESLOCA_PASSO, 4)
    return max(-LEGENDA_DESLOCA_MAX, min(LEGENDA_DESLOCA_MAX, v))


def lugar_legenda(top, h, ftop, chin, lugar, desloca, seguro_topo, base, folga, livre=None):
    """novo topo do bloco de legenda JÁ MONTADO (fração da altura). Só move o bloco inteiro, como uma peça: nunca muda
    como ele é construído (linhas, palavras, tamanho, largura). Amanda, 2026-12-01: "posição da legenda deslocando o
    bloco todo de legenda para cima ou para baixo, e não mudar NADA em como ela é construída".
    `top` = onde o motor do estilo pôs o bloco; ftop/chin = topo da cabeça e queixo (None = sem rosto). Acima da cabeça:
    o pé do bloco a `folga` do topo da cabeça (não cabe = fica onde estava). Deslocamento: o bloco anda em linha reta e
    para antes de qualquer limite: o rosto, a área segura [seguro_topo, base] e o que `livre(y)` recusar (imagens, a
    coluna de ícones do Instagram pra um bloco largo). Onde o estilo o pôs vale sempre como ponto de partida."""
    d = desloca_legenda(desloca)
    rosto = ftop is not None and chin is not None
    # acima da cabeça: o cabelo pode ficar por baixo da legenda, até a linha do cabelo (LEGENDA_CABELO); a testa nunca
    teto_rosto = (ftop + LEGENDA_CABELO * (chin - ftop)) if (rosto and lugar == "acima") else (ftop - folga if rosto else 0)

    def no_rosto(y):      # quanto do bloco (com a folga) fica em cima do rosto
        return max(0.0, min(y + h, chin + folga) - max(y, teto_rosto)) if rosto else 0.0

    def ok(y, de=None):
        if y < seguro_topo - 1e-6 or y + h > base + 1e-6 or (livre is not None and not livre(y)):
            return False
        # o estilo pode ter posto o bloco encostando de leve no queixo: dali ele pode se afastar do rosto, nunca chegar mais perto
        return no_rosto(y) <= 1e-6 or (de is not None and no_rosto(y) < no_rosto(de) - 1e-9)

    inicio = top
    if lugar == "acima" and rosto and ok(ftop - folga - h):
        inicio = ftop - folga - h
    if not d:
        return round(inicio, 4)
    passo = 0.001 if d > 0 else -0.001
    y, fim = inicio, inicio + d
    while (fim - (y + passo)) * passo >= -1e-9 and ok(y + passo, y):
        y += passo
    return round(y, 4)


def efeitos_legenda(S):
    """{"glow": bool, "negativo": bool} — os efeitos da legenda que o estilo sabe fazer."""
    if S.get("modo") in ("narrado", "caderno"):
        return {"glow": False, "negativo": False}
    if tem_layouts_proprios(S):
        return {"glow": False, "negativo": any(o.get("id") == "efeito_negativo" for o in S.get("opcionais_escolha") or [])}
    return {"glow": True, "negativo": True}


def zooms_dinamicos_de(S):
    """o cartão Zooms dinâmicos em cada estilo (2026-11-19): "sempre" (o estilo já é assim e o motor dele não muda: o
    Amanda), "nao" (sem ela no vídeo: o narrado) ou "escolha" (estilos de cartão: Sim/Não, motor/zooms_dinamicos.py)."""
    if S.get("modo") in ("narrado", "caderno"):
        return "nao"
    if tem_layouts_proprios(S):
        return "sempre" if (S.get("ritmo") or {}).get("zooms") else "nao"
    return "escolha"


def zoom_proprio(S):
    """estilo de cartão com zoom próprio leve (padrao.json -> zoom.escala > 1: Amanda 2, Elegante): o cartão Zooms ganha
    "Zoom do estilo" entre "Zooms dinâmicos" e "Sem zoom" (Amanda, 2026-11-29)."""
    esc = (S.get("zoom") or {}).get("escala")
    return isinstance(esc, (int, float)) and esc > 1.001


OPCAO_DESTAQUE = {"id": "palavras_chave", "texto": "Palavras-chave", "explica": "palavras grandes na tela nos momentos fortes"}


def palavras_chave_de(S):
    """padrao.json -> palavras_chave do estilo, ou as de fábrica (motor/palavras_chave_universal.json) quando o estilo não
    tem: "Palavras em destaque" vale pra todo estilo, inclusive os próximos."""
    if S.get("palavras_chave"):
        return S["palavras_chave"]
    import copy
    U = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "palavras_chave_universal.json"), encoding="utf-8"))
    return copy.deepcopy(U["palavras_chave"])

# ---- jeitos de mostrar em todo padrão (Amanda, 2026-11-17) ------------------------------------------------------------
# Padrão com layouts próprios (padrao.json -> layouts, ex.: amanda-dinamico) usa os dele. Os outros (padrões de cartões:
# amanda, basico, topo-livre) usam os universais (motor/layouts_universais.json) com os cantos e a sombra do cartão do
# padrão; o jeito de fábrica deles é "Cartão do estilo" (CARD = o cartão de sempre, montado pelo gerar.py).
def _universais():
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts_universais.json"), encoding="utf-8"))


def tem_layouts_proprios(S):
    return isinstance(S.get("layouts"), dict) and bool(S["layouts"].get("insercao"))


def layouts_de(S):
    """{"bases": [...], "insercao": [...]} do padrão: os dele ou os universais com os cantos/sombra do cartão dele."""
    if tem_layouts_proprios(S):
        L = dict(S["layouts"])   # Topo maior / Embaixo maior (Amanda, 2026-11-17): em todo padrão, vindos dos universais
        tem = {l["codigo"] for l in L.get("insercao") or []}
        L["insercao"] = list(L.get("insercao") or []) + [l for l in _universais()["insercao"] if (l["codigo"] in MAIORES.values() or l["codigo"] in SEMPRE) and l["codigo"] not in tem]
        return L
    import copy
    U = copy.deepcopy(_universais())
    cards = S.get("cards") if isinstance(S.get("cards"), dict) else {}
    raio = round((cards.get("raio_px") or 0) / 1080 * 100, 3)
    sombra = bool(cards.get("sombra")) and cards.get("sombra") != "none"
    for l in U["insercao"]:
        if isinstance(l.get("fila"), dict):
            l["fila"]["raio_pct"], l["fila"]["sombra"] = raio, sombra
        for c in l.get("camadas") or []:
            if c.get("tipo") == "midia" and not c.get("moldura_pct") and (c.get("caixa") or [0, 0, 0, 0])[2] - (c.get("caixa") or [0, 0, 0, 0])[0] < 95:
                c["raio_pct"], c["sombra"] = raio, sombra
    # "Cartão do estilo" com mais de uma foto ou com animação (montado à parte, motor/momentos.py): as fotos lado a lado
    # embaixo do queixo, na largura e na altura do cartão do padrão
    larg, alt, pos = cards.get("largura", 0.8), cards.get("altura", 0.25), cards.get("posicao", 0.47)
    _ts = tela_segura(S)       # nada nos botões do Instagram (topo) nem abaixo da margem de baixo
    _seg_topo, _seg_base = round(_ts["seguro_topo"] * 100 + 1, 2), round((_ts["seguro_base"] - _ts.get("folga_base_texto", 0)) * 100, 2)
    for l in U["insercao"]:
        F = l.get("fila")
        if isinstance(F, dict) and F.get("zona_topo"):
            F["zona_topo"] = [F["zona_topo"][0], max(F["zona_topo"][1], _seg_topo)] + F["zona_topo"][2:]
    x0 = (1 - larg) / 2 * 100
    U["insercao"].append({"codigo": "CARD", "nome": "Cartão do estilo", "nome_simples": "Cartão do estilo", "placeholders": ["card"],
                          "camadas": [{"tipo": "pessoa"}, {"tipo": "midia", "placeholder": "card", "caixa": [x0, pos * 100, 100 - x0, (pos + alt) * 100],
                                       "ajuste": "cobrir", "raio_pct": raio, "sombra": sombra}],
                          "fila": {"placeholders": ["card"], "ordem": ["base", "topo"], "zona_base": [x0, pos * 100, 100 - x0, _seg_base],
                                   "zona_topo": [x0, _seg_topo, 100 - x0, 34], "folga_rosto": 3, "altura_min": 10, "por_linha": 3, "espaco": 2,
                                   "raio_pct": raio, "sombra": sombra}})
    return {"bases": U["bases"], "insercao": U["insercao"]}


def estilos_de(S):
    """jeitos de mostrar da aba Mídias: os do padrão (estilos_painel) ou os universais; "Cartão do estilo" só nos
    padrões de cartões."""
    if tem_layouts_proprios(S) and S.get("estilos_painel"):
        UE = {e["codigo"]: e for e in _universais()["estilos_painel"]}
        out = []
        for e in S["estilos_painel"]:
            out.append(e)
            g = MAIORES.get(e.get("codigo"))
            if g and not any(x.get("codigo") == g for x in S["estilos_painel"]):
                out.append(UE[g])   # logo depois do Topo / Embaixo do padrão
            if g == "L09G":
                out += [UE[c] for c in SEMPRE if not any(x.get("codigo") == c for x in S["estilos_painel"] + out)]
        out += [UE[c] for c in SEMPRE if not any(x.get("codigo") == c for x in out)]
        return out
    proprio = tem_layouts_proprios(S)
    return [e for e in _universais()["estilos_painel"] if not (e.get("so_cartoes") and proprio)]


# Topo maior e Embaixo maior (Amanda, 2026-11-17: "as 2 opções de tamanho" e "você desliza"): a foto ocupa uma faixa de
# lado a lado e ela desliza (desce no Topo maior, sobe no Embaixo maior); conta no montar_layouts.desliza_trecho
MAIORES = {"L09": "L09G", "L15": "L15G"}
# jeitos de mostrar que existem em TODO padrão, atual e novo (Amanda, 2026-11-18): o Topo mesclado (era só do padrão amanda)
SEMPRE = ("LTM", "LTD")   # + Tela dividida (Amanda, 2026-11-18)


# ---- grossura e itálico da fonte por vídeo (Amanda, 2026-11-16) ------------------------------------------------------
# Aba Escolhas, "Grossura da fonte" (logo depois da Fonte, em todo padrão): − e + mudam a grossura de 100 em 100 a partir
# da do padrão, só até onde o ARQUIVO da fonte tem (fonte variável: a faixa dela; fonte de uma grossura só: fica nela);
# e o itálico liga/desliga. projeto.json -> "fonte_peso_delta" (múltiplo de 100; sem a chave = 0) e "fonte_italico"
# (true/false; sem a chave = como o padrão). Todos os pesos de texto do padrão (legenda, título, gancho, palavras-chave)
# andam juntos, cada um preso à faixa da fonte, então a hierarquia do padrão continua. Itálico: se a fonte tem a irmã
# (InstrumentSerif-Italic ↔ -Regular) usa ela; senão o motor faz uma cópia inclinada da fonte (fonte_estatica), a mesma
# no vídeo, no storyboard, no Ajuste fino, na prévia e no CapCut. Tirar o itálico de uma fonte que só existe itálica
# não dá: a página mostra o botão apagado.
PESO_PASSO = 100
PESO_NOMES = {100: "Fininha", 200: "Extraleve", 300: "Leve", 400: "Normal", 500: "Média", 600: "Seminegrito",
              700: "Negrito", 800: "Extranegrito", 900: "Preta"}
INCLINACAO_GRAUS = 14.04    # = o itálico que o navegador faz sozinho (inclinação 1/4): a prévia e o vídeo iguais
_FAIXAS = {}


def faixa_fonte(arq):
    """{"min", "max", "padrao", "italico", "variavel"} de um arquivo de fonte (lido do próprio arquivo)."""
    if not arq or not os.path.isfile(arq):
        return {"min": 400, "max": 400, "padrao": 400, "italico": False, "variavel": False}
    ch = (arq, os.path.getmtime(arq))
    if ch in _FAIXAS:
        return _FAIXAS[ch]
    from fontTools.ttLib import TTFont
    f = TTFont(arq, lazy=True)
    w = int(f["OS/2"].usWeightClass or 400)
    r = {"min": w, "max": w, "padrao": w, "variavel": False,
         "italico": bool(f["OS/2"].fsSelection & 1) or bool(f["post"].italicAngle) or "italic" in os.path.basename(arq).lower()}
    if "fvar" in f:
        for ax in f["fvar"].axes:
            if ax.axisTag == "wght":
                r.update(min=int(ax.minValue), max=int(ax.maxValue), padrao=int(ax.defaultValue), variavel=True)
    f.close()
    _FAIXAS[ch] = r
    return r


_NOMES_PESO = r"(?i)[\s_-]*(hairline|thin|extra ?light|ultra ?light|light|book|regular|normal|medium|semi ?bold|demi ?bold|extra ?bold|ultra ?bold|bold|heavy|black|extra ?black|ultra ?black|italic|oblique)\b"
_FAMS = {}


def sem_peso_no_fim(nm):
    """o nome da família pra mostrar: tira só as palavras de grossura e estilo do FIM ("Montserrat ExtraBold Italic" ->
    "Montserrat"); no meio elas são parte do nome ("Shadows Into Light Two" fica inteiro: Amanda, 2026-11-27)."""
    import re as _re
    nm = (nm or "").strip()
    fim = _re.compile(_NOMES_PESO.replace("(?i)", "", 1) + r"\s*$", _re.I)
    while True:
        novo = fim.sub("", nm).strip()
        if novo == nm or not novo:
            return nm
        nm = novo


def nome_familia(arq):
    """nome da família de um arquivo de fonte, sem a grossura e o estilo ("Helvetica Now Display" pro ExtraBold)."""
    import re as _re
    ch = (arq, os.path.getmtime(arq))
    if ch in _FAMS:
        return _FAMS[ch]
    from fontTools.ttLib import TTFont
    try:
        f = TTFont(arq, lazy=True)
        nm = f["name"].getDebugName(16) or f["name"].getDebugName(1) or ""
        f.close()
    except Exception:
        nm = ""
    nm = _re.sub(_NOMES_PESO, "", nm).strip().lower()
    _FAMS[ch] = nm
    return nm


def pastas_fontes(arq):
    """onde procurar os outros arquivos da família: a pasta da própria fonte e as pastas de fontes das marcas (onde
    ficam as grossuras que ela manda pelo cartão "Grossura da fonte")."""
    import glob
    out = [os.path.dirname(arq)]
    for raiz_m in sorted(glob.glob(os.path.join(RAIZ, "marcas", "*", "fontes"))):
        for d, subs, _ in os.walk(raiz_m):       # o pacote enviado fica numa pasta própria (fontes/<família>/)
            subs[:] = sorted(x for x in subs if not x.startswith((".", "__")))
            if os.path.abspath(d) not in map(os.path.abspath, out):
                out.append(d)
    return out


def familia_fonte(arq, italico=None):
    """{peso: arquivo} dos arquivos de uma grossura só da mesma família, no estilo pedido (None = o do próprio arquivo):
    Helvetica Now Display Regular 400, Bold 700, ExtraBold 800... (Amanda, 2026-11-16: "as grossuras do pacote da
    fonte"). Fonte variável: {} (as grossuras estão dentro do próprio arquivo). Mesmo peso em dois lugares: vale o da
    pasta da fonte."""
    if not arq or not os.path.isfile(arq):
        return {}
    fx = faixa_fonte(arq)
    if fx["variavel"]:
        return {}
    it = fx["italico"] if italico is None else bool(italico)
    fam = nome_familia(arq)
    out = {fx["padrao"]: arq} if it == fx["italico"] else {}
    if not fam:
        return out
    for d in pastas_fontes(arq):
        try:
            nomes = sorted(os.listdir(d))
        except OSError:
            continue
        for n in nomes:
            f = os.path.join(d, n)
            if n.startswith(".") or not n.lower().endswith((".ttf", ".otf")) or os.path.abspath(f) == os.path.abspath(arq):
                continue
            try:
                ff = faixa_fonte(f)
                if ff["variavel"] or ff["italico"] != it or nome_familia(f) != fam:
                    continue
            except Exception:
                continue
            out.setdefault(ff["padrao"], f)
    return out


SINT_MENOS, SINT_MAIS = 200, 300     # quanto o motor afina/engrossa além das grossuras que têm arquivo
SINT_EM_POR_100 = 0.018              # cada 100 de grossura = traço 1,8% do quadrado da letra mais grosso (medido Regular→Bold)


def _tem_glyf(arq):
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(arq, lazy=True)
        r = "glyf" in f
        f.close()
        return r
    except Exception:
        return False


def faixa_familia(arq):
    """faixa_fonte + "pesos" (None = de 100 em 100 entre min e max) + "reais" (as grossuras com arquivo).
    Fonte variável: a faixa do arquivo. Fonte de arquivos .ttf (Amanda, 2026-11-16: "a Instrument eu sei que você pode
    mexer"): vai de 100 em 100; a grossura que não tem arquivo o motor faz engrossando ou afinando o traço do arquivo
    mais perto (fonte_sintetica). .otf (CFF): só as grossuras com arquivo."""
    fx = dict(faixa_fonte(arq))
    if fx["variavel"]:
        fx.update(pesos=None, reais=None, sintetica=False)
        return fx
    fam = familia_fonte(arq) or {fx["padrao"]: arq}
    fx["reais"] = sorted(fam)
    if all(_tem_glyf(f) for f in fam.values()):
        fx.update(min=max(100, min(fam) - SINT_MENOS), max=min(900, max(fam) + SINT_MAIS), pesos=None, sintetica=True)
    else:
        fx.update(min=min(fam), max=max(fam), pesos=sorted(fam), sintetica=False)
    return fx


def alinhar_metricas(arq, ref, pasta=None):
    """cópia de `arq` com as medidas de linha (ascendente, descendente, entrelinha) de `ref`: arquivos da mesma família
    baixados de lugares diferentes às vezes vêm com medidas diferentes (a Helvetica Now Display Regular dela e a ExtraBold
    do padrão), e a legenda subiria ou desceria ao trocar a grossura. Igual: devolve o próprio arquivo."""
    import tempfile
    from fontTools.ttLib import TTFont
    a, r = TTFont(arq, lazy=True), TTFont(ref, lazy=True)
    campos_h = ("ascent", "descent", "lineGap")
    campos_o = ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent")
    esc = a["head"].unitsPerEm / r["head"].unitsPerEm
    igual = (all(round(getattr(r["hhea"], c) * esc) == getattr(a["hhea"], c) for c in campos_h)
             and all(round(getattr(r["OS/2"], c) * esc) == getattr(a["OS/2"], c) for c in campos_o)
             and (r["OS/2"].fsSelection & 128) == (a["OS/2"].fsSelection & 128))
    a.close(); r.close()
    if igual:
        return arq
    pasta = pasta or os.path.join(tempfile.gettempdir(), "ve-fontes")
    os.makedirs(pasta, exist_ok=True)
    out = os.path.join(pasta, f"{os.path.splitext(os.path.basename(arq))[0]}-linha-{int(os.path.getmtime(arq))}-{int(os.path.getmtime(ref))}.ttf")
    if os.path.isfile(out):
        return out
    a, r = TTFont(arq), TTFont(ref)
    for c in campos_h:
        setattr(a["hhea"], c, round(getattr(r["hhea"], c) * esc))
    for c in campos_o:
        setattr(a["OS/2"], c, round(getattr(r["OS/2"], c) * esc))
    a["OS/2"].fsSelection = (a["OS/2"].fsSelection & ~128) | (r["OS/2"].fsSelection & 128)
    a.save(out + ".parte")
    os.replace(out + ".parte", out)
    return out


def fonte_sintetica(arq, delta, pasta=None):
    """cópia da fonte com o traço mais grosso (delta > 0) ou mais fino (delta < 0), em grossuras de 100: cada ponto do
    contorno anda pra fora (ou pra dentro) da letra, na bissetriz das duas arestas vizinhas — o mesmo jeito do
    FT_Outline_Embolden do FreeType. A letra fica mais larga do mesmo tanto (o avanço cresce e ela anda meio traço pra
    direita), como uma fonte Bold de verdade. Só TrueType (glyf)."""
    import math, tempfile
    from fontTools.ttLib import TTFont
    if not delta:
        return arq
    pasta = pasta or os.path.join(tempfile.gettempdir(), "ve-fontes")
    os.makedirs(pasta, exist_ok=True)
    fx = faixa_fonte(arq)
    alvo = fx["padrao"] + int(delta)
    out = os.path.join(pasta, f"{os.path.splitext(os.path.basename(arq))[0]}-sint{alvo}-{int(os.path.getmtime(arq))}.ttf")
    if os.path.isfile(out):
        return out
    f = TTFont(arq)
    if "glyf" not in f:
        return arq
    upm = f["head"].unitsPerEm
    forca = SINT_EM_POR_100 * upm * delta / 100.0          # quanto o traço cresce no total (metade de cada lado)
    meio = forca / 2.0
    glyf, hmtx = f["glyf"], f["hmtx"]
    for nome in f.getGlyphOrder():
        g = glyf[nome]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        co = g.coordinates
        fins = g.endPtsOfContours
        novos = list(co)
        # de que lado do contorno fica a tinta: um lado só pra letra inteira (o furo do "o" anda pra dentro do furo).
        # TrueType: a tinta à direita (contorno de fora no sentido horário); fonte convertida de .otf pode ser o contrário.
        tot, ini = 0, 0
        for fim in fins:
            pts = [co[i] for i in range(ini, fim + 1)]
            tot += sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
            ini = fim + 1
        sinal = 1 if tot > 0 else -1                     # tinta à esquerda (anti-horário) = 1
        ini = 0
        for fim in fins:
            pts = [co[i] for i in range(ini, fim + 1)]
            n = len(pts)
            if n >= 3:
                for i in range(n):
                    x0, y0 = pts[i - 1]; x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                    a = (x1 - x0, y1 - y0); b = (x2 - x1, y2 - y1)
                    la, lb = math.hypot(*a), math.hypot(*b)
                    if la < 1e-6 or lb < 1e-6:
                        continue
                    na = (a[1] / la * sinal, -a[0] / la * sinal)    # normal pra fora da tinta
                    nb = (b[1] / lb * sinal, -b[0] / lb * sinal)
                    q = 1 + na[0] * nb[0] + na[1] * nb[1]
                    q = max(q, 0.35)                                   # canto muito fechado: sem bico
                    dx, dy = (na[0] + nb[0]) * meio / q, (na[1] + nb[1]) * meio / q
                    novos[ini + i] = (int(round(x1 + dx + meio)), int(round(y1 + dy)))
            ini = fim + 1
        for i, c in enumerate(novos):
            co[i] = c
        if hasattr(g, "program"):
            from fontTools.ttLib.tables import ttProgram
            g.program = ttProgram.Program()
            g.program.fromBytecode(b"")
    for nome, (adv, lsb) in list(hmtx.metrics.items()):
        hmtx.metrics[nome] = (max(0, int(round(adv + forca))), lsb)
    for t in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
        if t in f:
            del f[t]
    f["OS/2"].usWeightClass = max(1, min(1000, alvo))
    sufixo = f" {alvo}"
    for rec in f["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = str(rec.toUnicode()) + sufixo
        elif rec.nameID == 6:
            rec.string = (str(rec.toUnicode()) + sufixo).replace(" ", "")
    f.save(out + ".parte")
    os.replace(out + ".parte", out)
    return out


def prender_peso(w, fx, rumo=0):
    """o peso w preso ao que a fonte tem: fonte variável = dentro da faixa; família de arquivos = o peso que existe mais
    perto (empate: pro lado de `rumo`, o sinal do delta)."""
    w = max(fx["min"], min(fx["max"], int(w)))
    ps = fx.get("pesos")
    if not ps:
        return w
    return min(ps, key=lambda p: (abs(p - w), -(p - w) * (1 if rumo >= 0 else -1)))


def arquivo_peso(arq, peso=None, inclinar=False, pasta=None):
    """o arquivo da fonte pra uma grossura: o da família com esse peso (ou o próprio arquivo, variável) e, com inclinar,
    a cópia inclinada pelo motor."""
    fx = faixa_familia(arq)
    if peso and not fx["variavel"]:
        fam = familia_fonte(arq) or {fx["padrao"]: arq}
        w = prender_peso(peso, fx)
        r = min(fam, key=lambda p: (abs(p - w), -p))       # o arquivo de verdade mais perto (empate: o mais grosso)
        base, arq = arq, fam[r]
        if arq != base:
            arq = alinhar_metricas(arq, base, pasta)          # a mesma altura de linha do arquivo do padrão
        if w != r and fx.get("sintetica"):
            arq = fonte_sintetica(arq, w - r, pasta)        # a grossura sem arquivo: feita pelo motor
    return fonte_estatica(arq, peso, True, pasta) if inclinar else arq


def fonte_irma(arq, italico):
    """a mesma fonte no outro estilo, na mesma pasta (InstrumentSerif-Italic.ttf ↔ InstrumentSerif-Regular.ttf,
    PlayfairDisplay-Variable.ttf ↔ PlayfairDisplay-Italic-Variable.ttf), ou None."""
    import re as _re
    if not arq:
        return None
    pasta, nome = os.path.split(arq)
    base, ext = os.path.splitext(nome)
    if italico:
        cands = [_re.sub(r"(?i)-?regular", "-Italic", base), _re.sub(r"(?i)-variable", "-Italic-Variable", base), base + "-Italic"]
    else:
        cands = [_re.sub(r"(?i)-?italic", "-Regular", base), _re.sub(r"(?i)-?italic", "", base)]
    for c in cands:
        f = os.path.join(pasta, c + ext)
        if c != base and os.path.isfile(f) and faixa_fonte(f)["italico"] == bool(italico):
            return f
    fam = familia_fonte(arq, bool(italico))       # família de arquivos: o outro estilo na grossura mais perto
    if fam and faixa_fonte(arq)["italico"] != bool(italico):
        w = faixa_fonte(arq)["padrao"]
        return fam[min(fam, key=lambda p: abs(p - w))]
    return None


def opcoes_fonte(arq):
    """o que a página pode oferecer pra esta fonte: faixa de grossura e se dá pra ligar/desligar o itálico."""
    fx = faixa_familia(arq)
    return {"min": fx["min"], "max": fx["max"], "pesos": fx["pesos"], "reais": fx.get("reais"), "sintetica": fx.get("sintetica"), "italico": fx["italico"],
            "pode_italico": True, "pode_normal": (not fx["italico"]) or bool(fonte_irma(arq, False)),
            "irma_italico": fonte_irma(arq, True), "irma_normal": fonte_irma(arq, False)}


def resolver_fonte(base, italico):
    """(arquivo, inclinar) da fonte com o itálico escolhido: None = como a fonte é; a irmã no outro estilo quando existe;
    sem irmã, itálico pedido = inclinada pelo motor; normal pedido numa fonte só itálica = fica como é."""
    fx = faixa_fonte(base)
    if italico is None or bool(italico) == fx["italico"]:
        return base, False
    irma = fonte_irma(base, bool(italico))
    if irma:
        return irma, False
    return base, bool(italico)


def passo_peso(v):
    try:
        return int(round(float(v) / PESO_PASSO)) * PESO_PASSO
    except (TypeError, ValueError):
        return 0


def ajustar_pesos(S, delta, fx):
    """cópia do padrão com cada peso de texto + delta, preso à faixa da fonte (fx = faixa_fonte). delta 0 e faixa que
    já cabe: o mesmo dict."""
    import copy
    S = copy.deepcopy(S)
    lim = lambda w: prender_peso(int(w) + delta, fx, delta)     # família de arquivos: o peso que existe mais perto

    def anda(d, chaves):
        if isinstance(d, dict):
            for k in chaves:
                if isinstance(d.get(k), (int, float)) and not isinstance(d.get(k), bool):
                    d[k] = lim(d[k])
    base = (S.get("fonte") or {}).get("peso")
    if base is not None:
        S["fonte"]["peso"] = lim(base)
    leg = S.get("legenda")
    anda(leg, ("peso",))
    if isinstance(leg, dict):
        anda(leg.get("composta"), ("peso",))
        for v in (leg.get("variacoes") or {}).values():
            anda(v, ("peso",))
    anda(S.get("titulo"), ("peso", "subtitulo_peso"))
    anda((S.get("textos") or {}).get("gancho"), ("peso",))
    anda(S.get("palavras_chave"), ("peso",))
    return S


def fonte_estatica(arq, peso=None, inclinar=False, pasta=None):
    """um arquivo de fonte com uma grossura só (fonte variável -> o peso pedido) e, com inclinar, inclinada
    INCLINACAO_GRAUS (itálico feito pelo motor, pra fonte sem a irmã itálica). Guardado em `pasta` (cache).
    Fonte que não é TrueType (CFF/.otf) não inclina: devolve o arquivo como está."""
    import math, tempfile
    from fontTools.ttLib import TTFont
    pasta = pasta or os.path.join(tempfile.gettempdir(), "ve-fontes")
    os.makedirs(pasta, exist_ok=True)
    fx = faixa_fonte(arq)
    peso = max(fx["min"], min(fx["max"], int(peso))) if peso else fx["padrao"]
    if not inclinar and not fx["variavel"]:
        return arq
    nome = f"{os.path.splitext(os.path.basename(arq))[0]}-{peso}{'-inclinada' if inclinar else ''}-{int(os.path.getmtime(arq))}.ttf"
    out = os.path.join(pasta, nome)
    if os.path.isfile(out):
        return out
    f = TTFont(arq)
    if inclinar and "glyf" not in f:
        return arq
    if "fvar" in f:
        from fontTools.varLib import instancer
        eixos = {a.axisTag: a.defaultValue for a in f["fvar"].axes}
        eixos["wght"] = float(peso)
        f = instancer.instantiateVariableFont(f, eixos)
    if inclinar:
        k = math.tan(math.radians(INCLINACAO_GRAUS))
        glyf = f["glyf"]
        for g in [glyf[n] for n in f.getGlyphOrder()]:
            if g.isComposite():
                for c in g.components:
                    c.x = int(round(c.x + k * c.y))
            elif g.numberOfContours > 0:
                co = g.coordinates
                for i in range(len(co)):
                    x, y = co[i]
                    co[i] = (int(round(x + k * y)), y)
                if hasattr(g, "program"):
                    from fontTools.ttLib.tables import ttProgram
                    g.program = ttProgram.Program()
                    g.program.fromBytecode(b"")
        for t in ("fpgm", "prep", "cvt "):
            if t in f:
                del f[t]
        f["post"].italicAngle = -float(INCLINACAO_GRAUS)
        f["head"].macStyle |= 2
        f["OS/2"].fsSelection = (f["OS/2"].fsSelection | 1) & ~(1 << 6)
    # nome próprio (o CapCut e o navegador não confundem com a fonte instalada)
    sufixo = f" {peso}" + (" Inclinada" if inclinar else "")
    for rec in f["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = str(rec.toUnicode()) + sufixo
        elif rec.nameID == 6:
            rec.string = (str(rec.toUnicode()) + sufixo).replace(" ", "")
    f.save(out + ".parte")
    os.replace(out + ".parte", out)
    return out


# ---- gravação em partes (Amanda, 2026-11-25: vários vídeos gravados separados viram um só) ------------------------------
# projeto.json -> "brutos": [1ª, 2ª, …] em brutos/, na ordem. O tempo da gravação é um arquivo emendado no outro, cada um
# pela duração dele (a mesma conta do cortes.py). Quem lê o som pelo tempo da gravação (energia.py, cortar_pausas.py) usa
# o som emendado; a transcrição junta as palavras de cada parte (transcrever.py ... bruto).
def partes_da_gravacao(p):
    """os arquivos da gravação, na ordem: as partes ou o bruto sozinho."""
    return [os.path.join(RAIZ, "brutos", b) for b in (p.get("brutos") or [p.get("bruto") or ""])]


def duracao_arquivo(arq):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def som_da_gravacao(P, arq):
    """o arquivo que o energia.py e o cortar_pausas.py leem: com partes, o som emendado (cache/bruto_audio.wav, feito
    uma vez e refeito se as partes mudarem; cada parte com a duração exata dela); sem partes, o próprio arq."""
    import subprocess
    bs = P.p.get("brutos") or []
    if len(bs) < 2 or (os.path.exists(arq) and os.path.basename(arq) not in bs):
        return arq
    arqs = partes_da_gravacao(P.p)
    out, marca = P.path("cache", "bruto_audio.wav"), P.path("cache", "bruto_audio.partes")
    chave = json.dumps([[os.path.basename(a), os.path.getsize(a)] for a in arqs])
    if os.path.exists(out) and os.path.exists(marca) and open(marca, encoding="utf-8").read() == chave:
        return out
    os.makedirs(P.path("cache"), exist_ok=True)
    ent, fil = [], ""
    for k, a in enumerate(arqs):
        ent += ["-i", a]
        fil += f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=0:{duracao_arquivo(a):.6f}[a{k}];"
    fil += "".join(f"[a{k}]" for k in range(len(arqs))) + f"concat=n={len(arqs)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", fil, "-map", "[a]", out], check=True)
    open(marca, "w", encoding="utf-8").write(chave)
    return out


class Projeto:
    def __init__(self, pasta):
        self.dir = os.path.abspath(pasta)
        self.p = json.load(open(self.path("projeto.json"), encoding="utf-8"))
        self.padrao_dir = os.path.join(RAIZ, "padroes", self.p["padrao"])
        self.marca_dir = os.path.join(RAIZ, "marcas", self.p["marca"])
        fixo = os.environ.get("VE_PADRAO_FIXO")
        self.S = json.load(open(fixo or os.path.join(self.padrao_dir, "padrao.json"), encoding="utf-8"))
        if tem_palavras_destaque(self.S) and not self.S.get("palavras_chave"):    # estilo novo de cartão: as de fábrica
            self.S["palavras_chave"] = palavras_chave_de(self.S)
        if efeitos_legenda(self.S)["glow"] and isinstance(self.S.get("legenda"), dict) and not self.S["legenda"].get("glow"):
            self.S["legenda"]["glow"] = GLOW_UNIVERSAL       # glow em todo estilo de cartão (2026-11-19)
        # Estilo de legenda DENTRO do padrão (padrão basico, Amanda 2026-11-13): o padrão que tem legenda.variacoes oferece
        # as suas variações nas Escolhas; projeto.json -> "legenda_estilo" (sem escolha: legenda.estilo_padrao). A variação
        # só troca os valores que ela define (ex.: linhas_max = 1). Padrão sem "variacoes" não muda nada.
        leg = self.S.get("legenda") or {}
        if leg.get("variacoes"):
            # VE_LEGENDA_ESTILO: o servidor pede os blocos de um estilo de legenda pro celular das Escolhas (2026-11-19)
            estilo = os.environ.get("VE_LEGENDA_ESTILO") or self.p.get("legenda_estilo") or leg.get("estilo_padrao")
            estilo = (leg.get("estilos_apelidos") or {}).get(estilo, estilo)
            if estilo in leg["variacoes"]:
                leg.update({k: v for k, v in leg["variacoes"][estilo].items() if k not in ("texto", "explica", "_sobre")})
        # Tamanho da legenda escolhido nas Escolhas (Amanda, 2026-11-14): PORTA ÚNICA — todo o motor lê o padrão por aqui,
        # então montagem, storyboard, preview, conferência, Ajuste fino e CapCut usam o mesmo tamanho. Só a proporção muda.
        self.S = escalar_legenda(self.S, self.p.get("legenda_escala"))
        # Cantos das fotos e vídeos escolhidos nas Escolhas (Amanda, 2026-11-17): a mesma porta única.
        self.S = aplicar_bordas(self.S, self.p.get("bordas"))
        # Grossura e itálico escolhidos nas Escolhas (Amanda, 2026-11-16): a mesma porta única. A fonte do vídeo pode virar
        # a irmã (itálico/normal); os pesos andam junto com o delta, presos à faixa da fonte que fica.
        self._fonte_base = self._arquivo_base()
        self._fonte_final, self.fonte_inclinar = resolver_fonte(self._fonte_base, self.p.get("fonte_italico"))
        delta = passo_peso(self.p.get("fonte_peso_delta"))
        fx = faixa_familia(self._fonte_final)
        if delta or self.p.get("fonte_italico") is not None or self.p.get("fonte_marca"):
            self.S = ajustar_pesos(self.S, delta, fx)
        # caixa escolhida (Detalhes da fonte, 2026-11-18): as regras de caixa do padrão saem — o texto já vem na caixa
        # dela (aplicar_caixa), e nenhum gerador muda de novo
        self.caixa = self.p.get("fonte_caixa") if self.p.get("fonte_caixa") in CAIXAS else None
        if self.caixa:
            import copy as _c
            self.S = _c.deepcopy(self.S)
            for k in ("legenda", "titulo"):
                if isinstance(self.S.get(k), dict):
                    self.S[k]["maiusculas"] = False
                    self.S[k]["minusculas"] = False
        self.M = json.load(open(os.path.join(self.marca_dir, "marca.json"), encoding="utf-8"))

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def padrao(self, *p):
        return os.path.join(self.padrao_dir, *p)

    def marca(self, *p):
        return os.path.join(self.marca_dir, *p)

    @property
    def assets(self):
        return self.path("composicao", "assets")

    def edicao(self):
        return json.load(open(self.path("edicao.json"), encoding="utf-8"))

    def lut(self):
        g = self.p.get("grading")
        # "marca" = cor da marca do editor antigo dos clientes (a cor agora é o filtro do vídeo): ignorada; arquivo que
        # sumiu também (igual no editor das clientes; revisão de 2026-11-23)
        if not g or g == "marca" or not os.path.isfile(os.path.join(RAIZ, g)):
            return None
        return os.path.join(RAIZ, g)

    def filtro(self):
        """cadeia ffmpeg do filtro escolhido pro vídeo inteiro (projeto.json -> "filtro": id da lista do padrão,
        padrao.json -> "filtros"); sem filtro escolhido, a LUT antiga do "grading" (vídeos de antes dos filtros).
        Devolve "" quando é o original."""
        fid = self.p.get("filtro")
        lista = {f["id"]: f for f in (self.S.get("filtros") or {}).get("lista", [])}
        if fid and fid in lista:
            ff = lista[fid].get("ffmpeg") or ""
            return ff.replace("{RAIZ}", RAIZ.replace("\\", "/"))
        return f"lut3d='{self.lut()}'" if self.lut() else ""

    def fonte_video(self):
        """fonte da legenda e do gancho deste vídeo: a da marca escolhida na aba Escolhas (projeto.json ->
        "fonte_marca": "fontes/<arquivo>" dentro de marcas/<marca>/), ou a do padrão. Devolve (caminho, é_da_marca)."""
        fm = arquivo_fonte_escolhida(self.p.get("fonte_marca"), self.marca_dir)
        return getattr(self, "_fonte_final", None) or self._arquivo_base(), bool(fm)

    def _arquivo_base(self):
        return arquivo_fonte_escolhida(self.p.get("fonte_marca"), self.marca_dir) or self.padrao(self.S["fonte"]["arquivo"])

    def fonte_peso(self, peso=None):
        """o arquivo da fonte do vídeo pra um peso: o próprio arquivo (o navegador e o PIL escolhem o peso da fonte
        variável), ou, com o itálico feito pelo motor, uma cópia inclinada naquele peso (cache/fontes/)."""
        arq, _ = self.fonte_video()
        return arquivo_peso(arq, peso, self.fonte_inclinar, self.path("cache", "fontes"))

    @property
    def por_peso(self):
        """a fonte do vídeo precisa de um arquivo por grossura (família de arquivos ou itálico feito pelo motor)."""
        return bool(self.fonte_inclinar or not faixa_fonte(self.fonte_video()[0])["variavel"])

    def faces_css(self, pesos, pasta, familia="Padrao", prefixo="assets/fonts/"):
        """@font-face da fonte do vídeo: um arquivo com a faixa toda, ou um por grossura usada (copiados pra `pasta`)."""
        import shutil
        arq = self.fonte_video()[0]
        if not self.por_peso:
            shutil.copy2(arq, os.path.join(pasta, os.path.basename(arq)))
            return f'@font-face {{ font-family: "{familia}"; src: url("{prefixo}{os.path.basename(arq)}"); font-weight: {self.faixa_peso()}; }}'
        out = []
        for w in sorted({int(x) for x in pesos if x}):
            f = self.fonte_peso(w)
            shutil.copy2(f, os.path.join(pasta, os.path.basename(f)))
            out.append(f'@font-face {{ font-family: "{familia}"; src: url("{prefixo}{os.path.basename(f)}"); font-weight: {w}; }}')
        return "\n".join(out)

    def faixa_peso(self):
        """faixa de grossura da fonte do vídeo, como o @font-face pede ("100 900" ou "800")."""
        fx = faixa_fonte(self.fonte_video()[0])
        return f'{fx["min"]} {fx["max"]}' if fx["min"] != fx["max"] else str(fx["min"])

    def cores_video(self):
        """cores deste vídeo escolhidas na aba Escolhas (projeto.json -> "cores": {"texto": "#hex", "destaque": "#hex"},
        da paleta da marca). texto = legenda e gancho; destaque = palavras grandes/palavras-chave, etiquetas.
        Sem escolha: o texto do padrão (cor_texto, ou branco) e o destaque igual ao texto."""
        c = self.p.get("cores") or {}
        texto = c.get("texto") or self.S.get("cor_texto") or "#ffffff"
        return {"texto": texto, "destaque": c.get("destaque") or texto, "escolhido": bool(c)}

    def fundo_mesclado(self):
        cfg = dict(self.S["fundo_mesclado"])
        cfg.update(self.edicao().get("fundo_mesclado_ajuste", {}))
        return cfg

    def zoom(self):
        z = dict(self.S["zoom"])
        z.update({k: v for k, v in self.edicao().get("zoom", {}).items() if k != "trechos"})
        z["trechos"] = self.edicao().get("zoom", {}).get("trechos", [])
        return z


def e_thumb_youtube(o):
    """opção do midias.json que é a thumbnail de um vídeo do YouTube (foto 16:9 com título escrito): nunca é cortada
    (Amanda, 2026-11-11) — entra inteira; no celular (layout com moldura) vira o layout de padrao.json -> thumbnail_youtube."""
    if not isinstance(o, dict):
        return False
    if o.get("thumb_youtube"):
        return True
    alvo = (o.get("link") or "") + " " + (o.get("url") or "") + " " + (o.get("thumb") or "")
    return o.get("tipo") == "imagem" and any(k in alvo for k in ("youtube.com", "youtu.be", "ytimg.com"))


# Área segura do celular — REGRA UNIVERSAL de legendas e títulos (Amanda, 2026-11-14: "deve ser uma regra universal das
# legendas e títulos para a visualização 'Ver como no Instagram'. EM TUDO"). Vale pra TODO padrão, e nenhum padrão muda
# estas margens de texto (tela_segura ignora o "tela" do padrão pra elas). O vídeo é entregue em 9:16 (1080x1920).
# MEDIDO nos prints dela (vídeo da galeria × o mesmo vídeo no Instagram, 2026-11-14): no Instagram o vídeo é ampliado 1,11×,
# vai do topo da tela até a barra de baixo (sem cortar em cima nem embaixo) e perde 5,0% de cada lateral (IG_CORTE_LADO).
# As medidas valem pras 3 telas (grade do perfil, Explorar, aberto pelo direct): pior caso de cada lado, em fração do VÍDEO:
# - seguro_topo 0,12: seta/"+", "Reels Amigos" e foto+nome de quem mandou no direct vão até 11,8%
# - seguro_esquerda 0,084: onde começam o @ e o texto do post
# - icones_topo 0,507: o coração (1º ícone) começa a 52,7% (perfil e direct; no Explorar, 55%), menos 2% de folga
# - seguro_direita 0,837: a coluna de ícones começa a 85,7%, menos 2% de folga (do coração pra baixo)
# - seguro_direita_alto 0,916: acima do coração, o espelho da esquerda
# - seguro_base 0,892 com folga_base_texto 0,01: o texto termina a 88,2%, logo acima da foto e do nome do perfil (89,2% no
#   Explorar, o mais alto). Ela escolheu ir até quase encostar no nome (2026-11-14), sabendo que as pílulas que o Instagram
#   mostra só às vezes ("Feito com o Edits", busca sugerida, local, quem repostou, ~80–88%) podem ficar por cima.
# - midia_esquerda/midia_direita 0,09/0,91: foto, print e vídeo à frente, centrados; na tela sobram ~4,5% de cada lado.
#   Podem passar um pouco por baixo da coluna de ícones; legenda e título NUNCA (seguro_esquerda/seguro_direita).
AREA_SEGURA = {"seguro_topo": 0.12, "seguro_base": 0.892, "seguro_esquerda": 0.084, "seguro_direita": 0.837, "folga_rosto": 0.02,
               "folga_base_texto": 0.01, "midia_esquerda": 0.09, "midia_direita": 0.91,
               "icones_topo": 0.507, "seguro_direita_alto": 0.916}
IG_CORTE_LADO = 0.05     # o Instagram corta 5% de cada lateral do vídeo (medido, 2026-11-14)
IG_VIDEO_ALTURA = 0.911  # na tela do celular (923×2000), o vídeo ocupa 91,1% da altura; embaixo, a barra do Instagram
# margens de texto: universais, nenhum padrão muda (Amanda, 2026-11-14)
TEXTO_UNIVERSAL = ("seguro_topo", "seguro_base", "seguro_esquerda", "seguro_direita", "icones_topo", "seguro_direita_alto",
                   "folga_base_texto")


def tela_segura(S):
    """área segura do vídeo: a do editor (AREA_SEGURA). As margens de texto são universais (nenhum padrão muda); o padrão só
    pode apertar as margens das mídias e mudar a folga do rosto."""
    t = dict(AREA_SEGURA)
    p = {k: v for k, v in ((S or {}).get("tela") or {}).items() if k not in TEXTO_UNIVERSAL}   # texto: regra universal
    for k in ("midia_esquerda",):
        if k in p:
            t[k] = max(t[k], p[k])
    for k in ("midia_direita",):
        if k in p:
            t[k] = min(t[k], p[k])
    if "folga_rosto" in p:
        t["folga_rosto"] = p["folga_rosto"]
    return t


def passos_montagem(S, E):
    """os programas que remontam o vídeo, na ordem, conforme o padrão (porta única: preview, Ajuste fino, conferência,
    restauração). Padrão narrado (produzido): plano das trocas + vídeo das imagens + composição; com layouts
    (amanda-dinamico): montar_layouts + gerar; os antigos (amanda, topo-livre, basico): compor_camadas + gerar.
    alex-cooper-video, 2026-11-16: o preview chamava o montar_layouts.py num padrão narrado e quebrava."""
    if (S or {}).get("modo") == "narrado":
        return ["narrado.py", "montar_narrado.py", "gerar.py"]
    if (S or {}).get("modo") == "caderno":      # Tutorial Caderno (2026-12-02): a música (som.py) e a folha com o quadro dela (gerar.py)
        return (["som.py"] if precisa_som(E) else []) + ["gerar.py"]
    if (S or {}).get("layouts") and "trechos" in (E or {}):
        return ["zooms_dinamicos.py", "montar_layouts.py", "gerar.py"]   # "Sem zoom" (2026-11-29): antes da montagem
    return passos_cartoes(S, E)


def passos_cartoes(S, E, pasta=None):
    """padrões de cartões: o vídeo-base (compor_camadas: fundo mesclado/texto atrás, ou o próprio vídeo cortado — sem
    ele, depois de um filtro ou dos respiros o storyboard e o preview ficavam com a cor e os cortes velhos; auditoria
    2026-11-17), os momentos montados à parte (se algum cartão pede, ou pra apagar os velhos), o som (se tem música ou
    efeitos, ou pra apagar o velho) e a composição. Cada passo pula sozinho quando nada dele mudou."""
    tem = lambda r: bool(pasta) and os.path.exists(os.path.join(pasta, r))
    # zooms dinâmicos (2026-11-19, cartão nas Escolhas): o planejador grava/tira os cortes com zoom antes de tudo
    return (["zooms_dinamicos.py", "compor_camadas.py"] + (["montar_layouts.py"] if precisa_momentos(S, E) or tem("cache/momentos.json") else [])
            + (["som.py"] if precisa_som(E) or tem("cache/som.json") else []) + ["gerar.py"])


def precisa_som(E):
    return bool(((E or {}).get("musica") or {}).get("confirmada") or (E or {}).get("efeitos_sonoros")
                or any(isinstance(c, dict) and c.get("som") for c in (E or {}).get("cards") or []))   # som de um vídeo (2026-11-18)


# FONTES DO SISTEMA (Amanda, 2026-11-18): sempre no cartão Fonte das Escolhas, em todo padrão, além da do padrão e das
# que ela enviou (essas ficam na marca). Arquivos livres (OFL) em motor/fontes/, que viaja com o pacote. A escolha fica
# em projeto.json -> "fonte_marca" = "sistema/<arquivo>" (as da marca: "fontes/<arquivo>"); porta única: arquivo_fonte_escolhida.
FONTES_SISTEMA_DIR = os.path.join(RAIZ, "motor", "fontes")
FONTES_SISTEMA = [("Montserrat", "Montserrat-Variable.ttf"), ("TikTok Sans", "TikTokSans-Variable.ttf"),
                  ("Instrument Serif", "InstrumentSerif-Regular.ttf"), ("Inter", "Inter-Variable.ttf"),
                  ("Playfair Display", "PlayfairDisplay-Variable.ttf"),
                  ("Shadows Into Light Two", "ShadowsIntoLightTwo-Regular.ttf")]   # Playfair e Shadows: Amanda, 2026-11-27


def fontes_sistema():
    return [{"nome": n, "arquivo": "sistema/" + f} for n, f in FONTES_SISTEMA
            if os.path.isfile(os.path.join(FONTES_SISTEMA_DIR, f))]


def arquivo_fonte_escolhida(fm, marca_dir):
    """caminho do arquivo da fonte escolhida nas Escolhas: "sistema/<arquivo>" (motor/fontes) ou "fontes/<arquivo>"
    (da marca). None se não existe (fica a do padrão)."""
    if not fm:
        return None
    if fm.startswith("sistema/"):
        base, rel = FONTES_SISTEMA_DIR, fm[len("sistema/"):]
    else:
        base, rel = marca_dir, fm
    f = os.path.abspath(os.path.join(base, rel))
    return f if f.startswith(os.path.abspath(base) + os.sep) and os.path.isfile(f) else None


# MAIÚSCULAS E MINÚSCULAS (Amanda, 2026-11-18, cartão "Detalhes da fonte", todo padrão): Abc (normal: a legenda como
# foi falada, o título como foi escrito) · ABC (tudo maiúsculo) · abc (tudo minúsculo). projeto.json -> "fonte_caixa";
# sem = como o padrão. Porta única: Projeto (tira as regras de caixa do padrão) + aplicar_caixa (o texto do edicao.json
# em memória, nos geradores: gerar.py, gerar_layouts.py, gerar_narrado.py).
CAIXAS = ("normal", "maiusculas", "minusculas")


def caixa_txt(t, modo):
    return t.upper() if modo == "maiusculas" else t.lower() if modo == "minusculas" else t


def _caixa_legenda(txt, i, j, W, modo):
    if modo != "normal":
        return caixa_txt(txt, modo)
    toks, conta = txt.split(" "), 0
    for tk in toks:
        if tk not in ("/", ""):
            conta += len(tk.rsplit("|", 1)[0].split("_"))
    if conta != j - i + 1 or j >= len(W):
        return txt
    k, out = i, []
    for tk in toks:
        if tk in ("/", ""):
            out.append(tk)
            continue
        base, marca = (tk.rsplit("|", 1) + [""])[:2] if "|" in tk else (tk, "")
        subs = []
        for s_ in base.split("_"):
            w = (W[k].get("w") or "").strip()
            subs.append(w if w.lower() == s_.lower() else s_)   # só a caixa muda; texto corrigido por ela fica
            k += 1
        out.append("_".join(subs) + ("|" + marca if marca else ""))
    return " ".join(out)


def _caixa_frase(t, modo):
    """título/gancho no normal: como foi escrito; se o padrão gravou tudo em maiúsculas, vira frase (1ª letra maiúscula)."""
    if modo != "normal":
        return caixa_txt(t, modo)
    return t[:1] + t[1:].lower() if t.isupper() else t


def aplicar_caixa(E, W, modo):
    """o texto do vídeo na caixa escolhida (cópia; o edicao.json não muda)."""
    if modo not in CAIXAS:
        return E
    import copy as _c
    E = _c.deepcopy(E)
    for leg in E.get("legendas") or []:
        leg[0] = _caixa_legenda(leg[0], leg[1], leg[2], W, modo)
    for x in E.get("palavras_chave") or []:
        for p in x.get("partes", []):
            idx = p[2] if len(p) > 2 else []
            if modo == "normal" and idx and len(p[0].split(" ")) == len(idx) and max(idx) < len(W):
                p[0] = " ".join(((W[k].get("w") or "").strip().strip(",.?!;:") if (W[k].get("w") or "").strip().strip(",.?!;:").lower() == t.lower() else t)
                                for t, k in zip(p[0].split(" "), idx))
            else:
                p[0] = caixa_txt(p[0], modo) if modo != "normal" else p[0]
    if isinstance(E.get("gancho"), dict) and E["gancho"].get("texto"):
        E["gancho"]["texto"] = _caixa_frase(E["gancho"]["texto"], modo)
    if isinstance(E.get("titulo"), dict) and E["titulo"].get("linhas"):
        jun = _caixa_frase(" ".join(E["titulo"]["linhas"]), modo).split(" ")
        out, k = [], 0
        for ln in E["titulo"]["linhas"]:
            n = len(ln.split(" "))
            out.append(" ".join(jun[k:k + n]))
            k += n
        E["titulo"]["linhas"] = out
    for x in E.get("textos") or []:
        if isinstance(x, dict) and x.get("texto"):
            x["texto"] = _caixa_frase(x["texto"], modo)
    return E


def caixa_palavras_chave(E, W, S, caixa):
    """sem escolha dela (`caixa` None), as palavras grandes na caixa do estilo (`palavras_chave.caixa`; Elegante "normal":
    como foram faladas, igual à legenda; Amanda, 2026-11-29: em maiúsculas ficava "bizarro"). O que não bate com a fala
    e está todo em maiúsculas vai pra minúsculas. Cópia; o edicao.json não muda."""
    kc = (S.get("palavras_chave") or {}).get("caixa")
    if caixa or kc not in CAIXAS:
        return E
    import copy as _c
    k = _c.deepcopy(E.get("palavras_chave") or [])
    for x in k:
        for p in x.get("partes", []):
            p[0] = " ".join(t.lower() if t.isupper() else t for t in p[0].split(" "))
    return dict(E, palavras_chave=aplicar_caixa({"palavras_chave": k}, W, kc)["palavras_chave"])


def tempo_legenda(E, i, j):
    """o tempo de uma legenda (palavras i..j) que ela puxou pelas pontas no Ajuste fino (Amanda, 2026-11-18:
    "os elementos das legendas também precisam poder ser aumentados/diminuídos"), ou None. Fica em
    edicao.json -> legendas_tempo [{"i", "j", "de", "ate"}], preso às palavras (sobrevive à renumeração das legendas).
    Porta única: gerar.py, gerar_layouts.py, gerar_narrado.py e a linha do tempo."""
    for x in (E or {}).get("legendas_tempo") or []:
        if x.get("i") == i and x.get("j") == j:
            return float(x["de"]), float(x["ate"])
    return None


def cartao_momento(c):
    """o cartão vai montado à parte (montar_layouts.py, modo momentos)? Outro jeito de mostrar (menos "só você
    falando"), mais de uma mídia, animação, ou o lugar/"inteira" que ela mudou no Ajuste fino. Porta única: o
    montar_layouts.py, o gerar.py e o precisa_momentos usam esta."""
    return isinstance(c, dict) and c.get("jeito") != "B1" and bool(
        c.get("jeito") or c.get("extras") or c.get("animacao") or c.get("caixa") or c.get("ajuste")
        # vídeo no cartão (2026-11-18): o gerar.py só desenha foto; o vídeo (e o som dele) vai pela montagem
        or str(c.get("arquivo") or "").lower().endswith((".mp4", ".mov", ".m4v", ".webm")))


def precisa_momentos(S, E):
    """padrão de cartões com algum cartão que vai montado à parte (montar_layouts.py, modo momentos): outro jeito de
    mostrar (menos "só você falando"), mais de uma mídia ou animação. Também quando sobrou um vídeo de momentos velho."""
    if tem_layouts_proprios(S or {}) or (S or {}).get("modo") == "narrado":
        return False
    return any(cartao_momento(c) for c in (E or {}).get("cards") or [])


garantir_path()   # todo programa que importa o config acha o ffmpeg, o ffprobe e o yt-dlp do editor

if __name__ == "__main__":
    if "--instalar-ffmpeg" in sys.argv:
        _d = sys.argv[sys.argv.index("--destino") + 1] if "--destino" in sys.argv else None
        sys.exit(0 if instalar_ffmpeg(_d, forcar="--forcar" in sys.argv) else 1)
    print("uso: python motor/config.py --instalar-ffmpeg [--destino <pasta>] [--forcar]")
