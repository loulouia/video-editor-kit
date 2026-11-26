"""Conferência automática do painel de mídias (Amanda, 2026-11-11): o que ela proibiu nunca chega na aba Mídias.
Roda sozinho no fim do midias_miniaturas.py (e pode rodar à mão). Faz sem perguntar:
- tira as opções que são thumbnail do YouTube (foto de capa de vídeo: apelativa, poluída);
- vídeo do YouTube com capa do YouTube como miniatura: a capa sai (o midias_miniaturas.py põe uma cena do próprio vídeo);
- tira opções sem miniatura que não sejam "você manda"/"eu faço";
- se a opção ESCOLHIDA por ela cair numa dessas, tira e desmarca, e avisa (a Claude conta pra ela escolher de novo).
E avisa (não tira, porque precisa do olho do Claude):
- título que parece inglês (reescrever em português claro);
- opção do Pinterest com título de meme/cartaz/dica (só foto de verdade entra);
- matéria (print) que não foi traduzida pro português;
- lugar com menos de 2 opções.
O olho do Claude continua obrigatório: antes de mostrar, montar a folha com todas as capas e tirar capa apelativa, cartaz,
infográfico, meme desenhado, ilustração, foto de banco/IA, tela preta (regras no CLAUDE.md, critério editorial).

Uso: python motor/midias_conferir.py projetos/<slug> [--so <lugar>]   (--so: confere e grava só aquele lugar)
"""
import json, os, re, sys

PROJ = sys.argv[1]
ARQ = os.path.join(PROJ, "midias.json")
D = json.load(open(ARQ, encoding="utf-8"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midias_arquivo as _MA
D0 = _MA.foto(D)
SO = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None

EN = re.compile(r"\b(the|and|with|your|you|how|what|why|for|this|that|of|to|is|are|my|best|ideas|tips|guide|ultimate)\b", re.I)
PT = re.compile(r"[ãõçáéíóúâêô]|\b(de|do|da|que|com|para|pra|uma|um|você|não|seu|sua|como)\b", re.I)
CARTAZ = re.compile(r"meme|template|infogr|cartaz|dicas?|ideias para|ganhe|ganhar dinheiro|pode copiar|R\$|\d+\s*(prompts|ideias|formas|passos)", re.I)


def capa_youtube(o):
    t = (o.get("thumb") or "")
    return "ytimg.com" in t or (o.get("tipo") == "imagem" and (o.get("thumb_youtube") or "youtube.com" in (o.get("link") or "")
                                                                 or "youtu.be" in (o.get("link") or "")))


tirados, desmarcados, avisos = 0, [], []
for L in D.get("lugares", []):
    if SO and L.get("id") != SO:
        continue
    esc, novo, ne = L.get("escolha"), [], None
    velho_novo = {}   # índice antigo -> novo (as escolhas dela andam junto quando uma opção sai)
    for j, o in enumerate(L.get("opcoes", [])):
        fora = False
        if o.get("tipo") == "imagem" and capa_youtube(o):
            fora = True                                         # thumbnail do YouTube como foto: nunca
        elif o.get("tipo") in ("youtube", "video") and "ytimg.com" in (o.get("thumb") or ""):
            o["thumb"], o["thumb_de"] = "", None                # capa do YouTube no cartão: sai (vem a cena do vídeo)
        if fora:
            tirados += 1
            if j == esc:
                desmarcados.append(L["id"])
            continue
        if j == esc:
            ne = len(novo)
        velho_novo[j] = len(novo)
        novo.append(o)
        if o.get("tipo") in ("voce", "claude") or o.get("seu"):
            continue
        tit, fonte = o.get("titulo") or "", o.get("fonte") or ""
        if EN.search(tit) and not PT.search(tit):
            avisos.append(f"{L['id']}: título em inglês — reescrever em português: \"{tit[:60]}\"")
        if "Pinterest" in fonte and CARTAZ.search(tit):
            avisos.append(f"{L['id']}: Pinterest com cara de meme/cartaz — conferir/tirar: \"{tit[:60]}\"")
        if o.get("tipo") == "pagina" and o.get("print") and o.get("traduzida") is False:
            avisos.append(f"{L['id']}: matéria sem tradução — tirar ou refazer o print: \"{tit[:60]}\"")
    L["opcoes"] = novo
    if esc is not None:
        L["escolha"] = ne
    if L.get("escolhas"):   # várias escolhidas: os números acompanham; a que saiu, sai da lista (e ela é avisada)
        _antes = list(L["escolhas"])
        L["escolhas"] = [velho_novo[j] for j in L["escolhas"] if j in velho_novo] or None
        if len(L["escolhas"] or []) < len(_antes) and L["id"] not in desmarcados:
            desmarcados.append(L["id"])
        if not L["escolhas"]:
            L.pop("escolhas")
        elif L.get("escolha") is None:     # a 1ª saiu: a próxima escolhida vira a principal
            L["escolha"] = L["escolhas"][0]
    if len([o for o in novo if o.get("tipo") not in ("voce", "claude")]) < 2:
        avisos.append(f"{L['id']}: só {len(novo)} opção(ões) — buscar mais (TikTok/Instagram por tema)")
if desmarcados:
    D["enviado"] = None
    D.setdefault("avisos_conferencia", []).append({"desmarcados": desmarcados})
# só o que a conferência mudou entra; o resto (cliques dela, outro script) fica (midias_arquivo.salvar_juntando)
D = _MA.salvar_juntando(ARQ, D0, D)
print(f"conferência do painel: {tirados} thumbnail(s) do YouTube tirada(s)"
      + (f"; DESMARCADAS (avisar a pessoa pra escolher de novo): {', '.join(desmarcados)}" if desmarcados else ""))
for a in avisos:
    print("  ⚠️ ", a)
