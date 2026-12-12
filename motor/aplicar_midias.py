"""Leva pro edicao.json as várias mídias e a animação que ela escolheu em cada lugar da aba Mídias (Amanda, 2026-11-17).

midias.json -> lugares[i]:
  "escolhas": [j1, j2, j3]  até 3 mídias no mesmo momento (só quando há mais de uma; "escolha" = a 1ª, como sempre)
  "animacao": "pilha" | "polaroides" | "grade" | "mural" | "faixas" | "orbita"   (motor/animacoes.py)

No trecho do edicao.json que usa o lugar (o plano é o mesmo em todo estilo, config.plano_unico, 2026-12-04):
  - o jeito de mostrar escolhido ("estilo_escolhido"): o layout do trecho passa a ser ele, com a mídia no lugar do layout
    novo ("B1" = só ela falando; a mídia fica guardada em "_midias_antes", como no Ajuste fino);
  - as mídias a mais vão primeiro pros lugares livres do layout (ex.: Topo tem 3 prints) e, sem lugar livre, como
    "<placeholder>#2", "<placeholder>#3" (o montar_layouts.py divide a caixa ou põe na fila);
  - "animacao": o id (grade, mural e órbita usam só as escolhidas, repetidas até encher: 2026-11-23; o antigo
    "animacao_midias" com as outras opções do lugar sai ao aplicar de novo) (grade, mural,
    órbita) — a cópia guardada ("guardada") ou baixada ("arquivo") vai pra composicao/assets/img/.
Cada opção escolhida precisa ter o "arquivo" (baixada antes, como sempre). O que faltar é listado e nada é gravado.

UNIR MOMENTOS (Amanda, 2026-11-18): na aba Mídias ela une dois ou mais momentos vizinhos. O 1º vira o momento unido:
  "uniao": [ids na ordem], "de"/"ate" = do começo do 1º ao fim do último ("de0"/"ate0"/"fala0" guardam os dele), e as
  opções de todos passam pra ele ("veio_de"); os outros ficam com "oculto_por" = o 1º. Aqui isso vira UM trecho (uma
  cópia do trecho do 1º, do começo ao fim). O que estava naquele tempo fica guardado em edicao.json -> "unioes"[id] e
  volta igual quando ela separa.

Uso: python motor/aplicar_midias.py projetos/<slug>          (aplica e grava)
     python motor/aplicar_midias.py projetos/<slug> --ver    (só mostra o que faria)
"""
import copy, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, BASES_FALANDO
import animacoes as ANI


def nome_do_envio(o):
    """img/<nome> da cópia que o vídeo usa da foto ou do vídeo que ela mandou (só o nome, sem fazer a cópia)."""
    nome, ext = os.path.splitext(os.path.basename(o.get("local") or ""))
    return "img/" + nome + (".jpg" if ext.lower() == ".heic" else ".mp4" if o.get("tipo") == "video" else ext)


def _do_envio_dela(o, assets):
    """img/<nome> da foto ou do vídeo que ELA mandou pelo "+" da aba Mídias (o servidor grava em "local", nunca em "arquivo":
    2026-12-09, as fotos de uma cliente nunca entravam no vídeo e o Claude punha o "arquivo" à mão). A cópia que o vídeo
    usa, no formato que a montagem abre: foto do iPhone (HEIC) vira JPG, vídeo que não é H.264 é convertido; o arquivo
    dela nunca muda. Vídeo com o pedaço escolhido no player ainda por fazer (midias_trecho.py): None, nunca o vídeo
    inteiro. Não deu pra converter: None (fica na lista do que falta, como antes)."""
    a = o.get("local") or ""
    if not a.startswith("insercoes/") or not assets:
        return None
    if o.get("inicio_dela") is not None and o.get("trecho_baixado") != o.get("inicio_dela"):
        return None
    src, rel = os.path.join(RAIZ, a), nome_do_envio(o)
    ext = os.path.splitext(a)[1]
    heic, video = ext.lower() == ".heic", o.get("tipo") == "video"
    dst = os.path.join(assets, rel)
    if os.path.exists(dst):
        return rel
    if not os.path.exists(src):
        return None
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if heic:
        for cmd in (["sips", "-s", "format", "jpeg", src, "--out", dst], ["ffmpeg", "-v", "error", "-y", "-i", src, "-frames:v", "1", dst]):
            try:
                subprocess.run(cmd, capture_output=True, timeout=120)
            except Exception:   # noqa: BLE001 — sem o programa: tenta o próximo
                continue
            if os.path.exists(dst):
                return rel
        return None
    if video:     # a imagem e o 1º som (o vídeo do iPhone pode ter um 2º som espacial que o ffmpeg não lê), em mp4 H.264
        import midias_trecho
        tmp = dst + ".parte.mp4"
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",
                            "-movflags", "+faststart", tmp], capture_output=True, text=True)
        if r.returncode or not os.path.exists(tmp) or midias_trecho._h264(tmp):
            if os.path.exists(tmp):
                os.remove(tmp)
            return None
        os.replace(tmp, dst)
        return rel
    shutil.copy(src, dst)
    return rel


def arq_img(o, assets=None):
    a = (o or {}).get("arquivo")
    if not a and (o or {}).get("local"):
        return _do_envio_dela(o, assets or (P.assets if "P" in globals() else None))
    if not a:
        return None
    if a.startswith("img/"):
        return a
    # gravado com o endereço da pasta dela (insercoes/<bruto>/x.png): a cópia usada no vídeo fica em img/ com o mesmo nome
    rel = "img/" + (os.path.basename(a) if a.startswith("insercoes/") else a)
    # a cópia que o vídeo usa: se ainda não está em composicao/assets/img, copiar da pasta dela (2026-11-17: a foto
    # escolhida estava em insercoes/ e o storyboard parou com "mídia não encontrada")
    # assets: a pasta de quem chama (o Ajuste fino também, 2026-12-09: a 2ª foto em diante da órbita não era copiada)
    assets = assets or (P.assets if "P" in globals() else None)
    if a.startswith("insercoes/") and assets:
        src, dst = os.path.join(RAIZ, a), os.path.join(assets, rel)
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(src, dst)
    return rel


def trecho_do_lugar(E, L, guardada=False):
    """o trecho do plano que usa o lugar: pela mídia ligada a ele (ou "_lugar"); a mídia guardada de um trecho que ficou
    só ela falando conta com guardada=True. Plano que veio dos cartões (2026-12-04: a mídia não guarda o lugar): o trecho
    com mídia sem lugar que mais cobre o tempo do lugar, como o cartão era achado."""
    def ms(t):
        return list((t.get("midias") or {}).items()) + (list((t.get("_midias_antes") or {}).items()) if guardada else [])
    for t in E.get("trechos", []):
        for ph, v in ms(t):
            if "#" in ph:
                continue
            if v == L["id"] or (isinstance(v, dict) and v.get("lugar") == L["id"]):
                return t, ph
    for t in E.get("trechos", []):
        if t.get("_lugar") == L["id"]:
            ph = next(iter(t.get("midias") or {}), None)
            return t, ph
    if L.get("de") is None or L.get("ate") is None:
        return None, None
    sem = [t for t in E.get("trechos", []) if ms(t) and all(isinstance(v, dict) and not v.get("lugar") for _, v in ms(t))]
    t = max(sem, key=lambda t: min(L["ate"], t["ate"]) - max(L["de"], t["de"]), default=None)
    if not t or min(L["ate"], t["ate"]) - max(L["de"], t["de"]) <= 0:
        return None, None
    return t, next((k for k, _ in ms(t) if "#" not in k), None)


def _trecho_falando(E, L):
    """o trecho dela falando, sem mídia, no tempo do momento L (um "só você falando" que ganhou mídia). A mídia cobre o
    momento INTEIRO que ela viu na aba Mídias (Amanda, 2026-12-08: "eu fiz um ajuste lá na aba de mídias, considerando
    que aquele trecho que eu tava mexendo e incluindo vídeo era o trecho que tava aparecendo lá"): os pedaços dela
    falando dentro do momento (divididos antes no storyboard, pelo zoom ou pela frase de impacto) viram um só, do
    tamanho do momento; a divisão do storyboard que ficou dentro dele sai pelo "desfazer" de sempre. Se dentro do
    momento já tem um pedaço com mídia, só o pedaço do meio ganha a mídia (como antes): nada dela é coberto."""
    a0, b0 = L["de"], L["ate"]
    dentro = lambda: [t for t in E.get("trechos", []) if min(b0, t["ate"]) - max(a0, t["de"]) > 0.05]
    ds = dentro()
    if ds and all(t.get("layout") in BASES_FALANDO and not t.get("midias") for t in ds):
        import divisoes as _DV
        for x in list(E.get("divisoes") or []):
            if "borda" not in x and a0 + 0.05 < float(x["t"]) < b0 - 0.05:
                _DV.desfazer(E, float(x["t"]))
        ds = dentro()
        p, u = ds[0], ds[-1]
        a, b = max(p["de"], a0), min(u["ate"], b0)
        novos = ([dict(p, ate=round(a, 3))] if a - p["de"] > 0.05 else []) + [dict(p, de=round(a, 3), ate=round(b, 3))] + \
                ([dict(u, de=round(b, 3))] if u["ate"] - b > 0.05 else [])
        i0, i1 = E["trechos"].index(p), E["trechos"].index(u)
        E["trechos"][i0:i1 + 1] = novos
        return next(x for x in E["trechos"] if abs(x["de"] - round(a, 3)) < 0.002 and abs(x["ate"] - round(b, 3)) < 0.002)
    m = (a0 + b0) / 2
    t = next((t for t in E.get("trechos", []) if t["de"] - 0.01 <= m < t["ate"] + 0.01
              and t.get("layout") in BASES_FALANDO and not t.get("midias")), None)
    if not t:
        return None
    a, b = max(t["de"], a0), min(t["ate"], b0)
    pedacos = [(x, y) for x, y in ((t["de"], a), (a, b), (b, t["ate"])) if y - x > 0.05]
    i = E["trechos"].index(t)
    E["trechos"][i:i + 1] = [dict(t, de=round(x, 3), ate=round(y, 3)) for x, y in pedacos]
    return next(x for x in E["trechos"] if abs(x["de"] - round(a, 3)) < 0.002 and abs(x["ate"] - round(b, 3)) < 0.002)

def jeito_aplicado(E, L):
    """o jeito que ela escolheu no lugar L já está no plano? Uma conta só, a da aba Storyboard e a de aplicar: vale o trecho
    do meio do momento ou qualquer trecho dentro dele com esse jeito (ela pode encurtar a imagem no Ajuste fino e o meio
    cair num pedaço só falando, 2026-11-24); momento cuja fala saiu do vídeo (sobrou só uma lasca, menos de 0,25 s, a mesma
    medida do cortar_video.juntar_lascas: 2026-12-07, no C0290 de teste sobraram 0,17 s de um momento tirado e o storyboard
    parava) não conta. Assim o que já passou pelo storyboard nunca é mexido de novo (2026-12-04)."""
    c = L.get("estilo_escolhido")
    if not c or L.get("de") is None or L.get("oculto_por") or L["ate"] - L["de"] < 0.25:
        return True
    m = (L["de"] + L["ate"]) / 2
    t = next((t for t in E.get("trechos", []) if t["de"] - 0.01 <= m < t["ate"] + 0.01), {"layout": "B1"})
    return t.get("layout") == c or any(t.get("layout") == c for t in E.get("trechos", [])
                                       if min(t["ate"], L["ate"]) - max(t["de"], L["de"]) > 0.1)


def cobrir_momento(E, L, t):
    """a escolha dela na aba Mídias vale pro MOMENTO INTEIRO que a aba mostrou (Amanda, 2026-12-08, no 0:04–0:07 do C0290:
    "eu fiz um ajuste lá na aba de mídias, considerando que aquele trecho que eu tava mexendo [...] era o trecho que tava
    aparecendo lá"): os pedaços dela falando (sem imagem) dentro do tempo do momento entram no pedaço da imagem, e a
    divisão do storyboard ali dentro sai pelo desfazer de sempre (a legenda partida volta inteira). Pedaço com outra
    imagem nunca é coberto. Só quando o jeito com imagem é aplicado agora (o que já está no vídeo não muda)."""
    import divisoes as _DV
    a, b = L.get("de"), L.get("ate")
    if a is None or b is None or not t.get("midias"):
        return False
    tr = E.get("trechos") or []
    dentro = [p for p in tr if p is not t and p["de"] >= a - 0.05 and p["ate"] <= b + 0.05 and min(p["ate"], b) - max(p["de"], a) > 0.07
              and not p.get("midias") and p.get("layout") in BASES_FALANDO]
    juntos = sorted(dentro + [t], key=lambda p: p["de"])
    if not dentro or any(not (x["ate"] >= y["de"] - 0.02) for x, y in zip(juntos, juntos[1:])):
        return False                       # só pedaços colados, sem outra imagem no meio
    pontos = [float(p.get("divisao")) for p in juntos if p.get("divisao") is not None]
    t["de"], t["ate"] = round(juntos[0]["de"], 3), round(juntos[-1]["ate"], 3)
    t.pop("divisao", None)
    E["trechos"] = [p for p in tr if p not in dentro]
    for d in [d for d in E.get("divisoes") or [] if "borda" not in d and a + 0.05 < float(d["t"]) < b - 0.05] + [{"t": x} for x in pontos]:
        _DV.desfazer(E, float(d["t"]))     # a legenda que a divisão partiu volta inteira; o zoom da divisão sai
    return True


def aplicar_jeitos(E, D, LAY):
    """o jeito de mostrar que ela escolheu na aba Mídias (estilo_escolhido) vai pro trecho do lugar, em todo estilo
    (2026-12-04, o mesmo plano; antes só nos estilos de cartões, nos outros o Claude aplicava à mão): o layout do trecho
    passa a ser o escolhido e as mídias vão pros lugares do layout novo, na ordem (como o "Jeito de mostrar" do Ajuste
    fino); "B1" (só você falando) guarda as mídias em "_midias_antes", que voltam quando ela escolhe outro jeito. O que
    já está igual não muda (o que o Claude ajustou à mão num trecho fica)."""
    feitos = []
    for L in D.get("lugares", []):
        j = L.get("estilo_escolhido")
        if not j or j not in LAY or L.get("so_midia") or jeito_aplicado(E, L):
            continue
        t, _ = trecho_do_lugar(E, L, guardada=True)
        ops, k = L.get("opcoes") or [], L.get("escolha")
        nova = arq_img(ops[k]) if k is not None and 0 <= k < len(ops) else None
        if not t and nova and j not in BASES_FALANDO:
            t = _trecho_falando(E, L)
        if not t or t.get("layout") == j:
            continue
        antigas = list((t.get("midias") or t.get("_midias_antes") or {}).items())
        if not antigas and nova:      # o momento só ela falando que ganhou mídia leva a escolhida (2026-12-08: o Topo mesclado
            antigas = [("", {"arquivo": nova, "lugar": L["id"]})]       # de 0:07 do C0290 saía sem o vídeo)
        cam = next((c for c in LAY[j].get("camadas", []) if c.get("tipo") == "midia"), {})
        cx = (LAY[j].get("fila") or {}).get("zona_base") or cam.get("caixa") or [0, 0, 100, 100]
        livre = bool(cam) and not cam.get("moldura_pct") and (cx[2] - cx[0]) < 95 and not LAY[j].get("painel")
        if not livre or LAY[j].get("cartao"):        # jeito sem lugar livre (e o Cartão, que tem o lugar dele pelo rosto): o lugar arrastado não vale mais
            antigas = [(k, {a: b for a, b in v.items() if a != "caixa"} if isinstance(v, dict) else v) for k, v in antigas]
        phs = LAY[j].get("placeholders") or ((LAY[j].get("fila") or {}).get("placeholders")) or \
            [c["placeholder"] for c in LAY[j].get("camadas", []) if c.get("tipo") == "midia"]
        t["layout"] = j
        if j in BASES_FALANDO or not phs:
            if antigas:
                t["_midias_antes"] = dict(antigas)
            t.pop("midias", None)
        else:
            principais = [v for k, v in antigas if "#" not in k]
            extras = [v for k, v in antigas if "#" in k]
            t["midias"] = {ph: v for ph, v in zip(phs, principais)}
            ph0 = phs[0]
            for n, v in enumerate(extras + principais[len(phs):], start=2):
                t["midias"][f"{ph0}#{n}"] = v
            t.pop("_midias_antes", None)
        if j in ANI.JEITOS_SEM_ANIMACAO:
            t.pop("animacao", None), t.pop("animacao_midias", None)
        feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: jeito {LAY[j].get('nome_simples') or j}")
        if j not in BASES_FALANDO and cobrir_momento(E, L, t):
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: a imagem cobre o momento inteiro")
    return feitos


def _inteira_vale(L):
    """a caixa "Mostrar inteira" só vale com mídia que não é em pé (a mesma conta do midias.html → mostraInteira)."""
    o = (L.get("opcoes") or [None] * (1 + (L.get("escolha") or 0)))[L["escolha"]] if L.get("escolha") is not None else None
    return (o.get("vertical") is not True and o.get("tipo") != "pagina") if o else bool(L.get("pode_inteira"))


VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm")


def _som_vale(L):
    """"Com o som do vídeo" ligado e a escolhida é um vídeo (buscado ou dela)."""
    if not L.get("som_video") or L.get("escolha") is None:
        return False
    ops = L.get("opcoes") or []
    o = ops[L["escolha"]] if 0 <= L["escolha"] < len(ops) else None
    return bool(o) and (o.get("tipo") in ("video", "youtube") or str(o.get("local") or o.get("arquivo") or "").lower().endswith(VIDEO_EXT))


def _sobrepoe(x, a, b):
    return min(x["ate"], b) - max(x["de"], a) > 0.01


LASCA_S = 0.25     # momento que virou lasca no corte não conta (regras/storyboard.md, "Sempre o vídeo de agora")


def unioes_lasca(D):
    """ids das uniões que viraram lasca (menos de LASCA_S): uma mídia ou um corte do Ajuste fino ocupou o tempo delas
    (2026-12-11, IMG_1252: dois "Só você falando" unidos ficaram com 0 s debaixo do vídeo novo de 0:48, e o editor
    tentava refazer a união e devolver o que havia ali antes, por cima do vídeo dela). Saem sem mexer no vídeo."""
    out = set()
    for lid, (a, b, _m) in unioes_desejadas(D, com_lascas=True).items():
        if b - a < LASCA_S:
            out.add(lid)
    return out


def unioes_desejadas(D, com_lascas=False):
    """{id do 1º: (de, ate, [ids])} das uniões marcadas na aba Mídias (narrado não une); a que virou lasca não conta."""
    out = {}
    por = {L.get("id"): L for L in D.get("lugares", [])}
    for L in D.get("lugares", []):
        u = L.get("uniao")
        if u and len(u) > 1 and not L.get("oculto_por") and L.get("de") is not None:
            # sempre do começo do 1º ao fim do último, pelo tempo de cada um (nunca confiar só no de/ate gravado)
            ms = [por[i] for i in u[1:] if i in por and por[i].get("de") is not None]
            de = min([L.get("de0", L["de"])] + [m["de"] for m in ms])
            ate = max([L.get("ate0", L["ate"])] + [m["ate"] for m in ms])
            # nunca por cima de um momento de fora (2026-12-09: a ponta de 0,2 s do F2 levou a união até 0:04,0 e a Zendaya,
            # que começa em 0:03,8, perdeu o começo e o "E" da fala dela)
            fora = [x for x in D.get("lugares", []) if x.get("id") not in u and x.get("de") is not None and x.get("ate") is not None
                    and not x.get("oculto_por") and not x.get("so_midia") and x["ate"] - x["de"] >= 0.07]
            ate = min([ate] + [x["de"] for x in fora if de + 0.05 < x["de"] < ate])
            de = max([de] + [x["ate"] for x in fora if de < x["ate"] < ate - 0.05])
            if com_lascas or ate - de >= LASCA_S:
                out[L["id"]] = (round(de, 3), round(ate, 3), list(u))
    return out


def aplicar_unioes(P, E, D):
    """leva as uniões da aba Mídias pro edicao.json (e desfaz as que ela separou). Devolve as linhas do que fez."""
    feitos = []
    chave = "trechos"
    lista = lambda: [x for x in E.get(chave) or [] if isinstance(x, dict) and x.get("de") is not None]
    quer = unioes_desejadas(D)
    reg = E.setdefault("unioes", {})
    tempo = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
    for lid in unioes_lasca(D) & set(reg):      # a união que virou lasca: o registro sai, o vídeo de agora fica como está
        del reg[lid]
        feitos.append("uma união que ficou sem tempo saiu (o vídeo fica como está)")
    # 1) separar: união guardada que ela desfez (ou mudou) volta ao que era
    for lid in list(reg):
        r = reg[lid]
        if lid in quer and quer[lid] == (r["de"], r["ate"], r["membros"]):
            continue
        a0, b0 = min(x["de"] for x in r["antes"]), max(x["ate"] for x in r["antes"])
        E[chave] = [x for x in E.get(chave) or [] if not (isinstance(x, dict) and x.get("de") is not None and _sobrepoe(x, a0, b0))] \
            + copy.deepcopy(r["antes"])
        E[chave].sort(key=lambda x: x.get("de", 0) if isinstance(x, dict) else 0)
        del reg[lid]
        feitos.append(f"{tempo(a0)}: momentos separados de novo")
    # 2) unir
    for lid, (a, b, membros) in quer.items():
        if lid in reg:
            continue
        L = next(x for x in D["lugares"] if x["id"] == lid)
        a1, b1 = L.get("de0", a), L.get("ate0", b)
        afet = [x for x in lista() if _sobrepoe(x, a, b)]
        if not afet:
            feitos.append(f"{tempo(a)}: não achei o que unir neste tempo")
            continue
        base, _ = trecho_do_lugar(E, L)
        if base is None:      # o do 1º momento: o que mais cobre o tempo original dele
            base = max(afet, key=lambda x: min(x["ate"], b1) - max(x["de"], a1))
        novo = dict(copy.deepcopy(base), de=a, ate=b)
        reg[lid] = {"de": a, "ate": b, "membros": membros, "antes": copy.deepcopy(afet)}
        resto = []
        for x in E.get(chave) or []:
            if not (isinstance(x, dict) and x.get("de") is not None and _sobrepoe(x, a, b)):
                resto.append(x)
            elif x["de"] < a - 0.01:          # começa antes: fica até o começo da união
                resto.append(dict(x, ate=a))
            elif x["ate"] > b + 0.01:         # termina depois: começa no fim da união
                resto.append(dict(x, de=b))
        resto.append(novo)
        resto.sort(key=lambda x: x.get("de", 0) if isinstance(x, dict) else 0)
        E[chave] = resto
        # a mídia escolhida no momento unido (pode ter vindo de outro momento): já com o arquivo, vai pro lugar
        o = (L.get("opcoes") or [None])[L["escolha"]] if L.get("escolha") is not None and L["escolha"] < len(L.get("opcoes") or []) else None
        arq = arq_img(o) if o else None
        if arq:
            ph = next((k for k, v in (novo.get("midias") or {}).items() if "#" not in k and (v == lid or (isinstance(v, dict) and v.get("lugar") == lid))), None) \
                or next((k for k in (novo.get("midias") or {}) if "#" not in k), None)
            if ph:
                v = novo["midias"][ph]
                novo["midias"][ph] = dict(v if isinstance(v, dict) else {}, arquivo=arq, lugar=lid)
        feitos.append(f"{tempo(a)}: {len(membros)} momentos unidos num só ({tempo(a)} – {tempo(b)})")
    # 3) a divisão do storyboard dentro de uma união da aba Mídias se desfaz (Amanda, 2026-12-09: "Sim, desfaz"), o espelho
    # do Unir do storyboard que vira um momento só aqui: um quadro só no storyboard também
    import divisoes as _DV
    for a, b, _m in quer.values():
        for d in [d for d in E.get("divisoes") or [] if a + 0.05 < float(d["t"]) < b - 0.05]:
            if any(abs(float(x["t"]) - float(d["t"])) < 0.02 for x in E.get("divisoes") or []):
                _DV.desfazer(E, float(d["t"]))
                feitos.append(f"{tempo(a)}: a divisão do storyboard em {tempo(float(d['t']))} saiu (dentro da união)")
    if not reg:
        E.pop("unioes", None)
    return feitos


def unioes_pendentes(P, E, D):
    lasca = unioes_lasca(D)
    reg = {k: v for k, v in (E.get("unioes") or {}).items() if k not in lasca}
    quer = unioes_desejadas(D)
    out = [f"{int(a // 60)}:{int(a % 60):02d}: unir {len(m)} momentos" for lid, (a, b, m) in quer.items()
           if lid not in reg or (reg[lid]["de"], reg[lid]["ate"], reg[lid]["membros"]) != (a, b, m)]
    out += [f"{int(r['de'] // 60)}:{int(r['de'] % 60):02d}: separar os momentos" for lid, r in reg.items() if lid not in quer]
    return out


def aplicar_varias(E, D, LAY, so=None, assets=None):
    """as várias mídias e a animação que ela escolheu em cada momento vão pro trecho dele, no jeito que o trecho tem
    (jeito de uma mídia só: uma, sem animação). O mesmo caminho na aba Mídias e na troca de jeito do Ajuste fino
    (2026-12-09: a Órbita de 0:16 do C0290 ficou com 1 das 4 fotos depois do "Jeito de mostrar"). so = só esses momentos.
    Devolve (faltas, feitos)."""
    faltas, feitos = [], []
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None or (so is not None and L.get("id") not in so):
            continue
        es = L.get("escolhas") or ([L["escolha"]] if L.get("escolha") is not None else [])
        anim = L.get("animacao")
        # jeito de UMA mídia só (Tela dividida, Topo mesclado, tela inteira…): nunca mais de uma no vídeo, nem animação, mesmo
        # que o midias.json guarde mais (2026-11-23: um momento unido em Tela dividida ia com dois vídeos empilhados)
        so_uma = (L.get("estilo_escolhido") or L.get("codigo")) in ANI.JEITOS_SEM_ANIMACAO
        if so_uma:
            es, anim = es[:1], None
        if len(es) < 2:
            # ficou uma (ela desmarcou a 2ª, ou o jeito leva uma só): a mídia a mais que já estava no vídeo sai também. Antes
            # só saía com duas escolhidas, e a desmarcada continuava no vídeo (2026-11-23: "essa seleção ainda está bugada")
            t0, ph0 = trecho_do_lugar(E, L)
            mids0 = (t0 or {}).get("midias") or {}
            extras = [k for k, v in mids0.items() if k != ph0 and isinstance(v, dict) and v.get("lugar") in (L["id"], None) and v.get("_extra")]
            for k in extras:
                del mids0[k]
            # trocou a escolhida por outra opção do mesmo momento (2026-12-08: o Foam Runner de 0:07 do C0290 virou o
            # showroom e o vídeo continuava com o de antes): a nova entra no lugar; o arquivo ajustado à mão da mesma
            # opção (recorte, foco) fica, porque só sai o que é de OUTRA opção deste momento
            if es and t0 and ph0 and t0.get("layout") not in BASES_FALANDO:
                ops0, v0 = L.get("opcoes") or [], mids0.get(ph0)
                a0 = os.path.basename(v0 if isinstance(v0, str) else (v0 or {}).get("arquivo") or "")
                nova = arq_img(ops0[es[0]], assets) if 0 <= es[0] < len(ops0) else None
                outras = {os.path.basename((arq_img(o) or "") if o.get("arquivo") else nome_do_envio(o)) for j, o in enumerate(ops0) if j != es[0] and (o.get("arquivo") or o.get("local"))} - {""}
                if nova and a0 in outras:
                    mids0[ph0] = dict({x: y for x, y in (v0 if isinstance(v0, dict) else {}).items() if x not in ("inicio", "caixa")},
                                      arquivo=nova, lugar=L["id"])
                    feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: trocou a mídia")
            tirou_anim = bool(so_uma and t0 and t0.get("animacao"))
            if tirou_anim:
                t0.pop("animacao", None); t0.pop("animacao_midias", None)
            if extras or tirou_anim:
                feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("uma mídia só (o jeito de mostrar leva uma)" if so_uma else "tirei a mídia que você desmarcou"))
            if not anim:
                continue
        t, ph = trecho_do_lugar(E, L)
        tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
        if not t or not ph:
            faltas.append(f"{tempo}: não achei o trecho deste lugar no edicao.json")
            continue
        if t.get("layout") in BASES_FALANDO:          # ela escolheu "só você falando" aqui: as mídias ficam guardadas
            continue
        ops = L.get("opcoes") or []
        arqs = [arq_img(ops[j], assets) if 0 <= j < len(ops) else None for j in es]
        if any(a is None for a in arqs):
            faltas.append(f"{tempo}: baixar as escolhidas antes (falta o \"arquivo\" em {sum(a is None for a in arqs)} opção(ões))")
            continue
        # tira as extras de antes deste lugar e põe as de agora (as do plano que veio dos cartões não guardam o lugar)
        mids = t.setdefault("midias", {})
        for k in [k for k, v in mids.items() if k != ph and isinstance(v, dict) and v.get("lugar") in (L["id"], None) and v.get("_extra")]:
            del mids[k]
        if len(es) > 1:
            base = mids.get(ph) if isinstance(mids.get(ph), dict) else {"arquivo": mids.get(ph)} if mids.get(ph) else {}
            mids[ph] = dict(base, arquivo=arqs[0], lugar=L["id"])
            livres = [c["placeholder"] for c in (LAY.get(t["layout"], {}).get("camadas") or [])
                      if c.get("tipo") == "midia" and c.get("placeholder") not in mids]
            for n, a in enumerate(arqs[1:], start=2):
                k = livres.pop(0) if livres else f"{ph}#{n}"
                mids[k] = {"arquivo": a, "lugar": L["id"], "_extra": True}
        if anim and anim in ANI.POR_ID:
            t["animacao"] = anim
            t.pop("animacao_midias", None)      # só as escolhidas dela, repetidas até encher (2026-11-23)
        elif not anim:
            t.pop("animacao", None)
            t.pop("animacao_midias", None)
        feitos.append(f"{tempo}: {len(es)} mídia(s)" + (f" · animação {ANI.POR_ID[anim]['nome']}" if anim in ANI.POR_ID else ""))
    return faltas, feitos


def aplicar(P, gravar=True):
    E = P.edicao()
    D = json.load(open(P.path("midias.json"), encoding="utf-8"))
    LAY = __import__("config").jeitos_por_codigo(P.S)
    img_dir = os.path.join(P.assets, "img")
    faltas, feitos = [], (aplicar_unioes(P, E, D) + aplicar_jeitos(E, D, LAY) if P.S.get("modo") != "narrado" else [])
    _f, _d = aplicar_varias(E, D, LAY, assets=P.assets)
    faltas += _f; feitos += _d
    # "Mostrar inteira, sem cortar" na tela verde (2026-11-18): a mídia do trecho vai inteira, no espaço livre longe dela
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None or "inteira" not in L:
            continue
        t, ph = trecho_do_lugar(E, L)
        if not t or not ph or t.get("layout") != "L20" or not t.get("midias", {}).get(ph):
            continue
        m = t["midias"][ph] if isinstance(t["midias"][ph], dict) else {"arquivo": t["midias"][ph]}
        antes = m.get("ajuste")
        if L.get("inteira") and _inteira_vale(L):
            m["ajuste"] = "conter"
        else:
            m.pop("ajuste", None)
        t["midias"][ph] = m
        if m.get("ajuste") != antes:
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("mostrar inteira" if m.get("ajuste") else "enche a tela"))
    # "Com o som do vídeo" (2026-11-18): a mídia do trecho leva "som": true
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        t, ph = trecho_do_lugar(E, L)
        if not t or not ph or not (t.get("midias") or {}).get(ph):
            continue
        m = t["midias"][ph] if isinstance(t["midias"][ph], dict) else {"arquivo": t["midias"][ph]}
        antes, quer = bool(m.get("som")), _som_vale(L)
        if quer:
            m["som"] = True
            o = (L.get("opcoes") or [])[L["escolha"]]
            if o.get("inicio") is not None and m.get("inicio") is None:
                m["inicio"] = o["inicio"]
        else:
            m.pop("som", None)
        t["midias"][ph] = m
        if quer != antes:
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("com o som do vídeo" if quer else "vídeo mudo"))
    # lugar que perdeu a animação: tira do trecho
    for L in D.get("lugares", []):
        if L.get("animacao") or L.get("oculto_por"):
            continue
        t, _ = trecho_do_lugar(E, L)
        if t and t.get("animacao"):
            t.pop("animacao", None)
            t.pop("animacao_midias", None)
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: sem animação")
    if faltas:
        return False, faltas
    if gravar and feitos:
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True, feitos


def pendentes(P):
    """o que ela escolheu (várias mídias, animação) e ainda não está no edicao.json — o storyboard.py recusa com isso."""
    if not os.path.exists(P.path("midias.json")):
        return []
    E = P.edicao()
    out = [] if P.S.get("modo") == "narrado" else unioes_pendentes(P, E, json.load(open(P.path("midias.json"), encoding="utf-8")))
    for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        es = L.get("escolhas") or []
        anim = L.get("animacao")
        if (L.get("estilo_escolhido") or L.get("codigo")) in ANI.JEITOS_SEM_ANIMACAO:    # uma mídia só (2026-11-23)
            es, anim = es[:1], None
        if len(es) < 2:     # ficou uma: a mídia a mais que está no vídeo tem que sair (2026-11-23)
            t0, ph0 = trecho_do_lugar(E, L)
            if any(k != ph0 and isinstance(v, dict) and v.get("lugar") in (L["id"], None) and v.get("_extra") for k, v in ((t0 or {}).get("midias") or {}).items()):
                out.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: tirar a mídia a mais")
        if len(es) < 2 and not anim:
            continue
        t, _ = trecho_do_lugar(E, L)
        tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
        if not t:
            out.append(f"{tempo}: trecho do lugar não achado")
            continue
        noss = {(v if isinstance(v, str) else (v or {}).get("arquivo")) for v in (t.get("midias") or {}).values()}
        ops = L.get("opcoes") or []
        quer = [arq_img(ops[j]) if 0 <= j < len(ops) else None for j in es]
        if len(es) > 1 and not all(a and a in noss for a in quer):
            out.append(f"{tempo}: pôr as {len(es)} mídias escolhidas no trecho")
        if (anim or None) != (t.get("animacao") or None):
            out.append(f"{tempo}: animação \"{ANI.POR_ID.get(anim, {}).get('nome', anim)}\" no trecho")
    return out


if __name__ == "__main__":
    P = Projeto(sys.argv[1])
    ok, linhas = aplicar(P, gravar="--ver" not in sys.argv)
    print(("aplicado:" if ok else "FALTA (nada gravado):") + ("\n  " + "\n  ".join(linhas) if linhas else " nada a fazer"))
    sys.exit(0 if ok else 1)
