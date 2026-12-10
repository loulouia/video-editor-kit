"""Aplica o filtro escolhido no vídeo JÁ CORTADO (Amanda, 2026-11-17: "lógica burra que faz demorar demais").

O filtro só muda a cor, nunca um tempo: refazer o corte a partir da gravação (cortes.py, lê o bruto de novo) era
desperdício. Aqui o aroll.mp4 recebe o filtro numa passada só (segundos), a partir da cópia sem filtro
(composicao/assets/aroll_sem_filtro.mp4, guardada na primeira vez).

  python motor/aplicar_filtro.py projetos/<slug>     (lê projeto.json -> "filtro"; grava antes o filtro lá)

O cortes.py grava cache/filtro_aplicado.json com o filtro que saiu no corte; daqui pra frente este arquivo sabe qual
filtro está no aroll.mp4. Depois: o storyboard/preview remontam sozinhos (a chave do cache muda com o aroll).
"""
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

MARCA = "cache/filtro_aplicado.json"


def gravar_marca(P, fid):
    os.makedirs(P.path("cache"), exist_ok=True)
    json.dump({"filtro": fid or "original"}, open(P.path(MARCA), "w", encoding="utf-8"))


def aplicado(P):
    try:
        return json.load(open(P.path(MARCA), encoding="utf-8")).get("filtro") or "original"
    except (OSError, ValueError):
        return None


def aplicar(P):
    quer = P.p.get("filtro") or "original"
    tem = aplicado(P)
    A = P.assets
    aroll, base = os.path.join(A, "aroll.mp4"), os.path.join(A, "aroll_sem_filtro.mp4")
    if tem == quer:
        print(f"filtro: {quer} já está no vídeo cortado — nada a fazer")
        return False
    if not os.path.exists(base):
        if tem == "original":
            shutil.copy2(aroll, base)          # o vídeo cortado sem filtro, guardado pras próximas trocas
        elif so_o_de_agora(P.dir, dict(P.p, filtro=tem)):     # sem o original: o corte sairia com a cor de agora, calado (2026-12-07); a cor que o vídeo TEM, não a pedida
            sys.exit(f"o vídeo original não está mais neste computador: a cor do vídeo fica no filtro de agora ({tem})")
        else:   # não sei qual era a cor original: refaz o corte (o único caso que lê a gravação de novo)
            print("filtro: sem a cópia sem filtro — refazendo o corte a partir da gravação")
            r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cortes.py"),
                                P.dir, os.path.join(RAIZ, "brutos", P.p.get("bruto") or "")])
            if r.returncode:
                sys.exit("cortes.py falhou")
            return True
    cadeia = P.filtro()
    tmp = aroll + ".parte.mp4"
    if cadeia:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", base, "-vf", cadeia, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, aroll)
    else:
        shutil.copy2(base, aroll)
    gravar_marca(P, quer)
    # recortes de momento (tela verde, órbita) foram feitos com a cor antiga
    shutil.rmtree(P.path("cache", "recortes"), ignore_errors=True)
    if os.path.exists(P.path("cache", "subject.webm")):
        print("⚠️ o recorte do vídeo inteiro (cache/subject.webm) tem a cor antiga: refazer se ele for usado")
    print(f"filtro: {tem} → {quer} aplicado no vídeo cortado (sem ler a gravação de novo)")
    return True


def so_o_de_agora(pd, pj):
    """o filtro que o vídeo já tem, quando a cor dele não pode mais mudar (Amanda, 2026-12-07: "nessa situação rara, o
    único filtro disponível na aba escolhas vai ser o original"): sem o vídeo original em brutos/, sem a cópia sem filtro
    e com um filtro já no vídeo cortado. Senão None: todo filtro vale (do "Original", a cópia sem filtro sai do próprio
    vídeo cortado)."""
    brutos = pj.get("brutos") or [pj.get("bruto") or ""]
    A = os.path.join(pd, "composicao", "assets")
    if all(os.path.isfile(os.path.join(RAIZ, "brutos", b)) for b in brutos) or not os.path.isfile(os.path.join(A, "aroll.mp4")) \
            or os.path.isfile(os.path.join(A, "aroll_sem_filtro.mp4")):
        return None
    try:
        tem = json.load(open(os.path.join(pd, MARCA), encoding="utf-8")).get("filtro") or "original"
    except (OSError, ValueError):
        tem = pj.get("filtro") or ("grading" if pj.get("grading") else "original")
    return None if tem == "original" else tem


def pergunta_na_pagina(pd, pj, painel):
    """a pergunta Filtro como a página mostra: sempre com uma resposta (nunca trava o Aprovar escolhas por algo que ela
    não escolhe: 2026-12-02 e 2026-12-07, "mesmo se o computador do usuário for uma carroça de lentidão"); com a cor
    presa (so_o_de_agora), só o filtro do vídeo, já marcado, e o porquê. Só o que a página mostra: o painel.json não muda."""
    pl = (painel or {}).get("plano") or {}
    qs = [q for q in pl.get("perguntas") or [] if q.get("id") == "filtro"]
    if not qs:
        return painel
    preso, agora = so_o_de_agora(pd, pj), pj.get("filtro") or ("grading" if pj.get("grading") else "original")
    novas = []
    for q in pl.get("perguntas"):
        if q.get("id") == "filtro":
            q = dict(q)
            ops = q.get("opcoes") or []
            if preso:
                q["opcoes"] = [o for o in ops if o.get("id") == preso] or [{"id": preso, "texto": "O filtro do vídeo"}]
                q["resposta"] = preso
                q["explica"] = "só o filtro que o vídeo já tem: o vídeo original não está mais neste computador pra trocar a cor"
            elif q.get("resposta") is None and ops:
                q["resposta"] = agora if any(o.get("id") == agora for o in ops) else ops[0].get("id")
        novas.append(q)
    return dict(painel, plano=dict(pl, perguntas=novas))


if __name__ == "__main__":
    aplicar(Projeto(sys.argv[1]))
