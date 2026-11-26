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
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, ytdlp_bin  # noqa: E402
import midias_arquivo as MA  # noqa: E402


def _escolhidas(L):
    return L.get("escolhas") or ([L["escolha"]] if L.get("escolha") is not None else [])


def faltam(pj):
    """[(lugar, j, opcao)] das escolhidas com um trecho dela ainda não baixado."""
    f = os.path.join(pj, "midias.json")
    if not os.path.exists(f):
        return []
    D = json.load(open(f, encoding="utf-8"))
    out = []
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        for j in _escolhidas(L):
            o = (L.get("opcoes") or [])[j] if 0 <= j < len(L.get("opcoes") or []) else None
            if o and o.get("link") and o.get("inicio_dela") is not None and o.get("trecho_baixado") != o["inicio_dela"]:
                out.append((L, j, o))
    return out


def _nome(L, o, ini):
    base = os.path.splitext(os.path.basename(o.get("arquivo") or ""))[0] or f"{L['id']}_video"
    base = base.split("_a")[0] if "_a" in base and base.rsplit("_a", 1)[-1].rstrip("s").isdigit() else base
    return f"{base}_a{int(ini)}s.mp4"


def _duracao(f):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip() or 0)
    except Exception:  # noqa: BLE001 — sem o ffprobe: confia no download
        return 99.0


def _baixar(link, ini, fim, destino):
    yt = ytdlp_bin()
    if not yt:
        return "sem o yt-dlp neste computador"
    cmd = [yt, "-q", "--no-warnings", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]",
           "--merge-output-format", "mp4", "--download-sections", f"*{ini}-{fim}", "-o", destino, link]
    cmd[1:1] = ["--js-runtimes", "node"] if ("youtube" in link or "youtu.be" in link) else ["--cookies-from-browser", "chrome"]
    for _vez in range(2):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode == 0 and os.path.exists(destino) and os.path.getsize(destino) > 0:
            # ponto depois do fim do vídeo: o yt-dlp devolve um arquivo de centésimos de segundo, só com som (2026-11-23)
            if _duracao(destino) < 0.3:
                os.remove(destino)
                return "o vídeo termina antes desse ponto"
            return ""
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
    for L in D.get("lugares", []):
        for j in _escolhidas(L):
            if (L.get("id"), j) not in pend:
                continue
            o = L["opcoes"][j]
            _d = float(L.get("dur") or 3) if L.get("so_midia") else L["ate"] - L["de"]    # "só a mídia": a duração dela
            ini = int(o["inicio_dela"]); fim = ini + int(round(max(_d, 0.5) + 1))
            nome = _nome(L, o, ini)
            dest = os.path.join(ins, nome)
            erro = "" if os.path.exists(dest) else _baixar(o["link"], ini, fim, dest)
            tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
            if erro:
                erros.append(f"{tempo}: o trecho de \"{o.get('titulo', '')}\" não baixou ({erro})")
                continue
            import armazem; armazem.enviar_fundo_processo(f"insercoes/{bruto}/{nome}")   # modo Drive: o pedaço sobe pro Drive
            velho = os.path.basename(o.get("arquivo") or "")
            o.update({"arquivo": os.path.relpath(dest, RAIZ), "inicio": 0, "trecho_baixado": o["inicio_dela"]})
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
