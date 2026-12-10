"""Gravação do midias.json sem apagar o trabalho do outro (revisão de 2026-11-21, Amanda: "preciso corrigir todos os
furos"). Duas pessoas escrevem nesse arquivo ao mesmo tempo:
- ELA, pela página (midias.html manda o arquivo INTEIRO a cada clique): escolhas, jeito de mostrar, animação,
  observação, unir/separar...;
- o CLAUDE, pelos scripts (midias_quadros, midias_miniaturas, midias_conferir, midias_pedidos): prévias, miniaturas,
  opções novas, respostas aos comentários.
Cada um lia o arquivo, trabalhava (às vezes minutos) e gravava a cópia velha por cima: o clique dela sumia, ou as
opções novas do Claude sumiam e o comentário voltava a ficar pendente. Agora:
- `gravar(arq, d)`: de uma vez (arquivo ao lado + troca), nunca um arquivo pela metade;
- `juntar_dela(antes, novo, atual)`: o script, antes de gravar, devolve ao `novo` tudo o que ELA mudou enquanto ele
  trabalhava (o que está diferente entre o arquivo de quando ele começou e o de agora);
- `juntar_claude(entrada, atual)`: o servidor, ao receber a página, devolve o que é do CLAUDE e a página não conhece
  (opções novas, miniaturas, prévias, respostas) — as opções novas vão no fim, então as escolhas dela não mudam de lugar.
"""
import copy, json, os

# o que ela muda na página (o mesmo HIST_CAMPOS do midias.html, + o envio)
CAMPOS_DELA = ["escolha", "escolhas", "estilo_escolhido", "jeito_auto", "animacao", "inteira", "som_video", "nota", "uniao", "de", "ate",
               "de0", "ate0", "fala", "fala0", "escolhidas0", "oculto_por", "caixa_dela", "dur"]
TOPO_DELA = ["enviado"]
# o que só o Claude grava (a página nunca muda: o que vier dela pode estar velho)
CAMPOS_CLAUDE = ["nota_atendida", "nota_resposta", "nota_resposta_em", "quadro", "recorte", "recorte_cheio", "estilos",
                 "anim_planos", "anim_dur", "anim_rosto", "irmaos", "leg", "leg_y", "posicao", "recorte_alt", "alt_thumb"]
CAMPOS_OPCAO_CLAUDE = ["thumb", "thumb_de", "cena", "print", "traduzida", "guardada", "arquivo", "nova", "pedido_nota", "trecho_baixado"]


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json_seguro

# MOMENTO QUE SAIU DO VÍDEO (Amanda, 2026-12-08, "pode seguir com cautela e inteligencia"): o trecho dele foi tirado no
# Preview e o tempo dele virou zero (ou menos que uma lasca, a mesma medida do cortar_video.juntar_lascas: o que é mais
# curto que isso não tem mais nada no vídeo). Fica no arquivo (voltar uma Versão traz de volta), mas não aparece na aba
# Mídias, não conta no Enviar escolhas nem nos pedidos de busca e não é baixado. O "só a mídia" nasce com tempo zero de
# propósito (a duração é o "dur") e nunca conta. A MESMA conta na página: foraDoVideo (midias.html e video.html).
LASCA = 0.07


def fora_do_video(L):
    return (isinstance(L, dict) and not L.get("so_midia") and isinstance(L.get("de"), (int, float))
            and isinstance(L.get("ate"), (int, float)) and L["ate"] - L["de"] < LASCA)


# "Só você falando" que ganha mídia (Amanda, 2026-11-23: "o jeito troca sozinho ... e dá pra mudar depois"): o jeito do
# estilo pra imagem nova (config.jeito_imagem_nova; 2026-12-05, "O jeito do estilo": o mesmo da aba Mídias e do Ajuste
# fino). Fora da lista do momento: o 1º jeito com mídia. A MESMA conta na página (midias.html: semMidia, jeitoComMidia).


def sem_midia(L):
    atual = L.get("estilo_escolhido") or L.get("codigo")
    return atual == "B1" or any(e.get("codigo") == atual and e.get("sem_midia") for e in L.get("estilos") or [])


def jeito_com_midia(L, preferido):
    """o jeito que o momento "só você falando" ganha com a mídia: `preferido` (config.jeito_imagem_nova do estilo).
    Momento sem a lista de jeitos ainda (a prévia da aba não foi feita): o do estilo, nunca fica sem jeito (2026-12-10)."""
    if not L.get("estilos"):
        return preferido
    ok = [e for e in L.get("estilos") or [] if not e.get("pendente") and not e.get("sem_midia") and e.get("codigo") != "B1"]
    return next((e["codigo"] for e in ok if e.get("codigo") == preferido), ok[0]["codigo"] if ok else None)


def ler(arq):
    return json_seguro.ler(arq)


def gravar(arq, d):
    """grava de uma vez, sob a trava entre programas (json_seguro). Pra gravar o que um script refez, use
    `salvar_juntando` (nunca apaga o que outro gravou enquanto isso)."""
    with json_seguro.trava(arq):
        json_seguro.gravar(arq, d)


def salvar_juntando(arq, base, minha):
    """o jeito certo de um script gravar o midias.json (revisão de 2026-11-21): sob a trava, relê o arquivo de agora e
    aplica só o que ESTE script mudou desde que leu (`base`). O que ela clicou e o que outro script do Claude gravou
    enquanto isso ficam (json_seguro.juntar3). Devolve o que foi gravado."""
    with json_seguro.trava(arq):
        atual = json_seguro.ler(arq) if os.path.exists(arq) else {}
        d = json_seguro.juntar3(base, minha, atual)
        # os momentos sempre na ordem do tempo (2026-11-23: a junção punha os novos no fim da lista, e a página mostrava
        # os "só você falando" depois de 1:32; o "Unir" junta vizinhos pela ordem)
        if isinstance(d.get("lugares"), list):
            d["lugares"].sort(key=lambda l: (not isinstance(l, dict) or l.get("de") is None, (l.get("de") or 0) if isinstance(l, dict) else 0,
                                             not (isinstance(l, dict) and l.get("so_midia"))))
        json_seguro.gravar(arq, d)
    return d


def foto(d):
    return copy.deepcopy(d)


_NADA = object()


def _por_id(d):
    return {x.get("id"): x for x in (d or {}).get("lugares", [])}


def juntar_dela(antes, novo, atual):
    """(antigo) devolve ao `novo` o que ela mudou desde `antes`. Desde 2026-11-21 os scripts usam `salvar_juntando`, que
    também guarda o que OUTRO script gravou; fica pra quem ainda chama."""
    return json_seguro.juntar3(antes, novo, atual)
    A, T = _por_id(antes), _por_id(atual)
    for l in novo.get("lugares", []):
        a, t = A.get(l.get("id")), T.get(l.get("id"))
        if t is None:
            continue
        a = a or {}
        for f in CAMPOS_DELA:
            va, vt = a.get(f, _NADA), t.get(f, _NADA)
            if va != vt:                       # ela mexeu enquanto o script trabalhava: vale o dela
                if vt is _NADA:
                    l.pop(f, None)
                else:
                    l[f] = copy.deepcopy(vt)
        # opções que entraram por ela enquanto isso ("+ Mandar foto ou vídeo seu", unir): ficam, no fim
        tem = {o.get("link") for o in l.get("opcoes", [])}
        ja = {o.get("link") for o in a.get("opcoes", [])}
        for o in t.get("opcoes", []):
            if o.get("link") and o["link"] not in tem and o["link"] not in ja:
                l.setdefault("opcoes", []).append(copy.deepcopy(o))
                tem.add(o["link"])
    for f in TOPO_DELA:
        if (antes or {}).get(f) != (atual or {}).get(f):
            novo[f] = (atual or {}).get(f)
    return novo


def juntar_claude(entrada, atual):
    """devolve à `entrada` (o arquivo inteiro que a página mandou) o que é do Claude e a página não tinha."""
    T = _por_id(atual)
    for l in entrada.get("lugares", []):
        t = T.get(l.get("id"))
        if not t:
            continue
        for f in CAMPOS_CLAUDE:
            if f in t:
                l[f] = copy.deepcopy(t[f])
        por_link = {o.get("link"): o for o in t.get("opcoes", []) if o.get("link")}
        tem = set()
        for o in l.get("opcoes", []):
            src = por_link.get(o.get("link"))
            if src:
                for k in CAMPOS_OPCAO_CLAUDE:
                    if k in src:
                        o[k] = copy.deepcopy(src[k])
            tem.add(o.get("link"))
        # opção que o Claude pôs depois de a página carregar (pedido de um comentário): fica, no fim. As que vieram de
        # outro momento (unir) não voltam: separar tira elas de propósito
        for o in t.get("opcoes", []):
            if o.get("link") and o["link"] not in tem and not o.get("veio_de"):
                l.setdefault("opcoes", []).append(copy.deepcopy(o))
                tem.add(o["link"])
    return entrada
