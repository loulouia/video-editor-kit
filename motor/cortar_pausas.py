"""Corta pausas E respiros do bruto pelo detector de fala (motor/voz_tom.py: decide pelo TOM, não pelo volume) e grava cortes.json.

Todo trecho sem fala (silêncio, respiro, ruído) com pelo menos `pausa_min_s` vira corte, deixando `margem_antes_s`
depois do fim da fala e `margem_depois_s` antes da fala voltar. A fala já inclui uma folguinha pras consoantes sem tom
(`antes_s`/`depois_s`), então o fim das palavras não é comido.
Também corta o começo (antes da primeira fala) e grava o fim em projeto.json ("fim") — a não ser que o fim tenha sido
escolhido pela pessoa ("fim_escolhido": true, ex. pra tirar uma despedida no final): esse nunca é trocado.
Valores no padrão: padrao.json → "cortes": {"tom_min", "volume_min_db", "antes_s", "depois_s", "pausa_min_s",
"margem_antes_s", "margem_depois_s"}.
Trechos marcados em projeto.json → "cortes_config": {"manter": [[de, ate, "motivo"], ...]} nunca são cortados.

Uso: python motor/cortar_pausas.py projetos/<video> <bruto>
Depois: motor/cortes.py → retranscrever o A-roll e comparar com a transcrição do bruto (nenhuma palavra pode sumir).
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto
from voz_tom import fala_ativa, trechos_sem_voz

P = Projeto(sys.argv[1])
if (P.S.get("cortes") or {}).get("detector") != "tom":
    sys.exit(f"o padrão {P.p['padrao']} não usa o detector de tom (padrao.json -> cortes.detector); este passo é só do basico")
bruto = __import__("config").som_da_gravacao(P, sys.argv[2])   # gravação em partes: o som emendado
C = P.S.get("cortes", {})
MIN = __import__("config").pausas_do_video(P)["min_tom"]   # o do estilo (pausa_min_s); fala natural (aba Escolhas): só as longas
MA, MD = C.get("margem_antes_s", 0.0), C.get("margem_depois_s", 0.0)
MANTER = [tuple(m[:2]) for m in P.p.get("cortes_config", {}).get("manter", [])]

t, ativo, e, piso = fala_ativa(bruto, C)
fala = [float(t[k]) for k in range(len(t)) if ativo[k]]
ini_fala, fim_fala = fala[0], fala[-1]

cortes = [{"de": 0.0, "ate": round(max(0.0, ini_fala - MD), 3), "motivo": "início"}] if ini_fala - MD > 0.05 else []
for a, b in trechos_sem_voz(t, ativo, MIN):
    if a <= ini_fala or b >= fim_fala:
        continue
    de, ate = a + MA, b - MD
    if ate - de < 0.05 or any(x < ate and y > de for x, y in MANTER):
        continue
    cortes.append({"de": round(de, 3), "ate": round(ate, 3), "motivo": "pausa/respiro"})
json.dump(cortes, open(P.path("cortes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if P.p.get("fim_escolhido") and P.p.get("fim"):
    fim_fala = min(fim_fala, P.p["fim"])          # fim escolhido pela pessoa: fica, e os cortes param nele
    cortes = [c for c in cortes if c["de"] < P.p["fim"]]
    json.dump(cortes, open(P.path("cortes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
else:
    P.p["fim"] = round(fim_fala + 0.3, 3)
json.dump(P.p, open(P.path("projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tirado = sum(c["ate"] - c["de"] for c in cortes)
print(f"silêncio da sala {piso:.1f} dB | {len(cortes)} cortes, {tirado:.1f} s tirados (pausas e respiros com {MIN:g} s "
      f"ou mais) | fim {P.p['fim']} s")
