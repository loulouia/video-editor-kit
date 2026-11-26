"""Transcreve com tempos por palavra.

Compatibilidade:
  - Apple Silicon (M1+): mlx-whisper (rápido, GPU nativa)
  - Intel Mac / Windows: faster-whisper (CPU, mais lento mas funciona em qualquer lugar)

Uso: python motor/transcrever.py projetos/<video> <audio_ou_video> <nome_saida>
     Gravação em partes (projeto.json -> "brutos"): com <nome_saida> = bruto, transcreve cada parte e emenda os tempos.
     ex.: ... bruto.mp4 bruto   → transcricao/bruto.words.json + transcricao/bruto.txt
"""
import json, os, platform, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto


def is_apple_silicon():
    return platform.system() == "Darwin" and platform.machine() == "arm64"


def transcrever(audio, prompt):
    if is_apple_silicon():
        import mlx_whisper
        r = mlx_whisper.transcribe(audio, path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                                   language="pt", word_timestamps=True, initial_prompt=prompt)
        return r
    else:
        from faster_whisper import WhisperModel
        model = WhisperModel("large-v3", device="cpu", compute_type="int8")
        segments, info = model.transcribe(audio, language="pt", word_timestamps=True, initial_prompt=prompt)
        result_segments = []
        for seg in segments:
            words = []
            for w in seg.words:
                words.append({"word": w.word, "start": w.start, "end": w.end})
            result_segments.append({"start": seg.start, "end": seg.end, "text": seg.text, "words": words})
        return {"segments": result_segments}


P = Projeto(sys.argv[1])
audio, nome = sys.argv[2], sys.argv[3]

# Termos certos do glossário da marca, se ela tiver um (marca.json -> "glossario": primeira coluna das tabelas, antes
# da seção de erros conhecidos): vão como contexto pro Whisper escrever certo ("Claude" e não "cloud")
terms = []
try:
    gl = open(P.marca(P.M["glossario"]), encoding="utf-8").read().split("## Erros conhecidos")[0] if P.M.get("glossario") else ""
except Exception:
    gl = ""
for line in gl.splitlines():
    m = re.match(r"\|\s*([^|]+?)\s*\|", line)
    if m and not set(m.group(1)) <= set("-: ") and m.group(1).lower() not in ("termo", "termos"):
        terms += [t.strip() for t in m.group(1).split(",")]
prompt = (f"Vídeo de {P.M['nome']}." if P.M.get("nome") else "") + (" Termos: " + ", ".join(terms) + "." if terms else "")

from config import partes_da_gravacao, duracao_arquivo
if nome == "bruto" and len(P.p.get("brutos") or []) > 1:
    # gravação em partes (2026-11-25): cada parte transcrita sozinha e emendada pela duração dela (a conta do cortes.py)
    r, off, _fins = {"segments": []}, 0.0, []
    for arq in partes_da_gravacao(P.p):
        segs = transcrever(arq, prompt)["segments"]
        for seg in segs:
            r["segments"].append(dict(seg, start=seg["start"] + off, end=seg["end"] + off,
                                      words=[dict(w, start=w["start"] + off, end=w["end"] + off) for w in seg.get("words", [])]))
        _fins.append(max((seg["end"] for seg in segs), default=0) + off)
        off += duracao_arquivo(arq)
else:
    r = transcrever(audio, prompt)
    _fins = None
fim_audio = max((seg["end"] for seg in r["segments"]), default=0)
_fins = _fins or [fim_audio]        # o número "alucinado" no fim de cada parte (sem partes: o fim do áudio, como antes)


def vale(w, ultimo):
    """Descarta só lixo: token sem letra/número, ou número "alucinado" com duração zero no último instante do áudio.
    Números de um dígito de verdade ("1,", "6") ficam (antes eram descartados e a contagem "1, 2, 3..." sumia)."""
    t = w["word"].strip()
    if not re.search(r"[A-Za-zÀ-ÿ0-9]", t) or w["end"] <= w["start"] - 0.01:
        return False
    if ultimo and re.fullmatch(r"[0-9][,.;:!?]*", t) and w["end"] - w["start"] < 0.02 and any(w["end"] >= f - 0.1 and w["end"] <= f + 0.01 for f in _fins):
        return False
    return True


words, alertas = [], []
norm = lambda x: re.sub(r"[^\wÀ-ÿ]", "", x.lower())
for seg in r["segments"]:
    sw = seg.get("words", [])
    ok = [w for k, w in enumerate(sw) if vale(w, k == len(sw) - 1)]
    words += [{"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)} for w in ok]
    # conferência: a frase do trecho tem palavras que não vieram na lista palavra por palavra? (o Whisper às vezes
    # pula palavras no modo palavra por palavra, ex. uma contagem rápida) → avisa com o trecho
    frase = [norm(t) for t in seg["text"].split() if norm(t)]
    lista = [norm(w["word"]) for w in ok if norm(w["word"])]
    if len(frase) > len(lista):
        faltam = list(frase)
        for t in lista:
            if t in faltam:
                faltam.remove(t)
        alertas.append(f"{seg['start']:.2f}–{seg['end']:.2f} s: faltam {len(frase) - len(lista)} palavra(s) na lista "
                       f"({' '.join(faltam[:12])}) — frase: \"{seg['text'].strip()}\"")
os.makedirs(P.path("transcricao"), exist_ok=True)
alerta_arq = P.path(f"transcricao/{nome}.alertas.txt")
if alertas:
    open(alerta_arq, "w", encoding="utf-8").write("\n".join(alertas) + "\n")
    for a in alertas:
        print("⚠️  palavras puladas na transcrição:", a)
    print(f"   → retranscrever esses trechos isolados e inserir as palavras com tempo em transcricao/{nome}.words.json")
elif os.path.exists(alerta_arq):
    os.remove(alerta_arq)
json.dump(words, open(P.path(f"transcricao/{nome}.words.json"), "w", encoding="utf-8"), ensure_ascii=False)
with open(P.path(f"transcricao/{nome}.txt"), "w", encoding="utf-8") as f:
    for seg in r["segments"]:
        f.write(f"[{seg['start']:6.2f}-{seg['end']:6.2f}] {seg['text'].strip()}\n")
print(f"{len(words)} palavras → transcricao/{nome}.words.json")
