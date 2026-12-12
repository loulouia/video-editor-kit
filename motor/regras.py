"""Regras do editor em funções puras: o motor usa estas funções e o motor/testar.py confere cada uma (Amanda, 2026-11-12:
"esses erros nunca mais podem voltar"). Mudou uma regra? Muda aqui, e o teste correspondente em testar.py junto.

- pausas_pelo_som: respiro/pausa escondido dentro de uma "palavra" da transcrição (respiros.py)
- foto_inteira: foto com formato muito diferente da caixa entra inteira (montar_layouts.py)
- fracao_rosto_coberta: quanto do rosto uma caixa tapa (montar_layouts.py)
- lugar_legenda: onde a legenda fica sem cobrir rosto/imagem e dentro da área segura (gerar_layouts.py)
"""
import re
import numpy as np

# PALAVRAS DE LIGAÇÃO, UMA LISTA SÓ (2026-12-05, pente fino): uma legenda, uma linha da legenda, um bloco dividido e um
# texto que quebra nunca terminam nelas, em todo estilo e em todo caminho (o corte da fala em blocos, a divisão do bloco
# longo, o encaixe das linhas da legenda, o texto medido pro CapCut e a prévia do celular).
LIGACAO = frozenset({"o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
                     "pra", "pro", "para", "e", "&", "que", "com", "por", "se", "eu", "você", "voce", "ao", "à", "num",
                     "numa", "pelo", "pela", "é", "the", "to", "of", "and", "in"})
# a legenda palavra por palavra (linhas curtas, Elegante): também os pronomes e as ligações que soltas pesam numa linha
LIGACAO_PP = LIGACAO | {"aos", "às", "pelos", "pelas", "mas", "ou", "nem", "nesse", "nessa", "neste", "nesta", "seu", "sua",
                        "meu", "minha", "te", "me", "lhe"}

FORMATO_MAX = 1.3        # proporção da foto × da caixa acima disso: entra inteira, nunca cortada
COBRE_ROSTO_MAX = 0.12   # caixa que tapa mais que isso do retângulo do rosto = cobre o rosto


def lugar_cartao(ftop, chin, cab_h, card_h, posicao, card_min, seguro_topo, seguro_base, gap, desliza=None, acima=False):
    """o lugar do "Cartão do estilo" (o mesmo em todo estilo, 2026-12-03: "pega o que já funciona e aplica para os
    outros"): a legenda logo embaixo do queixo (ou na posição do estilo, se for mais baixa) e o cartão embaixo dela;
    sem espaço embaixo, os dois acima do rosto. O estilo cujo lugar das inserções é o alto da tela (cards.lugar =
    "acima"; o Shelby Sapp, PLAYBOOK dele) põe os dois acima do rosto sempre que cabem ali, encostados na folga do rosto,
    e só sem espaço vai embaixo. Frações da altura da tela. Devolve (topo da legenda, topo do cartão, altura do cartão,
    cabe), cabe = False quando nem a altura mínima cabe até a margem de baixo."""
    height = cab_h + gap + card_h
    if desliza is not None:          # Topo/Embaixo maior: o topo que a montagem calculou
        region = round(min(desliza, seguro_base - height), 4)
    elif acima and ftop - gap - height >= seguro_topo:
        region = round(ftop - gap - height, 4)
    else:
        top = max(posicao, chin + gap)
        if top + height > seguro_base and ftop - gap - height >= seguro_topo:
            region = round(ftop - gap - height, 4)
        else:
            region = round(max(chin + gap, min(top, seguro_base - height)), 4)
    ct = region + cab_h + gap
    ch, cabe = card_h, True
    if ct + ch > seguro_base:
        ch = max(card_min, seguro_base - ct)
        cabe = ct + ch <= seguro_base
    return region, ct, ch, cabe


def tirar_inventadas(segs, duracao, fim_folga=0.15, repetidas=6):
    """trechos que a transcrição inventa (2026-12-03, conserto: a retranscrição do vídeo cortado do IMG_1252 terminava
    com dezenas de "ae, ae, ae" depois do fim do vídeo): sai o trecho que começa no fim do arquivo (a menos de fim_folga
    do fim, onde não cabe fala) e o que entra em laço (a mesma palavra `repetidas` vezes, ou o mesmo pedaço de 2 a 4
    palavras 4 vezes, seguidos). Devolve (segs, tirados)."""
    def em_laco(ws):     # a mesma palavra `repetidas` vezes, ou o mesmo pedaço de 2 a 4 palavras 4 vezes, seguidos
        for n in range(1, 5):
            precisa = repetidas if n == 1 else 4
            for i in range(0, max(0, len(ws) - n * precisa + 1)):
                if all(ws[i + k * n:i + (k + 1) * n] == ws[i:i + n] for k in range(1, precisa)) and any(ws[i:i + n]):
                    return True
        return False
    fica, tirados = [], 0
    for sg in segs:
        ws = [str(w.get("word", "")).strip().lower().strip(",.!?;:") for w in sg.get("words") or []]
        if (duracao and sg.get("start", 0) >= duracao - fim_folga) or em_laco(ws):
            tirados += len(ws)
            continue
        fica.append(sg)
    return fica, tirados


def sem_repetida_fantasma(words, original, curta=0.25, encosta=0.05):
    """a palavra que a retranscrição do vídeo cortado escreve duas vezes seguidas (conserto, 2026-12-11, IMG_1242: a
    legenda dizia "com personalidade personalidade"; a primeira cópia durava 0,18 s e a transcrição do vídeo inteiro
    tinha a palavra uma vez só): sai a cópia curta demais pra ter sido falada (< curta), colada na outra, quando a
    transcrição do vídeo inteiro (original) não tem essa palavra repetida seguida. A que fica cobre o tempo das duas.
    Repetição falada de verdade fica (está também no original). Devolve (words, tiradas)."""
    def nm(w):
        return str(w.get("w", "")).strip().lower().strip(",.!?;:")
    no_original = {nm(a) for a, b in zip(original or [], (original or [])[1:]) if nm(a) and nm(a) == nm(b)}
    out, tiradas = [], 0
    for w in words:
        a = out[-1] if out else None
        if a is not None and nm(w) and nm(w) == nm(a) and nm(w) not in no_original and \
                w["s"] - a["e"] <= encosta and min(a["e"] - a["s"], w["e"] - w["s"]) < curta:
            out[-1] = dict(a if a["e"] - a["s"] >= w["e"] - w["s"] else w, s=min(a["s"], w["s"]), e=max(a["e"], w["e"]))
            tiradas += 1
            continue
        out.append(w)
    return out, tiradas


def e_palavra(t):
    """o que a transcrição diz conta como palavra: tem ao menos uma letra ou um número. Só sai o lixo ("!!", "...", "-").
    Palavra de uma letra ou um número só, com pontuação ("é,", "a.", "1,", "6"), fica (2026-12-09, levado da versão das
    clientes: antes saía e a contagem "1, 2, 3" sumia da legenda)."""
    return bool(re.search(r"[A-Za-zÀ-ÿ0-9]", str(t or "")))


def sem_numero_no_fim(segs, fins, antes=0.1, depois=0.01, curto=0.02):
    """o número que a transcrição inventa no fim de uma gravação ou de cada parte dela (um "1" com duração zero no
    último instante; 2026-12-09, levado da versão das clientes): sai a última palavra de um trecho quando é um número de
    um dígito, quase sem duração, colada num fim. fins = onde cada parte (ou a gravação inteira) termina. Devolve os
    trechos sem ele; o resto fica igual."""
    out = []
    for sg in segs:
        ws = list(sg.get("words") or [])
        if ws:
            w = ws[-1]
            t = str(w.get("word") or "").strip()
            if re.fullmatch(r"[0-9][,.;:!?]*", t) and w["end"] - w["start"] < curto and \
                    any(f - antes <= w["end"] <= f + depois for f in fins):
                sg = dict(sg, words=ws[:-1])
        out.append(sg)
    return out


def buracos_inventados(segs, words, duracao=0.0, minimo=2.0):
    """onde a transcrição se perdeu (conserto, 2026-12-09: no vídeo cortado do IMG_1265 saíram 25 s de "!!" e linhas
    vazias no lugar da fala, e a conferência dos respiros achou que 4 cortes comiam palavra): o trecho sem nenhuma
    letra vira uma janela (fim da palavra de antes, começo da de depois) pra transcrever de novo sozinha, sem o
    contexto que fez o laço. Janela menor que `minimo` s (um "!" entre duas palavras) fica. Devolve [(de, ate)]."""
    ts = sorted(words, key=lambda w: w["s"])
    janelas = []
    for sg in segs:
        if e_palavra(str(sg.get("text") or "") + " ".join(str(w.get("word", "")) for w in sg.get("words") or [])):
            continue
        a = max([w["e"] for w in ts if w["e"] <= sg.get("start", 0) + 0.05], default=0.0)
        b = min([w["s"] for w in ts if w["s"] >= sg.get("end", 0) - 0.05], default=duracao or sg.get("end", 0))
        if b - a >= minimo:
            janelas.append((round(a, 2), round(b, 2)))
    out = []
    for a, b in sorted(set(janelas)):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def pausas_pelo_som(db, W, limite, voz, perto=0.15):
    """trechos [(início, fim)] em segundos com o som (dB a cada 10 ms) abaixo de `voz` por mais que `limite`, encostados
    numa fronteira entre palavras (W = [{"s", "e"}]). Respiração fica bem abaixo da voz cheia; a transcrição costuma
    grudar o respiro na palavra vizinha, então não dá pra confiar só no espaço entre palavras."""
    sm = np.convolve(np.asarray(db, float), np.ones(3) / 3, mode="same")
    baixo = sm < voz
    fronteiras = sorted({w["e"] for w in W} | {w["s"] for w in W})
    out, x, N = [], 0, len(baixo)
    while x < N:
        if not baixo[x]:
            x += 1
            continue
        y = x
        while y < N and baixo[y]:
            y += 1
        ra, rb = x / 100, y / 100
        x = y
        if rb - ra < limite or ra < 0.05 or rb > W[-1]["e"] - 0.05:
            continue
        if any(ra - perto <= f <= rb + perto for f in fronteiras):
            out.append((ra, rb))
    return out


def sem_cortar_voz(cortes, db, voz, respiro=0.10, min_voz=0.06, min_corte=0.06):
    """o corte de pausa/respiro NUNCA leva voz (Amanda, 2026-11-24: o "É" antes de "a que tem a sua cara" sumiu do áudio):
    a transcrição pode não ver uma palavra curta (ou marcá-la com duração zero) e o espaço entre as palavras vizinhas
    parecia uma pausa; o corte levava a palavra junto. Aqui, dentro de cada corte [de, ate] (s), todo trecho com o som no
    nível da voz (db a cada 10 ms > voz) por pelo menos `min_voz` fica, com `respiro`/2 de folga de cada lado; sobra só o
    silêncio em volta (pedaços menores que `min_corte` não são cortados). Devolve a lista nova (cortes divididos ganham
    "voz_protegida")."""
    db = np.asarray(db, float)
    out = []
    for c in cortes:
        a, b = float(c["de"]), float(c["ate"])
        i0, i1 = max(0, int(round(a * 100))), min(len(db), int(round(b * 100)))
        alto = db[i0:i1] > voz
        runs, x = [], 0
        while x < len(alto):
            if not alto[x]:
                x += 1
                continue
            y = x
            while y < len(alto) and alto[y]:
                y += 1
            if (y - x) / 100 >= min_voz:
                runs.append(((i0 + x) / 100, (i0 + y) / 100))
            x = y
        if not runs:
            out.append(c)
            continue
        cur = a
        for va, vb in runs:
            if va - respiro / 2 - cur >= min_corte:
                out.append(dict(c, de=round(cur, 3), ate=round(va - respiro / 2, 3), voz_protegida=True))
            cur = vb + respiro / 2
        if b - cur >= min_corte:
            out.append(dict(c, de=round(cur, 3), ate=round(b, 3), voz_protegida=True))
    return out


def foto_inteira(mw, mh, bw, bh):
    ri, rb = mw / mh, bw / bh
    return max(ri / rb, rb / ri) > FORMATO_MAX


def fracao_rosto_coberta(caixa, rosto):
    """caixa e rosto em [x0, y0, x1, y1] (mesma unidade)."""
    ix = max(0, min(caixa[2], rosto[2]) - max(caixa[0], rosto[0]))
    iy = max(0, min(caixa[3], rosto[3]) - max(caixa[1], rosto[1]))
    return ix * iy / max(1e-9, (rosto[2] - rosto[0]) * (rosto[3] - rosto[1]))


def lugar_legenda(alvo, h, obst, y_min, y_max, folga):
    """topo da legenda (altura h): a posição livre mais perto de `alvo`, dentro de [y_min, y_max], sem encostar em
    nenhum obstáculo (obst = [(topo, base, é_rosto)], mesma unidade). Devolve (y, problema) — problema = None, "imagem"
    (só dava encostando numa imagem) ou "rosto" (nem isso)."""
    def livre(y, so_rosto=False):
        return all(y + h <= o0 - folga or y >= o1 + folga for o0, o1, r in obst if r or not so_rosto)
    cands = [alvo] + [o1 + folga for _, o1, _ in obst] + [o0 - folga - h for o0, _, _ in obst] + [y_max]
    boas = [y for y in cands if y_min <= y <= y_max and livre(y)]
    if boas:
        return min(boas, key=lambda y: abs(y - alvo)), None
    so_rosto = [y for y in cands if y_min <= y <= y_max and livre(y, True)]
    if so_rosto:
        return min(so_rosto, key=lambda y: abs(y - alvo)), "imagem"
    return min(max(alvo, y_min), y_max), "rosto"


def lugar_titulo(alvo, h, rosto, imagens, y_min, y_max, folga, tol=1e-6):
    """topo do título do começo (altura h), a regra só de todo estilo e de toda forma dele (Amanda, 2026-12-04: "Uma regra
    só"): o lugar do estilo (`alvo`); se ali ele tocaria o rosto ou uma imagem, embaixo do queixo; sem espaço, acima da
    cabeça; nem assim, o lugar livre mais perto (lugar_legenda). Nunca cobre o rosto nem as imagens.
    rosto = (topo, queixo) ou None; imagens = [(topo, base)]; tudo na mesma unidade (fração ou px); tol = arredondamento."""
    obst = ([(rosto[0], rosto[1], True)] if rosto else []) + [(y0, y1, False) for y0, y1 in imagens]
    livre = lambda y: y_min - tol <= y <= y_max + tol and all(
        y + h <= o0 - folga + tol or y >= o1 + folga - tol for o0, o1, _ in obst)
    if livre(alvo):
        return alvo
    if rosto and livre(max(alvo, rosto[1] + folga)):
        return max(alvo, rosto[1] + folga)
    if rosto and livre(rosto[0] - folga - h):
        return rosto[0] - folga - h
    return lugar_legenda(alvo, h, obst, y_min, y_max, folga)[0]


def encolher_acima(bx, by, bw, bh, lim_px, ancora="centro", k_min=0.4):
    """imagem que desceria abaixo de lim_px (o lugar da legenda) diminui por igual até terminar nele.
    ancora: "direita"/"esquerda" = celular entrando pela borda (a borda fica onde estava); "centro" = encolhe pelo meio.
    Devolve (bx, bw, bh) — igual à entrada se não precisa ou se teria que ficar menor que k_min."""
    if by + bh <= lim_px:
        return bx, bw, bh
    k = (lim_px - by) / bh
    if k < k_min:
        return bx, bw, bh
    nw, nh = int(round(bw * k / 2)) * 2, int(round(bh * k / 2)) * 2
    if ancora == "direita":
        bx = bx + bw - nw
    elif ancora == "centro":
        bx = round(bx + (bw - nw) / 2)
    return bx, nw, nh


def ao_mesmo_tempo(a0, a1, b0, b1, tol=0.05):
    """dois intervalos estão na tela juntos? Menos de tol s (1 quadro, tempos arredondados nas bordas) não conta."""
    return a0 < b1 - tol and a1 > b0 + tol


def fora_dos_tapados(a, b, tapados):
    """o tempo de uma legenda fora da palavra grande, do texto atrás e do título (Amanda, 2026-11-29: "uma aparecendo
    por cima da outra"): começa depois do que já está na tela e termina antes do próximo começar. Porta única do gerar.py."""
    for x, y in sorted(tapados):
        if x <= a < y:
            a = y
    return a, min([b] + [x for x, _ in tapados if x > a])


def palavras_no_tempo(inicios, a, b, folga=0.05):
    """quais palavras (posição na lista dos inícios) são faladas entre a e b: o bloco de legenda cortado mostra só
    essas (Amanda, 2026-11-29: "a legenda não está casando ... com o texto que está sendo falado"). A primeira pode
    começar até `folga` antes de a (o início da palavra é medido pela voz)."""
    return [n for n, s in enumerate(inicios) if a - folga <= s < b]


def encaixar_lateral(bx, by, bw, bh, sl, sr):
    """foto/print/vídeo à frente que passaria das laterais da mídia (sl..sr, em px) diminui por igual e fica dentro,
    centrada no meio da caixa original (que no padrão é o meio da tela). Cabe: só empurra pra dentro. -> (bx, by, bw, bh)"""
    if bx >= sl - 1 and bx + bw <= sr + 1:
        return bx, by, bw, bh
    k = min(1.0, (sr - sl) / bw)
    cx, cy = bx + bw / 2, by + bh / 2
    nw, nh = int(round(bw * k / 2)) * 2, int(round(bh * k / 2)) * 2
    nx = round(min(max(cx - nw / 2, sl), sr - nw))
    return nx, round(cy - nh / 2), nw, nh


def midia_minuscula(caixa, min_largura=0.30, min_altura=0.22):
    """uma imagem sozinha na tela (fração [x0, y0, x1, y1]) ficou pequena demais pra ler? (Amanda, 2026-11-12: o print alto
    da matéria, embaixo do rosto, encolheu pra 12% da tela). Pequena = estreita E baixa ao mesmo tempo. Logos juntos não
    entram (são menores de propósito)."""
    return (caixa[2] - caixa[0]) < min_largura and (caixa[3] - caixa[1]) < min_altura


PALAVRA_LONGA_S = 0.8      # palavra mais longa que isto: o tempo da transcrição engoliu uma pausa ou uma repetição


def palavras_comidas(W, novo, cortes, folga=0.15):
    """o corte de respiro que comeu uma palavra (2026-12-09: "numa" virou "na", "clica" sumiu, "neuroarquitetura" virou
    "arquitetura" — a conferência só avisava). W = as palavras do vídeo antes do corte (s, e, w); novo = os textos da
    transcrição do vídeo cortado; cortes = [{"de", "ate"}] no tempo de W. Uma palavra faltou ou mudou (não só a grafia:
    "8020"/"80 20" e "vazinho"/"vasinho" não contam) e um corte passa a até `folga` dela → esse corte é culpado.
    Devolve (culpados, faltam): os cortes que comeram palavra e o texto de cada diferença."""
    import difflib
    lim = lambda x: re.sub(r"\W", "", str(x).lower())
    velho = [lim(w["w"]) for w in W]
    novo = [lim(x) for x in novo]
    culpados, faltam = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, velho, novo, autojunk=False).get_opcodes():
        if op not in ("delete", "replace") or i2 <= i1:
            continue
        a_, b_ = "".join(velho[i1:i2]), "".join(novo[j1:j2])
        if op == "replace" and abs(len(a_) - len(b_)) <= 1 and difflib.SequenceMatcher(None, a_, b_).ratio() >= 0.8:
            continue                                   # só a grafia da transcrição mudou (as letras são as mesmas)
        faltam.append(" ".join(velho[i1:i2]))
        for k in range(i1, i2):
            for c in cortes:
                if c["de"] < W[k]["e"] + folga and c["ate"] > W[k]["s"] - folga and c not in culpados:
                    culpados.append(c)
    return culpados, faltam


def protegidos_no_video(manter, tl):
    """os trechos da gravação que nunca são cortados (projeto.json -> cortes_config.manter, [de, ate, motivo] no tempo da
    gravação: a fala devolvida a uma palavra, a pausa que ela quis manter) no tempo do vídeo cortado de agora (tl =
    timeline.json: os pedaços que ficaram, na ordem do vídeo, e a velocidade)."""
    sp, acc, out = (tl or {}).get("speed") or 1.0, 0.0, []
    for a, b in (tl or {}).get("keep") or []:
        for m in manter or []:
            x0, x1 = max(a, float(m[0])), min(b, float(m[1]))
            if x1 > x0:
                out.append((round(acc + (x0 - a) / sp, 3), round(acc + (x1 - a) / sp, 3)))
        acc += (b - a) / sp
    return out


def fora_dos_protegidos(cand, prot, folga=0.05):
    """corte de pausa nunca entra num trecho protegido (2026-12-09: a palavra que o Claude devolvia era cortada de novo
    na prévia, até 3 vezes no mesmo vídeo): o corte que encosta encolhe pro lado de fora, com a folga de meio respiro;
    o que sobra com menos de 0,06 s sai. cand = [{"de", "ate", ...}] no tempo do vídeo cortado."""
    out = []
    for c in cand:
        a, b = c["de"], c["ate"]
        for pa, pb in sorted(prot):
            if a < pb + folga and b > pa - folga:
                a, b = max(((a, min(b, pa - folga)), (max(a, pb + folga), b)), key=lambda x: x[1] - x[0])
        if b - a >= 0.06:
            out.append(dict(c, de=round(a, 3), ate=round(b, 3)) if (a, b) != (c["de"], c["ate"]) else c)
    return out


def palavra_longa_fica(db, s, e, tirados, fr=0.01, margem_db=15.0, minimo_s=0.15):
    """palavra esticada pela transcrição cortada pelo meio: fica ou sai pelo SOM, não pelo meio do tempo marcado
    (Amanda, 2026-12-01, pacote do cliente Thomaz: "olharia" marcado com 1,6 s engoliu a pausa de uma repetição; o
    pedaço tirado no Ajuste fino levou o meio do tempo e a palavra sumiu da legenda, com a voz ainda no vídeo).
    db = som da voz a cada fr segundos (voz.som, do vídeo de antes do corte); s, e = a palavra; tirados = [(a, b)].
    True = a maior parte da voz da palavra ficou no vídeo (pelo menos minimo_s e não menos da metade do que saiu);
    False = a voz saiu quase toda no corte; None = sem som ou na dúvida (vale o meio, como antes)."""
    if db is None or e - s <= 0:
        return None
    i0, i1 = max(0, int(s / fr)), min(len(db), int(e / fr) + 1)
    seg = db[i0:i1]
    if len(seg) == 0:
        return None
    limiar = max(seg) - margem_db
    fica = sai = 0.0
    for k, v in enumerate(seg):
        if v < limiar:
            continue
        t = (i0 + k) * fr
        if any(a <= t < b for a, b in tirados):
            sai += fr
        else:
            fica += fr
    if fica >= minimo_s - 1e-9 and fica >= sai / 2:
        return True
    if sai >= minimo_s - 1e-9 and fica < sai / 2:
        return False
    return None


def inicio_pela_voz(db, s, ant_e, antes=0.12, depois=0.35, subida=12.0, fr=0.01):
    """quando a palavra começa DE VERDADE no som (Amanda, 2026-11-12: a legenda aparecia um pouco antes da fala — a
    transcrição marca o início da palavra cedo, em média 0,05 s e até 0,24 s antes da voz depois de uma pausa).
    db = som da voz a cada 10 ms; s = início pela transcrição; ant_e = fim da palavra anterior (None na 1ª).
    Procura o ponto mais baixo entre o fim da anterior e um pouco depois de s, e devolve o primeiro instante depois dele
    em que o som sobe `subida` dB acima desse vale (e fica 30 ms). Sem vale claro (fala emendada), devolve s.
    Nunca sai de [s - antes, s + depois]."""
    db = np.asarray(db, float)
    # a busca do vale começa um pouco antes da janela (senão, quando a transcrição marca tarde, a janela já começa na voz
    # e não enxerga o silêncio); o resultado continua preso a [s - antes, s + depois]
    lo = max(0.0, s - antes - 0.15, (ant_e if ant_e is not None else 0.0) - 0.02)
    k0, k1 = int(lo / fr), min(len(db), int((s + depois) / fr))
    if k1 - k0 < 4:
        return s
    seg = db[k0:k1]
    kv = int(np.argmin(seg[:max(1, min(len(seg), int((s + 0.06 - lo) / fr) + 1))]))
    vale = seg[kv]
    for k in range(kv, len(seg) - 2):
        if seg[k] > vale + subida and seg[k + 1] > vale + subida and seg[k + 2] > vale + subida:
            t = (k0 + k) * fr
            return round(min(max(t, s - antes), s + depois), 3)
    return s


def inicio_pelo_som(db, s, e, fr=0.01, queda=20.0, subida=12.0):
    """onde a palavra começa de verdade, olhando o som DENTRO do tempo que a transcrição marcou (Amanda, 2026-12-10, no
    IMG_1252: o "lindo" marcado 0,3 s antes, ainda no fim de "papel", ia junto com o trecho errado; "cada trecho com seu
    áudio e sua legenda"). Se no começo do tempo marcado (até 70% dele, no máximo 0,35 s) o som cai fundo (`queda` dB
    abaixo do pico da palavra) e volta, a palavra começa na volta; senão, fica como marcada. Serve pra decidir de que
    pedaço do vídeo a palavra é (tirar, mudar de lugar, duplicar); a legenda na tela continua pelo inicio_pela_voz."""
    if db is None or e - s < 0.15:
        return s
    db = np.asarray(db, float)
    k0, k1 = int(s / fr), min(len(db), int(e / fr))
    if k1 - k0 < 6:
        return s
    seg = db[k0:k1]
    pico = float(seg.max())
    lim = min(len(seg) - 3, int(min(0.35, (e - s) * 0.7) / fr))
    fundo = [k for k in range(lim) if seg[k] < pico - queda]
    if not fundo:
        return s
    kv = max(fundo)                      # o fim do vale (o último ponto fundo antes do limite)
    vale = float(seg[kv])
    for k in range(kv + 1, len(seg) - 2):
        if seg[k] > vale + subida and seg[k + 1] > vale + subida and seg[k + 2] > vale + subida:
            t = (k0 + k) * fr
            return round(t, 3) if t < e - 0.08 else s
    return s


def equilibrar_linhas(palavras, n, largura):
    """divide as palavras em n linhas com larguras parecidas (a mais larga o menor possível), em vez de encher a
    primeira e deixar uma palavra sozinha embaixo ("Habilidade mais valiosa de / 2026", capa do C0290, 2026-11-12).
    largura(texto) -> número. Mantém a ordem; nunca mais linhas do que n."""
    from itertools import combinations
    if n <= 1 or len(palavras) <= n:
        return [" ".join(palavras)] if n <= 1 else list(palavras)
    melhor = None
    for cortes in combinations(range(1, len(palavras)), n - 1):
        ls = [" ".join(palavras[a:b]) for a, b in zip((0,) + cortes, cortes + (len(palavras),))]
        m = max(largura(l) for l in ls)
        if melhor is None or m < melhor[0]:
            melhor = (m, ls)
    return melhor[1]


def faixa_legenda(tela, y_fim):
    """a faixa da legenda (x0, x1, em fração da largura) de um bloco que termina em y_fim: SEMPRE centrada no meio da tela,
    com a largura de sempre (da margem da esquerda até a da direita daquela altura; acima do coração, mais larga).
    Amanda, 2026-12-09: "Centro, largura de hoje", em todo estilo (o Amanda também): a ponta direita de uma legenda larga
    pode passar por baixo dos ícones do Reels; antes ela era empurrada pra esquerda e ficava fora do centro."""
    w = direita_texto(tela, y_fim) - tela["seguro_esquerda"]
    return 0.5 - w / 2, 0.5 + w / 2


def direita_texto(tela, y_fim):
    """Margem direita do texto (fração da largura) de um bloco que termina em y_fim (fração da altura).
    A coluna de ícones do Reels só começa no coração (curtir): bloco que termina acima dela (tela["icones_topo"]) vai até
    a margem simétrica da esquerda (tela["seguro_direita_alto"]); do coração pra baixo, a margem dos ícones
    (tela["seguro_direita"]). Amanda, 2026-11-13."""
    if y_fim is not None and y_fim <= tela.get("icones_topo", 0):
        return max(tela["seguro_direita"], tela.get("seguro_direita_alto", tela["seguro_direita"]))
    return tela["seguro_direita"]


def linhas_titulo(texto, largura, alvo, min_ratio, maxl=99):
    """Título que enche a largura (estilo Shelby Sapp; Amanda, 2026-11-19: "tamanho do título adaptável para a
    quantidade de caracteres"): UMA linha só enquanto a letra, diminuída pra caber em `alvo`, fica com pelo menos
    `min_ratio` do tamanho do estilo; senão 2 linhas equilibradas (a mais larga o menor possível); se nem assim couber,
    o de antes (até `maxl` letras por linha). largura(s) = largura de s no tamanho do estilo, na mesma unidade de alvo."""
    ws = texto.split()
    if len(ws) <= 1 or largura(texto) * min_ratio <= alvo:
        return [texto] if ws else []
    m, duas = min((max(largura(" ".join(ws[:k])), largura(" ".join(ws[k:]))), [" ".join(ws[:k]), " ".join(ws[k:])])
                  for k in range(1, len(ws)))
    if m * min_ratio <= alvo:
        return duas
    out = []
    for w in ws:
        if out and len(out[-1] + " " + w) <= maxl:
            out[-1] += " " + w
        else:
            out.append(w)
    return out


def largura_titulo_centrado(tela, alvo, y_fim):
    """Largura máxima (fração da largura do vídeo) de um título centrado no meio do vídeo (topo-livre: "largura_alvo"):
    nunca passa da área segura do texto — acima do coração do Reels até a margem simétrica, do coração pra baixo até a
    dos ícones (regras.direita_texto). Centrado em 50%, então vale o lado mais apertado. Amanda, 2026-11-13."""
    d = direita_texto(tela, y_fim)
    return min(alvo, 2 * min(0.5 - tela["seguro_esquerda"], d - 0.5))


def caixa_card(iw, ih, bw, bh):
    """Tamanho do card (padrões sem layouts: amanda, topo-livre, basico) pra uma imagem iw×ih numa caixa bw×bh.
    Foto com formato muito diferente da caixa (foto_inteira) entra inteira: a caixa encolhe pro formato dela, dentro da
    caixa do padrão; senão a caixa fica como está e a foto preenche (cover). Regra do editor (CLAUDE.md, Legenda e
    imagens, item 5): no C0286 a foto quadrada do notebook virou uma tira larga."""
    if not (iw and ih) or not foto_inteira(iw, ih, bw, bh):
        return bw, bh
    k = min(bw / iw, bh / ih)
    return iw * k, ih * k


# ---- avisos do storyboard (Amanda, 2026-11-14: "isso não pode mais acontecer ... independente do modelo") ----
# No C0286 o mesmo aviso apareceu em todos os quadros: o tempo do aviso não era lido e ele caía em cada cartão.
# Regra: cada aviso aparece UMA vez só na página — no quadro onde ele começa; sem tempo, uma vez no topo da aba.
# E a trava final (avisos_com_problema) recusa liberar a aba com aviso repetido, técnico ou em excesso.
import re as _re
_T_INTERVALO = _re.compile(r"(\d+(?:\.\d+)?)\s*s?\s*[–-]\s*(\d+(?:\.\d+)?)\s*s")
_T_UM = _re.compile(r"\((\d+(?:\.\d+)?) s\)")
_T_INTERVALO_SEM_S = _re.compile(r"(\d+\.\d+)\s*[–-]\s*(\d+\.\d+)")


def tempo_aviso(texto):
    """(início, fim) do aviso em segundos do vídeo, ou None se ele não diz o momento."""
    m = _T_INTERVALO.search(texto) or _T_INTERVALO_SEM_S.search(texto)
    if m:
        return float(m.group(1)), float(m.group(2))
    u = _T_UM.search(texto)
    return (float(u.group(1)),) * 2 if u else None


def distribuir_avisos(avisos, cortes):
    """avisos: textos; cortes: [(de, ate)] dos quadros. Devolve (avisos de cada quadro, avisos do topo).
    Cada texto entra uma vez só: no quadro em que começa (ou no 1º que encosta); sem tempo ou fora de todos, no topo."""
    por, topo, vistos = [[] for _ in cortes], [], set()
    for l in avisos:
        txt = l.replace("⚠️", "").replace("⚠", "").strip()
        if not txt or txt in vistos:
            continue
        vistos.add(txt)
        tp, k = tempo_aviso(txt), None
        if tp:
            a, b = tp
            k = next((i for i, (x, y) in enumerate(cortes) if x <= a < y), None)
            if k is None:
                k = next((i for i, (x, y) in enumerate(cortes) if x < max(b, a + 0.01) and y > a), None)
        (por[k] if k is not None else topo).append(txt)
    return por, topo


_TECNICO = _re.compile(r"\b[LBM]\d{1,2}\b|\.(?:png|jpe?g|webp|mp4|mov|webm|json|py)\b|placeholder|motor/|\bkw\b|sincronia|"
                       r"transcri[cç][aã]o|caracteres|\{|\}|Traceback|Error", _re.I)


def aviso_tecnico(texto):
    """aviso com código, nome de arquivo ou termo de programa: ela não entende — tem que ser traduzido antes."""
    return bool(_TECNICO.search(texto))


def avisos_com_problema(momentos, topo, max_por_quadro=1.0):
    """a trava final da aba Storyboard: lista do que está errado nos avisos (vazia = pode liberar).
    - o mesmo aviso em mais de um quadro (ou no topo e num quadro) = defeito do motor, nunca do vídeo;
    - aviso técnico (código, arquivo) = falta traduzir;
    - mais avisos que quadros = suspeito: quase sempre é o motor avisando o que o padrão faz de propósito."""
    pb, onde = [], {}
    for m in momentos:
        for a in m.get("avisos", []):
            onde.setdefault(a, []).append(m.get("n"))
    for a in topo:
        onde.setdefault(a, []).append("topo")
    for a, ns in onde.items():
        if len(ns) > 1:
            pb.append(f"aviso repetido em {len(ns)} lugares ({', '.join(map(str, ns))}): {a}")
        if aviso_tecnico(a):
            pb.append(f"aviso técnico (traduzir pra português claro): {a}")
    tot = sum(len(ns) for ns in onde.values())
    if momentos and tot > max_por_quadro * len(momentos):
        pb.append(f"{tot} avisos em {len(momentos)} quadros: conferir se cada um é real (comportamento esperado do padrão não é aviso)")
    return pb


# ---------- modo narrado (padrão produzido, Amanda 2026-11-14): só a voz, imagens em tela cheia trocando com a fala ----------
PONTUACAO_FIM = (".", ",", "!", "?", ";", ":")


def rajada_abertura(de, ate, n=3, troca=0.25):
    """o começo em rajada da referência: as `n` primeiras imagens ficam `troca` s cada (0,25 s; medido: trocas em 0,25,
    0,5 e 0,75 s), antes do ritmo normal. Devolve ([(a, b)], onde o ritmo normal começa)."""
    out, t = [], de
    for _ in range(n):
        if ate - (t + troca) < troca:
            break
        out.append((round(t, 3), round(t + troca, 3)))
        t += troca
    return out, round(t, 3)


def transicoes_narrado(trechos, cfg):
    """quais trocas de imagem entram com transição (o resto é corte seco). trechos = [{"de", "assunto", "layout"}] em
    ordem; cfg = padrao.json -> narrado.transicoes {"fusao": {"a_cada_s"}, "empurrar": {"a_cada_s"}}. Medido na
    referência (63 s): 2 fusões e 1 empurrar. A fusão só entre duas imagens do MESMO assunto (as da referência eram da
    mesma cena); nunca na 1ª imagem, nem saindo/entrando de tela especial. Devolve {índice: "fusao" | "empurrar"}."""
    out, ultimo = {}, {k: -1e9 for k in cfg}
    for k in range(1, len(trechos)):
        t, ant = trechos[k], trechos[k - 1]
        if t.get("layout") != "N1" or ant.get("layout") != "N1" or abs(ant.get("ate", t["de"]) - t["de"]) > 0.01:
            continue
        for tipo in ("fusao", "empurrar"):
            c = cfg.get(tipo)
            if not c or t["de"] - ultimo[tipo] < c["a_cada_s"] or t["de"] < c.get("depois_de_s", 0):
                continue
            if tipo == "fusao" and t.get("assunto") != ant.get("assunto"):
                continue
            out[k] = tipo
            ultimo[tipo] = t["de"]
            break
    return out


def cortes_narrado(inicios, de, ate, alvo=0.75, minimo=0.4, maximo=1.5):
    """momentos de troca de imagem dentro de [de, ate): cada troca cai no começo de uma palavra (inicios = começos das
    palavras, em s) o mais perto possível de `alvo` depois da anterior, nunca antes de `minimo` nem depois de `maximo`
    (sem palavra no intervalo, troca no alvo). Devolve [(a, b)] cobrindo [de, ate) sem buraco; pedaço final curto junta
    ao anterior. Medido na referência: 85% das trocas caem no começo de uma palavra, plano mediano 0,75 s."""
    out, t = [], de
    while ate - t > maximo:
        cand = [s for s in inicios if t + minimo <= s <= t + maximo and s <= ate - minimo]
        prox = min(cand, key=lambda s: abs(s - (t + alvo))) if cand else min(t + alvo, ate - minimo)
        out.append((t, prox))
        t = prox
    if ate - t >= minimo or not out:
        out.append((t, ate))
    else:
        out[-1] = (out[-1][0], ate)
    return [(round(a, 3), round(b, 3)) for a, b in out]


def distribuir_imagens(n, pool):
    """n trocas de um assunto com as imagens do `pool` (a escolhida primeiro): todas entram, em rodízio, e a mesma
    imagem nunca aparece duas vezes seguidas quando há mais de uma."""
    if not pool:
        return [None] * n
    return [pool[k % len(pool)] for k in range(n)]


def _sai_freando(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def movimento_narrado(tipo, t, mov, dur=None):
    """(escala, desloc_x em fração da largura) da imagem `t` segundos depois de entrar; `dur` = quanto a imagem fica na
    tela. mov = padrao.json -> narrado.movimento.tipos (por id). Medido na referência: zoom de entrada ~13%, deslize
    ~3,5% da largura, os dois freando, e aproximação lenta. A imagem NUNCA fica parada (Amanda, 2026-11-14: parada, o
    "travadinho" de 12 imagens/s some): o movimento dura a imagem inteira e, depois de frear, continua devagar."""
    m = {x["id"]: x for x in mov}
    deriva = m.get("deriva", {}).get("por_segundo", 0.0)   # depois de frear, segue aproximando (padrao.json)
    if tipo == "zoom_entrada":
        c = m[tipo]; a, b = c["escala"]
        return a + (b - a) * _sai_freando(t / c["duracao_s"]) + deriva * t, 0.0
    if tipo in ("deslize_esq", "deslize_dir"):
        c = m["deslize"]; dd = c["distancia_pct_largura"]
        d = c["duracao_s"]
        s = 1 + 2 * dd + 0.02 + deriva * t     # aumenta o bastante pra a borda nunca aparecer
        return s, (-1 if tipo == "deslize_esq" else 1) * (dd * _sai_freando(t / d) - dd / 2)
    return 1.02 + m["aproximacao_lenta"]["por_segundo"] * t, 0.0


def quadro_travado(t, fps=12):
    """o efeito "travadinho" da referência: a tela só muda 12 vezes por segundo (cada quadro de 24 repetido)."""
    return int(t * fps + 1e-6) / fps


def quadro_travado_depois(t, fps=12):
    """o primeiro quadro da grade do travadinho em que a palavra já foi falada: a legenda nunca antes da fala (a grade
    pra baixo, quadro_travado, adiantava a palavra até 1/12 s: "Então," e "Dere," do Narrado, conferência completa
    2026-12-04)."""
    import math
    return math.ceil(t * fps - 1e-6) / fps


def ordem_quadros(nomes):
    """quadros tirados pelo HyperFrames ("frame-00-at-0.5s.png" … "frame-100-at-85.2s.png") na ordem em que foram
    pedidos, pelo NÚMERO: em ordem alfabética o "frame-100" vem antes do "frame-11" e, com mais de 100 quadros, o
    storyboard mostrava imagem do fim do vídeo no começo (alex-cooper-video, 2026-11-16)."""
    import re as _re
    num = lambda f: int((_re.match(r"frame-(\d+)", f) or [0, 10 ** 9])[1])
    return sorted((f for f in nomes if f.startswith("frame-")), key=num)


QUADROS_POR_GRUPO_MIN = 8     # menos que isso por grupo não compensa abrir outro navegador


def grupos_quadros(indices, memoria_gb=None):
    """divide os quadros do storyboard em grupos fotografados ao mesmo tempo (um navegador por grupo, 2026-11-22):
    até 3 grupos (2 com 8 GB de memória ou menos), cada um com pelo menos QUADROS_POR_GRUPO_MIN, em blocos seguidos
    (cada grupo pega um pedaço do vídeo). Devolve a lista de grupos, cada um a lista dos índices, na ordem."""
    indices = list(indices)
    if memoria_gb is None:
        import os as _os
        try:
            memoria_gb = _os.sysconf("SC_PAGE_SIZE") * _os.sysconf("SC_PHYS_PAGES") / 2 ** 30
        except (ValueError, OSError, AttributeError):
            memoria_gb = 16
    n = max(1, min(2 if memoria_gb <= 8.5 else 3, len(indices) // QUADROS_POR_GRUPO_MIN))
    tam = -(-len(indices) // n) if indices else 0
    return [indices[i:i + tam] for i in range(0, len(indices), tam)] if indices else []


def agrupar_lugares(cortes, maximo=3.0):
    """trocas de imagem de um assunto (narrado) juntas em LUGARES da aba Mídias de no máximo `maximo` segundos (Amanda,
    2026-11-16: "não faz sentido nenhum ter trechos de 14 s, 9 s, 7 s"). Cada lugar tem as suas opções: a escolhida entra
    primeiro e as outras do lugar em seguida, trocando no ritmo do padrão. cortes = [(a, b)] em ordem, sem buraco.
    Devolve [[(a, b), ...], ...]; um lugar nunca passa de `maximo` (a não ser uma troca sozinha maior que ele)."""
    out = []
    for a, b in cortes:
        if out and b - out[-1][0][0] <= maximo + 1e-6:
            out[-1].append((a, b))
        else:
            out.append([(a, b)])
    # o último lugar muito curto (menos de 1/3 do máximo) vai pro anterior, se couber
    if len(out) > 1 and out[-1][-1][1] - out[-1][0][0] < maximo / 3 and out[-1][-1][1] - out[-2][0][0] <= maximo + 1e-6:
        out[-2].extend(out.pop())
    return out


# ---- várias mídias no mesmo lugar (Amanda, 2026-11-17) ----
GAP_VARIAS = 2.0   # espaço entre as mídias, em % da largura da tela


def dividir_caixa(caixa, n, gap=GAP_VARIAS, lado_a_lado=None):
    """divide a caixa do layout [x0, y0, x1, y1] (% da tela) em n partes iguais, uma por mídia: lado a lado quando a
    caixa é larga na tela (largura em px >= altura em px), uma em cima da outra quando é alta (lado_a_lado força um dos
    dois: o celular é sempre lado a lado). n = 1 devolve a caixa."""
    if n <= 1:
        return [list(caixa)]
    x0, y0, x1, y1 = caixa
    larga = (x1 - x0) * 1080 >= (y1 - y0) * 1920 if lado_a_lado is None else lado_a_lado
    if larga:
        w = (x1 - x0 - gap * (n - 1)) / n
        return [[x0 + k * (w + gap), y0, x0 + k * (w + gap) + w, y1] for k in range(n)]
    g = gap * 1080 / 1920
    h = (y1 - y0 - g * (n - 1)) / n
    return [[x0, y0 + k * (h + g), x1, y0 + k * (h + g) + h] for k in range(n)]


# ---- tempo do recorte (Amanda, 2026-11-17: "isso precisa ser informado para o usuário") ----
# Medido no Mac M (hyperframes remove-background, 1080x1920, 30 qps, chamado direto pelo config.hyperframes()): 4,6 s de
# vídeo = 35 s (~7 s por segundo de vídeo + ~5 s pra começar). O vídeo inteiro de 3:16 levaria ~23 min — por isso a
# órbita recorta só o momento dela.
RECORTE_S_POR_S, RECORTE_S_FIXO = 7.0, 5.0


def minutos_recorte(segundos_de_video):
    """minutos (arredondado pro mais perto, mínimo 1) pra recortar esse tanto de vídeo."""
    return max(1, round((RECORTE_S_FIXO + RECORTE_S_POR_S * max(segundos_de_video, 0)) / 60))


def desliza_trecho(face, painel, leg_h, tela):
    """Topo maior / Embaixo maior (Amanda, 2026-11-17: "você desliza"): a foto ocupa uma faixa de lado a lado e o vídeo
    dela desliza pra dar espaço, sem nada no rosto. face = [x0, y0 (topo da cabeça), x1, y1 (queixo)] em fração da tela;
    painel = layout["painel"] ({"lado": "topo"|"base", "limite_pct", "minimo_pct"/"maximo_pct", "topo_cabeca_min_pct"});
    leg_h = altura da legenda (fração). Devolve (dy em fração da tela: + desce, − sobe; caixa da foto em %; topo da
    legenda em fração, logo embaixo do queixo)."""
    g = tela.get("folga_rosto", 0.02)
    base_txt = tela["seguro_base"] - tela.get("folga_base_texto", 0)
    top, chin = face[1], face[3]
    if painel["lado"] == "topo":
        pb = painel["limite_pct"] / 100
        dy = max(0.0, pb + g - top)
        sobra = chin + dy + g + leg_h - base_txt
        if sobra > 0:   # a legenda não caberia embaixo do queixo: a foto encolhe (até o mínimo)
            pb = max(painel.get("minimo_pct", 30) / 100, pb - sobra)
            dy = max(0.0, pb + g - top)
        return dy, [0.0, 0.0, 100.0, round(pb * 100, 2)], chin + dy + g
    pt = painel["limite_pct"] / 100
    sobe = max(0.0, chin + 2 * g + leg_h - pt)
    sobe = min(sobe, max(0.0, top - painel.get("topo_cabeca_min_pct", 3) / 100))   # a cabeça nunca sai da tela
    pt = min(max(pt, chin - sobe + 2 * g + leg_h), painel.get("maximo_pct", 70) / 100)
    return -sobe, [0.0, round(pt * 100, 2), 100.0, 100.0], chin - sobe + g


def topo_mesclado(face, tela, leg_h, cabeca=0.46, desce_max=0.30):
    """Topo mesclado (Amanda, 2026-11-18, todo padrão; era o §4.5 do padrão amanda): o vídeo dela desce até o topo da
    cabeça ficar em `cabeca` (no máximo `desce_max`; plano fechado desce pouco ou nada), nunca empurrando a legenda pra
    fora da área segura. face = [x0, topo da cabeça, x1, queixo] (fração). Devolve (dy, topo da legenda: embaixo do queixo)."""
    g = tela.get("folga_rosto", 0.02)
    base = tela["seguro_base"] - tela.get("folga_base_texto", 0)
    top, chin = face[1], face[3]
    dy = min(max(0.0, cabeca - top), desce_max)
    if chin + dy + g + leg_h > base:
        dy = max(0.0, base - leg_h - g - chin)
    return dy, chin + dy + g


def tela_dividida(face, tela, leg_h, divisao=0.60, fade_fim=0.66, desce_max=0.50):
    """Tela dividida 60/40 (Amanda, 2026-11-18, todo estilo): a mídia em cima, ela embaixo, a divisão em degradê. A
    legenda fica centrada na divisão (em cima do degradê) e o vídeo dela desce até o topo da cabeça ficar abaixo da
    legenda e do fim do degradê (no máximo `desce_max`). face = [x0, topo da cabeça, x1, queixo]. Devolve (dy, topo da legenda)."""
    g = tela.get("folga_rosto", 0.02)
    lt = divisao - leg_h / 2
    alvo = max(fade_fim, lt + leg_h + g)
    dy = min(max(0.0, alvo - face[1]), desce_max)
    return dy, lt


# tempo de cada etapa pela duração do vídeo (Amanda, 2026-11-17: "revise os tempos estimados"): medido num Mac M (C0286:
# gravação de 2:54, vídeo de 32 s; C0290: vídeo de 3:16 no amanda-dinamico). Antes eram números fixos (storyboard
# "uns 10 min", preview "uns 15 min"), que assustavam num vídeo curto e prometiam menos num longo.
TAXAS = {
    "transcrever_bruto": 0.14,     # s por s da gravação (mlx-whisper)
    "cortar": 0.35,                # s por s do vídeo cortado (cortes.py só o que fica, veryfast; C0290: 67 s; roda 2x: corte + respiros)
    "transcrever_corte": 0.25,
    "storyboard_cartoes": 0.7,     # sem a montagem (Tutorial Caderno): som + composição + quadros (C0286: 21 s)
    "storyboard_layouts": 3.4,     # todo estilo em que ela aparece (a mesma montagem desde 2026-12-04), tudo do zero (o cache faz as próximas vezes bem mais rápidas)
    "storyboard_narrado": 0.8,     # produzido: vídeo das imagens (0,42 s por s, medido no alex-cooper) + composição + quadros
    "preview": 0.25,               # sem mp4 desde 2026-11-17: remonta só o que mudou + conferência + quadros (C0286: ~10 s)
    "render_final": 1.5,           # entrega com o chip de vídeo (--gpu, 2026-11-19): 1,0x com vários workers, 1,8x com 1 (C0290 Elegante);
                                   # sem o chip era 2,2-3,2x. O entregar.py troca pela estimativa do computador e pelo andamento real
}


# comentários da aba Mídias (Amanda, 2026-11-21: "não pode levar 15 min!! agora é só pesquisa extra, a montagem das
# miniaturas já foi"): só a busca do que ela pediu + as miniaturas e a prévia DAQUELE momento. ~1,5 min por comentário.
PASSOS_PEDIDOS = ["Lendo os seus comentários", "Buscando o que você pediu", "Conferindo cada opção",
                  "Pondo as opções novas no momento que você comentou"]


def minutos_pedidos(n):
    """minutos (inteiro) pra atender n comentários da aba Mídias."""
    import math
    return max(2, math.ceil(1.5 * max(1, n)))


def minutos_etapa(etapa, video_s, com_layouts=False, bruto_s=None):
    """minutos (inteiro, mínimo 1) que a etapa leva pra um vídeo cortado de `video_s` segundos."""
    T = TAXAS
    if etapa == "cortar":          # transcrever a gravação, cortar, transcrever o corte, respiros (corte + conferência)
        b = bruto_s if bruto_s is not None else video_s / 0.3
        s = T["transcrever_bruto"] * b + 2 * (T["cortar"] + T["transcrever_corte"]) * video_s + 30
    elif etapa == "midias":
        return 15                  # a busca na web (até ~10 min) + miniaturas e conferência
    elif etapa == "storyboard":
        s = (T["storyboard_narrado"] if com_layouts == "narrado" else T["storyboard_layouts"] if com_layouts
             else T["storyboard_cartoes"]) * video_s + 20
    elif etapa == "preview":
        s = T["preview"] * video_s + 30
    elif etapa == "entrega":
        s = T["render_final"] * video_s + 60
    else:
        raise ValueError(etapa)
    return max(1, round(s / 60))


# RENDER DA ENTREGA (2026-11-19, medido numa cópia do C0290 no Elegante, 3:16, Mac de 10 núcleos): com o chip de vídeo
# (--gpu) o render leva ~1,0x a duração com vários workers e ~1,8x com 1 worker (pouca memória ou pouco disco). Sem o chip
# (o HyperFrames cai sozinho no x264), ~2,3x e ~3,2x. Computador com menos de 8 núcleos: dobra. É só a 1ª estimativa:
# o entregar.py troca pelo tempo que falta de verdade, medido pela porcentagem do render (faltam_render).
RENDER_X = {(False, True): 1.0, (True, True): 1.8, (False, False): 1.8, (True, False): 2.6}
# sem o chip, na qualidade "standard" (x264 medium): 1,7x medido com vários workers ("looks", medium crf 16); 1 worker
# estimado (no "delivery", x264 slow, eram 2,3x e 3,2x). Com o computador ocupado por outra coisa, bem mais.
DISCO_MIN_GB = 3          # abaixo disso: aviso de pouco espaço (um vídeo de 3 min, do começo ao fim, precisa de ~3 GB).
# O render NÃO depende mais dele (2026-11-22): vai sempre com vários workers mandando os quadros direto pro vídeo
# (config.render_env), ~0,4 GB por minuto de vídeo no pico; antes, abaixo de 8 GB, ia com 1 worker (2 a 2,5x mais lento)
DISCO_RENDER_GB = 1.5     # abaixo disso o vídeo final de 3 min pode não caber: avisar antes da entrega


def falta_disco_render(linhas):
    """o render falhou por falta de disco? (o caminho que guarda os quadros: o HyperFrames recusa antes, "Disk capture
    may need…", ou o disco enche no meio). Aí a entrega e o preview tentam de novo com 1 worker, que não guarda os quadros."""
    t = "\n".join(linhas if isinstance(linhas, (list, tuple)) else [str(linhas)]).lower()
    return any(k in t for k in ("disk capture may need", "no space left on device", "enospc", "free up disk space"))
RENDER_PARADO_S = 480     # 8 min sem a porcentagem andar = travou


def segundos_render(video_s, um_worker, gpu=True, nucleos=10):
    s = RENDER_X[(bool(um_worker), bool(gpu))] * float(video_s) + 30
    return s * (2 if nucleos and nucleos < 8 else 1)


def faltam_render(pct, passou_s, estimado_s):
    """segundos que faltam: pela velocidade de verdade quando o render já andou (>= 30% e 20 s), senão pela estimativa."""
    if pct and pct >= 30 and passou_s >= 20:
        return max(0.0, passou_s * (100 - pct) / pct)
    return max(0.0, estimado_s - passou_s)


# quadros por segundo da CODIFICAÇÃO depois da captura (vários workers), medidos no C0290 (2026-11-19): com o chip ~110;
# sem o chip, na qualidade "standard" do HyperFrames (x264 medium), ~28 — no "delivery" (x264 slow) eram ~15
CODIFICA_QPS = {True: 110.0, False: 28.0}


def faltam_fase(fase, feitos, total, fase_passou_s, varios_workers, chip_ok, pct, passou_s, estimado_s):
    """segundos que faltam pelo andamento DA FASE (2026-11-19: a porcentagem geral não anda no mesmo ritmo — a captura
    vai de 25 a 75% depressa e a codificação, de 75 a 90%, devagar; no C0290 o "faltam uns 4 min" virou 15 min).
    capture/encode com quadros contados: o resto da fase pela velocidade dela; na captura com vários workers soma a
    codificação que vem depois (pelo chip ou não). Sem quadros contados, a porcentagem geral (faltam_render)."""
    if fase in ("capture", "encode") and feitos and total and fase_passou_s >= 10:
        resto = (total - feitos) / (feitos / fase_passou_s)
        if fase == "capture" and varios_workers:
            resto += total / CODIFICA_QPS[bool(chip_ok)]
        return max(0.0, resto + 5)
    return faltam_render(pct, passou_s, estimado_s)


def texto_faltam(s):
    m = round(s / 60)
    return "falta menos de 1 min" if m < 1 else ("falta 1 min" if m == 1 else f"faltam uns {m} min")


def render_parado(ultimo_avanco_s, agora_s, limite=RENDER_PARADO_S):
    return agora_s - ultimo_avanco_s > limite


def texto_minutos(m):
    return "menos de 1 min" if m < 1 else ("uns 1 a 2 min" if m <= 1 else f"uns {m} min")


def dentro_de_uniao(a, b, unioes, folga=0.05):
    """o pedaço [a, b] cabe inteiro numa das uniões de quadros [(de, ate)] (storyboard, Amanda 2026-11-18)."""
    return any(u0 - folga <= a and b <= u1 + folga for u0, u1 in unioes)


# UM QUADRO SÓ (Amanda, 2026-12-08: "Um card só, na hora"): o trecho unido no storyboard é um quadro só de verdade
def dividir_nas_unioes(trechos, unioes):
    """o trecho dela falando (B1, sem mídia) que passa da ponta de uma união é dividido ali, pra parte de dentro virar
    uma só com as outras (montar_layouts)."""
    bd = sorted({round(x, 3) for u in unioes for x in u})
    out = []
    for t in trechos:
        ps = [x for x in bd if t["de"] + 0.05 < x < t["ate"] - 0.05] if t["layout"] == "B1" and not t.get("midias") else []
        out += [dict(t, de=a, ate=b) for a, b in zip([t["de"]] + ps, ps + [t["ate"]])]
    return out


def unioes_que_valem(unioes, trechos):
    """a união que ela fez no storyboard junta só quadros dela falando, sem imagem (a página só deixa assim; marca
    "so_fala", gravada a partir de 2026-12-08). Se depois entra uma imagem dentro dela (uma foto escolhida na aba Mídias,
    uma mídia posta no Ajuste fino, o "só a mídia"), a união deixa de valer INTEIRA, como no "desfazer a união" (Amanda,
    2026-12-08, "pode seguir com cautela e inteligencia"): o zoom volta a ser o de cada quadro e ela pode unir de novo.
    A imagem que só encosta na ponta (menos que uma lasca, 0,07 s) não conta. As uniões de antes da marca ficam como
    estão (no C0290 entregue, uma união por cima da foto de 0:18 é dela e vale)."""
    com = [(t["de"], t["ate"]) for t in trechos or [] if isinstance(t, dict) and t.get("midias")
           and isinstance(t.get("de"), (int, float)) and isinstance(t.get("ate"), (int, float))]

    def imagem(u):           # quanto da união tem imagem
        return sum(max(0.0, min(u["ate"], b) - max(u["de"], a)) for a, b in com)

    # a de antes da marca (feita antes de 2026-12-08) se desfaz quando fica metade fala, metade imagem (Amanda, "Pode
    # seguir"); a que é toda imagem (a do C0290 entregue) ou toda fala fica como está
    def mista(u):
        im = imagem(u)
        return im > 0.07 and (u["ate"] - u["de"]) - im > 0.07
    return [u for u in unioes or [] if not (imagem(u) > 0.07 if u.get("so_fala") else mista(u))]


def zooms_da_uniao(zooms, unioes):
    """um zoom só no trecho unido inteiro: o do começo dele (o que ela escolheu no primeiro quadro, ou o daquele quadro na
    hora de unir: união -> "zoom"); nenhum outro zoom escolhido corta no meio. zooms = edicao.json -> zooms_forcados."""
    fz = list(zooms or [])
    for u in unioes or []:
        a, b = u["de"], u["ate"]
        f0 = next((f for f in fz if f["de"] - 0.06 <= a < f["ate"] - 0.06), None)
        z0 = {k: f0[k] for k in ("corte", "animado") if k in f0} if f0 else u.get("zoom")
        nv = []
        for f in fz:
            if f["ate"] <= a + 0.01 or f["de"] >= b - 0.01:
                nv.append(f)
                continue
            if f["de"] < a - 0.01:
                nv.append(dict(f, ate=a))
            if f["ate"] > b + 0.01:
                nv.append(dict(f, de=b))
        if z0:
            nv.append({"de": a, "ate": b, "corte": z0.get("corte") or "sem", "animado": z0.get("animado") or "sem", "uniao": True})
        fz = nv
    return sorted(fz, key=lambda f: f["de"])


def lugar_livre(l):
    """momento "só você falando" ainda sem nada dela (sem mídia, comentário, jeito ou união): a aba Mídias junta sozinha
    os que ficam numa união do storyboard (lugares_unidos); o Unir do storyboard usa a mesma conta (2026-12-08)."""
    return bool(l.get("so_falando") and not l.get("opcoes") and l.get("escolha") is None and not (l.get("nota") or "").strip()
                and not l.get("estilo_escolhido") and not l.get("uniao") and not l.get("oculto_por") and l.get("de") is not None)


def lugares_unidos(lugares, unioes, separar=(), mmss=None, fala=None):
    """aba Mídias: os momentos "só você falando" ainda sem nada dela (sem mídia, comentário ou jeito) no trecho unido viram
    um momento só, do tamanho da união (o que passa da ponta fica no momento de fora, aparado); "desfazer a união"
    (separar) devolve os de antes. fala(a, b) = o texto falado nesse tempo."""
    livre = lugar_livre
    mm = mmss or (lambda t: f"{int(t // 60)}:{int(t % 60):02d}")
    fl = fala or (lambda a, b: "")
    tempo = lambda a, b: f"{mm(a)} – {mm(b)}"
    ls = [dict(l) for l in lugares or []]
    for s in separar or []:
        for l in [l for l in ls if livre(l) and l.get("juntou") and l["de"] < s["ate"] - 0.01 and l["ate"] > s["de"] + 0.01]:
            k = ls.index(l)
            volta = [dict({x: v for x, v in l.items() if x != "juntou"}, **j) for j in l["juntou"] if not j.get("parte_de")]
            ls[k:k + 1] = volta
            for j in l["juntou"]:          # o vizinho aparado volta ao tamanho dele
                v = next((x for x in ls if x.get("id") == j.get("parte_de") and x.get("aparado")), None)
                if v:
                    v.update(v.pop("aparado"))
    for u in unioes or []:
        a, b = u["de"], u["ate"]
        toca = sorted([l for l in ls if livre(l) and min(b, l["ate"]) - max(a, l["de"]) > 0.3], key=lambda l: l["de"])
        if not toca or any(l["de"] <= a + 0.1 and l["ate"] >= b - 0.1 for l in toca):
            continue                       # um momento só já cobre a união inteira
        cobre = sum(min(b, l["ate"]) - max(a, l["de"]) for l in toca)
        if cobre < (b - a) - 0.15:
            continue                       # parte da união é de um momento dela (com mídia ou jeito): não mexe
        dentro = [l for l in toca if l["de"] >= a - 0.1 and l["ate"] <= b + 0.1]
        base = dentro[0] if dentro else toca[0]
        juntou = []
        for l in toca:
            if l in dentro:
                juntou += l.get("juntou") or [{"id": l["id"], "de": l["de"], "ate": l["ate"], "fala": l.get("fala", ""), "tempo": l.get("tempo", "")}]
                continue
            pa, pb = max(a, l["de"]), min(b, l["ate"])         # o pedaço de dentro vem pra união; o de fora fica
            juntou.append({"id": l["id"], "de": pa, "ate": pb, "parte_de": l["id"]})
            l.setdefault("aparado", {"de": l["de"], "ate": l["ate"], "fala": l.get("fala", ""), "tempo": l.get("tempo", "")})
            na, nb = (l["de"], a) if l["de"] < a else (b, l["ate"])
            l.update(de=round(na, 3), ate=round(nb, 3), fala=fl(na, nb) or l.get("fala", ""), tempo=tempo(na, nb))
        p = dict(base, id=base["id"] if base in dentro else base["id"] + "u", de=a, ate=b, juntou=juntou, tempo=tempo(a, b),
                 fala=fl(a, b) or " ".join(l.get("fala", "") for l in dentro).strip())
        p.pop("aparado", None)
        k = ls.index(base)
        ls = [l for l in ls[:k] if l not in dentro] + ([ls[k]] if base not in dentro else []) + [p] + [l for l in ls[k + 1:] if l not in dentro]
        ls.sort(key=lambda l: (l.get("de") is None, l.get("de") or 0))
    return ls


# AVISO EM PORTUGUÊS CLARO (Amanda, 2026-11-18: "esse texto dentro de 'Avisos da última versão' não diz nada para o
# usuário!"). PORTA ÚNICA dos avisos que ela lê: storyboard (o Claude ainda vai conferir) e Ajuste fino (ela mesma
# resolve ali). Nunca sai código de layout (L19), nome de placeholder (midia_frente), "trecho 18.00-20.46" nem número cru.
_AV_AJUSTE = {
    "rosto": "a imagem cobre o seu rosto · clique na imagem e arraste pra outro lugar, ou troque o jeito de mostrar",
    "midia": "falta a foto ou o vídeo deste momento · clique no momento e escolha uma",
    "leg_rosto": "a legenda encosta no seu rosto · troque o jeito de mostrar da imagem ou puxe a legenda pra outro momento",
    "leg_imagem": "a legenda encosta na imagem · troque o jeito de mostrar da imagem ou puxe a legenda pra outro momento",
    "leg_rapida": "uma legenda ficava pouco tempo na tela e saiu · puxe as pontas da legenda vizinha pra ela aparecer",
    "leg_longa": "uma legenda ficou comprida demais · corrija o texto dela pra ficar mais curta",
    "leg_texto": "o texto de uma legenda não bate com a sua fala · usei a sua fala",
    "topo": "o alto da tela ficou vazio ou perto da sua cabeça neste momento",
    "subtitulo": "o subtítulo ficou comprido demais",
}
_AV_STORY = {
    "rosto": "a imagem pode encostar no seu rosto — confiro de novo no preview",
    "midia": "falta a mídia deste trecho",
    "leg_rosto": "a legenda pode encostar no seu rosto — confiro no preview",
    "leg_imagem": "a legenda pode encostar na imagem — confiro no preview",
    "leg_rapida": "uma legenda ficaria pouco tempo na tela e saiu — confiro no preview",
    "leg_longa": "uma legenda ficou comprida demais — divido antes do preview",
    "leg_texto": "o texto de uma legenda não bate com a sua fala — usei a fala",
    "topo": "o alto da tela ficou vazio ou perto da sua cabeça neste trecho",
    "subtitulo": "o subtítulo ficou comprido demais",
}


def aviso_claro(texto, onde="storyboard"):
    """o aviso do motor -> uma frase que ela entende (e, no Ajuste fino, o que fazer)."""
    T = _AV_AJUSTE if onde == "ajuste" else _AV_STORY
    l = (texto or "").replace("⚠️", "").strip()
    if "cobre" in l and "rosto" in l:
        return T["rosto"]
    if "falta a mídia" in l:
        return T["midia"]
    if "não cabe sem encostar no rosto" in l or "não cabe entre o queixo" in l:
        return T["leg_rosto"]
    if "sem lugar livre" in l:            # o motor do estilo Amanda (gerar_layouts.py): a legenda não achou lugar (2026-12-02)
        return T["leg_imagem"] if "imagem" in l else T["leg_rosto"]
    if "passaria rápido demais" in l:
        return T["leg_rapida"]
    if re.search(r"legenda com \d+ (caracteres|palavras)", l):
        return T["leg_longa"]
    if "palavras no texto e" in l:
        return T["leg_texto"]
    if "caixa do topo" in l:
        return T["topo"]
    if "subtitulo com" in l:
        return T["subtitulo"]
    l = re.sub(r"trecho [\d.]+[–-][\d.]+\s*(\([A-Z]+\d*\))?:?\s*", "", l)
    l = re.sub(r"'?\b[a-z]+(_[a-z0-9]+)+\b'?", "a imagem", l)          # midia_frente, foto_baixo...
    return re.sub(r"\b[LBM]\d{1,2}[A-Z]?\b\s*", "", l).strip()


# Quadros que a página mostra (storyboard/q): o cartão tem ~180 px de largura, então 540×960 em JPG basta e fica
# ~20× menor que o PNG de 1080×1920 (Amanda, 2026-11-21: "sobre o storyboard, PRECISA de tudo isso e ocupar tanto
# espaço??"). O quadro grande continua em cache/quadros enquanto o vídeo é editado (a conferência do Claude).
QUADRO_PAGINA = (540, 960)
QUADRO_JPG_Q = 86


def gravar_quadro_pagina(origem, destino):
    """grava o quadro da página (JPG 540×960) a partir do PNG grande; devolve o caminho gravado."""
    from PIL import Image
    im = Image.open(origem).convert("RGB")
    if im.size != QUADRO_PAGINA:
        im = im.resize(QUADRO_PAGINA, Image.LANCZOS)
    im.save(destino, "JPEG", quality=QUADRO_JPG_Q, optimize=True, progressive=True)
    return destino


RABINHO_CORTE_S = 0.1     # o fim da legenda que passa menos que isso de um corte termina no corte


def fim_no_corte(a, b, cortes, ultima_fala, rabinho=RABINHO_CORTE_S):
    """A LEGENDA NUNCA PASSA UM TIQUINHO DO CORTE (2026-12-04, Amanda: "Cortar no corte", regra de todo estilo): o fim `b`
    de um bloco que aparece de `a` a `b` e passa menos de `rabinho` s de um corte, sem nenhuma palavra falada depois dele
    (`ultima_fala` = quando começa a última palavra do bloco), vira o corte; senão fica como está. O rabinho de 1 a 3
    quadros encostava no rosto ou na imagem do quadro seguinte, que tem outro enquadramento."""
    x = max((x for x in cortes if a + 0.001 < x < b - 0.001 and b - x < rabinho), default=None)
    return x if x is not None and ultima_fala < x else b
