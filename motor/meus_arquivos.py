"""Meus arquivos da marca (Amanda, 2026-12-12: "os vídeos e imagens que eu carrego do meu computador ficarem salvos em uma
pasta da minha marca ... um botão tipo ver meus vídeos salvos ... excluir também vídeos que eu não quero que estejam na
pasta"). Toda foto ou vídeo que ela manda pelo "+ Mandar foto ou vídeo seu" (aba Mídias e Ajuste fino, todo estilo) fica
também em marcas/<marca>/meus-arquivos/, com a lista em meus-arquivos/lista.json. O botão "Ver meus arquivos" mostra a
pasta (os mais usados primeiro) e o escolhido entra no vídeo pelo mesmo caminho do "+" (uma cópia vai pra insercoes/ do
vídeo: tirar da pasta nunca tira de um vídeo). É a pasta da marca: a atualização nunca mexe nela (o .gitignore deixa
marcas/<marca>/<pasta>/ fora do sistema). Cópia de teste (zz-…) nunca guarda nada aqui.

Ela é diferente da biblioteca_midias.py (as mídias da internet que ela escolheu, só quando ela pede no chat): aqui são os
arquivos DELA, e é ela que escolhe usar, clicando.
"""
import hashlib, json, os, re, shutil, subprocess, threading, time

from config import RAIZ

LISTA = "lista.json"
TRAVA = threading.Lock()     # duas mandadas ao mesmo tempo nunca gravam a lista uma por cima da outra
IMG, VID = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic"), (".mp4", ".mov", ".m4v", ".webm")


def marca_do_projeto(pd):
    try:
        with open(os.path.join(pd, "projeto.json"), encoding="utf-8") as fh:
            m = json.load(fh).get("marca") or ""
    except Exception:
        return ""
    return m if m and os.path.isdir(os.path.join(RAIZ, "marcas", m)) else ""


def pasta(marca):
    return os.path.join(RAIZ, "marcas", marca, "meus-arquivos")


def ler(marca):
    try:
        with open(os.path.join(pasta(marca), LISTA), encoding="utf-8") as fh:
            L = json.load(fh)
    except Exception:
        L = {}
    L.setdefault("itens", [])
    # arquivo que sumiu da pasta (ela apagou no Finder) sai da lista
    L["itens"] = [i for i in L["itens"] if os.path.isfile(os.path.join(pasta(marca), i.get("arquivo", "")))]
    return L


def gravar(marca, L):
    d = pasta(marca)
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, LISTA + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(L, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(d, LISTA))


def _md5(caminho):
    h = hashlib.md5()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _miniatura(origem, ext, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    vertical = None
    try:
        if ext in VID:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", origem, "-frames:v", "1",
                            "-vf", "scale='min(400,iw)':-2", dst], capture_output=True, timeout=60)
            if not os.path.isfile(dst):   # vídeo de menos de 1 s
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", origem, "-frames:v", "1",
                                "-vf", "scale='min(400,iw)':-2", dst], capture_output=True, timeout=60)
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                "-of", "csv=p=0", origem], capture_output=True, text=True, timeout=30).stdout.strip().split(",")
            if len(r) == 2 and r[0].isdigit():
                vertical = int(r[1]) > int(r[0])
        else:
            src = origem
            if ext == ".heic" and shutil.which("sips"):
                subprocess.run(["sips", "-s", "format", "jpeg", origem, "--out", dst], capture_output=True, timeout=60)
                src = dst
            from PIL import Image
            im = Image.open(src).convert("RGB")
            vertical = im.height > im.width
            im.thumbnail((400, 400))
            im.save(dst, quality=85)
    except Exception:
        pass
    return vertical


def guardar(pd, origem, nome, mover=False):
    with TRAVA:
        return _guardar(pd, origem, nome, mover)


def guardar_dados(pd, dados, nome):
    """O mesmo, pra quem só tem os bytes (o campo de imagem dos efeitos guarda a foto já reduzida): o original vai pra pasta."""
    import tempfile
    if not dados or os.path.basename(os.path.abspath(pd)).startswith("zz-") or not marca_do_projeto(pd):
        return None
    os.makedirs(pasta(marca_do_projeto(pd)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".entrando-", suffix=os.path.splitext(nome)[1].lower(), dir=pasta(marca_do_projeto(pd)))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(dados)
        return guardar(pd, tmp, nome, mover=True)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def ligar(origem, destino):
    """O mesmo arquivo nos dois lugares sem ocupar o dobro do disco (link do sistema); onde não dá, uma cópia. Cada lugar
    continua independente: apagar um nunca apaga o outro."""
    try:
        os.link(origem, destino)
    except OSError:
        shutil.copy2(origem, destino)


def _no_video(i, pd):
    v = os.path.basename(os.path.abspath(pd))
    if v not in i.setdefault("videos", []):
        i["videos"].append(v)
    i["usos"] = len(i["videos"])           # "usado em N vídeos": cada vídeo conta uma vez


def _guardar(pd, origem, nome, mover=False):
    """Guarda na pasta da marca o arquivo que ela acabou de mandar (origem = a cópia em insercoes/). O mesmo arquivo
    duas vezes (mesmo conteúdo) fica um só. Devolve o item, ou None (sem marca, cópia de teste, tipo que não é foto/vídeo)."""
    if os.path.basename(os.path.abspath(pd)).startswith("zz-"):
        return None
    marca = marca_do_projeto(pd)
    base_, ext = os.path.splitext(os.path.basename(nome))
    ext = ext.lower()
    if not marca or ext not in IMG + VID or not os.path.isfile(origem):
        return None
    d = pasta(marca)
    os.makedirs(d, exist_ok=True)
    L = ler(marca)
    h = _md5(origem)
    for i in L["itens"]:
        if i.get("md5") == h:            # já estava: mandou de novo noutro vídeo = mais um uso
            _no_video(i, pd)
            gravar(marca, L)
            return i
    seguro = re.sub(r"[^A-Za-z0-9._-]+", "-", base_).strip("-")[:60] or "arquivo"
    arq, k = f"{seguro}{ext}", 1
    while os.path.exists(os.path.join(d, arq)):
        k += 1
        arq = f"{seguro}-{k}{ext}"
    if mover:
        os.replace(origem, os.path.join(d, arq))
    else:
        ligar(origem, os.path.join(d, arq))
    mini = os.path.join("miniaturas", os.path.splitext(arq)[0] + ".jpg")
    vertical = _miniatura(os.path.join(d, arq), ext, os.path.join(d, mini))
    item = {"arquivo": arq, "titulo": base_[:80] or "Seu arquivo", "tipo": "video" if ext in VID else "imagem",
            "vertical": vertical, "md5": h, "quando": time.strftime("%Y-%m-%d"), "usos": 1,
            "videos": [os.path.basename(os.path.abspath(pd))]}
    if os.path.isfile(os.path.join(d, mini)):
        item["miniatura"] = mini.replace(os.sep, "/")
    L["itens"].append(item)
    gravar(marca, L)
    return item


def caminho(marca, arquivo):
    """O arquivo da pasta, só se estiver mesmo dentro dela (nada de ../)."""
    d = os.path.realpath(pasta(marca))
    f = os.path.realpath(os.path.join(d, os.path.basename(arquivo or "")))
    if not f.startswith(d + os.sep) or not os.path.isfile(f) or os.path.basename(f) == LISTA:
        raise ValueError("esse arquivo não está mais na sua pasta")
    return f


def usou(pd, arquivo):
    with TRAVA:
        return _usou(pd, arquivo)


def _usou(pd, arquivo):
    """Ela escolheu da pasta pra um vídeo: conta (os mais usados aparecem primeiro)."""
    marca = marca_do_projeto(pd)
    if not marca or os.path.basename(os.path.abspath(pd)).startswith("zz-"):
        return
    L = ler(marca)
    for i in L["itens"]:
        if i.get("arquivo") == arquivo:
            _no_video(i, pd)
            gravar(marca, L)
            return


def listar(marca):
    L = ler(marca)
    itens = list(reversed(L["itens"]))                                  # o mais novo primeiro…
    itens.sort(key=lambda i: -int(i.get("usos") or 0))                   # …e o mais usado antes de tudo
    tam = 0
    for i in itens:
        try:
            tam += os.path.getsize(os.path.join(pasta(marca), i["arquivo"]))
        except OSError:
            pass
    return {"marca": marca, "itens": itens, "tamanho_mb": round(tam / 1e6, 1)}


def tirar(marca, arquivo):
    with TRAVA:
        return _tirar(marca, arquivo)


def _tirar(marca, arquivo):
    """Tira um arquivo da pasta (o clique dela, com a confirmação na página). Nos vídeos em que ela usou, ele continua:
    cada vídeo tem a sua cópia em insercoes/."""
    f = caminho(marca, arquivo)
    L = ler(marca)
    item = next((i for i in L["itens"] if i.get("arquivo") == os.path.basename(f)), None)
    os.remove(f)
    if item and item.get("miniatura"):
        try:
            os.remove(os.path.join(pasta(marca), item["miniatura"]))
        except OSError:
            pass
    L["itens"] = [i for i in L["itens"] if i.get("arquivo") != os.path.basename(f)]
    gravar(marca, L)
    return True
