"""O pedaço do vídeo que ela escolheu no player da aba Mídias (Amanda, 2026-11-23: "quando a mídia é um vídeo, como faço
para selecionar qual parte do vídeo eu quero incluir?" → "Escolher no player").

No player ela clica em "Usar a partir daqui" (ou digita m:ss): a opção ganha `inicio_dela` (segundos no vídeo original).
Este script, pra cada opção ESCOLHIDA que é vídeo com link e cujo `inicio_dela` ainda não foi baixado (`trecho_baixado`):
  - baixa com o yt-dlp só de `inicio_dela` até `inicio_dela` + a duração do momento + 1 s, em
    insercoes/<bruto>/<lugar>_<nome>_a<seg>s.mp4 (nome novo: o pedaço de antes fica, nada é apagado);
  - grava na opção: "arquivo" (o novo), "inicio": 0, "trecho_baixado": inicio_dela;
  - se o vídeo já está montado (edicao.json aponta pro arquivo de antes daquela opção), copia o novo pra
    composicao/assets/img/ e troca o nome no edicao.json (com "inicio": 0).
O storyboard.py recusa enquanto faltar (`faltam`). Vídeo que não baixar: fica na lista do que falta, com o motivo.

Uso: python motor/midias_trecho.py projetos/<slug>          (baixa o que falta)
     python motor/midias_trecho.py projetos/<slug> --ver    (só lista)
"""
import json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, ytdlp_bin  # noqa: E402
import midias_arquivo as MA  # noqa: E402


def _escolhidas(L):
    return L.get("escolhas") or ([L["escolha"]] if L.get("escolha") is not None else [])


def _fim(L, o):
    """até onde o pedaço precisa ir (segundos no vídeo original): o tempo do momento (no "só a mídia", a duração que ela
    escolheu) + 1 s de folga."""
    _d = float(L.get("dur") or 3) if L.get("so_midia") else L["ate"] - L["de"]
    return int(o["inicio_dela"]) + int(round(max(_d, 0.5) + 1))


def _curto(L, o):
    """o pedaço baixado é mais curto que o momento agora (2026-12-08: ela passou o "só a mídia" de 3 pra 5 s e o pedaço
    de 4,2 s ia congelar no fim). Pedaço de antes sem a marca: pela duração do arquivo."""
    if o.get("trecho_fim") is not None:
        return o["trecho_fim"] < _fim(L, o)
    f = o.get("arquivo") or ""
    f = f if os.path.isabs(f) else os.path.join(RAIZ, f)
    return os.path.isfile(f) and int(o["inicio_dela"]) + _duracao(f) < _fim(L, o) - 0.5


def faltam(pj):
    """[(lugar, j, opcao)] das escolhidas com um trecho dela ainda não baixado, ou curto demais pro momento."""
    f = os.path.join(pj, "midias.json")
    if not os.path.exists(f):
        return []
    D = json.load(open(f, encoding="utf-8"))
    out = []
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None or MA.fora_do_video(L):     # saiu do vídeo: não baixa
            continue
        for j in _escolhidas(L):
            o = (L.get("opcoes") or [])[j] if 0 <= j < len(L.get("opcoes") or []) else None
            if o and o.get("link") and o.get("inicio_dela") is not None and (o.get("trecho_baixado") != o["inicio_dela"] or _curto(L, o)):
                out.append((L, j, o))
    return out


def _nome(L, o, ini):
    """o nome do pedaço baixado: o momento, o ponto e DE QUE VÍDEO ele é (2026-12-11, IMG_1252: dois vídeos do TikTok
    escolhidos a partir de 1:26 no mesmo momento davam o mesmo nome, e o editor usava o pedaço do vídeo de antes)."""
    import hashlib
    link = o.get("link") or ""
    if re.match(r"https?://", link):
        return f"{L['id']}_video_a{int(ini)}s_{hashlib.md5(link.encode('utf-8')).hexdigest()[:6]}.mp4"
    base = os.path.splitext(os.path.basename(o.get("arquivo") or ""))[0] or f"{L['id']}_video"
    base = base.split("_a")[0] if "_a" in base and base.rsplit("_a", 1)[-1].rstrip("s").isdigit() else base
    return f"{base}_a{int(ini)}s.mp4"


def _origens(pj):
    """{nome do pedaço baixado: link de onde ele veio} (no cache do vídeo, nunca na pasta de inserções dela)."""
    try:
        return json.load(open(os.path.join(pj, "cache", "trechos_baixados.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _duracao(f):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip() or 0)
    except Exception:  # noqa: BLE001 — sem o ffprobe: confia no download
        return 99.0


def _do_arquivo(link, ini, fim, destino):
    """o trecho do vídeo que ELA mandou (Amanda, 2026-12-08: "vídeos carregados pelo usuário devem permitir escolher o
    trecho"): cortado do arquivo dela (insercoes/...), que fica como está; nada é baixado."""
    src = link if os.path.isabs(link) else os.path.join(RAIZ, link)
    if not os.path.isfile(src):
        return "o arquivo não está mais na pasta de inserções"
    if ini >= _duracao(src) - 0.3:
        return "o vídeo termina antes desse ponto"
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ini}", "-t", f"{fim - ini}", "-i", src,
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", destino + ".parte.mp4"], capture_output=True, text=True, timeout=600)
    if r.returncode or not os.path.exists(destino + ".parte.mp4"):
        return (r.stderr or "não consegui cortar").strip().splitlines()[-1][:160]
    os.replace(destino + ".parte.mp4", destino)
    return ""


def _h264(f):
    """o vídeo baixado no formato que todo computador toca na montagem (2026-12-08: o TikTok só tem 1080p em H.265, que o
    Chrome do Windows e do Linux nem sempre abre): o que não for H.264 é convertido, no mesmo arquivo.
    Conversão que falha ou passa do tempo nunca deixa o arquivo pela metade (2026-12-12: um vídeo do YouTube de 21 min no
    IMG_1247 passou dos 15 min e deixou 1,5 GB quebrados no projeto). Com o tempo estourado, o original fica quando todo
    computador já toca ele (VP9, AV1); senão volta o motivo."""
    try:
        c = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", f],
                           capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:  # noqa: BLE001 — sem o ffprobe: fica como veio
        return ""
    if not c or c == "h264":
        return ""
    parte = f + ".parte.mp4"
    try:
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f, "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", parte],
                           capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:          # (o ffmpeg já foi encerrado: o arquivo pela metade pode sair)
        r = None
    if r is None or r.returncode or not os.path.exists(parte):
        try:
            os.remove(parte)
        except OSError:
            pass
        if r is None:
            return "" if c in ("vp9", "av1") else "o vídeo é longo demais pra converter a tempo (passou de 15 min)"
        return ((r.stderr or "").strip().splitlines() or ["não consegui converter"])[-1][:160]
    os.replace(parte, f)
    return ""


def _baixar(link, ini, fim, destino, leve=False):
    """o vídeo de um link (fim=None: inteiro, como no Ajuste fino) ou o arquivo dela (só o trecho). A porta única de baixar
    vídeo de rede: "" = deu certo, senão o motivo. leve=True: a cópia só pra assistir no player (H.264 até 720, já no
    formato que todo computador toca, sem converter: ~5 s e ~5 MB num TikTok de 1 a 3 min, 2026-12-08)."""
    if link and not re.match(r"https?://", link):        # o arquivo dela: corta, não baixa
        return _do_arquivo(link, ini, fim, destino)
    yt = ytdlp_bin()
    if not yt:
        return "sem o yt-dlp neste computador"
    cmd = [yt, "-q", "--no-warnings", "-f", "bv*[ext=mp4]+ba[ext=m4a]/b", "-S", "vcodec:h264,res:720" if leve else "res:1080",   # até 1080 no lado MENOR: vídeo em pé vem 1080×1920 (2026-12-08; antes vinha 576×1024)
           "--merge-output-format", "mp4"] + (["--download-sections", f"*{ini}-{fim}"] if fim else []) + ["-o", destino, link]
    # TikTok sem os cookies do Chrome (2026-12-08: o yt-dlp novo baixa direto; com os cookies parava em "could not find
    # chrome cookies database" e o trecho dela não baixava)
    cmd[1:1] = ["--js-runtimes", "node"] if ("youtube" in link or "youtu.be" in link) else [] if "tiktok.com" in link \
        else ["--cookies-from-browser", "chrome"]
    for _vez in range(2):     # vídeo que não baixou tenta de novo uma vez sozinho, sem pedir nada a ela (2026-11-22)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode == 0 and os.path.exists(destino) and os.path.getsize(destino) > 0:
            # ponto depois do fim do vídeo: o yt-dlp devolve um arquivo de centésimos de segundo, só com som (2026-11-23)
            if fim and _duracao(destino) < 0.3:
                os.remove(destino)
                return "o vídeo termina antes desse ponto"
            return "" if leve else _h264(destino)
    return (r.stderr or r.stdout or "não baixou").strip().splitlines()[-1][:160]


def _trocar_no_edicao(E, velho, novo):
    """troca "img/<velho>" por "img/<novo>" (e o início vira 0) onde o edicao.json usa aquele arquivo."""
    achou = False

    def anda(x):
        nonlocal achou
        if isinstance(x, dict):
            for k, v in list(x.items()):
                if isinstance(v, str) and v == "img/" + velho:
                    x[k] = "img/" + novo; achou = True
                    if k == "arquivo":
                        x["inicio"] = 0
                else:
                    anda(v)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                if isinstance(v, str) and v == "img/" + velho:
                    x[i] = "img/" + novo; achou = True
                else:
                    anda(v)
    anda(E)
    return achou


def baixar(pj):
    P = Projeto(pj)
    ARQ = P.path("midias.json")
    D0 = json.load(open(ARQ, encoding="utf-8")); D = MA.foto(D0)
    bruto = os.path.splitext(P.p.get("bruto", ""))[0]
    ins = os.path.join(RAIZ, "insercoes", bruto)
    os.makedirs(ins, exist_ok=True)
    E = P.edicao() if os.path.exists(P.path("edicao.json")) else None
    mudou_e, feitos, erros = False, [], []
    pend = {(L["id"], j) for L, j, _ in faltam(pj)}
    ORIG = _origens(pj)
    for L in D.get("lugares", []):
        for j in _escolhidas(L):
            if (L.get("id"), j) not in pend:
                continue
            o = L["opcoes"][j]
            ini, fim = int(o["inicio_dela"]), _fim(L, o)
            nome = _nome(L, o, ini)
            dest = os.path.join(ins, nome)
            # o pedaço que já está serve: do tamanho e do MESMO vídeo (o nome já leva o vídeo; o registro confirma)
            ja = os.path.exists(dest) and _duracao(dest) >= (fim - ini) - 0.5 and ORIG.get(nome, o.get("link")) == o.get("link")
            erro = "" if ja else _baixar(o["link"], ini, fim, dest + ".novo.mp4")     # o curto de antes só sai quando o novo chega
            if not ja and not erro:
                os.replace(dest + ".novo.mp4", dest)
                if o.get("link"):
                    ORIG[nome] = o["link"]
                    os.makedirs(os.path.join(pj, "cache"), exist_ok=True)
                    json.dump(ORIG, open(os.path.join(pj, "cache", "trechos_baixados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
            if erro:
                erros.append(f"{tempo}: o trecho de \"{o.get('titulo', '')}\" não baixou ({erro})")
                if re.match(r"https?://", o.get("link") or ""):
                    o["nao_baixou"] = True      # o cartão da aba Mídias mostra o passo a passo pra ela mandar o arquivo
                continue
            import armazem; armazem.enviar_fundo_processo(f"insercoes/{bruto}/{nome}")   # modo Drive: o pedaço sobe pro Drive
            o.pop("nao_baixou", None)
            velho = os.path.basename(o.get("arquivo") or "")
            o.update({"arquivo": os.path.relpath(dest, RAIZ).replace(os.sep, "/"), "inicio": 0, "trecho_baixado": o["inicio_dela"], "trecho_fim": fim})
            if E is not None and velho and os.path.exists(os.path.join(P.assets, "img", velho)):
                if _trocar_no_edicao(E, velho, nome):
                    shutil.copy2(dest, os.path.join(P.assets, "img", nome))
                    mudou_e = True
            feitos.append(f"{tempo}: trecho de \"{o.get('titulo', '')}\" a partir de {ini // 60}:{ini % 60:02d}")
    MA.salvar_juntando(ARQ, D0, D)
    if mudou_e:
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return feitos, erros


if __name__ == "__main__":
    pj = sys.argv[1]
    if "--ver" in sys.argv:
        for L, j, o in faltam(pj):
            print(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: \"{o.get('titulo', '')}\" a partir de {int(o['inicio_dela']) // 60}:{int(o['inicio_dela']) % 60:02d}")
        sys.exit(0)
    feitos, erros = baixar(pj)
    for x in feitos:
        print("baixado:", x)
    for x in erros:
        print("FALTOU:", x)
    sys.exit(1 if erros else 0)
