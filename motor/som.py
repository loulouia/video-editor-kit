"""Som do vídeo em TODO padrão (Amanda, 2026-11-17): a voz + a música (só confirmada) + os efeitos sonoros (só com o
opcional "Efeitos sonoros") + o volume final.

  mixar(...)   a mistura, uma só, em todo estilo (a montagem, montar_layouts.py; o Narrado, montar_narrado.py; o Tutorial
        Caderno, por este arquivo); regras de som = config.audio_de(S)
  python motor/som.py projetos/<slug>   só o Tutorial Caderno (que não passa pela montagem): mixa a música e grava
        composicao/assets/aroll_som.mp4 (o vídeo cortado com o som novo; o quadro dela no caderno sai dele, motor/caderno.py) + cache/som.json.
        Sem música, apaga o aroll_som.mp4 e o vídeo fica com o som de sempre. Os outros estilos mixam na própria montagem
        (desde 2026-12-04 os de cartões também): aqui só saem as sobras (aroll_som.mp4, som.json).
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


# O VOLUME DO SOM DO VÍDEO de cada mídia (Amanda, 2026-12-08: "pode ser só uma régua de volume normal e simples para
# aumentar ou reduzir o som do vídeo"): edicao.json -> trechos[i].midias[ph].som_vol = % do volume de fábrica (0 = mudo,
# 100 = como sai sozinho, 200 = o dobro). Sem ele, 100.
def ganho_da_regua(vol):
    """dB a somar ao volume de fábrica pela régua (% ), ou None = mudo."""
    if not isinstance(vol, (int, float)):
        return 0.0
    if vol <= 0:
        return None
    import math
    return 20 * math.log10(min(vol, 200) / 100)


def sons_de_midia(P, E):
    """os vídeos com "Com o som do vídeo" ligado (Amanda, 2026-11-18): [{arquivo, inicio, de, ate}] no tempo do vídeo.
    edicao.json -> trechos[i].midias[ph].som (o mesmo plano em todo estilo, 2026-12-04)."""
    out = []
    for t in E.get("trechos") or []:
        for ph, m in (t.get("midias") or {}).items():
            if isinstance(m, dict) and m.get("som") and m.get("arquivo"):
                out.append({"arquivo": m["arquivo"], "inicio": float(m.get("inicio") or 0), "de": t["de"], "ate": t["ate"],
                            "vol": m.get("som_vol")})
                break
    return [x for x in out if x["arquivo"].lower().endswith((".mp4", ".mov", ".m4v", ".webm"))
            and os.path.exists(P.path("composicao", "assets", x["arquivo"])) and tem_audio(P.path("composicao", "assets", x["arquivo"]))]


def pico_real(arq):
    """o pico real do som (dB): medido no som 4× mais fino, em ponto flutuante, pega o pico entre as amostras e o que a
    compressão do áudio (aac) acrescenta. None = sem som."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-vn", "-af",
                        "aformat=sample_fmts=dbl,aresample=192000,aformat=sample_fmts=dbl,astats=measure_overall=Peak_level:measure_perchannel=none",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"Peak level dB:\s+(-?[\d.]+)", r)
    return float(m[-1]) if m else None


def _pico(arq):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    mx = re.findall(r"max_volume:\s+(-?[\d.]+) dB", r)
    return float(mx[-1]) if mx else -6.0


def mixar(P, S, E, D, aroll, tmp, trechos_info=None, palavras=None, aviso=print, efeitos=None):
    """A MISTURA ÚNICA de todo estilo (pente fino 2026-12-05: a do Narrado e a do Caderno passam por aqui): voz (o áudio
    do aroll, pela cadeia audio.voz.ffmpeg quando o estilo tem uma) + música + efeitos sonoros + o som dos vídeos, e o
    volume final (audio.lufs, com o limitador de pico audio.limitador). Tudo pelos valores de config.audio_de(S).
    efeitos: a lista de sons [{arquivo, inicio, pula, max_s, db, som, t}] já escolhida (o Narrado: os momentos especiais,
    montar_narrado.efeitos_narrado); sem ela, os sons automáticos de todo estilo (efeitos_sonoros.planejar).
    Devolve (caminho do .m4a, AUDIO_INFO)."""
    S = dict(S, audio=audio_de(S))
    AU = S["audio"]
    MU = E.get("musica")
    AUDIO_INFO = {"musica": None, "efeitos": []}   # pro projeto do CapCut (motor/capcut.py): cada som com o volume usado
    VZ = AU.get("voz") or {}
    if VZ.get("ffmpeg"):    # a voz firme e constante do estilo (o Narrado: compressor), antes de tudo
        voz_wav = os.path.join(tmp, "voz.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", aroll, "-vn", "-af", VZ["ffmpeg"], "-ac", "2", "-ar", "48000",
                        voz_wav], check=True)
        aroll = voz_wav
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
    if efeitos is None:
        import efeitos_sonoros
        EF = efeitos_sonoros.planejar(E, S, trechos_info, palavras, P)
        if not EF and os.path.exists(P.path("cache/efeitos.json")):
            os.remove(P.path("cache/efeitos.json"))
    else:
        EF = efeitos
    if EF:
        voz = lufs(["-i", aroll])
        # a altura de cada som: pelo volume da voz (o pico do som ~ db abaixo dele, de fábrica) ou, no estilo que marca
        # audio.efeitos_sonoros.abaixo_do_pico_da_voz_db (o Narrado), pelo pico da voz
        abaixo_pico = (AU.get("efeitos_sonoros") or {}).get("abaixo_do_pico_da_voz_db")
        pv = _pico(aroll) if abaixo_pico is not None else None
        base_lbl = "vz"
        af = af + f"[{base_lbl}]"
        partes, n0 = [], len([x for x in aud if x == "-i"])
        for k, ef in enumerate(EF):
            arq = os.path.join(RAIZ, ef["arquivo"])
            aud += ["-i", arq]
            pk = _pico(arq)
            if pv is not None:
                ganho = (pv - abaixo_pico) - pk
            else:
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
            g = ganho_da_regua(x.get("vol"))                 # a régua dela no Preview (% do de fábrica; 0 = mudo)
            ganho = -90.0 if g is None else ganho + g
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
    audio = os.path.join(tmp, "audio.m4a")
    medido = lufs(["-i", mix]) if AU.get("lufs") is not None else None
    if medido is None:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-c:a", "aac", "-b:a", "192k", audio], check=True)
        return audio, AUDIO_INFO
    # o volume final: o ganho que falta + o limitador de pico (audio.limitador). Alvo muito alto (o Narrado, -7,6 LUFS): o
    # limitador come volume, então mede o resultado e corrige, até `voltas` vezes (de fábrica, 1: só o ganho medido).
    # O PICO DO ESTILO É PICO REAL (Amanda, 2026-12-05: "Consertar"): o som entregue nunca passa de pico_max_db, nem entre
    # as amostras nem depois da compressão do áudio. Passou: o limitador volta a rodar no som 4× mais fino (pega o pico
    # entre as amostras), com o áudio guardado em mais qualidade (a compressão em 192k chegava a somar ~1 dB, aos saltos;
    # em 256k soma pouco e sempre igual), e, se ainda passar, com o teto mais baixo, aos poucos, até ficar abaixo. Já abaixo do
    # pico, a mistura fica exatamente como saiu.
    LM = AU.get("limitador") or {}
    pk = LM.get("pico_max_db", -1.5)
    teto, fino = pk, False
    voltas = int(LM.get("voltas", 1))
    ganho, final, feitas = AU["lufs"] - medido, None, 0
    for _ in range(voltas + 8):
        norm = (f"volume={ganho:.2f}dB," + ("aresample=192000," if fino else "") +
                f"alimiter=limit={10 ** (teto / 20):.3f}:level=false:attack={LM.get('ataque_ms', 2):g}:"
                f"release={LM.get('soltura_ms', 60):g}" + (":asc=1" if LM.get("asc") else "") + ",aresample=48000")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-af", norm, "-c:a", "aac", "-b:a", "256k" if fino else "192k",
                        audio], check=True)
        AUDIO_INFO["ganho_final_db"] = round(ganho, 2)   # o mesmo ganho vai pro projeto do CapCut
        tp = pico_real(audio)
        if tp is not None and tp > pk:
            if fino:     # o que a compressão soma muda aos saltos com o teto: desce aos poucos (no máximo 0,3 dB por vez)
                teto -= min(tp - pk + 0.05, 0.3)
            fino = True
            continue
        feitas += 1
        if feitas >= voltas:
            break
        final = lufs(["-i", audio])
        if final is None or abs(AU["lufs"] - final) < 0.3 or ganho + (AU["lufs"] - final) * 1.5 > 24:
            break
        ganho += (AU["lufs"] - final) * 1.5
    AUDIO_INFO["pico_real_db"] = round(tp, 2) if tp is not None else None
    if tp is not None and tp > pk:
        aviso(f"o pico do som ficou em {tp:.1f} dB, acima do pico do estilo ({pk} dB)")
    if voltas > 1:
        final = lufs(["-i", audio])
        print(f"volume final: {final} LUFS (alvo {AU['lufs']}), pico real {tp:.2f} dB (máx. {pk})")
        if final is not None and AU["lufs"] - final > 1:
            aviso(f"o volume ficou em {final:.1f} LUFS, abaixo do alvo do estilo ({AU['lufs']}): mais que isso distorce")
    return audio, AUDIO_INFO


# ---------- Tutorial Caderno ----------
def para_caderno(P):
    S, E = P.S, P.edicao()
    out = P.path("composicao", "assets", "aroll_som.mp4")
    if S.get("modo") != "caderno":     # os outros estilos mixam na montagem: as sobras do som à parte (até 2026-12-04) saem
        for f in (out, P.path("cache/som.json")):
            if os.path.exists(f):
                os.remove(f)
        print("som: este estilo mixa o som na própria montagem")
        return None
    if not __import__("config").recurso(S, "efeitos_sonoros", lambda: False):    # pela tabela (o Caderno: sem sons)
        E = dict(E, efeitos_sonoros=False)
    # sempre mixa, com ou sem música: o volume final (audio.lufs, o mesmo de todo estilo sem o seu) é parte da mistura
    # única (a conferência completa de 2026-12-04 achou o Caderno em -19,5 LUFS, os outros em -15,7)
    A = P.assets
    base = os.path.join(A, "aroll.mp4")
    if not os.path.exists(base):
        sys.exit("som: o vídeo cortado (aroll.mp4) não existe — rodar o cortes.py antes")
    voz = os.path.join(A, "aroll.mp4")
    # nada que muda o som mudou: não mixa de novo (o vídeo-base e o mp4 com som ficam como estão)
    import hashlib
    _mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
    _ch = hashlib.sha1(json.dumps([E.get("musica"), E.get("efeitos_sonoros"), E.get("efeitos_forcados"), E.get("zooms_forcados"),
                                   [(t.get("de"), t.get("ate"), t.get("layout"), m.get("som"), m.get("arquivo"), m.get("inicio"), m.get("som_vol"))
                                    for t in E.get("trechos") or [] for m in (t.get("midias") or {}).values() if isinstance(m, dict)],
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
    audio, info = mixar(P, S, E, E["duracao"], voz, tmp, [{"de": 0.0, "ate": E["duracao"], "layout": "B1"}], palavras)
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
    para_caderno(Projeto(sys.argv[1]))
