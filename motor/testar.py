"""Teste das regras do editor (Amanda, 2026-11-12: "esses erros nunca mais podem voltar").

Cada regra que já falhou num vídeo vira um teste aqui, com um caso pequeno e fabricado (roda em ~1 s, sem vídeo):
o que deu errado no C0290 (legenda de 5 palavras, respiro escondido na palavra, foto larga cortada, legenda por cima
do print ou na margem de baixo, alerta falso de rosto coberto) e as regras do editor (área segura que o padrão só aperta).

Roda sozinho depois de cada mudança no motor ou num padrão (hook PostToolUse em .claude/settings.json → --hook);
falhou = o Claude conserta antes de seguir. À mão: python motor/testar.py
Regra nova ou corrigida → um teste novo aqui, no mesmo passo.
"""
import glob, json, os, shutil, sys, tempfile, time
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

MARCA = os.path.join(os.path.expanduser("~"), ".video-skill", "testes_ok")


def mudou_desde_ultimo():
    fs = glob.glob(os.path.join(AQUI, "*.py")) + glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")) \
        + glob.glob(os.path.join(AQUI, "*.html"))
    ult = os.path.getmtime(MARCA) if os.path.exists(MARCA) else 0
    return any(os.path.getmtime(f) > ult for f in fs)


# hook: só testa se o motor ou um padrão mudou desde o último teste que passou (o resto das edições não custa nada)
if "--se-mudou" in sys.argv:
    try:
        json.load(sys.stdin)
    except Exception:
        pass
    if not mudou_desde_ultimo():
        sys.exit(0)

FALHAS = []


def teste(nome):
    def deco(f):
        try:
            f()
        except AssertionError as e:
            FALHAS.append(f"{nome}: {e}")
        except Exception as e:      # erro no próprio código = falha também
            FALHAS.append(f"{nome}: erro {type(e).__name__}: {e}")
        return f
    return deco


@teste("legenda simples nunca passa de palavras_max (C0290: 'meu nome é Amanda Lourenço' numa linha)")
def _():
    import legenda_divide as LD
    E = {"legendas": [["meu nome é Amanda Lourenço.", 0, 4], ["a habilidade mais|1 valiosa|2", 5, 8], ["oi", 9, 9]],
         "legendas_negativo": [2], "legenda_posicao": {"2": 40}}
    assert LD.dividir(E, 3) == 1, "não dividiu o bloco de 5 palavras"
    for t, i, j in E["legendas"]:
        if "|" not in t:
            assert len(t.split()) <= 3, f"bloco com mais de 3 palavras: {t}"
            assert len(t.split()) == j - i + 1, f"palavras na tela × na fala não batem: {t}"
    assert E["legendas"][-2][0].startswith("a habilidade"), "mexeu no bloco composto"
    assert E["legendas_negativo"] == [3] and E["legenda_posicao"] == {"3": 40}, "não ajustou os índices"
    assert not E["legendas"][0][0].split()[-1] in ("é", "de", "o", "a"), "pedaço terminou em palavra de ligação"


@teste("todo padrão com legenda tem palavras_max no padrao.json (estava só no PLAYBOOK)")
def _():
    for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        S = json.load(open(f, encoding="utf-8"))
        pb = os.path.join(os.path.dirname(f), "PLAYBOOK.md")
        if S.get("layouts") and os.path.exists(pb) and "1–3 palavras" in open(pb, encoding="utf-8").read():
            assert (S.get("legenda") or {}).get("palavras_max"), f"{os.path.basename(os.path.dirname(f))}: falta legenda.palavras_max"


@teste("respiro escondido dentro de uma palavra é achado pelo som (C0290: o 'e' de 0,8 s)")
def _():
    import numpy as np
    from regras import pausas_pelo_som
    db = np.full(400, -12.0)
    db[100:150] = -38            # respiro de 0,5 s, dentro da "palavra" 0,95–1,60
    db[250:270] = -38            # queda curta (0,2 s): não é pausa
    db[320:360] = -40            # 0,4 s baixo no meio de uma palavra, longe de fronteira: não corta
    W = [{"s": 0.1, "e": 0.95}, {"s": 0.95, "e": 1.6}, {"s": 1.6, "e": 3.0}, {"s": 3.0, "e": 3.95}]
    W[2] = {"s": 1.6, "e": 3.0}
    W[3] = {"s": 3.0, "e": 3.95}
    achou = pausas_pelo_som(db, W, 0.3, -26)
    assert any(0.95 <= a <= 1.05 and 1.45 <= b <= 1.55 for a, b in achou), f"não achou o respiro: {achou}"
    assert not any(2.4 < a < 2.8 for a, b in achou), "cortaria uma queda curta"
    W2 = [{"s": 0.1, "e": 1.0}, {"s": 1.0, "e": 3.9}]
    assert not any(3.1 < a < 3.7 for a, b in pausas_pelo_som(db, W2, 0.3, -26)), "cortaria o meio de uma palavra"


@teste("foto larga num cartão quase quadrado entra inteira (C0290: Kanye + Rick Rubin)")
def _():
    from regras import foto_inteira
    assert foto_inteira(1800, 1000, 950, 900), "a foto larga seria cortada"
    assert not foto_inteira(1000, 1000, 950, 900), "foto quase do formato da caixa não precisa ficar inteira"


@teste("encostar no cabelo não conta como cobrir o rosto (alerta falso do celular no C0290)")
def _():
    from regras import fracao_rosto_coberta, COBRE_ROSTO_MAX
    rosto = [300, 300, 600, 700]
    assert fracao_rosto_coberta([580, 200, 900, 900], rosto) <= COBRE_ROSTO_MAX, "encostar na borda virou 'cobre o rosto'"
    assert fracao_rosto_coberta([350, 350, 650, 650], rosto) > COBRE_ROSTO_MAX, "tapar o rosto não foi visto"


@teste("legenda não fica em cima de imagem nem do rosto, e não desce da margem (C0290: 0:48, 1:23, 2:00)")
def _():
    from regras import lugar_legenda
    # rosto 300–700, print 760–1300; legenda de 100 px querendo 1200 (em cima do print)
    y, p = lugar_legenda(1200, 100, [(300, 700, True), (760, 1300, False)], 150, 1640, 38)
    assert p is None and (y >= 1300 + 38) and y + 100 <= 1640, f"legenda em {y} (problema {p})"
    # sem lugar livre fora da imagem: nunca no rosto
    y, p = lugar_legenda(1000, 300, [(150, 900, True), (900, 1640, False)], 150, 1640, 38)
    assert p == "imagem" and not (y < 900 + 38 and y + 300 > 150 - 38), f"foi pro rosto: {y}"


@teste("área segura: as margens de legenda e título são universais — nenhum padrão muda (Amanda, 2026-11-14)")
def _():
    from config import tela_segura, AREA_SEGURA, TEXTO_UNIVERSAL
    for tela in ({"seguro_base": 0.95, "seguro_esquerda": 0.02, "seguro_topo": 0.05, "seguro_direita": 0.99},
                 {"seguro_base": 0.70, "seguro_esquerda": 0.20, "seguro_topo": 0.20, "seguro_direita": 0.60,
                  "icones_topo": 0.40, "seguro_direita_alto": 0.80, "folga_base_texto": 0.1}):
        t = tela_segura({"tela": tela})
        for k in TEXTO_UNIVERSAL:
            assert t[k] == AREA_SEGURA[k], f"o padrão mudou a margem de texto {k}"
    assert AREA_SEGURA.get("folga_base_texto", 0) > 0, "sem folga da margem de baixo"
    for pad in os.listdir(os.path.join(os.path.dirname(AQUI), "padroes")):
        f = os.path.join(os.path.dirname(AQUI), "padroes", pad, "padrao.json")
        if os.path.exists(f):
            tl = json.load(open(f, encoding="utf-8")).get("tela") or {}
            fora = [k for k in TEXTO_UNIVERSAL if k in tl]
            assert not fora, f"padrão {pad} ainda tem margem de texto própria ({', '.join(fora)})"


@teste("imagem e celular entrando nunca descem até o lugar da legenda (diminuem por igual, celular preso na borda)")
def _():
    from regras import encolher_acima
    # celular do L08: x 367..1080, y 19..1363; legenda a partir de 1123 px
    bx, bw, bh = encolher_acima(367, 19, 713, 1344, 1123, "direita")
    assert 19 + bh <= 1123 and bx + bw == 1080, f"celular: termina em {19 + bh}, borda {bx + bw}"
    assert abs(bw / bh - 713 / 1344) < 0.01, "deformou"
    bx, bw, bh = encolher_acima(200, 1000, 600, 400, 1300, "centro")
    assert 1000 + bh <= 1300 and abs((bx + bw / 2) - 500) <= 1, "foto não ficou centrada"
    assert encolher_acima(0, 0, 100, 100, 500) == (0, 100, 100), "mexeu no que já cabia"


@teste("legenda que começa no fim de um trecho com imagem (7 ms juntos) não conta como 'por cima da imagem'")
def _():
    from regras import ao_mesmo_tempo
    assert not ao_mesmo_tempo(12.567, 16.367, 16.36, 18.0), "7 ms contou"
    assert ao_mesmo_tempo(12.567, 16.367, 16.0, 18.0), "0,37 s não contou"


@teste("foto/vídeo centrados na tela (12,7%-87,3%, pode ir sob os ícones); legenda nunca passa da margem da direita")
def _():
    from config import AREA_SEGURA, tela_segura
    from regras import encaixar_lateral
    A = AREA_SEGURA
    assert abs((A["midia_esquerda"] + A["midia_direita"]) / 2 - 0.5) < 0.005, "mídia não está centrada na tela"
    assert A["seguro_direita"] < A["midia_direita"], "legenda pode ir tão longe quanto a mídia (ícones)"
    t = tela_segura({"tela": {"midia_direita": 0.95, "midia_esquerda": 0.05}})
    assert t["midia_direita"] == A["midia_direita"] and t["midia_esquerda"] == A["midia_esquerda"], "padrão afrouxou a mídia"
    W = 1080; sl, sr = A["midia_esquerda"] * W, A["midia_direita"] * W
    bx, by, bw, bh = encaixar_lateral(54, 900, 972, 400, sl, sr)          # foto de 5% a 95% (caixa do padrão)
    assert bx >= sl - 1 and bx + bw <= sr + 1 and abs(bx + bw / 2 - W / 2) <= 2, f"não ficou centrada: {bx}..{bx + bw}"
    assert abs(bw / bh - 972 / 400) < 0.02, "deformou"
    assert encaixar_lateral(300, 900, 400, 300, sl, sr) == (300, 900, 400, 300), "mexeu no que cabia"


@teste("mudou uma margem da área segura: o cache dos pedaços refaz (a chave usa a área segura efetiva)")
def _():
    src = (Path(__file__).parent / "montar_layouts.py").read_text(encoding="utf-8")
    i = src.index("_BASE = {")
    assert '"tela": tela_segura(S)' in src[i:i + 600], "a chave do cache não usa tela_segura(S)"


@teste("margem de baixo fica acima da linha do perfil do Reels (foto, nome, Seguir) desenhada no 'Ver como no Instagram'")
def _():
    import re
    from config import AREA_SEGURA
    html = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
    m = re.search(r'cy="\$\{Y\((0\.\d+)\)\}" r="\$\{\((\d+) \* k\)[^"]*" fill="none" stroke="url\(#anel\)" stroke-width="(\d+)"', html)
    assert m, "não achei a foto do perfil no desenho do Reels (video.html)"
    from config import IG_VIDEO_ALTURA
    topo_perfil = (float(m.group(1)) - (int(m.group(2)) + int(m.group(3)) / 2) / 2000) / IG_VIDEO_ALTURA   # tela -> vídeo
    assert AREA_SEGURA["seguro_base"] <= topo_perfil, f"margem {AREA_SEGURA['seguro_base']} abaixo do perfil ({topo_perfil:.3f})"


@teste("conferência automática acha legenda na margem de baixo e por cima de imagem")
def _():
    from PIL import Image
    import conferir_video as CV
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "composicao", "assets", "leg")); os.makedirs(os.path.join(d, "cache"))
    os.makedirs(os.path.join(d, "transcricao"))
    pad = next(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))
               if json.load(open(f, encoding="utf-8")).get("layouts"))
    marca = next((os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "marcas", "*", "marca.json"))), "")
    json.dump({"padrao": pad, "marca": marca}, open(os.path.join(d, "projeto.json"), "w"))
    json.dump([{"w": "a", "s": 0, "e": 1}, {"w": "b", "s": 1, "e": 2}], open(os.path.join(d, "transcricao", "aroll.words.json"), "w"))
    json.dump({"legendas": [["a", 0, 0], ["b", 1, 1]], "trechos": []}, open(os.path.join(d, "edicao.json"), "w"))
    json.dump({"trechos": [{"de": 0, "ate": 2, "layout": "x", "midias_tela": [[0.1, 0.3, 0.9, 0.6]], "rosto_tela": [0.4, 0.1, 0.6, 0.25]}],
               "avisos": []}, open(os.path.join(d, "cache", "layouts.json"), "w"))
    for n in (0, 1):
        Image.new("RGBA", (300, 90)).save(os.path.join(d, "composicao", "assets", "leg", f"{n:03d}_00.png"))
    open(os.path.join(d, "composicao", "index.html"), "w").write(
        '<img id="c0w0" style="left:390px;top:1700px"><img id="c1w0" style="left:390px;top:800px">')
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        tipos = {p["tipo"] for p in CV.conferir(d)}
    assert "margem" in tipos, "não viu a legenda na margem de baixo"
    assert "sobre_imagem" in tipos, "não viu a legenda por cima da imagem"


def rodar():
    return FALHAS


@teste("imagem sozinha que encolhe demais (print alto embaixo do rosto) é acusada; logos e prints largos não")
def _():
    from regras import midia_minuscula
    assert midia_minuscula([0.4407, 0.4625, 0.5593, 0.5833]), "o print de 12% da tela do C0290 passou"
    assert not midia_minuscula([0.127, 0.06, 0.873, 0.24]), "print largo no alto foi acusado"
    assert not midia_minuscula([0.2, 0.45, 0.8, 0.75]), "foto grande embaixo foi acusada"
    src = (Path(__file__).parent / "conferir_video.py").read_text(encoding="utf-8")
    assert "midia_minuscula" in src, "a conferência não olha imagem minúscula"


@teste("imagem embaixo do rosto: a legenda composta daquele momento vira 1 linha (opção A, Amanda 2026-11-12)")
def _():
    import legenda_divide as LD
    ws = [{"s": k * 0.4, "e": k * 0.4 + 0.35} for k in range(20)]
    E = {"legendas": [["pelo gosto da|1 curadoria|2 dele.", 0, 4], ["Kanye_West|2 / produziu", 5, 7], ["fora|2 daqui", 10, 11]]}
    assert LD.simplificar(E, [(0.0, 3.0)], ws) == 2, "não simplificou os blocos junto com a imagem"
    assert E["legendas"][0][0] == "pelo gosto da curadoria dele." and E["legendas"][1][0] == "Kanye West produziu"
    assert E["legendas"][2][0] == "fora|2 daqui", "mexeu em bloco fora do tempo da imagem"
    LD.dividir(E, 3)
    assert all(len(t.split()) <= 3 for t, i, j in E["legendas"] if "|" not in t), "bloco simplificado passou de 3 palavras"


@teste("o preview remonta (montar_layouts + gerar) antes de conferir e renderizar — nunca sai com a montagem antiga")
def _():
    src = (Path(__file__).parent / "preview.py").read_text(encoding="utf-8")
    i, j, k = src.find("passos_montagem(P.S"), src.find("conferir(P.dir"), src.find('"render"')
    assert -1 < i < j < k, "o preview renderiza sem remontar antes"


@teste("Ajuste fino: o rascunho aplica no edicao.json só quando refaz, a última mudança de cada item vale, legenda com outro nº de palavras vira pedido pro Claude")
def _():
    import tempfile, json as _js
    import ajuste
    from config import RAIZ as _R
    marca = next(m for m in sorted(os.listdir(os.path.join(_R, "marcas"))) if os.path.exists(os.path.join(_R, "marcas", m, "marca.json")))
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "transcricao"))
        _js.dump({"padrao": "amanda-dinamico", "marca": marca}, open(os.path.join(d, "projeto.json"), "w"))
        ws = [{"w": x, "s": k * .5, "e": k * .5 + .4} for k, x in enumerate("a habilidade era muito boa mesmo".split())]
        _js.dump(ws, open(os.path.join(d, "transcricao", "aroll.words.json"), "w"))
        E = {"trechos": [{"de": 0, "ate": 1.5, "layout": "B1"}, {"de": 1.5, "ate": 3, "layout": "L19", "midias": {"midia_frente": {"arquivo": "img/x.png"}}}],
             "legendas": [["a habilidade era", 0, 2], ["muito boa mesmo", 3, 5]], "gancho": {"de": 0, "ate": 4, "texto": "velho"}}
        _js.dump(E, open(os.path.join(d, "edicao.json"), "w"))
        P = ajuste.Projeto(d)
        r = [{"tipo": "titulo", "texto": "primeiro"}, {"tipo": "titulo", "texto": "novo"},
             {"tipo": "zoom", "de": 0, "ate": 1.5, "corte": "forte", "animado": "in"},
             {"tipo": "grande", "n": 0, "palavra": 1}, {"tipo": "negativo", "n": 1, "valor": True},
             {"tipo": "legenda", "n": 1, "texto": "muito boa"}, {"tipo": "jeito", "i": 1, "layout": "B1"}]
        feitas, pede = ajuste.aplicar(P, r)
        E2 = _js.load(open(os.path.join(d, "edicao.json")))
        assert E2["gancho"]["texto"] == "novo", "a última mudança do título não valeu"
        assert E2["zooms_forcados"] == [{"de": 0, "ate": 1.5, "corte": "forte", "animado": "in"}]
        assert E2["legendas"][0][0] == "a|1 habilidade|2 era", E2["legendas"][0][0]
        assert E2["legendas_negativo"] == [1]
        assert E2["legendas"][1][0] == "muito boa mesmo" and pede, "legenda com outro nº de palavras foi aplicada"
        assert E2["trechos"][1]["layout"] == "B1" and "midias" not in E2["trechos"][1], "tirar a imagem não tirou"
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 1, "layout": "L19"}])          # voltar a mostrar: a imagem de antes volta
        E3 = _js.load(open(os.path.join(d, "edicao.json")))
        assert E3["trechos"][1]["midias"]["midia_frente"]["arquivo"] == "img/x.png", "a imagem de antes não voltou"
        # fase 2: pontas do bloco (o vizinho acompanha), lugar da imagem e som arrastado
        ajuste.aplicar(P, [{"tipo": "tempo", "i": 1, "de": 1.2, "ate": 3}, {"tipo": "caixa", "i": 1, "caixa": [10, 40, 90, 70]},
                           {"tipo": "som_mover", "t0": 2.0, "t": 2.6, "som": "pop"}, {"tipo": "titulo_tempo", "ate": 2.5}])
        E4 = _js.load(open(os.path.join(d, "edicao.json")))
        assert E4["trechos"][1]["de"] == 1.2 and E4["trechos"][0]["ate"] == 1.2, "o vizinho não acompanhou a ponta do bloco"
        assert E4["trechos"][1]["midias"]["midia_frente"]["caixa"] == [10, 40, 90, 70], "o lugar da imagem não foi gravado"
        assert {"t": 2.6, "som": "pop"} in E4["efeitos_forcados"]["por"] and E4["efeitos_forcados"]["tirar"], "o som não mudou de lugar"
        assert E4["gancho"]["ate"] == 2.5
        # mídia dela num momento sem imagem (tela preta / só ela falando): entra e o jeito de mostrar muda (Amanda, 2026-11-12)
        os.makedirs(os.path.join(d, "composicao", "assets", "img"), exist_ok=True)
        open(os.path.join(d, "composicao", "assets", "img", "sua.jpg"), "wb").write(b"x")
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 0, "layout": "L19"}, {"tipo": "midia_sua", "i": 0, "arquivo": "img/sua.jpg"}])
        E5 = _js.load(open(os.path.join(d, "edicao.json")))
        assert E5["trechos"][0]["layout"] == "L19" and E5["trechos"][0]["midias"]["midia_frente"]["arquivo"] == "img/sua.jpg", E5["trechos"][0]
        # imagem da aba Mídias num momento de tela preta + jeito novo + lugar arrastado (C0290 0:18, Amanda 2026-11-12):
        # a imagem não pode se perder porque o momento ainda não tinha lugar pra ela
        E5["trechos"][0]["layout"] = "B4"; E5["trechos"][0].pop("midias", None); E5["trechos"][0].pop("_midias_antes", None)
        _js.dump(E5, open(os.path.join(d, "edicao.json"), "w"))
        L0 = {"id": "M1", "opcoes": [{"titulo": "x", "local": os.path.join(d, "composicao", "assets", "img", "sua.jpg"), "arquivo": "pretas.jpg"}]}
        _js.dump({"lugares": [L0]}, open(os.path.join(d, "midias.json"), "w"))
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 0, "layout": "L19"}, {"tipo": "midia", "i": 0, "lugar": "M1", "opcao": 0},
                           {"tipo": "caixa", "i": 0, "caixa": [26, 21, 74, 62]}])
        E6 = _js.load(open(os.path.join(d, "edicao.json")))
        m6 = (E6["trechos"][0].get("midias") or {}).get("midia_frente") or {}
        _vh = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
        assert "text-overflow:ellipsis;flex:1 1 auto" not in _vh and "${ref ? '' : `<span class=\"esp\">" in _vh, "o aviso de refazendo do Ajuste fino volta a ser cortado"
        assert ajuste.previsao([{"tipo": "zoom"}]) == "uns 1 min" and ajuste.previsao([{"tipo": "caixa"}]) == "uns 6 min"
        assert m6.get("arquivo") == "img/pretas.jpg" and m6.get("caixa") == [26, 21, 74, 62], E6["trechos"][0]
    src = (Path(__file__).parent / "montar_layouts.py").read_text(encoding="utf-8")
    assert 'dela = src.get("caixa")' in src and "and not dela" in src, "o motor não respeita o lugar da imagem que ela arrastou"


@teste("Ajuste fino: a página toca a montagem viva e o servidor injeta o montagem_viva.js só com ?viva=1")
def _():
    raiz = Path(__file__).parent
    sv = (raiz / "servidor.py").read_text(encoding="utf-8")
    assert '"viva=1" in' in sv and "/montagem_viva.js" in sv
    vh = (raiz / "video.html").read_text(encoding="utf-8")
    assert "index.html?viva=1" in vh and "ajuste/refazer" in vh, "a aba Preview não usa a montagem viva / o Salvar e refazer"
    assert 'onpointerdown="ajArrastar(event)"' in vh, "clicar em qualquer ponto da linha do tempo não leva a agulha (Amanda, 2026-11-12)"
    assert 'class="aj-lay"' in vh and 'class="aj-baixo"' in vh, "o Ajuste fino não está com o vídeo à esquerda e a linha do tempo + ajustes à direita"
    assert "function ajCaber()" in vh and "--aj-h" in vh, "o vídeo do Ajuste fino não se ajusta pra linha do tempo caber na tela"
    assert "family=Manrope" in vh and "#aj,.aj-topo .aj-barra{--sans:'Manrope'" in vh, "o Ajuste fino não está na fonte Manrope"
    assert "e.code !== 'Space'" in vh and "isContentEditable" in vh, "a barra de espaço não toca/pausa (ou atrapalha quem está escrevendo)"
    assert ".disco{position:fixed;right:32px" in vh and "disco-fechado" in vh, "o aviso de pouco espaço não está acima do Próximo com o × pra fechar"
    assert 'allow="autoplay"' in vh and "v.play()" in vh, "o ▶ do Ajuste fino toca por mensagem (o navegador bloqueia o som)"
    i = vh.index("function ajCaber()"); assert "scrollY" in vh[i:i + 1300] and "AJh" in vh[i:i + 1300], "o tamanho do vídeo depende da rolagem da página"
    assert 'onclick="ajCliqueTela(event)"' in vh, "clicar na imagem ou na legenda dentro do vídeo não seleciona"
    aj = (raiz / "ajuste.py").read_text(encoding="utf-8")
    assert "function ajPrevia()" in vh and '"previa": previa(' in (raiz / "ajuste.py").read_text(encoding="utf-8"), "trocar imagem/jeito no rascunho não aparece no vídeo"
    i = vh.index("function ajCaixaSel()"); assert "aj-prev-img" in vh[i:i + 2500], "a imagem nova do rascunho não dá pra arrastar antes do Salvar e refazer"
    assert "function ajCaixaPrevia(" in vh and "A.esq" in vh and "A.lim" in vh and "rosto[1]" in vh, "a prévia do rascunho não segue margens / legenda / rosto do motor"
    assert '"area": _area(S)' in (raiz / "ajuste.py").read_text(encoding="utf-8")
    i = vh.index("function ajInspetor()"); j = vh.index("Jeito de mostrar", i); k = vh.index("Trocar por outra", i)
    assert j < k, "o Jeito de mostrar tem que vir antes das imagens no painel"
    assert "AJ.trechos.map(t =>" in vh and "ajMandar(" in vh, "momento sem imagem (tela preta, só ela falando) não aparece pra mudar / sem o + pra mandar mídia"
    assert '"telas": telas' in aj, "a linha do tempo não manda onde cada coisa está na tela"


@teste("legenda nunca antes da fala: o início da palavra vem do som da voz, não só da transcrição (Amanda, 2026-11-12)")
def _():
    import numpy as np
    from regras import inicio_pela_voz
    db = np.full(300, -45.0); db[150:200] = -15.0           # silêncio e a voz começando em 1,50 s
    assert abs(inicio_pela_voz(db, 1.40, 1.0) - 1.50) < 0.02, "não achou a voz depois da pausa"
    assert abs(inicio_pela_voz(db, 1.62, 1.0) - 1.50) < 0.02, "não puxou de volta quando a transcrição marcou tarde"
    db2 = np.full(300, -15.0)                                # fala emendada, sem vale: fica como a transcrição
    assert inicio_pela_voz(db2, 1.40, 1.30) == 1.40
    assert inicio_pela_voz(db, 0.5, None) <= 0.5 + 0.35, "passou do limite"
    raiz = Path(__file__).parent
    for f in ("gerar.py", "gerar_layouts.py"):
        assert "voz.alinhar(P," in (raiz / f).read_text(encoding="utf-8"), f"{f} não usa o tempo da voz pra legenda"


@teste("nenhuma janela do navegador (confirm/alert/prompt) nas páginas: só as do sistema (motor/janela.js; Amanda, 2026-11-12)")
def _():
    import re as _re
    raiz = Path(__file__).parent
    for f in ("video.html", "midias.html", "ditado.js", "player.js"):
        src = (raiz / f).read_text(encoding="utf-8")
        cru = _re.findall(r"(?<![\w.|(])(confirm|alert|prompt)\(", src)
        assert not cru, f"{f} usa a janela do navegador: {cru}"
    assert '"/janela.js"' in (raiz / "servidor.py").read_text(encoding="utf-8")


@teste("capa: linhas do título equilibradas, nunca uma palavra sozinha embaixo (C0290, 2026-11-12)")
def _():
    from regras import equilibrar_linhas
    ls = equilibrar_linhas("Habilidade mais valiosa de 2026".split(), 2, len)
    assert ls == ["Habilidade mais", "valiosa de 2026"], ls
    assert "equilibrar_linhas" in (Path(__file__).parent / "post.py").read_text(encoding="utf-8")



@teste("Entrega toca o vídeo entregue (com o Ajuste fino), não a prévia antiga (C0290, 2026-11-12)")
def _():
    vh = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
    assert "blocoPreview(ult ? '/editados/'" in vh


@teste("mexer no Ajuste fino depois da entrega avisa antes (entrega refeita, quanto leva) e pede o vídeo final de novo (Amanda, 2026-11-12)")
def _():
    raiz = Path(__file__).parent
    vh = (raiz / "video.html").read_text(encoding="utf-8")
    assert "async function ajPodeMexer()" in vh and "Esse vídeo já foi entregue" in vh
    i = vh.index("async function ajPor(m)"); assert "ajPodeMexer()" in vh[i:i + 200], "ajPor não avisa depois da entrega"
    i = vh.index("async function ajMandar(i)"); assert "ajPodeMexer()" in vh[i:i + 120], "mandar arquivo não avisa depois da entrega"
    assert "já tinha sido entregue" in (raiz / "ajuste.py").read_text(encoding="utf-8")
    assert "destaque: 'cancelar'" in vh and "jn-pulsa" in (raiz / "janela.js").read_text(encoding="utf-8"), "o 'Deixar como está' não está em destaque (preto, pulsando)"


@teste("projeto do CapCut: posição, tamanho, zoom e linhas da legenda batem com o Studio; molde sem nada pessoal (Amanda, 2026-11-12)")
def _():
    import capcut as CC
    assert CC.posicao(540, 960) == (0.0, 0.0)
    assert CC.posicao(1080, 0) == (1.0, 1.0), "canto de cima à direita = (1, 1) no CapCut (y pra cima)"
    assert abs(CC.escala_para(1080, 1920, 540) - 0.5) < 1e-9, "metade da largura"
    assert abs(CC.escala_para(1000, 500, 540) - 0.5) < 1e-9, "foto deitada: o CapCut encaixa pela largura"
    z, x, y = CC.janela_para_clip([0, 0, 1])
    assert (z, x, y) == (1, 0, 0)
    z, x, y = CC.janela_para_clip([0.0, 0.0, 0.5])          # zoom 2× no canto de cima à esquerda
    assert z == 2 and abs(x - 1.0) < 1e-6 and abs(y + 1.0) < 1e-6, (z, x, y)
    ps = [{"txt": "a", "x": 300, "y": 1200, "w": 40, "h": 60}, {"txt": "habilidade", "x": 360, "y": 1205, "w": 200, "h": 55},
          {"txt": "valiosa", "x": 300, "y": 1300, "w": 400, "h": 120}]
    assert [[p["txt"] for p in l] for l in CC.linhas_do_bloco(ps)] == [["a", "habilidade"], ["valiosa"]]
    # a ordem da fala nunca muda (C0290: "é curadoria" saía "curadoria. é" no CapCut)
    ps = [{"txt": "é", "x": 600, "y": 1300, "w": 40, "h": 60}, {"txt": "curadoria.", "x": 300, "y": 1320, "w": 280, "h": 120}]
    assert [[p["txt"] for p in l] for l in CC.linhas_do_bloco(ps)] == [["é"], ["curadoria."]]
    src = (Path(__file__).parent / "capcut.py").read_text(encoding="utf-8")
    assert 'tl = self.d["id"]' in src, "a linha do tempo principal tem que ter o código do projeto (senão o CapCut não abre)"
    assert "##_draftpath_placeholder_0E685133-18CE-45ED-8CB8-2904A212EC80_##" in src, "as mídias têm que usar a marcação de pasta do CapCut"
    assert '"material_id": "", "category_id": ""' in src, "foto sem zerar o código online: o CapCut troca pela imagem da nuvem"
    _M = json.loads((Path(__file__).parent / "capcut_modelo.json").read_text(encoding="utf-8"))
    assert not _M["foto"]["material"].get("material_id") and _M["foto"]["material"].get("source") == 0, "o molde da foto ainda aponta pra imagem online"
    assert '"#000000", "black"' in src, "fundo preto não pode virar camada (tapava a tela verde no CapCut)"
    assert CC.ajuste_entrelinha([], []) == 0.02 and -1.2 <= CC.ajuste_entrelinha([60], [15]) < 0
    mod = (Path(__file__).parent / "capcut_modelo.json").read_text(encoding="utf-8")
    assert "/Users/" not in mod and "amandallourenco" not in mod.lower(), "o molde do CapCut tem caminho pessoal"
    vh = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
    assert 'id="aj-cc"' in vh and "function ajCapcut()" in vh, "a aba Preview não tem o botão do CapCut"
    ent = (Path(__file__).parent / "entregar.py").read_text(encoding="utf-8")
    assert 'not c.endswith(".json")' in ent, "a entrega volta a apagar os dados que o CapCut precisa"
    assert '"assets", "aroll.mp4")}' in ent, "a entrega volta a apagar a base (o vídeo dela cortado)"


@teste("Entrega aprovada mostra a caixa preta 'Digite no chat do Claude' até ela confirmar no chat (Amanda, 2026-11-12)")
def _():
    vh = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
    assert "function chatConfirmar(" in vh and "chatConfirmar(E.aprovado" in vh
    assert '"confirmado"' in (Path(__file__).parent / "painel.py").read_text(encoding="utf-8")


@teste("projeto do CapCut sem furos: velho detectado, avisos, sem trava, disco, arquivo inteiro, nome, faixas (Amanda, 2026-11-12)")
def _():
    import capcut as CC
    raiz = Path(__file__).parent
    src = (raiz / "capcut.py").read_text(encoding="utf-8")
    sv = (raiz / "servidor.py").read_text(encoding="utf-8")
    vh = (raiz / "video.html").read_text(encoding="utf-8")
    assert CC.nome_seguro('A/B: "c"?') == "A-B- -c" and CC.nome_seguro("") == "video"
    assert CC.faixa_livre([[(0, 1)], [(2, 3)]], 0.5, 0.8) == 1 and CC.faixa_livre([[(0, 1)]] * 9, 0.5, 0.6) == 9, "efeito sonoro sumia depois de 8 faixas"
    from PIL import ImageFont
    f = ImageFont.load_default()
    assert len(CC.quebrar_titulo("um dois tres quatro", f, 10, 10_000)) == 1
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "cache"))
        assert CC.precisa_montar(d), "sem dados da montagem tem que montar"
        json.dump({"trechos": [{"camadas": []}]}, open(os.path.join(d, "cache", "layouts.json"), "w"))
        json.dump({"textos": []}, open(os.path.join(d, "cache", "textos.json"), "w"))
        open(os.path.join(d, "edicao.json"), "w").write("{}")
        os.utime(os.path.join(d, "edicao.json"), (1, 1))
        assert not CC.precisa_montar(d)
        a1 = CC.assinatura(d)
        os.utime(os.path.join(d, "edicao.json"), (time.time() + 10, time.time() + 10))
        assert CC.precisa_montar(d), "edição mudou depois da montagem: o projeto do CapCut sairia velho"
        assert CC.assinatura(d) != a1, "mudança no vídeo não marca o .zip como velho"
    assert '"-stream_loop", "-1"' in src, "vídeo curto não repete como no Studio"
    assert "finally:" in src and 'saida + ".parte"' in src and "os.replace(parte, saida)" in src, "zip pela metade / sobra no disco"
    assert "falta espaço no computador" in src
    assert "CAPCUT_RODANDO" in sv and '_cc["velho"]' in sv and "parou no meio" in sv, "botão pode travar / projeto velho não é avisado"
    assert "o Claude foi avisado" not in vh and "cc.velho" in vh and "cc.previsto" in vh and "ajCapcutAvisos" in vh
    assert '"vz9"' in src and "fundo=tx.get(\"fundo\")" in src.replace("fundo=tx.get(\"fundo\")", "fundo=tx.get(\"fundo\")"), "final preto / etiqueta"
    assert "KFTypeAlpha" in src and "imagem_com_zoom" in src and "audio_fades" in src and "ganho_final_db" in src


@teste("restaurar pega o arquivo que ela aprovou (insercoes) antes de baixar de novo (C0290: 4 vídeos e 1 print trocados)")
def _():
    import restaurar, ajuste
    from config import RAIZ as _R
    bruto = "TESTE_RESTAURAR_X"
    ins = os.path.join(_R, "insercoes", bruto)
    os.makedirs(ins, exist_ok=True)
    try:
        open(os.path.join(ins, "M1_trecho.mp4"), "wb").write(b"aprovado")
        class P_:
            p = {"bruto": bruto + ".MP4"}
            def path(self, *a): return os.path.join(tempfile.gettempdir(), *a)
        baixou = []
        antes = ajuste._baixar
        ajuste._baixar = lambda *a: baixou.append(1) or False
        try:
            f = restaurar._achar_midia(P_(), "img/M1_trecho.mp4", {"lugares": [{"opcoes": [{"arquivo": "M1_trecho.mp4", "link": "https://x"}]}]})
        finally:
            ajuste._baixar = antes
        assert f and f.startswith(ins) and not baixou, f"pegou {f} / baixou {baixou}"
    finally:
        shutil.rmtree(ins, ignore_errors=True)
    assert "a escolhida também fica em insercoes" in (Path(__file__).parent / "ajuste.py").read_text(encoding="utf-8")

@teste("CapCut x Salvar e refazer nunca juntos; zip some e não vai pro backup; padrão sem layouts avisa (Amanda, 2026-11-12)")
def _():
    import trava, capcut as CC, limpar, backup
    raiz = Path(__file__).parent
    with tempfile.TemporaryDirectory() as d:
        with trava.segurar(d, "capcut"):
            assert trava.quem(d) == "capcut"
            try:
                with trava.segurar(d, "ajuste"):
                    raise AssertionError("Salvar e refazer rodou junto com o CapCut")
            except RuntimeError as e:
                assert "CapCut" in str(e)
        assert trava.quem(d) is None, "trava ficou presa depois de terminar"
        json.dump({"o_que": "ajuste", "pid": 999999}, open(os.path.join(d, "cache", "trabalhando.json"), "w"))
        assert trava.quem(d) is None, "trava de processo morto (computador reiniciou) não pode contar"
        CC.marcar_painel(d, estado="pronto", arquivo="entrega/x.zip", assinatura="1")
        assert json.load(open(os.path.join(d, "painel.json")))["capcut"]["assinatura"] == "1"
    class P_:
        ed = {"legendas": []}
        def edicao(self): return self.ed
    assert CC.serve(P_()) is None, "padrão antigo (amanda, topo-livre) também tem projeto do CapCut"
    P_.ed = {"trechos": []}
    assert CC.serve(P_()) is None
    P_.ed = {}
    assert CC.serve(P_()), "vídeo sem edição montada precisa de frase, não de erro no meio"
    src = (raiz / "capcut.py").read_text(encoding="utf-8")
    assert 'trava.segurar(P.dir, "capcut")' in src and "marcar_painel(P.dir, estado=\"pronto\"" in src, "gerado fora do botão não fica marcado"
    assert 'trava.segurar(P.dir, "ajuste")' in (raiz / "ajuste.py").read_text(encoding="utf-8")
    sv, vh = (raiz / "servidor.py").read_text(encoding="utf-8"), (raiz / "video.html").read_text(encoding="utf-8")
    assert '{"apagado": True}' in sv and "cc.apagado" in vh, "zip apagado deixava o link quebrado"
    assert "espere o projeto do CapCut ficar pronto" in sv and "espere o Salvar e refazer terminar" in sv and "ccLendo" in vh
    # limpeza: o recorte só dela fica (refazer leva ~20 min), o com todo mundo sai; o zip sai depois de um dia
    with tempfile.TemporaryDirectory() as R:
        pd = os.path.join(R, "projetos", "v1")
        for f in ("cache/subject.webm", "cache/subject_todos.webm", "entrega/V1-capcut.zip"):
            os.makedirs(os.path.dirname(os.path.join(pd, f)), exist_ok=True)
            open(os.path.join(pd, f), "w").write("x")
        json.dump({"videos": [{"slug": "v1", "etapa": "entregue"}]}, open(os.path.join(R, "registro.json"), "w"))
        antes = limpar.RAIZ
        limpar.RAIZ = R
        try:
            al = limpar.alvos()
            assert not any(a.endswith("subject.webm") for a in al), "limpeza tirava o recorte dela (20 min pra refazer)"
            assert any(a.endswith("subject_todos.webm") for a in al)
            assert not any(a.endswith("-capcut.zip") for a in al), "zip recém-feito não pode sair"
            os.utime(os.path.join(pd, "entrega/V1-capcut.zip"), (1, 1))
            assert any(a.endswith("-capcut.zip") for a in limpar.alvos()), "zip de mais de um dia ficava pra sempre"
        finally:
            limpar.RAIZ = antes
    assert '"-capcut.zip"' in (raiz / "backup.py").read_text(encoding="utf-8"), "backup levava o zip do CapCut (500 MB)"


@teste("CapCut nos padrões antigos (amanda, topo-livre): corte das fotos, quebra da legenda, peso da fonte (Amanda, 2026-11-12)")
def _():
    import capcut_antigo as CA
    from PIL import Image as _I
    raiz = Path(__file__).parent
    with tempfile.TemporaryDirectory() as d:
        larga, alta = os.path.join(d, "l.png"), os.path.join(d, "a.png")
        _I.new("RGB", (400, 100)).save(larga)
        _I.new("RGB", (100, 400)).save(alta)
        u0, v0, u1, v1 = CA.corte_cover(larga, 200, 100)       # 4:1 num quadro 2:1: metade da largura, altura inteira
        assert (round(u0, 3), v0, round(u1, 3), v1) == (0.25, 0, 0.75, 1), "foto larga: cortava em cima e embaixo (C0290 não; Taste Washing: card achatado)"
        u0, v0, u1, v1 = CA.corte_cover(alta, 100, 200)        # 1:4 num quadro 1:2: largura inteira, metade da altura
        assert (u0, round(v0, 3), u1, round(v1, 3)) == (0, 0.25, 1, 0.75)
        f = CA.fonte(str(raiz.parent / "padroes" / "amanda" / "fontes" / "HelveticaNowDisplay-ExtraBold.ttf"), 40)
        assert CA.quebrar("uma frase bem curta".split(), f, 0, 10_000) == ["uma frase bem curta"]
        ls = CA.quebrar("a gente fala de um assunto que ninguém fala".split(), f, 0, 500, prender=True)
        assert not any(l.split()[-1] in ("de", "um", "que") for l in ls[:-1]), f"conectivo sozinho no fim da linha: {ls}"
        eq = CA.quebrar("a gente fala de um assunto que ninguém fala".split(), f, 0, 600, equilibrar=True)
        gu = CA.quebrar("a gente fala de um assunto que ninguém fala".split(), f, 0, 600)
        assert len(eq) == len(gu) and max(CA.larg(f, l, 0) for l in eq) <= max(CA.larg(f, l, 0) for l in gu) + 0.5
        CA.PASTA_FONTES = d
        try:
            var = str(raiz.parent / "padroes" / "topo-livre" / "fontes" / "TikTokSans-Variable.ttf")
            if os.path.exists(var):
                from fontTools.ttLib import TTFont
                est = CA.estatica(var, 600)
                assert est != var and "fvar" not in TTFont(est), "fonte variável ia pro CapCut no peso 300 (fininha)"
                assert TTFont(est)["OS/2"].usWeightClass in (600, 400) and "600" in TTFont(est)["name"].getDebugName(1)
        finally:
            CA.PASTA_FONTES = None
    g = (raiz / "gerar.py").read_text(encoding="utf-8")
    assert "capcut_antigo.exportar" in g and "nunca quebra a montagem" in g, "o gerar.py dos padrões antigos não grava os dados do CapCut"
    src = (raiz / "capcut.py").read_text(encoding="utf-8")
    assert "capcut_camadas.json" in src and 'LAYJ.get("extras")' in src and "fonte_de(tx.get(\"fonte\"))" in src
    assert "compor_camadas.py" in (raiz / "restaurar.py").read_text(encoding="utf-8"), "remontar padrão antigo chamava o montar_layouts"


def _proj_teste(padrao, extra=None, palavras=None):
    """projeto mínimo numa pasta temporária (projeto.json + transcrição fabricada), sem vídeo"""
    d = tempfile.mkdtemp()
    marcas = sorted(m for m in os.listdir(os.path.join(RAIZ, "marcas")) if os.path.isfile(os.path.join(RAIZ, "marcas", m, "marca.json")))
    p = {"padrao": padrao, "marca": marcas[0], "bruto": "x.mp4"}
    p.update(extra or {})
    json.dump(p, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
    os.makedirs(os.path.join(d, "transcricao"))
    ws = palavras or ("a habilidade mais valiosa hoje é algo que ninguém ensina na escola. "
                      "eu aprendi sozinha com 25 anos e mudou a minha vida inteira.").split()
    W = [{"w": w, "s": round(0.35 * k, 2), "e": round(0.35 * k + 0.3, 2)} for k, w in enumerate(ws)]
    json.dump(W, open(os.path.join(d, "transcricao", "aroll.words.json"), "w", encoding="utf-8"))
    json.dump({}, open(os.path.join(d, "edicao.json"), "w", encoding="utf-8"))
    return d


@teste("padrão basico: os 3 estilos de legenda são do próprio padrão; padrão sem variações não muda (Amanda, 2026-11-13)")
def _():
    from config import Projeto
    if not os.path.isfile(os.path.join(RAIZ, "padroes", "basico", "padrao.json")):
        return
    d = _proj_teste("basico")
    try:
        assert Projeto(d).S["legenda"]["linhas_max"] == 3, "sem escolha, o basico não ficou em blocos com 3 linhas"
        p = json.load(open(os.path.join(d, "projeto.json"), encoding="utf-8")); p["legenda_estilo"] = "simples"
        json.dump(p, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
        L = Projeto(d).S["legenda"]
        assert L["linhas_max"] == 1 and L["linha_inteira"] is True and L["palavras_max"] == 3, "o estilo simples não foi aplicado"
        assert "texto" not in L, "o nome do estilo (pra página) vazou pros valores da legenda"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for nome in ("amanda", "topo-livre", "amanda-dinamico"):
        f = os.path.join(RAIZ, "padroes", nome, "padrao.json")
        if os.path.isfile(f):
            L = json.load(open(f, encoding="utf-8")).get("legenda") or {}
            for k in ("variacoes", "palavra_por_palavra", "palavras_por_linha", "sincronia"):
                assert k not in L, f"{nome} ganhou {k} — os recursos do basico só podem ligar no basico"


@teste("padrão basico: legenda em blocos de até 3 linhas × 3 palavras, com destaques; o acerto pelo volume não roda por cima")
def _():
    import subprocess
    if not os.path.isfile(os.path.join(RAIZ, "padroes", "basico", "padrao.json")):
        return
    d = _proj_teste("basico")
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "legendas.py"), d, "--gravar"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-300:]
        E = json.load(open(os.path.join(d, "edicao.json"), encoding="utf-8"))
        assert E["legendas"] and all(len(l) == 4 for l in E["legendas"]), "legenda do basico sem as linhas e destaques"
        assert E.get("legendas_texto"), "faltou a impressão digital do texto"
        for t, i, j, m in E["legendas"]:
            assert len(m["linhas"]) <= 3 and all(len(ln) <= 3 for ln in m["linhas"]), f"bloco passou de 3×3: {t}"
        assert any(m["destaques"] for *_, m in E["legendas"]), "nenhum destaque escolhido"
        from config import Projeto
        import voz
        W = [{"w": "oi", "s": 1.0, "e": 1.3}]
        assert voz.alinhar(Projeto(d), W) is W, "o voz.alinhar mexeu nas palavras do basico (já vêm do sincronizar.py)"
    finally:
        shutil.rmtree(d, ignore_errors=True)


@teste("prévia das Escolhas: a mesma frase pra todos os padrões, no tempo da fala, longe do título, vídeo de 10 s")
def _():
    import previa_frase as PF
    fala = "E o conteúdo é só um reflexo disso. Acabo me exaltando falando sobre isso, mas é tão bom, né? Quando a gente".split()
    W = [(1.0 + i * 0.35, w) for i, w in enumerate(fala)]
    r = PF.escolher(W, "O conteúdo é só um reflexo")
    assert r, "não escolheu frase"
    ws = [w for _, w in r["palavras"]]
    assert len(ws) >= 8, "frase com menos de 8 palavras"
    assert "reflexo" not in " ".join(ws).lower(), f"a legenda repete o título: {ws}"
    assert abs(r["palavras"][0][0] - PF.ANTES) < 0.01, "o vídeo não começa meio segundo antes da 1ª palavra"
    passo = [round(b[0] - a[0], 2) for a, b in zip(r["palavras"], r["palavras"][1:])]
    assert all(abs(p - 0.35) < 0.01 for p in passo), "os tempos não são os da fala"
    assert r["palavras"][-1][0] - r["palavras"][0][0] <= PF.ATE + 0.01, "a frase passou de ~5 s"
    import re
    f = open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()
    assert re.search(r"SEG_PREVIA = 10\b", f), "o vídeo do celular não tem 10 s"
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "PV_CICLO = 10" in h and "V.previa_frase" in h, "a página não usa a frase e o ciclo de 10 s"
    assert "PV_PASSO" not in h, "a prévia voltou a ter ritmo fixo em vez do tempo da fala"
    assert "window.__phPad !== padraoPL(P)" in h, "trocar de padrão não volta o vídeo do celular pro começo"
    assert "+w.dataset.t1 - 0.32" in h and "+w.dataset.t1 + .2" not in h, "na prévia a legenda volta a sair depois da seguinte entrar (sobreposição)"


@teste("margem direita do texto: acima do coração do Reels vai até a margem simétrica; do coração pra baixo, a dos ícones")
def _():
    import regras
    from config import AREA_SEGURA as A, tela_segura
    assert abs(A["seguro_direita_alto"] - (1 - A["seguro_esquerda"])) < 1e-6, "acima do coração a direita não espelha a esquerda"
    assert regras.direita_texto(A, 0.30) == A["seguro_direita_alto"], "título no alto ficou com a margem dos ícones"
    assert regras.direita_texto(A, 0.70) == A["seguro_direita"], "legenda embaixo passou por cima dos ícones"
    assert regras.direita_texto(A, A["icones_topo"] + 0.001) == A["seguro_direita"], "bloco que encosta no coração ficou largo"
    assert regras.direita_texto(A, None) == A["seguro_direita"]
    # o coração do Reels desenhado ("Ver como no Instagram", 923×2000): centro 50% da altura, ícone de 58 px
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    import re
    m = re.search(r"\[\[([0-9.]+), coracao", h)
    assert m, "não achei o coração no desenho do Reels"
    from config import IG_VIDEO_ALTURA
    topo_coracao = (float(m.group(1)) - 29 / 2000) / IG_VIDEO_ALTURA          # tela 923×2000 -> fração do vídeo
    assert A["icones_topo"] <= topo_coracao, f"icones_topo ({A['icones_topo']}) abaixo do topo do coração ({topo_coracao:.3f})"
    # nenhum padrão muda (regra universal)
    t = tela_segura({"tela": {"seguro_direita_alto": 0.85, "icones_topo": 0.40}})
    assert t["seguro_direita_alto"] == A["seguro_direita_alto"] and t["icones_topo"] == A["icones_topo"], "padrão mudou a margem"
    # título que enche a largura (topo-livre, largura_alvo 0,918) nunca passa da área segura
    lt = regras.largura_titulo_centrado(A, 0.918, 0.30)
    assert abs(lt - (1 - 2 * A["seguro_esquerda"])) < 1e-6, f"título no alto com {lt:.3f} da largura (devia ser a área segura)"
    assert regras.largura_titulo_centrado(A, 0.5, 0.30) == 0.5, "título mais estreito que a área foi alargado"
    assert regras.largura_titulo_centrado(A, 0.918, 0.70) <= 2 * (A["seguro_direita"] - 0.5) + 1e-6, "título baixo passou dos ícones"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'data-alvo="{ALVO_T' in g, "o gerar.py voltou a usar a largura do padrão no título, sem a área segura"


@teste("todo envio/aprovação da página confirma na hora e vai sozinho pra etapa seguinte (Amanda, 2026-11-14)")
def _():
    import re
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for f in ("aprovarPL", "enviarMidias", "aprovarSB", "aprovarPV", "aprovarEN"):
        m = re.search(r"async function " + f + r"\(\)[\s\S]*?\n}", h)
        if f == "aprovarSB" and not m:
            m = re.search(r"async function aprovar[A-Za-z]*\(\)[\s\S]*?storyboard aprovado[\s\S]*?\n}", h)
        assert m, f"não achei a função {f}"
        assert "depoisDeEnviar(" in m.group(0), f"{f} não avança sozinho depois de enviar"


@teste("respiros.py mede as pausas com o tempo da transcrição (s0) no padrão sincronizado pelo tom e move os cards")
def _():
    r = open(os.path.join(AQUI, "respiros.py"), encoding="utf-8").read()
    assert 'w["s"] = w.pop("s0")' in r, "respiros.py volta a medir com o tempo da sincronia (pausas falsas, C0286)"
    assert '"sincronizar.py"' in r, "respiros.py não refaz a sincronia depois de cortar"
    assert '"cards"' in r, "respiros.py não move os cards quando corta (o card fica no tempo errado)"


@teste("card dos padrões sem layouts: foto de formato muito diferente entra inteira (C0286: foto quadrada virou tira)")
def _():
    import regras
    bw, bh = regras.caixa_card(500, 500, 885, 480)
    assert abs(bw - 480) < 1 and abs(bh - 480) < 1, f"foto quadrada no card largo: {bw:.0f}×{bh:.0f}"
    assert regras.caixa_card(1600, 900, 885, 480) == (885, 480), "foto 16:9 no card largo mudou de tamanho"
    bw, bh = regras.caixa_card(900, 1600, 885, 480)
    assert bh <= 480 + 1e-6 and abs(bw / bh - 900 / 1600) < 1e-6, "foto em pé não entrou inteira"


@teste("storyboard dos padrões sem layouts: um cartão por corte e títulos em português claro (C0286)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "if not LAYOUTS and os.path.exists(P.path(\"timeline.json\"))" in sb, "storyboard sem layouts voltou a ignorar os cortes"
    assert "Card . " not in sb, "título técnico (Card . card) voltou pra página"


@teste("espera bonita e trava na hora: cartão com passos e barra; envio marca a espera provisória (Amanda, 2026-11-14)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function cartaoTrabalho(" in h and "trab-passos" in h and "trab-barra" in h, "o cartão de trabalho perdeu os passos ou a barra"
    assert h.count("cartaoTrabalho(") >= 3, "a espera da aba ou a trava não usam o cartão de trabalho"
    assert "provisorio: true" in h, "enviar na página não trava mais a etapa na hora"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'novo.get("trabalhando")' in sv and 'provisorio=True' in sv, "o servidor não guarda a espera provisória"
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert "def passo(" in pn and "--passos" in pn, "painel.py sem passos"


@teste("storyboard: sem avisos falsos nem repetidos (C0286: 3 avisos em todo quadro)")
def _():
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "and curta:" in g, "legenda tapada pela palavra-chave voltou a gerar aviso"
    assert "for x in (a, b)])" in g, "a palavra-chave não conta mais como destaque"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "def _simples(" in sb and "(em {int(tp[0] // 60)}" in sb, "aviso traduzido perdeu o momento (vira o mesmo texto em vários quadros)"
    assert "distribuir_avisos(" in sb and "list(_AV_Q[n])" in sb, "o storyboard não usa mais a regra de um aviso por página"
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert "avisos_com_problema(" in pn, "o painel.py pronto não trava mais aviso repetido"


@teste("preview: padrão sem layouts não chama o montar_layouts (C0286, 2026-11-14)")
def _():
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert 'if (P.S.get("modo") == "narrado" or _COM_LAYOUTS) else ["gerar.py"]' in pv, "o preview.py voltou a montar layouts em padrão que não tem"


@teste("Ajuste fino abre nos padrões sem layouts (C0286 basico, 2026-11-14)")
def _():
    import ajuste
    E = {"duracao": 30, "cards": [{"de": 10, "ate": 14, "arquivo": "img/a.png"}, {"de": 14, "ate": 20, "arquivo": "img/b.mp4"}]}
    tr = ajuste._trechos_simples(None, E, [])
    assert [(t["de"], t["ate"], t["card"]) for t in tr] == [(0, 10, None), (10, 14, 0), (14, 20, 1), (20, 30, None)], tr
    assert tr[2]["midias"][0]["video"] and not tr[0]["midias"]
    z = ajuste._zooms_simples({"duracao": 10, "zoom": {"trechos": [[2, 4]]}})
    assert [(x["de"], x["ate"], x["corte"]) for x in z] == [(0, 2, "sem"), (2, 4, "medio"), (4, 10, "sem")], z
    assert ajuste._layouts({}) == {}
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "return _aplicar_simples(P, rascunho)" in aj and 'if (P.S.get("layouts") or P.S.get("modo") == "narrado") else ["gerar.py"]' in aj
    mv = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    assert "const tl = (window.__timelines || {}).main;\n      if (tl !== tlVisto)" in mv, "a montagem viva voltou a pegar a linha do tempo só uma vez"


@teste("play do Ajuste fino funciona no primeiro clique (Amanda, 2026-11-14)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "pb.dataset.parado !== String(AJparado)" in h, "o ícone do play voltou a ser redesenhado a cada quadro (o clique se perde)"
    assert ".aj-play button svg{width:15px;height:15px;fill:#fff;pointer-events:none}" in h


@teste("Ajuste fino: assistir maior no centro da tela, sem recarregar o vídeo (Amanda, 2026-11-15)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'class="aj-ampliar" onclick="ajGrande(true)"' in h and 'class="aj-fechar-g" onclick="ajGrande(false)"' in h
    g = h[h.index("function ajGrande(on)"):h.index("function ajGrandeTam()")]
    assert "appendChild(m" not in g and "innerHTML" not in g, "a janela grande não pode mover nem recriar o vídeo (ele recarregaria)"
    assert "e.key === 'Escape' && document.querySelector('.aj-meio.aj-grande')" in h
    assert '<span>${fmt(AJdur)}</span><button class="aj-ampliar"' in h, "o botão de ampliar fica na linha do ▶, nunca em cima do vídeo (Amanda, 2026-11-15)"
    assert ".aj-grande .tela{border-radius:14px;overflow:hidden}" not in h, "o cartão grande não pode cortar a barra do Instagram"
    assert "if (document.getElementById('aj-fundo') && typeof ajGrande === 'function') ajGrande(false);" in h


@teste("aprovação na página nunca some: uma gravação do painel por vez (Amanda, 2026-11-15)")
def _():
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    i = sv.index('re.match(r"/api/projeto/([^/]+)/painel$", path)')
    assert "with PAINEL_LOCK:" in sv[i:i + 600], "a gravação do painel pela página voltou a rodar sem trava (uma apaga a outra)"
    assert "PAINEL_LOCK.acquire()" in sv and "PAINEL_LOCK.release()" in sv


@teste("abandonar um vídeo: Lixeira, nunca o bruto nem o editado (Amanda, 2026-11-15)")
def _():
    import abandonar, tempfile, registro
    ab = open(os.path.join(AQUI, "abandonar.py"), encoding="utf-8").read()
    assert "rmtree" not in ab and "os.remove(" not in ab, "abandonar nunca apaga de vez: vai pra Lixeira"
    # a pasta de inserções gravada como "insercoes/C0290" no midias.json é a mesma pasta
    d = tempfile.mkdtemp()
    json.dump({"pasta_insercoes": "insercoes/XYZ"}, open(os.path.join(d, "midias.json"), "w"))
    json.dump({"bruto": "XYZ.MP4"}, open(os.path.join(d, "projeto.json"), "w"))
    os.makedirs(os.path.join(abandonar.RAIZ, "insercoes", "XYZ-teste-abandonar"), exist_ok=True)
    try:
        json.dump({"pasta_insercoes": "insercoes/XYZ-teste-abandonar"}, open(os.path.join(d, "midias.json"), "w"))
        assert abandonar.pasta_insercoes(d).endswith(os.path.join("insercoes", "XYZ-teste-abandonar"))
    finally:
        os.rmdir(os.path.join(abandonar.RAIZ, "insercoes", "XYZ-teste-abandonar"))
    # o abandonado não volta como novo; outro vídeo vivo com o mesmo bruto continua valendo
    r = {"videos": [{"bruto": "a.mp4", "tamanho": 1, "data": "d", "slug": "x", "etapa": "abandonado"},
                    {"bruto": "a.mp4", "tamanho": 1, "data": "d", "slug": "y", "etapa": "preview"}]}
    assert registro.achar(r, {"nome": "a.mp4", "tamanho": 1, "data": "d"})["slug"] == "y"
    assert registro.achar({"videos": r["videos"][:1]}, {"nome": "a.mp4", "tamanho": 1, "data": "d"})["etapa"] == "abandonado"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "/abandonar$" in sv and "/api/abandonados/voltar" in sv
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("async function abandonarVideo")
    assert "confirmar('Abandonar este vídeo?'" in vh[i:i + 2500] and "perigo: true" in vh[i:i + 2500], "abandonar sem a confirmação do sistema"
    assert "trazerDeVolta(" in vh
    assert "Ver o painel" in vh and "Ver a semana completa" in vh, "a gaveta perdeu os atalhos pro painel e pra semana (Amanda, 2026-11-15)"
    i = vh.index("function desenharNav")
    assert "btn-aband" in vh[i:i + 1800], "o Abandonar vídeo saiu do rodapé das etapas"
    assert "#lista a.li:hover .lx" not in vh and "opacity:0" not in vh[vh.index("#lista .lx{"):vh.index("#lista .lx{") + 400], "a lixeira da lista voltou a aparecer só no hover"


@teste("Ajuste fino: letra no mesmo peso do vídeo final (Amanda, 2026-11-14)")
def _():
    mv = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    assert "-webkit-font-smoothing:antialiased" in mv, "a montagem viva voltou a engrossar a letra no Mac"


@teste("a tela ao vivo nunca muda o visual da montagem (Amanda, 2026-11-14)")
def _():
    import re as _re
    mv = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    pode = {"margin", "height", "width", "background", "overflow", "position", "left", "top", "transform", "transformOrigin",
            "visibility", "-webkit-font-smoothing", "-moz-osx-font-smoothing"}
    props = set(_re.findall(r"\.style\.(\w+)\s*=", mv)) - {"cssText"}
    for css in _re.findall(r'cssText\s*=\s*"([^"]*)"', mv):
        props |= {d.split(":")[0].strip() for d in css.split(";") if ":" in d}
    fora = props - pode
    assert not fora, f"a montagem viva mexe no visual ({', '.join(sorted(fora))}): o visual só pode vir da composição"
    for arq in ("gerar.py", "gerar_layouts.py"):
        g = open(os.path.join(AQUI, arq), encoding="utf-8").read()
        assert "-webkit-font-smoothing: antialiased" in g, f"{arq}: a composição perdeu o desenho da letra igual em toda tela"


@teste("Ver como no Instagram = o Instagram de verdade (medido nos prints, 2026-11-14)")
def _():
    from config import IG_CORTE_LADO, IG_VIDEO_ALTURA, AREA_SEGURA as A
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    lado = f"{IG_CORTE_LADO * 100:g}%"; barra = f"{(1 / IG_VIDEO_ALTURA - 1) * 100:.2f}%"
    assert f"clip-path:inset(0 {lado} -{barra} {lado} round 34px)" in h, "o celular não corta as laterais como o Instagram"
    assert f"body.ig .ig-camada{{left:{lado};right:{lado};top:0;bottom:-{barra}}}" in h, "a camada do Instagram não cobre a tela inteira"
    assert f"const VA = {IG_VIDEO_ALTURA};" in h, "o desenho do Instagram não para o vídeo na barra de baixo"
    assert "aspect-ratio:923/2000" not in h, "voltou o quadro esticado (vídeo enchendo a tela inteira, corte de 9%)"
    assert "function igEspaco()" in h, "sem o espaço da barra do Instagram embaixo do quadro"
    # a área segura bate com a tela medida: na tela do celular, a margem esquerda do texto fica dentro do que aparece
    assert A["seguro_esquerda"] > IG_CORTE_LADO and A["seguro_direita_alto"] < 1 - IG_CORTE_LADO
    assert A["midia_esquerda"] > IG_CORTE_LADO and A["midia_direita"] < 1 - IG_CORTE_LADO
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert f".pv .lg{{position:absolute;left:{A['seguro_esquerda'] * 100:g}%;right:{(1 - A['seguro_direita']) * 100:g}%;" in mh, \
        "a legenda da prévia da aba Mídias saiu da área segura"
    pe = open(os.path.join(AQUI, "padroes_escolha.py"), encoding="utf-8").read()
    assert "tela_segura(S)" in pe, "a miniatura dos padrões não usa a área segura"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert sv.count('_ts["seguro_base"] - _ts.get("folga_base_texto", 0)') >= 2, "a prévia das Escolhas não usa o fim do texto da regra"


@teste("tamanho da legenda nas Escolhas: só a proporção, 50% a 150%, a mesma conta em todo lugar (Amanda, 2026-11-14)")
def _():
    import config, glob
    from config import escala_legenda, escalar_legenda, LEGENDA_ESCALA_MIN, LEGENDA_ESCALA_MAX, LEGENDA_ESCALA_PASSO
    assert (LEGENDA_ESCALA_MIN, LEGENDA_ESCALA_MAX, LEGENDA_ESCALA_PASSO) == (0.5, 1.5, 0.1)
    assert [escala_legenda(x) for x in (0.2, 0.5, 0.64, 1, 1.26, 1.5, 3, None, "x")] == [0.5, 0.5, 0.6, 1.0, 1.3, 1.5, 1.5, 1.0, 1.0]
    raiz = os.path.dirname(AQUI)
    for f in glob.glob(os.path.join(raiz, "padroes", "*", "padrao.json")):
        S = json.load(open(f, encoding="utf-8"))
        assert escalar_legenda(S, 1) is S, "tamanho 100% mudou o padrão"
        for k in (0.5, 1.2, 1.5):
            T = escalar_legenda(S, k)
            L0, L1 = S.get("legenda") or {}, T.get("legenda") or {}
            for c in ("tamanho_px", "gigante_px"):
                if isinstance(L0.get(c), (int, float)):
                    assert L1[c] == round(L0[c] * k), (f, c, k)
            if isinstance(L0.get("tamanho_pct_altura"), float):
                assert abs(L1["tamanho_pct_altura"] - L0["tamanho_pct_altura"] * k) < 1e-4
            if isinstance((L0.get("composta") or {}).get("pequena_px"), (int, float)):
                assert L1["composta"]["pequena_px"] == round(L0["composta"]["pequena_px"] * k)
            # só a proporção: o resto do padrão fica igual
            for c in L0:
                if c not in config.LEGENDA_TAMANHOS and c != "composta":
                    assert L1[c] == L0[c], f"{os.path.basename(os.path.dirname(f))}: {c} mudou com o tamanho"
            for parte in ("titulo", "palavras_chave", "textos", "cards", "capa", "tela", "fonte"):
                assert T.get(parte) == S.get(parte), f"o tamanho da legenda mexeu em {parte}"
            assert S == json.load(open(f, encoding="utf-8")), "escalar mudou o padrão original"
    # porta única: o Projeto aplica a escolha do vídeo; a escolha da página vai pro projeto pelo visual_do_plano
    marca = next(os.path.basename(os.path.dirname(m)) for m in glob.glob(os.path.join(raiz, "marcas", "*", "marca.json")))
    with tempfile.TemporaryDirectory() as td:
        for k in (None, 0.7, 1.4):
            pj = {"padrao": "basico", "marca": marca, "titulo": "t", "bruto": "x.mp4"}
            if k: pj["legenda_escala"] = k
            json.dump(pj, open(os.path.join(td, "projeto.json"), "w"))
            P = config.Projeto(td)
            base = json.load(open(os.path.join(raiz, "padroes", "basico", "padrao.json"), encoding="utf-8"))["legenda"]["tamanho_px"]
            assert P.S["legenda"]["tamanho_px"] == round(base * (k or 1)), "o motor não usa o tamanho escolhido"
    import painel
    assert painel.visual_do_plano({"perguntas": [1], "legenda_escala": 1.3})["legenda_escala"] == 1.3
    assert painel.visual_do_plano({"perguntas": [1], "legenda_escala": 1})["legenda_escala"] is None
    assert painel.visual_do_plano({"perguntas": [1], "legenda_escala": 9})["legenda_escala"] == 1.5
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const LEG_MIN = 0.5, LEG_MAX = 1.5, LEG_PASSO = 0.1;" in h, "os limites da página não são os do motor"
    assert "'legenda_estilo', 'v_tamanho'," in h, "o tamanho não está logo abaixo do estilo da legenda"
    assert h.count("escalarL((V.") == 3 and "esc: escLeg(P)," in h, "alguma prévia do celular não usa o tamanho escolhido"
    assert "function tamanhoCard(" in h and "['v_tamanho', `" in h
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'escalar_legenda(_S, g("esc") or 1)' in sv, "a legenda desenhada da prévia não usa o tamanho escolhido"
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "var(--lgk,1)" in mh and "D.leg_escala" in mh, "a prévia da aba Mídias não usa o tamanho escolhido"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert '"legenda": S.get("legenda")' in sb, "o cache dos quadros não muda quando o tamanho muda"


@teste("Escolhas sem piscar: uma escolha troca só o que mudou, o vídeo do celular é o mesmo (Amanda, 2026-11-14)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const refaz = (msg, pop) => { window.__pop = pop; atualizarPL(c, r); mudouPL(msg); };" in h, "cor/fonte/tamanho/movimento voltaram a redesenhar a aba"
    assert "      atualizarPL(c, r);" in h and "c.dataset.versao = ''; abaPlano(c, r);          // redesenha" not in h, "os botões de opção voltaram a redesenhar a aba"
    i = h.index("async function atualizarPL(")
    f = h[i:i + 3600]
    assert "document.getElementById('conteudo')" in f, "a troca não mexe na aba da tela"
    assert "vNovo.replaceWith(vid)" in f and "vNovo.removeAttribute('src')" in f, "o vídeo do celular volta a ser recriado"
    assert "ph-carregando" in f and "document.fonts" in f, "sem o carregando até a legenda nova estar pronta"
    assert "if (zerar) { window.__phT = 0; vid.currentTime = 0; }" in f, "trocar de padrão não volta o vídeo pro começo"
    assert "else if (visual) { const PF = V.previa_frase || [];" in f, "mudar o visual não mostra a legenda nova na hora"
    assert "if (c && c.dataset.aba === 'plano') c.dataset.versao = versao;" in h, "a página se redesenha sozinha depois de gravar"
    assert "body.ig .esc-prev .ph{margin-bottom:calc(17.37% + 18px)!important}" in h, "o botão Ouvir encosta na barra do Instagram"


@teste("avisos: cada aviso uma vez só na página, em qualquer padrão (Amanda, 2026-11-14)")
def _():
    from regras import distribuir_avisos, avisos_com_problema, aviso_tecnico, tempo_aviso
    cortes = [(0, 4), (4, 9), (9, 15), (15, 20)]
    assert tempo_aviso("x (9.28 s) y") == (9.28, 9.28) and tempo_aviso("6 s sem destaque (10.5–16.0 s)") == (10.5, 16.0)
    assert tempo_aviso("caixa do topo 3.20-5.10: vazia") == (3.2, 5.1) and tempo_aviso("legenda comprida") is None
    por, topo = distribuir_avisos(["⚠️ a (9.28 s)", "⚠️ b 2.0–17.0 s", "c sem tempo", "c sem tempo", "⚠️ a (9.28 s)", "d (99.0 s)"], cortes)
    assert por == [["b 2.0–17.0 s"], [], ["a (9.28 s)"], []], por      # intervalo longo: só no quadro em que começa
    assert topo == ["c sem tempo", "d (99.0 s)"], topo                  # sem tempo / fora do vídeo: topo, uma vez
    todos = [x for q in por for x in q] + topo
    assert len(todos) == len(set(todos)), "aviso repetido"
    ms = [{"n": i + 1, "avisos": q} for i, q in enumerate(por)]
    assert avisos_com_problema(ms, topo) == []
    assert avisos_com_problema([{"n": 1, "avisos": ["x"]}, {"n": 2, "avisos": ["x"]}], []), "repetido em 2 quadros não travou"
    assert avisos_com_problema([{"n": 1, "avisos": ["x"]}], ["x"]), "no topo e num quadro não travou"
    assert avisos_com_problema([{"n": 1, "avisos": ["a", "b", "c"]}], []), "excesso de avisos não travou"
    for t in ("trecho B1 sem mídia", "falta M3-sem-fundo.png", "dividir com motor/legendas.py", "legenda com 40 caracteres"):
        assert aviso_tecnico(t), t
    assert not aviso_tecnico("a imagem pode encostar no seu rosto — confiro de novo no preview")


@teste("modo narrado: troca de imagem no começo da palavra, entre 0,4 e 1,5 s, sem buraco (padrão produzido)")
def _():
    from regras import cortes_narrado
    ini = [0.0, 0.3, 0.7, 0.8, 1.6, 2.0, 2.4, 3.1, 3.3, 4.0]
    c = cortes_narrado(ini, 0.0, 4.4)
    assert c[0][0] == 0.0 and c[-1][1] == 4.4, c
    assert all(abs(a - b) < 1e-9 for (_, a), (b, _) in zip(c, c[1:])), "buraco entre trocas"
    assert all(0.4 - 1e-9 <= b - a <= 1.5 + 1e-9 for a, b in c), c
    assert all(b in ini for _, b in c[:-1]), "troca fora do começo de palavra"
    assert cortes_narrado([], 0, 0.3) == [(0, 0.3)]
    c = cortes_narrado([], 0, 3.0)
    assert all(0.4 <= b - a <= 1.5 for a, b in c), c


@teste("modo narrado: legenda junta até 3 palavras e fecha na pontuação")
def _():
    from regras import blocos_legenda
    assert blocos_legenda(["This", "guy", "left", "his", "job"]) == [(0, 2), (3, 4)]
    assert blocos_legenda(["Meet", "Gstaad", "Guy.", "3.2", "million"]) == [(0, 2), (3, 4)]
    assert blocos_legenda(["Constance,", "old", "money,", "everything"]) == [(0, 0), (1, 2), (3, 3)]


@teste("modo narrado: todas as imagens do assunto entram, sem repetir seguida")
def _():
    from regras import distribuir_imagens
    d = distribuir_imagens(7, ["a", "b", "c"])
    assert set(d) == {"a", "b", "c"} and d[0] == "a"
    assert all(x != y for x, y in zip(d, d[1:]))
    assert distribuir_imagens(2, []) == [None, None]


@teste("modo narrado: movimentos medidos na referência e o travadinho de 12 quadros/s")
def _():
    from regras import movimento_narrado, quadro_travado
    MOV = [{"id": "zoom_entrada", "escala": [1.0, 1.13], "duracao_s": 0.5},
           {"id": "deslize", "distancia_pct_largura": 0.035, "duracao_s": 0.75},
           {"id": "aproximacao_lenta", "por_segundo": 0.02}, {"id": "deriva", "por_segundo": 0.04}]
    assert movimento_narrado("zoom_entrada", 0, MOV) == (1.0, 0.0)
    assert abs(movimento_narrado("zoom_entrada", 0.5, MOV)[0] - (1.13 + 0.04 * 0.5)) < 1e-9   # zoom cheio + a deriva que segue
    assert movimento_narrado("zoom_entrada", 0.25, MOV)[0] > 1.1, "zoom de entrada tem que frear no fim"
    for tp in ("deslize_esq", "deslize_dir"):
        for t in (0, 0.3, 0.75, 2):
            s, dx = movimento_narrado(tp, t, MOV)
            assert abs(dx) <= (s - 1) / 2, "a borda da imagem apareceria no deslize"
    assert movimento_narrado("aproximacao_lenta", 1, MOV)[0] > movimento_narrado("aproximacao_lenta", 0, MOV)[0]
    for tp in ("zoom_entrada", "deslize_esq", "aproximacao_lenta"):     # nunca parada (sem movimento o travadinho some)
        for t in (0.3, 0.6, 0.9, 1.2):
            assert movimento_narrado(tp, t + 1 / 12, MOV, 1.4) != movimento_narrado(tp, t, MOV, 1.4), f"{tp} parou em {t} s"
    assert quadro_travado(0.05) == 0 and quadro_travado(0.09) == 1 / 12 and quadro_travado(1.0) == 1.0


@teste("modo narrado: começo em rajada (3 imagens de 0,25 s) e transições espaçadas, fusão só no mesmo assunto")
def _():
    from regras import rajada_abertura, transicoes_narrado
    r, t = rajada_abertura(0, 10)
    assert r == [(0, 0.25), (0.25, 0.5), (0.5, 0.75)] and t == 0.75, (r, t)
    assert rajada_abertura(0, 0.4)[0] == []          # assunto curto: sem rajada
    tr = [{"de": i * 0.75, "ate": (i + 1) * 0.75, "layout": "N1", "assunto": "A" if i < 30 else "B"} for i in range(60)]
    tr[20]["layout"] = "N2"
    x = transicoes_narrado(tr, {"fusao": {"a_cada_s": 15}, "empurrar": {"a_cada_s": 20, "depois_de_s": 5}})
    assert 0 not in x and 20 not in x and 21 not in x, x
    assert all(tr[k]["assunto"] == tr[k - 1]["assunto"] for k, v in x.items() if v == "fusao")
    fs = sorted(tr[k]["de"] for k, v in x.items() if v == "fusao")
    assert fs and all(b - a >= 15 for a, b in zip(fs, fs[1:])), fs
    assert "empurrar" in x.values()


@teste("modo narrado: papel amassadinho neutro no meio (não muda a cor), cantos mais escuros, mais lento que as imagens")
def _():
    import json, numpy as np
    import montar_narrado as MN
    im = np.asarray(MN.textura_papel_overlay(100, {}, 270, 480), float)
    meio, canto = im[200:280, 100:170].mean(), im[:40, :40].mean()
    assert abs(meio - 128) < 8, f"o meio da textura tem que ser neutro (128) pra não mudar a cor: {meio:.1f}"
    assert canto < meio - 3, "os cantos têm que escurecer (vinheta da referência)"
    S = json.load(open(os.path.join(RAIZ, "padroes", "produzido", "padrao.json"), encoding="utf-8"))
    assert S["papel"]["troca_por_segundo"] < S["travado"]["fps_efetivo"], "o papel troca mais devagar que as imagens"


@teste("trabalho por trás sem travar: a página diz o que o Claude faz enquanto ela escolhe (Amanda, 2026-11-16)")
def _():
    import json, tempfile
    import painel
    d = tempfile.mkdtemp()
    painel.fundo(d, "transcrevendo e cortando o seu vídeo", "uns 5 min")
    assert json.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))["fundo"]["texto"].startswith("transcrevendo")
    painel.fundo(d, "")
    assert "fundo" not in json.load(open(os.path.join(d, "painel.json"), encoding="utf-8")), "o aviso tem que sair quando termina"
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "esc-fundo" in h and "eu.fundo" in h, "a aba Escolhas e a pílula têm que mostrar o trabalho por trás"
    assert '"fundo": pn.get("fundo")' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    pv = open(os.path.join(AQUI, "previa_narrado.py"), encoding="utf-8").read()
    assert "biblioteca_midias" not in pv, "a prévia do padrão narrado usa só imagens deste vídeo, nunca a biblioteca"


@teste("nada de outro vídeo num vídeo novo: biblioteca só com o pedido dela (Amanda, 2026-11-16)")
def _():
    import subprocess
    r = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "biblioteca_midias.py"), "buscar", "projetos/x", "tema"],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "PARADO" in (r.stderr + r.stdout), "a biblioteca não pode ser usada sem --ela-pediu"
    for f in ("previa_narrado.py", "midias_quadros.py", "filtros.py", "padroes_escolha.py"):
        assert "biblioteca_midias" not in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} não pode puxar imagem de outro vídeo"


@teste("aba Mídias: os lugares ficam na ordem do vídeo (Amanda, 2026-11-16)")
def _():
    assert 'D["lugares"] = sorted(' in open(os.path.join(AQUI, "midias_miniaturas.py"), encoding="utf-8").read()


@teste("storyboard com mais de 100 quadros: cada quadro no seu lugar (alex-cooper-video, 2026-11-16)")
def _():
    from regras import ordem_quadros
    nomes = [f"frame-{i:02d}-at-{i}.0s.png" for i in range(103)] + ["contact-sheet.jpg"]
    import random; random.shuffle(nomes)
    o = ordem_quadros(nomes)
    assert [int(x.split("-")[1]) for x in o] == list(range(103)), o[:15]


@teste("modo narrado: lugares da aba Mídias de no máximo 3 s, sem buraco (Amanda, 2026-11-16)")
def _():
    from regras import agrupar_lugares, cortes_narrado
    cs = cortes_narrado([x * 0.37 for x in range(60)], 0.0, 14.0)
    gs = agrupar_lugares(cs, 3.0)
    assert all(g[-1][1] - g[0][0] <= 3.0 + 1e-6 for g in gs), [(g[0][0], g[-1][1]) for g in gs]
    assert [c for g in gs for c in g] == cs, "nenhuma troca pode sumir ou mudar de ordem"
    assert len(gs) >= 5


@teste("toda remontagem usa a porta única conforme o padrão; o narrado nunca cai no montar_layouts (2026-11-16)")
def _():
    from config import passos_montagem
    assert passos_montagem({"modo": "narrado", "layouts": {}}, {"trechos": []})[:2] == ["narrado.py", "montar_narrado.py"]
    assert passos_montagem({"layouts": {"bases": []}}, {"trechos": []})[0] == "montar_layouts.py"
    assert passos_montagem({}, {})[0] == "compor_camadas.py"
    for f in ("preview.py", "ajuste.py", "conferir_video.py", "restaurar.py"):
        assert "passos_montagem" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} tem que remontar pela porta única"


@teste("Ajuste fino no padrão narrado: imagem trocada num quadro vira midias_fixas e não se perde (2026-11-16)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'E["midias_fixas"] = fx' in aj and "esc_antes" in aj
    nr = open(os.path.join(AQUI, "narrado.py"), encoding="utf-8").read()
    assert "fixas.get(round(a, 2), f)" in nr, "o narrado.py tem que respeitar a imagem fixada num quadro"


# a conferência fica SEMPRE no fim do arquivo: teste escrito depois dela roda, mas a falha não aparece
if __name__ == "__main__":
    hook = "--hook" in sys.argv
    if FALHAS:
        msg = "TESTE DAS REGRAS FALHOU (motor/testar.py) — consertar antes de seguir:\n" + "\n".join("  ✗ " + f for f in FALHAS)
        print(msg, file=sys.stderr)
        sys.exit(2 if hook else 1)
    os.makedirs(os.path.dirname(MARCA), exist_ok=True)
    open(MARCA, "w").write(time.strftime("%Y-%m-%d %H:%M"))
    if not hook:
        print("teste das regras: tudo certo ✓")
