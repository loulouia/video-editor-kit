"""Análise dos vídeos de referência de um padrão (criação/atualização de padrão).

Para cada vídeo da pasta de entrada grava em <saida>/<video>/:
  medidas.json     duração, trocas de imagem (cortes de cena), pausas, palavras/min, volume (LUFS), cor média
  palavras.json    transcrição com tempo por palavra;  transcricao.txt  texto corrido
  1s/s001.jpg ...  1 quadro por segundo (s001 = 0 s)
  1s/folha_NN.jpg  folhas de 60 quadros (10×6) com o segundo marcado em cada quadro — para ler CADA segundo
  gancho.jpg       2 quadros/s dos primeiros 8 s
e <saida>/medidas.json com todos os vídeos.

Uso: python motor/analisar_referencias.py <pasta_dos_videos> padroes/<padrão>/analise [--sem-transcricao] [--idioma en|auto]
"""
import glob, json, os, platform, re, subprocess, sys
try:   # as pastas onde o editor instala o ffmpeg e o ffprobe (~/.local/bin) entram no PATH (config.garantir_path)
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import config as _config_path  # noqa: F401
except Exception:
    pass

from PIL import Image, ImageDraw, ImageFont

IDIOMA = "pt"  # --idioma xx (en, es…) ou --idioma auto pra detectar sozinho
EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
COLS, LINHAS, LARG = 10, 6, 170


def run(args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")


def fonte(tam):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "C:\\Windows\\Fonts\\arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def transcrever(audio):
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        import mlx_whisper
        r = mlx_whisper.transcribe(audio, path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                                   language=IDIOMA, word_timestamps=True)
        return [(w["word"], w["start"], w["end"]) for s in r["segments"] for w in s.get("words", [])]
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("large-v3", device="cpu", compute_type="int8").transcribe(
        audio, language=IDIOMA, word_timestamps=True)
    return [(w.word, w.start, w.end) for s in segs for w in s.words]


def folhas_1s(pasta):
    """Folhas 10×6 com o segundo de cada quadro marcado."""
    qs = sorted(glob.glob(os.path.join(pasta, "s*.jpg")))
    alt = int(LARG * 16 / 9)
    f = fonte(22)
    for i in range(0, len(qs), COLS * LINHAS):
        lote = qs[i:i + COLS * LINHAS]
        img = Image.new("RGB", (COLS * (LARG + 3), ((len(lote) + COLS - 1) // COLS) * (alt + 3)), "black")
        d = ImageDraw.Draw(img)
        for j, q in enumerate(lote):
            x, y = (j % COLS) * (LARG + 3), (j // COLS) * (alt + 3)
            img.paste(Image.open(q).resize((LARG, alt)), (x, y))
            d.rectangle([x, y, x + 50, y + 26], fill="black")
            d.text((x + 4, y + 2), f"{i + j}s", fill="yellow", font=f)
        img.save(os.path.join(pasta, f"folha_{i // (COLS * LINHAS) + 1:02d}.jpg"), quality=80)


def analisar(path, saida, com_transcricao):
    nome = os.path.splitext(os.path.basename(path))[0]
    d = os.path.join(saida, nome)
    os.makedirs(os.path.join(d, "1s"), exist_ok=True)
    res = {"arquivo": os.path.basename(path)}

    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout)
    res["duracao_s"] = round(dur, 2)

    # trocas de imagem (cortes de cena)
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-an", "-vf", "select='gt(scene,0.25)',showinfo", "-f", "null", "-"])
    cortes = [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    planos = sorted(b - a for a, b in zip([0] + cortes, cortes + [dur]))
    res.update(cortes_cena=cortes, planos_n=len(planos), plano_mediano_s=round(planos[len(planos) // 2], 2),
               cortes_por_min=round(len(cortes) / dur * 60, 1))

    # silêncios e volume
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "silencedetect=n=-35dB:d=0.25,ebur128", "-f", "null", "-"])
    res["silencios"] = [[round(float(a), 2), round(float(b), 2)] for a, b in
                        zip(re.findall(r"silence_start: ([\d.]+)", r.stderr), re.findall(r"silence_duration: ([\d.]+)", r.stderr))]
    m = re.search(r"Integrated loudness:\s+I:\s+(-?[\d.]+) LUFS", r.stderr)
    res["lufs"] = float(m.group(1)) if m else None

    # cor média (2 quadros/s)
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-an", "-vf", "fps=2,scale=180:-1,signalstats,metadata=print", "-f", "null", "-"])
    def media(k):
        v = [float(x) for x in re.findall(rf"lavfi.signalstats.{k}=([\d.]+)", r.stderr)]
        return round(sum(v) / len(v), 1) if v else None
    res["cor"] = {"brilho_medio": media("YAVG"), "saturacao_media": media("SATAVG")}

    # quadros: 1 por segundo + folhas; gancho
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-vf", "fps=1,scale=360:-1", "-q:v", "4",
         os.path.join(d, "1s", "s%03d.jpg")])
    folhas_1s(os.path.join(d, "1s"))
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-t", "8", "-i", path,
         "-vf", "fps=2,scale=270:-1,tile=8x2:padding=4", "-frames:v", "1", os.path.join(d, "gancho.jpg")])

    if com_transcricao:
        wav = os.path.join(d, "audio.wav")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000", wav])
        pal = [{"w": w.strip(), "s": round(float(a), 2), "e": round(float(b), 2)} for w, a, b in transcrever(wav)]
        os.remove(wav)
        with open(os.path.join(d, "palavras.json"), "w", encoding="utf-8") as f:
            json.dump(pal, f, ensure_ascii=False)
        with open(os.path.join(d, "transcricao.txt"), "w", encoding="utf-8") as f:
            f.write(" ".join(p["w"] for p in pal))
        if pal:
            gaps = [b["s"] - a["e"] for a, b in zip(pal, pal[1:])]
            res.update(palavras_n=len(pal), palavras_por_min=round(len(pal) / (pal[-1]["e"] - pal[0]["s"]) * 60, 1),
                       primeira_palavra_s=pal[0]["s"], pausas_maior_0_3s=sum(g > 0.3 for g in gaps),
                       pausa_max_s=round(max(gaps), 2) if gaps else 0,
                       gancho_texto=" ".join(p["w"] for p in pal if p["s"] < 5))

    with open(os.path.join(d, "medidas.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f"{nome}: {res['duracao_s']} s, {len(glob.glob(os.path.join(d, '1s', 's*.jpg')))} quadros", flush=True)
    return res


if __name__ == "__main__":
    entrada, saida = sys.argv[1], sys.argv[2]
    com_transcricao = "--sem-transcricao" not in sys.argv
    if "--idioma" in sys.argv:
        IDIOMA = sys.argv[sys.argv.index("--idioma") + 1]
        IDIOMA = None if IDIOMA == "auto" else IDIOMA
    tudo = {}
    for p in sorted(glob.glob(os.path.join(entrada, "*"))):
        if p.lower().endswith(EXT):
            tudo[os.path.basename(p)] = analisar(p, saida, com_transcricao)
    with open(os.path.join(saida, "medidas.json"), "w", encoding="utf-8") as f:
        json.dump(tudo, f, ensure_ascii=False, indent=1)
    print(f"{len(tudo)} vídeos analisados → {saida}")
