"""Transcreve com tempos por palavra.

Compatibilidade:
  - Apple Silicon (M1+): mlx-whisper (rápido, GPU nativa)
  - Intel Mac / Windows: faster-whisper (CPU, mais lento mas funciona em qualquer lugar)

Uso: python motor/transcrever.py projetos/<video> <audio_ou_video> <nome_saida>
     Gravação em partes (projeto.json -> "brutos"): com <nome_saida> = bruto, transcreve cada parte e emenda os tempos.
     ex.: ... bruto.mp4 bruto   → transcricao/bruto.words.json + transcricao/bruto.txt

Cada trecho é transcrito sem lembrar o anterior (conserto, 2026-12-09, IMG_1265): lembrando, um erro puxa o seguinte
e a transcrição entra em laço, pula frases inteiras ou escreve "!!" no lugar da fala. Depois: sai o trecho inventado (no
fim do vídeo ou em laço) e o trecho que ainda saiu sem palavras é transcrito de novo sozinho.
"""
import json, os, platform, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regras
from config import Projeto, duracao_arquivo, partes_da_gravacao, som_da_gravacao



def is_apple_silicon():
    return platform.system() == "Darwin" and platform.machine() == "arm64"


def transcrever(audio, prompt):
    if is_apple_silicon():
        import mlx_whisper
        return mlx_whisper.transcribe(audio, path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                                      language="pt", word_timestamps=True, initial_prompt=prompt,
                                      condition_on_previous_text=False)
    from faster_whisper import WhisperModel
    model = WhisperModel("large-v3", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio, language="pt", word_timestamps=True, initial_prompt=prompt,
                                   condition_on_previous_text=False)
    return {"segments": [{"start": seg.start, "end": seg.end, "text": seg.text,
                          "words": [{"word": w.word, "start": w.start, "end": w.end} for w in seg.words]}
                         for seg in segments]}


def palavras(segs, desloca=0.0):
    """as palavras de verdade dos trechos, no formato do editor ({"w", "s", "e"}), com os tempos deslocados."""
    ws = [{"w": w["word"].strip(), "s": round(float(w["start"]) + desloca, 2), "e": round(float(w["end"]) + desloca, 2)}
          for seg in segs for w in seg.get("words") or []]
    return [w for w in ws if regras.e_palavra(w["w"]) and w["e"] > w["s"] - 0.01]   # fora só "!!", "...", "-"


def refazer_buracos(segs, words, fonte, dur):
    """o trecho que ainda saiu sem palavras ("!!", linhas vazias) é transcrito de novo sozinho e as palavras entram no
    lugar (conserto, 2026-12-09: 25 s de "!!" no vídeo cortado do IMG_1265). Devolve (segs, words)."""
    janelas = regras.buracos_inventados(segs, words, dur)
    if not janelas:
        return segs, words
    meio = lambda w: (w["s"] + w["e"]) / 2
    segs = [sg for sg in segs if regras.e_palavra(sg.get("text"))]
    for a, b in janelas:
        ini = max(0.0, a - 0.2)
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "trecho.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ini:.3f}", "-to", f"{b + 0.2:.3f}", "-i", fonte,
                            "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
            novas = [w for w in palavras(transcrever(wav, None)["segments"], ini)
                     if a - 0.05 <= meio(w) <= b + 0.05]
        words = sorted([w for w in words if not a < meio(w) < b] + novas, key=lambda w: w["s"])
        if novas:
            segs.append({"start": novas[0]["s"], "end": novas[-1]["e"], "text": " ".join(w["w"] for w in novas)})
        print(f"transcrição: o trecho {a:.1f}–{b:.1f} s tinha saído sem palavras; transcrito de novo ({len(novas)} palavras)")
    return sorted(segs, key=lambda sg: sg["start"]), words


P = Projeto(sys.argv[1])
audio, nome = sys.argv[2], sys.argv[3]
# os nomes certos do glossário da marca, se ela tiver um (marca.json -> "glossario": a 1ª coluna das tabelas, antes de
# "## Erros conhecidos"), vão de contexto pra transcrição escrever certo ("Claude", não "cloud"; 2026-12-09, levado da
# versão das clientes). Marca sem glossário: o mesmo contexto de sempre
termos = []
try:
    gl = open(P.marca(P.M["glossario"]), encoding="utf-8").read().split("## Erros conhecidos")[0] if P.M.get("glossario") else ""
except OSError:
    gl = ""
for linha in gl.splitlines():
    m_ = re.match(r"\|\s*([^|]+?)\s*\|", linha)
    if m_ and not set(m_.group(1)) <= set("-: ") and m_.group(1).lower() not in ("termo", "termos"):
        termos += [t.strip() for t in m_.group(1).split(",")]
prompt = (f"Vídeo de {P.M['nome']}." if P.M.get("nome") else "") + (" Termos: " + ", ".join(termos) + "." if termos else "")
em_partes = nome == "bruto" and len(P.p.get("brutos") or []) > 1

if em_partes:
    # gravação em partes (2026-11-25): cada parte transcrita sozinha e emendada pela duração dela (a conta do cortes.py)
    segs, off, fins = [], 0.0, []
    for arq in partes_da_gravacao(P.p):
        parte = transcrever(arq, prompt)["segments"]
        for seg in parte:
            segs.append(dict(seg, start=seg["start"] + off, end=seg["end"] + off,
                             words=[dict(w, start=w["start"] + off, end=w["end"] + off) for w in seg["words"]]))
        fins.append(max((seg["end"] for seg in parte), default=0) + off)     # onde a fala desta parte termina
        off += duracao_arquivo(arq)
else:
    segs = transcrever(audio, prompt)["segments"]
    fins = [max((seg["end"] for seg in segs), default=0)]
segs = regras.sem_numero_no_fim(segs, fins)     # o número inventado no fim de cada parte sai (2026-12-09)

fonte = som_da_gravacao(P, audio) if em_partes else audio   # o som no mesmo tempo das palavras (emendado, nas partes)
dur = duracao_arquivo(fonte)
segs, tirados = regras.tirar_inventadas(segs, dur)   # trecho inventado no fim ou em laço sai (2026-12-03)
if tirados:
    print(f"transcrição: {tirados} palavras inventadas tiradas (depois do fim do vídeo ou repetidas)")
segs, words = refazer_buracos(segs, palavras(segs), fonte, dur)
_orig = P.path("transcricao", "bruto.words.json")
if nome != "bruto" and os.path.exists(_orig):     # o vídeo cortado: a palavra repetida fantasma sai (2026-12-11)
    words, _rep = regras.sem_repetida_fantasma(words, json.load(open(_orig, encoding="utf-8")))
    if _rep:
        print(f"transcrição: {_rep} palavra(s) repetida(s) que a fala não tem tirada(s)")

os.makedirs(P.path("transcricao"), exist_ok=True)
json.dump(words, open(P.path(f"transcricao/{nome}.words.json"), "w", encoding="utf-8"), ensure_ascii=False)
with open(P.path(f"transcricao/{nome}.txt"), "w", encoding="utf-8") as f:
    for seg in segs:
        f.write(f"[{seg['start']:6.2f}-{seg['end']:6.2f}] {seg['text'].strip()}\n")
print(f"{len(words)} palavras → transcricao/{nome}.words.json")
