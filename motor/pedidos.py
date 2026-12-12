"""Pedidos da página que esperam a confirmação no chat do Claude (Amanda, 2026-11-22: "o chat aqui no claude app, com os
botões de escolhas rápidas, ser o principal").

A página é onde ela escolhe. Avançar de etapa, enviar e refazer começam com um clique na página, que vira um PEDIDO
(painel.json -> "pedidos"); a aba fica congelada com o aviso "Confirme no chat do Claude para continuar" e o botão
de cancelar. O Claude só age num pedido aberto, depois que ela clica no botão do chat. Sem vigia: nada acorda o Claude
sozinho e o Claude nunca "olha a página" sem um clique dela.

  python motor/pedidos.py projetos/<slug> ver               os pedidos abertos e o que ela já fez em cada etapa
  python motor/pedidos.py projetos/<slug> comecar <id>      o Claude começou (a página mostra "o Claude começou")
  python motor/pedidos.py projetos/<slug> atender <id>      terminou (o painel.py pronto também fecha sozinho)
  python motor/pedidos.py projetos/<slug> cancelar <id>     cancelar pelo chat: volta a etapa a como estava antes do clique
  python motor/pedidos.py projetos/<slug> resolvido         os erros da página que vieram pro Claude foram resolvidos
  python motor/pedidos.py todos                             os vídeos com pedido esperando confirmação

Quem grava: só este programa (pelo servidor ou pela linha de comando), sempre sob a trava (json_seguro.editar).
A página nunca grava a chave "pedidos" (o POST do painel só mexe em plano/storyboard/preview/entrega).
"""
import json, os, sys, time, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json_seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAPAS = ["escolhas", "midias", "storyboard", "preview", "entrega"]

# cada clique que vira pedido: a etapa, o botão do chat que confirma e o botão da página que cancela
TIPOS = {
    "aprovar_escolhas":    {"etapa": "escolhas",   "botao": "Aprovei as escolhas",    "cancelar": "Cancelar aprovação"},
    "comentar_escolhas":   {"etapa": "escolhas",   "botao": "Mandei comentários",     "cancelar": "Cancelar envio"},   # só no plano completo, que sai depois da aprovação
    "enviar_midias":       {"etapa": "midias",     "botao": "Enviei minhas escolhas", "cancelar": "Cancelar envio"},
    "aprovar_storyboard":  {"etapa": "storyboard", "botao": "Aprovei o storyboard",    "cancelar": "Cancelar aprovação"},
    "comentar_storyboard": {"etapa": "storyboard", "botao": "Mandei ajustes",         "cancelar": "Cancelar envio"},   # Amanda, 2026-12-01: "mandei ajustes" (comentários e escolhas juntos)
    "aprovar_preview":     {"etapa": "preview",    "botao": "Aprovei o vídeo",        "cancelar": "Cancelar aprovação"},
    "comentar_preview":    {"etapa": "preview",    "botao": "Mandei mudanças",        "cancelar": "Cancelar envio"},
    "refazer":             {"etapa": "preview",    "botao": "Mandei mudanças",        "cancelar": "Descartar mudanças"},
    "voltar":              {"etapa": "preview",    "botao": "Mandei mudanças",        "cancelar": "Descartar mudanças"},
    # desistir das mudanças feitas depois do "Quero mexer" (2026-11-26): tudo volta a como estava (ajuste.py desistir)
    "desistir":            {"etapa": "escolhas",   "botao": "Desisti das mudanças",   "cancelar": "Continuar mexendo"},
    "aprovar_entrega":     {"etapa": "entrega",    "botao": "Aprovei capa e legenda", "cancelar": "Cancelar aprovação"},
    "comentar_entrega":    {"etapa": "entrega",    "botao": "Mandei comentários",     "cancelar": "Cancelar envio"},
}
# a chave do painel.json de cada etapa (a aba Escolhas é "plano" no painel.json)
CHAVE = {"escolhas": "plano", "storyboard": "storyboard", "preview": "preview", "entrega": "entrega"}
ABERTOS = ("esperando", "em_andamento", "descartando")
GUARDAR_FEITOS = 20


def _pj(pj):
    return os.path.join(pj, "painel.json")


def _agora():
    return time.strftime("%d/%m/%Y %H:%M"), int(time.time() * 1000)


def _ler(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def abertos(pj, d=None):
    d = d if d is not None else _ler(_pj(pj))
    return [p for p in d.get("pedidos") or [] if p.get("estado") in ABERTOS]


def _fechar(d, p, estado, nota=""):
    p = dict(p, estado=estado, fechado=_agora()[0], **({"nota": nota} if nota else {}))
    # comentário do vídeo atendido fica na lista como "✓ atendido" e sai da conta do botão (Amanda, 2026-11-26: o comentário
    # já feito continuava contando e o "Aprovar o vídeo" não aparecia)
    if estado == "atendido" and (p.get("tipo") == "comentar_preview" or (p.get("tipo") == "refazer" and p.get("comentarios"))):
        for n in (d.get("preview") or {}).get("notas") or []:
            n.setdefault("feito", p["fechado"])
    if estado == "atendido" and p.get("etapa") in CHAVE and isinstance(d.get(CHAVE[p["etapa"]]), dict):
        d[CHAVE[p["etapa"]]].pop("aprovado_antes", None)     # a aprovação nova valeu: a de antes não volta mais
    d["pedidos"] = [x for x in d.get("pedidos") or [] if x.get("id") != p["id"]]
    d["feitos"] = ((d.get("feitos") or []) + [p])[-GUARDAR_FEITOS:]
    return p


def criar(pj, tipo, extra=None):
    """o clique da página. Um pedido aberto da mesma etapa que o Claude ainda não começou é trocado pelo novo (ela clicou
    de novo); com o Claude já trabalhando na etapa, o clique é recusado (a aba está congelada)."""
    if tipo not in TIPOS:
        raise ValueError(f"pedido desconhecido: {tipo}")
    t = TIPOS[tipo]
    quando, ts = _agora()
    with json_seguro.editar(_pj(pj)) as d:
        for p in abertos(pj, d):
            if p["etapa"] == t["etapa"]:
                if p["estado"] != "esperando":
                    raise ValueError("o Claude já está trabalhando nesta etapa: espere ele terminar")
                _fechar(d, p, "trocado", "ela clicou de novo")
        p = {"id": uuid.uuid4().hex[:8], "tipo": tipo, **t, "estado": "esperando", "quando": quando, "quando_ts": ts,
             **(extra or {})}
        d.setdefault("pedidos", []).append(p)
        # o aviso "trabalhando" de antes (provisório) não vale mais: o relógio só aparece quando o Claude começa
        if (d.get("trabalhando") or {}).get("provisorio"):
            d.pop("trabalhando", None)
    return p


def _achar(d, pid):
    p = next((x for x in d.get("pedidos") or [] if x.get("id") == pid), None)
    if not p:
        f = next((x for x in reversed(d.get("feitos") or []) if x.get("id") == pid), None)
        raise ValueError(f"esse pedido já foi {'cancelado' if f and f['estado'] in ('cancelado', 'descartado') else 'fechado'}"
                         if f else "pedido não encontrado")
    return p


def comecar(pj, pid):
    with json_seguro.editar(_pj(pj)) as d:
        p = _achar(d, pid)
        if p["estado"] == "descartando":
            raise ValueError("ela pediu pra descartar este pedido")
        p["estado"], p["comecou"] = "em_andamento", _agora()[0]
    return p


def atender(pj, pid, estado="atendido", nota=""):
    with json_seguro.editar(_pj(pj)) as d:
        return _fechar(d, _achar(d, pid), estado, nota)


def atender_etapa(pj, aba):
    """painel.py pronto: a etapa ficou pronta, os pedidos em andamento que levaram até ela estão atendidos — os dela e os
    de qualquer etapa antes (Amanda, 2026-11-30: com "Não, só eu falando" a aba Mídias é pulada, e o pedido das Escolhas
    ficava aberto com o storyboard pronto: a página travada em "O Claude começou")."""
    et = "escolhas" if aba == "plano" else aba
    antes = ETAPAS[:ETAPAS.index(et) + 1] if et in ETAPAS else [et]
    with json_seguro.editar(_pj(pj)) as d:
        for p in abertos(pj, d):
            # o "Desistir das mudanças" só fecha quando o desistir termina (pedidos.py atender): nunca por uma etapa pronta
            if p["estado"] == "em_andamento" and p["etapa"] in antes and p["tipo"] != "desistir":
                _fechar(d, p, "atendido")


def lembrar_aprovacao(e, antes):
    """a etapa aprovada que ela aprova de novo sem mudar nada guarda a aprovação de antes (2026-12-10, IMG_1265: aprovou
    as Escolhas de novo, o pedido foi cancelado e a aprovação das 21:06 sumiu, travando o vídeo). Mudou algo (a aprovação
    sai): não há o que lembrar."""
    agora = e.get("aprovado")
    if not agora:
        e.pop("aprovado_antes", None)
    elif antes and antes != agora and not e.get("aprovado_antes"):
        e["aprovado_antes"] = antes


def _desfazer(pj, d, p):
    """o clique dela volta atrás: a etapa fica como estava antes do clique (a aprovação ou o envio some)."""
    if p["tipo"] == "desistir":             # cancelar o desistir não desfaz nada: ela continua mexendo
        return
    if p["etapa"] == "midias":
        f = os.path.join(pj, "midias.json")
        if os.path.exists(f):
            with json_seguro.editar(f) as md:
                md["enviado"] = None
        return
    if p["tipo"] in ("refazer", "voltar"):
        a = d.setdefault("ajuste", {})
        if p.get("estado") == "esperando":       # descartar antes de o Claude começar: as mudanças são perdidas
            a["rascunho"] = [] if p["tipo"] == "refazer" else a.get("rascunho") or []
        return
    k = CHAVE[p["etapa"]]
    e = d.get(k) or {}
    e["aprovado"] = e.pop("aprovado_antes", None)       # a aprovação de antes do clique volta; sem ela, sem aprovação
    e.pop("confirmado", None)
    d[k] = e


def cancelar(pj, pid, pela="pagina"):
    """pela página: só antes de o Claude começar (ou o "Descartar mudanças" do Salvar e refazer, que para o trabalho na
    hora e põe de volta a cópia de antes: motor/ajuste.py executar). Pelo chat (pela="claude"): o Claude já parou o trabalho dele num ponto
    seguro; o pedido sai e a etapa volta a como estava antes do clique."""
    with json_seguro.editar(_pj(pj)) as d:
        p = _achar(d, pid)
        if p["estado"] == "descartando":
            return p
        if p["estado"] == "em_andamento" and p["tipo"] in ("refazer", "voltar"):
            p["estado"] = "descartando"            # o ajuste.py executar para na hora e põe a cópia de antes no lugar
            p["pediu_descartar"] = _agora()[0]
            return p
        if p["estado"] == "em_andamento" and pela != "claude":
            raise ValueError("o Claude já começou: pra parar, peça no chat do Claude")
        _desfazer(pj, d, p)
        if (d.get("trabalhando") or {}).get("provisorio"):
            d.pop("trabalhando", None)
        return _fechar(d, p, "cancelado", "pela página" if pela != "claude" else "pelo chat")


# ------------------------------------------------------------------ o que ela já fez em cada etapa
def estado(pj, etapa):
    """o que a página gravou em cada etapa (painel.json / midias.json)."""
    pn = _ler(_pj(pj))
    if etapa == "escolhas":
        pl = pn.get("plano") or {}
        return {"aprovado": pl.get("aprovado"), "geral": pl.get("geral"), "notas": pl.get("notas")}
    if etapa == "midias":
        md = _ler(os.path.join(pj, "midias.json"))
        import midias_pedidos as _mp      # comentário numa observação, ainda não atendido
        return {"enviado": md.get("enviado"), "pedidos": sorted((l["id"], l["nota"].strip()) for l in _mp.pendentes(md))}
    if etapa in ("storyboard", "preview", "entrega"):
        x = pn.get(etapa) or {}
        e = {"aprovado": x.get("aprovado"), "notas": x.get("notas")}
        if etapa == "preview":
            aj = pn.get("ajuste") or {}
            e.update({"pede_claude": aj.get("pede_claude"), "erro": aj.get("estado") == "erro"})
        return e
    raise SystemExit(f"etapa desconhecida: {etapa}")


def _quando(v):
    """'17/11/2026 21:49' (o que a página grava) -> número pra comparar; sem data legível = 0."""
    import re
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})\D+(\d{1,2}):(\d{2})", str(v or ""))
    if not m:
        return 0
    dd, mo, a, h, mi = map(int, m.groups())
    return (((a * 100 + mo) * 100 + dd) * 100 + h) * 100 + mi


def vez(pj):
    """(etapas com resposta que ainda vale, a última delas). Refazer uma etapa anterior zera as seguintes: uma aprovação
    de etapa seguinte MAIS VELHA que um envio de etapa anterior não vale mais (as Escolhas aprovadas de novo não zeram as
    Mídias: a escolha das fotos não muda; se o estilo mudou, o aplicar_midias.py e o storyboard.py recusam sozinhos)."""
    resp = {}
    for e in ETAPAS:
        x = estado(pj, e)
        ap = x.get("aprovado") or x.get("enviado")
        if ap or (e == "preview" and x.get("pede_claude")):
            resp[e] = (x, ap, _quando(ap))
    validas, piso = [], 0
    for e in ETAPAS:
        if e not in resp:
            continue
        x, ap, q = resp[e]
        if q and piso and q < piso and e != "midias":
            continue
        if q and any(resp[a][2] > q for a in ETAPAS[:ETAPAS.index(e)] if a in resp and not (e == "midias" and a == "escolhas")):
            continue
        validas.append(e)
        piso = max(piso, q)
    return validas, (validas[-1] if validas else None)


def abas_velhas(pj):
    """Storyboard e Preview feitos ANTES do último "Aprovar escolhas" ou "Enviar escolhas" são da versão de antes: a
    página não mostra os quadros nem o botão de aprovar até o Claude refazer (Amanda, 2026-12-02: "voce já liberou o
    storyboard pra mim. por que, se tá dizendo que ainda tem que montar?")."""
    import time
    import ajuste
    velho_sb = ["storyboard"] if ajuste.storyboard_velho(pj) else []     # o tempo do vídeo mudou depois dos quadros (2026-12-07)
    ref = max(_quando(estado(pj, "escolhas").get("aprovado")), _quando(estado(pj, "midias").get("enviado")))
    if not ref:
        return velho_sb
    def q(arq):
        if not os.path.isfile(arq):
            return None
        t = time.localtime(os.path.getmtime(arq))
        return (((t.tm_year * 100 + t.tm_mon) * 100 + t.tm_mday) * 100 + t.tm_hour) * 100 + t.tm_min
    out = []
    for aba, arq in (("storyboard", os.path.join(pj, "storyboard", "momentos.json")),
                     ("preview", os.path.join(pj, "composicao", "preview.json"))):
        if aba == "preview" and not os.path.isfile(arq):     # preview de antes de 2026-11-17: só o mp4
            arq = os.path.join(pj, "composicao", "preview.mp4")
        m = q(arq)
        if m is not None and m < ref:
            out.append(aba)
    return out + [a for a in velho_sb if a not in out]


# ERRO VAI PRO CLAUDE, NUNCA PRA ELA (Amanda, 2026-12-11, no IMG_1263: a prévia do Botão seguir mostrou o erro técnico em
# inglês com o disco cheio → "esse tipo de erro o editor tem que mandar para o Claude e o Claude precisa resolver"): o que
# a página não conseguiu fazer sozinha fica em painel.json -> erros_claude; a página diz "Avisei o Claude" e o Claude lê
# aqui, no começo do `ver`, e resolve antes de tudo; depois, `pedidos.py <pj> resolvido`.
def erro_pro_claude(pj, onde, erro):
    """guarda um erro da página pro Claude (o mesmo `onde` guarda só o último)."""
    with json_seguro.editar(_pj(pj)) as d:
        es = [x for x in d.get("erros_claude") or [] if x.get("onde") != onde]
        d["erros_claude"] = es + [{"onde": onde, "erro": str(erro)[-300:], "quando": time.strftime("%d/%m/%Y %H:%M")}]


def resolvido(pj):
    """o Claude resolveu os erros da página: saem da lista. Devolve quantos eram."""
    with json_seguro.editar(_pj(pj)) as d:
        n = len(d.get("erros_claude") or [])
        d.pop("erros_claude", None)
    return n


def ver(pj):
    """o que o Claude lê quando ela clica num botão do chat: os erros da página que vieram pra ele, os pedidos abertos,
    depois cada etapa."""
    pn = _ler(_pj(pj))
    out = []
    for x in pn.get("erros_claude") or []:
        out.append(f"ERRO PRO CLAUDE ({x.get('quando')}): {x.get('onde')}: {x.get('erro')} — resolver antes de tudo, contar a "
                   "ela em palavras simples o que houve e o que foi feito, e rodar `pedidos.py <pj> resolvido`")
    ab = abertos(pj, pn)
    for p in ab:
        o = {"esperando": "esperando a confirmação dela no chat",
             "em_andamento": "o Claude já começou",
             "descartando": "ela pediu pra DESCARTAR: o ajuste.py executar para na hora e o vídeo volta como estava (se ele não está rodando, rode o executar)"}[p["estado"]]
        extra = f", {p['comentarios']} comentário(s)" if p.get("comentarios") else ""
        extra += f", versão {p['n']}" if p.get("n") else ""
        out.append(f"PEDIDO {p['id']}: {p['tipo']} ({p['etapa']}{extra}), clicado {p['quando']} — {o}; botão do chat: “{p['botao']}”")
        if p["tipo"] == "refazer" and p.get("comentarios"):     # um botão só no Ajuste fino (Amanda, 2026-12-01)
            out.append(f"  + {p['comentarios']} comentário(s) pro Claude no MESMO Salvar e refazer (preview.notas sem feito): "
                       "transformar cada um em mudança no vídeo (ajuste.py devolver …, ou o que o comentário pede) ANTES do "
                       "`ajuste.py executar`, que monta tudo de uma vez; nunca pedir a ela outro Salvar e refazer. Pergunta "
                       "ou o que não muda o vídeo: responder no chat")
    if not ab:
        f = (pn.get("feitos") or [])[-1:]
        if f and f[0]["estado"] in ("cancelado", "descartado"):
            out.append(f"SEM PEDIDO ABERTO. O último ({f[0]['tipo']}, {f[0]['quando']}) foi {f[0]['estado']} {f[0].get('nota', '')}: "
                       "dizer a ela que foi cancelado e qual é o próximo passo na página")
        else:
            out.append("SEM PEDIDO ABERTO: nenhum clique na página esperando o chat. Se ela clicou num botão do chat, dizer "
                       "qual botão da página falta clicar (o pedido nasce do clique na página)")
    validas, ultima = vez(pj)
    for e in ETAPAS:
        x = estado(pj, e)
        ap = x.get("aprovado") or x.get("enviado")
        com = str(ap or "").startswith("com comentários") or bool(x.get("pede_claude"))
        if ap and e not in validas:
            txt = "aprovação antiga (de antes de ela refazer uma etapa anterior): não vale, pedir de novo"
        else:
            txt = "mandou comentários (ler e ajustar)" if com else ("aprovou" if e != "midias" else "enviou") if ap else "ainda não respondeu"
        out.append(f"{e}: {txt}")
    t = pn.get("trabalhando")
    out.append(f"página: {('aviso de trabalho — ' + t.get('texto', '')) if t else 'sem trabalho do Claude em andamento'}")
    # "Não, só eu falando" nas Escolhas: a aba Mídias não existe pra ela, então nunca falta enviar (Amanda, 2026-11-29)
    sem_midias = any(isinstance(q, dict) and q.get("id") == "midias" and q.get("resposta") == "nao"
                     for q in (pn.get("plano") or {}).get("perguntas") or [])
    falta = [e for e in ETAPAS[:ETAPAS.index(ultima)] if e not in validas and not (e == "midias" and sem_midias)] if ultima else []
    if falta:
        out.append(f"=> falta ela {'aprovar' if falta[0] != 'midias' else 'enviar'} {falta[0]} na página (mudou depois e "
                   f"a aprovação zerou): pedir isso, com os botões da etapa")
    elif ultima and estado(pj, "midias").get("pedidos"):
        ps = estado(pj, "midias")["pedidos"]
        out.append(f"=> comentário(s) da aba Mídias ({', '.join(i for i, _ in ps)}): atender com motor/midias_pedidos.py "
                   "<pj> comecar / ver / acrescentar ou responder — o storyboard só depois")
    elif ultima == "escolhas" and _ler(os.path.join(pj, "midias.json")).get("lugares") and not t:
        out.append("=> a aba Mídias já está pronta: a vez é dela (escolher e clicar em Enviar escolhas)")
    elif ultima:
        prox = ETAPAS[ETAPAS.index(ultima) + 1] if ultima != "entrega" else None
        out.append(f"=> ela já passou de {ultima}" + (f"; próximo: preparar {prox} (só com o pedido confirmado no chat)" if prox else "; vídeo aprovado"))
    return "\n".join(out)


def todos():
    """os vídeos com pedido esperando confirmação (conversa nova: o Claude confirma o vídeo antes e só olha o dele)."""
    raiz = os.path.join(RAIZ, "projetos")
    out = []
    for s in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        pj = os.path.join(raiz, s)
        for p in abertos(pj) if os.path.isfile(_pj(pj)) else []:
            out.append(f"{s}: {p['tipo']} ({p['estado']}, {p['quando']}) — botão “{p['botao']}”")
    return "\n".join(out) or "nenhum pedido esperando"


def presos():
    """pedido começado ("O Claude começou" na página) que ficou aberto sem ninguém trabalhando: a aba fica congelada e ela
    não consegue seguir (Amanda, 2026-12-02: o Claude deixou o "Aprovar escolhas" começado enquanto perguntava do título
    e mandou ela pra aba Mídias travada; "Isso não pode acontecer!"). Trabalhando = aviso `trabalhando` no painel.json ou a
    trava de um processo vivo (cache/trabalhando.json). Devolve [(slug, pedido)]."""
    import trava
    raiz = os.path.join(RAIZ, "projetos")
    out = []
    for s in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        pj = os.path.join(raiz, s)
        if not os.path.isfile(_pj(pj)):
            continue
        d = _ler(_pj(pj))
        ps = [p for p in d.get("pedidos") or [] if p.get("estado") == "em_andamento" and p.get("tipo") != "desistir"]
        if ps and not d.get("trabalhando") and not trava.quem(pj):
            out += [(s, p) for p in ps]
    return out


def erros_pendentes():
    """[(slug, erro)] dos erros da página que vieram pro Claude e ainda não foram resolvidos (painel.json -> erros_claude)."""
    raiz = os.path.join(RAIZ, "projetos")
    out = []
    for s in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        if os.path.isfile(_pj(os.path.join(raiz, s))):
            out += [(s, x) for x in _ler(_pj(os.path.join(raiz, s))).get("erros_claude") or []]
    return out


def hook(entrada):
    """o hook Stop (fim de cada resposta do Claude, em toda pasta do editor): pedido preso = o Claude não termina a
    resposta sem liberar a página (exit 2). Na 2ª vez seguida passa com o aviso, pra nunca prender a conversa."""
    ps = presos()
    if not ps:
        es = erros_pendentes()          # o erro que a página mandou pro Claude (2026-12-11): ele resolve na conversa do vídeo
        if es and not entrada.get("stop_hook_active"):
            return 0, json.dumps({"systemMessage": "Erro da página esperando o Claude: " + "; ".join(
                f"{s}: {x.get('onde')}" for s, x in es) + " (na conversa desse vídeo: `pedidos.py projetos/<slug> ver`)"})
        return 0, ""
    lista = "; ".join(f"{s}: {p['tipo']} (pedido {p['id']}, começado {p.get('comecou', '')})" for s, p in ps)
    if entrada.get("stop_hook_active"):
        return 0, json.dumps({"systemMessage": "Ainda há página travada em \"O Claude começou\": " + lista})
    return 2, ("[pedidos] PÁGINA TRAVADA: " + lista + ". A página dela está congelada em \"O Claude começou\" e ninguém "
               "está trabalhando. Antes de terminar a resposta: se o trabalho do pedido acabou ou você está esperando uma "
               "resposta dela, `pedidos.py projetos/<slug> atender <id>` (ou `painel.py projetos/<slug> pronto`); se ainda "
               "vai trabalhar, `painel.py projetos/<slug> trabalhando <aba> \"o que faço\" \"quanto falta\"`. Depois "
               "`painel.py projetos/<slug> conferir-pagina <aba>`.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["todos"]:
        print(todos()); sys.exit(0)
    if sys.argv[1:2] == ["--hook"]:
        try:
            _e = json.load(sys.stdin)
        except Exception:
            _e = {}
        try:
            _cod, _txt = hook(_e)
        except Exception:          # a trava nunca derruba a conversa
            sys.exit(0)
        if _txt:
            (sys.stderr if _cod else sys.stdout).write(_txt)
        sys.exit(_cod)
    _p, _c = os.path.abspath(sys.argv[1]), sys.argv[2]
    try:
        if _c == "ver":
            print(ver(_p))
        elif _c == "comecar":
            print("começou:", comecar(_p, sys.argv[3])["tipo"])
        elif _c == "atender":
            print("atendido:", atender(_p, sys.argv[3])["tipo"])
        elif _c == "resolvido":
            print(f"erros da página resolvidos: {resolvido(_p)}")
        elif _c == "cancelar":
            # o clique dela na página é a vontade dela: o Claude nunca cancela por conta própria (Amanda, 2026-12-01: ela
            # aprovou as Escolhas com os Zooms dinâmicos, clicou no botão errado do chat e o Claude, achando que nada tinha
            # mudado, cancelou a aprovação). Só com o pedido dela no chat (parar, cancelar, ou a resposta dela sobre um
            # pedido de uma conversa que parou). Botão do chat diferente do da página = atender o pedido da página.
            if "--ela-pediu" not in sys.argv:
                raise ValueError("cancelar o clique dela só quando ELA pediu no chat (`cancelar <id> --ela-pediu`). Botão do "
                                 "chat diferente do da página, ou parece que nada mudou: o clique da página vale, atender o pedido "
                                 "(`plano.py <pj> ler` mostra o que mudou) e dizer em uma frase qual clique foi atendido")
            r = cancelar(_p, sys.argv[3], pela="claude")
            print(("descartando (o ajuste.py executar para na hora e volta como estava): " if r["estado"] == "descartando" else "cancelado: ") + r["tipo"])
        else:
            sys.exit(__doc__)
    except ValueError as e:
        sys.exit(f"PARADO: {e}")
