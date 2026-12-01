"""Regras do editor em funções puras: o motor usa estas funções e o motor/testar.py confere cada uma (Amanda, 2026-11-12:
"esses erros nunca mais podem voltar"). Mudou uma regra? Muda aqui, e o teste correspondente em testar.py junto.

- pausas_pelo_som: respiro/pausa escondido dentro de uma "palavra" da transcrição (respiros.py)
- foto_inteira: foto com formato muito diferente da caixa entra inteira (montar_layouts.py)
- fracao_rosto_coberta: quanto do rosto uma caixa tapa (montar_layouts.py)
- lugar_legenda: onde a legenda fica sem cobrir rosto/imagem e dentro da área segura (gerar_layouts.py)
"""
import re
import numpy as np

FORMATO_MAX = 1.3        # proporção da foto × da caixa acima disso: entra inteira, nunca cortada
COBRE_ROSTO_MAX = 0.12   # caixa que tapa mais que isso do retângulo do rosto = cobre o rosto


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


def blocos_legenda(palavras, max_palavras=3):
    """blocos da legenda que vai juntando palavras: até `max_palavras`, e o bloco fecha depois de pontuação.
    palavras = lista de textos; devolve [(i, j)] (índices inclusivos)."""
    out, i = [], 0
    while i < len(palavras):
        j = i
        while j - i + 1 < max_palavras and j + 1 < len(palavras) and not palavras[j].strip().endswith(PONTUACAO_FIM):
            j += 1
        out.append((i, j))
        i = j + 1
    return out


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
    "storyboard_cartoes": 0.7,     # amanda, topo-livre, basico: vídeo-base + momentos + som + composição + quadros (C0286: 21 s)
    "storyboard_layouts": 3.4,     # amanda-dinamico, tudo do zero (o cache faz as próximas vezes bem mais rápidas)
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


def juntar_unidos(itens, unioes, folga=0.05):
    """itens [(de, ate, ...)] em ordem: os que caem inteiros na mesma união viram um só (de do 1º, ate do último,
    o resto do 1º). Usado pelo storyboard pra mostrar um quadro por corte depois de ela unir quadros."""
    out = []
    for it in itens:
        u = next(((u0, u1) for u0, u1 in unioes if u0 - folga <= it[0] and it[1] <= u1 + folga), None)
        p = out[-1] if out else None
        if u and p and p[0] >= u[0] - folga and p[1] <= u[1] + folga and abs(p[1] - it[0]) < 0.3:
            out[-1] = (p[0], it[1]) + tuple(p[2:])
        else:
            out.append(tuple(it))
    return out


# AVISO EM PORTUGUÊS CLARO (Amanda, 2026-11-18: "esse texto dentro de 'Avisos da última versão' não diz nada para o
# usuário!"). PORTA ÚNICA dos avisos que ela lê: storyboard (o Claude ainda vai conferir) e Ajuste fino (ela mesma
# resolve ali). Nunca sai código de layout (L19), nome de placeholder (midia_frente), "trecho 18.00-20.46" nem número cru.
_AV_AJUSTE = {
    "rosto": "a imagem cobre o seu rosto · clique na imagem e arraste pra outro lugar, ou troque o jeito de mostrar",
    "midia": "falta a foto ou o vídeo deste momento · clique no momento e escolha uma",
    "leg_rosto": "a legenda encosta no seu rosto · troque o jeito de mostrar da imagem ou puxe a legenda pra outro momento",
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
