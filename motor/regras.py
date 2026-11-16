"""Regras do editor em funções puras: o motor usa estas funções e o motor/testar.py confere cada uma (Amanda, 2026-11-12:
"esses erros nunca mais podem voltar"). Mudou uma regra? Muda aqui, e o teste correspondente em testar.py junto.

- pausas_pelo_som: respiro/pausa escondido dentro de uma "palavra" da transcrição (respiros.py)
- foto_inteira: foto com formato muito diferente da caixa entra inteira (montar_layouts.py)
- fracao_rosto_coberta: quanto do rosto uma caixa tapa (montar_layouts.py)
- lugar_legenda: onde a legenda fica sem cobrir rosto/imagem e dentro da área segura (gerar_layouts.py)
"""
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
