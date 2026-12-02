"""Som do vídeo em TODO padrão (Amanda, 2026-11-17): a voz + a música (só confirmada) + os efeitos sonoros (só com o
opcional "Efeitos sonoros") + o volume final. Antes ficava dentro do montar_layouts.py e só os padrões com layouts e o
narrado tinham música e efeitos; agora a mesma conta serve pros padrões de cartões (amanda, basico, topo-livre).

  mixar(...)   a conta (usada pelo montar_layouts.py e por este arquivo); regras de som = config.audio_de(S)
  python motor/som.py projetos/<slug>   padrões de cartões: planeja os efeitos pelos momentos do vídeo (cartões, zoom
        forte, celular), mixa e grava composicao/assets/aroll_som.mp4 (o vídeo-base com o som novo; o gerar.py usa ele)
        + cache/efeitos.json (o storyboard e o Ajuste fino mostram os sons) + cache/som.json. Sem música nem efeitos, apaga
        o aroll_som.mp4 e o vídeo fica com o som de sempre. Padrão com layouts ou narrado: não faz nada (eles mixam sozinhos).
"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ, audio_de


def lufs(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args + ["-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else None


def tem_audio(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", arq],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def sons_de_midia(P, E):
    """os vídeos com "Com o som do vídeo" ligado (Amanda, 2026-11-18): [{arquivo, inicio, de, ate}] no tempo do vídeo.
    Estilos com layouts: edicao.json -> trechos[i].midias[ph].som; estilos de cartões: cards[i].som."""
    out = []
    for t in E.get("trechos") or []:
        for ph, m in (t.get("midias") or {}).items():
            if isinstance(m, dict) and m.get("som") and m.get("arquivo"):
                out.append({"arquivo": m["arquivo"], "inicio": float(m.get("inicio") or 0), "de": t["de"], "ate": t["ate"]})
                break
    for c in E.get("cards") or []:
        if isinstance(c, dict) and c.get("som") and c.get("arquivo") and c.get("jeito") != "B1":
            out.append({"arquivo": c["arquivo"], "inicio": float(c.get("inicio") or 0), "de": c["de"], "ate": c["ate"]})
    return [x for x in out if x["arquivo"].lower().endswith((".mp4", ".mov", ".m4v", ".webm"))
            and os.path.exists(P.path("composicao", "assets", x["arquivo"])) and tem_audio(P.path("composicao", "assets", x["arquivo"]))]


def mixar(P, S, E, D, aroll, tmp, trechos_info, palavras, aviso=print):
    """voz (o áudio do aroll) + música + efeitos, normalizado em audio.lufs. Devolve (caminho do .m4a, AUDIO_INFO)."""
    S = dict(S, audio=audio_de(S))
    AU = S["audio"]
    MU = E.get("musica")
    AUDIO_INFO = {"musica": None, "efeitos": []}   # pro projeto do CapCut (motor/capcut.py): cada som com o volume usado
    aud = ["-i", aroll]
    if MU and not MU.get("confirmada"):
        aviso("música em edicao.json sem \"confirmada\": true — não entrou (PLAYBOOK §5: sempre confirmada com a Amanda)")
        MU = None
    if MU:
        marq = os.path.join(RAIZ, MU["arquivo"])
        voz, mus = lufs(["-i", aroll]), lufs(["-t", f"{D}", "-i", marq])
        abaixo = MU.get("abaixo_da_voz_db", AU.get("musica", {}).get("abaixo_da_voz_db", 18))
        ganho = (voz - abaixo) - mus if voz is not None and mus is not None else -abaixo
        fade = AU.get("musica", {}).get("fade_saida_s", 1.5)
        aud += ["-stream_loop", "-1", "-ss", f"{MU.get('inicio_s', 0)}", "-t", f"{D}", "-i", marq]
        af = (f"[1:a]volume={ganho:.2f}dB,afade=t=out:st={max(D - fade, 0):.3f}:d={fade}[m];"
              f"[0:a][m]amix=inputs=2:normalize=0:duration=first")
        print(f"música: {MU['arquivo']} ({ganho:+.1f} dB, ~{abaixo} dB abaixo da voz)")
        AUDIO_INFO["musica"] = {"arquivo": MU["arquivo"], "inicio_s": MU.get("inicio_s", 0), "ganho_db": round(ganho, 2), "fade_s": fade}
    else:
        af = "[0:a]anull"
    # efeitos sonoros (só com o opcional da aba Escolhas: edicao.json -> "efeitos_sonoros": true; motor/efeitos_sonoros.py)
    import efeitos_sonoros
    EF = efeitos_sonoros.planejar(E, S, trechos_info, palavras, P)
    if not EF and os.path.exists(P.path("cache/efeitos.json")):
        os.remove(P.path("cache/efeitos.json"))
    if EF:
        voz = lufs(["-i", aroll])
        base_lbl = "vz"
        af = af + f"[{base_lbl}]"
        partes, n0 = [], len([x for x in aud if x == "-i"])
        for k, ef in enumerate(EF):
            arq = os.path.join(RAIZ, ef["arquivo"])
            aud += ["-i", arq]
            r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                               capture_output=True, text=True).stderr
            mx = re.findall(r"max_volume:\s+(-?[\d.]+) dB", r)
            pk = float(mx[-1]) if mx else -6.0
            ganho = ((voz if voz is not None else -20) + 10 - ef["db"]) - pk     # pico do som ~ (db) abaixo do pico da voz
            corte = f"atrim=start={ef['pula']}" + (f":duration={ef['max_s']}" if ef.get("max_s") else "") + ",asetpts=PTS-STARTPTS"
            fade = f",afade=t=out:st={max(ef['max_s'] - 0.3, 0)}:d=0.3" if ef.get("max_s") else ""
            ms = int(ef["inicio"] * 1000)
            AUDIO_INFO["efeitos"].append({"arquivo": ef["arquivo"], "inicio": ef["inicio"], "pula": ef["pula"],
                                          "max_s": ef.get("max_s"), "ganho_db": round(ganho, 2), "som": ef.get("som"),
                                          "fade_s": 0.3 if ef.get("max_s") else 0})
            partes.append(f"[{n0 + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,{corte}{fade},volume={ganho:.2f}dB,adelay={ms}|{ms}[e{k}]")
        af = af + ";" + ";".join(partes) + f";[{base_lbl}]" + "".join(f"[e{k}]" for k in range(len(EF))) + \
            f"amix=inputs={len(EF) + 1}:normalize=0:duration=first"
        print(f"efeitos sonoros: {len(EF)} (" + ", ".join(f"{e['som']} {e['t']:.1f}s" for e in EF) + ")")
    # o som dos vídeos que ela ligou ("Com o som do vídeo"), no momento de cada um, abaixo da voz (audio.som_da_midia)
    SM = sons_de_midia(P, E)
    AUDIO_INFO["midias"] = []
    if SM:
        cfg = AU.get("som_da_midia") or {}
        voz = lufs(["-i", aroll])
        base_lbl = "vm"
        af = af + f"[{base_lbl}]"
        partes, n0 = [], len([x for x in aud if x == "-i"])
        for k, x in enumerate(SM):
            arq, dur = P.path("composicao", "assets", x["arquivo"]), max(x["ate"] - x["de"], 0.1)
            aud += ["-stream_loop", "-1", "-ss", f"{x['inicio']:.3f}", "-t", f"{dur:.3f}", "-i", arq]
            nv = lufs(["-ss", f"{x['inicio']:.3f}", "-t", f"{dur:.3f}", "-i", arq])
            ganho = ((voz if voz is not None else -20) - cfg.get("abaixo_da_voz_db", 6)) - (nv if nv is not None else -20)
            ganho = max(-30.0, min(ganho, 12.0))
            fd, ms = cfg.get("fade_s", 0.15), int(x["de"] * 1000)
            partes.append(f"[{n0 + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={ganho:.2f}dB,"
                          f"afade=t=in:d={fd},afade=t=out:st={max(dur - fd, 0):.3f}:d={fd},adelay={ms}|{ms}[s{k}]")
            AUDIO_INFO["midias"].append(dict(x, ganho_db=round(ganho, 2)))
        af = af + ";" + ";".join(partes) + f";[{base_lbl}]" + "".join(f"[s{k}]" for k in range(len(SM))) + \
            f"amix=inputs={len(SM) + 1}:normalize=0:duration=first"
        print(f"som dos vídeos: {len(SM)} (" + ", ".join(f"{x['de']:.1f}s" for x in SM) + ")")
    mix = os.path.join(tmp, "mix.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + aud + ["-filter_complex", af + "[a]", "-map", "[a]",
                    "-t", f"{D}", "-ar", "48000", mix], check=True)
    norm = "anull"
    if AU.get("lufs") is not None:   # mede o volume e aplica o ganho que falta + limitador de pico (-1,5 dBTP)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mix, "-vn", "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        medido = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        AUDIO_INFO["ganho_final_db"] = round(AU["lufs"] - medido, 2)   # o mesmo ganho vai pro projeto do CapCut
        norm = f"volume={AU['lufs'] - medido:.2f}dB,alimiter=limit={10 ** (-1.5 / 20):.3f}:level=false:attack=2:release=60,aresample=48000"
    audio = os.path.join(tmp, "audio.m4a")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-af", norm, "-c:a", "aac", "-b:a", "192k", audio], check=True)
    return audio, AUDIO_INFO


# ---------- padrões de cartões ----------
def trechos_cartoes(P, E, S):
    """os momentos do vídeo de um padrão de cartões no formato que o efeitos_sonoros.py entende: ela falando (B1, com o
    zoom escolhido no storyboard: forte = impacto) e cada cartão (CARD ou o jeito dele: L08 = celular, entrada de mídia)."""
    from config import niveis_zoom
    D = E["duracao"]
    niv = niveis_zoom(S)
    marcos = []
    for c in E.get("cards") or []:
        if isinstance(c, dict) and c.get("jeito") != "B1":
            marcos.append({"de": c["de"], "ate": c["ate"], "layout": c.get("jeito") or "CARD"})
    for f in E.get("zooms_forcados") or []:
        if any(f["de"] < m["ate"] and f["ate"] > m["de"] for m in marcos):
            continue
        z = niv.get(f.get("corte") or "sem", 1.0)
        if z > 1.0:
            marcos.append({"de": f["de"], "ate": f["ate"], "layout": "B1", "zoom": z})
    marcos.sort(key=lambda m: m["de"])
    out, t0 = [], 0.0
    for m in marcos:
        if m["de"] > t0 + 0.02:
            out.append({"de": t0, "ate": m["de"], "layout": "B1"})
        out.append(m)
        t0 = max(t0, m["ate"])
    if t0 < D - 0.02:
        out.append({"de": t0, "ate": D, "layout": "B1"})
    return out


def para_cartoes(P):
    from config import tem_layouts_proprios
    S, E = P.S, P.edicao()
    if tem_layouts_proprios(S) or S.get("modo") == "narrado":
        print("som: este padrão mixa o som na própria montagem")
        return None
    out = P.path("composicao", "assets", "aroll_som.mp4")
    if S.get("modo") == "caderno":     # Tutorial Caderno: só a música (sem efeitos sonoros: não há cartões nem zooms)
        E = dict(E, efeitos_sonoros=False)
    precisa = (E.get("musica") or {}).get("confirmada") or E.get("efeitos_sonoros") or any(
        isinstance(c, dict) and c.get("som") for c in E.get("cards") or [])     # + o som de um vídeo (2026-11-18)
    if not precisa:
        for f in (out, P.path("cache/som.json"), P.path("cache/efeitos.json")):
            if os.path.exists(f):
                os.remove(f)
        print("som: sem música nem efeitos (o vídeo fica com o som de sempre)")
        return None
    A = P.assets
    base = next((os.path.join(A, f) for f in ("aroll_mom.mp4", "aroll_comp.mp4", "aroll.mp4")
                 if os.path.exists(os.path.join(A, f)) and (f != "aroll_mom.mp4" or os.path.exists(P.path("cache/momentos.json")))), None)
    if not base:
        sys.exit("som: o vídeo cortado (aroll.mp4) não existe — rodar o cortes.py antes")
    voz = os.path.join(A, "aroll.mp4")
    # nada que muda o som mudou: não mixa de novo (o vídeo-base e o mp4 com som ficam como estão)
    import hashlib
    _mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
    _ch = hashlib.sha1(json.dumps([E.get("musica"), E.get("efeitos_sonoros"), E.get("efeitos_forcados"), E.get("zooms_forcados"),
                                   [(c.get("de"), c.get("ate"), c.get("jeito"), c.get("som"), c.get("arquivo"), c.get("inicio")) for c in E.get("cards") or [] if isinstance(c, dict)],
                                   audio_de(S), os.path.basename(base), _mt(base), _mt(voz), _mt(P.path("transcricao/aroll.words.json")),
                                   _mt(os.path.join(os.path.dirname(os.path.abspath(__file__)), "som.py")),
                                   _mt(os.path.join(os.path.dirname(os.path.abspath(__file__)), "efeitos_sonoros.py")),
                                   _mt(os.path.join(RAIZ, "_audio", "efeitos")), _mt(os.path.join(RAIZ, "_audio", "musicas"))],
                                  sort_keys=True, default=str).encode()).hexdigest()[:20]
    try:
        _ant = json.load(open(P.path("cache/som.json"), encoding="utf-8"))
    except (OSError, ValueError):
        _ant = {}
    if _ant.get("chave") == _ch and os.path.exists(out):
        print("som: sem mudança (reaproveitado)")
        return out
    tmp = P.path("cache", "som")
    os.makedirs(tmp, exist_ok=True)
    wp = P.path("transcricao/aroll.words.json")
    palavras = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
    audio, info = mixar(P, S, E, E["duracao"], voz, tmp, trechos_cartoes(P, E, S), palavras)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", base, "-i", audio, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart", out + ".parte.mp4"], capture_output=True, text=True)
    if r.returncode:
        sys.exit("erro ao juntar o som:\n" + r.stderr[-800:])
    os.replace(out + ".parte.mp4", out)
    json.dump({"chave": _ch, "base": os.path.basename(base), "base_mtime": round(os.path.getmtime(base), 3), "audio": info},
              open(P.path("cache/som.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"som: {out} (base {os.path.basename(base)})")
    return out


if __name__ == "__main__":
    from config import Projeto
    para_cartoes(Projeto(sys.argv[1]))
