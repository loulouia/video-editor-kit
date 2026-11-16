"""Aplica os cortes aprovados (cortes.json), a aceleração e o grading de cor e gera o A-roll.

Uso: python motor/cortes.py projetos/<video> <bruto_local.mp4>
     Vídeo gravado em mais de um arquivo: projeto.json -> "brutos": ["C0285.MP4", "C0286.MP4"] (em brutos/, na ordem).
     Aí os tempos (cortes.json, bruto.words.json) são da gravação inteira, um arquivo emendado no outro, e o
     argumento <bruto_local.mp4> é ignorado.
Lê de projeto.json: "aceleracao" (PLAYBOOK §2, escolhida no plano), "filtro" (id da lista do padrão, padrao.json -> filtros; vídeos antigos: "grading" = caminho da LUT, ex.: padroes/amanda/cor/lavado.cube | null = original),
"fim" (opcional, segundo do bruto onde o vídeo termina; padrão = duração do bruto).
Saída: composicao/assets/aroll.mp4  +  timeline.json (trechos mantidos e palavras no tempo final)
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

P = Projeto(sys.argv[1])
ARQS = [os.path.join(RAIZ, "brutos", b) for b in P.p["brutos"]] if P.p.get("brutos") else [sys.argv[2]]
SPEED = P.p["aceleracao"]
LUT = P.lut()
DURS = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", b],
                             capture_output=True, text=True).stdout) for b in ARQS]
INI = [sum(DURS[:k]) for k in range(len(DURS))]   # onde cada arquivo começa na gravação inteira
dur = sum(DURS)
FIM = P.p.get("fim", dur)

words = json.load(open(P.path("transcricao/bruto.words.json"), encoding="utf-8"))
cuts = sorted((c["de"], c["ate"]) for c in json.load(open(P.path("cortes.json"), encoding="utf-8")))

keep, t = [], 0.0
for a, b in cuts:
    if a > t:
        keep.append((round(t, 3), round(a, 3)))
    t = max(t, b)
keep.append((round(t, 3), round(FIM, 3)))

def to_final(x):
    """Tempo do bruto -> tempo final (depois dos cortes e da aceleracao)."""
    acc = 0.0
    for a, b in keep:
        if x < a:
            return acc / SPEED
        if x <= b:
            return (acc + x - a) / SPEED
        acc += b - a
    return acc / SPEED

final_words = [dict(w, fs=round(to_final(w["s"]), 3), fe=round(to_final(w["e"]), 3))
               for w in words if w["s"] < FIM and not any(a <= w["s"] < b for a, b in cuts)]
total = sum(b - a for a, b in keep) / SPEED
json.dump({"speed": SPEED, "keep": keep, "duration": round(total, 3), "words": final_words},
          open(P.path("timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ffmpeg: recorta cada trecho, micro-fade de audio (evita estalo), concatena, acelera mantendo o tom e aplica a cor
pedacos = []   # (arquivo, início, fim) no tempo de cada arquivo; trecho que atravessa a emenda vira dois
for a, b in keep:
    for f, (i0, d0) in enumerate(zip(INI, DURS)):
        x, y = max(a, i0), min(b, i0 + d0)
        if y - x > 0.02:
            pedacos.append((f, round(x - i0, 3), round(y - i0, 3)))
parts, labels = [], []
for k, (f, a, b) in enumerate(pedacos):
    d = b - a
    parts.append(f"[{f}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v{k}];"
                 f"[{f}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.012,afade=t=out:st={d-0.012:.3f}:d=0.012[a{k}];")
    labels.append(f"[v{k}][a{k}]")
lut = ("," + P.filtro()) if P.filtro() else ""      # filtro escolhido (ou a LUT antiga do "grading")
ESCALA = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1"
fc = "".join(parts) + "".join(labels) + f"concat=n={len(pedacos)}:v=1:a=1[vc][ac];" \
     f"[vc]setpts=PTS/{SPEED},fps=30,{ESCALA}{lut}[v];[ac]atempo={SPEED}[a]"
os.makedirs(P.assets, exist_ok=True)
out = os.path.join(P.assets, "aroll.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + [x for b in ARQS for x in ("-i", b)] + ["-filter_complex", fc,
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)

print(f"trechos mantidos: {len(keep)} | cortes: {len(cuts)} | aceleracao {SPEED}x | cor: {os.path.basename(LUT) if LUT else 'original'} | duracao final: {total:.2f}s")
for a, b in cuts:
    print(f"  corte {a:6.2f}-{b:6.2f} ({b-a:.2f}s)")
