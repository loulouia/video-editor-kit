"""Carrega a configuração de um projeto: projeto.json + padrão (padroes/<nome>/padrao.json) + marca (marcas/<nome>/marca.json).

Motor = como editar (igual pra todos). Padrão = o visual. Marca = o criador (só o nome é obrigatório; logo opcional).
"""
import copy, json, os, platform, shutil, sys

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
    # o ffmpeg do editor (a versão fixa, FFMPEG_VERSAO) vem antes de qualquer outro que ela tenha no Mac ou no Windows
    # (do Homebrew, de outro programa): esse outro pode ser a 9.1, que trava, ou um antigo sem o que o editor usa
    if platform.system() in ("Darwin", "Windows"):
        b = pastas_ferramentas()[0]
        if os.path.isfile(os.path.join(b, "ffmpeg" + (".exe" if IS_WINDOWS else ""))):
            resto = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d and os.path.normcase(d) != os.path.normcase(b)]
            os.environ["PATH"] = os.pathsep.join([b] + resto)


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


# UMA VERSÃO SÓ DO FFMPEG NO MAC E NO WINDOWS (2026-12-12, Amanda: "Sim, fixar no Mac"): a 9.1 tem um defeito (juntar
# um silêncio gerado com outro som numa entrada à parte e gravar em AAC nunca termina; achado no robô do Windows e
# conferido no ffmpeg do Mac do martin-riedl e do Homebrew), e a "master" do Windows mudou a transparência (contorno
# claro no vídeo pro CapCut). Fica a 9.0.2, a que roda no Mac da autora. Cada arquivo com a impressão (SHA256) escrita
# aqui: o arquivo de uma versão nunca muda, então nada depende de uma lista baixada na hora.
FFMPEG_VERSAO = "9.0.2"
_MR = "https://ffmpeg.martin-riedl.de/download/macos/"
FFMPEG_MAC = {     # (pasta da versão, SHA256 do ffmpeg.zip, SHA256 do ffprobe.zip), de ffmpeg.martin-riedl.de
    "arm64": ("arm64/1789931890_9.0.2/", "c8ed4c4e6978a03c485edbfe4e0a5dc2380f8a30bba5150531b31b094492d924",
              "fcbe839537485eaee7a7a8bc5cbc0f90d53617e80943e8a5b2e31cb851197ea6"),
    "amd64": ("amd64/1789931006_9.0.2/", "7c6b4125b191cbf773832dc51f424cf2b6bb7da43007d1e066f95909e47cacd4",
              "2322438ed2f6319a691291b247d09c69dcaa3a982460d1f269a7e1af335cfdfd")}
FFMPEG_WINDOWS = ("ffmpeg-9.0.2-essentials_build.zip", "60f467265b1e312373dbcd92200c2618a74850f98d3d078e94296bb3fa2047ba")


def _versao_do_ffmpeg(f):
    """a 1ª linha do `ffmpeg -version` desse arquivo ("" se ele não existe ou não roda)."""
    import subprocess
    try:
        return subprocess.run([f, "-hide_banner", "-version"], capture_output=True, timeout=30).stdout[:200].decode("ascii", "replace")
    except Exception:  # noqa: BLE001
        return ""


def ffmpeg_do_editor(pasta=None):
    """o ffmpeg do editor nesta pasta (de fábrica ~/.local/bin) é a versão fixa, com o ffprobe junto?"""
    import re
    pasta = pasta or pastas_ferramentas()[0]
    exe = ".exe" if IS_WINDOWS else ""
    return bool(re.search(r"version n?" + re.escape(FFMPEG_VERSAO) + r"(?![0-9])", _versao_do_ffmpeg(os.path.join(pasta, "ffmpeg" + exe)))) \
        and os.path.isfile(os.path.join(pasta, "ffprobe" + exe))


def fontes_ffmpeg(sistema=None, maquina=None):
    """de onde baixar, em ordem: lista de {"nome", "arquivos": [(url, sha, nome_no_sha)]}, com `sha` = "sha256:<código>"
    (a impressão escrita aqui, Mac e Windows) ou o endereço da lista publicada pela fonte. Sem fonte → lista vazia."""
    sistema = sistema or platform.system()
    maquina = (maquina or platform.machine()).lower()
    fs = []
    if sistema == "Darwin":
        arq = "arm64" if maquina in ("arm64", "aarch64") else "amd64"
        pasta, s_ff, s_fp = FFMPEG_MAC[arq]
        fs.append({"nome": f"ffmpeg {FFMPEG_VERSAO} (ffmpeg.martin-riedl.de, {arq})",
                   "arquivos": [(_MR + pasta + "ffmpeg.zip", "sha256:" + s_ff, None), (_MR + pasta + "ffprobe.zip", "sha256:" + s_fp, None)]})
    elif sistema == "Windows":
        n, s = FFMPEG_WINDOWS          # o mesmo arquivo em dois lugares: o GitHub do Gyan e o site dele
        fs.append({"nome": f"ffmpeg {FFMPEG_VERSAO} (GitHub do Gyan)",
                   "arquivos": [(f"https://github.com/GyanD/codexffmpeg/releases/download/{FFMPEG_VERSAO}/{n}", "sha256:" + s, None)]})
        fs.append({"nome": f"ffmpeg {FFMPEG_VERSAO} (gyan.dev)",
                   "arquivos": [("https://www.gyan.dev/ffmpeg/builds/packages/" + n, "sha256:" + s, None)]})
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
    if platform.system() in ("Darwin", "Windows"):
        # Mac e Windows: só conta o ffmpeg do próprio editor, na versão fixa (um que ela já tinha pode ser a 9.1)
        if not forcar and ffmpeg_do_editor(destino):
            avisar(f"já instalado: {os.path.join(destino, 'ffmpeg' + exe)} (versão {FFMPEG_VERSAO})")
            return True
    elif not forcar and shutil.which("ffmpeg") and shutil.which("ffprobe"):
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
                    # a impressão escrita aqui ("sha256:<código>") ou a da lista publicada pela fonte
                    esperado = url_sha[7:].lower() if url_sha.startswith("sha256:") else _sha_de(_texto(url_sha), nome_sha)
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


# ---- tamanho e grossura do título por vídeo (Amanda, 2026-12-09: "Opção na página" e "Grossura só do título") --------
# Aba Escolhas e Ajuste fino, cartão "Tamanho e grossura do título": − e + mudam a PROPORÇÃO do título do começo de 10% em
# 10%, de 60% a 160% do tamanho do estilo (projeto.json -> "titulo_escala"; sem a chave = 1), e a grossura SÓ do título de
# 100 em 100 a partir da que ele tem (projeto.json -> "titulo_peso_delta"; sem a chave = 0), presa ao que a fonte tem, com
# a mesma conta da grossura de todos os textos (ajustar_pesos), depois dela. Legenda, palavras grandes e os outros textos
# não mudam. O subtítulo anda junto com o título. A capa leva o mesmo tamanho e a mesma grossura (na fonte dela). Os
# valores ficam só no vídeo: o estilo nunca muda. Porta única: config.Projeto (a composição, o storyboard, o Ajuste fino,
# o CapCut e a capa); a prévia do celular usa titulo_de do estilo escalado (servidor) e a mesma conta da grossura.
TITULO_ESCALA_MIN, TITULO_ESCALA_MAX, TITULO_ESCALA_PASSO = 0.6, 1.6, 0.1
TITULO_TAMANHOS_PX = ("tamanho_px", "subtitulo_px")                            # em px: inteiros
TITULO_TAMANHOS_FRACAO = ("altura", "altura_letras", "subtitulo_largura")      # em fração da tela
CAPA_TAMANHOS = ("px", "px_min")


def escala_titulo(v):
    """o valor válido mais perto: entre 0,6 e 1,6, em passos de 0,1 (qualquer outra coisa = 1)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    if v != v:
        return 1.0
    return round(min(TITULO_ESCALA_MAX, max(TITULO_ESCALA_MIN, round(v / TITULO_ESCALA_PASSO) * TITULO_ESCALA_PASSO)), 2)


def escalar_titulo(S, k):
    """cópia do estilo com os tamanhos do título do começo × k (só a proporção: lugar, margens, entrelinha, espaçamento e
    colagem continuam do estilo) e os da capa. k = 1 devolve o mesmo dict. O título vira o valor completo
    (titulo_do_estilo, com a forma escrita), então o estilo de antes (textos.gancho) também cresce."""
    k = escala_titulo(k if k is not None else 1)
    if k == 1.0:
        return S
    import copy
    S = copy.deepcopy(S)
    if tem_titulo_proprio(S):
        t = titulo_do_estilo(S)
        for c in TITULO_TAMANHOS_PX:
            if isinstance(t.get(c), (int, float)) and not isinstance(t.get(c), bool):
                t[c] = round(t[c] * k)
        for c in TITULO_TAMANHOS_FRACAO:
            if isinstance(t.get(c), (int, float)) and not isinstance(t.get(c), bool):
                t[c] = round(t[c] * k, 4)
        S["titulo"] = t
    capa = S.get("capa")
    if isinstance(capa, dict):
        for c in CAPA_TAMANHOS:
            if isinstance(capa.get(c), (int, float)) and not isinstance(capa.get(c), bool):
                capa[c] = round(capa[c] * k)
    return S


def peso_do_titulo(S):
    """a grossura do título do começo: a do título no estilo, ou a do texto do vídeo (o título herda a do #root)."""
    return titulo_do_estilo(S).get("peso") or ((S or {}).get("fonte") or {}).get("peso") or 400


def peso_titulo_com(w, delta, fx):
    """a grossura w do título + delta, presa ao que a fonte tem: a MESMA conta do ajustar_pesos (e da página, pesoPV)."""
    return prender_peso(prender_peso(int(w), fx) + delta, fx, delta)


def ajustar_peso_titulo(S, delta, fx):
    """cópia do estilo com a grossura só do título (e do subtítulo) + delta, presa à faixa da fonte (fx = faixa_familia).
    Vem depois da grossura de todos os textos (ajustar_pesos): parte da grossura que o título já tem. Delta 0 ou estilo
    sem título: o mesmo dict."""
    delta = passo_peso(delta)
    if not delta or not tem_titulo_proprio(S):
        return S
    import copy
    S = copy.deepcopy(S)
    t = titulo_do_estilo(S)
    t["peso"] = peso_titulo_com(peso_do_titulo(S), delta, fx)
    if t.get("subtitulo_peso"):
        t["subtitulo_peso"] = peso_titulo_com(t["subtitulo_peso"], delta, fx)
    S["titulo"] = t
    return S


def pesos_do_titulo(S, fx):
    """{delta: grossura do título} de −800 a +800, pela mesma conta do vídeo: o painel do Ajuste fino mostra o nome e
    trava o − e o + onde a fonte acaba. S = o estilo SEM a grossura só do título (com a de todos os textos)."""
    w = peso_do_titulo(S)
    return {d: peso_titulo_com(w, d, fx) for d in range(-800, 900, PESO_PASSO)}


# ---- cantos das fotos e vídeos por vídeo (Amanda, 2026-11-17) --------------------------------------------------------
# Aba Escolhas, cartão "Fotos e vídeos no seu vídeo?": cantos "arredondada" ou "reta", em todo padrão. Sem escolha = o
# do padrão (bordas_padrao). Vale pras mídias à frente (layouts: camadas e fila; padrões de cards: cards); o celular
# (moldura) continua com os cantos de celular. Grava em projeto.json -> "bordas". O padrão nunca muda.
BORDAS = ("arredondada", "reta")
BORDA_RAIO_PCT, BORDA_RAIO_PX, BORDA_RAIO_NOTICIA_PX = 3, 26, 22     # quando o padrão é reto e ela pede arredondada


def _camadas_midia(L):
    """as mídias à frente de uma tabela de jeitos (o celular, com moldura, fica com os cantos de celular)."""
    for l in L.get("insercao") or []:
        if isinstance(l.get("fila"), dict):           # fotos em fila embaixo do rosto: os cantos vêm da fila
            yield l["fila"]
        for c in l.get("camadas") or []:
            if c.get("tipo") == "midia" and not c.get("moldura_pct"):
                yield c
            if isinstance(c.get("fila"), dict):
                yield c["fila"]


def bordas_padrao(S):
    """os cantos que o estilo usa nas mídias: "arredondada" se alguma mídia tem raio, senão "reta"; None quando o estilo
    não tem fotos e vídeos (recurso midias) — aí a escolha não aparece."""
    if not recurso(S, "midias", lambda: _modo_de_cena(S)):      # sem fotos e vídeos (o Tutorial Caderno): a escolha não aparece
        return None
    return "arredondada" if any((c.get("raio_pct") or 0) > 0 for c in _camadas_midia(layouts_de(S))) else "reta"


def aplicar_bordas(S, escolha):
    """cópia do estilo com os cantos das mídias escolhidos ("arredondada"/"reta"); sem escolha ou igual ao estilo = o
    mesmo dict. Um valor do estilo (_bordas) que a tabela única de jeitos aplica (layouts_de) e os cantos do cartão.
    Arredondada num estilo reto usa BORDA_RAIO_*; reta zera os raios."""
    if escolha not in BORDAS or escolha == bordas_padrao(S) or bordas_padrao(S) is None:
        return S
    import copy
    S = copy.deepcopy(S)
    S["_bordas"] = escolha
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


# ZOOM IGUAL PRA TODOS (Amanda, 2026-12-03: "zooms não são itens próprios do estilo, todo estilo deve ter as mesmas
# opções. só 3 tipos de zoom ... Cálculo de frase de impacto e zoom forte nela ... acho melhor tirar isso para todos os
# estilos"): uma regra só, aqui. Cada trecho dela falando sem foto é dividido em pedaços de ~cada_s numa pausa; os pedaços
# alternam sem zoom e médio; o pedaço de frase_longa_s ou mais ganha o zoom animado (in, out, alternando; +ganho); o forte
# só quando ela escolhe no storyboard. Os números são os que o estilo Amanda já usava; a frase forte saiu.
ZOOM_REGRAS = {"enquadramentos": [1.0, ZOOM_UNIVERSAL["medio"], ZOOM_UNIVERSAL["forte"]], "cada_s": 2.5,
               "fechado_na_frase_forte": False, "max_mesmo_s": 3.0,
               "animado": {"ganho": ZOOM_UNIVERSAL["ganho_animado"], "frase_longa_s": 3.0, "alterna": "in_out"}}


def zoom_regras(S):
    """as regras do zoom automático (ZOOM_REGRAS), iguais em todo estilo em que ela aparece; None no Narrado e no Caderno."""
    if not recurso(S, "zoom", lambda: _modo_de_cena(S)):
        return None
    return json.loads(json.dumps(ZOOM_REGRAS))


def niveis_zoom(S):
    """{"sem": 1.0, "medio": 1.35, "forte": 1.7}, iguais em todo estilo (2026-12-03): o zoom é do editor, nunca um valor
    do estilo (o "Zoom do estilo" saiu; nenhum vídeo dela ficou com ele)."""
    return {"sem": 1.0, "medio": ZOOM_UNIVERSAL["medio"], "forte": ZOOM_UNIVERSAL["forte"]}


def ganho_zoom_animado(S):
    return ZOOM_UNIVERSAL["ganho_animado"]       # igual em todo estilo (2026-12-03)


def nivel_zoom(S, z):
    """o nome do nível (sem, medio, forte) do zoom z que a montagem usou num corte."""
    n = niveis_zoom(S)
    return "sem" if not z or z <= 1.001 else min((k for k in n if k != "sem"), key=lambda k: abs(n[k] - z))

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
    import legenda_composta as LC       # a fonte e a medida únicas (2026-12-05, pente fino)
    f = LC.truetype(arq, 100, peso, largura_fonte)
    cap = f.getbbox("H")[3] - f.getbbox("H")[1]
    px = 100 * letras_px / max(1, cap)
    f = LC.truetype(arq, px, peso, largura_fonte)
    return lambda s: LC.largura(s, f, px, 0, css=True)


# TABELA ÚNICA DE RECURSOS (Amanda, 2026-12-03: "Todos os estilos têm que ter as mesmas features"): padrao.json ->
# "recursos" com "_tabela": 2 e os mesmos nomes em todo estilo (true = sempre, "opcional" = ela escolhe, false = não tem).
# Estilo sem a tabela (um estilo antigo de cliente, "meu-…") cai na conta de antes de cada recurso.
# o estilo de base do sistema: os valores de quem não marca estilo (aba Escolhas "sem estilo") e a lista de filtros de quem
# não tem a sua. O único nome de estilo que o editor conhece (2026-12-04: estilo novo pela mesma lente, nunca código por estilo)
ESTILO_DO_SISTEMA = "amanda-dinamico"

RECURSOS = ("titulo", "titulo_caixa", "legenda", "palavras_destaque", "glow", "negativo", "flash_branco", "final_preto",
            "texto_atras", "logo", "efeitos", "midias", "zoom", "colagem", "tela_cor", "perfil", "tela_verde", "efeitos_sonoros")


def recurso(S, nome, antes=None):
    """o valor do recurso `nome` na tabela do estilo; sem a tabela, `antes()` (a conta antiga)."""
    R = (S or {}).get("recursos")
    if isinstance(R, dict) and R.get("_tabela") == 2 and nome in R:
        return R[nome]
    return antes() if callable(antes) else None


def _sem_tabela(S):
    return not (isinstance((S or {}).get("recursos"), dict) and S["recursos"].get("_tabela") == 2)


# ESTILO DA LEGENDA: UMA LISTA SÓ (2026-12-05, Amanda: "Uma lista só" — as mesmas opções em todo estilo, o estilo só
# escolhe qual vem marcada). Cada opção é a mesma em todo estilo: o jeito de dividir a fala e de as palavras entrarem;
# o estilo dá as medidas (padrao.json -> legenda: o tamanho e a cara da legenda; legenda.frase e legenda.blocos, as
# medidas da frase curta e dos blocos, por cima das de fábrica). A pergunta aparece onde recursos.legenda = "opcional";
# a legenda de tipo fixo (a composta do estilo Amanda, a do Narrado que soma na grade do travadinho, a da folha do
# Caderno) não tem a pergunta.
LEGENDA_OPCOES = {
    "frase": {"texto": "Frase curta", "explica": "uma frase curta por vez, aparece inteira",
              "valores": {"palavra_por_palavra": None, "palavras_por_linha": None}},
    "linha": {"texto": "Uma linha", "explica": "1 linha por vez, até 3 palavras, aparece inteira, com palavra de destaque",
              "blocos": True, "valores": {"linhas_max": 1, "palavras_por_linha": 3, "palavras_max": 3, "linha_inteira": True}},
    "blocos2": {"texto": "Blocos com 2 linhas", "explica": "palavra por palavra, com uma palavra de destaque maior; no máximo 2 linhas",
                "blocos": True, "valores": {"linhas_max": 2, "palavras_por_linha": 3, "palavras_max": 6, "linha_inteira": False}},
    "blocos3": {"texto": "Blocos com 3 linhas", "explica": "palavra por palavra, com uma palavra de destaque maior no meio",
                "blocos": True, "valores": {"linhas_max": 3, "palavras_por_linha": 3, "palavras_max": 9, "linha_inteira": False}},
}
# as medidas de fábrica da frase curta e dos blocos (o estilo troca as dele em legenda.frase / legenda.blocos)
FRASE_FABRICA = {"caracteres_por_linha": 30, "linhas_max": 1}
BLOCOS_FABRICA = {"palavra_por_palavra": {"entrada": {"duracao": 0.25, "desfoque_px": 10}, "saida": {"duracao": 0.18, "desfoque_px": 8}},
                  "destaque": {"escala": 1.94, "intervalo_max_s": 4.0, "intervalo_min_s": 2.5, "alternar_sozinha": True,
                               "ate_palavras": 2, "escala_min": 1.4},
                  "altura_x": 0.516, "folga_linhas": 0.65, "ultima_palavra_min_s": 0.4, "entrelinha": 1.0,
                  "equilibrar_linhas": False, "caracteres_por_linha": 22}
_LEG_GUIA = ("frase", "blocos", "estilo_padrao", "estilos_apelidos", "variacoes")     # as chaves que só guiam a escolha


def legenda_com_opcoes(S):
    """o estilo oferece a lista única de estilos da legenda? (recursos.legenda = "opcional"; estilo antigo sem a tabela:
    o que trazia legenda.variacoes)"""
    return recurso(S, "legenda", lambda: bool(((S or {}).get("legenda") or {}).get("variacoes"))) == "opcional" \
        or (_sem_tabela(S) and bool(((S or {}).get("legenda") or {}).get("variacoes")))


def opcao_de_legenda(S, escolha=None):
    """a opção da lista que vale: a escolhida (projeto.json -> legenda_estilo) ou a marcada pelo estilo (estilo_padrao),
    com os nomes antigos do estilo traduzidos (legenda.estilos_apelidos); None no estilo sem a lista."""
    if not legenda_com_opcoes(S):
        return None
    L = (S or {}).get("legenda") or {}
    ap = L.get("estilos_apelidos") or {}
    for e in (escolha, L.get("estilo_padrao")):
        e = ap.get(e, e)
        if e in LEGENDA_OPCOES:
            return e
    return next(iter(LEGENDA_OPCOES))


def legenda_da_opcao(S, escolha=None):
    """o estilo S com a legenda da opção (uma conta só: o motor, a prévia do celular e a prévia desenhada da legenda).
    A legenda = a do estilo + as medidas de fábrica da opção + as medidas do estilo pra ela + os valores da opção. Estilo
    sem a lista: igual. Estilo antigo (cópia meu- de antes da lista única) com legenda.variacoes: a troca de antes."""
    L = (S or {}).get("legenda")
    if not isinstance(L, dict):
        return S
    if _sem_tabela(S) and L.get("variacoes"):          # estilo antigo: a variação escolhida troca os valores que ela define
        e = (L.get("estilos_apelidos") or {}).get(escolha, escolha) or L.get("estilo_padrao")
        novo = dict(L)
        if e in L["variacoes"]:
            novo.update({k: v for k, v in L["variacoes"][e].items() if k not in ("texto", "explica", "_sobre")})
        return dict(S, legenda=novo)
    if L.get("_opcao") in LEGENDA_OPCOES:              # já resolvida (a conta roda uma vez só por estilo)
        return S
    op = opcao_de_legenda(S, escolha)
    if not op:
        return S
    o = LEGENDA_OPCOES[op]
    novo = {k: v for k, v in L.items() if k not in _LEG_GUIA}
    if o.get("blocos"):
        novo.update(copy.deepcopy(BLOCOS_FABRICA))
        novo.update(copy.deepcopy(L.get("blocos") or {}))
    else:
        novo.update({k: v for k, v in FRASE_FABRICA.items() if k not in novo})
        novo.update(copy.deepcopy(L.get("frase") or {}))
    novo.update(copy.deepcopy(o["valores"]))
    novo["estilo_padrao"], novo["_opcao"] = L.get("estilo_padrao"), op
    return dict(S, legenda=novo)


def pergunta_legenda(S):
    """a pergunta "Estilo da legenda" da aba Escolhas pro estilo S (a mesma lista em todo estilo), ou None"""
    if not legenda_com_opcoes(S):
        return None
    L = (S or {}).get("legenda") or {}
    if _sem_tabela(S) and L.get("variacoes"):
        ops = [{"id": k, "texto": v.get("texto", k), "explica": v.get("explica", "")} for k, v in L["variacoes"].items()]
        return {"id": "legenda_estilo", "titulo": "Estilo da legenda", "explica": "do jeito que as palavras aparecem",
                "tipo": "um", "opcoes": ops, "resposta": L.get("estilo_padrao")}
    return {"id": "legenda_estilo", "titulo": "Estilo da legenda", "explica": "do jeito que as palavras aparecem", "tipo": "um",
            "opcoes": [{"id": k, "texto": v["texto"], "explica": v["explica"]} for k, v in LEGENDA_OPCOES.items()],
            "resposta": opcao_de_legenda(S)}


def _modo_de_cena(S):
    """estilo antigo sem a tabela de recursos: ela aparece na tela (nem Narrado nem Caderno). Só a conta antiga usa."""
    return (S or {}).get("modo") not in ("narrado", "caderno")


# OPCIONAIS DA ABA ESCOLHAS (2026-12-05, pente fino: "todas as features disponíveis pra todos os estilos"): uma lista só,
# igual em todo estilo; a opção aparece onde a tabela de recursos do estilo diz "opcional". O estilo nunca lista as dele.
OPCAO_TEXTO_ATRAS = {"id": "texto_atras", "texto": "Texto atrás de você", "explica": "o texto passa por trás do seu corpo"}
OPCAO_FLASH = {"id": "flash_branco", "texto": "Flash branco", "explica": "um piscar branco nas viradas fortes"}
OPCAO_FINAL_PRETO = {"id": "final_preto", "texto": "Final preto", "explica": "termina numa tela preta com uma frase"}
OPCAO_TELA_VERDE = {"id": "tela_verde", "texto": "Tela verde", "explica": "você sem o fundo na frente da foto ou do vídeo"}
OPCAO_LOGO = {"id": "logo", "texto": "Logo da marca", "explica": "a logo da sua marca no canto do vídeo"}


def opcionais_do_estilo(S):
    """as opções da pergunta Opcionais pro estilo S: as da lista única cujo recurso é "opcional" na tabela. Estilo antigo
    sem a tabela: a lista que ele trazia (opcionais_escolha) mais as da legenda que ele sabe fazer."""
    lista = (("palavras_destaque", OPCAO_DESTAQUE), ("glow", OPCAO_GLOW), ("negativo", OPCAO_NEGATIVO),
             ("texto_atras", OPCAO_TEXTO_ATRAS), ("flash_branco", OPCAO_FLASH), ("final_preto", OPCAO_FINAL_PRETO),
             ("tela_verde", OPCAO_TELA_VERDE), ("logo", OPCAO_LOGO))
    if _sem_tabela(S):
        ops = [dict(o) for o in (S or {}).get("opcionais_escolha") or [] if o.get("id") != "fundo_mesclado"]
        ef = efeitos_legenda(S or {})
        for tem, op in ((tem_palavras_destaque(S or {}), OPCAO_DESTAQUE), (ef["glow"], OPCAO_GLOW), (ef["negativo"], OPCAO_NEGATIVO)):
            if tem and not any(o.get("id") == op["id"] for o in ops):
                ops.append(dict(op))
        return ops
    return [dict(op) for nome, op in lista if recurso(S, nome) == "opcional"]


def cartoes_visuais(S):
    """o que os cartões visuais da aba Escolhas mostram pro estilo S, pela tabela e pelos valores (nunca pelo tipo de vídeo):
    o título do começo (recurso titulo), a cor de destaque (o estilo desenha algo nela: palavras média/grande, palavras em
    destaque, etiquetas) e o movimento do texto (a entrada da legenda não é "seca", que ignora o movimento)."""
    leg = (S or {}).get("legenda") or {}
    return {"titulo": bool(recurso(S, "titulo", lambda: _modo_de_cena(S))),
            "destaque": bool(recurso(S, "palavras_destaque", lambda: _modo_de_cena(S))) or recurso(S, "legenda") in ("composta", "palavra")
                        or bool((S or {}).get("textos")),
            "movimento": leg.get("entrada") != "seca"}


def usa_logo(S, M, p):
    """a logo da marca entra no vídeo? A marca tem logo, o estilo tem o lugar dela (padrao.json -> logo) e o recurso:
    sempre (true) ou "opcional" marcado por ela (projeto.json -> logo). Estilo sem a tabela: a conta antiga."""
    if not ((M or {}).get("logo") and isinstance((S or {}).get("logo"), dict)):
        return False
    r = recurso(S, "logo", lambda: "antigo")
    if r == "antigo":
        return bool((p or {}).get("logo", S["logo"].get("padrao", True)))
    return r is True or (r == "opcional" and (p or {}).get("logo") is True)


def tem_palavras_destaque(S):
    """o estilo desenha palavras em destaque? Pela tabela de recursos; sem ela, só os estilos sem a tabela de jeitos própria."""
    return bool(recurso(S, "palavras_destaque", lambda: S.get("modo") not in ("narrado", "caderno")))


# a legenda nunca atrasa a fala (Amanda, 2026-11-30: "a palavra criada aparece na tela depois de eu já ter falado"):
# segurar a última palavra de um bloco nunca empurra o bloco seguinte mais que isto (segundos; o olho não percebe).
# Estilo pode apertar em `legenda.atraso_max_s`. Porta única da composição (gerar_layouts.py).
LEGENDA_ATRASO_MAX = 0.08


def legenda_atraso_max(S):
    return min(LEGENDA_ATRASO_MAX, float((S.get("legenda") or {}).get("atraso_max_s", LEGENDA_ATRASO_MAX)))


# a palavra começa a surgir um tiquinho antes da fala (Amanda, 2026-12-01: "a legenda está atrasada. tudo, do início
# ao fim."): o fade da entrada começava no instante da fala e ela só ficava legível ~0,1 s depois. Com isto ela está
# pela metade quando a voz começa, como os movimentos de texto (suave, palavra) já faziam. Porta única da composição.
LEGENDA_ENTRADA_ANTES = 0.06


def falta_palavra_grande(S, E):
    """estilo com legenda composta (os com layouts próprios, hoje o estilo Amanda) sem nenhuma palavra grande ou média
    marcada (|1/|2) — a marcação é editorial, do Claude (PLAYBOOK §3.1), e nenhum motor faz sozinho (Amanda, 2026-12-01:
    "o vídeo veio sem nenhuma palavra grande [...] que é algo que o estilo deveria entregar"). Vídeo curto (menos de 10
    legendas) não conta."""
    L = (E or {}).get("legendas") or []
    return recurso(S, "legenda", lambda: "composta" if ((S or {}).get("legenda") or {}).get("composta") else None) == "composta" \
        and len(L) >= 10 and not any("|" in (l[0] or "") for l in L)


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
# ±LEGENDA_DESLOCA_MAX. Nada cobre o rosto e a área segura vale sempre: o deslocamento para no limite. Porta única da
# composição (gerar_layouts.mover_legenda) e da prévia do celular (a mesma conta no video.html: lugarLeg).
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


# SEM LEGENDA (Amanda, 2026-12-11: "precisa habilitar a opção de desabilitar legendas, caso o usuário não queira ter
# nenhuma legenda na edição"; título, palavras grandes e texto atrás "Somem junto"; a imagem embaixo do rosto "Pode
# crescer"; "Por vídeo e por estilo"): a pergunta Legenda (Com legenda · Sem legenda) em todo estilo, marcada pelo estilo
# (padrao.json -> "sem_legenda": true; sem a chave = com legenda). A escolha do vídeo em projeto.json -> "sem_legenda"
# (true/false; sem a chave = a do estilo), também pelo botão da faixa Legenda no Ajuste fino. As palavras ficam
# guardadas no plano: a porta única (sem_textos) só tira do que o vídeo desenha, e ligar de novo traz tudo de volta.
TEXTOS_DO_VIDEO = ("legendas", "titulo", "palavras_chave", "texto_atras", "textos", "keywords")


def sem_legenda(P):
    """o vídeo sai sem legenda? A escolha do vídeo (projeto.json -> sem_legenda) ou, sem ela, a do estilo."""
    p = getattr(P, "p", None) or {}
    v = p.get("sem_legenda")
    return v if isinstance(v, bool) else bool((getattr(P, "S", None) or {}).get("sem_legenda"))


def sem_textos(E):
    """o plano como o vídeo desenha SEM LEGENDA: sem legenda, título do começo, palavras em destaque, texto atrás,
    etiquetas e a frase do final preto (a tela preta fica). Efeitos visuais, imagens, sons e zoom ficam. Nunca gravar o
    resultado no edicao.json: é só o que o vídeo mostra."""
    if not isinstance(E, dict):
        return E
    novo = dict(E)
    for k in TEXTOS_DO_VIDEO:
        if k in novo:
            novo[k] = None if k == "titulo" else []
    for k in ("legendas_negativo", "legenda_posicao", "legendas_texto"):
        novo.pop(k, None)
    if isinstance(novo.get("final_preto"), dict):
        novo["final_preto"] = {k: v for k, v in novo["final_preto"].items() if k != "texto"}
    return novo


def textos_do_video(P, E):
    """a porta única: o plano que o vídeo desenha (sem_textos quando o vídeo está Sem legenda; senão o próprio E)."""
    return sem_textos(E) if sem_legenda(P) else E


def pergunta_sem_legenda(S):
    """a pergunta Legenda da aba Escolhas (todo estilo), marcada pelo estilo. "fabrica" diz qual o estilo marca."""
    fab = "sem" if (S or {}).get("sem_legenda") else "com"
    return {"id": "legenda", "titulo": "Legenda", "explica": "sem legenda, o vídeo sai sem nenhum texto por cima: "
            "nem legenda, nem título, nem palavras grandes", "tipo": "um", "fabrica": fab,
            "opcoes": [{"id": "com", "texto": "Com legenda"}, {"id": "sem", "texto": "Sem legenda",
                                                                "explica": "só você e as imagens"}],
            "resposta": fab}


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


def mover_bloco_legenda(top, h, ftop, chin, lugar, desloca, seguro_topo, base, folga, livre=None):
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
    """{"glow": bool, "negativo": bool} — os efeitos da legenda que o estilo sabe fazer (pela tabela de recursos)."""
    if isinstance(S.get("recursos"), dict) and S["recursos"].get("_tabela") == 2:
        return {"glow": bool(recurso(S, "glow")), "negativo": bool(recurso(S, "negativo"))}
    if S.get("modo") in ("narrado", "caderno"):
        return {"glow": False, "negativo": False}
    return {"glow": True, "negativo": True}


def zooms_dinamicos_de(S):
    """o cartão do zoom nas Escolhas: "nao" onde ela não aparece com zoom (Narrado, Tutorial Caderno) ou "escolha" (todo
    estilo em que ela aparece: Com zoom, de fábrica, ou Sem zoom; a regra de zoom é a do editor, config.ZOOM_REGRAS)."""
    if not recurso(S, "zoom", lambda: _modo_de_cena(S)):
        return "nao"
    return "escolha"       # todo estilo em que ela aparece: Com zoom (de fábrica) · Sem zoom (2026-12-03)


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
# Uma lista só (motor/layouts_universais.json), a mesma em todo estilo (2026-12-04); o estilo só dá os valores: os cantos
# e a sombra do Cartão (padrao.json -> cards) e o jeito que já vem marcado numa imagem nova (jeito_imagem_nova).
def _universais():
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts_universais.json"), encoding="utf-8"))


# CARTÃO DO ESTILO em todo estilo (2026-12-03: "pega o que já funciona e aplica para os outros"): as medidas vêm do
# padrao.json -> "cards" de cada estilo; estilo sem elas usa as de fábrica (as do Amanda 2)
CARTAO_FABRICA = {"posicao": 0.47, "raio_px": 26, "largura": 0.86, "altura": 0.29, "altura_min": 0.16,
                  "sombra": "0 18px 50px rgba(0,0,0,.28)", "entrada": {"duracao": 0.22, "escala_inicial": 0.94}}


def cartao_do_estilo(S):
    c = S.get("cards") if isinstance((S or {}).get("cards"), dict) else {}
    return dict(CARTAO_FABRICA, **{k: v for k, v in c.items() if v is not None})


def altura_legenda_1linha(S):
    """a altura da legenda em 1 linha (fração da tela): o que a montagem reserva acima de uma imagem embaixo do rosto e
    entre o queixo e o Cartão do estilo. Uma conta só (montagem, composição, prévia da aba Mídias). Na legenda palavra por
    palavra a linha pode ter a palavra em destaque (legenda.destaque.escala): a altura dela, numa linha."""
    L = (legenda_da_opcao(S) or {}).get("legenda") or {}
    t = L.get("tamanho_px", 62)
    h = t * 1.4
    if L.get("palavra_por_palavra"):
        h = max(h, 0.97 * t * ((L.get("destaque") or {}).get("escala") or 1))
    return h / 1920


def geometria_do_cartao(S, ftop, chin, iw=None, ih=None, tipo="card", m=None, n=1):
    """O LUGAR DO CARTÃO DO ESTILO, UMA CONTA SÓ (a montagem e as prévias, 2026-12-05): o rosto de cima (ftop) e o queixo
    (chin) em frações da tela, a mídia iw×ih (sem ela, a caixa inteira do cartão), o tipo do cartão (card, card-pequeno,
    noticia, tela-cheia), o que ela fez no Ajuste fino (m: caixa arrastada, "ajuste": "conter") e quantas mídias (n).
    A legenda logo embaixo do queixo e o cartão embaixo dela (regras.lugar_cartao, o lugar do estilo: cards.lugar); sem
    espaço nem na altura mínima, a mídia em tela cheia no fundo preto e a legenda embaixo dela. Devolve um dict em pixels
    de 1080×1920: tipo, cheia, aviso (não coube), x0, topo (fração), bw, bh, caixas (várias mídias: até 3 por linha),
    legenda_centro (fração) e reg (topo da legenda, fração)."""
    import regras
    W, H = 1080, 1920
    m = m or {}
    CD, TS = cartao_do_estilo(S), tela_segura(S)
    cab = altura_legenda_1linha(S)
    iw, ih = (iw or CD["largura"] * W), (ih or CD["altura"] * H)
    if n > 1 and tipo in ("noticia", "tela-cheia"):
        tipo = "card"
    larg = CD.get("largura_pequeno", CD["largura"]) if tipo == "card-pequeno" else CD["largura"]
    alt = (CD.get("altura_pequeno", CD["altura"]) if tipo == "card-pequeno" else
           min(CD.get("altura_noticia_max", CD["altura"]), larg * W * ih / max(iw, 1) / H) if tipo == "noticia" else CD["altura"])
    reg, ct, ch, cabe = regras.lugar_cartao(ftop, chin, cab, alt, CD["posicao"], CD["altura_min"], TS["seguro_topo"],
                                            TS["seguro_base"], TS["folga_rosto"], acima=CD.get("lugar") == "acima")
    cheia = tipo == "tela-cheia" or (not cabe and not m.get("caixa") and n == 1)
    out = {"tipo": tipo, "cheia": cheia, "aviso": cheia and tipo != "tela-cheia", "caixas": None, "reg": reg}
    if cheia:
        out["tipo"] = "tela-cheia"
        if abs(iw / max(ih, 1) - W / H) < 0.03:      # mídia em pé: a tela toda
            x0, ct, bw, bh = 0.0, 0.0, float(W), float(H)
        else:                                         # as outras: inteiras no alto, dentro das margens das mídias
            zx0, zx1 = TS["midia_esquerda"] * W, TS["midia_direita"] * W
            zy0, zy1 = TS["seguro_topo"] * H, CD.get("tela_cheia_base", 0.55) * H
            k = min((zx1 - zx0) / iw, (zy1 - zy0) / ih)
            bw, bh = iw * k, ih * k
            x0, ct = (W - bw) / 2, (zy0 + (zy1 - zy0 - bh) / 2) / H
        out["legenda_centro"] = (((ct * H + bh) / H + TS["folga_rosto"] + cab / 2) if bh < H else None)
    else:
        if tipo == "noticia":                     # a notícia inteira no fundo branco, na largura do cartão
            bw = min(larg * W, ch * H * iw / max(ih, 1))
            bh = bw * ih / max(iw, 1)
        else:
            bw, bh = regras.caixa_card(iw, ih, larg * W, ch * H)
        x0 = (W - bw) / 2
        if m.get("caixa"):          # o lugar e o tamanho que ela arrastou no Ajuste fino (em %)
            x0, ct, x1, y1 = (v / 100 for v in m["caixa"])
            x0, bw, bh = x0 * W, (x1 - x0) * W, (y1 - ct) * H
        if n > 1:                    # várias: a área do cartão dividida, até 3 por linha, com a folga da fila entre elas
            pl = min(3, n)
            lin = -(-n // pl)
            esp = 0.02 * W
            cw, chh = (bw - (pl - 1) * esp) / pl, (bh - (lin - 1) * esp) / lin
            out["caixas"] = [(x0 + (k % pl) * (cw + esp), ct * H + (k // pl) * (chh + esp), cw, chh) for k in range(n)]
            x0, bw, bh = out["caixas"][0][0], cw, chh
        elif m.get("ajuste") == "conter" and tipo != "noticia":    # "Mostrar inteira": a caixa no formato da mídia
            k = min(bw / iw, bh / ih)
            x0, ct = x0 + (bw - iw * k) / 2, ct + (bh - ih * k) / 2 / H
            bw, bh = iw * k, ih * k
        out["legenda_centro"] = reg + cab / 2
    out.update(x0=x0, topo=ct, bw=bw, bh=bh)
    return out


def caixa_cartao(S, ftop, chin):
    """o Cartão do estilo nas prévias (aba Mídias e celular das Escolhas): a conta da montagem (geometria_do_cartao) com o
    rosto que a prévia conhece e a caixa inteira do cartão. Devolve (caixa em %, estilo do cartão, centro da legenda em %)."""
    CD = cartao_do_estilo(S)
    g = geometria_do_cartao(S, ftop, chin)
    caixa = [round(g["x0"] / 1080 * 100, 2), round(g["topo"] * 100, 2), round((g["x0"] + g["bw"]) / 1080 * 100, 2),
             round((g["topo"] + g["bh"] / 1920) * 100, 2)]
    cheia = g["cheia"]
    estilo = {"raio": 0 if cheia else round(CD["raio_px"] / 1080 * 100, 2),
              "sombra": (not cheia) and bool(CD.get("sombra") and CD["sombra"] != "none"), "moldura": 0, "fila": False}
    lc = g["legenda_centro"] if g["legenda_centro"] is not None else g["reg"] + altura_legenda_1linha(S) / 2
    return caixa, estilo, round(lc * 100, 1)


# O CARTÃO DO ESTILO, UM JEITO SÓ EM TODO ESTILO (unificação, parte 2b, 2026-12-04): com uma foto ou um vídeo, sem
# animação, o trecho é ela falando (cartao_so_ela) e o cartão é desenhado por cima pela composição, no lugar que a
# montagem calcula (regras.lugar_cartao); com mais de uma mídia ou animação, as fotos lado a lado embaixo do queixo
# (layout_cartao, montadas no vídeo). O mesmo nos estilos com a tabela de jeitos própria e nos outros.
def cartao_so_ela():
    """o trecho do Cartão desenhado por cima: na montagem, só ela falando."""
    return {"codigo": "CARD", "nome": "Cartão do estilo", "nome_simples": "Cartão do estilo", "placeholders": ["card"],
            "camadas": [{"tipo": "pessoa"}], "cartao": True, "legenda_centro": 67}


def layout_cartao(S, cards=None):
    """o "Cartão do estilo" como jeito de mostrar (uma conta só: a montagem do Cartão com várias fotos ou animação, a
    prévia do Ajuste fino em todo estilo): a foto embaixo do queixo, na largura e na altura do cartão do estilo; com mais
    de uma foto, lado a lado. `cards` = as medidas do cartão (de fábrica, as do próprio estilo)."""
    cards = cards if cards is not None else (S.get("cards") if isinstance(S.get("cards"), dict) else {})
    raio = round((cards.get("raio_px") or 0) / 1080 * 100, 3)
    sombra = bool(cards.get("sombra")) and cards.get("sombra") != "none"
    larg, alt, pos = cards.get("largura", 0.8), cards.get("altura", 0.25), cards.get("posicao", 0.47)
    _ts = tela_segura(S)       # nada nos botões do Instagram (topo) nem abaixo da margem de baixo
    _seg_topo, _seg_base = round(_ts["seguro_topo"] * 100 + 1, 2), round((_ts["seguro_base"] - _ts.get("folga_base_texto", 0)) * 100, 2)
    x0 = (1 - larg) / 2 * 100
    return {"codigo": "CARD", "nome": "Cartão do estilo", "nome_simples": "Cartão do estilo", "placeholders": ["card"],
            "cartao": True, "legenda_centro": 67,
            "camadas": [{"tipo": "pessoa"}, {"tipo": "midia", "placeholder": "card", "caixa": [x0, pos * 100, 100 - x0, (pos + alt) * 100],
                         "ajuste": "cobrir", "raio_pct": raio, "sombra": sombra}],
            "fila": {"placeholders": ["card"], "ordem": ["base", "topo"], "zona_base": [x0, pos * 100, 100 - x0, _seg_base],
                     "zona_topo": [x0, _seg_topo, 100 - x0, 34], "folga_rosto": 3, "altura_min": 10, "por_linha": 3, "espaco": 2,
                     "raio_pct": raio, "sombra": sombra}}


def _em(v):
    """"-0.02em" / "0" / -0.02 -> -0.02 (fração do tamanho da letra)"""
    try:
        return float(str(v if v is not None else 0).replace("em", "").strip() or 0)
    except ValueError:
        return 0.0


def altura_x(arq):
    """a altura do "x" da fonte, em fração do tamanho da letra (o topo das minúsculas)"""
    from PIL import ImageFont
    try:
        bb = ImageFont.truetype(arq, 1000).getbbox("x", anchor="ls")
        return round(-bb[1] / 1000, 3)
    except Exception:  # noqa: BLE001
        return 0.5


def cfg_legenda(S, fonte=None):
    """os valores do encaixe da legenda de um estilo (motor/legenda_composta.py, o mesmo encaixe em todo estilo, 2026-12-04):
    a legenda.composta dele (estilo Amanda, medida nas referências) ou os mesmos valores tirados da legenda do estilo:
    tamanho, espaçamento, largura, a distância entre as linhas (da entrelinha, ou da folga das linhas na legenda palavra
    por palavra) e a escala do destaque. Uma conta só: a composição e a prévia do celular."""
    S = legenda_da_opcao(S)                 # o estilo cru: a legenda da opção marcada (a lista única)
    L = (S or {}).get("legenda") or {}
    peso = (L.get("composta") or {}).get("peso") if isinstance(L.get("composta"), dict) else None
    peso = peso or L.get("peso") or ((S or {}).get("fonte") or {}).get("peso")    # a grossura em que a legenda é desenhada
    if isinstance(L.get("composta"), dict):
        c = dict(L["composta"])
        c["pequena_px"] = c.get("pequena_px", L.get("tamanho_px", 62))
        c["peso"] = peso
        return c
    e = _em(L.get("espacamento"))
    lg = str(L.get("largura") or "82%")
    xh = L.get("altura_x") or (altura_x(fonte) if fonte else 0.5)
    dist = L.get("folga_linhas", 0.65) * xh if L.get("palavra_por_palavra") else float(L.get("entrelinha", 1.2)) - xh
    c = {"pequena_px": L.get("tamanho_px", 62), "espacamento_pequena": e, "espacamento_grande": e,
         "largura_max": float(lg.rstrip("%")) / 100 if lg.endswith("%") else 0.82,
         "distancia_em": round(max(0.05, dist), 3), "distancia_mesmo_tamanho_em": round(max(0.05, dist), 3), "peso": peso,
         "vao_grupos_em": 0}      # as linhas do plano (grupos) com a mesma distância das linhas
    esc = (L.get("destaque") or {}).get("escala")
    if esc:
        c["razao"] = c["razao_media"] = esc
    return c


def partes_sombra(css):
    """"0 0 4px rgba(..), 0 2px 10px rgba(..)" -> ["0 0 4px rgba(..)", "0 2px 10px rgba(..)"] (vírgulas fora dos parênteses)"""
    out, nivel, atual = [], 0, ""
    for ch in str(css or ""):
        nivel += ch == "("
        nivel -= ch == ")"
        if ch == "," and not nivel:
            out.append(atual.strip())
            atual = ""
        else:
            atual += ch
    return [x for x in out + [atual.strip()] if x and x != "none"]


def sombra_legenda(S):
    """a sombra das letras em números {opacidade, desfoque_px, desce_px}: a do estilo (em números, ou a 1ª do CSS)"""
    sh = ((S or {}).get("legenda") or {}).get("sombra")
    if isinstance(sh, dict):
        return sh
    import re as _re
    for p in partes_sombra(sh):
        n = [float(x[:-2] if x.endswith("px") else x) for x in _re.split(r"rgba?\(|#", p)[0].split() if _re.fullmatch(r"-?[0-9.]+(px)?", x)]
        op = _re.search(r"rgba\([^)]*,\s*([0-9.]+)\)", p)
        if len(n) >= 3:
            return {"opacidade": float(op.group(1)) if op else 0.35, "desfoque_px": n[2] / 2, "desce_px": round(n[1])}
    return {"opacidade": 0.35, "desfoque_px": 6, "desce_px": 3}


def jeitos_por_codigo(S):
    """{código: jeito} da tabela única (layouts_de), com os valores do estilo: a conta que todo leitor faz (pente fino
    2026-12-05: a mesma linha repetida em 9 arquivos)."""
    L = layouts_de(S or {})
    return {it["codigo"]: it for g in ("bases", "insercao") for it in L.get(g) or []}


# CAIXA NO TOPO (2026-12-05, "Virar um jeito da lista": a caixa do topo do Shelby Sapp vira o jeito "LCT", de todo
# estilo): uma caixa fixa no alto com a foto ou um cartão de frase, ela embaixo. As medidas vêm do estilo (padrao.json ->
# caixa_topo); sem elas, as de fábrica (as do Shelby Sapp). O cartão de frase (cartoes) também: sem valores, os de fábrica.
CAIXA_TOPO_FABRICA = {"topo": 0.17, "largura": 0.66, "proporcao": 1.7778, "raio_px": 0}
CARTAO_FRASE_FABRICA = {"paleta_neutra": {"pedra": "#DCD5CA", "papel": "#F4F1EB", "areia": "#E7E0D4", "taupe": "#A89B88",
                                          "carvao": "#2A2724", "texto_escuro": "#2A2724", "texto_claro": "#F2EDE4"},
                        "tamanho_frase_px": 70, "tamanho_destaque_px": 112, "tamanho_titulo_px": 76, "grao": True,
                        "carvao_degrade": ["#4A4540", "#2E2B27", "#1E1C1A"], "cor_itens": "#4A443D", "itens_px": 32,
                        "margem_px": [36, 44], "traco_px": [90, 3], "vao_traco_px": 14, "largura_base_px": 713}


def caixa_do_topo(S):
    """a caixa do jeito Caixa no topo pro estilo S: {"topo", "largura", "proporcao", "raio_px", "caixa" (% x0, y0, x1, y1)}."""
    C = dict(CAIXA_TOPO_FABRICA)
    C.update({k: v for k, v in ((S or {}).get("caixa_topo") or {}).items() if not k.startswith("_")})
    alt = C["largura"] * 1080 / C["proporcao"] / 1920
    C["caixa"] = [round((1 - C["largura"]) / 2 * 100, 3), round(C["topo"] * 100, 3), round((1 + C["largura"]) / 2 * 100, 3),
                  round((C["topo"] + alt) * 100, 3)]
    return C


def cartao_frase_de(S):
    """os valores do cartão de frase (a paleta e os tamanhos) do estilo S, com os de fábrica no que faltar."""
    import copy
    C = copy.deepcopy(CARTAO_FRASE_FABRICA)
    for k, v in ((S or {}).get("cartoes") or {}).items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(C.get(k), dict):
            C[k].update(v)
        else:
            C[k] = v
    return C


def layouts_de(S):
    """{"bases": [...], "insercao": [...]}: a tabela ÚNICA de jeitos (motor/layouts_universais.json), igual em todo estilo
    (2026-12-04: "todos os estilos tenham a mesma lógica de construção"), com os valores do estilo: cantos e sombra das
    mídias à frente (padrao.json -> cards; sem eles, os da tabela), os cantos escolhidos nas Escolhas (_bordas), a área
    segura no alto das filas e o centro da legenda dela falando (legenda.posicao; sem ele, o da tabela)."""
    import copy
    U = copy.deepcopy(_universais())
    cards = S.get("cards") if isinstance(S.get("cards"), dict) else None
    cams = list(_camadas_midia(U))
    if cards is not None:
        raio = round((cards.get("raio_px") or 0) / 1080 * 100, 3)
        sombra = bool(cards.get("sombra")) and cards.get("sombra") != "none"
        for l in U["insercao"]:
            if isinstance(l.get("fila"), dict):
                l["fila"]["raio_pct"], l["fila"]["sombra"] = raio, sombra
            for c in l.get("camadas") or []:
                if c.get("tipo") == "midia" and not c.get("moldura_pct") and (c.get("caixa") or [0, 0, 0, 0])[2] - (c.get("caixa") or [0, 0, 0, 0])[0] < 95:
                    c["raio_pct"], c["sombra"] = raio, sombra
    if S.get("_bordas") in BORDAS:
        for c in cams:
            c["raio_pct"] = 0 if S["_bordas"] == "reta" else (c.get("raio_pct") or BORDA_RAIO_PCT)
    _ts = tela_segura(S)       # nada nos botões do Instagram (topo) nem abaixo da margem de baixo
    _seg_topo = round(_ts["seguro_topo"] * 100 + 1, 2)
    for l in U["insercao"]:
        F = l.get("fila")
        if isinstance(F, dict) and F.get("zona_topo"):
            F["zona_topo"] = [F["zona_topo"][0], max(F["zona_topo"][1], _seg_topo)] + F["zona_topo"][2:]
    U["insercao"].append(layout_cartao(S, cards or {}))
    # ela falando: a legenda no centro que o estilo dá (padrao.json -> legenda.posicao, o centro do bloco)
    _pos = (S.get("legenda") or {}).get("posicao")
    if isinstance(_pos, (int, float)):
        for l in U["bases"]:
            if any(c.get("tipo") == "pessoa" for c in l.get("camadas") or []):
                l["legenda_centro"] = round(_pos * 100, 3)
    # o jeito com a caixa do estilo (Caixa no topo): a caixa, os cantos e o centro da legenda dela falando, pelos valores
    for l in U["insercao"]:
        if l.get("caixa_do_estilo") == "caixa_topo":
            _cx = caixa_do_topo(S)
            for c in l.get("camadas") or []:
                if c.get("tipo") == "midia":
                    c["caixa"], c["raio_pct"] = list(_cx["caixa"]), round(_cx["raio_px"] / 1080 * 100, 3)
            if isinstance(_pos, (int, float)):
                l["legenda_centro"] = round(_pos * 100, 3)
    return {"bases": U["bases"], "insercao": U["insercao"]}


def estilos_de(S):
    """jeitos de mostrar da aba Mídias: a mesma lista, com os mesmos nomes, em todo estilo (o "Cartão do estilo" desenhado
    do mesmo jeito em todos)."""
    return list(_universais()["estilos_painel"])


# Topo maior e Embaixo maior (Amanda, 2026-11-17: "as 2 opções de tamanho" e "você desliza"): a foto ocupa uma faixa de
# lado a lado e ela desliza (desce no Topo maior, sobe no Embaixo maior); conta no montar_layouts.desliza_trecho
MAIORES = {"L09": "L09G", "L15": "L15G"}
# jeitos de mostrar que existem em TODO padrão, atual e novo (Amanda, 2026-11-18): o Topo mesclado (era só do padrão amanda)
SEMPRE = ("LTM", "LTD")   # + Tela dividida (Amanda, 2026-11-18)
# A DIVISÃO DE CADA MOMENTO (Amanda, 2026-12-10, no IMG_1252: "subir o espaço que a irit ocupa, para tapar a legenda do
# vídeo do fundo"; "Criar o ajuste no editor"): na Tela dividida e no Topo mesclado ela sobe a parte dela só naquele momento
# (edicao.json -> trecho "divisao_sobe", % da altura da tela, de DIVISAO_PASSO em DIVISAO_PASSO até DIVISAO_MAX). A mídia
# fica do mesmo tamanho e no mesmo lugar; o degradê, a legenda da divisão e o lugar dela sobem juntos, então o pé da mídia
# (onde costuma estar o texto escrito do vídeo de fundo) some no degradê. Igual em todo estilo: o estilo só dá os valores
# do jeito (layouts_universais -> mesclado).
DIVISAO_PASSO = 2
DIVISAO_MAX = 20


def divisao_sobe(t):
    """quanto a parte dela sobe neste momento (0 = a do jeito), preso ao passo e ao máximo."""
    try:
        k = float((t or {}).get("divisao_sobe") or 0)
    except (TypeError, ValueError):
        return 0
    return max(0, min(DIVISAO_MAX, round(k / DIVISAO_PASSO) * DIVISAO_PASSO))


def mesclado_do_trecho(ms, t):
    """os valores do jeito (Tela dividida / Topo mesclado) já com a divisão deste momento."""
    k = divisao_sobe(t)
    if not ms or not k:
        return ms
    m = dict(ms)
    if m.get("divisao_pct"):
        m["divisao_pct"] = m["divisao_pct"] - k
    if m.get("cabeca_pct"):
        m["cabeca_pct"] = m["cabeca_pct"] - k
    if m.get("degrade"):
        m["degrade"] = [m["degrade"][0] - k, m["degrade"][1] - k]
    return m


def degrade_do_trecho(deg, t):
    """o degradê de uma camada de mídia neste momento (sobe junto com a divisão)."""
    k = divisao_sobe(t)
    return [deg[0] - k, deg[1] - k] if deg and k else deg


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
    if inclinar or (peso and fx["variavel"]):
        # fonte com todas as grossuras num arquivo só (2026-12-03, conserto): quem desenha a letra (a legenda em imagem do
        # estilo Amanda, a prévia, o Narrado, as medidas do CapCut) recebe a fonte NAQUELA grossura; antes caía na mais fina
        return fonte_estatica(arq, peso, inclinar, pasta)
    return arq


def arquivo_tela(arq, peso=None, inclinar=False, pasta=None):
    """o arquivo que a tela desenha (o mesmo do @font-face, Projeto.faces_css), pra medir e desenhar a letra igual ao
    vídeo: a fonte variável inteira (a grossura e o tamanho óptico vão pelos eixos, legenda_composta.truetype; 2026-12-04,
    conserto: a cópia numa grossura prendia o tamanho óptico de texto miúdo, e a palavra medida saía mais larga que a
    desenhada) ou, na família de arquivos e no itálico feito pelo motor, o arquivo daquela grossura."""
    if faixa_familia(arq)["variavel"] and not inclinar:
        return arq
    return arquivo_peso(arq, peso, inclinar, pasta)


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
    # a grossura que a fonte tem primeiro, depois o ajuste dela: a mesma conta da página (2026-12-09, decisão dela
    # "Corrigir": com o estilo pedindo mais do que a fonte tem, a página mostrava uma grossura e o vídeo saía com outra).
    # Ajuste 0: igual a antes. Família de arquivos: o peso que existe mais perto
    lim = lambda w: prender_peso(prender_peso(int(w), fx) + delta, fx, delta)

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
        for v in list((leg.get("variacoes") or {}).values()) + [leg.get("frase"), leg.get("blocos")]:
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
        # reaberto "igual à entregue" (2026-12-09, decisão dela "Fica no estilo da entrega"): o estilo guardado na entrega
        # vale em todo Salvar e refazer e na nova entrega, até ela pedir o estilo atualizado (projeto.json ->
        # estilo_da_entrega, gravado pelo reabrir.py). Quem pede outro estilo na hora (a prévia das Escolhas) vem antes
        if not fixo and self.p.get("estilo_da_entrega"):
            _f = os.path.join(self.dir, self.p["estilo_da_entrega"])
            fixo = _f if os.path.isfile(_f) else None
        self.estilo_arquivo = fixo or os.path.join(self.padrao_dir, "padrao.json")
        self.S = json.load(open(self.estilo_arquivo, encoding="utf-8"))
        if tem_palavras_destaque(self.S) and not self.S.get("palavras_chave"):    # estilo novo de cartão: as de fábrica
            self.S["palavras_chave"] = palavras_chave_de(self.S)
        if efeitos_legenda(self.S)["glow"] and isinstance(self.S.get("legenda"), dict) and not self.S["legenda"].get("glow"):
            self.S["legenda"]["glow"] = GLOW_UNIVERSAL       # glow em todo estilo de cartão (2026-11-19)
        # Estilo da legenda: a lista única do editor (config.LEGENDA_OPCOES, Amanda 2026-12-05: "Uma lista só"); a escolha
        # dela em projeto.json -> "legenda_estilo" (sem escolha: a marcada pelo estilo, legenda.estilo_padrao)
        # VE_LEGENDA_ESTILO: o servidor pede os blocos de um estilo de legenda pro celular das Escolhas (2026-11-19)
        self.S = legenda_da_opcao(self.S, os.environ.get("VE_LEGENDA_ESTILO") or self.p.get("legenda_estilo"))
        # Tamanho da legenda escolhido nas Escolhas (Amanda, 2026-11-14): PORTA ÚNICA — todo o motor lê o padrão por aqui,
        # então montagem, storyboard, preview, conferência, Ajuste fino e CapCut usam o mesmo tamanho. Só a proporção muda.
        self.S = escalar_legenda(self.S, self.p.get("legenda_escala"))
        self.S = escalar_titulo(self.S, self.p.get("titulo_escala"))     # tamanho do título (2026-12-09), a mesma porta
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
        # grossura só do título (2026-12-09, "Grossura só do título"): depois da de todos os textos, a mesma conta
        self.titulo_pesos = lambda S=self.S, fx=fx: pesos_do_titulo(S, fx)      # o painel do Ajuste fino (ajuste.py linha)
        self.S = ajustar_peso_titulo(self.S, self.p.get("titulo_peso_delta"), fx)
        # caixa escolhida (Detalhes da fonte, 2026-11-18): as regras de caixa do padrão saem — o texto já vem na caixa
        # dela (aplicar_caixa), e nenhum gerador muda de novo
        self.caixa = self.p.get("fonte_caixa") if self.p.get("fonte_caixa") in CAIXAS else None
        if self.caixa:
            import copy as _c
            self.S = _c.deepcopy(self.S)
            for k in ("legenda", "titulo"):
                if isinstance(self.S.get(k), dict):
                    self.S[k]["caixa"] = "normal"          # o texto já vem na caixa dela (um valor só: caixa_da_legenda)
                    self.S[k].pop("maiusculas", None), self.S[k].pop("minusculas", None)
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
        """o plano (edicao.json). Plano antigo (cartões, "gancho"): convertido pro plano único e gravado uma vez, sob a
        trava (config.plano_unico); todo programa que lê por aqui já recebe o formato novo."""
        E = json.load(open(self.path("edicao.json"), encoding="utf-8"))
        if plano_antigo(E):
            import json_seguro
            try:
                with json_seguro.trava(self.path("edicao.json")):
                    E = json.load(open(self.path("edicao.json"), encoding="utf-8"))
                    if plano_antigo(E):
                        E = plano_unico(E, self.S)
                        json_seguro.gravar(self.path("edicao.json"), E)
            except OSError:        # outro programa segura a trava: converte só aqui, grava na próxima vez
                E = plano_unico(E, self.S)
        return E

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

    def fonte_tela(self, peso=None):
        """o arquivo da fonte do vídeo que a tela desenha naquela grossura (config.arquivo_tela)"""
        return arquivo_tela(self.fonte_video()[0], peso, self.fonte_inclinar, self.path("cache", "fontes"))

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



# o texto atrás de fábrica (os valores de Amanda 2, Elegante e Shelby Sapp, iguais nos três): o plano que traz o texto
# atrás num estilo sem esses valores (ela trocou de estilo) monta igual, nunca quebra (pente fino 2026-12-05)
TEXTO_ATRAS_FABRICA = {"tamanho_px": 250, "largura": 0.8, "topo": 0.155, "espacamento": -0.045, "sombra": 0.35}


def janelas_logo_clara(E, assets, limiar):
    """[(de, ate)] em que a logo troca pra versão clara: o trecho do Topo mesclado (a imagem no alto, atrás da logo) cuja
    imagem é escura no canto da logo (a média do canto de cima à direita abaixo do `limiar` do estilo). Uma conta só pra
    composição e o projeto do CapCut (pente fino 2026-12-05: era lida do fundo mesclado antigo, que virou o Topo mesclado)."""
    import cv2
    out = []
    for t in (E or {}).get("trechos") or []:
        m = (t.get("midias") or {}).get("midia_topo") if t.get("layout") == "LTM" else None
        arq = m if isinstance(m, str) else (m or {}).get("arquivo")
        im = cv2.imread(os.path.join(assets, arq), cv2.IMREAD_GRAYSCALE) if arq else None
        if im is not None:
            h, w = im.shape
            if float(im[int(h * .05):int(h * .25), int(w * .65):].mean()) < limiar:
                out.append((t["de"], t["ate"]))
    return out


def texto_atras_de(S):
    """os valores do texto atrás do estilo, ou os de fábrica."""
    return (S or {}).get("texto_atras") or TEXTO_ATRAS_FABRICA


# a thumbnail do YouTube no celular entrando na tela (ela não cabe sem cortar): vai inteira neste jeito, em todo estilo
# (pente fino 2026-12-05: só o estilo Amanda tinha o valor; Embaixo desde 2026-11-17)
JEITO_DA_THUMB_YOUTUBE = "L15"


def e_thumb_youtube(o):
    """opção do midias.json que é a thumbnail de um vídeo do YouTube (foto 16:9 com título escrito): nunca é cortada
    (Amanda, 2026-11-11) — entra inteira; no celular (layout com moldura) vira o JEITO_DA_THUMB_YOUTUBE, em todo estilo."""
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



def _sem_extensao(n):
    import re as _re
    return _re.sub(r"[\s._-]+", " ", os.path.splitext(os.path.basename(str(n or "")))[0]).strip().lower()


def nome_da_opcao(o):
    """o nome de uma foto ou vídeo pra ela ler (storyboard): o título da opção; nunca o nome do arquivo (Amanda: "o nome
    da foto, nunca o do arquivo"). Arquivo dela sem título de verdade (o título é o nome do arquivo que ela mandou) =
    "Sua foto" / "Seu vídeo"; opção sem nome = "Foto" / "Vídeo"."""
    o = o or {}
    t = str(o.get("titulo") or "").strip()
    video = o.get("tipo") == "video" or os.path.splitext(str(o.get("arquivo") or o.get("local") or ""))[1].lower() in (".mp4", ".mov", ".webm", ".m4v")
    arqs = {_sem_extensao(o.get(k)) for k in ("arquivo", "local", "link", "link_imagem") if o.get(k)}
    if t and _sem_extensao(t) not in arqs and not (o.get("seu") and o.get("fonte") == "Seu arquivo"):
        return t
    if o.get("seu"):
        return "Seu vídeo" if video else "Sua foto"
    return "Vídeo" if video else "Foto"


def nome_do_arquivo_de_midia(caminho):
    """sem a opção à mão (só o arquivo): "Foto" / "Vídeo" pelo tipo, nunca o nome do arquivo."""
    return "Vídeo" if os.path.splitext(str(caminho or ""))[1].lower() in (".mp4", ".mov", ".webm", ".m4v") else "Foto"



def caixa_na_tela(c):
    """a caixa que ela arrastou ou redimensionou no Ajuste fino ([x0, y0, x1, y1] em % da tela) inteira dentro da tela:
    nunca maior que a tela (diminui por igual) e empurrada pra dentro, sem mudar o tamanho (a conferência completa achou
    um Cartão salvo em 85–107 %, metade fora do vídeo)."""
    x0, y0, x1, y1 = (float(v) for v in c)
    w, h = max(1.0, x1 - x0), max(1.0, y1 - y0)
    k = min(1.0, 100.0 / w, 100.0 / h)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = w * k, h * k
    x0 = min(max(cx - w / 2, 0.0), 100.0 - w)
    y0 = min(max(cy - h / 2, 0.0), 100.0 - h)
    return [round(x0, 2), round(y0, 2), round(x0 + w, 2), round(y0 + h, 2)]


def mmss(t):
    """a hora que ela lê, igual em toda aba e todo aviso (2026-12-03): o segundo mais perto (6,98 s = 0:07)."""
    s_ = int(round(max(0.0, float(t or 0))))
    return f"{s_ // 60}:{s_ % 60:02d}"


def arquivo_do_rosto(pasta):
    """o arquivo do mapa do rosto do vídeo cortado (um lugar só pra todo leitor: a montagem, a aba Mídias e a prévia do
    celular): o do vídeo inteiro (cache/rosto.json) e, enquanto ele não existe, o rápido feito logo depois do corte
    (cache/rosto_rapido.json); sem mapa, None."""
    return next((f for f in (os.path.join(pasta, "cache", n) for n in ("rosto.json", "rosto_rapido.json")) if os.path.exists(f)), None)


def mapa_do_rosto(pasta):
    """o mapa do rosto (arquivo_do_rosto): lista de [tempo, x0, topo, x1, queixo] em frações da tela; sem mapa, []."""
    f = arquivo_do_rosto(pasta)
    return (json.load(open(f, encoding="utf-8")).get("rostos") or []) if f else []


def amostra_do_rosto(R, t):
    """a amostra do mapa do rosto (R = mapa_do_rosto) mais perto do instante t: [tempo, x0, topo, x1, queixo]; sem mapa, None."""
    return min(R, key=lambda f: abs(f[0] - t)) if R else None


def rosto_no_trecho(R, a, b, modo="mediana", folga=0.2, perto_se_vazio=True, ate_aberto=False):
    """O ROSTO NUM TRECHO, UMA CONTA SÓ (todo leitor do mapa do rosto: montagem, storyboard, Ajuste fino, efeitos, folha
    do caderno, prévias): a caixa [x0, topo, x1, queixo] das amostras do mapa (R = mapa_do_rosto) entre a - folga e
    b + folga (ate_aberto: sem a do instante b + folga), pela mediana de cada lado ("mediana"), pela amostra do meio da
    lista ordenada ("meio") ou pelo pior caso, o maior espaço que o rosto ocupa ("pior": o lugar de algo que nunca pode
    encostar nele); sem amostra no trecho, a mais perto do começo (perto_se_vazio) ou None."""
    fs = [f[1:5] for f in R if a - folga <= f[0] and (f[0] < b + folga if ate_aberto else f[0] <= b + folga)]
    if not fs:
        r = amostra_do_rosto(R, a) if perto_se_vazio else None
        return [float(v) for v in r[1:5]] if r else None
    if modo == "meio":
        return [sorted(v)[len(v) // 2] for v in zip(*fs)]
    if modo == "pior":
        return [min(f[0] for f in fs), min(f[1] for f in fs), max(f[2] for f in fs), max(f[3] for f in fs)]
    import statistics
    return [float(statistics.median(v)) for v in zip(*fs)]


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
    """os programas que remontam o vídeo, na ordem, conforme o estilo (porta única: preview, storyboard, Ajuste fino,
    conferência, restauração, entrega). Narrado (produzido): plano das trocas + vídeo das imagens + composição; Caderno:
    a música, o quadro dela (motor/caderno.py) e a composição. TODO estilo em que ela aparece, o mesmo caminho (2026-12-04, "todo estilo é montado pelo mesmo
    montador do estilo Amanda"): o "Sem zoom" (zooms_dinamicos), o vídeo-base com o fundo mesclado/texto atrás
    (compor_camadas, só quando tem), a montagem (montar_layouts: o zoom, os jeitos de mostrar e o som) e a composição.
    Cada passo pula sozinho quando nada dele mudou. alex-cooper-video, 2026-11-16: o preview chamava o montar_layouts.py
    num padrão narrado e quebrava."""
    if (S or {}).get("modo") == "narrado":
        return ["narrado.py", "montar_narrado.py", "gerar.py"]
    if (S or {}).get("modo") == "caderno":      # Tutorial Caderno: a música (som.py), o quadro dela e a composição de todo estilo
        return ["som.py", "caderno.py", "gerar.py"]      # o som sempre: a mistura única leva o volume final
    return ["zooms_dinamicos.py", "compor_camadas.py", "montar_layouts.py", "gerar.py"]


def zooms_dela(E):
    """os zooms que valem por cima do zoom automático (edicao.json -> zooms_forcados): a escolha dela (storyboard, Ajuste
    fino), o "Sem zoom" e o plano congelado no Duplicar ou na ordem nova ("fixo"). Os "dinamico" com zoom e sem "fixo"
    eram o plano automático dos estilos de cartões (até 2026-12-04): o automático agora é um só, o da montagem
    (ZOOM_REGRAS), e eles não contam. Porta única: montar_layouts, Ajuste fino, storyboard."""
    def sem(f):
        return (f.get("corte") or "sem") == "sem" and (f.get("animado") or "sem") == "sem"
    fz = [f for f in (E or {}).get("zooms_forcados") or [] if not f.get("dinamico") or f.get("fixo") or sem(f)]
    if (E or {}).get("quadros_unidos"):   # o trecho unido tem um zoom só, o do começo dele (Amanda, 2026-12-08: "Um card só, na hora")
        import regras
        fz = regras.zooms_da_uniao(fz, regras.unioes_que_valem(E["quadros_unidos"], E.get("trechos")))   # imagem que entrou depois desfaz
    return fz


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
# em memória, na composição: gerar_layouts.py).
CAIXAS = ("normal", "maiusculas", "minusculas")


def caixa_da_legenda(L):
    """a caixa da legenda do estilo, um valor só (2026-12-04, estilos pela mesma lente): padrao.json -> legenda.caixa,
    com as mesmas palavras da escolha dela nos Detalhes da fonte: "maiusculas", "minusculas" ou "normal" (como foi
    falada). Estilo de antes (os dois sim/não "maiusculas" e "minusculas") é lido igual; sem nada, maiúsculas."""
    L = L or {}
    if L.get("caixa") in CAIXAS:
        return L["caixa"]
    if L.get("minusculas"):
        return "minusculas"
    return "maiusculas" if L.get("maiusculas", True) else "normal"


def caixa_de(d, padrao="normal"):
    """a caixa de um texto do estilo, um nome só em todo lugar (2026-12-04, estilos pela mesma lente): <bloco>.caixa com as
    palavras da escolha dela nos Detalhes da fonte ("maiusculas", "minusculas", "normal"); estilo de antes, o sim/não
    <bloco>.maiusculas (sim = "maiusculas", não = "normal"); sem nada, `padrao`."""
    d = d or {}
    if d.get("caixa") in CAIXAS:
        return d["caixa"]
    if "maiusculas" in d:
        return "maiusculas" if d["maiusculas"] else "normal"
    return padrao


def caixa_do_titulo(T):
    """a caixa do título do começo (titulo.caixa; estilo de antes: titulo.maiusculas); sem valor = como foi escrito."""
    T = T or {}
    if T.get("caixa") in CAIXAS:
        return T["caixa"]
    return "maiusculas" if T.get("maiusculas") else "normal"


# O TÍTULO DO COMEÇO, UM SÓ (2026-12-04, estilos pela mesma lente): todo valor do título mora em padrao.json -> "titulo",
# e o jeito dele é um valor, titulo.forma: "encher" (as letras enchem a largura, com as fotos da colagem quando o plano
# tem; Shelby Sapp), "bloco" (tamanho fixo no lugar do estilo, que desvia do rosto; Amanda 2, Elegante) ou "alto" (tamanho
# fixo no alto da tela; estilo Amanda). Estilo de antes (textos.gancho, sem forma) é lido igual. Porta única: a composição,
# as medidas do CapCut, a prévia do celular e a miniatura do estilo.
TITULO_ALTO = {"tamanho_px": 76, "posicao": 0.15, "lados": 0.09, "entrelinha": 1.08, "espacamento": "-0.02em"}


def titulo_do_estilo(S):
    S = S or {}
    t = dict(S["titulo"]) if isinstance(S.get("titulo"), dict) else {}
    g = (S.get("textos") or {}).get("gancho") if isinstance(S.get("textos"), dict) else None
    if not t.get("forma"):
        t["forma"] = "encher" if t.get("largura_alvo") else "bloco" if t.get("tamanho_px") else "alto"
    if t["forma"] == "alto":
        if isinstance(g, dict):        # estilo de antes: textos.gancho (px, topo e lados em %, espaçamento em em)
            velho = {"tamanho_px": g.get("px"), "posicao": g["topo"] / 100 if "topo" in g else None,
                     "lados": g["lados"] / 100 if "lados" in g else None, "entrelinha": g.get("entrelinha"),
                     "espacamento": f'{g["espacamento"]}em' if "espacamento" in g else None, "peso": g.get("peso"),
                     "duracao_s": g.get("duracao_s")}
            t.update({k: v for k, v in velho.items() if v is not None and k not in t})
        for k, v in TITULO_ALTO.items():
            t.setdefault(k, v)
    return t


def tem_titulo_proprio(S):
    """o estilo tem valores de título (titulo ou, num estilo de antes, textos.gancho)? Sem eles a prévia não mostra título."""
    S = S or {}
    return isinstance(S.get("titulo"), dict) and bool(S["titulo"]) or isinstance((S.get("textos") or {}).get("gancho"), dict)


def pct(fracao):
    """fração da tela em %, sem resto de conta (0.15 -> 15; 0.355 -> 35.5)."""
    v = round(fracao * 100, 9)
    return int(v) if v == int(v) else v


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
    # o título que ELA digitou ("Escrever o meu" nas Escolhas, ou mudado no Ajuste fino) sai exatamente como ela escreveu
    # no "Abc" (2026-12-09: "VENDA MAIS EM 2027" virava "Venda mais em 2027"); os sugeridos seguem a regra de 18/11
    if isinstance(E.get("titulo"), dict) and E["titulo"].get("linhas") and not (modo == "normal" and E["titulo"].get("como_escrito")):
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
    Porta única: gerar_layouts.py e a linha do tempo."""
    for x in (E or {}).get("legendas_tempo") or []:
        if x.get("i") == i and x.get("j") == j:
            return float(x["de"]), float(x["ate"])
    return None


def cartao_momento(t):
    """o trecho do Cartão do estilo (layout "CARD") vai montado no vídeo (layout_cartao)? Só com animação: a animação
    das fotos (mural, faixas, órbita...) é a da montagem, a mesma de todo jeito de mostrar. Com uma ou várias fotos ou
    vídeos (lado a lado embaixo do queixo), o cartão é desenhado por cima pela composição, em todo estilo (2026-12-04).
    Porta única da montagem, da composição e das prévias."""
    if not isinstance(t, dict) or t.get("layout") != "CARD":
        return False
    return bool(t.get("animacao"))


# ---- PLANO ÚNICO (unificação, parte 2a, 2026-12-04: "o estilo nada mais é do que uma união de vários elementos que estão
# disponíveis para todos os estilos") ----------------------------------------------------------------------------------
# Todo estilo guarda o mesmo plano (o formato do estilo Amanda): edicao.json -> "trechos" de 0 a D, um jeito de mostrar
# ("layout") por trecho, as mídias em "midias" {placeholder: {arquivo, caixa, ajuste, inicio, mov, som, lugar}}. O Cartão
# do estilo é um trecho "CARD" (mídia em "card"; "tipo" card | card-pequeno | noticia | tela-cheia); "só você falando" é
# "B1". O título do começo é um só: "titulo" {de, ate, linhas, subtitulo?, colagem?}. Plano antigo (cartões em "cards",
# título em "gancho") vira este UMA vez, quando o vídeo é aberto (Projeto.edicao), e as chaves velhas saem.
BASES_FALANDO = ("B1", "B2", "B3", "B4")
_CAMPOS_MIDIA = ("caixa", "ajuste", "inicio", "mov", "som", "lugar")       # do cartão antigo pra mídia do trecho


def plano_antigo(E):
    return isinstance(E, dict) and ("cards" in E or "gancho" in E or "topo_mesclado" in E or "caixa_topo" in E)


def _ph_do_jeito(LAYS, cod):
    """o lugar da 1ª mídia do jeito (o mesmo que a montagem usava pros cartões)."""
    L = LAYS.get(cod) or {}
    phs = (L.get("fila") or {}).get("placeholders") or [c["placeholder"] for c in L.get("camadas") or [] if c.get("tipo") == "midia"]
    return phs[0] if phs else "card"


def trecho_do_cartao(c, LAYS):
    """um cartão do plano antigo como trecho do plano único, sem perder nada: o jeito vira o layout (sem jeito = "CARD";
    "B1" = tirado, com a mídia guardada em "_midias_antes" como o Ajuste fino guarda), as mídias a mais viram "<ph>#2"…,
    a caixa, o ajuste, o início, o movimento, o som e o lugar vão na mídia, o resto fica no trecho (tipo, animação…).
    As mídias a mais levam "_extra" (as que ela escolheu a mais na aba Mídias: o aplicar_midias troca quando ela muda)."""
    lay = c.get("jeito") or "CARD"
    ph = _ph_do_jeito(LAYS, "CARD" if lay in BASES_FALANDO else lay)
    m = dict({"arquivo": c["arquivo"]} if c.get("arquivo") else {}, **{k: c[k] for k in _CAMPOS_MIDIA if c.get(k) is not None})
    ms = dict({ph: m} if m else {}, **{f"{ph}#{n}": {"arquivo": x, "_extra": True} for n, x in enumerate(c.get("extras") or [], start=2)})
    t = {"de": c["de"], "ate": c["ate"], "layout": lay}
    if ms:
        t["_midias_antes" if lay in BASES_FALANDO else "midias"] = ms
    if c.get("animacao_midias"):
        t["animacao_midias"] = [x if isinstance(x, dict) else {"arquivo": x} for x in c["animacao_midias"]]
    fora = ("de", "ate", "jeito", "arquivo", "extras", "animacao_midias") + _CAMPOS_MIDIA
    t.update({k: v for k, v in c.items() if k not in fora and v is not None})
    return t


def _por_cima(trechos, novo):
    """o trecho novo entra no tempo dele; o que estava ali fica antes e depois dele."""
    out = []
    for t in trechos:
        if t["ate"] <= novo["de"] + 0.001 or t["de"] >= novo["ate"] - 0.001:
            out.append(t)
            continue
        if t["de"] < novo["de"] - 0.02:
            out.append(dict(t, ate=novo["de"]))
        if t["ate"] > novo["ate"] + 0.02:
            out.append(dict(t, de=novo["ate"]))
    return sorted(out + [novo], key=lambda t: t["de"])


def plano_unico(E, S):
    """o plano antigo no formato único (uma cópia; o plano que já é único volta como está). Idempotente."""
    if not plano_antigo(E):
        return E
    import copy as _cp
    E = _cp.deepcopy(E)
    G = E.pop("gancho", None)
    if isinstance(G, dict) and not isinstance(E.get("titulo"), dict) and (G.get("texto") or "").strip():
        E["titulo"] = dict({k: v for k, v in G.items() if k != "texto"}, linhas=[G["texto"]])
    cs = sorted((c for c in E.pop("cards", None) or [] if isinstance(c, dict) and c.get("ate", 0) > c.get("de", 0)),
                key=lambda c: c["de"])
    # O FUNDO MESCLADO DE ANTES VIRA O JEITO TOPO MESCLADO (2026-12-05, pente fino: um caminho só, o do jeito LTM, com a
    # imagem em degradê no alto e ela recortada na frente): cada trecho do plano antigo (imagens no alto) entra por cima
    # como um trecho "LTM", a 1ª imagem no lugar do jeito e as outras guardadas como a mais (nada se perde)
    tms = [{"de": t["de"], "ate": t["ate"], "layout": "LTM",
            "midias": dict({"midia_topo": {"arquivo": t["imagens"][0]}},
                           **{f"midia_topo#{n}": {"arquivo": x, "_extra": True} for n, x in enumerate(t["imagens"][1:], start=2)})}
           for t in sorted(E.pop("topo_mesclado", None) or [], key=lambda t: t["de"])
           if isinstance(t, dict) and t.get("imagens") and t.get("ate", 0) > t.get("de", 0)]
    if cs:
        LAYS = jeitos_por_codigo(S)
        novos = [trecho_do_cartao(c, LAYS) for c in cs]
        if E.get("trechos"):          # plano que já tinha trechos (nenhum estilo grava os dois): os cartões entram por cima
            tr = sorted(E["trechos"], key=lambda t: t["de"])
            for t in novos:
                tr = _por_cima(tr, t)
        else:                         # o tempo entre os cartões é ela falando (a mesma conta da montagem: buraco de até 0,02 s não vira trecho)
            D, tr, t0 = float(E.get("duracao") or novos[-1]["ate"]), [], 0.0
            for t in novos:
                if t["de"] > t0 + 0.02:
                    tr.append({"de": round(t0, 3), "ate": t["de"], "layout": "B1"})
                tr.append(t)
                t0 = max(t0, t["ate"])
            if t0 < D - 0.02:
                tr.append({"de": round(t0, 3), "ate": D, "layout": "B1"})
        E["trechos"] = tr
    # A CAIXA DO TOPO DE ANTES VIRA O JEITO CAIXA NO TOPO (2026-12-05, "Virar um jeito da lista"): cada item entra por
    # cima como um trecho "LCT", a foto no lugar do jeito ou o cartão de frase (desenhado na caixa pela composição)
    cxs = []
    for it in sorted(E.pop("caixa_topo", None) or [], key=lambda t: t.get("de", 0)):
        if not isinstance(it, dict) or it.get("ate", 0) <= it.get("de", 0):
            continue
        t = {"de": it["de"], "ate": it["ate"], "layout": "LCT"}
        if it.get("tipo") == "imagem" and it.get("arquivo"):
            t["midias"] = {"caixa": {"arquivo": it["arquivo"]}}
        else:
            t["cartao_frase"] = {k: v for k, v in it.items() if k not in ("de", "ate", "tipo")}
        cxs.append(t)
    for novos_ in (tms, cxs):
        if not novos_:
            continue
        tr = sorted(E.get("trechos") or [], key=lambda t: t["de"]) or \
            [{"de": 0.0, "ate": float(E.get("duracao") or novos_[-1]["ate"]), "layout": "B1"}]
        for t in novos_:
            tr = _por_cima(tr, t)
        E["trechos"] = tr
    return E


def jeito_imagem_nova(S):
    """o jeito de mostrar que um momento em que ela só fala ganha com uma imagem, na aba Mídias e no Ajuste fino (a mesma
    conta, 2026-12-05: "O jeito do estilo"): padrao.json -> "jeito_imagem_nova" (Amanda 2, Elegante e Shelby Sapp: o
    Cartão do estilo, "CARD"); sem o valor, "L15" (Embaixo)."""
    return (S or {}).get("jeito_imagem_nova") or "L15"


garantir_path()   # todo programa que importa o config acha o ffmpeg, o ffprobe e o yt-dlp do editor

if __name__ == "__main__":
    if "--instalar-ffmpeg" in sys.argv:
        _d = sys.argv[sys.argv.index("--destino") + 1] if "--destino" in sys.argv else None
        sys.exit(0 if instalar_ffmpeg(_d, forcar="--forcar" in sys.argv) else 1)
    print("uso: python motor/config.py --instalar-ffmpeg [--destino <pasta>] [--forcar]")
