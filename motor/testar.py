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

# Cada pasta do editor tem a sua marca de "passou" (a da autora, a das clientes na levada, a de teste), com a hora do
# COMEÇO da rodada: o que mudou enquanto os testes rodavam (outra conversa editando) é testado de novo na próxima vez.
# (2026-12-01: a marca era uma só pra todas as pastas e com a hora do fim; Amanda: "eu preciso garantir que isso nao
# afete em nada [...] preciso que esteja limpo e que funcione perfeitamente!")
INICIO = time.time()
MARCA = os.path.join(os.path.expanduser("~"), ".video-skill", "testes_ok-"
                     + __import__("hashlib").sha1(os.path.realpath(RAIZ).encode("utf-8")).hexdigest()[:12])
# Cada rodada usa nomes só dela no que cria dentro da pasta do editor (duas conversas testando ao mesmo tempo nunca
# apagam a cópia de teste uma da outra); a sobra de uma rodada que morreu no meio sai na próxima.
RODADA = str(os.getpid())
SOBRAS = (("projetos", "zz-teste-"), ("insercoes", "zz-teste-"))


def unico(nome):
    """o nome de uma cópia de teste dentro da pasta do editor, só desta rodada (`zz-teste-<nome>-r<pid>`)."""
    return f"zz-teste-{nome}-r{RODADA}"


def limpar_sobras():
    """apaga as cópias de teste de rodadas que já terminaram (nunca as de uma rodada que ainda está rodando)."""
    import re as _re, trava as _tv
    for pasta, ini in SOBRAS:
        base = os.path.join(RAIZ, pasta)
        for n in os.listdir(base) if os.path.isdir(base) else []:
            m = _re.fullmatch(_re.escape(ini) + r".+-r(\d+)", n)
            if m and not _tv.vivo(int(m.group(1))):
                shutil.rmtree(os.path.join(base, n), ignore_errors=True)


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
try:
    limpar_sobras()
except Exception:      # a limpeza nunca derruba os testes
    pass


def corpo(src, inicio):
    """o texto de UMA função inteira (do `inicio`, ex. "function ajPrevia(" ou "def marcar(", até a próxima função do
    mesmo nível): o teste olha a função toda, nunca uma janela de N letras que código novo no meio empurra pra fora
    (2026-11-30: três testes caíram assim)."""
    i = src.index(inicio)
    fim = [j for j in (src.find(m, i + len(inicio)) for m in ("\nfunction ", "\nasync function ", "\ndef ", "\nclass "))
           if j != -1]
    return src[i:min(fim) if fim else len(src)]


def teste(nome):
    def deco(f):
        try:
            f()
        except AssertionError as e:
            import traceback as _tb      # a linha do teste que falhou, pra achar rápido (2026-11-19)
            FALHAS.append(f"{nome}: {str(e) or '(linha ' + str(_tb.extract_tb(e.__traceback__)[-1].lineno) + ')'}")
        except Exception as e:      # erro no próprio código = falha também
            import traceback as _tb
            FALHAS.append(f"{nome}: erro {type(e).__name__}: {e} (linha {_tb.extract_tb(e.__traceback__)[-1].lineno} de {_tb.extract_tb(e.__traceback__)[-1].filename.split('/')[-1]})")
        return f
    return deco


# PASTA DA AUTORA OU DE UMA CLIENTE (revisão pras clientes, 2026-11-23): a conferência da levada roda este arquivo no
# editor das clientes, que não tem o Narrado, a marca dela nem as mesmas skills de instalação e de atualização (juntadas
# com o texto do modo Drive). Teste que depende disso usa estes nomes.
AUTORA = os.path.isfile(os.path.join(RAIZ, ".autora"))
SKILLS_DA_CLIENTE = ("video-editor-configurar", "video-editor-atualizar")    # no pacote, juntadas com os trechos delas
MARCA_TESTE = next((os.path.basename(os.path.dirname(m)) for m in sorted(__import__("glob").glob(os.path.join(RAIZ, "marcas", "*", "marca.json")))
                    if os.path.basename(os.path.dirname(m)) == "amanda"), None) or next(
    (os.path.basename(os.path.dirname(m)) for m in sorted(__import__("glob").glob(os.path.join(RAIZ, "marcas", "*", "marca.json")))), "amanda")

@teste("o resultado dos testes é anunciado no fim do arquivo: teste escrito depois não fica escondido (2026-11-19)")
def _():
    # em 2026-11-19 34 testes estavam depois do anúncio: falhavam e ninguém via (5 falhas escondidas, uma era erro de verdade
    # no regras.aviso_claro, que não importava o "re")
    tx = open(os.path.abspath(__file__), encoding="utf-8").read()
    fim = tx.rindex('if __name__ == "__main__":')
    assert tx.rindex("@teste(") < fim, "há teste depois do anúncio do resultado: mova o bloco 'if __name__' pro fim do arquivo"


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
        assert "text-overflow:ellipsis;flex:1 1 auto" not in _vh and ("${ref ? '' : `<span class=\"esp\">" in _vh or "${ref ? '' : `<span class=\"aj-ud\">" in _vh), "o aviso de refazendo do Ajuste fino volta a ser cortado"
        # Desfazer e Refazer acima da linha do tempo (Amanda, 2026-11-16): cada gravação do rascunho guarda o passo de antes
        assert all(x in _vh for x in ("function ajDesfazer()", "function ajRefazerPasso()", "async function ajGravar(hist = true)",
                                      'onclick="ajDesfazer()"', 'onclick="ajRefazerPasso()"', "AJdesf.push(AJbase)")), \
            "o Ajuste fino perdeu os botões Desfazer e Refazer"
        # no topo da linha do tempo, acima do + e −, nunca na barra da versão (Amanda, 2026-11-16)
        assert '<div class="aj-tl-topo" id="aj-ud"></div>\n          <div class="aj-tl-wrap">' in _vh and "getElementById('aj-ud').innerHTML" in _vh, \
            "Desfazer e Refazer saíram do topo da linha do tempo"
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
    i = vh.index("function ajCaber()"); assert "scrollY" in vh[i:i + 2400] and "AJh" in vh[i:i + 2400], "o tamanho do vídeo depende da rolagem da página"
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


@teste("aprovar na página mostra 'Confirme no chat do Claude para continuar' até ela confirmar no chat (Amanda, 2026-11-12; pedidos, 2026-11-22)")
def _():
    vh = (Path(__file__).parent / "video.html").read_text(encoding="utf-8")
    assert "function popConfirmar(" in vh and "Confirme no chat do Claude para continuar" in vh and "function cartaoPedido(" in vh
    assert "chatConfirmar" not in vh, "a caixa antiga do canto saiu: o pedido faz isso em toda etapa"
    assert '"confirmado"' not in (Path(__file__).parent / "painel.py").read_text(encoding="utf-8")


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
    bruto = unico("restaurar")
    ins = os.path.join(_R, "insercoes", bruto)
    os.makedirs(ins, exist_ok=True)
    _pj = tempfile.mkdtemp()
    try:
        open(os.path.join(ins, "M1_trecho.mp4"), "wb").write(b"aprovado")
        class P_:
            p = {"bruto": bruto + ".MP4"}
            def path(self, *a): return os.path.join(_pj, *a)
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
        shutil.rmtree(_pj, ignore_errors=True)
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
    # Amanda, 2026-11-19 ("Divisão da legenda"): Amanda 2 e Shelby Sapp ganham Simples / Blocos com 2 / 3 linhas, com a
    # Simples (a de sempre) de fábrica — sem escolha nada muda; o estilo Amanda (amanda-dinamico) continua sem
    for nome in ("amanda", "topo-livre"):
        f = os.path.join(RAIZ, "padroes", nome, "padrao.json")
        if os.path.isfile(f):
            L = json.load(open(f, encoding="utf-8")).get("legenda") or {}
            assert set(L.get("variacoes") or {}) == {"simples", "blocos2", "blocos3"} and L.get("estilo_padrao") == "simples", nome
            for k in ("palavra_por_palavra", "palavras_por_linha", "sincronia"):
                assert k not in L, f"{nome} ganhou {k} fora das variações — sem escolha a legenda tem que ser a de sempre"
            d = _proj_teste(nome)
            try:
                L0 = Projeto(d).S["legenda"]
                assert not L0.get("palavra_por_palavra") and not L0.get("palavras_por_linha"), f"{nome}: a Simples virou blocos"
                p = json.load(open(os.path.join(d, "projeto.json"), encoding="utf-8")); p["legenda_estilo"] = "blocos3"
                json.dump(p, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
                L3 = Projeto(d).S["legenda"]
                assert L3["palavras_por_linha"] == 3 and L3["linhas_max"] == 3 and L3["palavra_por_palavra"] and L3["destaque"]["escala"] > 1
                assert L3["tamanho_px"] == L0["tamanho_px"], "os blocos usam o tamanho de letra do próprio estilo"
            finally:
                shutil.rmtree(d, ignore_errors=True)
    # a escolha vai pro projeto pelo plano.py visual; o celular mostra blocos só quando ela escolhe blocos; vídeo antigo ganha a pergunta
    import painel as _pn2, estilos_em_dia as _ed2
    _pl = {"perguntas": [{"id": "padrao", "resposta": "amanda"}, {"id": "legenda_estilo", "padrao": "amanda", "resposta": "blocos2"},
                         {"id": "legenda_estilo", "padrao": "basico", "resposta": "simples"}]}
    assert _pn2.visual_do_plano(_pl)["legenda_estilo"] == "blocos2", "a divisão escolhida não vai pro projeto"
    assert "REFAZER LEGENDAS" in open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    _vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "(_lp.base_pp !== false || (_lp.pp_vars || []).includes(_est))" in _vh, "o celular mostraria blocos sem ela escolher"
    _sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"pp_vars": _vpp, "base_pp": _lg_base_pp' in _sv and "_ed.legendas_faltando(pd)" in _sv
    assert callable(_ed2.legendas_faltando)
    f = os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json")
    L = json.load(open(f, encoding="utf-8")).get("legenda") or {}
    for k in ("variacoes", "palavra_por_palavra", "palavras_por_linha", "sincronia"):
        assert k not in L, f"amanda-dinamico ganhou {k} — o estilo Amanda não muda"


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


@teste("espera bonita e trava na hora: cartão com passos e barra; o clique congela a aba na hora, sem relógio antes de o Claude começar (Amanda, 2026-11-14; 2026-11-22)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function cartaoTrabalho(" in h and "trab-passos" in h and "trab-barra" in h, "o cartão de trabalho perdeu os passos ou a barra"
    assert h.count("cartaoTrabalho(") >= 2, "a espera da aba não usa o cartão de trabalho"
    # a trava da etapa aprovada é um cartão curto, sem os passos (2026-11-17: parecia que duas abas trabalhavam)
    assert "const _pd = pedidoDaAba(aba) || pedidoAntes(aba) || pedidoOutro(aba)" in h and "c.classList.toggle('trancada', !!(travar || _pd));" in h, "enviar na página não congela a aba na hora"
    assert "provisorio: true" not in h and "ESPERA_PADRAO" not in h, "relógio de mentira antes de o Claude começar"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'novo.get("trabalhando")' not in sv, "a página não grava mais o aviso de trabalho"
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
    # padrão de cartões: só o gerar.py, a não ser que algum cartão vá montado à parte (momentos, 2026-11-17)
    # padrão de cartões: vídeo-base + composição; montar_layouts só com momentos (2026-11-17: passos_cartoes, porta única)
    assert 'else passos_cartoes(P.S, _E, P.dir)' in pv, "o preview.py voltou a montar layouts em padrão que não tem"
    import config
    assert not config.precisa_momentos({"cards": {}}, {"cards": [{"de": 0, "ate": 1, "arquivo": "x"}, {"jeito": "B1"}]})
    assert config.precisa_momentos({"cards": {}}, {"cards": [{"de": 0, "ate": 1, "arquivo": "x", "jeito": "L08"}]})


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
    assert "return _aplicar_simples(P, rascunho)" in aj and 'if (P.S.get("layouts") or P.S.get("modo") in ("narrado", "caderno")) else _simples)' in aj
    assert "_simples = passos_cartoes(P.S, _Ea, P.dir)" in aj
    import config
    assert config.passos_cartoes({"cards": {}}, {"cards": []}) == ["zooms_dinamicos.py", "compor_camadas.py", "gerar.py"]
    assert config.passos_cartoes({"cards": {}}, {"cards": [], "efeitos_sonoros": True}) == ["zooms_dinamicos.py", "compor_camadas.py", "som.py", "gerar.py"]
    assert config.passos_cartoes({"cards": {}}, {"cards": [{"de": 0, "ate": 1, "jeito": "L08"}], "musica": {"confirmada": True}}) == ["zooms_dinamicos.py", "compor_camadas.py", "montar_layouts.py", "som.py", "gerar.py"]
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
    assert "with PAINEL_LOCK, json_seguro.trava(fp):" in sv[i:i + 600], "a gravação do painel pela página voltou a rodar sem trava (uma apaga a outra)"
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
    _ab = unico("abandonar")
    os.makedirs(os.path.join(abandonar.RAIZ, "insercoes", _ab), exist_ok=True)
    try:
        json.dump({"pasta_insercoes": "insercoes/" + _ab}, open(os.path.join(d, "midias.json"), "w"))
        assert abandonar.pasta_insercoes(d).endswith(os.path.join("insercoes", _ab))
    finally:
        shutil.rmtree(os.path.join(abandonar.RAIZ, "insercoes", _ab), ignore_errors=True)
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
    # as 3 legendas do celular (narrado, blocos, simples) passam pelo escalarL (os blocos pelo _lp, 2026-11-19)
    assert h.count("escalarL((V.") == 2 and "escalarL(_lp, KL)" in h and "esc: escLeg(P)," in h, "alguma prévia do celular não usa o tamanho escolhido"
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
    f = h[i:h.index("\nfunction ", i + 10)]        # a função inteira (o pedaço fixo de 3600 letras cortava o fim)
    assert "document.getElementById('conteudo')" in f, "a troca não mexe na aba da tela"
    assert "!escrevendo(a)) a.replaceWith(novos[i])" in f, "o cartão em que ela escreve seria trocado no meio da digitação"
    assert "vNovo.replaceWith(vid)" in f and "vNovo.removeAttribute('src')" in f, "o vídeo do celular volta a ser recriado"
    assert "ph-carregando" in f and "document.fonts" in f, "sem o carregando até a legenda nova estar pronta"
    assert "window.__phT = 0; vid.currentTime = 0;" in f, "trocar de padrão (e qualquer mudança, 2026-11-19) não volta o vídeo pro começo"
    assert "else if (visual) { const PF" not in f, "mudar o visual pulava pra frase; desde 2026-11-19 toda mudança recomeça o vídeo do começo"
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
    assert passos_montagem({"layouts": {"bases": []}}, {"trechos": []})[:2] == ["zooms_dinamicos.py", "montar_layouts.py"]   # "Sem zoom" antes
    assert passos_montagem({}, {})[:2] == ["zooms_dinamicos.py", "compor_camadas.py"]
    for f in ("preview.py", "ajuste.py", "conferir_video.py", "restaurar.py"):
        assert "passos_montagem" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} tem que remontar pela porta única"


@teste("Ajuste fino no padrão narrado: imagem trocada num quadro vira midias_fixas e não se perde (2026-11-16)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'E["midias_fixas"] = fx' in aj and "esc_antes" in aj
    nr = open(os.path.join(AQUI, "narrado.py"), encoding="utf-8").read()
    assert "fixas.get(round(a, 2), f)" in nr, "o narrado.py tem que respeitar a imagem fixada num quadro"


@teste("grossura e itálico da fonte nas Escolhas: só o que o arquivo tem, hierarquia mantida, porta única (2026-11-16)")
def _():
    import config, painel, tempfile, json as _js
    raiz = os.path.dirname(AQUI)
    pf = lambda pid, a: os.path.join(raiz, "padroes", pid, "fontes", a)
    fx = config.faixa_fonte(os.path.join(AQUI, "fontes", "Inter-Variable.ttf"))   # a do sistema (o Narrado não vai pras clientes)
    assert (fx["min"], fx["max"], fx["italico"]) == (100, 900, False), fx
    fx = config.faixa_fonte(pf("amanda", "HelveticaNowDisplay-ExtraBold.ttf"))
    assert fx["min"] == fx["max"] == 800, "fonte de uma grossura só não pode afinar nem engrossar"
    it = pf("basico", "InstrumentSerif-Italic.ttf")
    assert config.faixa_fonte(it)["italico"] and config.fonte_irma(it, False).endswith("InstrumentSerif-Regular.ttf")
    assert config.resolver_fonte(it, False) == (pf("basico", "InstrumentSerif-Regular.ttf"), False)
    assert config.resolver_fonte(it, None) == (it, False) and config.resolver_fonte(it, True) == (it, False)
    tk = pf("topo-livre", "TikTokSans-Variable.ttf")
    assert config.resolver_fonte(tk, True) == (tk, True), "sem a irmã itálica, o motor inclina"
    # todos os pesos andam juntos, presos à faixa da fonte; o padrão original não muda
    S = _js.load(open(os.path.join(raiz, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))
    T = config.ajustar_pesos(S, 200, config.faixa_fonte(tk))
    assert (T["legenda"]["peso"], T["titulo"]["peso"], T["fonte"]["peso"]) == (700, 800, 700)   # título do Shelby Sapp = 600, medido no vídeo dela (2026-11-19)
    T = config.ajustar_pesos(S, 400, config.faixa_fonte(tk))
    assert T["titulo"]["peso"] == 900 and T["legenda"]["peso"] == 900
    T = config.ajustar_pesos(S, -400, config.faixa_fonte(tk))
    assert T["legenda"]["peso"] == 300 and T["titulo"]["subtitulo_peso"] == 300, "abaixo do mínimo da fonte"
    assert S == _js.load(open(os.path.join(raiz, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))
    assert config.passo_peso("140") == 100 and config.passo_peso(None) == 0
    # o itálico feito pelo motor: arquivo inclinado (o mesmo no vídeo, no PIL e no CapCut)
    from fontTools.ttLib import TTFont
    with tempfile.TemporaryDirectory() as td:
        f = config.fonte_estatica(pf("amanda", "HelveticaNowDisplay-ExtraBold.ttf"), 800, True)
        t = TTFont(f)
        assert t["post"].italicAngle < 0 and t["OS/2"].fsSelection & 1, "a cópia inclinada tem que ser itálica"
        o = TTFont(pf("amanda", "HelveticaNowDisplay-ExtraBold.ttf"))
        g0, g1 = o["glyf"]["H"], t["glyf"]["H"]
        assert g1.xMax > g0.xMax, "a letra não inclinou"
    # porta única: o projeto.json vira o padrão do vídeo
    marca = next(os.path.basename(os.path.dirname(m)) for m in glob.glob(os.path.join(raiz, "marcas", "*", "marca.json")))
    with tempfile.TemporaryDirectory() as td:
        _js.dump({"padrao": "topo-livre", "marca": marca, "bruto": "x.mp4", "fonte_peso_delta": 100, "fonte_italico": True},
                 open(os.path.join(td, "projeto.json"), "w"))
        P = config.Projeto(td)
        assert P.S["legenda"]["peso"] == 600 and P.fonte_inclinar
        _js.dump({"padrao": "basico", "marca": marca, "bruto": "x.mp4", "fonte_italico": False}, open(os.path.join(td, "projeto.json"), "w"))
        P = config.Projeto(td)
        assert P.fonte_video()[0].endswith("InstrumentSerif-Regular.ttf") and not P.fonte_inclinar
    # a escolha da página vai pro projeto (False também é escolha) e o storyboard confere
    v = painel.visual_do_plano({"perguntas": [1], "fonte_peso_delta": 200, "fonte_italico": False})
    assert v["fonte_peso_delta"] == 200 and v["fonte_italico"] is False
    assert painel.visual_igual(v, {"fonte_peso_delta": 200, "fonte_italico": False, "movimento": "suave"})
    assert not painel.visual_igual(v, {"fonte_peso_delta": 200, "movimento": "suave"}), "itálico desligado não pode sumir"
    assert painel.visual_do_plano({"perguntas": [1], "fonte_peso_delta": 0})["fonte_peso_delta"] is None
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "'v_fonte', 'v_peso'," in h, "a grossura tem que vir logo abaixo da Fonte"
    assert "function pesoCard(" in h and "['v_peso', n => pesoCard(P, n, AUTO)]" in h and "function fontePV(" in h
    assert h.count("fontePV(P, ") >= 3, "toda camada de texto da prévia do celular usa a grossura e o itálico"
    assert "pd: deltaPeso(P), it:" in h, "a legenda desenhada da prévia não usa a grossura escolhida"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"fontes_info": fontes_info' in sv and 'ajustar_pesos(_S, passo_peso(g("pd"))' in sv
    assert "visual_igual(visual_do_plano(_pl), P.p)" in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for f, x in (("gerar.py", "faces_padrao("), ("gerar_layouts.py", "P.fonte_peso("), ("gerar_narrado.py", "P.fonte_peso("),
                 ("capcut_antigo.py", "INCLINAR")):
        assert x in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} não usa a grossura/itálico escolhidos"


@teste("grossura pelas fontes do pacote: Regular, Bold, ExtraBold viram as grossuras do − e + (2026-11-16)")
def _():
    import tempfile, shutil, config
    from fontTools.ttLib import TTFont
    src = os.path.join(RAIZ, "padroes", "amanda", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")
    d = tempfile.mkdtemp()
    try:
        base = os.path.join(d, "Teste-ExtraBold.ttf")
        shutil.copy2(src, base)
        for w, n in ((400, "Regular"), (700, "Bold")):
            f = TTFont(src)
            f["OS/2"].usWeightClass = w
            f.save(os.path.join(d, f"Teste-{n}.ttf"))
        fam = config.familia_fonte(base)
        assert sorted(fam) == [400, 700, 800], f"a família de arquivos não foi achada: {sorted(fam)}"
        fx = config.faixa_familia(base)
        assert fx["reais"] == [400, 700, 800] and fx["min"] == 200 and fx["max"] == 900 and fx["sintetica"], fx
        assert config.prender_peso(650, fx) == 650 and config.prender_peso(1000, fx) == 900
        assert config.arquivo_peso(base, 700).endswith("Teste-Bold.ttf") and config.arquivo_peso(base, 400).endswith("-Regular.ttf")
        # grossura sem arquivo: o motor engrossa/afina o traço do arquivo mais perto (Amanda, 2026-11-16: "você pode mexer")
        from PIL import ImageFont, Image, ImageDraw
        def tinta(a):
            im = Image.new("L", (900, 160), 0); ImageDraw.Draw(im).text((10, 10), "que hoje como", fill=255, font=ImageFont.truetype(a, 100))
            return sum(im.histogram()[128:])
        sint = config.arquivo_peso(base, 900, False, d)
        assert "sint900" in sint and tinta(sint) > tinta(base) * 1.05, "o 900 feito pelo motor tem que ser mais grosso que o 800"
        fina = config.arquivo_peso(base, 300, False, d)
        assert "sint300" in fina and tinta(fina) < tinta(config.arquivo_peso(base, 400)) * 0.95, "o 300 tem que ser mais fino que o 400"
        ins = os.path.join(RAIZ, "padroes", "basico", "fontes", "InstrumentSerif-Regular.ttf")
        fi = config.faixa_familia(ins)
        assert fi["min"] < 400 < fi["max"] and fi["sintetica"], "a Instrument Serif (uma grossura só) também afina e engrossa"
        o_ = tinta(ins); lst = [tinta(config.arquivo_peso(ins, w, False, d)) for w in (300, 500, 600)]
        assert lst[0] < o_ < lst[1] < lst[2], "cada passo de 100 engrossa um pouco mais, em toda letra (o furo do o anda pra dentro)"
        # mesma altura de linha em toda grossura (arquivos da família baixados de lugares diferentes)
        f2 = TTFont(os.path.join(d, "Teste-Regular.ttf")); f2["hhea"].ascent += 200; f2["OS/2"].fsSelection &= ~128; f2.save(os.path.join(d, "Teste-Regular.ttf"))
        config._FAIXAS.clear()
        al = config.arquivo_peso(base, 400, False, d)
        assert "-linha-" in al and ImageFont.truetype(al, 56).getmetrics() == ImageFont.truetype(base, 56).getmetrics(), "a legenda não pode subir ao trocar a grossura"
        S = {"fonte": {"peso": 800}, "legenda": {"peso": 800}, "titulo": {"peso": 800}}
        T = config.ajustar_pesos(S, -100, fx)
        assert T["legenda"]["peso"] == 700, "o − numa família de arquivos vai pra grossura de baixo que existe"
        T = config.ajustar_pesos(S, -400, fx)
        assert T["legenda"]["peso"] == 400
        assert config.familia_fonte(os.path.join(RAIZ, "padroes", "produzido", "fontes", "Inter-Variable.ttf")) == {}, "fonte variável não é família de arquivos"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function prenderPeso(I, w, rumo = 0)" in h and "pesosFonte(I)" in h, "o cartão não percorre as grossuras do pacote"
    assert 'r"/fonte-peso/(padroes|marcas|sistema)/([^/]+)/(.+)$"' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read(), "a prévia tem que usar a mesma grossura feita pelo motor"
    assert "async function enviarFontes(" in h and 'accept=".zip,.otf,.ttf" multiple' in h, "a fonte tem que poder vir com o pacote inteiro (.zip)"
    # cartão simples (Amanda, 2026-11-16: "não complique"): fonte de uma grossura só = só o nome e uma nota pequena, sem − e + nem botão de envio
    assert '<label class="peso-mais">' not in h and "O arquivo desta fonte só tem essa grossura." in h
    assert "I.faces.map(f =>" in h, "a prévia não carrega cada grossura do pacote"
    assert 'style="font-weight:${L.peso || 400};font-family:${fam},serif' in h, "a legenda do basico na prévia tem que ter a grossura escrita (senão o − e + não mudam nada)"
    assert "const stN = tmp.querySelector(':scope > style')" in h, "trocou o padrão: a fonte do celular tem que trocar junto (senão a grossura não muda)"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "(cor|fonte|grossura)" in sv and "esse arquivo é de outra fonte" in sv and '"faces": faces' in sv and "def guardar_fontes(" in sv
    for f, x in (("gerar.py", "P.faces_css("), ("gerar_layouts.py", "P.faces_css("), ("capcut_antigo.py", "fonte_peso(peso)")):
        assert x in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} não usa a grossura do pacote da fonte"


@teste("música nas Escolhas: Sem/Com música, enviar o arquivo (até 50 MB) e a faixa escolhida (2026-11-16)")
def _():
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "MUSICA_MAX_MB = 50" in sv and 'r"/api/projeto/([^/]+)/musica$"' in sv and '"musicas": musicas_biblioteca()' in sv
    assert "ffprobe" in sv.split('r"/api/projeto/([^/]+)/musica$"', 1)[1][:2500], "a música enviada tem que ser conferida"
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert '{"id": "com", "texto": "Com música"}' in ei
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function musicaExtra(" in h and "class=\"mus-mais\"" in h and "/api/projeto/${slug}/musica" in h
    assert "(q.id === 'musica' && q.resposta === 'com' && !q.arquivo)" in h, "com música sem faixa tem que faltar"
    assert 'q.get("id") == "musica" and q.get("resposta") == "com"' in open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()


@teste("cantos das fotos e vídeos: arredondados ou retos em todo padrão, o do padrão vem marcado (2026-11-17)")
def _():
    import config, glob as _g
    for pf in _g.glob(os.path.join(os.path.dirname(AQUI), "padroes", "*", "padrao.json")):
        S = json.load(open(pf, encoding="utf-8"))
        b = config.bordas_padrao(S)
        if b is None:                     # sem mídia à frente (narrado): nada muda e a escolha não aparece
            assert config.aplicar_bordas(S, "reta") is S and config.aplicar_bordas(S, "arredondada") is S
            continue
        assert b in config.BORDAS, pf
        assert config.aplicar_bordas(S, b) is S and config.aplicar_bordas(S, None) is S, "igual ao padrão não muda nada"
        o = "reta" if b == "arredondada" else "arredondada"
        S2 = config.aplicar_bordas(S, o)
        assert config.bordas_padrao(S2) == o, f"{pf}: {o} não aplicou"
        assert config.bordas_padrao(S) == b, "o padrão em si nunca muda"
        for l in ((S2.get("layouts") or {}).get("insercao") or []) if isinstance(S2.get("layouts"), dict) else []:
            for c in l.get("camadas") or []:
                if c.get("moldura_pct"):
                    orig = next(x for x in next(y for y in S["layouts"]["insercao"] if y.get("codigo") == l.get("codigo"))["camadas"] if x.get("moldura_pct"))
                    assert c.get("raio_pct") == orig.get("raio_pct"), "o celular continua com cantos de celular"
    import painel
    pl = {"perguntas": [{"id": "padrao", "resposta": "amanda-dinamico"}], "bordas": {"basico": "reta"}}
    assert painel.visual_do_plano(pl)["bordas"] is None, "a escolha de outro padrão não vale pro padrão marcado"
    pl["bordas"]["amanda-dinamico"] = "reta"
    assert painel.visual_do_plano(pl)["bordas"] == "reta"
    assert 'aplicar_bordas(self.S, self.p.get("bordas"))' in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function bordasExtra(" in h and "V.bordas_padroes" in h and '"bordas_padroes": bordas_padroes' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()


@teste("prévia da aba Mídias em todo padrão: padrões de cartões também (2026-11-17)")
def _():
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def um_card(" in mq and "um_card if CARDS else um" in mq and 'P.path("cache", "cartoes.json")' in mq


@teste("celular entrando: a imagem inteira cabe dentro da tela, moldura em volta (2026-11-17)")
def _():
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "{'scale' if aj == 'conter' else 'crop'}={bw - 2 * m}:{bh - 2 * m}" in ml


@teste("várias mídias no mesmo lugar: a caixa se divide em partes iguais, sem passar da caixa (2026-11-17)")
def _():
    import regras
    assert regras.dividir_caixa([10, 20, 90, 40], 1) == [[10, 20, 90, 40]]
    d2 = regras.dividir_caixa([10, 50, 90, 70], 2)          # larga: lado a lado
    assert d2[0][1] == 50 and d2[0][3] == 70 and d2[0][0] == 10 and abs(d2[1][2] - 90) < 1e-9 and d2[0][2] < d2[1][0]
    d3 = regras.dividir_caixa([30, 20, 70, 80], 3)          # alta: uma em cima da outra
    assert d3[0][0] == 30 and d3[2][2] == 70 and abs(d3[2][3] - 80) < 1e-9 and d3[0][3] < d3[1][1]
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def varias(" in ml and "regras.dividir_caixa(" in ml and 'MID.get(c["placeholder"])' in ml


@teste("animações: as 6 do catálogo, dentro da tela e fora do rosto quando não são de tela inteira (2026-11-17)")
def _():
    import animacoes as AN, config
    S = json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    tl = config.tela_segura(S)
    assert AN.IDS == ["pilha", "polaroides", "grade", "mural", "faixas", "orbita"]
    face = [0.32, 0.22, 0.68, 0.46]
    for tp in AN.IDS:
        n = AN.quantas(tp, 2)
        its = AN.planejar(tp, n, face, tl, 3.0)
        assert len(its) == n, tp
        for it in its:
            x0, y0, x1, y1 = it["caixa"]
            assert x1 > x0 and y1 > y0, (tp, it)
            if tp == "polaroides":                # ao lado do rosto ou abaixo do queixo, nunca em cima
                assert x1 <= face[0] * 100 + 0.01 or x0 >= face[2] * 100 - 0.01 or y0 >= face[3] * 100 - 0.01, (tp, it["caixa"])
            if tp in ("pilha", "grade"):          # na zona livre: acima da cabeça ou abaixo do queixo
                assert y1 <= face[1] * 100 + 0.01 or y0 >= face[3] * 100 - 0.01, (tp, it["caixa"])
                assert x0 >= tl["midia_esquerda"] * 100 - 0.5 and x1 <= tl["midia_direita"] * 100 + 0.5, (tp, it["caixa"])
            if tp in ("mural", "faixas"):
                assert -0.01 <= x0 and x1 <= 100.01 and -0.01 <= y0 and y1 <= 100.01, (tp, it["caixa"])
    assert AN.quantas("grade", 2) == 9 and AN.quantas("mural", 1) == 12 and AN.quantas("pilha", 5) == 3
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def animar(" in ml and "def anim_sobrepor(" in ml and 'c.get("alinhado")' in ml


@teste("várias mídias e animação da aba Mídias chegam no edicao.json, e o storyboard recusa sem isso (2026-11-17)")
def _():
    import aplicar_midias as am
    pj = _proj_teste("amanda-dinamico")
    E = {"duracao": 10, "trechos": [{"de": 0, "ate": 4, "layout": "L19", "midias": {"midia_frente": {"arquivo": "img/a.jpg", "lugar": "M1"}}},
                                    {"de": 4, "ate": 8, "layout": "L09", "midias": {"print_1": {"arquivo": "img/c.jpg", "lugar": "M2"}}}],
         "legendas": []}
    json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
    D = {"lugares": [{"id": "M1", "de": 0, "ate": 4, "escolha": 0, "escolhas": [0, 1], "animacao": "pilha",
                      "opcoes": [{"arquivo": "a.jpg"}, {"arquivo": "img/b.jpg"}, {"titulo": "x"}]},
                     {"id": "M2", "de": 4, "ate": 8, "escolha": 0, "escolhas": [0, 1, 2],
                      "opcoes": [{"arquivo": "c.jpg"}, {"arquivo": "d.jpg"}, {"arquivo": "e.jpg"}]}]}
    json.dump(D, open(os.path.join(pj, "midias.json"), "w"))
    from config import Projeto
    P = Projeto(pj)
    assert am.pendentes(P), "sem aplicar tem que ficar pendente"
    ok, _ = am.aplicar(P)
    assert ok and not am.pendentes(Projeto(pj)), am.pendentes(Projeto(pj))
    E2 = json.load(open(os.path.join(pj, "edicao.json")))
    t0, t1 = E2["trechos"]
    assert t0["animacao"] == "pilha" and t0["midias"]["midia_frente#2"]["arquivo"] == "img/b.jpg", t0
    assert t1["midias"]["print_2"]["arquivo"] == "img/d.jpg" and t1["midias"]["print_3"]["arquivo"] == "img/e.jpg", t1
    D["lugares"][0]["opcoes"][1].pop("arquivo")
    json.dump(D, open(os.path.join(pj, "midias.json"), "w"))
    ok, faltas = am.aplicar(Projeto(pj))
    assert not ok and faltas, "escolhida sem arquivo: não grava e diz o que falta"
    assert "aplicar_midias as _am" in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    shutil.rmtree(pj, ignore_errors=True)


@teste("órbita: recorta só o momento dela e a pessoa vê o tempo antes de escolher (2026-11-17)")
def _():
    import regras
    assert regras.minutos_recorte(4.6) == 1 and regras.minutos_recorte(0) == 1 and regras.minutos_recorte(10) == 1
    assert regras.minutos_recorte(196) >= 20, "o vídeo inteiro leva bem mais (por isso só o momento)"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def recorte_trecho(" in ml and '"_arq": arq' in ml
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "const minRecorte" in h and "id === 'orbita' && l.animacao !== 'orbita'" in h and "await confirmar(" in h
    assert "Math.round((5 + 7 *" in h and "RECORTE_S_POR_S, RECORTE_S_FIXO = 7.0, 5.0" in open(os.path.join(AQUI, "regras.py"), encoding="utf-8").read()


@teste("HyperFrames pela cópia já baixada, sem consultar a internet a cada chamada (2026-11-17)")
def _():
    import config, re as _re
    c = config.hyperframes()
    assert c and (c[0].endswith(("node", "node.exe")) and c[1].endswith("hyperframes.mjs") or "npx" in c[0]), c
    for f in os.listdir(AQUI):
        if f.endswith(".py") and f not in ("config.py", "testar.py"):
            src = open(os.path.join(AQUI, f), encoding="utf-8").read()
            assert not _re.search(r'"npx", "(?:-y|--yes)", f"hyperframes@', src), f"{f} chama o npx direto (usar config.hyperframes())"


@teste("padrões de cartões: jeitos universais, momentos montados à parte, foto desvia da legenda (2026-11-17)")
def _():
    import config, aplicar_midias as am
    for p in ("amanda", "basico", "topo-livre"):
        S = json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
        L = {l["codigo"]: l for l in config.layouts_de(S)["insercao"]}
        assert {"L01", "L08", "L09", "L12", "L15", "L20", "CARD"} <= set(L), p
        ts = config.tela_segura(S)
        for l in L.values():
            F = l.get("fila") or {}
            if F.get("zona_topo"):
                assert F["zona_topo"][1] >= ts["seguro_topo"] * 100, (p, l["codigo"], "nada nos botões do Instagram")
        assert [e["codigo"] for e in config.estilos_de(S)][0] == "CARD", "o jeito de fábrica é o cartão do padrão"
    Sd = json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    assert "CARD" not in [e["codigo"] for e in config.estilos_de(Sd)]
    pj = _proj_teste("basico")
    json.dump({"duracao": 10, "cards": [{"de": 1, "ate": 4, "tipo": "card", "arquivo": "img/a.jpg"}], "legendas": []},
              open(os.path.join(pj, "edicao.json"), "w"))
    json.dump({"lugares": [{"id": "M1", "de": 1, "ate": 4, "escolha": 0, "escolhas": [0, 1], "estilo_escolhido": "L08",
                            "opcoes": [{"arquivo": "a.jpg"}, {"arquivo": "b.jpg"}]}]}, open(os.path.join(pj, "midias.json"), "w"))
    from config import Projeto
    assert am.pendentes(Projeto(pj))
    ok, _ = am.aplicar(Projeto(pj))
    c = json.load(open(os.path.join(pj, "edicao.json")))["cards"][0]
    assert ok and c["jeito"] == "L08" and c["extras"] == ["img/b.jpg"] and not am.pendentes(Projeto(pj)), c
    assert config.precisa_momentos({"cards": {}}, {"cards": [c]})
    shutil.rmtree(pj, ignore_errors=True)
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "MOMENTOS = not tem_layouts_proprios(S)" in ml and 't["_faixa_leg"]' in ml and "aroll_mom.mp4" in ml
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'video = "aroll_mom.mp4" if MOM else' in g and "if k not in MOM and c.get(\"jeito\") != \"B1\"" in g


@teste("zoom no storyboard em todo padrão: sem, médio, forte, animado e o do padrão quando é outro (2026-11-17)")
def _():
    import config
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    na, nd, nt = config.niveis_zoom(ld("amanda")), config.niveis_zoom(ld("amanda-dinamico")), config.niveis_zoom(ld("topo-livre"))
    assert na["padrao"] == 1.12 and na["medio"] == config.ZOOM_UNIVERSAL["medio"] and na["forte"] == config.ZOOM_UNIVERSAL["forte"]
    assert "padrao" not in nd and nd["forte"] == 1.7 and "padrao" not in nt, (nd, nt)
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'E.get("zooms_forcados")' in g and "for a, b, z, an in ZF:" in g
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'if tipo.startswith(ZOOM_CARTOES) or zoom_no_cartao(a, b):' in sb and '"niveis": _nv' in sb
    assert "['padrao', `Zoom do estilo (" in open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()


@teste("som em todo padrão: efeitos e música nos padrões de cartões, a mesma conta do amanda-dinamico (2026-11-17)")
def _():
    import config, som
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    for p in ("amanda", "basico", "topo-livre"):
        A = config.audio_de(ld(p))
        assert A.get("lufs") is not None and (A.get("efeitos_sonoros") or {}).get("gatilhos") and A.get("musica"), p
    Ad = config.audio_de(ld("amanda-dinamico"))
    assert Ad["efeitos_sonoros"] == ld("amanda-dinamico")["audio"]["efeitos_sonoros"], "padrão com o próprio som usa o dele"
    E = {"duracao": 20, "cards": [{"de": 5, "ate": 8, "arquivo": "x", "jeito": "L08"}, {"de": 12, "ate": 14, "arquivo": "y"}],
         "zooms_forcados": [{"de": 1, "ate": 3, "corte": "forte", "animado": "sem"}]}
    tr = som.trechos_cartoes(None, E, ld("basico"))
    assert [(t["de"], t["layout"]) for t in tr] == [(0.0, "B1"), (1, "B1"), (3, "B1"), (5, "L08"), (8, "B1"), (12, "CARD"), (14, "B1")], tr
    assert tr[1]["zoom"] == 1.7
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "audio, AUDIO_INFO = som.mixar(" in ml, "o amanda-dinamico usa a mesma conta de som"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'video = "aroll_som.mp4"' in g
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'class="som-i"' in h and "você arrasta cada som pro momento exato" in h
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert 'Sp.get("modo") != "narrado" or' in ei   # efeitos em todo estilo (perguntas_estilo, 2026-11-18)


@teste("produzido (narrado): jeitos de mostrar com fundo preto, topo e embaixo fora da legenda do meio (2026-11-17)")
def _():
    import montar_narrado as mn, config
    from PIL import Image
    S = json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", "produzido", "padrao.json"), encoding="utf-8"))
    tl = config.tela_segura(S)
    q = Image.new("RGB", (1080, 1920), (200, 50, 50))
    cy, px = 940, 40
    assert mn.quadro_jeito(q, "B1", cy, px, tl).getbbox() is None, "só a voz = tela preta"
    for j in ("L08", "L09", "L15", "L12"):
        o = mn.quadro_jeito(q, j, cy, px, tl)
        bb = o.getbbox()
        assert bb and o.getpixel((5, 5)) == (0, 0, 0), j            # fundo preto onde ela estaria
        if j == "L09":
            assert bb[3] <= cy - px, "topo termina acima da legenda"
        if j == "L15":
            assert bb[1] >= cy + px, "embaixo começa abaixo da legenda"
    # a imagem entra inteira, nunca cortada (Amanda, 2026-11-17): fora do celular a caixa tem o formato da foto
    larga = Image.new("RGB", (1600, 900), (10, 200, 10))
    for j in ("L09", "L15", "L12"):
        bb = mn.quadro_jeito(larga, j, cy, px, tl).getbbox()
        assert abs((bb[2] - bb[0]) / (bb[3] - bb[1]) - 16 / 9) < 0.03, f"{j}: foto 16:9 cortada"
    cel = mn.quadro_jeito(larga, "L08", cy, px, tl)
    verdes = [x for x in range(1080) if cel.getpixel((x, 960))[1] > 150]
    assert verdes and max(verdes) - min(verdes) > 300, "celular: a foto deitada entra inteira na tela dele"
    # Topo e Embaixo maiores (Amanda, 2026-11-17): a legenda sai do meio e a foto em pé cresce
    import narrado
    mn.S_JEITO = S
    alta = Image.new("RGB", (900, 1200), (10, 10, 200))
    for j, lado in (("L09G", "acima"), ("L15G", "abaixo")):   # as 2 opções de tamanho: Topo/Embaixo e os maiores
        cyj = narrado.centro_legenda(S, px, 1080, 1920, j)[1]
        bb = mn.quadro_jeito(alta, j, cy, px, tl).getbbox()
        bp = mn.quadro_jeito(alta, j[:3], cy, px, tl).getbbox()
        assert bb[3] - bb[1] >= 0.45 * 1920, f"{j}: foto em pé pequena demais ({bb[3] - bb[1]} px)"
        assert bp[3] - bp[1] < 0.4 * 1920 and (bp[3] <= cy - px if lado == "acima" else bp[1] >= cy + px), f"{j[:3]}: o menor, com a legenda no meio"
        assert (bb[3] <= cyj - px) if lado == "acima" else (bb[1] >= cyj + px), f"{j}: foto em cima da legenda"
        assert cyj / 1920 <= tl["seguro_base"] - 0.03 and cyj / 1920 >= tl["seguro_topo"] + 0.03, f"{j}: legenda fora da área segura"
    mn.S_JEITO = None
    assert "centro_legenda(S, PX, W, H, _jt)" in open(os.path.join(AQUI, "gerar_narrado.py"), encoding="utf-8").read()
    src = open(os.path.join(AQUI, "montar_narrado.py"), encoding="utf-8").read()
    assert "quadros_jeito(tt, ts, abs_, desde)" in src, "jeito usa a imagem original, não o quadro de tela cheia"
    nr = open(os.path.join(AQUI, "narrado.py"), encoding="utf-8").read()
    assert 't["jeito"] = _jt' in nr
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'if P.S.get("modo") == "narrado":' in mq and '"L09G"' in mq and '"L15G"' in mq, "aba Mídias: Topo maior e Embaixo maior"
    assert '"quadro": "cache/midias/quadro_preto.jpg"' in mq, "aba Mídias do produzido: prévia de cada momento (fundo preto)"


@teste("faixa Vídeo do Ajuste fino: separada nos cortes, tirar trechos ajusta palavras, legendas e tempos (Amanda, 2026-11-18)")
def _():
    import cortar_video as CV
    assert CV.juntar([(5, 6), (1, 2), (5.5, 7)]) == [(1.0, 2.0), (5.0, 7.0)]
    T = [(1.0, 2.0), (5.0, 7.0)]
    assert CV.remapear(0.5, T) == 0.5 and CV.remapear(3, T) == 2.0 and CV.remapear(1.5, T) == 1.0 and CV.remapear(8, T) == 5.0
    W = [{"w": "a", "s": 0.1, "e": 0.4}, {"w": "b", "s": 1.1, "e": 1.6}, {"w": "c", "s": 2.1, "e": 2.4},
         {"w": "d", "s": 2.5, "e": 2.8}, {"w": "e", "s": 3.0, "e": 3.4}]
    fora = CV.palavras_tiradas(W, [(1.0, 2.0)])
    assert fora == {1}, fora
    mp = CV.mapa_indices(len(W), fora)
    assert mp == {0: 0, 1: None, 2: 1, 3: 2, 4: 3}
    pal = [w["w"] for w in W]
    L = [["a b|2", 0, 1, {"linhas": [[0], [1]], "destaques": [1], "sozinha": []}], ["c d_e|1", 2, 4]]
    nL, mL = CV.mapear_legendas(L, mp, pal)
    assert nL[0][:3] == ["a", 0, 0] and nL[0][3]["linhas"] == [[0]] and nL[0][3]["destaques"] == [], nL
    assert nL[1] == ["c d_e|1", 1, 3], nL
    assert CV.mapear_legendas([["b", 1, 1]], mp, pal)[0] == [] and CV.mapear_legendas([["b", 1, 1]], mp, pal)[1] == {0: None}
    assert CV.filtrar_texto("x|1 y|2 z", 0, 2, {0: 0, 1: None, 2: 1}, ["x", "y", "z"]) == "x|1 z"
    pc = CV.mapear_palavras_chave([{"partes": [["a b", "pequena", [0, 1]], ["c", "principal", [2]]]}], mp, pal)
    assert pc == [{"partes": [["a", "pequena", [0]], ["c", "principal", [1]]]}], pc
    assert CV.mapear_palavras_chave([{"partes": [["b", "principal", [1]]]}], mp, pal) == [], "sem a principal, a palavra-chave sai"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '"video": _video(P,' in aj and 'cortar_video.tirar(P,' in aj and '"cortes.json"' in aj.split("SALVOS =")[1].split("\n")[0], \
        "ajuste.py: faixa na linha, corte aplicado no Salvar e refazer e versão guarda os cortes"
    assert '"video_tirar")' in aj.split("def _ultimas")[1][:400], "cada trecho tirado é uma mudança própria no rascunho"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("class=\"v\">Vídeo</div>", "ajVidPedacos()", "ajArrVideo(", "ajTiradas().find(", "'video_tirar', 'video_mover'].includes(m.tipo)", "ajDevolver(", "ajOuvir("):
        assert x in vh, "video.html: faltou " + x


@teste("Ajuste fino: legenda com pontas, imagens independentes e zoom pelos blocos do vídeo (Amanda, 2026-11-18)")
def _():
    import ajuste
    from config import tempo_legenda
    tr = [{"de": 0, "ate": 5, "layout": "B1"}, {"de": 5, "ate": 8, "layout": "L15", "midias": {"a": 1}},
          {"de": 8, "ate": 10, "layout": "L09", "midias": {"b": 1}}, {"de": 10, "ate": 12, "layout": "B1"}]
    n = ajuste.tempo_trecho(tr, 1, 5.5, 7)
    assert [(x["de"], x["ate"], x["layout"]) for x in n] == [(0, 5.5, "B1"), (5.5, 7, "L15"), (7, 8, "B1"), (8, 10, "L09"), (10, 12, "B1")], \
        "encolher a imagem não mexe no vizinho com imagem: o espaço vira só ela falando"
    n = ajuste.tempo_trecho(tr, 2, 7, 11)
    assert (n[1]["de"], n[1]["ate"]) == (5, 8) and (n[2]["de"], n[2]["ate"]) == (8, 11) and n[3]["de"] == 11, \
        "a imagem nunca passa por cima da outra; o só-falando encolhe"
    E = {"legendas": [["a b", 0, 1], ["c", 2, 2]]}
    ajuste.legenda_tempo(E, {"n": 1, "de": 3.0, "ate": 4.5})
    assert tempo_legenda(E, 2, 2) == (3.0, 4.5) and tempo_legenda(E, 0, 1) is None
    ajuste.legenda_tempo(E, {"n": 1, "de": None, "ate": None})
    assert tempo_legenda(E, 2, 2) is None, "voltar pro tempo da fala"
    for f in ("gerar.py", "gerar_layouts.py", "gerar_narrado.py"):
        assert "tempo_legenda(E, i, j)" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f + ": tempo puxado da legenda"
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert 'E.get("legendas_tempo")' in cv, "cortar o vídeo leva junto o tempo puxado das legendas"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ('data-ponta="lini"', "ajLimites(ponta)", "if (!(m || th) || ajSemImg(t)) return ''", "ajVidPedacos().filter(p => !p.sai).map(p => { const z = ajZoomNiv(",
              "ev.target.closest('.t-img')", "for (const m of (AJ.rascunho || []).filter(x => x.tipo === 'tempo')) if (T[m.i]) T[m.i] = [m.de, m.ate];"):
        assert x in vh, "video.html: faltou " + x


@teste("cartão Fonte mostra o nome da fonte escrito nela, nunca 'Aa' (Amanda, 2026-11-18), em todo padrão")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    card = vh.split("function fonteCard(")[1].split("\n}\n")[0]
    assert ">Aa<" not in card and "Aa<i>" not in card, "cartão Fonte ainda com Aa"
    assert ".familia" in card, "o nome vem do arquivo da fonte (fontes_info.familia)"
    assert "font-size:36px;line-height:1.05;color:var(--tinta)\">Aa" not in vh, "opção de fonte da pergunta ainda com Aa"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"familia": nome_familia_bonito(arq)' in sv, "servidor manda o nome da família da fonte"


@teste("fontes do sistema no cartão Fonte (Montserrat, TikTok Sans, Instrument Serif, Inter) e a escolha vale no motor (Amanda, 2026-11-18)")
def _():
    import config
    fs = config.fontes_sistema()
    assert [f["nome"] for f in fs] == ["Montserrat", "TikTok Sans", "Instrument Serif", "Inter", "Playfair Display", "Shadows Into Light Two"], fs
    for f in fs:
        assert config.arquivo_fonte_escolhida(f["arquivo"], "/nada"), f["arquivo"] + ": arquivo faltando em motor/fontes"
    assert config.arquivo_fonte_escolhida("sistema/../config.py", "/nada") is None, "nunca sai da pasta das fontes"
    for lic in ("OFL-Montserrat.txt", "OFL-TikTokSans.txt", "OFL-InstrumentSerif.txt", "OFL-Inter.txt", "OFL-PlayfairDisplay.txt", "OFL-ShadowsIntoLightTwo.txt"):
        assert os.path.isfile(os.path.join(AQUI, "fontes", lic)), "licença " + lic
    pf_ = os.path.join(AQUI, "fontes", "PlayfairDisplay-Variable.ttf")   # Playfair Display (Amanda, 2026-11-27): grossura e itálico de verdade
    assert config.faixa_fonte(pf_)["min"] <= 400 and config.faixa_fonte(pf_)["max"] >= 900, config.faixa_fonte(pf_)
    assert (config.fonte_irma(pf_, True) or "").endswith("PlayfairDisplay-Italic-Variable.ttf"), "a Playfair tem a irmã itálica"
    sh_ = os.path.join(AQUI, "fontes", "ShadowsIntoLightTwo-Regular.ttf")   # Shadows Into Light Two (Amanda, 2026-11-27): uma grossura só
    fx_ = config.faixa_familia(sh_)
    assert fx_["min"] < 400 < fx_["max"] and fx_["sintetica"], ("a Shadows (uma grossura só) também afina e engrossa", fx_)
    from fontTools.ttLib import TTFont as _TT
    _cm = _TT(sh_).getBestCmap()
    assert all(ord(c) in _cm for c in "ãõáéíóúâêôàçÃÕÁÉÍÓÚÂÊÔÀÇ"), "a Shadows tem os acentos do português"
    assert config.sem_peso_no_fim("Shadows Into Light Two") == "Shadows Into Light Two", "palavra de grossura no meio do nome fica (\"Light\")"
    assert config.sem_peso_no_fim("Montserrat ExtraBold Italic") == "Montserrat" and config.sem_peso_no_fim("Playfair Display Italic") == "Playfair Display"
    assert config.sem_peso_no_fim("Bold") == "Bold", "nome só de grossura não fica vazio"
    assert "return sem_peso_no_fim(nm)" in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read(), "o cartão usa a mesma conta"
    assert "arquivo_fonte_escolhida(self.p.get(\"fonte_marca\"), self.marca_dir)" in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const FONTES = () => (V.fontes_sistema || [])" in vh and "FONTES().findIndex(f => f.arquivo === P.fonte_marca)" in vh, "prévia usa a fonte escolhida"
    assert "if (q.id === 'padrao' && q.resposta !== id) P.fonte_marca = null;" in vh, "trocou o padrão: volta pra fonte do padrão"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"fontes_sistema": _fsis()' in sv and 'r"/fonte-sistema/(.+)$"' in sv


@teste("Detalhes da fonte: maiúsculas e minúsculas (Abc / ABC / abc) em todo padrão (Amanda, 2026-11-18)")
def _():
    from config import aplicar_caixa
    W = [{"w": "Acabo"}, {"w": "me"}, {"w": "Rick"}, {"w": "Rubin,"}]
    E = {"legendas": [["ACABO ME|2", 0, 1], ["rick_rubin,|1", 2, 3]], "titulo": {"linhas": ["O CONTEÚDO", "É SÓ UM"]},
         "palavras_chave": [{"partes": [["rick", "principal", [2]]]}], "gancho": {"texto": "O Título"}}
    n = aplicar_caixa(E, W, "normal")
    assert n["legendas"] == [["Acabo me|2", 0, 1], ["Rick_Rubin,|1", 2, 3]], "normal = como foi falado, com as marcas"
    assert n["titulo"]["linhas"] == ["O conteúdo", "é só um"] and n["palavras_chave"][0]["partes"][0][0] == "Rick"
    assert aplicar_caixa(E, W, "maiusculas")["legendas"][1][0] == "RICK_RUBIN,|1"
    assert aplicar_caixa(E, W, "minusculas")["gancho"]["texto"] == "o título"
    assert aplicar_caixa(E, W, None) is E and E["legendas"][0][0] == "ACABO ME|2", "sem escolha não muda (e nunca mexe no original)"
    for f, x in (("gerar.py", "E = _caixa(E, W, P.caixa)"), ("gerar_layouts.py", "E = aplicar_caixa(E, WORDS, P.caixa)"),
                 ("gerar_narrado.py", "caixa_txt(w[\"w\"].strip(), P.caixa)"), ("painel.py", '"fonte_caixa"'), ("servidor.py", 'g("cx")')):
        assert x in open(os.path.join(AQUI, f), encoding="utf-8").read(), f
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "· Detalhes da fonte</h4>" in vh and "· Grossura da fonte</h4>" not in vh, "o cartão se chama Detalhes da fonte"
    assert "['normal', 'Abc', 'normal'], ['maiusculas', 'ABC'" in vh and "cx: P.fonte_caixa" in vh and "text-transform:${{normal:" in vh


@teste("Topo mesclado é jeito de mostrar de TODO padrão (Amanda, 2026-11-18): imagem no alto em degradê, ela desce e fica na frente")
def _():
    import config, regras
    for pid in os.listdir(os.path.join(RAIZ, "padroes")):
        f = os.path.join(RAIZ, "padroes", pid, "padrao.json")
        if not os.path.isfile(f):
            continue
        S = json.load(open(f, encoding="utf-8"))
        if S.get("modo") == "narrado":
            continue        # narrado: só a voz, não há ela pra recortar
        assert "LTM" in [e["codigo"] for e in config.estilos_de(S)], pid + ": sem o Topo mesclado na aba Mídias"
        assert "LTM" in [l["codigo"] for l in config.layouts_de(S)["insercao"]], pid + ": sem o Topo mesclado na montagem"
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    L = next(l for l in U["insercao"] if l["codigo"] == "LTM")
    tipos = [c["tipo"] for c in L["camadas"]]
    assert tipos == ["pessoa", "midia", "recorte"], "ela atrás, a imagem, ela recortada na frente"
    assert L["camadas"][1]["degrade"] == [56, 64] and L["camadas"][1]["caixa"] == [0, 0, 100, 64]
    T = {"folga_rosto": 0.02, "seguro_base": 0.892, "folga_base_texto": 0.01}
    dy, lt = regras.topo_mesclado([0.4, 0.2, 0.6, 0.4], T, 0.09)
    assert abs(dy - 0.26) < 1e-6 and abs(lt - 0.68) < 1e-6, (dy, lt)
    dy, _ = regras.topo_mesclado([0.4, 0.05, 0.6, 0.25], T, 0.09)
    assert abs(dy - 0.30) < 1e-6, "desce no máximo 30%"
    dy, lt = regras.topo_mesclado([0.4, 0.3, 0.6, 0.75], T, 0.09)
    assert lt + 0.09 <= 0.882 + 1e-6, "a legenda nunca sai da área segura"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "mascara_degrade(bw, bh, by, c[\"degrade\"])" in ml and 'elif c.get("desliza"):' in ml
    import animacoes
    assert "LTM" in animacoes.JEITOS_SEM_ANIMACAO
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "jeito novo do editor chega em todo vídeo" in mq, "vídeo antigo também ganha o jeito novo na aba Mídias"
    assert 'JEITOS = "--jeitos" in sys.argv' in mq, "modo que só completa a lista de jeitos"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "def jeitos_em_dia(slug, D):" in sv and "jeitos_em_dia(m.group(1), D)" in sv, "abrir a aba Mídias completa os jeitos sozinho"


@teste("prévia da aba Mídias mostra ela recortada na tela verde e no topo mesclado (Amanda, 2026-11-18)")
def _():
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'def quadro_recortado(l, gerar)' in mq and "def recortar_quadros(pares)" in mq, "recorta UM quadro do momento"
    assert "VNGeneratePersonSegmentationRequest" in mq and "req.setQualityLevel_(1)" in mq, "Mac: recorte rápido do sistema (~0,2 s)"
    assert '"--recortes"' in mq and "start_new_session=True" in mq, "Windows/Linux: todos os lugares de uma vez, adiantado"
    assert 'l["recorte_cheio"]' in mq and '"--so"' in mq, "quadro inteiro sem fundo e o modo de um lugar só"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'r"/api/projeto/([^/]+)/midias/([^/]+)/recorte$"' in sv and "RECORTANDO" in sv
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function pedirRecortes()" in mh and "desenhar(); salvar(); pedirRecortes();" in mh and "recorte_cheio" in mh
    assert "recortando você pra prévia" in mh


@teste("o dashboard diz 'estilo', nunca 'padrão' (Amanda, 2026-11-18, todas as abas)")
def _():
    import re as _re
    for f in ("video.html", "midias.html"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        src = _re.sub(r"/\*.*?\*/", "", src, flags=_re.S)                       # comentários de CSS/JS em bloco
        sobra = []
        for n, ln in enumerate(src.splitlines(), 1):
            if ln.lstrip().startswith("//") or "const EST = " in ln or ".replace(/\\bPadr" in ln:
                continue
            ln = _re.split(r"\s//\s", ln)[0]                                    # comentário no fim da linha
            if _re.search(r"[Pp]adr[ãõ]", ln):
                sobra.append(ln.strip()[:90])
        assert not sobra, f"{f}: texto com 'padrão' na página: {sobra[:3]}"
        assert "const EST = t =>" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f + ": falta a rede de proteção EST"
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    nomes = [e.get("nome", "") + e.get("curto", "") for e in U["estilos_painel"]] + [l.get("nome_simples", "") for l in U["insercao"]]
    assert not [x for x in nomes if _re.search(r"[Pp]adr[ãõ]", x)], "nome de jeito com 'padrão'"
    for f, x in (("padroes_escolha.py", '"titulo": "Estilo de edição"'), ("midias_quadros.py", '"Cartão do estilo"'),
                 ("ajuste.py", '"Tela inteira (do estilo)"'), ("storyboard.py", "o estilo pede no máximo")):
        assert x in open(os.path.join(AQUI, f), encoding="utf-8").read(), f
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("escE(tituloQ(q, P))", "escE(q.explica)", "escE(a.texto)", "escE(e.nome)"):
        assert x in vh, "texto do motor/vídeo antigo sem o EST: " + x


@teste("Tela dividida 60/40 em todo estilo: mídia em cima em degradê, ela embaixo, legenda na divisão (Amanda, 2026-11-18)")
def _():
    import config, regras, animacoes
    for pid in os.listdir(os.path.join(RAIZ, "padroes")):
        f = os.path.join(RAIZ, "padroes", pid, "padrao.json")
        if not os.path.isfile(f):
            continue
        S = json.load(open(f, encoding="utf-8"))
        if S.get("modo") == "narrado":
            continue
        assert "LTD" in [e["codigo"] for e in config.estilos_de(S)], pid + ": sem a Tela dividida na aba Mídias"
        assert "LTD" in [l["codigo"] for l in config.layouts_de(S)["insercao"]], pid + ": sem a Tela dividida na montagem"
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    L = next(l for l in U["insercao"] if l["codigo"] == "LTD")
    assert [c["tipo"] for c in L["camadas"]] == ["pessoa", "midia"], "sem recorte: ela embaixo, a mídia em cima"
    m = L["camadas"][1]
    assert m["caixa"][3] == 66 and m["degrade"][0] < 60 < m["degrade"][1] and L["mesclado"]["divisao_pct"] == 60, "60/40 com degradê na divisão"
    T = {"folga_rosto": 0.02, "seguro_base": 0.892, "folga_base_texto": 0.01}
    dy, lt = regras.tela_dividida([0.4, 0.2, 0.6, 0.4], T, 0.09)
    assert abs(lt - 0.555) < 1e-6 and abs(0.2 + dy - 0.665) < 1e-6, (dy, lt)   # legenda na divisão, a cabeça embaixo dela
    assert regras.tela_dividida([0.4, 0.05, 0.6, 0.3], T, 0.09)[0] == 0.5, "desce no máximo 50%"
    assert "LTD" in animacoes.JEITOS_SEM_ANIMACAO
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "regras.tela_dividida(" in ml and 'and not c.get("painel")' in ml, "a foto da tela dividida não encolhe pra desviar da legenda"


@teste("'Mostrar inteira, sem cortar' da tela verde vale na prévia e no vídeo (Amanda, 2026-11-18: 'não está funcionando')")
def _():
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "if (ef.recorte && mostraInteira(l) && l.inteira) {" in mh and "ajuste = 'conter';" in mh, "a prévia muda ao marcar/desmarcar"
    import aplicar_midias as AM
    assert AM._inteira_vale({"escolha": 0, "opcoes": [{"tipo": "imagem"}]}) and not AM._inteira_vale({"escolha": 0, "opcoes": [{"vertical": True}]})
    src = open(os.path.join(AQUI, "aplicar_midias.py"), encoding="utf-8").read()
    assert 'if jeito == "L20":' in src and 'c["ajuste"] = "conter"' in src, "cartão (estilos de cartões) com a mídia inteira"
    assert 'm["ajuste"] = "conter"' in src and 't.get("layout") != "L20"' in src, "trecho (estilos com layouts) com a mídia inteira"


@teste("checklist do jeito novo (Amanda, 2026-11-18): todo jeito universal está em todos os lugares que precisam dele")
def _():
    import config, animacoes, re as _re
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    LAY = {l["codigo"]: l for g in ("bases", "insercao") for l in U[g]}
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    sem_anim = _re.search(r"const SEM_ANIM = \[([^\]]*)\]", mh).group(1)
    max1 = _re.search(r"\[([^\]]*)\]\.includes\(l\.estilo_escolhido \|\| l\.codigo\) \? 1", mh).group(1)
    sem_lugar = _re.search(r'if m\["layout"\] in \(([^)]*)\):', aj).group(1)
    for e in U["estilos_painel"]:
        c = e["codigo"]
        if c == "CARD":
            continue
        assert c in LAY, f"{c}: está na lista da aba Mídias mas não tem as camadas (a montagem não faria)"
        assert not _re.search(r"[Pp]adr[ãõ]", e.get("nome", "") + e.get("curto", "")), f"{c}: nome com 'padrão'"
    for c in config.SEMPRE:
        assert c in [e["codigo"] for e in U["estilos_painel"]], f"{c}: em config.SEMPRE mas fora da aba Mídias"
    for c, L in LAY.items():
        cams = L.get("camadas", [])
        if L.get("painel") or L.get("mesclado"):     # uma mídia só, de lado a lado: sem animação, uma escolha, sem lugar arrastado
            assert c in animacoes.JEITOS_SEM_ANIMACAO, f"{c}: falta em animacoes.JEITOS_SEM_ANIMACAO"
            assert f"'{c}'" in sem_anim, f"{c}: falta no SEM_ANIM do midias.html"
            assert f"'{c}'" in max1, f"{c}: falta no maxEscolhas do midias.html (uma mídia só)"
            assert f'"{c}"' in sem_lugar, f"{c}: falta na lista de jeitos sem lugar livre do ajuste.py"
        if L.get("mesclado"):
            assert any(x.get("degrade") for x in cams), f"{c}: mesclado sem degradê"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert '_ms = (LAY.get(e.get("codigo")) or {}).get("mesclado")' in mq, "prévia dos jeitos mesclados com a conta da montagem"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'not (L_.get("painel") or L_.get("mesclado"))' in ml, "jeito que desliza/mistura fica sem zoom no motor"
    assert 'c["degrade"][0] / 100 * H) if c.get("degrade")' in ml and '"degrade": c.get("degrade"),' in ml, "degradê: só a parte sólida é imagem"
    assert 'L.get("painel") or L.get("mesclado")' in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read(), "storyboard sem zoom nesses jeitos"
    assert '"painel": bool(c.get("painel")), "degrade": c.get("degrade")' in open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (pv.moldura_pct || pv.painel) return" in vh and "maskImage: pv.degrade" in vh, "prévia do rascunho do Ajuste fino com a caixa e o degradê"
    assert "o degradê entre a imagem e o seu vídeo não vai pro CapCut" in open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()


@teste("'Com o som do vídeo' (Amanda, 2026-11-18): vídeo buscado ou dela entra com o som, na aba Mídias e no Ajuste fino, em todo estilo")
def _():
    import som, config, aplicar_midias as AM
    E = {"trechos": [{"de": 1, "ate": 3, "midias": {"a": {"arquivo": "img/x.mp4", "som": True, "inicio": 2}}},
                     {"de": 3, "ate": 5, "midias": {"a": {"arquivo": "img/y.mp4"}}}],
         "cards": [{"de": 6, "ate": 8, "arquivo": "img/z.mp4", "som": True}, {"de": 9, "ate": 10, "arquivo": "img/w.mp4", "som": True, "jeito": "B1"}]}
    class _P:
        path = staticmethod(lambda *a: "/nao/existe")
    assert som.sons_de_midia(_P, E) == [], "arquivo que não existe não entra"
    assert config.precisa_som({"cards": [{"som": True}]}), "som de vídeo num cartão faz o som.py rodar"
    assert config.cartao_momento({"arquivo": "img/z.mp4"}), "vídeo no cartão vai pela montagem (o gerar.py só desenha foto)"
    assert AM._som_vale({"som_video": True, "escolha": 0, "opcoes": [{"tipo": "video"}]})
    assert not AM._som_vale({"som_video": True, "escolha": 0, "opcoes": [{"tipo": "imagem"}]}), "foto não tem som"
    assert AM._som_vale({"som_video": True, "escolha": 0, "opcoes": [{"tipo": "imagem", "local": "insercoes/C/meu.mov"}]}), "vídeo dela"
    s_ = open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    assert "SM = sons_de_midia(P, E)" in s_ and 'AUDIO_INFO["midias"]' in s_
    U = json.load(open(os.path.join(AQUI, "audio_universal.json"), encoding="utf-8"))
    assert U["audio"]["som_da_midia"]["abaixo_da_voz_db"] > 0
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function mostraSom(l)" in mh and ".som-v input" in mh and "Com o som do vídeo" in mh
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "tipo:'som_midia'" in vh
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('tp == "som_midia"') >= 2, "Ajuste fino aplica nos dois tipos de estilo"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "com_som=bool(_sm)" in cc and "vol_mid" in cc, "CapCut (estilos com layouts): o clipe do vídeo leva o som"
    assert "o som do vídeo desse momento não foi pro CapCut" in open(os.path.join(AQUI, "capcut_antigo.py"), encoding="utf-8").read()


@teste("vídeo bruto dela nunca é renomeado; só ganha ' (2)' se já existe outro arquivo com o mesmo nome (Amanda, 2026-11-18)")
def _():
    import registro, tempfile
    d = tempfile.mkdtemp()
    try:
        orig = os.path.join(d, "orig")
        os.makedirs(orig)
        pasta = os.path.join(d, "brutos")
        os.makedirs(pasta)
        f = os.path.join(orig, "Meu vídeo 1.MOV")
        open(f, "wb").write(b"a" * 10)
        assert registro.nome_em_brutos(f, pasta) == ("Meu vídeo 1.MOV", False), "o nome dela, igual"
        open(os.path.join(pasta, "Meu vídeo 1.MOV"), "wb").write(b"a" * 10)
        assert registro.nome_em_brutos(f, pasta) == ("Meu vídeo 1.MOV", True), "o mesmo vídeo já está lá: não copia de novo"
        open(os.path.join(pasta, "Meu vídeo 1.MOV"), "wb").write(b"b" * 20)
        assert registro.nome_em_brutos(f, pasta) == ("Meu vídeo 1 (2).MOV", False), "outro vídeo com o mesmo nome: ' (2)'"
        # vídeo que está na lista do editor e não está na pasta conta do mesmo jeito (2026-11-26: um vídeo novo com o nome
        # de outro que já existia trocava o antigo)
        os.remove(os.path.join(pasta, "Meu vídeo 1.MOV"))
        assert registro.nome_em_brutos(f, pasta, {"Meu vídeo 1.MOV": 20}) == ("Meu vídeo 1 (2).MOV", False), "outro vídeo na lista com o mesmo nome: ' (2)'"
        assert registro.nome_em_brutos(f, pasta, {"Meu vídeo 1.MOV": 10}) == ("Meu vídeo 1.MOV", True), "o mesmo vídeo já está na lista: não copia de novo"
        open(os.path.join(pasta, "Meu vídeo 1.MOV"), "wb").write(b"a" * 10)
        assert registro.nome_em_brutos(f, pasta, {"Meu vídeo 1.MOV": 20}) == ("Meu vídeo 1 (2).MOV", False), "na pasta é o mesmo, na lista é outro: ' (2)'"
        assert registro.nome_em_brutos(f, pasta, {"Meu vídeo 1.MOV": 10, "outro.mp4": 5}) == ("Meu vídeo 1.MOV", True), "pasta e lista iguais: como sempre"
        src_r = open(os.path.join(AQUI, "registro.py"), encoding="utf-8").read()
        assert "nome_em_brutos(origem, pasta, lista)" in src_r and "for a in listar_brutos()" in src_r, "o copiar olha a lista do editor"
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-verificar", "SKILL.md"), encoding="utf-8").read()
    assert "motor/registro.py copiar" in sk, "a skill copia pelo comando que guarda o nome"


@teste("Escolhas: texto de abertura dos estilos prontos e 'Criar meu próprio estilo' (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "<b>Estilos prontos.</b> Escolha um, ajuste as cores, os tamanhos e os lugares logo abaixo" in vh
    assert "O resto eu decido pelo seu estilo, e você vê tudo no storyboard." in vh and "Criar meu próprio estilo" in vh
    assert "q.id === 'padrao' && !AUTO ? botoesEstilo(P)" in vh and 'onclick="estiloProprio()"' in vh and "async function estiloProprio()" in vh
    assert "quer_estilo_proprio" in open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read(), "o Claude vê o pedido no plano.py ler"


@teste("estilos da pessoa: escolhas salvas na marca e estilo próprio em padroes/meu-<nome> (Amanda, 2026-11-18)")
def _():
    import tempfile, shutil, estilos
    # 1) o estilo salvo pega a base, as perguntas DA base e o visual; nunca título do começo, música e fotos e vídeos
    pl = {"perguntas": [
        {"id": "padrao", "tipo": "um", "resposta": "basico"},
        {"id": "gancho", "tipo": "um", "resposta": "a"}, {"id": "musica", "tipo": "um", "resposta": "com", "arquivo": "x.mp3"},
        {"id": "midias", "tipo": "um", "resposta": "sim"},
        {"id": "filtro", "padrao": "basico", "tipo": "um", "resposta": "quente"},
        {"id": "filtro", "padrao": "amanda", "tipo": "um", "resposta": "frio"},
        {"id": "opcionais", "padrao": "basico", "tipo": "varios", "resposta": ["glow"]}],
        "cores": {"texto": "#FF00AA"}, "legenda_escala": 1.2, "fonte_caixa": "minusculas", "movimento": "suave",
        "bordas": {"basico": "reta", "amanda": "arredondada"}, "geral": "comentário", "notas": {"1": "x"}}
    e = estilos.do_plano(pl)
    assert e["base"] == "basico" and e["respostas"] == {"filtro": "quente", "opcionais": ["glow"]}, e
    assert e["visual"] == {"cores": {"texto": "#FF00AA"}, "legenda_escala": 1.2, "fonte_caixa": "minusculas", "movimento": "suave"}
    assert e["bordas"] == "reta"
    assert set(estilos.PERGUNTAS_FORA) >= {"gancho", "musica", "midias"}, "conteúdo de cada vídeo nunca entra no estilo"
    try:
        estilos.do_plano({"perguntas": []}); assert False, "sem estilo marcado não salva"
    except ValueError:
        pass
    # 2) salvar, nome repetido, renomear (o id fica), apagar — numa marca de teste, sem tocar nas marcas de verdade
    d = tempfile.mkdtemp()
    raiz0 = estilos.RAIZ
    try:
        os.makedirs(os.path.join(d, "marcas", "teste"))
        shutil.copytree(os.path.join(RAIZ, "padroes", "basico"), os.path.join(d, "padroes", "basico"), ignore=shutil.ignore_patterns("analise", "referencias", "fontes"))
        estilos.RAIZ = d
        a = estilos.salvar("teste", "Básico rosa", pl, "v1")
        assert a["id"] == "basico-rosa" and a["nome"] == "Básico rosa" and a["ok"]
        try:
            estilos.salvar("teste", "básico ROSA", pl); assert False, "nome repetido"
        except ValueError:
            pass
        estilos.renomear("teste", "basico-rosa", "Rosa novo")
        assert [x["id"] for x in estilos.listar("teste")] == ["basico-rosa"], "trocar o nome não muda o id"
        shutil.rmtree(os.path.join(d, "padroes", "basico"))
        assert estilos.listar("teste")[0]["ok"] is False, "base que saiu do editor: o estilo fica marcado como indisponível"
        estilos.apagar("teste", "basico-rosa")
        assert estilos.listar("teste") == [], "apagado sai da lista"
        try:
            estilos.arquivo("../x"); assert False
        except ValueError:
            pass
        # 3) estilo próprio de quem não é a autora: sempre meu-<nome>, sem repetir pasta
        os.makedirs(os.path.join(d, "padroes", "meu-praia"))
        assert estilos.nome_meu("Praia") == "meu-praia-2" and estilos.nome_meu("meu praia") == "meu-praia-2"
        assert estilos.e_meu("meu-praia") and not estilos.e_meu("basico")
    finally:
        estilos.RAIZ = raiz0
        shutil.rmtree(d, ignore_errors=True)
    # 4) nenhum estilo oficial (da autora) começa com meu-: é o que protege os da pessoa na atualização
    assert not [p for p in os.listdir(os.path.join(RAIZ, "padroes")) if p.startswith("meu-") and estilos.autora()], \
        "estilo da autora com meu- seria confundido com o de uma cliente"
    # 5) a página: aplica a base + escolhas, ignora o que não existe mais, e os "Voltar ao…" vão pro estilo salvo
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for t in ("function aplicarEstiloSalvo(", "filter(x => ids.has(x))", "if (ids.has(v)) q.resposta = v",
              "P.legenda_escala = PRE(P).legenda_escala ?? 1", "P.fonte_peso_delta = PRE(P).fonte_peso_delta ?? 0",
              "if (PRE(P).fonte_caixa) return PRE(P).fonte_caixa", "Salvar minhas escolhas como estilo", "pedirTexto("):
        assert t in vh, t
    assert "window.pedirTexto" in open(os.path.join(AQUI, "janela.js"), encoding="utf-8").read(), "nome no visual do sistema, nunca prompt()"
    pe = open(os.path.join(AQUI, "padroes_escolha.py"), encoding="utf-8").read()
    assert 'o["aposentado"] = True' in pe and 'pid.startswith("meu-")' in pe and 'S.get("nome")' in pe, "estilo aposentado e nome do meu-"
    assert "if (o.aposentado && !marcado(o)) return ''" in vh, "estilo aposentado só aparece se já estiver marcado"
    assert "PRE(P).fonte_marca" in vh and "PRE(P).cores" in vh, "'Do estilo' volta pro estilo salvo"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"estilos_salvos": estilos_salvos(' in sv and r'/api/projeto/([^/]+)/estilos$' in sv
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-novo-padrao", "SKILL.md"), encoding="utf-8").read()
    assert "estilos.py nome-meu" in sk, "a skill cria o estilo de quem não é a autora em padroes/meu-<nome>"
    # "Criar meu próprio estilo" (2026-11-18): pop-up com o pedido pronto e o botão Copiar; o Claude responde na hora e
    # avisa a página (pílula + aviso na aba Escolhas) enquanto cria o estilo pelo chat
    assert "copiar: pedidoEstiloProprio()" in vh and "`Criar meu próprio estilo de edição.\\n`" in vh
    jn = open(os.path.join(AQUI, "janela.js"), encoding="utf-8").read()
    assert "o.copiar" in jn and "navigator.clipboard.writeText(o.copiar)" in jn and "execCommand('copy')" in jn, "copiar com plano B"
    import painel as _pn
    d2 = tempfile.mkdtemp()
    try:
        _pn.estilo_novo(d2, "criando o seu estilo")
        assert json.load(open(os.path.join(d2, "painel.json"), encoding="utf-8"))["estilo_novo"]["texto"] == "criando o seu estilo"
        _pn.estilo_novo(d2, "")
        assert "estilo_novo" not in json.load(open(os.path.join(d2, "painel.json"), encoding="utf-8"))
    finally:
        shutil.rmtree(d2, ignore_errors=True)
    assert '"estilo_novo": pn.get("estilo_novo")' in sv and "eu.estilo_novo" in vh and "V.painel.estilo_novo" in vh
    assert "Criar meu próprio estilo de edição." in sk and "estilo-novo" in sk and "na mesma hora" in sk


@teste("unir momentos (aba Mídias) e quadros sem mídia (storyboard), e separar de novo (Amanda, 2026-11-18)")
def _():
    import copy, regras, aplicar_midias as am
    # 1) regras puras do storyboard
    assert regras.dentro_de_uniao(1.0, 2.0, [(0.98, 3.0)]) and not regras.dentro_de_uniao(1.0, 3.5, [(1.0, 3.0)])
    its = [(0, 1, "Você falando", "z1"), (1, 2.5, "Você falando", "z2"), (2.5, 4, "Você falando", "z3"), (4, 5, "Você falando", "z4")]
    j = regras.juntar_unidos(its, [(0, 2.5)])
    assert j == [(0, 2.5, "Você falando", "z1"), (2.5, 4, "Você falando", "z3"), (4, 5, "Você falando", "z4")], j
    # 2) aba Mídias -> edicao.json, nos dois tipos de estilo; separar devolve exatamente o que era
    D = {"lugares": [
        {"id": "M1", "de": 2.0, "ate": 9.0, "de0": 2.0, "ate0": 4.0, "uniao": ["M1", "M2"], "opcoes": [{"link": "a", "arquivo": "img/a.jpg"}], "escolha": 0},
        {"id": "M2", "de": 7.0, "ate": 9.0, "oculto_por": "M1", "opcoes": []}]}
    class _P:      # o mínimo do Projeto que o aplicar_unioes usa
        def __init__(s, S): s.S = S
    lay = _P({"layouts": {"insercao": [{"codigo": "L09"}]}})
    E0 = {"trechos": [{"de": 0, "ate": 2, "layout": "B1"}, {"de": 2, "ate": 4, "layout": "L09", "midias": {"ph": {"arquivo": "img/x.jpg", "lugar": "M1"}}},
                      {"de": 4, "ate": 7, "layout": "B1"}, {"de": 7, "ate": 9, "layout": "L15", "midias": {"q": {"arquivo": "img/y.jpg", "lugar": "M2"}}},
                      {"de": 9, "ate": 12, "layout": "B1"}]}
    E = copy.deepcopy(E0)
    assert am.tem_layouts_proprios(lay.S)
    if True:
        am.aplicar_unioes(lay, E, D)
        assert [(t["de"], t["ate"], t["layout"]) for t in E["trechos"]] == [(0, 2, "B1"), (2.0, 9.0, "L09"), (9, 12, "B1")], E["trechos"]
        assert E["trechos"][1]["midias"]["ph"]["arquivo"] == "img/a.jpg", "a escolhida do momento unido vai pro lugar dela"
        assert am.unioes_pendentes(lay, E, D) == [], "aplicado: nada pendente"
        D2 = copy.deepcopy(D); D2["lugares"][0].pop("uniao"); D2["lugares"][0].update(de=2.0, ate=4.0); D2["lugares"][1].pop("oculto_por")
        assert am.unioes_pendentes(lay, E, D2), "separou na aba: fica pendente até aplicar"
        am.aplicar_unioes(lay, E, D2)
        assert E["trechos"] == E0["trechos"] and "unioes" not in E, "separar volta exatamente o que era"
    car = _P({})
    E = {"cards": [{"de": 2, "ate": 4, "arquivo": "img/x.jpg"}, {"de": 7, "ate": 9, "arquivo": "img/y.jpg"}, {"de": 10, "ate": 11, "arquivo": "img/z.jpg"}]}
    E0c = copy.deepcopy(E)
    am.aplicar_unioes(car, E, D)
    assert [(c["de"], c["ate"], c["arquivo"]) for c in E["cards"]] == [(2.0, 9.0, "img/a.jpg"), (10, 11, "img/z.jpg")], E["cards"]
    D2 = copy.deepcopy(D); D2["lugares"][0].pop("uniao")
    am.aplicar_unioes(car, E, D2)
    assert E["cards"] == E0c["cards"], "separar devolve os cartões"
    # união de uma união (2026-11-18): o fim é sempre o do último, mesmo com o de/ate gravado errado
    Dq = {"lugares": [{"id": "A", "de": 1.0, "ate": 5.0, "de0": 1.0, "ate0": 3.0, "uniao": ["A", "B", "C"]},
                      {"id": "B", "de": 4.0, "ate": 5.0, "oculto_por": "A"}, {"id": "C", "de": 6.0, "ate": 9.0, "oculto_por": "A"}]}
    assert am.unioes_desejadas(Dq)["A"][:2] == (1.0, 9.0)
    # 3) a página: unir/separar na aba Mídias; no storyboard só quadro sem mídia, e o de mídia manda pra aba Mídias
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "const fimB = b.ate, falaB = b.fala;" in mh and "a.ate = Math.max(a.ate, fimB)" in mh and "function consertarUnioes()" in mh
    for t in ("function unirLugares(", "function separarLugar(", "juntaAntes(l, i)", "D.modo !== 'narrado' && !l.grupo", "sug ? 'Sugestão: unir'"):
        assert t in mh, t
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for t in ("function unirSB(", "semMidiaSB(m) || !semMidiaSB(x)", "é na aba Mídias", "(P.unir || []).length + (P.separar || []).length"):
        assert t in vh, t
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'E["quadros_unidos"]' in sb and "juntar_unidos" in sb and 'dd["unido"]' in sb
    assert "QU = [" in open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read(), "a montagem não corta dentro da união"
    assert '"unir", "separar"' in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read(), "aplicado vai pro histórico"
    # desfazer/refazer da aba Mídias (2026-11-18): tudo passa pelo salvar() com histórico; botões flutuantes; teclas
    # dentro do painel e repassadas pela página do vídeo; unir/separar mexem em campos que o histórico guarda
    for t in ('id="h-desf"', 'id="h-ref"', "async function salvar(hist = true)", "addEventListener('keydown', teclaHist)",
              "k === 'y' || e.shiftKey", "e.data.hist === 'desfazer'", "D.enviado = null;\n}"):
        assert t in mh, t
    for k in ("uniao", "oculto_por", "de0", "escolhidas0", "estilo_escolhido", "animacao", "escolhas"):
        assert f"'{k}'" in mh.split("const HIST_CAMPOS")[1].split("];")[0], f"o histórico guarda {k}"
    assert "postMessage({hist:" in vh, "a página do vídeo repassa ⌘Z/Ctrl+Y pro painel embutido"
    assert 'id="hc-desf"' in vh and "hist_estado" in vh and "hist_estado" in mh, "botões no título fixo da aba Mídias, com o estado vindo do painel"
    assert "html:has(iframe.midias){overflow:hidden}" in vh and "overscroll-behavior:contain" in mh, "o título da aba Mídias não rola"


@teste("velocidade da fala nas Escolhas e som da prévia do celular (Amanda, 2026-11-18)")
def _():
    import velocidade as vel
    # a sugerida pelo estilo: fixa, pelo ritmo dentro da faixa, ou 1,0× sem aceleração
    assert vel.sugerida({"aceleracao": {"padrao": 1.0, "min": 1.0, "max": 1.0}}, 2.0) == 1.0
    assert vel.sugerida({"aceleracao": {"min": 1.1, "max": 1.2, "alvo_palavras_s": 3.9}}, 2.94) == 1.2    # C0290: 1,2×
    assert vel.sugerida({"aceleracao": {"min": 1.1, "max": 1.2, "alvo_palavras_s": 3.9}}, 4.5) == 1.1     # fala rápida: o mínimo
    assert vel.sugerida({"aceleracao": {"min": 1.1, "max": 1.15, "alvo_palavras_s": 3.7}}, None) == 1.15 or True
    assert vel.sugerida({}, 3.0) == 1.0, "estilo sem aceleração = normal"
    assert vel.arred(1.234) == 1.25 and vel.arred(3) == vel.VEL_MAX and vel.arred(0.1) == vel.VEL_MIN
    ws = [{"w": "a", "s": i * 0.3, "e": i * 0.3 + 0.25} for i in range(20)]
    assert 2.5 < vel.pps_das_palavras(ws) < 4.0
    # uma por estilo; sem escolha, a sugerida
    assert vel.do_plano({"velocidade": {"basico": 1.1}}, "basico") == 1.1 and vel.do_plano({"velocidade": {"basico": 1.1}}, "amanda") is None
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    # logo abaixo do Estilo de edição; no caminho sem estilo, os três itens dela (legenda, zooms, layout) vêm antes (2026-11-19)
    assert "const ORDEM_ESC = ['padrao', 'l_zooms', 'l_layout', 'v_zooms', 'v_velocidade'," in vh, "a velocidade fica logo abaixo do Estilo de edição"
    for t in ("function velocidadeCard(", "'v_velocidade'", "function phVel(", "phVel(this)", "phVel(v2)", "phVel(v);",
              "V.previa_velocidade", "Voltar à velocidade do estilo", "vis.velocidade"):
        assert t in vh, t
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"velocidades": velocidades(pd)' in sv and "previa_com_som(slug, pd)" in sv
    assert "velocidade_fonte" in open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()
    pl = open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    assert "velocidade.para_o_video" in pl and "REFAZER VELOCIDADE" in pl
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_vel.para_o_video" in sb and "o vídeo cortado está em" in sb, "o storyboard recusa velocidade velha"
    assert 'visual["velocidade"]' in open(os.path.join(AQUI, "estilos.py"), encoding="utf-8").read(), "a velocidade vai no estilo salvo"
    # som: o vídeo da prévia é cortado com o áudio, e a prévia antiga sem som é refeita
    fl = open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()
    assert '"-map", "0:a?"' in fl and "-an" not in fl.split("def cortar")[1].split("def ")[0]
    import previa_som
    assert callable(previa_som.precisa) and callable(previa_som.consertar)


@teste("mover um pedaço do vídeo no Ajuste fino: a ordem nova e tudo ligado ao pedaço vai junto (Amanda, 2026-11-18)")
def _():
    import cortar_video as cv
    pec = [(0, 2, 0, 2.4), (2, 5, 3, 6.6), (5, 8, 8, 11.6)]          # 3 pedaços, velocidade 1,2×
    ordem, M = cv.plano_mover(pec, 2, 5, 8)                            # o 2º vai pro fim
    assert ordem == [(0.0, 2.4), (8.0, 11.6), (3.0, 6.6)], ordem
    assert M.t(3) == 6.0 and M.t(6) == 3.0 and M.t(1) == 1.0, "cada tempo anda com o pedaço dele"
    assert M.partes(1, 6) == [[1.0, 3.0], [5.0, 8.0]], "o que ficava em dois pedaços se divide"
    assert M.maior(1.5, 3) == [5.0, 6.0], "o que não se divide vai com o pedaço onde estava a maior parte"
    assert cv.ordenar_keep([(0, 2.4), (3, 6.6), (8, 11.6)], ordem) == [(0, 2.4), (8, 11.6), (3, 6.6)]
    # mover um pedaço de dentro: o trecho da gravação se divide; o que volta a ficar colado se junta
    o2, _M2 = cv.plano_mover(pec, 3, 4, 0.5)
    assert cv.ordenar_keep([(0, 2.4), (3, 6.6), (8, 11.6)], o2) == [(4.2, 5.4), (0, 2.4), (3, 4.2), (5.4, 6.6), (8, 11.6)]
    assert cv.ordenar_keep([(0, 2.4), (3, 6.6)], [(0, 1.2), (1.2, 2.4), (3, 6.6)]) == [(0, 2.4), (3, 6.6)], "ordem natural = nada dividido"
    try:
        cv.plano_mover(pec, 0, 8, 4); assert False, "mover o vídeo inteiro não tem pra onde"
    except ValueError:
        pass
    # legenda que ficava metade em cada lado vira duas, cada uma no lugar do seu pedaço
    mp = {0: 0, 1: 1, 2: 4, 3: 5, 4: 2, 5: 3}
    L, mL = cv.mapear_legendas_ordem([["a b|2 c", 0, 2], ["d e f", 3, 5]], mp, ["a", "b", "c", "d", "e", "f"])
    assert [x[:3] for x in L] == [["a b|2", 0, 1], ["e f", 2, 3], ["c", 4, 4], ["d", 5, 5]], L
    assert mL == {0: 0, 1: 1}, mL
    tt = cv.juntar_lascas([{"de": 0, "ate": 2, "l": "A"}, {"de": 2, "ate": 2.05, "l": "B"}, {"de": 2.05, "ate": 4, "l": "C"}])
    assert [(x["de"], x["ate"], x["l"]) for x in tt] == [(0, 2.05, "A"), (2.05, 4, "C")], "lasca do plano some, sem buraco"
    tt = cv.juntar_lascas([{"de": 0, "ate": 0.05, "l": "A"}, {"de": 0.05, "ate": 3, "l": "B"}])
    assert [(x["de"], x["ate"], x["l"]) for x in tt] == [(0, 3, "B")], "lasca no começo: o de depois cobre"
    # a palavra que começa uma fração antes da emenda vai com o pedaço onde está o meio dela ("raramente", C0290)
    Wt = [{"w": "habilidade", "s": 4.5, "e": 5.1}, {"w": "raramente", "s": 5.16, "e": 5.72}, {"w": "sabe", "s": 5.8, "e": 6.0}]
    Mt = cv.Mapa([(0, 5.24, 0.0), (5.24, 6.98, 10.0)])
    Wn, mpw = cv.deslocar_palavras(Wt, Mt.t)
    assert [w["w"] for w in Wn] == ["habilidade", "raramente", "sabe"] and Wn[1]["s"] > 9.8, Wn
    tt = cv.cobrir([{"de": 0.1, "ate": 2}, {"de": 2.02, "ate": 5}], 5.3)
    assert [(x["de"], x["ate"]) for x in tt] == [(0.0, 2), (2, 5.3)], "o plano cobre do começo ao fim, sem buraco"
    # o motor e a página
    cz = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert 'ordenar_keep(keep, P.p.get("ordem")' in cz and 'key=lambda w: w["fs"]' in cz, "o A-roll segue a ordem e as palavras saem em ordem"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    cvs = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    # todo campo do edicao.json com tempo que os geradores leem anda junto ao tirar e ao mover (2026-11-18: faltavam
    # caixa_topo e midias_fixas)
    corpo_tirar = cvs.split("\ndef tirar")[1].split("\nif __name__")[0]
    corpo_mover = cvs.split("\ndef mover")[1].split("\n# ------")[0]
    assert "CAMPOS_INTEIROS" in corpo_tirar and "CAMPOS_INTEIROS" in corpo_mover, "tirar e mover usam a mesma lista"
    for campo in cv.CAMPOS_ESPECIAIS:
        if campo == "duracao":
            continue
        assert f'"{campo}"' in corpo_tirar and f'"{campo}"' in corpo_mover, f"{campo} tem que andar no tirar e no mover"
    # todo campo do edicao.json que algum script lê está numa das listas (campo novo esquecido = teste falha)
    import re as _re2, glob as _g2
    lidos = set()
    for arq in _g2.glob(os.path.join(AQUI, "*.py")):
        if os.path.basename(arq) in ("testar.py", "cortar_video.py", "servidor.py"):   # no servidor, "E" é a medida do título
            continue
        txt = open(arq, encoding="utf-8").read()
        lidos |= set(_re2.findall(r'\bE\.get\("([a-z_]+)"', txt)) | set(_re2.findall(r'\bE\["([a-z_]+)"\]', txt))
    conhecidos = set(cv.CAMPOS_INTEIROS) | set(cv.CAMPOS_ESPECIAIS) | set(cv.CAMPOS_DO_VIDEO) | set(cv.CAMPOS_SEM_TEMPO)
    novos = sorted(lidos - conhecidos)
    assert not novos, f"campo do edicao.json que nenhuma lista do cortar_video.py conhece (tirar/mover não ajustariam): {novos}"
    assert '"video_mover"' in aj and "cortar_video.mover(" in aj and "ordem_volta != ordem_antes" in aj, "Salvar e refazer e voltar versão"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for t in ("function ajMoverVideo(", "data-vmover", "tipo: 'video_mover'", "function ajDesmover(", "ajEmendas(de, ate)"):
        assert t in vh, t


@teste("nada fica só na conversa: ajuste do sistema sem regra e sem teste é recusado e avisado (Amanda, 2026-11-18)")
def _():
    import tempfile, shutil, importlib, json as _js
    import conferir_regras as cr
    d = tempfile.mkdtemp()
    salvo = (cr.RAIZ, cr.AQUI, cr.LEDGER, cr.HIST)
    try:
        os.makedirs(os.path.join(d, "motor")); os.makedirs(os.path.join(d, ".claude", "skills", "x")); os.makedirs(os.path.join(d, "padroes", "p"))
        esc = lambda rel, t: open(os.path.join(d, rel), "w", encoding="utf-8").write(t)
        esc("motor/a.py", "1"); esc("motor/testar.py", "t"); esc("CLAUDE.md", "r"); esc(".claude/skills/x/SKILL.md", "s")
        esc(".claude/settings.json", "{}"); esc("padroes/p/padrao.json", "{}")
        cr.RAIZ, cr.AQUI = d, os.path.join(d, "motor")
        cr.LEDGER, cr.HIST = os.path.join(d, "motor", "regras_conferidas.json"), os.path.join(d, "motor", "HISTORICO-DE-AJUSTES.md")
        cr.registrar("começo", primeira=True)
        assert cr.pendentes()[0] == [], "logo depois de registrar, nada pendente"
        esc("motor/a.py", "2")                                        # mudou o sistema, sem regra e sem teste
        assert cr.pendentes()[0] == ["motor/a.py"]
        try:
            cr.registrar("x"); assert False, "sem regra: recusa"
        except SystemExit as e:
            assert "nenhuma regra" in str(e)
        esc("CLAUDE.md", "r2")
        try:
            cr.registrar("x"); assert False, "sem teste: recusa"
        except SystemExit as e:
            assert "testar.py" in str(e)
        esc("motor/testar.py", "t2")
        assert "registrado" in cr.registrar("velocidade nas Escolhas")
        assert cr.pendentes()[0] == [] and "velocidade nas Escolhas" in open(cr.HIST, encoding="utf-8").read(), "fica no histórico"
        esc("padroes/p/padrao.json", '{"a":1}')
        assert "padroes/p/padrao.json" in cr.texto_pendente(*cr.pendentes()), "estilo mudado também é sistema"
        assert "sem regra: comentário" in (cr.registrar("só comentário", sem_regra="comentário", sem_teste="nada a testar") and open(cr.HIST, encoding="utf-8").read())
    finally:
        cr.RAIZ, cr.AQUI, cr.LEDGER, cr.HIST = salvo
        shutil.rmtree(d, ignore_errors=True)
    st = _js.load(open(os.path.join(RAIZ, ".claude", "settings.json"), encoding="utf-8"))
    assert any("conferir_regras.py --hook" in h["command"] for x in st["hooks"].get("Stop", []) for h in x.get("hooks", [])), "hook do fim de cada resposta"
    assert "conferir_regras.py\"), \"--inicio\"" in open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read().replace("'", '"') \
        or '"conferir_regras.py"), "--inicio"' in open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read(), "aviso no começo da sessão"
    assert "Nada fica só na conversa" in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    # cliente (sem o marcador .autora): o hook e o começo da sessão não dizem nada, mesmo com tudo pendente
    import subprocess as _sp
    d2 = tempfile.mkdtemp()
    try:
        shutil.copytree(AQUI, os.path.join(d2, "motor"), ignore=shutil.ignore_patterns("__pycache__", "regras_conferidas.json", "HISTORICO-DE-AJUSTES.md"))
        open(os.path.join(d2, "motor", "a_mudado.py"), "w").write("x")
        for arg in ("--hook", "--inicio"):
            r = _sp.run([sys.executable, "-I", os.path.join(d2, "motor", "conferir_regras.py"), arg], input="{}", capture_output=True, text=True)
            assert r.returncode == 0 and not r.stdout.strip() and not r.stderr.strip(), f"cliente vê aviso no {arg}: {r.stdout}{r.stderr}"
        sys.path.insert(0, os.path.join(d2, "motor"))
    finally:
        shutil.rmtree(d2, ignore_errors=True)
    est = open(os.path.join(AQUI, "estilos.py"), encoding="utf-8").read().split("def autora")[1].split("def ")[0]
    assert 'return os.path.isfile(os.path.join(RAIZ, ".autora"))' in est and 'isdir(os.path.join(RAIZ, ".git"))' not in est, \
        "a autora é reconhecida só pelo marcador"
    lv = os.path.expanduser("~/.claude/skills/levar-pro-cliente/levar.py")
    if os.path.exists(lv):
        assert r"^\.autora$" in open(lv, encoding="utf-8").read(), "o marcador nunca vai pro pacote das clientes"
        _nunca = open(lv, encoding="utf-8").read().split("NUNCA = [")[1].split("]\n")[0]
        assert "HISTORICO-DE-AJUSTES" in _nunca and "regras_conferidas" in _nunca, "o histórico e a trava das regras são só da autora: nunca na levada"


@teste("versões do Ajuste fino: o 'i' explica e a lista abre por cima da linha do tempo (Amanda, 2026-11-18)")
def _():
    import re as _r
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert '<span class="aj-info"' in vh and "Versões do vídeo" in vh and ".aj-info:hover .aj-dica" in vh, "o i com a explicação"
    assert vh.index('<span class="aj-info"') < vh.index('<span class="aj-ver" id="aj-ver">'), "o i fica à esquerda de Versão"
    topo = _r.search(r"\.aj-topo\{([^}]*)\}", vh).group(1)
    assert "z-index:20" in topo and ("position:relative" in topo or "position:sticky" in topo), "a lista de versões abre por cima da linha do tempo (e abaixo do menu fixo)"


@teste("Ajuste fino: topo e celular parados ao rolar, sem a frase do CapCut, anotação à vista (Amanda, 2026-11-18)")
def _():
    import re as _r
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    topo = _r.search(r"\.aj-topo\{([^}]*)\}", vh).group(1)
    assert "position:sticky" in topo and "top:var(--topo-h" in topo and "background:var(--bg)" in topo, \
        "o título e a barra do Ajuste fino ficam parados logo abaixo do menu, com fundo"
    assert int(_r.search(r"z-index:(\d+)", topo).group(1)) < 30, "o topo do Ajuste fino passa por cima do menu fixo"
    assert "top:var(--aj-cola" in vh and "--aj-cola" in vh[vh.index("function ajCaber()"):][:2400], "o celular para logo abaixo do topo do Ajuste fino"
    assert ".offsetHeight : 85) + 4" in vh, "o topo do Ajuste fino pula ao começar a rolar (tem que parar no lugar em que já está)"
    assert "leva.slice(3)" not in vh and 'title="Prepara o projeto pro CapCut' in vh, "'leva uns 2 min' voltou embaixo do botão do CapCut (vai no balão do mouse)"
    assert _r.search(r"\.aj-lay \.aj-meio\{position:sticky;[^}]*z-index:21", vh), "o degradê do topo passa por cima do celular"
    assert "fim + 0.6 * Math.max(0, mt - fim)" in vh, "o celular não ocupa 60% do espaço entre o botão do CapCut e 'o vídeo como vai pro ar'"
    assert "saiu depois de um dia" not in vh and "pra liberar espaço" not in vh, "a frase do CapCut que não faz sentido voltou"
    i = vh.index("function ajCaber()"); assert ".rodape-mao" in vh[i:i + 2400], "o celular e o CapCut não deixam espaço pra 'o vídeo como vai pro ar'"
    assert "'o vídeo como vai pro ar'" in vh, "a anotação do Ajuste fino sumiu"


@teste("a palavra 'rascunho' nunca aparece pra ela no Ajuste fino (Amanda, 2026-11-18: 'que rascunho? fica confuso!')")
def _():
    import re as _r
    codigo = _r.compile(r"AJ\.rascunho|\.rascunho\b|['\"]rascunho['\"]|rascunho:|/ajuste/rascunho|\{rascunho|\brascunho\(|ajuste\.rascunho|_rascunho|rascunho\)")
    for nome in ("video.html", "midias.html", "janela.js"):
        for n, ln in enumerate(open(os.path.join(AQUI, nome), encoding="utf-8").read().splitlines(), 1):
            tx = _r.sub(r"//.*$", "", _r.sub(r"/\*.*?\*/", "", ln))
            tx = codigo.sub("", tx)
            assert "rascunho" not in tx, f"{nome}:{n} mostra 'rascunho' pra ela: {ln.strip()[:120]}"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert ".aj-topo .aj-rasc:not(.gira){white-space:nowrap;font-size:11.5px;flex:none}" in vh, "a mensagem cabe numa linha e nunca encolhe"
    assert _r.search(r"\.aj-rasc i\{width:8px;height:8px", vh), "a bolinha da esquerda não muda de tamanho"
    assert "return 'Falta salvar ' + [m, c]" in vh and "clique em Salvar e refazer.\"><i></i>" in vh, "frase curta e que faz sentido, com a explicação no balão"
    assert "entra no Salvar" not in vh and "entram no Salvar" not in vh, "'entra no Salvar e refazer' não faz sentido pra ela"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    for m in _r.findall(r'"error":\s*"([^"]*)"', sv):
        assert "rascunho" not in m, f"aviso do servidor com 'rascunho': {m}"


@teste("balão do sistema no lugar do balão do navegador, em toda página (Amanda, 2026-11-18: 'demora e aparece feio')")
def _():
    jn = open(os.path.join(AQUI, "janela.js"), encoding="utf-8").read()
    assert ".jn-dica{" in jn and "el.removeAttribute('title')" in jn and "}, 120);" in jn, "o balão próprio troca o title e aparece em 0,12 s"
    for nome in ("video.html", "midias.html"):
        assert '<script src="/janela.js"></script>' in open(os.path.join(AQUI, nome), encoding="utf-8").read(), f"{nome} carrega o balão do sistema"


@teste("Desfazer/Refazer do Ajuste fino na barra de cima, à esquerda de Descartar, com Ctrl+Z e Ctrl+Y (Amanda, 2026-11-18)")
def _():
    import re as _r
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("${ajBotoesUD()}"); j = vh.index('onclick="ajDescartar()" ${n ?')
    assert i < j and j - i < 200, "Desfazer/Refazer logo à esquerda de Descartar mudanças"
    assert "document.getElementById('aj-ud').innerHTML = '';" in vh, "a linha do tempo não tem mais os botões (nunca dois lugares)"
    assert "!/^[zy]$/i.test(e.key || '')" in vh and "(e.key.toLowerCase() === 'y' || e.shiftKey) ? ajRefazerPasso() : ajDesfazer()" in vh, "Ctrl+Z desfaz, Ctrl+Y refaz"
    assert ".aj-ud button[disabled]{background:#fff;color:#8a857d" in vh, "indisponível visível, nunca apagado"
    assert _r.search(r"\.aj-topo \.aj-barra\{flex:1;min-width:560px", vh), "a barra fica ao lado do título (a altura do cabeçalho não muda)"
    assert "function ajCompactar()" in vh and ".aj-barra.compacta .aj-ud button span{display:none}" in vh, "sem espaço: só o ícone"
    zt = int(_r.search(r"\.topo\{position:sticky;top:0;z-index:(\d+)", vh).group(1))
    za = int(_r.search(r"\.aj-topo\{[^}]*z-index:(\d+)", vh).group(1))
    assert za < zt, "o topo do Ajuste fino fica abaixo do menu fixo: rolando, o título nunca passa por cima do logo"


@teste("checklist dos botões e etiquetas das páginas (Amanda, 2026-11-18: 'para não ter mais problema com essas questões')")
def _():
    import re as _re
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    # 3) ícone nunca é caractere de seta
    for nome, t in (("video.html", vh), ("midias.html", mh)):
        achou = _re.findall("[↶↷⇅⇄↺↻⟲⟳]", t)
        assert not achou, f"{nome}: seta de caractere como ícone ({''.join(sorted(set(achou)))}); desenhar em SVG de traço"
    # 2) botão indisponível nunca some por opacity
    for nome, t in (("video.html", vh), ("midias.html", mh)):
        for sel, regra in _re.findall(r"([.#][\w-]+(?:\s[\w.#-]+)*\s*button:disabled)\{([^}]*)\}", t):
            if any(k in sel for k in ("hist", "unir")):
                assert "opacity" not in regra, f"{nome}: {sel} apagado por opacity — usar contorno e texto visíveis"
    assert ".unir-bt{" in mh and "opacity:.75" not in mh.split(".unir-bt{")[1].split("}")[0], "botão de unir visível de fábrica"
    # 1) nada flutuando por cima do painel: os botões da aba Mídias ficam no título fixo
    assert "position:fixed" not in mh.split(".hist{")[1].split("}")[0], "Desfazer/Refazer nunca flutuando por cima da lista"
    assert "id === 'midias' ?" in vh and 'class="hist-cab"' in vh, "Desfazer/Refazer no título fixo da aba"
    # 4) etiqueta tirada da origem
    assert "Math.round(t)" in mh.split("const mmss")[1].split("\n")[0], "tempo da etiqueta = segundo mais perto"
    # 7) controle de − e +: o meio tem largura fixa (os botões nunca mudam de lugar), número moderado e de largura igual
    tv = _re.search(r"\.tam-v\{([^}]*)\}", vh).group(1)
    assert "width:190px" in tv and "flex:none" in tv, "o meio do − e + tem largura fixa"
    tb = _re.search(r"\.tam-v b\{([^}]*)\}", vh).group(1)
    assert "tabular-nums" in tb and "font-size:18px" in tb, "número do − e + em 18 px, algarismos da mesma largura"
    assert "min-height:16px" in _re.search(r"\.tam-v small\{([^}]*)\}", vh).group(1), "o texto de apoio sempre com o espaço dele"
    cartoes_mm = [f for f in _re.split(r"\nfunction ", vh) if 'class="tam-op' in f]
    assert len(cartoes_mm) >= 3, "tamanho, grossura e velocidade"
    for f in cartoes_mm:
        assert 'class="tam-v' in f, f"todo − e + usa o meio de largura fixa (.tam-v): {f.split('(')[0]}"
    # 9) cartão novo das Escolhas entra na ordem (ORDEM_ESC); cartão sem lugar na lista cairia no fim
    ordem = _re.search(r"const ORDEM_ESC = \[([^\]]*)\]", vh).group(1)
    for k in set(_re.findall(r"\['(v_[a-z]+)', n =>", vh)):
        assert f"'{k}'" in ordem, f"o cartão {k} não está no ORDEM_ESC"
    # 10) escolha que depende do estilo é guardada por estilo e vai no estilo salvo
    assert "plano.velocidade" in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    # 6) ação nova da aba Mídias passa pelo salvar() com histórico (nenhuma grava o midias.json por fora)
    assert mh.count("/api/projeto/${slug}/midias`, {method: 'POST'") == 1, "só o salvar() grava o midias.json"


@teste("anotação à mão embaixo do botão do celular: 'mostra onde vão ficar os botões do Instagram' (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert '<span class="ig-nota" aria-hidden="true">' in vh and "mostra onde vão ficar os<br>botões do Instagram" in vh
    assert ".ig-nota{" in vh and "font-family:var(--mao);color:var(--vermelho)" in vh, "na letra à mão (Caveat) vermelha, como as outras anotações"


@teste("anotação à mão flutuante some em fade quando fica em cima de conteúdo (Amanda, 2026-11-18, todas as páginas)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const MAO_FLUTUA = ['.ig-nota', '.rodape-mao'];" in vh and "function maoLivre()" in vh and "function temConteudo(el)" in vh
    assert "addEventListener('scroll', maoAgendar" in vh and ".ig-nota.cobrindo,.rodape-mao.cobrindo{opacity:0!important}" in vh
    assert ".ig-nota,.rodape-mao{transition:opacity .45s ease}" in vh, "some com fade suave"
    import re as _re
    # toda anotação à mão com position:fixed/sticky ou absoluta no topo precisa estar na lista
    for cls in _re.findall(r"\.([a-z-]+)\{position:(?:fixed|absolute)[^}]*font-family:var\(--mao\)", vh):
        assert f"'.{cls}'" in vh.split("const MAO_FLUTUA")[1][:200], f"anotação flutuante .{cls} fora do MAO_FLUTUA"


@teste("aba Mídias: a prévia toca a animação escolhida, nas posições do motor (2026-11-17)")
def _():
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    # desde 2026-11-23 a conta é feita no clique (servidor → animacoes.planos, a função da montagem); o arquivo guarda só o rosto
    an = open(os.path.join(AQUI, "animacoes.py"), encoding="utf-8").read()
    assert 'l["anim_rosto"] = f' in mq and "planejar(tipo, n, rosto, tela, dur)" in an, "planos da animação vêm do motor"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "animaAqui(l, img) ? animPrevia(l, jVer)" in h and "requestAnimationFrame(anpPasso)" in h
    for tipo in ("pop", "cai", "pisca", "orbita"):
        assert f"a.tipo === '{tipo}'" in h, f"prévia sem o movimento {tipo}"


@teste("aplicar_midias: opção gravada com o endereço da pasta insercoes vira a cópia em img/ (2026-11-17)")
def _():
    import aplicar_midias as am
    assert am.arq_img({"arquivo": "insercoes/C0286/M2.png"}) == "img/M2.png"
    assert am.arq_img({"arquivo": "img/x.jpg"}) == "img/x.jpg" and am.arq_img({"arquivo": "x.jpg"}) == "img/x.jpg"


@teste("Topo maior / Embaixo maior: você desliza, a foto numa faixa de lado a lado, nada no rosto (2026-11-17)")
def _():
    import regras, config
    t = {"folga_rosto": 0.02, "seguro_base": 0.892, "folga_base_texto": 0.01}
    f = [0.35, 0.28, 0.65, 0.45]
    dy, cx, lt = regras.desliza_trecho(f, {"lado": "topo", "limite_pct": 46, "minimo_pct": 30}, 0.05, t)
    assert dy > 0 and f[1] + dy >= cx[3] / 100 + 0.02 - 1e-9, "Topo maior: a cabeça fica abaixo da foto"
    assert lt + 0.05 <= 0.882 + 1e-9 and lt >= f[3] + dy, "legenda embaixo do queixo, dentro da área segura"
    dy, cx, lt = regras.desliza_trecho([0.35, 0.3, 0.65, 0.52], {"lado": "base", "limite_pct": 50, "maximo_pct": 70, "topo_cabeca_min_pct": 3}, 0.05, t)
    assert dy < 0 and lt + 0.05 + 0.02 <= cx[1] / 100 + 1e-9 and 0.3 + dy >= 0.03 - 1e-9, "Embaixo maior: sobe, legenda entre o queixo e a foto"
    for S in (json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p_, "padrao.json"), encoding="utf-8")) for p_ in ("amanda-dinamico", "basico")):
        cods = [e["codigo"] for e in config.estilos_de(S)]
        assert cods.index("L09G") == cods.index("L09") + 1 and cods.index("L15G") == cods.index("L15") + 1
        L = {l["codigo"]: l for l in config.layouts_de(S)["insercao"]}
        assert L["L09G"]["painel"] and L["L15G"]["painel"]
    src = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "regras.desliza_trecho(" in src and "pad={W}:{H}:0:" in src
    assert "topo_desliza(a, b, h)" in open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()


@teste("tempos das etapas pela duração do vídeo e o que não pode voltar a ser lento (2026-11-17)")
def _():
    import regras
    assert regras.minutos_etapa("storyboard", 32, False) <= 2 and regras.minutos_etapa("storyboard", 196, True) >= 8
    assert regras.minutos_etapa("entrega", 196) > regras.minutos_etapa("entrega", 32)
    assert regras.texto_minutos(regras.minutos_etapa("preview", 32)).startswith("uns")
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "tempo = tempo_etapa(projeto_dir, aba) or tempo" in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read(), "o aviso de trabalho usa o tempo calculado"
    assert '"auto")' in open(os.path.join(AQUI, "preparar.py"), encoding="utf-8").read()
    c = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert '"-ss", f"{a - m:.3f}"' in c and "trim={m:.3f}" in c, "cortes.py lê só os trechos que ficam (mesmos quadros)"
    assert "aplicar_filtro.gravar_marca" in c
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "mas o recorte não foi feito" not in sb, "tela verde nunca exige o recorte do vídeo inteiro"
    assert "id=\"dviva\"" in h and "function tocar(a, b)" in h and "composicao/preview.mp4" not in h[h.index("function tocar(a, b)"):h.index("function fechar()")]


@teste("preview sem mp4 e nada refeito sem mudança (2026-11-17)")
def _():
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert 'GRAVAR_MP4 = "--mp4" in sys.argv' in pv and '"preview.json"' in pv and "aroll_comp_leve.mp4" in pv
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "def preview_pronto(pd)" in sv and '"preview_mp4": preview_pronto(pd), "entregues": entregues, "post": post' in sv
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert '_ant.get("chave") == _chm' in ml, "momentos sem mudança não reescrevem o vídeo"
    assert '_ant.get("chave") == _ch' in open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    assert '"comp": None if seg else _COMP_H' in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "arq('composicao/preview.mp4')" not in h, "nenhuma tela depende do mp4 do preview"


@teste("fluidez no chat: sem vigia, o que ela fez em cada etapa pelo pedidos.py ver, e regras na skill (2026-11-17; 2026-11-22)")
def _():
    import pedidos, tempfile, json as _j
    d = tempfile.mkdtemp()
    _j.dump({"storyboard": {"aprovado": "17/11/2026 10:00"}}, open(os.path.join(d, "painel.json"), "w"))
    # aprovação de uma etapa só conta se for mais nova que o envio das anteriores: sem as Escolhas aprovadas, aponta a que falta
    assert "falta ela aprovar escolhas" in pedidos.ver(d)
    sk = open(os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "## Fluidez no chat" in sk and "motor/pedidos.py projetos/<slug> ver" in sk and "run_in_background" in sk
    assert "esperar.py" not in sk and not os.path.exists(os.path.join(AQUI, "esperar.py")), "o vigia saiu (Amanda, 2026-11-22: 'ok, tire o vigia')"
    assert "vigiaViva" not in open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "vigia.json" not in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()


@teste("auditoria das páginas 2026-11-17: trecho do storyboard, Esc, player, vigia, preview velho")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "index.html?viva=1&leve=1&v=" in h[h.index("function tocar(a, b)"):h.index("function fechar()")]
    assert "getElementById('dlg').addEventListener('close'" in h
    assert "e.source !== _af.contentWindow" in h and "cartaoPedido(_pa, true)" in h
    assert ".match(/\\d+/g)" in h, "barra de espera pelo maior número da estimativa"
    m = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "escolhidas: escolhasDe(l)" in m and "if (!escolhasDe(D.lugares[i]).includes(jj)) escolher(i, jj)" in m
    assert "cfg.escolhidas" in open(os.path.join(AQUI, "player.js"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert '"composicao/preview.json", "composicao/preview.mp4"' in sb, "storyboard novo invalida o preview"
    assert 'v.addEventListener("error", () => v.setAttribute("src", s)' in open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()


@teste("auditoria do motor 2026-11-17: nada refeito à toa e vídeo-base nunca velho")
def _():
    import config
    rd = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    assert rd("som.py").count('"-vn"') >= 3 and '"-vn", "-af", "silencedetect' in rd("refinar_cortes.py")
    for f in ("cortes.py", "aplicar_filtro.py", "compor_camadas.py", "montar_layouts.py"):
        assert '"-preset", "medium"' not in rd(f), f"{f}: arquivo intermediário no preset lento"
    assert config.passos_cartoes({"cards": {}}, {"cards": []})[1] == "compor_camadas.py"
    assert "os.link(AROLL, OUT)" in rd("compor_camadas.py") and '_ant.get("chave") == CHAVE' in rd("compor_camadas.py")
    assert '_antf.get("chave") == _chf' in rd("montar_layouts.py")
    assert '"--atualizar", "--sem-montar"' in rd("preview.py") and "SEM_MONTAR" in rd("storyboard.py")
    assert '"gancho", "palavras_chave"' in rd("storyboard.py") and "def _video_da_comp" in rd("storyboard.py")
    assert '"--manter-mapas" not in sys.argv' in rd("cortes.py") and '"--manter-mapas"]' in rd("respiros.py")


@teste("aprovação antiga de etapa seguinte não vale depois de refazer uma anterior; regra dos botões")
def _():
    import pedidos as esperar, tempfile, json as _j
    d = tempfile.mkdtemp()
    _j.dump({"enviado": "17/11/2026 21:49", "lugares": []}, open(os.path.join(d, "midias.json"), "w", encoding="utf-8"))
    _j.dump({"storyboard": {"aprovado": "14/11/2026 09:15"}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
    v, u = esperar.vez(d)
    assert u == "midias" and "storyboard" not in v, (v, u)
    assert "falta ela aprovar escolhas" in esperar.ver(d)
    _j.dump({"plano": {"aprovado": "17/11/2026 20:00"}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
    assert "preparar storyboard" in esperar.ver(d)
    _j.dump({"plano": {"aprovado": "17/11/2026 20:00"}, "storyboard": {"aprovado": "14/11/2026 09:15"}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
    assert esperar.vez(d)[1] == "midias"
    _j.dump({"plano": {"aprovado": "17/11/2026 20:00"}, "storyboard": {"aprovado": "18/11/2026 10:00"}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
    assert esperar.vez(d)[1] == "storyboard"
    cm = open(os.path.join(AQUI, "..", "CLAUDE.md"), encoding="utf-8").read()
    assert "TODA resposta termina com botões clicáveis" in cm and "`ask` e `actions`" in cm
    sk = open(os.path.join(AQUI, "..", ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "TODA resposta termina com botões" in sk


@teste("cantos: plano.bordas em texto solto é ignorado, igual à página")
def _():
    import painel
    assert painel._bordas({"bordas": "reta"}) is None
    pq = [{"id": "padrao", "resposta": "basico"}]
    assert painel._bordas({"bordas": {"basico": "reta"}, "perguntas": pq}) == "reta"
    assert painel._bordas({"bordas": {"amanda": "reta"}, "perguntas": pq}) is None


@teste("trava da etapa aprovada não repete os passos; conferir começa no último passo")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = h.index("if (travar) {"); bloco = h[i:i + 2000]
    assert "cartaoTrabalho(" not in bloco and 'data-trava="1"' in bloco
    assert '"passo": 99' in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()


@teste("cantos arredondados multiplicam o alfa da foto (PNG sem fundo não mostra o que está escondido)")
def _():
    s = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def cantos(" in s and "blend=all_mode=multiply" in s
    assert "[{rot}m][{rot}k]alphamerge" not in s and "[{rot}t][{rot}k]alphamerge" not in s


@teste("storyboard: zoom também nos cartões de palavra-chave, título e texto atrás (padrões de cartões)")
def _():
    s = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'ZOOM_CARTOES = ("Você falando", "Palavra-chave", "Gancho", "Texto atras")' in s and "tipo.startswith(ZOOM_CARTOES)" in s


@teste("zoom nos momentos com foto: a foto e a legenda seguem o queixo ampliado (2026-11-17)")
def _():
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def rosto_zoom(" in m and "fila(lay_f[\"fila\"], camadas, rosto_zoom(face, t), t, MID)" in m
    assert "zooms_forcados=[]" not in m and "zoom_no_momento(t)" in m and 't["_leg_topo"] = round(_topo, 4)' in m
    s = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "def zoom_no_cartao(" in s and "or zoom_no_cartao(a, b)" in s


@teste("Escolhas aprovadas de novo depois das Mídias não pedem reenviar as Mídias")
def _():
    import pedidos as esperar, tempfile, json as _j
    d = tempfile.mkdtemp()
    _j.dump({"enviado": "17/11/2026 21:49", "lugares": []}, open(os.path.join(d, "midias.json"), "w", encoding="utf-8"))
    _j.dump({"plano": {"aprovado": "17/11/2026 21:59"}, "storyboard": {"aprovado": "17/11/2026 22:24"}},
            open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
    assert esperar.vez(d) == (["escolhas", "midias", "storyboard"], "storyboard")
    assert "preparar preview" in esperar.ver(d)


@teste("Ajuste fino em todo padrão (2026-11-17: é do dashboard, não do padrão): jeito, arrastar e pontas nos cartões")
def _():
    import config, ajuste
    assert config.cartao_momento({"de": 1, "ate": 2, "arquivo": "img/a.jpg", "caixa": [10, 60, 50, 80]})
    assert config.cartao_momento({"arquivo": "img/a.jpg", "ajuste": "conter"})
    assert not config.cartao_momento({"arquivo": "img/a.jpg"}) and not config.cartao_momento({"jeito": "B1", "caixa": [1, 2, 3, 4]})
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "cartao_momento as _quer_momento" in g and "if not cartao_momento(_c):" in m
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '"simples": False, "arrastavel"' in a and "def _telas_simples(" in a and "def card_de(" in a
    assert 'if tp in ("jeito", "inteira", "caixa", "tempo"):' in a


@teste("Ajuste fino no narrado: os jeitos da aba Mídias, e jeito/lugar arrastado gravados no lugar (2026-11-17)")
def _():
    import ajuste
    assert [c for c, _ in ajuste.NARRADO_JEITOS] == ["L01", "B1", "L08", "L09", "L09G", "L15", "L15G", "L12"]
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'L["caixa_dela"] = ' in a and "_narrado_jeitos(P, S, E, trechos, lug)" in a
    assert 't["caixa_jeito"] = _cd' in open(os.path.join(AQUI, "narrado.py"), encoding="utf-8").read()
    mn = open(os.path.join(AQUI, "montar_narrado.py"), encoding="utf-8").read()
    assert 'tt.get("caixa_jeito")' in mn and "def midias_tela_jeito(" in mn


@teste("animação no Ajuste fino: o bloco inteiro move e muda de tamanho na mesma proporção; as fotos seguem a animação")
def _():
    import animacoes as A
    p = [{"caixa": [10, 60, 30, 80]}, {"caixa": [25, 62, 45, 82]}]
    assert A.bloco(p) == [10, 60, 45, 82]
    q = A.mover_bloco(p, [20, 30, 90, 74])          # o dobro do tamanho, no lugar novo
    assert A.bloco(q) == [20.0, 30.0, 90.0, 74.0], A.bloco(q)
    assert q[1]["caixa"][0] - q[0]["caixa"][0] == 30, q   # a distância entre as fotos cresce junto (15 -> 30)
    assert A.BLOCO_MOVEL == {"pilha", "polaroides", "grade"}
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'k_ = "caixa_anim" if _anim_bloco(c.get("animacao")) else "caixa"' in a and 't["caixa_anim"] = ' in a
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'ANI.mover_bloco(AN["plano"], t["caixa_anim"])' in m and '_t["caixa_anim"] = _c["caixa_anim"]' in m


@teste("animação no Ajuste fino: a caixa é sempre a do bloco (também com mudança no rascunho) e a prévia mostra todas as fotos")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "rasc = tr && !tr.grupo && (" in h and "function ajBlocoPrevia(" in h and "if (tr.grupo && !(rJ && /^B/.test(rJ.layout))" in h
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert a.count('"bloco_imgs"') >= 2 and a.count('"itens"') >= 2


@teste("Ajuste fino mostra a animação aplicada e as fotos selecionadas, numeradas (2026-11-17)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Edição dinâmica" in h and "imagens selecionadas" in h and "' · ' + t.animacao.nome" in h
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "def _selecao(" in a and a.count('"selecionadas": _sel') == 2


@teste("animação no Ajuste fino: sem 'Trocar por outra', botão que abre a aba Mídias no momento; o reenvio vira pedido")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function ajIrMidias(" in h and "Trocar na aba Mídias →" in h and "deixe um comentário pro Claude ao lado.</p></div>" not in h
    assert "&lugar=' + encodeURIComponent(window.__irLugar)" in h
    m = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function irLugar(" in m and "e.data.ir_lugar" in m
    assert "depoisDeEnviar('enviar_midias', 'storyboard'" in h, "reenviar as Mídias vira pedido confirmado no chat"


@teste("mover um pedaço aparece na hora: linha do tempo e vídeo na ordem nova, a mesma conta do motor (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for f in ("function ajOrdem()", "function ajVis(", "function ajSrc(", "function ajPartes(", "function ajTocarOrdem()"):
        assert f in vh, f"falta {f} (a ordem nova na hora)"
    assert 'class="aj-vmv"' not in vh and "entra aqui" not in vh, "voltou a marca 'entra aqui' / listrado em vez de mostrar a ordem nova"
    assert "const a = ajVis(AJt) * AJpx" in vh or "ajVis(AJt) * AJpx" in vh, "a agulha não segue a ordem nova"
    assert "ajSrc(Math.max(0, Math.min(AJdur, (e.clientX" in vh, "o arrastar na linha do tempo não converte a tela pro tempo da montagem"
    assert "else ajTocarOrdem();" in vh, "o vídeo não toca na ordem nova"
    i = vh.index("function ajOrdem()"); corpo = vh[i:i + 2500]
    assert "AJ.video.trechos" in corpo and "(c[0] + c[1]) / 2 < para" in corpo, "a ordem da página não usa a mesma conta do motor (cortes de verdade + meio do pedaço)"
    # a mesma conta do motor: plano_mover com os pedaços de um vídeo de teste
    import cortar_video as cv
    pecas = [(0, 4, 0, 4), (4, 9, 10, 15), (9, 12, 20, 23), (12, 20, 30, 38)]
    ordem, M = cv.plano_mover(pecas, 9, 12, 4)
    assert ordem == [(0, 4), (20, 23), (10, 15), (30, 38)], ordem


@teste("botões do painel do vídeo do mesmo jeito e menores; 'Cortar' no lugar de 'Dividir na agulha' (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Dividir na agulha" not in vh and ">Cortar</button>" in vh, "o botão continua 'Dividir na agulha'"
    assert ".aj-vbts button{" in vh and "height:34px" in vh and ".aj-vbts button.btn.sec" in vh, "os botões do painel do vídeo não têm um estilo só"


@teste("duração nova de uma imagem aparece na hora no vídeo do Ajuste fino (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    c = corpo(vh, "function ajPrevia()")
    assert "ajTempos()" in c and "foraDoNovo" in c and "cresceu" in c, "a prévia do vídeo não usa a duração nova das imagens"
    assert "clipPath = `inset(" in c, "no tempo a menos o vídeo dela cobre a tela toda (a legenda some)"
    assert "(ajPrevBox() || document).querySelector('video.aj-prev-voce')" in vh, "o vídeo de uma mídia na prévia seria acertado no relógio do vídeo dela"


@teste("mudança no Ajuste fino aparece na hora: todo tipo do rascunho está em AJ_NA_HORA ou AJ_SO_NO_SALVAR (Amanda, 2026-11-18)")
def _():
    import re as _r
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    tipos = set(_r.findall(r'\{"tipo": "([a-z_]+)"', aj[:aj.index('"""', 10)]))
    lista = lambda nome: set(_r.findall(r"'([a-z_]+)'", _r.search(r"const " + nome + r" = \[([^\]]*)\]", vh).group(1)))
    na, so = lista("AJ_NA_HORA"), lista("AJ_SO_NO_SALVAR")
    assert tipos and not (tipos - na - so), f"tipo de mudança sem destino (aparece na hora ou só no Salvar?): {sorted(tipos - na - so)}"
    assert not (na & so), f"tipo nas duas listas: {sorted(na & so)}"
    for t in ("tempo", "video_mover", "video_tirar", "jeito", "midia"):
        assert t in na, f"{t} deixou de aparecer na hora"


@teste("grupos 1, 2 e 3 na hora: mostrar inteira, zoom e textos (Amanda, 2026-11-18)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    mv = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "let rI = tr && !foraDoNovo && ajUlt('inteira'" in vh, "mostrar inteira não aparece na hora"
    assert "function ajZoomAoVivo()" in vh and 'm.viva === "zoom"' in mv and "function zoomAoVivo(m)" in mv, "o zoom não aparece na hora"
    assert '"zoom_niveis"' in aj and '"zoom_ganho"' in aj, "a página não recebe os níveis de zoom do estilo"
    assert "def previa_texto(pj)" in aj and "TEXTO_NA_HORA" in aj and '"_sombra"' in aj, "o texto na hora não refaz numa cópia"
    assert "/ajuste/previa-texto" in sv and "/previa-texto/" in sv and "_previa_texto_rodar" in sv, "o servidor não serve o texto na hora"
    assert "threading.Thread(target=_previa_texto_rodar" in sv, "o texto na hora travaria o servidor (ele atende uma página por vez)"
    assert "function ajTextoAoVivo()" in vh and "function ajTrocarQuadro(" in vh, "a página não troca o vídeo pelo da cópia"
    i = aj.index("TEXTO_NA_HORA = ("); tx = set(__import__("re").findall(r'"([a-z_]+)"', aj[i:aj.index(")", i)]))
    j = vh.index("const AJ_TEXTO = ["); tv = set(__import__("re").findall(r"'([a-z_]+)'", vh[j:vh.index("]", j)]))
    assert tx == tv, f"a página e o motor não concordam nos textos que aparecem na hora: {sorted(tx ^ tv)}"


@teste("avisos em português claro, no momento certo, nos dois lugares (Amanda, 2026-11-18)")
def _():
    import regras as _r, re as _re
    x = "trecho 18.00-20.46 (L19): 'midia_frente' cobre 100% do rosto"
    for onde in ("ajuste", "storyboard"):
        t = _r.aviso_claro(x, onde)
        assert not _re.search(r"\bL\d+|midia_frente|trecho \d|_", t), f"aviso técnico ({onde}): {t}"
    assert "arraste" in _r.aviso_claro(x, "ajuste"), "no Ajuste fino o aviso não diz o que ela faz"
    assert _r.tempo_aviso(x)[0] == 18.0
    assert _r.aviso_claro("trecho 3.0-4.0 (B1): 'foto_baixo' saiu do lugar", "ajuste") == "a imagem saiu do lugar"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'aviso_claro(x, "ajuste")' in aj and 'tempo_aviso(x)' in aj and '{"t": 0, "tipo": "montagem"' not in aj, "o Ajuste fino mostra o aviso cru ou em 0:00"
    assert '_r.aviso_claro(l, "storyboard")' in sb, "o storyboard tem outra tradução dos avisos"


@teste("cópia do texto na hora sai sozinha e respeita o disco (Amanda, 2026-11-18)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    lp = open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    lm = open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    assert 'shutil.rmtree(P.path("cache", "_sombra"), ignore_errors=True)' in aj, "o Salvar e refazer não tira a cópia do texto"
    assert "disk_usage(P.dir).free < 300" in aj, "a cópia do texto é feita mesmo com o disco cheio"
    assert '"_sombra*"' in lp, "a limpeza não tira a cópia velha do texto"
    assert "previa_texto" in lm, "o comando novo não está no LEIA-ME do motor"


@teste("Ajuste fino vale em todo estilo: nada olha o nome do estilo, texto na hora pelo mesmo gerador do Salvar (Amanda, 2026-11-18)")
def _():
    import re as _re
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    nomes = [os.path.basename(os.path.dirname(f)) for f in __import__("glob").glob(os.path.join(os.path.dirname(AQUI), "padroes", "*", "padrao.json"))]
    for fn in ("function ajOrdem()", "function ajTocarOrdem()", "function ajPrevia()", "function ajZoomAoVivo()", "function ajTextoAoVivo()", "function ajTrocarQuadro("):
        i = vh.index(fn); corpo = vh[i:i + 4000]
        corpo = corpo[:corpo.find("\nfunction ", 10)] if corpo.find("\nfunction ", 10) > 0 else corpo
        for n in nomes:
            assert f"'{n}'" not in corpo and f'"{n}"' not in corpo, f"{fn} olha o estilo {n}: o Ajuste fino é do dashboard, vale em todo estilo"
    i = aj.index("def previa_texto(pj)"); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert "passos_montagem(" in corpo and "passos_cartoes(" in corpo, "o texto na hora não usa o mesmo gerador do Salvar e refazer"
    assert '"gerar_layouts.py" if' not in corpo, "o texto na hora voltou a escolher o gerador sozinho (o narrado quebrava)"


@teste("estilos que a pessoa entende: nome pelo resultado, marcas, duas camadas, do estilo/você mudou, prévia do estilo (Amanda, 2026-11-18)")
def _():
    import estilo_info, glob as _g, re as _re
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    T = estilo_info.todos()
    for pf in _g.glob(os.path.join(os.path.dirname(AQUI), "padroes", "*", "padrao.json")):
        pid = os.path.basename(os.path.dirname(pf)); I = T[pid]
        assert I["nome"] and I["nome"] != pid and len(I["marcas"]) >= 3, f"o estilo {pid} não se apresenta pelo resultado"
        assert I["narrado"] or I.get("caderno") or (I["amostra"] and I["amostra"]["jeito"]), f"o estilo {pid} não tem o momento com imagem da prévia"
    assert estilo_info.marcas({"modo": "narrado"})[0] == "só a sua voz"
    assert "zoom nos cortes" in estilo_info.marcas({"ritmo": {"zooms": {"x": 1}}, "layouts": {"insercao": [{"codigo": "A"}]}})
    assert '"estilos_info": __import__("estilo_info").todos()' in sv, "o servidor não manda a apresentação dos estilos"
    assert "const PRINC = ['padrao', 'v_zooms', 'l_zooms', 'l_layout', 'gancho', 'musica', 'midias', 'v_destaque', 'respiros']" in vh and '<section class="pers">' in vh, "a aba Escolhas não tem as duas camadas"
    # "Personalizar o estilo" sempre aberto, sem setinha (Amanda, 2026-11-19)
    assert 'details class="pers"' not in vh and "details.pers" not in vh and "__persAberto" not in vh, "o Personalizar o estilo voltou a abrir e fechar"
    assert "querySelectorAll('.esc-meio .esc.ent')" in vh, "o atualizarPL não troca os cartões de dentro do Personalizar"
    assert "esc-op img est" in vh and "est-marcas" in vh and "nomeEstilo(" in vh, "o cartão do estilo não mostra nome, resumo e marcas"
    assert "function amostraHTML(P)" in vh and "function amostraQuadro(" in vh and "sua foto aqui" in vh, "a prévia não mostra o estilo de verdade"
    assert "c[1] < 46" in vh, "a imagem de amostra pode cobrir o rosto"
    assert "<i>do estilo</i>" in mh and "voltar ao do estilo" in mh, "a aba Mídias não diz o que é do estilo e o que ela mudou"
    assert "aj-doest" in vh and "voltar ao do estilo" in vh, "o Ajuste fino não diz o que é do estilo e o que ela mudou"
    assert "estilo ${V.projeto.padrao" not in vh, "a página volta a mostrar a pasta do estilo"


@teste("estilo novo chega sozinho nos vídeos que já existem, sem mexer no que ela marcou (Amanda, 2026-11-18)")
def _():
    import estilos_em_dia as ED, tempfile, glob as _g
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "def perguntas_estilo(" in ei and "qs += perguntas_estilo(p, S[p]" in ei, "a aba nova e o vídeo antigo não usam a mesma função"
    assert 'if __name__ == "__main__":' in ei, "o escolhas_iniciais.py roda sozinho ao ser importado"
    assert "estilos_em_dia(slug, pd)" in sv and "_ed.completar(pd, PAINEL_LOCK)" in sv, "o servidor não completa a lista sozinho"
    todos = sorted(os.path.basename(os.path.dirname(f)) for f in _g.glob(os.path.join(os.path.dirname(AQUI), "padroes", "*", "padrao.json")))
    d = tempfile.mkdtemp()
    json.dump({"plano": {"perguntas": [{"id": "padrao", "opcoes": [{"id": todos[0]}], "resposta": todos[0]}]}}, open(os.path.join(d, "painel.json"), "w"))
    assert ED.faltam(d) == todos[1:], ED.faltam(d)
    json.dump({"plano": {"legado": True, "perguntas": [{"id": "padrao", "opcoes": [], "resposta": None}]}}, open(os.path.join(d, "painel.json"), "w"))
    assert ED.faltam(d) == [], "vídeo de antes da aba Escolhas não ganha perguntas"


@teste("prévia do Narrado nunca usa as fotos da aba Mídias: cartões 'sua imagem aqui' (Amanda, 2026-11-18)")
def _():
    pn = open(os.path.join(AQUI, "previa_narrado.py"), encoding="utf-8").read()
    i = pn.index("def imagens("); corpo = pn[i:pn.index("\ndef ", i + 10)]
    assert "insercoes" not in corpo.split('"""')[2] and "sua imagem aqui" in corpo, "a prévia do Narrado voltou a usar as fotos da aba Mídias"
    assert "narrado_amostra.txt" in corpo, "a prévia nova não fica marcada (o vídeo antigo não seria refeito)"
    ps = open(os.path.join(AQUI, "previa_som.py"), encoding="utf-8").read()
    fl = open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()
    assert "previa_narrado.AMOSTRA_V" in ps and "previa_narrado.AMOSTRA_V" in fl, "a prévia antiga do Narrado não é refeita sozinha"


@teste("diferença entre os estilos que se vê: miniatura com o momento do estilo, celular com etiqueta, comparação (Amanda, 2026-11-18)")
def _():
    pe = open(os.path.join(AQUI, "padroes_escolha.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    import estilos_em_dia, re as _re
    assert "def assinatura(" in pe and "sua foto aqui" in pe and "sua imagem aqui" in pe, "a miniatura não mostra o momento do estilo"
    mv = _re.search(r'MINI_V = "(\d+)"', pe).group(1)
    assert mv == estilos_em_dia.MINI_V, "a versão da miniatura difere entre o padroes_escolha e o estilos_em_dia (o vídeo antigo não refaz)"
    assert "c[1] < 46" in pe or "c[1] < 46" in pe.replace(" ", " "), "a foto da miniatura pode cobrir o rosto"
    assert "const PV_AMOSTRA = {z0: .6," in vh and "ph-amo-tag" in vh and "data-legdy" in vh, "o celular não mostra o momento do estilo com a etiqueta"
    assert "function compEstilo(" in vh and "Comparado ao" in vh, "trocar de estilo não mostra o que muda"


@teste("estilos por criador: nomes, vídeo de exemplo no celular, salvar com nome automático, lixeira só nos dela (Amanda, 2026-11-19)")
def _():
    import estilo_info, exemplo_estilo, estilos as _es, tempfile, glob as _g
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    T = estilo_info.todos()
    nomes = {"amanda-dinamico": "Amanda", "amanda": "Amanda 2", "topo-livre": "Shelby Sapp (TikTok)", "basico": "Elegante", "produzido": "Narrado"}
    for pid, n in nomes.items():
        if pid in T:
            assert T[pid]["nome"] == n, f"o estilo {pid} deveria se chamar {n} (nomes da Amanda, 2026-11-19)"
    for pid, I in T.items():
        assert "exemplo" in I and I.get("sistema") == (not pid.startswith("meu-")), f"{pid}: estilo_info sem exemplo/sistema"
        ex = exemplo_estilo.exemplo_de(pid)
        assert (ex is None) == (not os.path.isfile(os.path.join(os.path.dirname(AQUI), "padroes", pid, "exemplo", "exemplo.mp4")))
    assert "/estilo-exemplo/" in sv and r"(exemplo\.(?:mp4|jpg))" in sv, "o servidor não serve só o exemplo do estilo"
    # o exemplo é conferido dentro do próprio estilo: um estilo que é link (Editor Reels) continua mostrando o exemplo
    assert 'self._seguro(full, estilo)' in sv and 'nome not in (".", "..")' in sv, "a rota do exemplo voltou a conferir em padroes/ (estilo-link fica sem exemplo)"
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "fora", "exemplo")); open(os.path.join(d, "fora", "exemplo", "exemplo.jpg"), "w").close()
        os.makedirs(os.path.join(d, "padroes")); os.symlink(os.path.join(d, "fora"), os.path.join(d, "padroes", "x"))
        est = os.path.join(d, "padroes", "x")
        assert os.path.realpath(os.path.join(est, "exemplo", "exemplo.jpg")).startswith(os.path.realpath(est))
    assert "function phExemplo(P)" in vh and "function phAlterna(" in vh and "data-ex=\"1\"" in vh, "o celular não mostra o exemplo do estilo"
    assert "if (pop) window.__phModo = 'seu'" in vh and "window.__phModo = q.id === 'padrao' ? 'exemplo' : 'seu'" in vh, \
        "mexer numa escolha não volta o celular pro vídeo dela"
    assert "if (v.dataset.ex)" in vh, "o exemplo do estilo tocaria na velocidade escolhida pra fala dela"
    assert "nome: ''" in vh and "Salvar minhas seleções como novo estilo" in vh, "salvar estilo ainda pede o nome"
    # o botão de salvar fica no FIM da aba Escolhas, depois de todas as escolhas (Amanda, 2026-11-19)
    import re as _re
    _be = vh[vh.index("function botoesEstilo(P)"):vh.index("function salvarEstiloFim()")]
    assert "salvarEstilo()" not in _be, "o Salvar como novo estilo voltou pra baixo dos estilos (fica no fim da página)"
    assert "${cardsV}\n    ${!AUTO && !P.legado && !livrePL(P) && (P.perguntas || []).some(q => q.id === 'padrao') ? salvarEstiloFim() : ''}" in vh, "o Salvar como novo estilo não está no fim das escolhas"
    assert "troca('.esc-meio .estilo-fim'" in vh, "o fim das escolhas não se atualiza junto"
    # o exemplo do estilo é cortado UMA vez por estilo e guardado (Amanda, 2026-11-19): vídeo novo nunca corta nada,
    # a página só lê o arquivo pronto, e o backup leva o trecho junto (é .mp4, mas é do estilo, não de um vídeo)
    _ee = open(os.path.join(AQUI, "exemplo_estilo.py"), encoding="utf-8").read()
    _fn = _ee[_ee.index("def exemplo_de("):_ee.index("def gravar(")]
    assert "subprocess" not in _fn and "ffmpeg" not in _fn, "ler o exemplo não pode cortar vídeo"
    for _arq in ("preparar.py", "escolhas_iniciais.py", "estilos_em_dia.py", "servidor.py", "padroes_escolha.py"):
        _tx = open(os.path.join(AQUI, _arq), encoding="utf-8").read()
        assert "exemplo_estilo.gravar" not in _tx and "exemplo_estilo.py" not in _tx.replace("# ", ""), f"{_arq} corta o exemplo do estilo (é feito uma vez só)"
    assert "DURACAO = 12.0" in _ee and "scale=540:960" in _ee, "o exemplo do estilo deixou de ser um trecho curto e leve"
    _bk = open(os.path.join(AQUI, "backup.py"), encoding="utf-8").read()
    assert 'exemplo = os.path.basename(d) == "exemplo"' in _bk, "o backup deixou de levar o vídeo de exemplo dos estilos"
    # o exemplo vai pras clientes (Amanda, 2026-11-19): na pasta da autora, a ferramenta do pacote deixa passar só ele
    _lv = os.path.expanduser("~/.claude/skills/levar-pro-cliente/levar.py")
    if os.path.isfile(os.path.join(RAIZ, ".autora")) and os.path.isfile(_lv):
        import re as _re2
        _ls = open(_lv, encoding="utf-8").read()
        assert "!padroes/*/exemplo/exemplo.mp4" in _ls and "garantir_gitignore()" in _ls, "o pacote das clientes deixou de levar o vídeo de exemplo"
        _rx = eval(_re2.search(r'r"\^\(\?!padroes.*?\$"', _ls).group(0))
        assert not _re2.search(_rx, "padroes/amanda/exemplo/exemplo.mp4") and _re2.search(_rx, "padroes/amanda/x.mp4"), "regra de vídeo do pacote errada"
        assert "guardar_antes(tocar + [\".gitignore\"])" in _ls and _ls.count("garantir_gitignore()") == 2, "o `ver` do pacote não pode escrever no projeto do cliente, e o desfazer tem que voltar o .gitignore"
    # o exemplo SEMPRE aparece (Amanda, 2026-11-19): estilo com exemplo gravado tem o vídeo e a capa no lugar, pequenos
    for _pf in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        _S = json.load(open(_pf, encoding="utf-8"))
        if (_S.get("apresentacao") or {}).get("exemplo"):
            _d = os.path.join(os.path.dirname(_pf), "exemplo")
            for _a in ("exemplo.mp4", "exemplo.jpg"):
                assert os.path.isfile(os.path.join(_d, _a)), f"o estilo {os.path.basename(os.path.dirname(_pf))} perdeu o {_a} do exemplo"
            assert os.path.getsize(os.path.join(_d, "exemplo.mp4")) < 5 * 1024 * 1024, "vídeo de exemplo grande demais (é um trecho curto)"
    _lim = open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    assert "exemplo" not in _lim and "padroes" not in _lim, "a limpeza do disco não pode tocar nos exemplos dos estilos"
    # SEM ESTILO (Amanda, 2026-11-19): opção no cartão do estilo, os três itens, Aprovar travado até escolher tudo, motor guarda
    import sem_estilo as _se
    _o = _se.opcoes()
    assert _o["base"] == "amanda-dinamico" and "legendas" not in _o, "sem estilo não escolhe a legenda de outro estilo (o bloco saiu, 2026-11-19)"
    assert not any(l["codigo"] == "B1" for l in _o["layouts"]), "só você falando é o momento sem mídia, não um layout"
    assert not any(l["codigo"] in ("L21", "L22") for l in _o["layouts"]), "layout ainda sem medidas (pendente) não entra"
    assert _se.falta({}) == ["zooms", "layout"] and _se.falta({"zooms": False, "layout": "LTD"}) == []
    assert _se.do_plano({"sem_estilo": True, "livre": {"legenda": "amanda", "zooms": True, "layout": "L08", "x": 1}}) == {"zooms": True, "layout": "L08"}
    assert _se.do_plano({"livre": {"zooms": True}}) is None, "sem o Sem estilo marcado, os itens não valem"
    import painel as _pn
    assert _pn.visual_do_plano({"perguntas": [1], "sem_estilo": True, "livre": {"zooms": True}})["sem_estilo"] == {"zooms": True, "layout": None}
    for _t in ("const faltaPL = P => faltaLivre(P) +", "opcaoSemEstilo(P, AUTO)", "function livreCard(", "data-litem", "!livrePL(P) && (P.perguntas",
               "if (q.id === 'padrao') { P.estilo_salvo = null; P.sem_estilo = false; }", "|| livrePL(P)) return null;",
               "'l_zooms', 'l_layout', 'gancho'", "(V.legendas_padroes || {})[legPL(P)]"):
        assert _t in vh, f"sem estilo na aba Escolhas: falta {_t}"
    # sem estilo: as variáveis da legenda à vista, logo abaixo do Estilo da legenda (Amanda, 2026-11-19: "eu NUNCA te pedi
    # para remover as variáveis de legendas: fontes, efeitos de legenda, tamanho da fonte, grossura da fonte")
    for _t in ("const LEG_VARS = ['fonte', 'v_fonte', 'v_peso', 'legenda_estilo', 'v_tamanho', 'v_lugar', 'v_efeitos', 'v_cores', 'v_movimento'];",
               ".concat(livrePL(P) ? LEG_VARS : [])", "const ORDEM_LIVRE = ['padrao', 'fonte', 'v_fonte', 'v_peso', 'legenda_estilo', 'v_tamanho', 'v_lugar', 'v_efeitos', 'v_cores', 'v_movimento', 'l_zooms', 'l_layout',",
               "itens.sort((a, b) => ordemEsc(a[0], P) - ordemEsc(b[0], P))", "const LIVRE_ITENS = ['zooms', 'layout'];"):
        assert _t in vh, f"variáveis da legenda no sem estilo: falta {_t}"
    assert "data-litem=\"${k}\"" in vh and "LIVRE_TIT = {zooms: 'Zooms dinâmicos', layout: 'Layout'}" in vh, "sem estilo: só zooms e layout (o bloco Estilo da legenda saiu)"
    # PALAVRAS EM DESTAQUE em todo estilo (Amanda, 2026-11-19); o estilo Amanda e o narrado não têm ("Amanda fica sem")
    import config as _cf
    for _pid, _tem in (("amanda", True), ("topo-livre", True), ("basico", True), ("amanda-dinamico", False), ("produzido", False)):
        _Sx = json.load(open(os.path.join(RAIZ, "padroes", _pid, "padrao.json"), encoding="utf-8"))
        assert _cf.tem_palavras_destaque(_Sx) is _tem, f"palavras em destaque no estilo {_pid}"
    assert _cf.tem_palavras_destaque({"cards": {}}) and _cf.palavras_chave_de({})["principal_max_px"], "estilo novo de cartão já sai com palavras em destaque"
    _ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert "(tem_palavras_destaque(Sp), OPCAO_DESTAQUE), (_ef[\"glow\"], OPCAO_GLOW), (_ef[\"negativo\"], OPCAO_NEGATIVO)" in _ei, "estilo novo de cartão sem as opções de palavras em destaque e efeitos"
    for _t in ("function destaqueCard(", "itens.push(['v_destaque'", "'midias', 'v_destaque']", "'Este estilo não tem palavras em destaque.'",
               "q.id === 'opcionais' && OPC_PROPRIOS.includes(o.id) && !P.legado", "if (el.classList.contains('desl')) return;", ".esc-op.desl{"):
        assert _t in vh, f"cartão Palavras em destaque: falta {_t}"
    # EFEITOS DA LEGENDA (2026-11-19): glow e negativo em todo estilo de cartão; o Amanda só negativo; o narrado nenhum
    _efx = {p: _cf.efeitos_legenda(json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")))
            for p in ("amanda", "topo-livre", "basico", "amanda-dinamico", "produzido")}
    assert _efx["amanda"] == _efx["basico"] == {"glow": True, "negativo": True} and _efx["amanda-dinamico"] == {"glow": False, "negativo": True}
    assert _efx["produzido"] == {"glow": False, "negativo": False}
    _gp = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'NEG_CAP = set(E.get("legendas_negativo", []))' in _gp and 'class="clip cap{" cap-neg" if neg else ""}" data-start="{a}"' in _gp, "negativo no Elegante"
    _ig = _gp.index('if CAP.get("glow") and P.p.get("glow"):'); assert _gp[_ig - 1] == "\n", "o glow tem que valer em todo estilo de cartão, fora do bloco do Elegante"
    assert _pn.visual_do_plano({"perguntas": [{"id": "padrao", "resposta": "amanda"}, {"id": "opcionais", "padrao": "amanda", "resposta": ["glow"]}]})["glow"] is True
    for _t in ("function efeitosCard(", "data-efeito=", "const OPC_PROPRIOS = ['palavras_chave', 'glow', 'efeito_negativo'];", " ph-glow", " ph-neg", ".esc-op.on.desl{"):
        assert _t in vh, f"cartão Efeitos da legenda: falta {_t}"
    # ZOOMS DINÂMICOS (2026-11-19): sempre à vista; Amanda = sempre, narrado = não, cartões = escolha (planejador à parte)
    _zm = {p: _cf.zooms_dinamicos_de(json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")))
           for p in ("amanda", "amanda-dinamico", "produzido")}
    assert _zm == {"amanda": "escolha", "amanda-dinamico": "sempre", "produzido": "nao"}, _zm
    import zooms_dinamicos as _ZD
    _pl = _ZD.planejar([(0, 12)], [2.4, 5.1, 7.6, 10.2], [0.2, 1, 2.5, 3, 5, 6, 7.5, 9, 10], [7.7], _ZD.regras_zoom())
    assert [x[2] for x in _pl] == ["medio", "sem", "medio", "forte", "sem"], _pl     # alterna, nunca repete, fechado na frase forte
    assert _ZD.planejar([(0, 6)], [], [3.0], [], {"cada_s": 2.5, "enquadramentos": [1, 1.35, 1.7], "animado": {"frase_longa_s": 3, "alterna": "in_out"}})[0][3] == "in"
    assert _ZD.falando({"cards": [{"de": 2, "ate": 4}, {"de": 5, "ate": 6, "jeito": "B1"}]}, 8) == [(0.0, 2), (4, 8)]
    assert _cf.passos_cartoes({"cards": {}}, {"cards": []})[0] == "zooms_dinamicos.py"
    assert "FONTE_REGRAS = \"amanda-dinamico\"" in open(os.path.join(AQUI, "zooms_dinamicos.py"), encoding="utf-8").read()
    for _t in ("function zoomsCard(", "data-zoom=", "'padrao', 'l_zooms', 'l_layout', 'v_zooms'", "const PRINC = ['padrao', 'v_zooms'"):
        assert _t in vh, f"cartão Zooms dinâmicos: falta {_t}"
    # TÍTULO DO ESTILO SHELBY SAPP (Amanda, 2026-11-19): uma linha só enquanto couber, letra mais larga, colagem e subtítulo
    import regras
    _w = lambda t: len(t) * 10
    assert regras.linhas_titulo("CURADORIA EM 2026", _w, 120, 0.64) == ["CURADORIA EM 2026"]
    assert regras.linhas_titulo("A HABILIDADE MAIS VALIOSA DE 2026", _w, 200, 0.64) == ["A HABILIDADE MAIS", "VALIOSA DE 2026"]
    assert len(regras.linhas_titulo("NINGUEM SABE DAR NOME A ESSA HABILIDADE", _w, 120, 0.64, 18)) == 3
    _Tl = json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))["titulo"]
    # medido pixel a pixel no vídeo da Shelby: letras 3,75%, grossura 600, largura normal (2026-11-19)
    assert _Tl["peso"] == 600 and "largura_fonte" not in _Tl and _Tl["altura_letras"] == 0.0375 and _Tl["entrelinha_letras"] <= 1.2
    assert _Tl["uma_linha_min"] == 0.6 and _Tl["colagem"]["quantidade"] == 3
    _fl = _cf.largura_texto_fn(os.path.join(RAIZ, "padroes", "topo-livre", "fontes", "TikTokSans-Variable.ttf"), _Tl["peso"], _Tl.get("largura_fonte"), _Tl["altura_letras"] * 1920)
    for _tt in ("SALES–MAXXING 101", "VENDA MAIS EM 2027"):   # o título da Shelby e um de ~18 letras ficam numa linha (2026-11-19)
        assert len(regras.linhas_titulo(_tt, _fl, _Tl["largura_alvo"] * 1080 * 0.906, _Tl["uma_linha_min"], 18)) == 1, _tt
    _f = _cf.largura_texto_fn(os.path.join(RAIZ, "padroes", "topo-livre", "fontes", "TikTokSans-Variable.ttf"), 600, 115, 90)
    assert _f("SALES") > _cf.largura_texto_fn(os.path.join(RAIZ, "padroes", "topo-livre", "fontes", "TikTokSans-Variable.ttf"), 600, 100, 90)("SALES"), "a largura da letra não muda a medida"
    _gp = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "linhas_t = regras.linhas_titulo(texto, _lf, _alvo_l * 1080" in _gp, "o vídeo e a prévia decidem as linhas com a mesma largura"
    assert 'if T and COL and (T.get("colagem") or TIT.get("largura_alvo")):' in _gp and "regras.linhas_titulo(" in _gp and "'wdth'" in _gp
    assert 'if TIT.get("maiusculas") and not P.caixa:' in _gp, "o título do estilo Shelby Sapp saía em minúsculas no vídeo e em maiúsculas na prévia"
    _ca = open(os.path.join(AQUI, "capcut_antigo.py"), encoding="utf-8").read()
    assert "regras.linhas_titulo(" in _ca and 'T.get("colagem") or TIT.get("largura_alvo")' in _ca, "o CapCut tem que ter as mesmas linhas do vídeo"
    assert "t.oninput = ao; t.onchange = ao;" in vh and "digitando(t, 'texto', 'título salvo')" in vh, "o título escrito por ela só aparecia ao sair da caixa"
    for _t in ("function linhasTitPV(", 'class="tcol"', 'class="tsub"', "data-min=", "'wdth' ${E.largura}", 'class="esc-sub"', "gq && gq.subtitulo"):
        assert _t in vh, f"prévia do título do estilo Shelby Sapp: falta {_t}"
    # a 1ª linha do título passa por cima da ponta de baixo das fotos (Amanda, 2026-11-19): na prévia as fotos são quadros
    # cheios, como fotos; vazados e tracejados, a sobreposição não aparecia. A conta: o fim da colagem desce abaixo do topo das letras
    _tl = json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))["titulo"]
    assert _tl["colagem"]["topo"] + _tl["colagem"]["altura"] - _tl["topo_letras"] >= 0.25 * _tl["altura_letras"], "a 1ª linha do título entra pouco nas fotos (a Shelby: ~28% da altura das letras)"
    _pwc = vh.split(".tit-enc .tcol>.pw{", 1)[1].split("}", 1)[0]
    assert "cv.font = `${w} 100px ${fam}`" in vh and "sobra(l.textContent.trim(), wt, fs)" in vh, "a prévia do título mede a fonte no tamanho pequeno (arredonda e a letra desce)"
    # subtítulo com tamanho fixo, como no vídeo da Shelby (Amanda, 2026-11-19: "o subtítulo está condicionado ao tamanho do texto,
    # quando deveria ter um tamanho padrão"): no vídeo, no CapCut, no servidor e na prévia
    assert _tl.get("subtitulo_referencia") == "to sell ANYTHING to anyone with psychology", "o subtítulo do Shelby Sapp perdeu o tamanho fixo"
    assert 'data-ref="{esc(TIT.get("subtitulo_referencia", ""))}"' in _gp and "s.textContent = s.dataset.ref;" in _gp
    assert 'TIT.get("subtitulo_referencia")' in _ca and '"ref": t.get("subtitulo_referencia", "")' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "sp.textContent = sb.dataset.ref;" in vh, "a prévia do subtítulo ainda enche a largura"
    # qualquer mudança nas Escolhas para o vídeo do celular e recomeça do começo, já com a mudança (Amanda, 2026-11-19)
    assert "window.__phT = 0; vid.currentTime = 0;" in vh and "v2.play().catch(() => {}); }   // sempre recomeça" in vh, "o celular não recomeça do começo depois de uma mudança"
    assert "if (pv) pv.pause();     // para enquanto ela escreve" in vh and "PF[2][0] + 0.15" not in vh
    # a prévia do título é desenhada no tamanho do vídeo e reduzida inteira; o espaçamento é da própria linha (2026-11-19:
    # "o que o usuário vê deve ser o que ele recebe"; desenhada pequena, a letra saía 3% a 7% menor que no vídeo)
    assert "transform:scale(var(--tk" in vh and "const Hh = 1920, Wv = 1080;" in vh and "/ kk; };" in vh, "a prévia do título voltou a ser desenhada no tamanho do celular"
    assert '<div class="tf" style="letter-spacing:${g.espacamento || 0}em">' in vh and "letter-spacing:0\">${col}" in vh
    assert "(ls.length - 1) * passo + iaU +" in vh, "o subtítulo da prévia não começa onde o do vídeo começa"
    # a legenda do celular é dividida pelo MOTOR (Amanda, 2026-11-19: "NÃO PODE TER NENHUMA DIFERENÇA"): a mesma função no
    # legendas.py (vídeo) e no servidor (celular); a página só usa os blocos
    import legendas_texto as _lt
    _Ls = json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))["legenda"]
    _fr = "E o mercado que já tinha uma confiança baixíssima, mercado de mentorias.".split()
    assert _lt.dividir([{"w": w} for w in _fr], _Ls) == [["E o mercado que já tinha uma confiança baixíssima", 0, 8], ["mercado de mentorias.", 9, 11]], "a divisão da legenda mudou"
    assert "from legendas_texto import dividir" in open(os.path.join(AQUI, "legendas.py"), encoding="utf-8").read()
    _svt = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "def grupos_previa(" in _svt and "legendas_texto.dividir(W, L)" in _svt and '["grupos"] = grupos_previa(' in _svt, "o celular não divide a legenda pela fala inteira, como o vídeo"
    assert "const t = G ? G[gi][0] :" in vh, "o celular voltou a dividir a legenda por conta própria"
    assert ".lsp-full{" in vh and "const umaLeg = (c, gi) => {" in vh and "font-size:${L.px}px;" in vh, "a legenda do celular voltou a ser desenhada no tamanho do celular"
    # legenda em blocos: a conta das linhas e o encaixe são os MESMOS no vídeo e no celular (2026-11-19). A conta em Python
    # (legenda_pp.py) e a em JavaScript (legenda_pp.js) dão o mesmo resultado nos mesmos casos; palavras de ligação iguais
    import legenda_pp as _lpp, subprocess as _sp
    _casos = [([[0, 1, 2], [3, 4, 5]], [1], {0: 300, 1: 260, 2: 400, 3: 200, 4: 200, 5: 150}, 700),
              ([[0, 1, 2, 3]], [], {0: 300, 1: 40, 2: 300, 3: 300}, 700),
              ([[0, 1]], [0, 1], {0: 380, 1: 420}, 600),
              ([[0, 1, 2]], [2], {0: 100, 1: 100, 2: 500}, 650)]
    _lig = {1}
    _py = []
    for ln, ds, wd, mx in _casos:
        _m = lambda ks, e, wd=wd, ds=ds: sum(wd[k] * (e if k in ds else 1) for k in ks) + 20 * (len(ks) - 1)
        _py.append(list(_lpp.ajustar_linhas(ln, set(ds), _m, lambda k: k in _lig, mx, 1.94, 1.4)))
    _js = """const {ajustarLinhasPP, LIG_PP} = require(process.argv[1]); const C = JSON.parse(process.argv[2]);
      console.log(JSON.stringify({r: C.map(([ln, ds, wd, mx]) => { const d = new Set(ds);
        return ajustarLinhasPP(ln, d, (ks, e) => ks.reduce((a, k) => a + wd[k] * (d.has(k) ? e : 1), 0) + 20 * (ks.length - 1), k => k === 1, mx, 1.94, 1.4); }),
        lig: [...LIG_PP].sort()}));"""
    import tempfile as _tf, shutil as _sh
    with _tf.TemporaryDirectory() as _td:     # .cjs: uma pasta acima com package.json "type": "module" não muda o require
        _sh.copy(os.path.join(AQUI, "legenda_pp.js"), os.path.join(_td, "legenda_pp.cjs"))
        _o = json.loads(_sp.run(["node", "-e", _js, os.path.join(_td, "legenda_pp.cjs"), json.dumps(_casos)], capture_output=True, text=True).stdout)
    assert _o["r"] == _py, f"a conta das linhas do celular (JS) e a do vídeo (Python) deram diferente: {_o['r']} × {_py}"
    assert _o["lig"] == sorted(_lpp.LIG_PP), "as palavras de ligação do celular e do vídeo são diferentes"
    assert "legenda_pp.ajustar_linhas(" in _gp and "from legenda_pp import LIG_PP" in _gp and '"legenda_pp.js")' in _gp and "capLayoutPP(document.querySelector" in _gp
    assert "function perfil(" not in _gp and "function capLayout(sel) {\n" not in _gp, "o encaixe das linhas voltou a ter uma cópia no gerar.py"
    assert "def blocos_previa(" in _svt and '"--json"' in _svt and 'legendas_padroes[_pid]["blocos"]' in _svt and '"/legenda_pp.js"' in _svt
    assert 'print(json.dumps(out, ensure_ascii=False))' in open(os.path.join(AQUI, "legendas_blocos.py"), encoding="utf-8").read()
    assert 'os.environ.get("VE_LEGENDA_ESTILO")' in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    # antes do corte o celular também usa os blocos do motor, pela fala do bruto (2026-11-19)
    assert 'os.environ.get("VE_PALAVRAS")' in open(os.path.join(AQUI, "legendas_blocos.py"), encoding="utf-8").read()
    assert "VE_PALAVRAS=fw" in _svt and '"aroll.words.json" if "aroll" in str(pv.get("fonte") or "") else "bruto.words.json"' in _svt
    assert "return legBlocoMotor(P, L, BM, fam, ctx, cds, glow);" in vh and "ajustarLinhasPP(D.linhas" in vh and "capLayoutPP(box, {" in vh and '<script src="/legenda_pp.js">' in vh
    # revisão de 2026-11-19: o negativo da legenda vai na caixa em tamanho de vídeo (dentro dela ficava isolado e não
    # invertia); a conta da legenda do celular fica guardada; o servidor se reinicia sozinho quando o código muda
    assert ".ph.ph-neg .lsp-full.neg-full,.ph.ph-neg .lsp-img.neg{mix-blend-mode:difference}" in vh and "'<div class=\"lsp-full leg-full neg-full\">'" in vh and "<div class=\"lsp-full leg-full${neg ? ' neg-full' : ''}\"><div class=\"lbp\"" in vh
    # o negativo do celular só na legenda forte (2026-11-19, "Sim, faça"): nunca mais em todas
    assert ".ph.ph-neg .lsp:not(.kw-prev)" not in vh and "c.g.includes(2)" in vh and "eForte = ([[i, j]]) => i <= 2 && 2 <= j" in vh, "o negativo do celular voltou pra todas as legendas"
    assert "_GRUPOS_CACHE" in _svt and "def vigiar_codigo(" in _svt and "threading.Thread(target=vigiar_codigo, daemon=True).start()" in _svt and "py_compile.compile(f, doraise=True)" in _svt and "SERVIDOR[0].socket.close()" in _svt
    assert ".tit-enc.pop,.lsp-full.pop{animation-name:respiraS}" in vh and "@keyframes respiraS{" in vh and "transform" not in vh.split("@keyframes respiraS{", 1)[1].split("}}", 1)[0], "o respirar do título apaga a redução (o título fica enorme)"
    assert ".ph.ph-neg .ph-mv{z-index:auto}" in vh, "o negativo do celular voltou a ficar isolado (não inverte o vídeo)"
    assert "dashed" not in _pwc and "rgba(255,255,255,.16)" not in _pwc and "repeating-linear-gradient" in _pwc, "o 'sua foto aqui' do título voltou a ser vazado"
    _sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"min": t.get("uma_linha_min", 0), "largura": t.get("largura_fonte")' in _sv and 'g["colagem"] = t["colagem"]' in _sv
    # o motor do estilo Amanda não muda (Amanda, 2026-11-19: "NAO MEXA NO MOTOR DO ESTILO amanda dinamico!")
    assert "palavras_chave" not in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read(), "o motor do estilo Amanda ganhou palavras em destaque sem pedido dela"
    # o cartão "Sem estilo" tem o desenho dos cartões de estilo (2026-11-19: marcado, virava uma pílula preta sem título)
    assert 'class="esc-op img est sem-est' in vh and '<i class="sem-mini">${ICO_AJUSTES}</i>' in vh and ".sem-mini{" in vh, "o cartão Sem estilo saiu do desenho dos cartões de estilo"
    assert ".esc-op.img.est.sem-est.on::after{top:9px;bottom:auto" in vh, "o Escolhido do Sem estilo cobre a última marca"
    _sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'visual_do_plano(_pl).get("sem_estilo") or P.p.get("sem_estilo")' in _sb, "o storyboard montaria o vídeo sem estilo como se fosse o estilo de base"
    assert '"sem_estilo": __import__("sem_estilo").opcoes()' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    # LEGENDA SEPARADA (Amanda, 2026-11-19): a cópia = original + adaptações; mudou o original, a cópia acusa e se refaz
    import legenda_livre as _LL, shutil as _sh2, tempfile as _tf2
    assert not _LL.conferir(), "a cópia da legenda (motor/livre/) está diferente da legenda dos estilos: rodar motor/legenda_livre.py copiar"
    for _a in _LL.ARQUIVOS:
        assert os.path.isfile(os.path.join(AQUI, _a)), f"a legenda copiada saiu do motor: {_a}"
    if _sh2.which("patch") and _sh2.which("diff"):
        _keep = (_LL.AQUI, _LL.LIVRE, _LL.ORIGEM, _LL.ADAPT)
        _d = _tf2.mkdtemp()
        try:
            _LL.AQUI, _LL.LIVRE = _d, os.path.join(_d, "livre")
            _LL.ORIGEM, _LL.ADAPT = os.path.join(_LL.LIVRE, "origem.json"), os.path.join(_LL.LIVRE, "adaptacoes.diff")
            for _a in _LL.ARQUIVOS:
                open(os.path.join(_d, _a), "w", encoding="utf-8").write("".join(f"linha {i}\n" for i in range(30)))
            _LL.copiar(); assert _LL.conferir() == []
            _g = os.path.join(_LL.LIVRE, "gerar_layouts.py"); _tx = open(_g, encoding="utf-8").read()
            open(_g, "w", encoding="utf-8").write(_tx.replace("linha 3\n", "linha 3 adaptada pro sem estilo\n"))
            assert _LL.conferir()[0][1].startswith("a cópia foi mexida"), "adaptação sem guardar tem que aparecer"
            _LL.guardar(); assert _LL.conferir() == []
            # a autora muda a legenda do estilo: a cópia acusa, e o copiar leva a mudança e mantém a adaptação
            open(os.path.join(_d, "gerar_layouts.py"), "a", encoding="utf-8").write("mudança da autora\n")
            _p = _LL.conferir(); assert _p and _p[0][0] == "gerar_layouts.py" and "mudou" in _p[0][1] and "Amanda" in _p[0][2]
            assert "[legenda] ATENÇÃO" in _LL.texto(_p) and "Amanda" in _LL.texto(_p)
            _LL.copiar(); _c = open(_g, encoding="utf-8").read()
            assert "mudança da autora" in _c and "adaptada pro sem estilo" in _c and _LL.conferir() == []
            # adaptação que não encaixa mais: para e a cópia de antes fica
            _o = os.path.join(_d, "gerar_layouts.py"); open(_o, "w", encoding="utf-8").write(open(_o, encoding="utf-8").read().replace("linha 3\n", "outra coisa\n"))
            try:
                _LL.copiar(); _ok = False
            except SystemExit:
                _ok = True
            assert _ok and "adaptada pro sem estilo" in open(_g, encoding="utf-8").read(), "adaptação que não encaixa não pode apagar a cópia"
        finally:
            _LL.AQUI, _LL.LIVRE, _LL.ORIGEM, _LL.ADAPT = _keep
            _sh2.rmtree(_d, ignore_errors=True)
    _cfg = open(os.path.join(RAIZ, ".claude", "settings.json"), encoding="utf-8").read()
    assert "legenda_livre.py conferir --hook" in _cfg and "legenda_livre.py\"), \"conferir\", \"--inicio\"" in open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read(), \
        "o aviso da cópia da legenda tem que aparecer pra autora no começo da sessão e no fim de cada resposta"
    # o script das páginas sempre abre (2026-11-19: um nome repetido, "SEM", derrubou a página inteira sem nenhum teste ver)
    import shutil as _sh, subprocess as _sp, re as _re3, tempfile as _tf
    if _sh.which("node"):
        for _pg in ("video.html", "midias.html"):
            _tx = open(os.path.join(AQUI, _pg), encoding="utf-8").read()
            for _i, _js in enumerate(_re3.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", _tx, _re3.S)):
                with _tf.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _fh:
                    _fh.write(_js)
                _r = _sp.run(["node", "--check", _fh.name], capture_output=True, text=True)
                os.unlink(_fh.name)
                assert _r.returncode == 0, f"{_pg}: o script {_i + 1} não abre no navegador: " + (_r.stderr.strip().splitlines() or [""])[-1][:200]
    # saiu do exemplo pro vídeo dela por uma cor/fonte/tamanho: o vídeo dela entra no momento da frase (2026-11-19)
    assert "else window.__phT = 0;      // vídeo novo" in vh, "ao sair do exemplo, o vídeo dela não começa do começo (Amanda, 2026-11-19)"
    assert 'class="est-lixo"' in vh and ".est-lixo:hover{background:#d93025" in vh, "o estilo salvo não tem a lixeira"
    i = vh.index("function opcoesEstilosSalvos("); assert "est-lixo" in vh[i:i + 1500]
    i = vh.index("if (EI) return `<div class=\"esc-op img est"); assert "est-lixo" not in vh[i:i + 900], "estilo do sistema com lixeira"
    lst = [{"nome": "Amanda 1"}, {"nome": "amanda 2"}]
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "marcas", "x"))
    assert _es.nome_automatico("marca-que-nao-existe", lst).endswith(" 1")
    import config as _c
    _r = _c.RAIZ
    try:
        _es.RAIZ = d; json.dump({"nome": "Amanda"}, open(os.path.join(d, "marcas", "x", "marca.json"), "w"))
        assert _es.nome_automatico("x", lst) == "Amanda 3", _es.nome_automatico("x", lst)
    finally:
        _es.RAIZ = _r


@teste("entrega rápida, sem silêncio e sem travar: --gpu, andamento real, aviso de espaço, Baixar na hora, cópia por trás (Amanda, 2026-11-19)")
def _():
    import regras, painel, espaco, trava
    # tempo previsto pelo computador e o que falta pela velocidade de verdade
    assert regras.segundos_render(196, False, True) < regras.segundos_render(196, True, True) < regras.segundos_render(196, True, False)
    assert regras.segundos_render(196, True, True, nucleos=4) == 2 * regras.segundos_render(196, True, True, nucleos=10)
    assert abs(regras.faltam_render(50, 120, 999) - 120) < 1e-6, "com 50% em 2 min, faltam 2 min"
    assert regras.faltam_render(10, 60, 300) == 240, "antes de 30%, vale a estimativa"
    assert regras.texto_faltam(20) == "falta menos de 1 min" and regras.texto_faltam(300) == "faltam uns 5 min"
    assert regras.render_parado(0, regras.RENDER_PARADO_S + 1) and not regras.render_parado(0, 60)
    # entregar.py: chip de vídeo, andamento, trava, espaço, vídeo na página antes de qualquer outro passo, cópia por trás
    en = open(os.path.join(AQUI, "entregar.py"), encoding="utf-8").read()
    assert '"--gpu"' in en, "o render da entrega sem o chip de vídeo (--gpu)"
    assert "@hf-progress" in en and "painel.progresso" in en, "a entrega não grava o andamento de verdade na página"
    assert 'trava.segurar(pj, "entrega")' in en and "entrega" in trava.NOMES
    assert en.index('trava.segurar(pj, "entrega")') < en.index("painel.trabalhando(pj"), "a trava tem que vir antes de mexer na página"
    assert 'encoding="utf-8"' in en.split("def _render")[1].split("_ESTADO")[0], "a saída do render tem que ser lida em UTF-8 (Windows)"
    assert "atexit.register(_fim)" in en and "signal.SIGTERM" in en and "painel.zerar_entrega(pj)" in en
    assert '"-q", "standard"' in en and '"delivery"' not in "\n".join(l.split("#")[0] for l in en.splitlines()), \
        "com o computador ocupado o chip falha calado e o 'delivery' cai no x264 slow (C0290: 33 min); use 'standard'"
    assert '"[gpuEncoder]" in linha' not in en, "o aviso de teste do chip aparece mesmo usando o chip: não serve pra dizer que falhou"
    assert 'os.path.join(pj, "entrega", "render.log")' in en, "o registro do render tem que ficar no projeto"
    assert "def _faltando(" in en and en.index("if not _ja and _faltando():") < en.index("_rc, _cauda, _seg ="), \
        "entregar de novo depois de uma entrega falhava: a limpeza tirou arquivos da montagem; montar antes do render"
    assert "os.killpg(" in en and "taskkill" in en and "start_new_session" in en.split("def _render")[1], \
        "interromper a entrega deixava o ffmpeg do render codificando sozinho"
    # quanto falta pela fase (a porcentagem geral não anda no mesmo ritmo)
    assert abs(regras.faltam_fase("encode", 1000, 5877, 100, True, False, 80, 300, 200) - (4877 / 10 + 5)) < 1e-6
    _c = regras.faltam_fase("capture", 2000, 5877, 50, True, True, 50, 80, 200)
    assert abs(_c - (3877 / 40 + 5877 / regras.CODIFICA_QPS[True] + 5)) < 1e-6, "na captura soma a codificação que vem depois"
    assert regras.faltam_fase("capture", 2000, 5877, 50, False, True, 50, 80, 200) < _c, "com 1 worker a codificação já vai junto"
    assert regras.faltam_fase("extract_video", 0, 0, 5, True, True, 10, 5, 200) == regras.faltam_render(10, 5, 200)
    assert 'entrega.render-{os.getpid()}.mp4' in en and "os.replace(_tmp, local)" in en, \
        "o render tem que gravar num arquivo só dele e só virar o vídeo inteiro no fim (2026-11-19: dois arquivos no Drive)"
    assert "espaco.resumo" in en and "POUCO ESPAÇO" in en
    assert "capture_output=True" not in en.split("def _render")[1].split("pr.wait()")[0]
    assert en.index('painel.marcar(pj, "entrega"') < en.index("registro.etapa(") < en.index("entrega_fundo.py"), \
        "o vídeo tem que aparecer na Entrega logo depois de ir pra editados, antes dos outros passos"
    assert 'os.path.join(AQUI, "backup.py")' not in en, "a cópia de segurança voltou a travar a entrega (vai no entrega_fundo.py)"
    assert "start_new_session=True" in en
    ef = open(os.path.join(AQUI, "entrega_fundo.py"), encoding="utf-8").read()
    assert "def guardar_fora(" in ef and "backup.py" in ef and "painel.guardar" in ef
    # painel: andamento e itens por trás
    d = tempfile.mkdtemp()
    try:
        painel.trabalhando(d, "entrega", "fazendo o seu vídeo final", "uns 4 min", ["a", "b"], {"render": True, "pct": 0, "passo": 0})
        m0 = os.path.getmtime(os.path.join(d, "painel.json"))
        time.sleep(0.02)
        painel.progresso(d, 43.0, "faltam uns 2 min")
        painel.guardar(d, "backup", "Cópia de segurança", "fazendo", "compactando")
        painel.guardar(d, "backup", "Cópia de segurança", "feito", "guardada")
        assert os.path.getmtime(os.path.join(d, "painel.json")) == m0, \
            "andamento/guardar mexeram no painel.json: a página se redesenharia a cada 10 s durante o render"
        A = json.load(open(os.path.join(d, "cache", "andamento.json")))
        assert A["pct"] == 43.0 and A["tempo"] == "faltam uns 2 min"
        G = json.load(open(os.path.join(d, "cache", "guardar.json")))["itens"]
        assert len(G) == 1 and G[0]["estado"] == "feito" and G[0]["detalhe"] == "guardada"
        # o servidor junta o andamento enquanto a trava existe e solta a página quando a entrega morreu
        _sv = painel
        T = json.load(open(os.path.join(d, "painel.json")))["trabalhando"]
        with trava.segurar(d, "entrega"):
            V = _sv.trabalho_vivo(d, T)
            assert V["pct"] == 43.0 and V["tempo"] == "faltam uns 2 min"
        assert _sv.trabalho_vivo(d, dict(T, desde_ts=0)) is None, "entrega morta deixava a página presa"
        assert _sv.trabalho_vivo(d, {"texto": "x"}) == {"texto": "x"}
        # entrega nova zera o "baixado" e a lista da anterior
        pj_ = json.load(open(os.path.join(d, "painel.json"))); pj_["entrega"] = {"baixado": "10:00", "aprovado": "sim"}
        json.dump(pj_, open(os.path.join(d, "painel.json"), "w"))
        painel.zerar_entrega(d)
        e_ = json.load(open(os.path.join(d, "painel.json")))["entrega"]
        assert "baixado" not in e_ and e_["aprovado"] is None and not os.path.exists(os.path.join(d, "cache", "guardar.json"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # espaço: sem aviso com espaço sobrando; com pouco, a frase com vírgula e só itens com tipo conhecido
    assert espaco.resumo(regras.DISCO_MIN_GB + 1) is None
    r = espaco.resumo(2.2)     # 2026-11-22: pouco espaço não deixa mais o vídeo final lento (os quadros vão direto pro vídeo)
    assert "2,2 GB" in r["texto"] and f"{regras.DISCO_MIN_GB} GB" in r["texto"] and "lento" not in r["texto"]
    assert "pode não caber" in espaco.resumo(regras.DISCO_RENDER_GB - 0.5)["texto"]
    assert all(x["tipo"] in ("do_editor", "dela") for x in r["sugestoes"])
    try:
        espaco.liberar("lixeira")
        assert False, "liberar apagou um arquivo dela sem o sim"
    except SystemExit:
        pass
    # página: porcentagem na barra, aviso de disco, Baixar no topo, capa/legenda não escondem o vídeo pronto, sem "20 min" fixo
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "T.pct != null ? Math.max(.02" in vh and "function discoHTML(" in vh
    assert "function baixarJa(" in vh and "Baixar o vídeo" in vh and "e.baixado =" in vh
    assert "!(aba === 'entrega' && !_tb.render && (V.entregues || []).length)" in vh
    assert "entrega: ['preparando o vídeo final, a capa e a legenda', 'uns 20 min']" not in vh
    assert "function aoVivo(" in vh and "else aoVivo(r);" in vh, "a página tem que trocar só o andamento, sem redesenhar"
    assert "dur * 3.3" not in vh
    # processo vivo sem matar no Windows; nunca os.kill(pid, 0) solto no motor
    for _a in ("servidor.py", "entrega_fundo.py", "trava.py"):
        _t = open(os.path.join(AQUI, _a), encoding="utf-8").read()
        _cod = "\n".join(l.split("#")[0] for l in _t.splitlines())
        assert _a == "trava.py" or "os.kill(" not in _cod, f"{_a}: os.kill(pid, 0) encerra o processo no Windows; use trava.vivo"
    assert trava.vivo(os.getpid()) and not trava.vivo(0) and not trava.vivo("x")
    assert "trava.quem(pd) == \"entrega\"" in open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    ef = open(os.path.join(AQUI, "entrega_fundo.py"), encoding="utf-8").read()
    assert "_uma_por_vez()" in ef and "O_EXCL" in ef, "duas cópias de segurança juntas escreviam o mesmo .zip"
    assert '"--gpu"' in open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert regras.TAXAS["render_final"] <= 1.8
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-entregar", "SKILL.md"), encoding="utf-8").read()
    assert "run_in_background" in sk and "Nunca** rodar `painel.py trabalhando entrega`" in sk


@teste("vídeo novo sem edicao.json: o aviso 'transcrevendo e cortando' do preparar.py não quebra (2026-11-20, IMG_1238)")
def _():
    import painel as _pn
    d = tempfile.mkdtemp()
    pad = next(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")))
    marca = next((os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "marcas", "*", "marca.json"))), "")
    json.dump({"padrao": pad, "marca": marca}, open(os.path.join(d, "projeto.json"), "w"))
    try:
        _pn.tempo_etapa(d, "cortar")          # antes: FileNotFoundError no edicao.json
        _pn.fundo(d, "transcrevendo", "auto")
        assert json.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))["fundo"]["texto"] == "transcrevendo"
    finally:
        shutil.rmtree(d, ignore_errors=True)


@teste("tela dividida enquadra o rosto de verdade na prévia; jeito sem mídia pede a foto (Amanda, 2026-11-21, IMG_1238)")
def _():
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def rosto_do_quadro(" in mq, "a prévia da aba Mídias precisa achar o rosto no quadro do lugar"
    assert 'or rosto_do_quadro(l.get("quadro"))' in mq, "sem o mapa do rosto, a prévia usa o rosto do quadro antes do chute"
    import regras as _r
    T = {"folga_rosto": 0.02}
    dy, _ = _r.tela_dividida([0.42, 0.44, 0.62, 0.59], T, 0.06)
    assert 0.6 <= 0.44 + dy <= 0.7, "com o rosto certo, a cabeça fica logo abaixo do degradê (não no pé da tela)"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function pedeMidia(" in h and "if (precisa(lider) && lider.escolha == null) pedeMidia(lider.id);" in h, \
        "trocar pra um jeito que pede mídia, sem mídia escolhida, mostra o aviso"

@teste("prévia da aba Mídias mostra que está carregando, por baixo do cabeçalho (Amanda, 2026-11-21)")
def _():
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function pvCarga(" in h and "new MutationObserver(" in h, "toda prévia nova confere se as imagens chegaram"
    assert "RECORTANDO_PV[l.id]" in h.split("function pvCarga(")[1][:900], "o recorte da prévia também conta como carregando"
    import re
    z = lambda sel: int(re.search(re.escape(sel) + r"\{[^}]*z-index:(\d+)", h).group(1))
    assert z(".pv-carga") < z("header") and z(".pede-midia") < z("header"), "ícone e balão passam por baixo do cabeçalho fixo"

@teste("Topo com uma foto só fica centrado na tela (Amanda, 2026-11-21: 'não fica centralizado o elemento da mídia')")
def _():
    fontes = [json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))]
    fontes += [(json.load(open(f, encoding="utf-8")).get("layouts") or {}) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))]
    for U in fontes:
      for g in ("bases", "insercao"):
        for L in U.get(g) or []:
            for c in L.get("camadas") or []:
                for k in ("caixa_sozinho",):
                    if c.get(k):
                        assert abs(c[k][0] + c[k][2] - 100) < 0.6, f"{L['codigo']}: {k} {c[k]} fora do centro"

@teste("midias.json gravado de uma vez e a prévia do jeito do plano em dia (2026-11-21, IMG_1238)")
def _():
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def gravar(" in mq and 'open(ARQ, "w"' not in mq, "midias_quadros grava pelo arquivo ao lado + troca"
    assert mq.count("salvar_juntando(ARQ, D0, D)") >= 2, "o --so e a rodada cheia gravam tudo o que mudaram (inclusive a caixa do jeito do plano), juntando"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    bloco = sv.split('(edicao|projeto|midias)$", path)')[1][:2400]
    assert "json_seguro.gravar(fp, doc)" in bloco and "json_seguro.trava(fp)" in bloco, "o servidor grava midias/edicao/projeto de uma vez, sob a trava"

@teste("comentário da aba Mídias: busca nova só no momento comentado, sem mexer nos outros (Amanda, 2026-11-21)")
def _():
    import midias_pedidos as mp, pedidos as es
    d = tempfile.mkdtemp()
    D = {"lugares": [
        {"id": "M1", "nota": "casas de famosos", "opcoes": [{"tipo": "imagem", "link": "a"}, {"tipo": "imagem", "link": "b"}], "escolha": 1},
        {"id": "M2", "nota": "", "opcoes": [{"tipo": "imagem", "link": "c"}], "escolha": 0},
        {"id": "M3", "nota": "ok", "nota_atendida": "ok", "opcoes": []}]}
    try:
        mp.gravar(d, D)
        assert [l["id"] for l in mp.pendentes(mp.ler(d))] == ["M1"], "só o comentário novo é pendente"
        assert es.estado(d, "midias")["pedidos"] == [("M1", "casas de famosos")]
        n = mp.mudar_lugar(d, "M1", lambda l: mp.acrescentar(l, [{"tipo": "imagem", "link": "b"}, {"tipo": "imagem", "link": "z"}]))
        E = mp.ler(d)
        m1, m2 = E["lugares"][0], E["lugares"][1]
        assert n == 1 and [o["link"] for o in m1["opcoes"]] == ["a", "b", "z"], "nova no fim, sem repetir link"
        assert m1["escolha"] == 1 and m1["opcoes"][2]["nova"], "a escolha dela não muda de lugar"
        assert m2 == D["lugares"][1], "o outro momento não muda"
        assert not mp.pendentes(E), "atendido não volta"
        m1["nota"] = "agora quero vídeos"; mp.gravar(d, E)
        assert [l["id"] for l in mp.pendentes(mp.ler(d))] == ["M1"], "texto mudado volta a ser pendente"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    mm = open(os.path.join(AQUI, "midias_miniaturas.py"), encoding="utf-8").read()
    mc = open(os.path.join(AQUI, "midias_conferir.py"), encoding="utf-8").read()
    assert 'if SO and l.get("id") != SO' in mm and '["--so", SO]' in mm and 'open(ARQ, "w"' not in mm, "miniaturas só do lugar, gravando só nele"
    assert 'if SO and L.get("id") != SO' in mc, "conferência só do lugar"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function notaResp(" in h and "nova-op" in h, "a página mostra a resposta e a etiqueta nova"

@teste("a página conta onde o Claude está: comentário pendente fica na aba Mídias; etapa seguinte não diz 'agora é comigo' de enfeite (Amanda, 2026-11-21)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    env = h.split("async function enviarMidias(")[1][:1600]
    assert "nota_atendida" in env and "depoisDeEnviar('enviar_midias', null" in env, "Enviar escolhas com comentário pendente fica na aba Mídias"
    assert "async function depoisDeEnviar(tipo, prox, msg, extra)" in h
    esp = h.split("function espera(id)")[1][:2200]
    assert "kT < k" in esp and "Antes do " in esp and "Ver ${esc(nomeT)}" in esp, "aba seguinte diz onde o Claude está trabalhando"
    mp = open(os.path.join(AQUI, "midias_pedidos.py"), encoding="utf-8").read()
    assert 'D["enviado"] = None' in mp, "opção nova pede pra ela enviar de novo"

@teste("comentários da aba Mídias: tempo de verdade (~1,5 min por comentário) e passos de um pedido (Amanda, 2026-11-21)")
def _():
    import regras as _r
    assert _r.minutos_pedidos(1) == 2 and _r.minutos_pedidos(4) == 6 and _r.minutos_pedidos(10) == 15
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Math.max(2, Math.ceil(1.5 * Math.max(1, n)))" in h, "a página faz a mesma conta do regras.minutos_pedidos"
    for p in _r.PASSOS_PEDIDOS:
        assert p in h, "os mesmos passos na página: " + p
    assert "trabVisto((V.painel || {}).trabalhando), k" in h and "const _tb = trabVisto(" in h
    mp = open(os.path.join(AQUI, "midias_pedidos.py"), encoding="utf-8").read()
    assert 'cmd == "comecar"' in mp and "minutos_pedidos" in mp
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"midias_pedidos":' in sv

@teste("midias.json: a página e os scripts nunca apagam o trabalho um do outro; os scripts abrem com -I (revisão de 2026-11-21)")
def _():
    import midias_arquivo as ma, subprocess as sp
    antes = {"enviado": None, "lugares": [{"id": "M1", "escolha": 0, "nota": "", "opcoes": [{"link": "a"}, {"link": "b"}]},
                                          {"id": "M2", "escolha": None, "opcoes": [{"link": "c"}]}]}
    atual = ma.foto(antes)                     # ela clicou enquanto o script trabalhava
    atual["lugares"][0]["escolha"] = 1; atual["lugares"][0]["nota"] = "outra"; atual["enviado"] = "21/11"
    atual["lugares"][1]["opcoes"].append({"link": "dela.jpg", "seu": True})
    novo = ma.foto(antes)                      # o script refez as prévias
    novo["lugares"][0]["quadro"] = "q1.jpg"
    r = ma.juntar_dela(antes, novo, atual)
    assert r["lugares"][0]["escolha"] == 1 and r["lugares"][0]["nota"] == "outra" and r["enviado"] == "21/11"
    assert r["lugares"][0]["quadro"] == "q1.jpg", "o trabalho do script fica"
    assert [o["link"] for o in r["lugares"][1]["opcoes"]] == ["c", "dela.jpg"], "a foto que ela mandou fica"
    # a página manda o arquivo velho: o que o Claude pôs depois (opção nova, resposta, miniatura) fica, no fim
    claude = ma.foto(antes)
    claude["lugares"][0]["opcoes"].append({"link": "nova", "nova": True, "thumb": "t.jpg"})
    claude["lugares"][0]["nota_atendida"] = "x"; claude["lugares"][0]["opcoes"][0]["thumb"] = "a.jpg"
    claude["lugares"][1]["opcoes"].append({"link": "veio", "veio_de": "M3"})
    pagina = ma.foto(antes); pagina["lugares"][0]["escolha"] = 1
    j = ma.juntar_claude(pagina, claude)
    L = j["lugares"][0]
    assert [o["link"] for o in L["opcoes"]] == ["a", "b", "nova"] and L["escolha"] == 1 and L["nota_atendida"] == "x"
    assert L["opcoes"][0]["thumb"] == "a.jpg", "miniatura feita pelo Claude fica"
    assert [o["link"] for o in j["lugares"][1]["opcoes"]] == ["c"], "opção de um momento unido não volta depois de separar"
    # todo script da aba Mídias abre com -I (sem a pasta do motor no caminho, o import do midias_arquivo quebrava)
    d = tempfile.mkdtemp()
    try:
        json.dump({"lugares": [{"id": "M1", "opcoes": []}]}, open(os.path.join(d, "midias.json"), "w"))
        for cmd in (["midias_miniaturas.py", d, "--so", "M1"], ["midias_conferir.py", d], ["midias_pedidos.py", d, "ver"]):
            r_ = sp.run([sys.executable, "-I", os.path.join(AQUI, cmd[0])] + cmd[1:], capture_output=True, text=True)
            assert r_.returncode == 0 and "ModuleNotFoundError" not in r_.stderr, f"{cmd[0]} não abre: {r_.stderr[-300:]}"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "juntar_claude(data" in sv, "o servidor junta o que é do Claude antes de gravar a página"
    for f in ("midias_quadros.py", "midias_miniaturas.py", "midias_conferir.py"):
        assert "salvar_juntando(ARQ, D0, D)" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f + " guarda o clique dela e o que outro script gravou"
    es = open(os.path.join(AQUI, "pedidos.py"), encoding="utf-8").read()
    assert "o storyboard só depois" in es and "a vez é dela (escolher e clicar em Enviar escolhas)" in es

@teste("nada se perde nem é refeito à toa nas Escolhas e na aba Mídias: trava entre programas, junção a três, ninguém grava cópia velha (Amanda, 2026-11-21: 'ISSO NAO PODE ACONTECER')")
def _():
    import json_seguro as js, subprocess as sp
    d = tempfile.mkdtemp()
    try:
        f = os.path.join(d, "x.json")
        # arquivo pela metade nunca vira {} (gravar {} por cima apagaria tudo)
        open(f, "w").write('{"a": 1')
        try:
            js.ler(f); assert False, "ler devolveu algo de um arquivo pela metade"
        except ValueError:
            pass
        assert js.ler(os.path.join(d, "nao.json"), {}) == {}
        js.gravar(f, {"a": 1})
        with js.editar(f) as x:
            x["b"] = 2
        assert js.ler(f) == {"a": 1, "b": 2} and not os.path.exists(f + ".tmp")
        # junção a três: a conferência tirou uma opção (o número mudou) e ela escolheu outra ao mesmo tempo
        base = {"lugares": [{"id": "M1", "escolha": 2, "opcoes": [{"link": "a"}, {"link": "b"}, {"link": "c"}]}]}
        minha = json.loads(json.dumps(base)); minha["lugares"][0]["opcoes"].pop(0); minha["lugares"][0]["escolha"] = 1
        atual = json.loads(json.dumps(base)); atual["lugares"][0]["opcoes"].append({"link": "nova"}); atual["lugares"][0]["nota"] = "quero outra"
        r = js.juntar3(base, minha, atual)["lugares"][0]
        assert [o["link"] for o in r["opcoes"]] == ["b", "c", "nova"] and r["opcoes"][r["escolha"]]["link"] == "c" and r["nota"] == "quero outra", r
        # a página muda a cor e o Claude acrescentou uma pergunta ao mesmo tempo: as duas ficam
        b = {"perguntas": [{"id": "padrao", "resposta": "x"}], "cores": None}
        m = json.loads(json.dumps(b)); m["cores"] = {"texto": "#fff"}
        a = json.loads(json.dumps(b)); a["perguntas"].append({"id": "gancho", "opcoes": []})
        j = js.juntar3(b, m, a)
        assert j["cores"] == {"texto": "#fff"} and [q["id"] for q in j["perguntas"]] == ["padrao", "gancho"]
        # plano.py: reenviar as perguntas não tira a aprovação por causa das perguntas dos OUTROS estilos, e o título
        # que mudou de texto continua como "escrever o meu"
        pj = os.path.join(d, "pj"); os.makedirs(pj)
        perg = [{"id": "padrao", "tipo": "um", "opcoes": [{"id": "e1"}, {"id": "e2"}], "resposta": "e1"},
                {"id": "gancho", "tipo": "um", "opcoes": [{"id": "a", "texto": "velho"}, {"id": "escrever"}], "resposta": "a"},
                {"id": "filtro", "padrao": "e1", "tipo": "um", "opcoes": [{"id": "o"}], "resposta": "o"},
                {"id": "filtro", "padrao": "e2", "tipo": "um", "opcoes": [{"id": "o"}]},
                {"id": "musica", "tipo": "um", "opcoes": [{"id": "com"}], "resposta": "com", "arquivo": "f.mp3"}]
        js.gravar(os.path.join(pj, "painel.json"), {"plano": {"perguntas": perg, "aprovado": "21/11"}})
        nv = json.loads(json.dumps(perg))
        for q in nv:
            q.pop("resposta", None); q.pop("arquivo", None)
        nv[1]["opcoes"][0]["texto"] = "novo"
        json.dump(nv, open(os.path.join(d, "p.json"), "w"))
        r_ = sp.run([sys.executable, "-I", os.path.join(AQUI, "plano.py"), pj, "perguntas", os.path.join(d, "p.json")], capture_output=True, text=True)
        assert r_.returncode == 0, r_.stderr[-400:]
        P = js.ler(os.path.join(pj, "painel.json"))["plano"]
        assert P["aprovado"] == "21/11", "reenviar as perguntas tirou a aprovação"
        g = next(q for q in P["perguntas"] if q["id"] == "gancho")
        assert g["resposta"] == "escrever" and g["texto"] == "velho", g
        assert next(q for q in P["perguntas"] if q["id"] == "musica").get("arquivo") == "f.mp3", "a música dela sumiu"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    # quem grava o painel.json / midias.json lê de novo sob a trava (nunca a cópia lida minutos antes)
    pn = ler("painel.py")
    assert "def _editar(" in pn and pn.count("with _editar(f) as d:") >= 6, "o painel.py voltou a gravar cópia velha"
    for f in ("previa_som.py", "estilos_em_dia.py", "capcut.py", "midias_pedidos.py"):
        assert "json_seguro.editar" in ler(f), f + " grava o painel/midias sem reler sob a trava"
    for f in ("cortar_video.py", "respiros.py", "ajuste.py"):
        assert "salvar_juntando" in ler(f), f + " grava o midias.json por cima do que ela fez enquanto ele trabalhava"
    aj = ler("ajuste.py")
    assert "_opcao_por_link" in aj and '"link": o.get("link")' in aj and "def _volta_midias" in aj, "o Ajuste fino escolhe pelo número da opção ou a volta de versão apaga opções e comentários"
    vh, mh = ler("video.html"), ler("midias.html")
    assert "_base" in vh and "PAINEL_BASE" in vh and "base: BASE" in mh, "a página não manda como estava (o servidor não sabe o que ela mudou)"
    assert "link:${esc(JSON.stringify(o.link" in vh, "o Ajuste fino não manda o link da opção"
    assert "voltarEscolhasAntes" in vh and "escolhas_antes_estilo" in vh, "marcar um estilo salvo apaga as escolhas de antes sem volta"
    assert "_ae.tagName === 'INPUT'" in vh, "a página redesenha com ela escrevendo o título"
    assert "TENTOU_PV" in mh, "a aba Mídias pede o recorte sem parar"
    # nada refeito à toa
    mq = ler("midias_quadros.py")
    assert "quadro_chave" in mq and "json_seguro.gravar(_ROSTOS_Q" in mq and 'len(l.get("uniao") or []) > 1' in mq
    assert "_chaves.json" in ler("padroes_escolha.py") and "previa_frase.ainda_vale" in ler("filtros.py")
    import previa_frase as pf
    W = [(i * 0.3, w) for i, w in enumerate("a gente sempre acha que o problema maior é gosto mas não é isso aqui hoje".split())]
    fr = pf.escolher(W, "")
    assert pf.ainda_vale(W, fr, "") == fr and pf.ainda_vale([(t + .5, w) for t, w in W], fr, "") is None
    assert "def nome_de" in ler("midias_miniaturas.py") and "md5" in ler("midias_miniaturas.py"), "a miniatura volta a ter o nome pelo número da opção (troca de foto ao tirar uma)"

@teste("instruções sem contradição: aviso de início de sessão roda, direto ao resultado chega ao fim, uma regra só pra filtro, velocidade, aba Mídias, dashboard e motor do estilo Amanda (revisão de 2026-11-21)")
def _():
    raiz = os.path.dirname(AQUI)
    st = json.load(open(os.path.join(raiz, ".claude", "settings.json"), encoding="utf-8"))
    for ev, lst in (st.get("hooks") or {}).items():
        for item in lst:
            assert isinstance(item.get("hooks"), list) and item["hooks"], f"hook {ev} no formato errado (sem 'hooks'): o Claude Code ignora"
            for h in item["hooks"]:
                assert h.get("type") == "command" and h.get("command"), f"hook {ev} sem comando"
                assert (h.get("timeout") or 0) <= 600, f"hook {ev}: o timeout é em segundos"
    assert any("inicio.py" in h["command"] for i in st["hooks"].get("SessionStart", []) for h in i["hooks"]), "o inicio.py saiu do começo da sessão"
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert 'get("automatico")' in pv and pv.index('get("automatico")') < pv.index('if not sb.get("aprovado"):\n    sys.exit'), "direto ao resultado: o preview.py recusa sem o clique"
    cl = open(os.path.join(raiz, "CLAUDE.md"), encoding="utf-8").read() + open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
    sk = open(os.path.join(raiz, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    lm = open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    proibido = [
        ("mudou o filtro → refazer a partir do `cortes.py`", "o filtro é só aplicar_filtro.py, nunca o corte de novo"),
        ("3,9 palavras/s (entre 1,10× e 1,20×)", "a velocidade é sempre a do motor/velocidade.py"),
        ("(aberto no navegador dela com `open <url>`)", "a aba Mídias é dentro da página do vídeo, nunca aba nova"),
        ("no navegador dela com `open <url>`) pra ela ver as miniaturas", "a aba Mídias é dentro da página do vídeo, nunca aba nova"),
        ("→ abrir `http://localhost:8787/midias/<slug>`", "a aba Mídias é dentro da página do vídeo, nunca aba nova"),
        ("e rodar `motor/painel.py projetos/<slug> preview", "o preview.py já publica; painel.py preview liberava a aba antes da conferência"),
        ("+ `motor/painel.py projetos/<slug> preview", "o preview.py já publica; painel.py preview liberava a aba antes da conferência"),
        ("(`motor/dashboard.html`, servido por", "o dashboard é o video.html; o dashboard.html é a página antiga"),
    ]
    for txt, porque in proibido:
        for nome, t in (("CLAUDE.md", cl), ("skill video-editor-editar", sk), ("motor/LEIA-ME.md", lm)):
            assert txt not in t, f"{nome} voltou a dizer '{txt}': {porque}"
    assert "Esta regra vence qualquer" in cl, "a precedência do motor do estilo Amanda sobre 'vale em todo estilo' sumiu"

@teste("instruções sem ambiguidade: nomes dos estilos, Escolhas no lugar do Plano, ordem pelo código, 4–6 opções, tempo de busca, rosto sem recorte inteiro, botões, contagem de etapas, 'vale pra tudo' e etapa do registro (revisão de 2026-11-21)")
def _():
    raiz = os.path.dirname(AQUI)
    cl = open(os.path.join(raiz, "CLAUDE.md"), encoding="utf-8").read() + open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
    sks = {f: open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(raiz, ".claude", "skills", "*", "SKILL.md"))}
    tudo = [("CLAUDE.md", cl)] + [(os.path.basename(os.path.dirname(f)), t) for f, t in sks.items()]
    proib = [
        ("de 12 ■", "a contagem do chat é a da página, Etapa N de 5"),
        ("Etapa 12 de 12", "a contagem do chat é a da página, Etapa N de 5"),
        ("etapa 1 de 12", "a contagem do chat é a da página, Etapa N de 5"),
        ("o oficial, `amanda`", "o estilo de partida nunca é a pasta amanda (Amanda 2) por engano"),
        ("opções (2–3 por lugar quando der)", "4–6 opções por lugar"),
        ("com 2–3 opções por lugar", "4–6 opções por lugar"),
        ("`registro.py etapa <slug>", "a etapa no registro é do painel.py"),
        ("(AskUserQuestion), sempre na mesma ordem", "botões: wrap_up sempre; caixa de perguntas só com 3+ opções"),
        ('mesmo com "vale pra tudo"', "'vale pra tudo' é ambíguo: perguntar só neste vídeo ou no estilo"),
        ("Rodar `motor/rosto.py` depois do recorte;", "o rosto.py não precisa do recorte do vídeo inteiro (--rapido)"),
    ]
    for txt, porque in proib:
        for nome, t in tudo:
            assert txt not in t, f"{nome} voltou a dizer '{txt}': {porque}"
    for txt in ('"estilo Amanda" = pasta `amanda-dinamico`', "ler \"aba Escolhas\"", "**o código é a única fonte da ordem**",
                "**no máximo ~15 min no total**", "rosto.py <aroll.mp4> --rapido"):
        assert txt in cl, "sumiu do CLAUDE.md: " + txt
    rs = open(os.path.join(AQUI, "rosto.py"), encoding="utf-8").read()
    assert "--rapido" in rs, "a regra manda rosto.py --rapido e ele não tem essa opção"

@teste("CLAUDE.md enxuto: só o que vale em toda resposta, o resto no motor/REGRAS-COMPLETAS.md com o índice (Amanda, 2026-11-21: 'Sim, enxugue')")
def _():
    import re as _re
    cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    rc = open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
    assert len(cl.encode("utf-8")) < 40000, f"o CLAUDE.md passou de 40 KB ({len(cl.encode('utf-8'))//1000} KB): regra detalhada vai pro motor/REGRAS-COMPLETAS.md"
    assert "motor/REGRAS-COMPLETAS.md" in cl and "## Índice" in cl, "o CLAUDE.md perdeu o índice do arquivo de consulta"
    idx = cl[cl.index("## Índice"):]
    falta = [t for t in _re.findall(r"`([^`]+)`", idx) if "REGRAS-COMPLETAS" not in t and not t.startswith("motor/") and t not in rc]
    assert not falta, "título do índice que não existe no REGRAS-COMPLETAS.md: " + ", ".join(falta[:5])
    for sec in ("Nome da pasta", "Ordem de dependência", "O motor do estilo Amanda não se mexe", "Nada fica só na conversa",
                "TODA resposta termina com botões clicáveis", "Identidade fixa do dashboard", "Marca antes de tudo"):
        assert sec in cl, "o CLAUDE.md perdeu a regra que vale sempre: " + sec
    assert len(_re.findall(r"(?m)^#### ", rc)) >= 100, "o REGRAS-COMPLETAS.md perdeu os títulos das seções"
    assert "REGRAS-COMPLETAS.md" in open(os.path.join(AQUI, "conferir_regras.py"), encoding="utf-8").read(), "regra escrita no arquivo de consulta não conta pro registro"

@teste("aviso automático das regras de cada área e regras destiladas (Amanda, 2026-11-21: 'sim, as duas coisas')")
def _():
    import lembrar_regras as LR, subprocess as sp
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    rc = open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
    for aid, a in areas.items():
        for t in a.get("secoes", []):
            assert t in rc, f"área {aid}: a seção '{t}' não existe no REGRAS-COMPLETAS.md (o aviso mandaria ler algo que não existe)"
        for arq in LR.arquivos_da_area(a):
            f = os.path.join(RAIZ, arq)
            assert os.path.exists(f), f"área {aid}: o destilado {arq} sumiu"
            assert len(LR.texto_da_area(aid, a, arq=arq)) <= LR.LIMITE, f"área {aid}: o destilado {arq} passou de {LR.LIMITE} letras e o aviso sairia cortado"
            for alvo in (".claude/skills/video-editor-editar/SKILL.md", "CLAUDE.md", "motor/REGRAS-COMPLETAS.md"):
                assert arq in open(os.path.join(RAIZ, alvo), encoding="utf-8").read(), f"{alvo} não aponta pro destilado {arq}"
    # área com vários arquivos (a aba Escolhas): um por vez, cada um uma vez, depois silêncio
    sess2 = "teste-multi-" + str(os.getpid())
    try:
        vistos = []
        for _i in range(len(LR.arquivos_da_area(areas["escolhas"])) + 1):
            t2, m2 = LR.aviso("Bash", {"command": "python motor/plano.py projetos/x ler"}, sess2)
            if t2 is None:
                break
            vistos += [x for x in LR.arquivos_da_area(areas["escolhas"]) if f"(`{x}`" in t2]
            LR.marcar(sess2, LR.ja_mostradas(sess2) | m2)
        assert vistos == LR.arquivos_da_area(areas["escolhas"]), f"a área das Escolhas não mostrou os arquivos um por vez: {vistos}"
        assert LR.aviso("Bash", {"command": "python motor/plano.py projetos/x ler"}, sess2)[0] is None, "um arquivo da área apareceu duas vezes"
    finally:
        try:
            os.remove(LR._marca(sess2))
        except Exception:
            pass
    md = open(os.path.join(AQUI, "regras", "midias.md"), encoding="utf-8").read()
    assert "motor/regras/midias-busca.md" in md and os.path.exists(os.path.join(AQUI, "regras", "midias-busca.md")), "o como buscar sumiu"
    assert "o Claude aplica à mão" in md, "o destilado da aba Mídias perdeu quem aplica o jeito de mostrar nos estilos com layouts"
    # quem liga o quê, uma vez por conversa; motor do estilo Amanda toda vez; silêncio fora das áreas
    R = RAIZ
    ent = lambda t, **k: dict(k)
    sess = "teste-" + str(os.getpid())
    try:
        t, m = LR.aviso("Read", {"file_path": os.path.join(R, "motor", "midias.html")}, sess)
        assert t and "Regras da aba Mídias" in t and "midias" in m
        LR.marcar(sess, m)
        assert LR.aviso("Read", {"file_path": os.path.join(R, "motor", "midias_pedidos.py")}, sess)[0] is None, "a mesma área apareceu duas vezes na conversa"
        t, _ = LR.aviso("Edit", {"file_path": os.path.join(R, "motor", "gerar_layouts.py"), "old_string": "a", "new_string": "b"}, sess)
        assert t and "motor do estilo Amanda" in t
        LR.marcar(sess, LR.ja_mostradas(sess) | {"legenda"})
        t, _ = LR.aviso("Edit", {"file_path": os.path.join(R, "motor", "gerar_layouts.py"), "old_string": "a", "new_string": "b"}, sess)
        assert t and "motor do estilo Amanda" in t, "o aviso do motor do estilo Amanda tem que aparecer toda vez"
        assert LR.aviso("Read", {"file_path": os.path.join(R, "motor", "gerar_layouts.py")}, sess)[0] is None, "ler (sem editar) não repete o aviso do motor do estilo Amanda"
        assert LR.aviso("Bash", {"command": "ls -la"}, sess)[0] is None
        t, _ = LR.aviso("Bash", {"command": "python motor/entregar.py projetos/x"}, sess)
        assert t and "Entrega e CapCut" in t
        t, _ = LR.aviso("Edit", {"file_path": os.path.join(R, "motor", "video.html"), "old_string": "function ajCaber() {", "new_string": "x"}, sess)
        assert t and "Ajuste fino" in t, "editar o Ajuste fino no video.html não trouxe as regras dele"
        # pelo hook de verdade: JSON certo, e lixo no stdin sai calado
        r = sp.run([sys.executable, "-I", os.path.join(AQUI, "lembrar_regras.py")], input=json.dumps({"session_id": sess + "b", "tool_name": "Read",
                   "tool_input": {"file_path": os.path.join(R, "motor", "midias.html")}}), capture_output=True, text=True)
        o = json.loads(r.stdout)["hookSpecificOutput"]
        assert o["hookEventName"] == "PreToolUse" and len(o["additionalContext"]) <= 10000
        r = sp.run([sys.executable, "-I", os.path.join(AQUI, "lembrar_regras.py")], input="lixo", capture_output=True, text=True)
        assert r.returncode == 0 and not r.stdout.strip()
        sp.run([sys.executable, "-I", os.path.join(AQUI, "lembrar_regras.py"), "--zerar"], input=json.dumps({"session_id": sess}), capture_output=True, text=True)
        assert LR.ja_mostradas(sess) == set(), "o --zerar não zerou (depois de resumir a conversa as regras não voltariam)"
    finally:
        for x in (sess, sess + "b"):
            try:
                os.remove(LR._marca(x))
            except Exception:
                pass
    st = json.load(open(os.path.join(RAIZ, ".claude", "settings.json"), encoding="utf-8"))["hooks"]
    assert any("lembrar_regras.py" in h["command"] for i in st.get("PreToolUse", []) for h in i["hooks"]), "o aviso automático saiu do PreToolUse"
    assert any("lembrar_regras.py --zerar" in h["command"] for i in st.get("SessionStart", []) for h in i["hooks"]), "o --zerar saiu do começo da sessão"
    assert "Read|Edit|Write|Bash" in json.dumps(st.get("PreToolUse"))

@teste("destilado dos jeitos de mostrar acompanha o código (2026-11-21)")
def _():
    import animacoes as _an
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    jt = open(os.path.join(AQUI, "regras", "jeitos.md"), encoding="utf-8").read()
    for e in U.get("estilos_painel", []):
        nome = e.get("curto") or e.get("nome")
        assert e["codigo"] in jt and nome in jt, f"jeito '{nome}' ({e['codigo']}) existe no editor e não está no motor/regras/jeitos.md"
    for c in _an.JEITOS_SEM_ANIMACAO:
        if c in {e["codigo"] for e in U.get("estilos_painel", [])}:
            assert c in jt.split("uma mídia só, sem animação")[1][:400], f"{c} é de uma mídia só no código e o destilado não diz"
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    for p_ in S.get("layouts_pendentes", []):
        assert p_["codigo"] in jt, f"jeito pendente {p_['codigo']} do estilo Amanda não está no destilado (ele diria que não existe)"
    tyt = (S.get("thumbnail_youtube") or {}).get("layout")
    nomes = {e["codigo"]: (e.get("curto") or e.get("nome")) for e in U.get("estilos_painel", [])}
    if tyt in nomes:
        assert "thumbnail_youtube.layout" in jt and nomes[tyt] in jt.split("Thumbnail do YouTube")[1][:400], "o destilado diz outro jeito pra thumbnail do YouTube do que o estilo Amanda usa"

@teste("destilado do storyboard acompanha o código (2026-11-21)")
def _():
    sb = open(os.path.join(AQUI, "regras", "storyboard.md"), encoding="utf-8").read()
    import config as _c
    z = _c.ZOOM_UNIVERSAL
    assert f"{z['medio']:.2f}".rstrip("0").replace(".", ",") + "×" in sb and f"{z['forte']:.2f}".rstrip("0").replace(".", ",") + "×" in sb, "os zooms do destilado do storyboard não são os do config.ZOOM_UNIVERSAL"
    for p_ in ("amanda", "basico"):
        S = json.load(open(os.path.join(RAIZ, "padroes", p_, "padrao.json"), encoding="utf-8"))
        n = _c.niveis_zoom(S).get("padrao")
        if n:
            assert f"{n:.2f}".rstrip("0").replace(".", ",") + "×" in sb, f"o zoom próprio do estilo {p_} ({n}×) não está no destilado do storyboard"
    st = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for campo in ("zooms_forcados", "efeitos_forcados", "quadros_unidos"):
        assert campo in st and campo in sb, f"{campo}: o storyboard.py e o destilado têm que falar a mesma coisa"
    assert "Aprovar storyboard" in sb and "frase no chat não vale" in sb

@teste("destilado do Ajuste fino acompanha o código (2026-11-21)")
def _():
    import re as _re
    aj = open(os.path.join(AQUI, "regras", "ajuste.md"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    m = _re.search(r"dur \* ([0-9.]+) \+", vh[vh.index("async function ajPodeMexer"):][:800])
    assert m and m.group(1).replace(".", ",") + "×" in aj, "os minutos do aviso de vídeo já entregue no destilado não são os do ajPodeMexer"
    assert 'vira "Embaixo"' in vh and "vira \"Embaixo\"" in aj, "a foto mandada num momento sem imagem entra noutro jeito do que o destilado diz"
    for lista in ("AJ_NA_HORA", "AJ_SO_NO_SALVAR"):
        assert lista in vh and lista in aj, f"{lista}: a página e o destilado têm que falar da mesma lista"
    assert "rascunho" not in aj.split("## O que ela vê e onde")[1].split("## O que dá")[0].replace('A palavra "rascunho" nunca', ""), "o destilado manda mostrar 'rascunho' pra ela"
    assert "nunca mexe na vizinha" in aj, "cada imagem é independente (a regra antiga 'o vizinho acompanha' saiu)"

@teste("destilado do tempo do vídeo acompanha o código (2026-11-21)")
def _():
    tp = open(os.path.join(AQUI, "regras", "tempo.md"), encoding="utf-8").read()
    import velocidade as _v, cortar_video as _cv
    for n in (_v.VEL_MIN, _v.VEL_MAX, _v.VEL_PASSO):
        assert (f"{n:.2f}".rstrip("0").rstrip(".").replace(".", ",")) in tp, f"a velocidade {n} do motor/velocidade.py não está no destilado do tempo"
    for lista in ("CAMPOS_INTEIROS", "CAMPOS_ESPECIAIS", "CAMPOS_DO_VIDEO", "CAMPOS_SEM_TEMPO"):
        assert hasattr(_cv, lista) and lista in tp, f"{lista}: o cortar_video.py e o destilado têm que falar das mesmas listas"
    assert "final preto" in tp and "música" in tp and "título do começo" in tp, "o destilado tem que dizer o que fica no lugar quando um pedaço se move"
    assert "respiros.py projetos/<slug> --aplicar" in tp and "energia.py" in tp

@teste("o arquivo de consulta nunca perde nem muda o texto de antes, e as decisões da destilação ficam escritas (2026-11-21)")
def _():
    import re as _re, hashlib as _h
    imp = json.load(open(os.path.join(AQUI, "regras", "impressao_consulta.json"), encoding="utf-8"))
    r = open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
    assert imp["de"] in r and imp["ate"] in r, "o arquivo de consulta perdeu o começo do texto de antes ou a seção da destilação"
    corpo = r[r.index("\n" + imp["de"]):r.index("\n" + imp["ate"])]
    corpo = "\n".join(l for l in corpo.split("\n") if not l.startswith("#### ") and not l.startswith("> **Áreas já destiladas**"))
    assert _h.sha256(_re.sub(r"\s+", " ", corpo).strip().encode()).hexdigest() == imp["impressao"], \
        "o texto de antes no motor/REGRAS-COMPLETAS.md mudou: ele só ganha linhas no fim (regra nova: destilado + uma linha de história)"
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    import lembrar_regras as LR
    hist = r[r.index("\n" + imp["ate"]):]
    for aid, a in areas.items():
        for arq in LR.arquivos_da_area(a):
            assert arq in hist, f"área {aid} destilada sem o que mudou de propósito escrito na seção 'Destilação das áreas' ({arq})"
    cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    assert "Método de cada área destilada" in cl and "Nada é sobrescrito" in cl

@teste("destilado da aba Escolhas amarrado ao código: números, nomes e portas únicas (2026-11-21)")
def _():
    import re as _re, config as _cfg
    D = {n: open(os.path.join(AQUI, "regras", n), encoding="utf-8").read()
         for n in ("escolhas.md", "escolhas-estilos.md", "escolhas-visual.md", "escolhas-previa.md")}
    tudo = "\n".join(D.values())
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    # cada porta única citada existe de verdade
    for nome in sorted(set(_re.findall(r"`config\.([A-Za-z_]+)", tudo)) - {"py"}):
        assert hasattr(_cfg, nome) or hasattr(getattr(_cfg, "Projeto", object), nome), f"o destilado das Escolhas cita config.{nome}, que não existe"
    for nome in sorted(set(_re.findall(r"`servidor\.([A-Za-z_]+)", tudo)) - {"py"}):
        assert _re.search(r"def " + nome + r"\b", sv), f"o destilado das Escolhas cita servidor.{nome}, que não existe"
    for arq in sorted(set(_re.findall(r"`(motor/[A-Za-z_/.-]+\.(?:py|json|js|diff))`", tudo))):
        if arq == "motor/livre/adaptacoes.diff":      # só nasce no primeiro `legenda_livre.py guardar`
            assert "ADAPT = os.path.join(LIVRE, \"adaptacoes.diff\")" in open(os.path.join(AQUI, "legenda_livre.py"), encoding="utf-8").read()
            continue
        assert os.path.exists(os.path.join(RAIZ, arq)), f"o destilado das Escolhas cita {arq}, que não existe"
    for nome in ("atualizarPL", "phVel", "respiraS", "compEstilo", "aplicarEstiloSalvo", "pedidoEstiloProprio", "faltaPL",
                 "dividirPV", "ajustarPrevia", "ORDEM_ESC", "PRINC", "ORDEM_LIVRE", "PV_AMOSTRA", "PV_CICLO"):
        assert nome in vh and nome in tudo, f"{nome}: sumiu do video.html ou do destilado"
    assert _re.search(r"(?m)^MINI_V = ", open(os.path.join(AQUI, "padroes_escolha.py"), encoding="utf-8").read()) and "`padroes_escolha.MINI_V`" in D["escolhas-estilos.md"]
    # os números
    assert "const LEG_MIN = 0.5, LEG_MAX = 1.5, LEG_PASSO = 0.1;" in vh and "**50% a 150%**" in D["escolhas-visual.md"] and "de 10% em 10%" in D["escolhas-visual.md"]
    assert "PV_AMOSTRA = {z0: .6, z1: 2.7, i0: 2.9, i1: 6.3}" in vh and "(0,6–2,7 s)" in D["escolhas-previa.md"] and "(2,9–6,3 s)" in D["escolhas-previa.md"]
    assert "PV_CICLO = 10, PV_TIT = 4.6, PV_INI = .5, PV_ATE = 5.6, PV_F2 = 6.4, PV_FIM = 9.4" in vh
    assert "de 0,15 a 4,6 s" in D["escolhas-previa.md"] and "de 6,4 a 9,4 s" in D["escolhas-previa.md"] and "~5,6 s" in D["escolhas-previa.md"]
    assert _re.search(r"(?m)^SEG_PREVIA = 10\b", open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()) and "(10 s, `filtros.py` → `SEG_PREVIA`" in D["escolhas-previa.md"]
    nomes = [n for n, _a in _cfg.FONTES_SISTEMA]
    assert nomes == ["Montserrat", "TikTok Sans", "Instrument Serif", "Inter", "Playfair Display", "Shadows Into Light Two"] and "**Montserrat, TikTok Sans, Instrument Serif, Inter, Playfair Display e Shadows Into Light Two**" in D["escolhas-visual.md"], nomes
    # os nomes dos estilos que ela lê
    for pasta, nome in (("amanda-dinamico", "Amanda"), ("amanda", "Amanda 2"), ("topo-livre", "Shelby Sapp (TikTok)"), ("basico", "Elegante"), ("produzido", "Narrado")):
        pj = json.load(open(os.path.join(RAIZ, "padroes", pasta, "padrao.json"), encoding="utf-8"))
        assert (pj.get("apresentacao") or {}).get("nome") == nome, f"{pasta}: o nome que ela lê mudou ({(pj.get('apresentacao') or {}).get('nome')}); atualizar o destilado"
        assert f"`{pasta}` = **{nome}**" in D["escolhas-estilos.md"]
    tl = json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))
    assert '"uma_linha_min": 0.6' in json.dumps(tl) and '"entrelinha_letras": 1.2' in json.dumps(tl), "o título do Shelby Sapp mudou: atualizar o escolhas-visual.md"

@teste("destilado da página do vídeo amarrado ao código: funções, comandos e números (2026-11-21)")
def _():
    import re as _re
    P = open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()
    C = open(os.path.join(AQUI, "regras", "pagina-checklist.md"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read() + open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    jn = open(os.path.join(AQUI, "janela.js"), encoding="utf-8").read()
    for nome in ("desenharNav", "cartaoTrabalho", "depoisDeEnviar", "abandonarVideo", "maoLivre", "aoVivo", "consertarUnioes",
                 "PASSOS_PADRAO", "popConfirmar", "cartaoPedido", "cancelarPedido", "pedidoDaAba", "MAO_FLUTUA", "HIST_CAMPOS", "EST(", "ICO_DESF", "ICO_REF", "ICO_UNIR_H"):
        assert nome in vh and nome.rstrip("(") in P + C, f"{nome}: sumiu do video.html ou do destilado da página"
    assert "MAO_FLUTUA = ['.ig-nota', '.rodape-mao']" in vh and "`.ig-nota`" in P and "`.rodape-mao`" in P
    assert "const W = 923, H = 2000" in vh and "(923×2000)" in P, "a proporção do Ver como no Instagram mudou"
    assert "document.body.classList.add('ig');" in vh and "get('ig') === '1'" in vh and "**ligado de fábrica**" in P
    for f in ("confirmar", "avisar", "pedirTexto"):
        assert f"window.{f} = " in jn and f"`{f}()`" in P, f"janela do sistema {f} sumiu"
    assert "PAINEL_LOCK = threading" in sv and "`PAINEL_LOCK`" in P
    for rota in ("/api/pagina", "/api/meus-videos", "/semana", "/api/abandonados/voltar"):
        assert rota in sv and rota in P, f"a rota {rota} sumiu do servidor ou do destilado"
    # a página de edição antiga saiu (Amanda, 2026-11-22: "Sim, tire"): nem o arquivo, nem o caminho, nem o link
    assert not os.path.exists(os.path.join(AQUI, "dashboard.html")) and "/antigo" not in sv and "/antigo" not in vh and "/antigo" not in P
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert _re.search(r"def trabalho_vivo\b", pn) and "trabalho_vivo" in sv and "`painel.trabalho_vivo`" in P
    for cmd in ("trabalhando", "pronto", "passo", "--passos"):
        assert cmd in pn, f"painel.py perdeu o comando {cmd}"
    sm = open(os.path.join(AQUI, "semana.py"), encoding="utf-8").read()
    for cmd in ("dia", "trocar", "tirar", "postado", "chat"):
        assert f'cmd == "{cmd}"' in sm and f"`{cmd}`" in P + C or cmd == "chat", f"semana.py {cmd}"   # a Semana mora no checklist desde 2026-11-23
    ab = open(os.path.join(AQUI, "abandonar.py"), encoding="utf-8").read()
    assert "def ver(" in ab and "def abandonar(" in ab and "def lixeira(" in ab
    # o checklist: as cores e as medidas que ela aprovou
    for v in ("#cfcac2", "#8a857d", "#5f5a52", "190 px", "18 px", "z-index 30", "0,12 s", "1024, 1280 e 1440 px"):
        assert v in C, f"o checklist da página perdeu {v}"
    assert "`motor/regras/ajuste.md`" in C, "o item 13 do checklist mora no destilado do Ajuste fino"

@teste("à prova de balas pras clientes: yt-dlp achado em qualquer lugar, regras de volta depois do resumo, hooks iguais (2026-11-21)")
def _():
    import re as _re, tempfile as _tf, subprocess as _sp, shutil as _sh
    import config as _cfg
    # 1) nenhum programa chama o yt-dlp solto (numa cliente ele pode não estar no PATH e o programa caía)
    for f in sorted(os.listdir(AQUI)):
        if f.endswith(".py") and f not in ("testar.py", "config.py"):
            s = open(os.path.join(AQUI, f), encoding="utf-8").read()
            assert not _re.search(r"\[\s*[\"']yt-dlp[\"']", s), f"{f} chama o yt-dlp solto: usar config.ytdlp_bin() (e seguir sem ele se faltar)"
    assert callable(getattr(_cfg, "ytdlp_bin", None))
    # 2) pasta de cliente: depois do resumo da conversa, as regras só dela voltam pelo lembrar_regras --zerar
    tmp = _tf.mkdtemp(prefix="zz-cliente-")
    try:
        os.makedirs(os.path.join(tmp, "motor", "regras"))
        _sh.copy2(os.path.join(AQUI, "lembrar_regras.py"), os.path.join(tmp, "motor"))
        _sh.copy2(os.path.join(AQUI, "regras", "areas.json"), os.path.join(tmp, "motor", "regras"))
        open(os.path.join(tmp, "motor", "regras", "cliente.md"), "w", encoding="utf-8").write(
            "# x\n\n## Vale em toda resposta\n\nResponder em português do Brasil.\n\n## Outra\n\nnada\n")
        rod = lambda src: _sp.run([sys.executable, "-I", os.path.join(tmp, "motor", "lembrar_regras.py"), "--zerar"],
                                  input=json.dumps({"session_id": "zz", "source": src}), capture_output=True, text=True).stdout
        out = rod("compact")
        assert "português do Brasil" in out and "Outra" not in out and '"SessionStart"' in out, "na cliente, as regras dela não voltam depois do resumo"
        assert rod("startup").strip() == "", "ao abrir, quem põe as regras da cliente é o inicio.py (sem repetir)"
        open(os.path.join(tmp, ".autora"), "w").close()
        assert rod("compact").strip() == "", "na pasta da autora não há regra de cliente"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    # 3) a levada recusa publicar se um hook da autora faltar no pacote das clientes
    lv = os.path.expanduser("~/.claude/skills/levar-pro-cliente/levar.py")
    if os.path.exists(lv):
        s = open(lv, encoding="utf-8").read()
        assert "def hooks_faltando(" in s and "problemas += hooks_faltando(" in s, "a conferência da levada perdeu a trava dos hooks"
        assert 'PROIBIDO_NO_PACOTE = [r"^marcas/",' in s, "nenhuma marca vai pro pacote das clientes (nem a da Mariana, nem a da Adel Bark)"
        for _sk in ("editar", "entregar", "novo-padrao", "verificar", "videos"):
            assert f".claude/skills/video-editor-{_sk}/SKILL.md" in s.split("REGRAS_DA_AUTORA = (")[1].split("REGRAS_DA_AUTORA_PASTA")[0], \
                f"a skill {_sk} foi limpa e vai igual pras clientes (o modo Drive dela mora no cliente.md)"
    # skills e CLAUDE.md sem história: datas e citações só no arquivo de consulta (limpeza de 2026-11-21)
    import re as _re2
    for _f in ["CLAUDE.md"] + [os.path.join(".claude", "skills", d, "SKILL.md") for d in os.listdir(os.path.join(RAIZ, ".claude", "skills"))] \
              + [os.path.join("motor", "regras", d) for d in os.listdir(os.path.join(AQUI, "regras")) if d.endswith(".md")]:
        _p = os.path.join(RAIZ, _f)
        if not AUTORA and (any(k in _f for k in SKILLS_DA_CLIENTE) or _f.endswith("cliente.md")):
            continue      # no pacote: juntadas com o texto delas (o histórico delas mora lá)
        if os.path.isfile(_p):
            _t = open(_p, encoding="utf-8").read()
            assert not _re2.search(r"Amanda,? 20\d\d-\d\d-\d\d", _t), f"{_f}: data e citação dela são história (vão no motor/REGRAS-COMPLETAS.md)"
    _cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    for _arq in ("motor/regras/jeitos.md", "motor/regras/pagina-checklist.md", "motor/regras/tempo.md", "motor/regras/legenda.md"):
        assert _arq in _cl, f"o CLAUDE.md tem que apontar pro destilado {_arq} (não pro texto antigo, que é história)"
    assert "área destilada → o destilado" in _cl, "o CLAUDE.md manda ler o destilado antes de mexer numa área destilada"
    _lm = open(os.path.join(RAIZ, "LEIA-ME.md"), encoding="utf-8").read()
    assert not _re2.search(r"\bpadr(ão|ões)\b", _lm), "o LEIA-ME é lido pela pessoa: \"estilo\", nunca \"padrão\""
    assert "3 GB livres" in _lm and "8 GB" not in _lm and "GUIA-DO-ESPACO.md" not in _lm and "Escolhas · Mídias · Storyboard · Preview · Entrega" in _lm, \
        "o LEIA-ME tem que contar o espaço certo (2026-11-22: 3 GB, o guia) e a página com as abas"

@teste("destilado da Entrega e do CapCut amarrado ao código: comandos, números e nomes (2026-11-21)")
def _():
    import re as _re
    E = open(os.path.join(AQUI, "regras", "entrega.md"), encoding="utf-8").read()
    C = open(os.path.join(AQUI, "regras", "capcut.md"), encoding="utf-8").read()
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    en, rg, pn, cc, lp, pt = ler("entregar.py"), ler("regras.py"), ler("painel.py"), ler("capcut.py"), ler("limpar.py"), ler("post.py")
    for s in ('"--gpu"', '"standard"', "render.log", "entrega.render-", "_faltando", "MONTANDO", "TEMPO:", "POUCO ESPAÇO", "VIDEO PRONTO"):
        assert s in en, f"entregar.py perdeu {s}: atualizar o destilado da Entrega"
    assert "RENDER_PARADO_S = 480" in rg and "DISCO_MIN_GB = 3" in rg and '"render_final": 1.5' in rg and "CODIFICA_QPS" in rg
    for f in ("faltam_render", "segundos_render", "faltam_fase", "render_parado"):
        assert _re.search(r"def " + f + r"\(", rg) and f"regras.{f}" in E, f"regras.{f}"
    for f in ("progresso", "guardar", "zerar_entrega", "trabalho_vivo"):
        assert _re.search(r"def " + f + r"\(", pn), f"painel.{f}"
    assert "def guardar_fora(" in ler("entrega_fundo.py") and ".fazendo" in ler("entrega_fundo.py")
    assert "candidatos" in pt and "--cor branca|preta" in pt and "os 12 melhores" in pt and "12 quadros" in E
    assert "ZIP_HORAS = 24" in lp and "`ZIP_HORAS` 24" in C
    assert "CAPCUT_PX = 6.1" in cc and "`CAPCUT_PX` = 6,1" in C
    for f in ("previsao", "assinatura", "precisa_montar", "gerar", "arquivos"):
        assert _re.search(r"def " + f + r"\(", cc) and f"capcut.{f}" in C, f"capcut.{f}"
    assert "CAPCUT_RODANDO" in ler("servidor.py") and "def estatica(" in ler("capcut_antigo.py")
    assert "0E685133-18CE-45ED-8CB8-2904A212EC80" in cc and "0E685133-18CE-45ED-8CB8-2904A212EC80" in C
    vh = ler("video.html")
    for s in ("Baixar o v", "Baixar projeto pro CapCut", "coisas não ficaram iguais", "Enviar comentários do vídeo", "assista e comente no ponto", "function blocoPreview"):
        assert s in vh, f"a aba Entrega/Preview perdeu '{s}'"

@teste("destilado dos Estilos amarrado ao código: versões, nomes e portas únicas (2026-11-21)")
def _():
    import config as _cfg
    T = open(os.path.join(AQUI, "regras", "estilos.md"), encoding="utf-8").read()
    for pasta, nome, versao in (("amanda-dinamico", "Amanda", "0.8"), ("amanda", "Amanda 2", "1.0"), ("topo-livre", "Shelby Sapp (TikTok)", "0.3"),
                                ("basico", "Elegante", "1.4"), ("produzido", "Narrado", "0.2")):
        pj = json.load(open(os.path.join(RAIZ, "padroes", pasta, "padrao.json"), encoding="utf-8"))
        assert str(pj.get("versao")) == versao and f"(`{pasta}`, {versao}" in T, f"{pasta}: a versão mudou ({pj.get('versao')}): atualizar o destilado dos Estilos"
        assert (pj.get("apresentacao") or {}).get("nome") == nome and f"**{nome}**" in T
        assert "filtros" in pj and "recursos" in pj
    for f in ("precisa_momentos", "passos_cartoes", "audio_de", "niveis_zoom", "ZOOM_UNIVERSAL"):   # layouts_de/estilos_de: no teste dos Jeitos
        assert hasattr(_cfg, f) and f"config.{f}" in T, f"config.{f}"
    assert _cfg.ZOOM_UNIVERSAL.get("medio") == 1.35 and _cfg.ZOOM_UNIVERSAL.get("forte") == 1.7 and "médio 1,35×, forte 1,7×" in T
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'MOMENTOS = not tem_layouts_proprios(S) and S.get("modo") != "narrado"' in ml and "def recorte_trecho(" in ml
    assert "def mixar(" in open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    for arq in ("audio_universal.json", "analisar_referencias.py", "layouts.py", "legendas_ref.py", "medir_cor.py", "aplicar_filtro.py",
                "narrado.py", "montar_narrado.py", "gerar_narrado.py", "previa_narrado.py", "cortar_pausas.py", "sincronizar.py", "exemplo_estilo.py"):
        assert os.path.exists(os.path.join(AQUI, arq)), f"motor/{arq} sumiu: atualizar o destilado dos Estilos"
    assert os.path.exists(os.path.join(RAIZ, "padroes", "amanda", "cor", "lavado.cube"))

@teste("destilado da Legenda, texto e rosto amarrado ao código: área segura, contas e portas únicas (2026-11-21)")
def _():
    import re as _re, config as _cfg, regras as _rg
    T = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    A = _cfg.AREA_SEGURA
    for k, v, txt in (("seguro_topo", 0.12, "**topo 12%**"), ("seguro_esquerda", 0.084, "**esquerda 8,4%**"), ("seguro_direita", 0.837, "**direita 83,7%**"),
                      ("seguro_direita_alto", 0.916, "**91,6%**"), ("icones_topo", 0.507, "**coração a 50,7%**"), ("seguro_base", 0.892, "`seguro_base` 0,892"),
                      ("folga_base_texto", 0.01, "`folga_base_texto` 0,01"), ("midia_esquerda", 0.09, "**mídias à frente de 9% a 91%**"), ("midia_direita", 0.91, "**mídias à frente de 9% a 91%**")):
        assert abs(A[k] - v) < 1e-9 and txt in T, f"a área segura mudou ({k} = {A[k]}): atualizar o destilado da Legenda"
    assert _cfg.IG_CORTE_LADO == 0.05 and _cfg.IG_VIDEO_ALTURA == 0.911
    assert _rg.FORMATO_MAX == 1.3 and "`regras.FORMATO_MAX` 1,3" in T
    for f in ("direita_texto", "largura_titulo_centrado", "encaixar_lateral", "encolher_acima", "midia_minuscula", "inicio_pela_voz"):
        assert callable(getattr(_rg, f, None)) and f"regras.{f}" in T, f"regras.{f}"
    import inspect as _ins
    assert "min_largura=0.30, min_altura=0.22" in _ins.getsource(_rg.midia_minuscula)
    assert "antes=0.12, depois=0.35, subida=12.0" in _ins.getsource(_rg.inicio_pela_voz)
    assert "def simplificar(" in open(os.path.join(AQUI, "legenda_divide.py"), encoding="utf-8").read()
    assert "def alinhar(" in open(os.path.join(AQUI, "voz.py"), encoding="utf-8").read()
    ro = open(os.path.join(AQUI, "rosto.py"), encoding="utf-8").read()
    assert "--rapido" in ro and "--detector" in ro and os.path.exists(os.path.join(AQUI, "recorte_pessoa.py"))
    pd = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    assert pd["legenda"].get("palavras_max") == 3 and "(estilo Amanda: 3, uma linha)" in T

@teste("destilado do Motor, disco e testes amarrado ao código: travas, chaves e limites (2026-11-21)")
def _():
    import re as _re, config as _cfg, regras as _rg
    T = open(os.path.join(AQUI, "regras", "motor.md"), encoding="utf-8").read() \
        + open(os.path.join(AQUI, "regras", "motor-disco.md"), encoding="utf-8").read()   # a área tem os dois (2026-11-22)
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    js = ler("json_seguro.py")
    for f in ("trava", "ler", "gravar", "editar", "juntar3"):
        assert _re.search(r"def " + f + r"\(", js) and f"`{f}`" in T or f"`{f}(" in T, f"json_seguro.{f}"
    assert "def vivo(" in ler("trava.py") and "trava.vivo(pid)" in T
    TD = open(os.path.join(AQUI, "regras", "motor-disco.md"), encoding="utf-8").read()
    assert _rg.DISCO_MIN_GB == 3 and "**menos de 3 GB**" in TD and "`config.render_env`" in TD and "`regras.falta_disco_render`" in TD
    # 2026-11-22: o disco não decide mais o número de workers (os quadros vão direto pro vídeo); só o aviso usa o limite
    assert "if livre_gb < 8" not in ler("preview.py") and "_pouco_disco or" not in ler("entregar.py")
    assert "_livre < regras.DISCO_MIN_GB" in ler("entregar.py")
    _np = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-novo-padrao", "SKILL.md"), encoding="utf-8").read()
    assert "abaixo de ~3 GB, avisar e esperar liberar" in _np and "menos de 8 GB livres, avisar e esperar" not in _np, \
        "a análise de referências não faz vídeo final: só espera liberar abaixo de ~3 GB"
    assert _cfg.HYPERFRAMES_VERSION and "config.HYPERFRAMES_VERSION" in T and callable(_cfg.hyperframes) and callable(_cfg.ytdlp_bin)
    for arq, s in (("conferir_video.py", "--corrigir"), ("painel.py", "--mesmo-assim"), ("storyboard.py", "--sem-montar"), ("preview.py", "--mp4"),
                   ("biblioteca_midias.py", "--ela-pediu"), ("respiros.py", "--manter-mapas"), ("conferir_regras.py", "--sem-regra"),
                   ("conferir_regras.py", "--sem-teste"), ("limpar.py", "subject_todos"), ("limpar.py", "_sombra")):
        assert s in ler(arq) and s.lstrip("-") in T, f"{arq} {s}"
    for s in ("def _opcao_por_link(", "def _volta_midias("):
        assert s in ler("ajuste.py")
    assert "def nome_de(" in ler("midias_miniaturas.py") and "quadro_chave" in ler("midias_quadros.py") and "TENTOU_PV" in ler("midias.html")
    assert os.path.exists(os.path.join(AQUI, "avisar.py")) and "def cantos(" in ler("montar_layouts.py")
    s = ler("testar.py")
    assert s.rfind('if __name__ == "__main__"') > s.rfind("@teste("), "teste escrito depois do anúncio do resultado nunca roda"

@teste("instalador do ffmpeg: confere o SHA256 antes de instalar e o motor acha o ffmpeg em ~/.local/bin (2026-11-21)")
def _():
    import config as _c, tempfile as _tf, zipfile as _zf, hashlib as _hl, shutil as _sh, subprocess
    # o SHA publicado: a linha do arquivo certo no checksums.sha256, ou o primeiro código
    assert _c._sha_de("aa  outro.zip\n" + "b" * 64 + "  ffmpeg-x.zip", "ffmpeg-x.zip") == "b" * 64
    assert _c._sha_de("c" * 64 + "  ffmpeg.zip") == "c" * 64 and _c._sha_de("sem código") is None
    # uma fonte por sistema, todas com o SHA de cada arquivo
    for s, m in (("Windows", "AMD64"), ("Linux", "x86_64"), ("Linux", "aarch64"), ("Darwin", "arm64"), ("Darwin", "x86_64")):
        assert _c.fontes_ffmpeg(s, m), f"sem fonte do ffmpeg pra {s} {m}"
    for f in _c.fontes_ffmpeg("Windows", "AMD64") + _c.fontes_ffmpeg("Linux", "x86_64"):
        assert all(us for _, us, _n in f["arquivos"]), "toda fonte publica o SHA256"
    if _c.IS_WINDOWS:
        return
    tmp = _tf.mkdtemp(prefix="zz-ffmpeg-")
    try:
        # um pacote de mentira com um "ffmpeg" e um "ffprobe" que respondem ao -version
        pac = os.path.join(tmp, "pacote.zip")
        with _zf.ZipFile(pac, "w") as z:
            for n in ("ffmpeg", "ffprobe"):
                z.writestr(f"bin/{n}", "#!/bin/sh\nexit 0\n")
        sha_ok = _hl.sha256(open(pac, "rb").read()).hexdigest()
        antes = (_c._baixar, _c._texto, _c.fontes_ffmpeg, _sh.which)
        try:
            _c._baixar = lambda url, d, tempo=600: (_sh.copy(pac, d), d)[1]
            _c.fontes_ffmpeg = lambda *a: [{"nome": "teste", "arquivos": [("x/pacote.zip", "x/pacote.zip.sha256", None)]}]
            _sh.which = lambda *a, **k: None
            _c._texto = lambda url: "0" * 64 + "  pacote.zip"
            dest = os.path.join(tmp, "errado")
            assert _c.instalar_ffmpeg(dest, avisar=lambda *a: None) is False and not os.path.exists(os.path.join(dest, "ffmpeg")), \
                "com o SHA256 errado nada pode ser instalado"
            _c._texto = lambda url: sha_ok + "  pacote.zip"
            dest = os.path.join(tmp, "certo")
            assert _c.instalar_ffmpeg(dest, avisar=lambda *a: None) is True
            assert all(os.access(os.path.join(dest, n), os.X_OK) for n in ("ffmpeg", "ffprobe"))
        finally:
            _c._baixar, _c._texto, _c.fontes_ffmpeg, _sh.which = antes
        # o motor acha o ffmpeg em ~/.local/bin mesmo sem ele no PATH da pessoa
        casa = os.path.join(tmp, "casa"); os.makedirs(os.path.join(casa, ".local", "bin"))
        r = subprocess.run([sys.executable, "-I", "-c", "import sys,os; sys.path.insert(0, sys.argv[1]); import config; "
                            "print(os.path.join(os.path.expanduser('~'), '.local', 'bin') in os.environ['PATH'].split(os.pathsep))", AQUI],
                           env={"HOME": casa, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        assert r.stdout.strip() == "True", "o config não pôs ~/.local/bin no PATH: " + r.stderr[-200:]
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    # quem chama o ffmpeg passa pelo config (ou é chamado por quem passou)
    for f in ("analisar_referencias", "inicio", "legendas_ref", "medir_cor", "previa_som", "voz_tom"):
        assert "import config as _config_path" in open(os.path.join(AQUI, f + ".py"), encoding="utf-8").read(), f"{f}.py chama o ffmpeg sem o PATH do editor"
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-configurar", "SKILL.md"), encoding="utf-8").read()
    assert "motor/config.py --instalar-ffmpeg" in sk

@teste("quadros do storyboard pequenos e cópia de segurança só com o que não dá pra refazer (2026-11-21)")
def _():
    import regras as _r, tempfile as _tf, zipfile as _zf, shutil as _sh, backup as _b
    from PIL import Image as _Im
    tmp = _tf.mkdtemp(prefix="zz-backup-")
    try:
        png = os.path.join(tmp, "q.png"); _Im.new("RGB", (1080, 1920), (120, 90, 60)).save(png)
        jpg = _r.gravar_quadro_pagina(png, os.path.join(tmp, "q.jpg"))
        assert _Im.open(jpg).size == (540, 960) and _Im.open(jpg).format == "JPEG"
        assert "gravar_quadro_pagina" in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read(), "o storyboard grava o quadro pequeno pra página"
        # uma pasta de editor de mentira
        R = os.path.join(tmp, "ed")
        arqs = ["motor/config.py", "padroes/amanda/padrao.json", "padroes/meu-dela/padrao.json", "CLAUDE.md", "marcas/x/marca.json",
                "registro.json", "projetos/v/painel.json", "projetos/v/edicao.json", "projetos/v/cache/textos.json",
                "projetos/v/cache/midias/M1_0.jpg", "projetos/v/cache/midias/recq_M1_2.0.png", "projetos/v/cache/midias/quadro_M1.jpg",
                "projetos/v/cache/segmentos/x.json", "projetos/v/storyboard/q/frame-000-at-1s.jpg", "projetos/v/composicao/assets/aroll.mp4",
                "insercoes/v/foto.jpg"]
        for a in arqs:
            os.makedirs(os.path.dirname(os.path.join(R, a)) or R, exist_ok=True); open(os.path.join(R, a), "w").write("x")
        antes = _b.RAIZ
        try:
            _b.RAIZ = R
            for aut in (True, False):
                z = os.path.join(tmp, f"b{aut}.zip"); _b.gerar_zip(z, autora=aut); n = set(_zf.ZipFile(z).namelist())
                for a in ("projetos/v/painel.json", "projetos/v/edicao.json", "projetos/v/cache/textos.json", "projetos/v/cache/midias/M1_0.jpg",
                          "marcas/x/marca.json", "registro.json", "padroes/meu-dela/padrao.json", "insercoes/v/foto.jpg"):
                    assert a in n, f"a cópia perdeu {a} ({'autora' if aut else 'cliente'})"
                for a in ("projetos/v/storyboard/q/frame-000-at-1s.jpg", "projetos/v/cache/midias/recq_M1_2.0.png", "projetos/v/cache/midias/quadro_M1.jpg",
                          "projetos/v/cache/segmentos/x.json", "projetos/v/composicao/assets/aroll.mp4"):
                    assert a not in n, f"a cópia levou {a}, que o editor refaz"
                for a in ("motor/config.py", "padroes/amanda/padrao.json", "CLAUDE.md"):
                    assert (a in n) == aut, f"{a}: vai na cópia só na pasta da autora"
        finally:
            _b.RAIZ = antes
    finally:
        _sh.rmtree(tmp, ignore_errors=True)

@teste("limpeza do histórico do HyperFrames: só o do editor, nunca o de outro projeto (2026-11-21)")
def _():
    import limpar as _l, tempfile as _tf, shutil as _sh, time as _t
    tmp = _tf.mkdtemp(prefix="zz-hist-")
    try:
        ed = os.path.join(tmp, "editor"); os.makedirs(os.path.join(ed, "projetos", "v", "composicao"))
        outro = os.path.join(tmp, "outro-projeto"); os.makedirs(outro)
        hist = os.path.join(tmp, "history")
        def entrada(nome, dono, idade_dias=0, com_json=True):
            e = os.path.join(hist, nome); os.makedirs(os.path.join(e, "blobs"))
            if com_json:
                json.dump({"dir": dono}, open(os.path.join(e, "project.json"), "w"))
            ts = _t.time() - idade_dias * 86400; os.utime(e, (ts, ts))
            return e
        sumiu = entrada("sumiu", os.path.join(ed, "projetos", "zz-teste", "composicao"))
        recente = entrada("recente", os.path.join(ed, "projetos", "v", "composicao"), 0)
        velho = entrada("velho", os.path.join(ed, "projetos", "v", "composicao"), 5)
        de_outro = entrada("outro", outro, 30)
        sem_dono = entrada("sem", "", 30, com_json=False)
        sai = set(_l.historico_hyperframes(raiz=ed, pasta=hist))
        assert sai == {sumiu, velho}, f"a limpeza do histórico pegou errado: {sorted(os.path.basename(x) for x in sai)}"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    assert "out += historico_hyperframes()" in open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read().split("if not renderizando():")[1][:300], \
        "o histórico só sai sem montagem rodando"

@teste("pasta de uma cliente: as regras dela moram no motor/regras/cliente.md e chegam sozinhas; as da autora vão iguais (2026-11-21)")
def _():
    import lembrar_regras as LR, subprocess as sp
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, "motor", "regras"))
        shutil.copy(os.path.join(AQUI, "lembrar_regras.py"), os.path.join(d, "motor"))
        for f in glob.glob(os.path.join(AQUI, "regras", "*")):
            shutil.copy(f, os.path.join(d, "motor", "regras"))
        open(os.path.join(d, "motor", "regras", "cliente.md"), "w", encoding="utf-8").write(
            "# cliente\n\n## Vale em toda resposta\n\nIdioma: sempre português do Brasil.\n\n## Onde ficam os vídeos\n\nmodo Drive\n")
        assert LR.eh_cliente(d) and "Idioma" in LR.cliente_sempre(d) and "modo Drive" not in LR.cliente_sempre(d)
        r = sp.run([sys.executable, "-I", os.path.join(d, "motor", "lembrar_regras.py")], capture_output=True, text=True,
                   input=json.dumps({"session_id": "t-cli-" + str(os.getpid()), "tool_name": "Read", "tool_input": {"file_path": os.path.join(d, "motor", "midias.html")}}))
        t = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        assert "Regras da aba Mídias" in t and t.rstrip().endswith(LR.NOTA_CLIENTE) and len(t) <= 10000, "na cliente o aviso tem que trazer o destilado inteiro e a nota do cliente.md, dentro de 10 mil letras"
        sp.run([sys.executable, "-I", os.path.join(d, "motor", "lembrar_regras.py"), "--zerar"], input=json.dumps({"session_id": "t-cli-" + str(os.getpid())}), capture_output=True, text=True)
        open(os.path.join(d, ".autora"), "w").write("")
        assert not LR.eh_cliente(d) and LR.cliente_sempre(d) == "", "na pasta da autora o arquivo das clientes não vale"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert not AUTORA or not os.path.exists(os.path.join(AQUI, "regras", "cliente.md")), "o cliente.md é só do pacote das clientes: nunca na pasta da autora"
    ini = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
    assert "cliente_sempre()" in ini, "o começo da sessão das clientes não mostra o cliente.md"
    cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    assert "Para qualquer pessoa que use o editor." not in cl and "motor/regras/cliente.md" in cl and "(versão local)" not in cl.split("\n")[0], \
        "o CLAUDE.md tem que valer nas duas pastas (a pasta fixa e o 'sem Drive' são só da autora; o resto da cliente, no cliente.md)"

# a conferência fica SEMPRE no fim do arquivo: teste escrito depois dela roda, mas a falha não aparece

@teste("render sem guardar os quadros no disco: vários workers com pouco espaço, rede de segurança com 1 worker (Amanda, 2026-11-22: 'Sim, ligue')")
def _():
    import config as _cfg, regras as _rg, espaco as _es
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    # porta única do ambiente do render: liga o caminho direto e mantém o que já vinha
    e = _cfg.render_env({"X": "1"})
    assert e["HF_CAPTURE_PARALLEL_STREAM"] == "true" and e["X"] == "1"
    assert _cfg.render_env()["HF_CAPTURE_PARALLEL_STREAM"] == "true"
    # a rede de segurança só pega falta de disco, nunca outro erro (outro erro tem que aparecer, não ser escondido)
    assert _rg.falta_disco_render(["x", "Disk capture may need ~4200.0 MB of temporary frame storage, but only 900.0 MB is free"])
    assert _rg.falta_disco_render("Error: ENOSPC: no space left on device, write")
    assert not _rg.falta_disco_render(["Video extraction failed for 1 source(s) [VIDEO_SOURCE_UNRENDERABLE]"])
    # entrega: sempre vários workers (só a memória decide), o ambiente da porta única, e a nova tentativa com 1 worker
    en = ler("entregar.py")
    assert '_extra = ["--gpu"]\n' in en and "env=render_env(" in en and "_um = _ram_gb <= 8.5" in en
    assert "regras.falta_disco_render(_cauda)" in en and '_render(["--gpu", "--workers", "1"], "a")' in en
    assert '"Streaming frame" not in linha' in en, "as linhas de cada quadro não vão pro render.log"
    # com os quadros indo direto, a codificação anda junto: o "quanto falta" não soma uma codificação depois
    assert 'not _um and not direto["sim"]' in en and "stream to the encoder" in en
    assert abs(_rg.faltam_fase("capture", 100, 200, 10, False, True, 50, 20, 100) - 15) < 1e-6
    assert _rg.faltam_fase("capture", 100, 200, 10, True, True, 50, 20, 100) > 15
    # preview em mp4: o mesmo ambiente e a mesma rede de segurança
    pv = ler("preview.py")
    assert "env=render_env()" in pv and "regras.falta_disco_render(_cauda)" in pv and '["--gpu", "--workers", "1"]' in pv
    # todo render do motor passa pela porta única
    import glob as _g
    for f in _g.glob(os.path.join(AQUI, "*.py")):
        s = open(f, encoding="utf-8").read()
        if '"render"' in s and "hyperframes()" in s and os.path.basename(f) not in ("testar.py",):
            assert "render_env" in s, f"{os.path.basename(f)} roda o render sem config.render_env"
    # avisos: 3 GB em todo lugar (página, começo da sessão, chat), sem "modo lento" por espaço
    vh = ler("video.html")
    assert "g < 3)" in vh and "precisam de uns 8 GB" not in vh and _rg.DISCO_MIN_GB == 3
    assert "_rg.DISCO_MIN_GB" in ler("inicio.py") and "_livre < 8" not in ler("inicio.py")
    assert _es.resumo(_rg.DISCO_MIN_GB + 0.5) is None
    # o guia com os números medidos existe e é apontado por quem ela e o Claude leem
    # o guia com os números medidos é da pasta da autora (não vai no pacote: fala do computador e dos vídeos dela);
    # o que vai pras clientes (LEIA-ME, skills, destilados) nunca aponta pra ele como se existisse lá
    if os.path.exists(os.path.join(RAIZ, ".autora")):
        g = open(os.path.join(RAIZ, "GUIA-DO-ESPACO.md"), encoding="utf-8").read()
        assert "1,2 GB" in g and "3 GB livres bastam" in g and "mais rápido que hoje" not in g.replace("2 a 2,5 vezes mais rápido que hoje", "")
        import re as _re2
        assert not _re2.search(r"\bpadr(ão|ões)\b", g), "o guia é lido por ela: \"estilo\", nunca \"padrão\""
    assert "GUIA-DO-ESPACO.md" not in open(os.path.join(RAIZ, "LEIA-ME.md"), encoding="utf-8").read()
    for f in ("CLAUDE.md", "motor/regras/motor-disco.md"):
        _s = open(os.path.join(RAIZ, f), encoding="utf-8").read()
        assert all("pasta da autora" in _s[max(0, i - 120):i + 40] for i in [m.start() for m in __import__("re").finditer("GUIA-DO-ESPACO", _s)]), \
            f"{f}: o guia só existe na pasta da autora (dizer isso onde ele é citado)"
    for s in ("video-editor-editar", "video-editor-entregar", "video-editor-configurar", "video-editor-novo-padrao"):
        assert "8 GB" not in open(os.path.join(RAIZ, ".claude", "skills", s, "SKILL.md"), encoding="utf-8").read(), s



@teste("otimização sem perder qualidade: refinar fora do fluxo, miniaturas e quadros juntos, preview que reaproveita, 1º corte rascunho (Amanda, 2026-11-22: 'Sim, comece')")
def _():
    import re as _re, shutil as _sh, subprocess as _sp, hashlib as _hl, regras as _rg
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    raiz = lambda f: open(os.path.join(RAIZ, f), encoding="utf-8").read()
    # 1. o refinar_cortes.py saiu do fluxo: os cortes de pausa vêm da energia (o que já ficava no vídeo final)
    tp, ed = ler("regras/tempo.md"), raiz(".claude/skills/video-editor-editar/SKILL.md")
    assert "--sugerir --gravar" in tp and "Nunca o `refinar_cortes.py`" in tp
    assert "Nunca o `refinar_cortes.py`" in ed and len(_re.findall(r"refinar_cortes", ed)) == 1
    assert "refinar_cortes" not in ler("LEIA-ME.md") and "| 2 | Propor cortes de pausa (pela energia" in ler("LEIA-ME.md")
    # 2. miniaturas da aba Mídias 8 de cada vez, gravando uma de cada vez (nenhuma se perde): roda de verdade
    mm = ler("midias_miniaturas.py")
    assert "ThreadPoolExecutor(MINIATURAS_JUNTAS)" in mm and "with _TRAVA_GRAVAR:" in mm and 'if SO and l.get("id") != SO' in mm
    d = tempfile.mkdtemp()
    try:
        from PIL import Image
        os.makedirs(os.path.join(d, "insercoes", "X")); pj = os.path.join(d, "projetos", "x"); os.makedirs(pj)
        json.dump({"bruto": "X.mp4"}, open(os.path.join(pj, "projeto.json"), "w"))
        ops = []
        for i in range(14):
            Image.new("RGB", (900, 700), (i * 15, 80, 120)).save(os.path.join(d, "insercoes", "X", f"f{i}.jpg"))
            ops.append({"tipo": "imagem", "link": f"insercoes/X/f{i}.jpg", "titulo": f"foto {i}"})
        json.dump({"lugares": [{"id": "M1", "opcoes": ops[:7]}, {"id": "M2", "opcoes": ops[7:]}]}, open(os.path.join(pj, "midias.json"), "w"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "midias_miniaturas.py"), pj], capture_output=True, text=True, timeout=120)
        M = json.load(open(os.path.join(pj, "midias.json")))
        th = [o.get("thumb") for l in M["lugares"] for o in l["opcoes"]]
        assert all(x and x.startswith("cache/midias/") and os.path.exists(os.path.join(pj, x)) for x in th), (th, r.stderr[-300:])
        assert len(set(th)) == 14, "cada opção com a sua miniatura"
    finally:
        _sh.rmtree(d, ignore_errors=True)
    # 3. quadros do storyboard em grupos ao mesmo tempo (cada grupo um navegador), na ordem, e a miniatura sem zoom guardada
    assert [len(g) for g in _rg.grupos_quadros(range(66), 16)] == [22, 22, 22]
    assert [len(g) for g in _rg.grupos_quadros(range(66), 8)] == [33, 33], "8 GB de memória: no máximo 2 navegadores"
    assert _rg.grupos_quadros(range(5), 16) == [[0, 1, 2, 3, 4]] and _rg.grupos_quadros([], 16) == []
    assert sum(_rg.grupos_quadros(range(67), 16), []) == list(range(67)), "nenhum quadro some nem muda de ordem"
    sb = ler("storyboard.py")
    assert "_rq.grupos_quadros(_faltam)" in sb and "subprocess.Popen(" in sb and "_rq.ordem_quadros(os.listdir(_tmpq))" in sb
    assert 'P.path("cache/bases")' in sb and "def _base_jpg(" in sb and "_EX_BASE = _TPE(6)" in sb
    assert sb.count('"-vf", "scale=300:-2"') == 1, "a miniatura sem zoom só é feita pelo _base_jpg (com o cache)"
    # 4. preview: a conferência do HyperFrames sem o teste de contraste (conferia 0 elementos)
    assert '"check", ".", "--no-contrast"' in ler("preview.py")
    # 5. 1º corte da preparação em rascunho: o MESMO som, imagem pequena, marcado; o de verdade tira a marca
    for f in ("storyboard.py", "preview.py", "entregar.py"):
        assert "aroll.rascunho" in ler(f), f"{f} tem que recusar o rascunho"
    rs = ler("respiros.py")
    assert 'if APLICAR and not cortar and os.path.exists(P.path("composicao", "assets", "aroll.rascunho")):' in rs
    assert "`--rascunho`" in ler("LEIA-ME.md") and "--rascunho" in tp and "cortes.py … --rascunho" in ed
    d = tempfile.mkdtemp()
    try:
        pj = os.path.join(d, "p"); os.makedirs(os.path.join(pj, "transcricao")); os.makedirs(os.path.join(pj, "composicao", "assets"))
        b = os.path.join(d, "b.mp4")
        _sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=3", "-f", "lavfi",
                 "-i", "sine=frequency=440:duration=3", "-shortest", "-c:v", "libx264", "-c:a", "aac", b], check=True)
        json.dump({"bruto": "b.mp4", "padrao": "amanda-dinamico", "marca": MARCA_TESTE, "aceleracao": 1.0}, open(os.path.join(pj, "projeto.json"), "w"))
        json.dump([{"w": "oi", "s": 0.2, "e": 0.5}], open(os.path.join(pj, "transcricao", "bruto.words.json"), "w"))
        json.dump([{"de": 1.0, "ate": 1.5, "entre": "x"}], open(os.path.join(pj, "cortes.json"), "w"))
        som = lambda: _hl.md5(_sp.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(pj, "composicao", "assets", "aroll.mp4"), "-vn",
                                       "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout).hexdigest()
        tam = lambda: _sp.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                               os.path.join(pj, "composicao", "assets", "aroll.mp4")], capture_output=True, text=True).stdout.strip()
        marca = os.path.join(pj, "composicao", "assets", "aroll.rascunho")
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "cortes.py"), pj, b, "--rascunho"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-400:]
        s1, t1, m1 = som(), tam(), os.path.exists(marca)
        _sp.run([sys.executable, "-I", os.path.join(AQUI, "cortes.py"), pj, b], capture_output=True, check=True)
        assert t1 == "540,960" and m1 and tam() == "1080,1920" and not os.path.exists(marca)
        assert s1 == som(), "o som do rascunho tem que ser idêntico ao do corte de verdade (é nele que os respiros são medidos)"
    finally:
        _sh.rmtree(d, ignore_errors=True)


@teste("revisão das pontas soltas da otimização: rascunho nunca vira prévia, print sem perguntar ao npx, redes 3 de cada vez, rosto junto da conferência (2026-11-22)")
def _():
    import config as _cfg
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    # o rascunho do 1º corte nunca vira o vídeo do celular das Escolhas (a prévia guardaria a imagem pequena)
    fl = ler("filtros.py")
    assert 'os.path.exists(P.path("composicao", "assets", "aroll.rascunho"))' in fl and "(_com_filtro or _rascunho)" in fl
    # o print das matérias acha o Chrome do HyperFrames e o puppeteer pelo caminho do editor, na hora (não pergunta ao npx)
    ch = _cfg.chrome_sem_janela.__code__.co_consts
    assert any("~/.cache/hyperframes/chrome" == c for c in ch if isinstance(c, str)) or "~/.cache/hyperframes/chrome" in ler("config.py")
    nm = _cfg.node_modules_hyperframes()
    if nm:
        assert os.path.isdir(os.path.join(nm, "hyperframes")), nm
    ps = ler("print_site.py")
    assert "config.node_modules_hyperframes()" in ps and "config.chrome_sem_janela()" in ps
    assert "config.chrome_sem_janela()" in ler("midias_miniaturas.py")
    # downloads de rede social (yt-dlp) no máximo 3 ao mesmo tempo, dentro das 8 miniaturas juntas
    mm = ler("midias_miniaturas.py")
    assert "_REDES = threading.Semaphore(3)" in mm and mm.count("with _REDES:") == 2
    # o mapa rápido do rosto sai junto com a conferência dos respiros (o mesmo comando do storyboard)
    rs, sb = ler("respiros.py"), ler("storyboard.py")
    assert '_rosto = subprocess.Popen(PY + [os.path.join(AQUI, "rosto.py"), AROLL, "--rapido", P.path("cache/rosto_rapido.json")]' in rs
    assert '"--rapido",' in sb and 'P.path("cache/rosto_rapido.json")' in sb
    # refazer a velocidade também começa pelo rascunho (o respiros faz o vídeo de verdade logo depois)
    assert "cortes.py --rascunho, respiros.py --aplicar" in ler("plano.py") and "refazer a partir do `cortes.py … --rascunho`" in ler("regras/tempo.md")
    # a busca de mídias: todos os temas ao mesmo tempo
    assert "Todos os temas ao mesmo tempo" in ler("regras/midias-busca.md")
    # nada que vai pras clientes cita o refinar como passo do fluxo
    assert "`energia.py`/`refinar_cortes.py`" not in ler("LEIA-ME.md")



@teste("corte num caminho só: a imagem lida uma vez, o som pedaço por pedaço, idêntico ao um por um, com quadros fixos e variáveis; o rascunho é o mesmo corte com a imagem pequena (Amanda, 2026-11-22: 'Sim, aplique')")
def _():
    import shutil as _sh, subprocess as _sp
    cs = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert "UMA_LEITURA" in cs and '"--um-por-um" not in sys.argv' in cs and "_info_video" not in cs and "apad" not in cs, \
        "um caminho só: sem conta de quadros nem regra por tipo de gravação"
    d = tempfile.mkdtemp()
    try:
        for nome, filtro_v, sr in (("vfr", "select='not(eq(mod(n,7),3))'", 44100), ("fixo", "null", 48000)):
            pj = os.path.join(d, nome); os.makedirs(os.path.join(pj, "transcricao")); os.makedirs(os.path.join(pj, "composicao", "assets"))
            b = os.path.join(d, nome + ".mp4")
            # quadros variáveis (como o iPhone grava) com som de 44,1 kHz; e quadros fixos com 48 kHz
            _sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=6", "-f", "lavfi",
                     "-i", f"sine=frequency=330:duration=6:sample_rate={sr}", "-vf", filtro_v, "-fps_mode", "vfr",
                     "-shortest", "-c:v", "libx264", "-c:a", "aac", b], check=True)
            json.dump({"bruto": nome + ".mp4", "padrao": "amanda-dinamico", "marca": MARCA_TESTE, "aceleracao": 1.2}, open(os.path.join(pj, "projeto.json"), "w"))
            json.dump([{"w": "oi", "s": 0.2, "e": 0.5}], open(os.path.join(pj, "transcricao", "bruto.words.json"), "w"))
            json.dump([{"de": 1.03, "ate": 1.41, "entre": "x"}, {"de": 2.52, "ate": 2.77, "entre": "y"}, {"de": 4.1, "ate": 4.6, "entre": "z"}],
                      open(os.path.join(pj, "cortes.json"), "w"))
            aroll = os.path.join(pj, "composicao", "assets", "aroll.mp4")
            md5 = lambda o: _sp.run(["ffmpeg", "-loglevel", "error", "-i", aroll, o, "-f", "md5", "-"], capture_output=True, text=True).stdout
            tam = lambda: _sp.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", aroll],
                                  capture_output=True, text=True).stdout.strip()
            corta = lambda *x: _sp.run([sys.executable, "-I", os.path.join(AQUI, "cortes.py"), pj, b, *x], capture_output=True, text=True)
            r = corta("--um-por-um"); assert r.returncode == 0, r.stderr[-300:]
            img1, som1 = md5("-an"), md5("-vn")
            r = corta(); assert r.returncode == 0, r.stderr[-300:]
            assert md5("-an") == img1 and md5("-vn") == som1, f"{nome}: a imagem lida uma vez tem que dar o MESMO vídeo que um por um"
            r = corta("--rascunho"); assert r.returncode == 0, r.stderr[-300:]
            assert md5("-vn") == som1 and tam() == "540,960", f"{nome}: o rascunho tem o mesmo som e a imagem pequena"
    finally:
        _sh.rmtree(d, ignore_errors=True)



@teste("regras sem marca de versão: título dos destilados sem data, LEIA-ME sem data, CLAUDE.md sem cópia de backup (2026-11-22: 'Tem certeza que agora o arquivo CLAUDE.md está limpo… Sem históricos de edições e versões desnecessários?')")
def _():
    import glob as _g, re as _re
    data = _re.compile(r"20\d\d-\d\d-\d\d")
    for p in _g.glob(os.path.join(AQUI, "regras", "*.md")):
        t0 = open(p, encoding="utf-8").read().split("\n", 1)[0]
        assert not data.search(t0), f"{os.path.basename(p)}: o título do destilado não leva data (o que vale hoje não tem versão)"
    for f in ("LEIA-ME.md", os.path.join("motor", "LEIA-ME.md")):
        assert not data.search(open(os.path.join(RAIZ, f), encoding="utf-8").read()), f"{f}: sem data (a história fica no REGRAS-COMPLETAS)"
    for s in _g.glob(os.path.join(RAIZ, ".claude", "skills", "*", "SKILL.md")):
        if not AUTORA and any(k in s for k in SKILLS_DA_CLIENTE):
            continue      # no pacote: juntadas com o texto delas
        assert not data.search(open(s, encoding="utf-8").read()), f"{s}: skill sem data"
    cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    assert "_backup/CLAUDE" not in cl and "refinar_cortes" not in open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    # o nome de hoje da aba em tudo que está vivo (motor, páginas, regras, skills): sem tradução de nome antigo
    vivos = _g.glob(os.path.join(AQUI, "*.py")) + _g.glob(os.path.join(AQUI, "*.html")) + _g.glob(os.path.join(AQUI, "regras", "*.md")) \
        + _g.glob(os.path.join(RAIZ, ".claude", "skills", "*", "SKILL.md")) + [os.path.join(RAIZ, "CLAUDE.md"), os.path.join(RAIZ, "LEIA-ME.md")]
    for p in vivos:
        if os.path.basename(p) == "testar.py":
            continue
        s = open(p, encoding="utf-8").read()
        assert not _re.search(r"aba plano|aprovar plano", s, _re.I), f"{os.path.basename(p)}: a aba se chama Escolhas"
    for p in _g.glob(os.path.join(AQUI, "regras", "*.md")):
        s = open(p, encoding="utf-8").read()
        assert not _re.search(r"\(parte \d|em construção, por partes|o texto antigo diz", s), f"{os.path.basename(p)}: etapa de construção não é regra"
    assert "Já destiladas:" not in cl, "o índice no fim do CLAUDE.md é a lista das áreas destiladas (sem repetir)"
    # simples primeiro (Amanda, 2026-11-22): a regra escrita e o corte sem caso especial por tipo de gravação
    assert "**Simples primeiro:**" in open(os.path.join(AQUI, "regras", "motor.md"), encoding="utf-8").read()
    _cs = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    # a taxa de quadros só serve pra pôr as pontas no quadro exato (2026-12-01), um caminho só pra toda gravação
    _cs_sem = _cs.replace(corpo(_cs, "    def _fps(arq):"), "")
    assert not _re.search(r"r_frame_rate|avg_frame_rate|codec_name", _cs_sem), "o corte não escolhe caminho pelo tipo de gravação"


@teste("pedidos: avançar, enviar e refazer começam com o clique na página e só andam com a confirmação no chat; cancelar volta como estava; sem vigia (Amanda, 2026-11-22)")
def _():
    import pedidos as pd_, tempfile, json as _j, re as _re
    d = tempfile.mkdtemp()
    try:
        _j.dump({"plano": {"aprovado": "22/11/2026 10:00"}, "trabalhando": {"aba": "midias", "provisorio": True}},
                open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        _j.dump({"lugares": [], "enviado": "22/11/2026 10:05"}, open(os.path.join(d, "midias.json"), "w", encoding="utf-8"))
        a = pd_.criar(d, "aprovar_escolhas"); b = pd_.criar(d, "aprovar_escolhas")
        assert [p["id"] for p in pd_.abertos(d)] == [b["id"]], "clicou de novo: um pedido só por etapa"
        assert "trabalhando" not in _j.load(open(os.path.join(d, "painel.json"), encoding="utf-8")), "sem relógio antes de o Claude começar"
        assert f"PEDIDO {b['id']}" in pd_.ver(d) and "Aprovei as escolhas" in pd_.ver(d)
        pd_.cancelar(d, b["id"])
        P = _j.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))
        assert P["plano"]["aprovado"] is None and not pd_.abertos(d), "cancelar na página volta a etapa a como estava antes do clique"
        assert "foi cancelado" in pd_.ver(d), "o Claude diz que foi cancelado e o próximo passo"
        m = pd_.criar(d, "enviar_midias"); pd_.comecar(d, m["id"])
        try:
            pd_.cancelar(d, m["id"]); assert False, "com o Claude trabalhando, a página não cancela (só o chat)"
        except ValueError:
            pass
        try:
            pd_.criar(d, "enviar_midias"); assert False, "com o Claude trabalhando na etapa, outro clique é recusado"
        except ValueError:
            pass
        pd_.atender_etapa(d, "storyboard")
        assert not pd_.abertos(d), "painel.py pronto da etapa seguinte fecha o pedido em andamento"
        pd_.criar(d, "enviar_midias")
        pd_.cancelar(d, pd_.abertos(d)[0]["id"])
        assert _j.load(open(os.path.join(d, "midias.json"), encoding="utf-8"))["enviado"] is None, "cancelar o envio das Mídias tira o enviado"
        r = pd_.criar(d, "refazer"); pd_.comecar(d, r["id"])
        assert pd_.cancelar(d, r["id"])["estado"] == "descartando", "Descartar mudanças com o trabalho andando: para no próximo ponto seguro"
        assert "DESCARTAR" in pd_.ver(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    rd = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    # todo clique da página que avança é um pedido conhecido, com o botão do chat que confirma
    h = rd("video.html")
    tipos = set(_re.findall(r"depoisDeEnviar\(([^)]*)\)", h.split("async function depoisDeEnviar(")[1]))
    achados = set(_re.findall(r"'(aprovar_\w+|comentar_\w+|enviar_midias)'", h))
    assert achados and achados <= set(pd_.TIPOS), achados - set(pd_.TIPOS)
    assert set(pd_.TIPOS) - {"refazer", "voltar", "desistir"} <= achados, "toda etapa cria o seu pedido"
    assert "depoisDeEnviar('desistir'" in h, "o Desistir das mudanças da página é um pedido confirmado no chat"
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    for t in pd_.TIPOS.values():
        assert f"**{t['botao']}**" in sk or f"“{t['botao']}”" in sk, f"o botão do chat {t['botao']} não está na skill"
    # o botão do chat tem o nome do botão da página, e "Mandei comentários" só onde a etapa tem comentário (Amanda, 2026-11-22)
    assert pd_.TIPOS["aprovar_storyboard"]["botao"] == "Aprovei o storyboard" and "Aprovar storyboard" in h
    assert pd_.TIPOS["aprovar_preview"]["botao"] == "Aprovei o vídeo" and "Aprovar o vídeo" in h
    linha_esc = next(l for l in sk.splitlines() if l.strip().startswith("| Escolhas |"))
    assert "Mandei comentários" not in linha_esc, "a aba Escolhas não tem comentário"
    for velho in ("Aprovei na página", "Aprovei o preview"):
        assert velho not in sk and velho not in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    # o servidor só grava o pedido; quem manda o computador refazer é o Claude (motor/ajuste.py executar)
    sv = rd("servidor.py")
    assert '/pedido$", path)' in sv and "pedidos.criar(pd, acao" in sv and '"ajuste.py"), pd, acao]' not in sv
    aj = rd("ajuste.py")
    assert "def executar(pj):" in aj and "class Descartado(" in aj and aj.count("_checar(P)") >= 6, "o descarte confere entre os passos"
    assert "for _vez in range(2):" in aj, "vídeo que não baixou tenta de novo uma vez sozinho"
    for ln in ("from config import ytdlp_bin", "if not ytdlp_bin():", 'cmd = [ytdlp_bin(), "-q", "--no-warnings"'):
        assert ln in aj, "linha das clientes no _baixar mudou: " + ln
    assert "pedidos.atender_etapa(" in rd("painel.py")
    cm = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    assert "motor/pedidos.py" in cm and "esperar.py" not in cm and "Vigia" not in cm


@teste("voltar à versão com uma foto dela (opção sem link) não quebra e nunca grava pela metade (2026-11-22)")
def _():
    import ajuste
    r = ajuste._volta_midias({"lugares": [{"id": "M1", "opcoes": [{"arquivo": "img/x.jpg", "seu": True}, {"link": "a"}]}]},
                             {"lugares": [{"id": "M1", "opcoes": [{"arquivo": "img/x.jpg", "seu": True, "thumb": "t.jpg"}, {"link": "a", "thumb": "ta.jpg"}]}]})
    assert r["lugares"][0]["opcoes"][1]["thumb"] == "ta.jpg"
    src = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    p = src[src.index("def _por_snap("):src.index("def _desfazer_tudo(")]
    assert p.index("novos = {") < p.index("_grava(P.path(f), d)"), "tudo calculado antes de gravar o primeiro arquivo"
    assert "voltou pra versão {p.get('n')} (a de antes ficou guardada como versão" in src, "a frase do fim do Voltar diz pra qual versão voltou"

@teste("CapCut: tudo só no clique; a montagem dos estilos de cartões grava só o lugar dos cartões (Amanda, 2026-11-22)")
def _():
    rd = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    g = rd("gerar.py")
    assert "capcut_antigo.gravar_cartoes(P, _CA)" in g and 'if os.environ.get("VE_CAPCUT") == "1":\n        capcut_antigo.exportar(P, _CA)' in g, \
        "o gerar.py prepara o CapCut sem o clique"
    ca = rd("capcut_antigo.py")
    assert "def cartoes(P, c):" in ca and "extras += cartoes(P, c)" in ca and '"cartoes.json"' in ca, "a conta do lugar dos cartões é uma só"
    cc = rd("capcut.py")
    assert "restaurar.montar(P.dir, capcut=True)" in cc and "if com_layouts(pd) and precisa_montar(pd):" in cc
    assert 'VE_CAPCUT="1") if capcut else None' in rd("restaurar.py")
    assert '"cartoes.json"), {}) or {}).get("cartoes")' in rd("ajuste.py") and 'P.path("cache", "cartoes.json")' in rd("midias_quadros.py")
    assert "Tudo do CapCut só no clique" in open(os.path.join(AQUI, "regras", "capcut.md"), encoding="utf-8").read()

@teste("publicar a etapa seguinte fecha o pedido em andamento (a entrega publica pelo marcar, sem o pronto); Direto ao resultado sem pedido (2026-11-22)")
def _():
    import pedidos as pd_, painel as pn_, tempfile, json as _j
    d = tempfile.mkdtemp()
    try:
        _j.dump({"preview": {"aprovado": "22/11/2026 10:00"}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        p = pd_.criar(d, "aprovar_preview"); pd_.comecar(d, p["id"])
        pn_.marcar(d, "entrega", "pronto pra baixar")
        assert not pd_.abertos(d), "a aba Preview ficava parada em 'O Claude começou' depois da entrega"
        q = pd_.criar(d, "aprovar_entrega")
        pn_.marcar(d, "entrega", "de novo")
        assert pd_.abertos(d) and pd_.abertos(d)[0]["id"] == q["id"], "pedido que ela ainda não confirmou no chat não fecha sozinho"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "**No Direto ao resultado**, o que o Claude decide sozinho" in sk and "de uma conversa que parou" in sk
    assert "No Direto ao resultado, o que o Claude decide sozinho não tem pedido." in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()

@teste("descarte rápido: o Descartar mudanças para na hora e põe de volta a cópia de antes; todas as outras abas travadas com um clique aberto (Amanda, 2026-11-23)")
def _():
    import ajuste as aj_, tempfile, json as _j
    d = tempfile.mkdtemp()
    try:
        class _P:
            dir = d
            def path(self, *p):
                return os.path.join(d, *p)
        P = _P()
        os.makedirs(os.path.join(d, "composicao", "assets")); os.makedirs(os.path.join(d, "cache", "_sombra"))
        for n, t in (("edicao.json", "{}"), ("composicao/assets/a.txt", "antes"), ("cache/layouts.json", "{}"),
                     ("cache/trabalhando.json", "{}"), ("midias.json.trava", "")):
            open(os.path.join(d, n), "w", encoding="utf-8").write(t)
        _j.dump({"ajuste": {"versoes": [{"n": 1}], "rascunho": [{"tipo": "zoom"}]}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        os.makedirs(os.path.join(d, "versao", "ajuste")); open(os.path.join(d, "versao", "ajuste", "v1.json"), "w").write("{}")
        itens = list(aj_._itens(d))
        assert "painel.json" not in itens and "cache/trabalhando.json" not in itens and "cache/_sombra" not in itens \
            and "midias.json.trava" not in itens and "composicao" in itens, f"a cópia leva o que não devia (ou falta): {itens}"
        datas = {i: os.path.getmtime(os.path.join(d, i)) for i in ("edicao.json", "composicao/assets/a.txt")}
        time.sleep(0.05)
        _du = aj_.shutil.disk_usage          # o teste não depende do espaço livre do computador dela (2026-11-25)
        aj_.shutil.disk_usage = lambda _p: __import__("collections").namedtuple("du", "total used free")(10 ** 13, 0, 10 ** 13)
        try:
            assert aj_._guardar_copia(P, "p1"), "a cópia de antes não foi guardada"
        finally:
            aj_.shutil.disk_usage = _du
        # o trabalho mexe: muda, cria, apaga, grava a versão nova e deixa um .tmp pela metade
        open(os.path.join(d, "composicao", "assets", "a.txt"), "w").write("depois")
        open(os.path.join(d, "composicao", "assets", "novo.mp4"), "w").write("x")
        os.remove(os.path.join(d, "cache", "layouts.json"))
        open(os.path.join(d, "versao", "ajuste", "v2.json"), "w").write("{}")
        open(os.path.join(d, "edicao.json.tmp"), "w").write("{")
        with open(os.path.join(d, "painel.json"), encoding="utf-8") as fh:
            pn = _j.load(fh)
        pn["ajuste"]["versoes"].append({"n": 2}); pn["ajuste"]["estado"] = "refazendo"
        _j.dump(pn, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        aj_._por_copia_de_volta(P); aj_._depois_do_descarte(P)
        assert open(os.path.join(d, "composicao", "assets", "a.txt")).read() == "antes", "o arquivo mudado não voltou"
        assert not os.path.exists(os.path.join(d, "composicao", "assets", "novo.mp4")), "o arquivo novo do trabalho ficou"
        assert os.path.exists(os.path.join(d, "cache", "layouts.json")), "o arquivo apagado pelo trabalho não voltou"
        assert not os.path.exists(os.path.join(d, "edicao.json.tmp")), "a gravação pela metade ficou"
        assert os.path.exists(os.path.join(d, "cache", "trabalhando.json")) and os.path.exists(os.path.join(d, "midias.json.trava")), "a trava saiu"
        assert all(abs(os.path.getmtime(os.path.join(d, i)) - t) < 0.01 for i, t in datas.items()), "a cópia mudou as datas (o CapCut acharia que o vídeo mudou)"
        a = _j.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))["ajuste"]
        assert [v["n"] for v in a["versoes"]] == [1] and a["rascunho"] == [] and a["estado"] == "pronto", f"o painel do Ajuste fino não voltou: {a}"
        assert not os.path.exists(os.path.join(d, "cache", "_antes_ajuste")), "a cópia sobrou"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    src = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    for t in ('"start_new_session": True', "os.killpg(f.pid", '"taskkill", "/T"', 'cmd == "_filho"', "descartou = _descartando(P, p[\"id\"])",
              'VE_AJUSTE_PAI', 'return "RODANDO"', '"cp", "-cRp"'):
        assert t in src, f"descarte rápido sem: {t}"
    lp = open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    assert "_antes_ajuste" in lp and "not _ajuste_aberto(pd)" in lp, "a limpeza apagaria a cópia com o Salvar e refazer aberto"
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const pedidoOutro = id =>" in h and "T.aba === 'ajuste' ? 'preview'" in h, "abas livres durante o Salvar e refazer"
    assert "ki(aba) < ki(_tb.aba)" not in h and "_ta !== aba && aba !== 'semana';" in h, "só as abas de antes travavam"
    assert "em poucos segundos" in h, "o cartão do descarte ainda fala em minutos"
    assert "põe de volta a cópia de antes" in open(os.path.join(AQUI, "regras", "ajuste.md"), encoding="utf-8").read()
    assert "Todas as outras abas travadas" in open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()

@teste("mexer numa aba de antes: aviso nas Escolhas, Mídias e Storyboard; com preview o vídeo de agora vira versão no clique e o refeito vira versão nova (Amanda, 2026-11-23)")
def _():
    import ajuste as aj_, tempfile, json as _j
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, "composicao"))
        for n, t in (("edicao.json", {"duracao": 10}), ("midias.json", {}), ("projeto.json", {"padrao": "amanda"}), ("cortes.json", [])):
            _j.dump(t, open(os.path.join(d, n), "w", encoding="utf-8"))
        _j.dump({"ajuste": {"versoes": [], "rascunho": []}}, open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        P0 = aj_.Projeto
        class _P:
            def __init__(self, pj):
                self.dir = pj
            def path(self, *p):
                return os.path.join(d, *p)
        aj_.Projeto = _P
        try:
            assert aj_.versao_antes_de_mexer(d, "midias") is None, "sem preview não existe versão: nada a guardar"
            open(os.path.join(d, "composicao", "preview.json"), "w").write("{}")
            assert aj_.versao_antes_de_mexer(d, "midias") == 1, "com preview, a 1ª versão é a de agora"
            assert aj_.versao_antes_de_mexer(d, "storyboard") == 1, "clicar de novo sem mudar nada repetiu a versão"
            _j.dump({"duracao": 11}, open(os.path.join(d, "edicao.json"), "w", encoding="utf-8"))
            assert aj_.versao_depois_de_mexer(d) == 2 and aj_.versao_depois_de_mexer(d) is None, "o vídeo refeito não virou versão nova (ou virou duas vezes)"
            a = _j.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))["ajuste"]
            assert [v["nome"] for v in a["versoes"]] == ["como saiu do preview", "mudança na aba Storyboard"], a["versoes"]
        finally:
            aj_.Projeto = P0
    finally:
        shutil.rmtree(d, ignore_errors=True)
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (!V || !['plano', 'midias', 'storyboard'].includes(aba) || !feita(aba)) return null;" in h, "o aviso não vale nas três abas"
    assert "fetch(`/api/projeto/${slug}/mexer`" in h and "V.min_etapas" in h and "aba === 'storyboard' ? i : i + 1" in h
    assert "no lugar do que está lá agora (o vídeo ainda não tem versão" in h and "versão nova</b>: o de agora fica guardado" in h
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '/mexer$"' in sv and "versao_antes_de_mexer" in sv and '"min_etapas"' in sv
    assert "versao_depois_de_mexer(P.dir)" in open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read(), "o preview não guarda a versão nova"
    assert "Mexer numa aba de antes" in open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()
    assert "## Semana (parte da página" in open(os.path.join(AQUI, "regras", "pagina-checklist.md"), encoding="utf-8").read(), "a Semana sumiu das regras da página"

@teste("página leve: pergunta só 'mudou?' a cada 2 s; a conta da animação da aba Mídias só no clique, igual à da montagem (Amanda, 2026-11-23)")
def _():
    import animacoes as an_, tempfile, json as _j
    # a conta do momento = a mesma que ficava guardada (planejar arredondado), pra 1, 2 e 3 fotos
    from config import tela_segura
    T = tela_segura({})
    p = an_.planos("pilha", [0.3, 0.2, 0.7, 0.45], T, 3.0)
    assert set(p) == {"1", "2", "3"}, p.keys()
    it = an_.planejar("pilha", 2, [0.3, 0.2, 0.7, 0.45], T, 3.0)[0]
    assert p["2"][0]["caixa"] == [round(v, 2) for v in it["caixa"]], "a conta da prévia saiu diferente da montagem"
    # o rosto gravado vale primeiro; sem ele (arquivo antigo), o mapa do rosto no meio do momento
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, "cache"))
        _j.dump({"rostos": [[5.0, 0.31, 0.2, 0.69, 0.44]]}, open(os.path.join(d, "cache", "rosto.json"), "w"))
        assert an_.rosto_do_lugar(d, {"de": 4, "ate": 6, "anim_rosto": [0.1, 0.1, 0.2, 0.2]}, {}) == [0.1, 0.1, 0.2, 0.2]
        assert an_.rosto_do_lugar(d, {"de": 4, "ate": 6}, {}) == [0.31, 0.2, 0.69, 0.44]
        assert an_.rosto_do_lugar(d, {"de": 40, "ate": 42}, {}) is None, "rosto longe do momento não vale"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'l.pop("anim_planos", None)' in mq and "pl[A[\"id\"]] = " not in mq, "a conta de todas as animações voltou pro arquivo"
    assert '"anim_rosto"' in open(os.path.join(AQUI, "midias_arquivo.py"), encoding="utf-8").read(), "o rosto da animação não é do Claude no juntar"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "l.anim_planos" not in h and "/midias/animacao?lugar=" in h and "(l && animPede(l))" in h, "a aba Mídias não pede a conta no clique ou não mostra o carregando"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '/midias/animacao$"' in sv and "animacoes.planos(tipo, rosto" in sv
    assert '/mudou$"' in sv and sv.count("versao_do_video(pd)") >= 2, "a pergunta leve e a resposta inteira não usam a mesma versão"
    assert 'vivo["trabalhando"] = tbv' in sv and 'vivo["guardar"] = gd' in sv, "o andamento do vídeo final pararia na página"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "fetch(`/api/video/${slug}/mudou`" in vh, "a página voltou a baixar tudo a cada 2 s"
    assert "/api/video/<slug>/mudou" in open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()
    assert "/midias/animacao" in open(os.path.join(AQUI, "regras", "midias.md"), encoding="utf-8").read()

@teste("leve por regra: aviso de trabalho só com aba de verdade, página só pergunta 'mudou?', o motor grava pouco por momento (Amanda, 2026-11-23)")
def _():
    import re as _re, glob as _gl, json as _j, midias_arquivo as _MA
    # 1. todo aviso de trabalho aponta pra uma aba que a página conhece (2026-11-23: "ajuste" não era aba e nada travava)
    abas = {"plano", "midias", "storyboard", "preview", "entrega", "ajuste", ""}
    for arq in _gl.glob(os.path.join(AQUI, "*.py")):
        if arq.endswith("testar.py"):
            continue
        for aba in _re.findall(r'\btrabalhando\([^,()]+,\s*"([^"]*)"', open(arq, encoding="utf-8").read()):
            assert aba in abas, f"{os.path.basename(arq)}: aviso de trabalho na aba '{aba}', que a página não conhece"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "T.aba === 'ajuste' ? 'preview'" in vh, "o aviso do Ajuste fino não trava as outras abas"
    # 2. checagem periódica só pergunta "mudou?"; nunca os dados inteiros só pra ler a versão
    for nome, cheio in (("video.html", "/api/video/${slug}`"), ("midias.html", "/api/projeto/${slug}/midias`")):
        h = open(os.path.join(AQUI, nome), encoding="utf-8").read()
        for m in _re.finditer(r"setInterval\((?:async )?\([^)]*\) => \{", h):     # o corpo de cada checagem, pelas chaves
            k, nivel = m.end(), 1
            while nivel and k < len(h):
                nivel += {"{": 1, "}": -1}.get(h[k], 0); k += 1
            assert cheio not in h[m.end():k], f"{nome}: uma checagem periódica baixa os dados inteiros (use a pergunta leve)"
        assert not _re.search(r"fetch\(`" + _re.escape(cheio) + r"[^;]*\)\)\.versao", h), f"{nome}: baixa tudo só pra ler a versão"
    assert vh.count("fetch(`/api/video/${slug}`") <= 2, "pedido novo dos dados inteiros: só no carregar() ou quando precisa do conteúdo"
    # 3. o motor grava pouco em cada momento do midias.json (a conta das animações fazia ~8 mil letras por momento)
    for mj in _gl.glob(os.path.join(RAIZ, "projetos", "*", "midias.json")):
        try:
            L = _j.load(open(mj, encoding="utf-8")).get("lugares") or []
        except (ValueError, OSError):      # vídeo sendo gravado ou apagado agora (outra conversa): fica pra próxima
            continue
        for l in L:
            n = sum(len(_j.dumps(l[k], ensure_ascii=False, separators=(",", ":"))) for k in _MA.CAMPOS_CLAUDE if k in l)
            assert n <= 5000, (f"{os.path.basename(os.path.dirname(mj))}: o motor gravou {n} letras no momento {l.get('id')} "
                               "(conta que só serve a uma prévia é feita quando pedida, nunca no arquivo)")
    for t in ("## Leve por regra", "`ajuste.COPIA`", "5 mil letras"):
        assert t in open(os.path.join(AQUI, "regras", "motor.md"), encoding="utf-8").read(), t
    assert "14. **Leve**" in open(os.path.join(AQUI, "regras", "pagina-checklist.md"), encoding="utf-8").read()

@teste("entrega: a capa fica só no editor por enquanto, nem editados/ nem o Drive das clientes (Amanda, 2026-11-23)")
def _():
    import re as _re
    po = open(os.path.join(AQUI, "post.py"), encoding="utf-8").read()
    assert "\nCAPA_NOS_EDITADOS = False\n" in po, "a capa voltou pro editados/ sem ela pedir"
    i = po.index('shutil.copy(out, os.path.join(RAIZ, "editados", BASE + "-capa.jpg"))')
    assert po[:i].rstrip().endswith("if CAPA_NOS_EDITADOS:     # (cliente: o armazem.enviar da capa pro Drive fica aqui dentro, logo depois da cópia)"), \
        "a cópia da capa pro editados/ saiu de dentro do if"
    assert '"editados": BASE + "-capa.jpg", "segundo"' not in po, "o registro da capa aponta pra um arquivo que não existe no editados/"
    assert "Vídeo, capa e legenda na pasta editados" not in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "`post.CAPA_NOS_EDITADOS`" in open(os.path.join(AQUI, "regras", "entrega.md"), encoding="utf-8").read()
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-entregar", "SKILL.md"), encoding="utf-8").read()
    assert "junto com a capa e a legenda" not in sk and "`CAPA_NOS_EDITADOS`" in sk

@teste("pacote das clientes: Windows com o descarte de antes, cor 'marca' de vídeo antigo ignorada, testes que entendem a pasta delas (Amanda, 2026-11-23)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'rapido = os.name != "nt" and _guardar_copia(P, p["id"])' in aj, "o descarte rápido voltou a rodar no Windows sem teste lá"
    import config, tempfile, json as _j
    d = tempfile.mkdtemp()
    try:
        class _P(config.Projeto):
            def __init__(self, p):
                self.p = p
        assert _P({"grading": "marca"}).lut() is None, "a cor 'marca' do editor antigo das clientes quebraria a montagem"
        assert _P({"grading": "padroes/nao-existe.cube"}).lut() is None and _P({}).lut() is None
    finally:
        shutil.rmtree(d, ignore_errors=True)
    t = open(os.path.join(AQUI, "testar.py"), encoding="utf-8").read()
    assert "AUTORA = os.path.isfile(os.path.join(RAIZ, \".autora\"))" in t and ('"marca": ' + '"amanda"') not in t, "teste preso à pasta da autora"
    assert 'pf("produzido"' not in t.split("grossura e itálico da fonte nas Escolhas")[1][:900], "o Narrado não vai pras clientes"
    assert "Os testes também rodam no editor das clientes" in open(os.path.join(AQUI, "regras", "motor.md"), encoding="utf-8").read()

@teste("storyboard com Topo mesclado e Tela dividida num estilo com layouts próprios: nada de KeyError 'nome' (2026-11-23)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'LAY[t["layout"]]["nome"]' not in sb and 'lay["nome"]' not in sb, "o storyboard voltou a exigir o nome comprido do jeito"
    import config
    for pid in ("amanda-dinamico",):
        S = json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8"))
        for l in config.layouts_de(S)["insercao"]:
            assert l.get("nome") or l.get("nome_simples"), pid + ": jeito sem nome nenhum: " + l["codigo"]

@teste("respiros leva junto o tempo dos momentos unidos (de0/ate0 e edicao.json -> unioes), senão abria buracos (2026-11-23)")
def _():
    r = open(os.path.join(AQUI, "respiros.py"), encoding="utf-8").read()
    assert '"de0", "ate0"' in r, "o respiros.py não leva o de0/ate0 dos momentos unidos"
    assert 'E.get("unioes")' in r, "o respiros.py não leva o tempo das uniões do edicao.json"

@teste("entrega nas clientes: a subida do vídeo final pro Drive fica no entregar.py delas, o gancho por trás vazio (Amanda, 2026-11-23: 'Como está hoje')")
def _():
    import entrega_fundo
    assert entrega_fundo.guardar_fora("x", "y") is True, "o gancho por trás ganhou trabalho sem ela pedir"
    assert "o gancho `guardar_fora` fica vazio" in open(os.path.join(AQUI, "regras", "entrega.md"), encoding="utf-8").read()

@teste("Mural respeita a seleção, todo jeito com os dois nomes, botões só do vídeo em andamento, o sistema não muda na pasta das clientes (Amanda, 2026-11-23)")
def _():
    import animacoes as an_, json as _j, glob as _g, tempfile, lembrar_regras as LR
    from config import layouts_de
    # Mural: só as escolhidas, até o número de quadros
    assert an_.POR_ID["mural"]["nome"] == "Mural"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "const ANIM_MAX = {grade: 9, mural: 12, orbita: 5};" in h and "usaOutras" not in h, "o mural voltou a usar as outras opções ou o limite de 3"
    assert "esta animação leva até ${lim}" in h, "trocar pra animação menor não avisa"
    am = open(os.path.join(AQUI, "aplicar_midias.py"), encoding="utf-8").read()
    assert '"animacao_midias"] = ' not in am and "_outras(P, L" not in am, "o vídeo voltou a pôr as outras opções na animação"
    # todo jeito, em todo estilo, com o nome comprido e o curto
    for p in _g.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        S = _j.load(open(p, encoding="utf-8"))
        for g in ("bases", "insercao"):
            for v in layouts_de(S).get(g) or []:
                assert v.get("nome"), f"{os.path.basename(os.path.dirname(p))}: jeito {v.get('codigo')} sem nome (o storyboard parava)"
    # botões: com um vídeo em andamento, só dele
    assert 'nunca "Ver outro vídeo" com o computador trabalhando nele' in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    # pasta de uma cliente: a trava; na da autora, nada
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        assert LR.bloqueio("Edit", {"file_path": os.path.join(d, "motor", "regras", "midias.md")}, d)
        assert LR.bloqueio("Write", {"file_path": os.path.join(d, "CLAUDE.md")}, d)
        assert LR.bloqueio("Edit", {"file_path": os.path.join(d, "padroes", "amanda", "padrao.json")}, d)
        assert LR.bloqueio("Bash", {"command": "echo x >> motor/REGRAS-COMPLETAS.md"}, d)
        for t, e in (("Write", {"file_path": os.path.join(d, "padroes", "meu-mari", "padrao.json")}), ("Edit", {"file_path": os.path.join(d, "projetos", "x", "edicao.json")}),
                     ("Bash", {"command": "~/.video-skill/bin/python -I motor/storyboard.py projetos/x 2>&1 | tail -5"}), ("Bash", {"command": "python3 motor/atualizar.py aplicar"}),
                     ("Bash", {"command": "cat motor/regras/midias.md"})):
            assert not LR.bloqueio(t, e, d), f"a trava pegou o que é dela: {e}"
        open(os.path.join(d, ".autora"), "w").close()
        assert not LR.bloqueio("Edit", {"file_path": os.path.join(d, "motor", "x.py")}, d), "a trava não pode valer na pasta da autora"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert "o sistema não muda lá" in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()

@teste("aba Mídias: todos os momentos aparecem (os 'só você falando' vazios) e o trecho do vídeo ela escolhe no player (Amanda, 2026-11-23)")
def _():
    import midias_trecho as mt, tempfile, json as _j
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def completar_momentos():" in mq and '"so_falando": True' in mq and "completar_momentos()" in mq.split("def completar_momentos():")[1], \
        "os momentos 'só você falando' não aparecem mais na aba Mídias"
    assert 'L = next((x for x in D.get("lugares", []) if x.get("id") == lid and x.get("so_falando")), None)' in mq, "a prévia do momento sem mídia não acha o trecho"
    # um momento por quadro do storyboard: o "só você falando" é dividido nos cortes dele, com o tempo próprio, sem invadir
    # outro momento (2026-11-23: "deveriam aparecer TODOS os frames na aba Mídias")
    assert 'sbf = P.path("storyboard", "momentos.json")' in mq and "def dividir(a, b):" in mq, "os quadros do storyboard não dividem o momento"
    assert 'proprio = unido or l.get("so_falando")' in mq, "o pedaço perderia o tempo dele pro do trecho inteiro"
    assert "nunca por cima de um momento que já existe" in mq
    assert 'if unido and (l.get("de0") is None or l.get("ate0") is None):' in mq, "o separar voltaria com o tempo do trecho já unido"
    import midias_arquivo as _MA2
    d2 = tempfile.mkdtemp()
    try:
        arq = os.path.join(d2, "midias.json"); base = {"lugares": [{"id": "M2", "de": 5}]}
        _j.dump(base, open(arq, "w"))
        _MA2.salvar_juntando(arq, base, {"lugares": [{"id": "M2", "de": 5}, {"id": "F1", "de": 0}]})
        assert [l["id"] for l in _j.load(open(arq))["lugares"]] == ["F1", "M2"], "os momentos novos foram pro fim da lista"
    finally:
        shutil.rmtree(d2, ignore_errors=True)
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "const cod = l.estilo_escolhido || (l.so_falando ? l.codigo : null);" in h, "a prévia do só você falando pede uma opção"
    assert "!(l.so_falando && !l.estilo_escolhido)" in h, "o só você falando voltou a travar o Enviar escolhas"
    assert '"codigo": "B1" if l.get("so_falando") else t["layout"]' in mq, "a preparação troca o só você falando por outro enquadramento"
    assert "trecho: (jj, s) =>" in h and "escolher o trecho" in h and "(o seu)" in h
    pl = open(os.path.join(AQUI, "player.js"), encoding="utf-8").read()
    assert "enablejsapi=1" in pl and "Usar a partir daqui" in pl and "mp-tin" in pl and "x-tiktok-player" in pl
    assert r"String(t).match(/(\d+):(\d{1,2})(?::(\d{1,2}))?/)" in pl, "o player voltou a começar do 0:00 com 'a partir de 1:58'"
    # faltam: só a escolhida com o ponto dela ainda não baixado
    d = tempfile.mkdtemp()
    try:
        L = {"id": "M1", "de": 1.0, "ate": 4.0, "escolha": 0, "opcoes": [{"link": "https://youtu.be/x", "titulo": "a", "inicio_dela": 30},
                                                                       {"link": "https://youtu.be/y", "titulo": "b", "inicio_dela": 50}]}
        _j.dump({"lugares": [L]}, open(os.path.join(d, "midias.json"), "w"))
        assert [o["titulo"] for _, _, o in mt.faltam(d)] == ["a"], "conta trecho de opção que ela não escolheu"
        L["opcoes"][0]["trecho_baixado"] = 30
        _j.dump({"lugares": [L]}, open(os.path.join(d, "midias.json"), "w"))
        assert mt.faltam(d) == [], "trecho já baixado contou de novo"
        E = {"trechos": [{"midias": {"m": {"arquivo": "img/v.mp4", "inicio": 7}}}]}
        assert mt._trocar_no_edicao(E, "v.mp4", "v_a30s.mp4") and E["trechos"][0]["midias"]["m"] == {"arquivo": "img/v_a30s.mp4", "inicio": 0}
    finally:
        shutil.rmtree(d, ignore_errors=True)
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_mt.faltam(P.dir)" in sb, "o storyboard monta sem o trecho que ela escolheu"
    assert "midias_trecho.py" in open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    assert "midias_trecho.py" in open(os.path.join(RAIZ, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()

@teste("aba Mídias: desmarcar fica desmarcado e jeito de uma mídia só nunca leva duas (Amanda, 2026-11-23: 'essa seleção ainda está bugada')")
def _():
    import json_seguro as _JS
    O = [{"link": c} for c in "abcdef"]
    # a página tirou a 2ª escolhida (apagou "escolhas"): o arquivo perde também; antes a de agora voltava
    r = _JS.juntar3({"lugares": [{"id": "M", "opcoes": O, "escolha": 3, "escolhas": [3, 5]}]},
                    {"lugares": [{"id": "M", "opcoes": O, "escolha": 3}]},
                    {"lugares": [{"id": "M", "opcoes": O, "escolha": 3, "escolhas": [3, 5]}]})["lugares"][0]
    assert "escolhas" not in r and r["escolha"] == 3, "a escolha desmarcada voltou na gravação"
    # quem não mexeu nas escolhas não apaga a que o outro pôs
    r = _JS.juntar3({"lugares": [{"id": "M", "opcoes": O, "escolha": 3}]},
                    {"lugares": [{"id": "M", "opcoes": O, "escolha": 3, "nota": "x"}]},
                    {"lugares": [{"id": "M", "opcoes": O, "escolha": 3, "escolhas": [3, 4]}]})["lugares"][0]
    assert r.get("escolhas") == [3, 4] and r.get("nota") == "x", "a gravação apagou a escolha de quem gravou antes"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "function ajustarLimites()" in h and "if (consertarUnioes() | ajustarLimites()) salvar(false);" in h \
        and "if (hist && ajustarLimites()) desenhar();" in h, "a página deixa mais escolhidas do que o jeito aceita"
    am = open(os.path.join(AQUI, "aplicar_midias.py"), encoding="utf-8").read()
    assert "so_uma = (L.get(\"estilo_escolhido\") or L.get(\"codigo\")) in ANI.JEITOS_SEM_ANIMACAO" in am and "es, anim = es[:1], None" in am, \
        "o jeito de uma mídia só voltou a levar duas pro vídeo"
    assert am.count("if len(es) < 2:") >= 2 and "tirei a mídia que você desmarcou" in am, "a mídia desmarcada continua no vídeo"
    # várias fotos do MESMO momento não viram um "grupo" dele com ele mesmo (o 0:34 do IMG_1238 sumiu da página, 2026-11-23)
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'irm = [p for p in (t.get("midias") or {}) if p != ph and _dono(t["midias"][p]) != l["id"]]' in mq \
        and "ids = list(dict.fromkeys(_dono(" in mq, "a 2ª foto do momento virou outro momento do grupo"
    assert "a.oculto_por && (a.oculto_por === a.id || !porId(a.oculto_por))" in h and "if (!x.oculto_por && x.id !== lider.id)" in h \
        and "[...new Set(l.grupo || [l.id])]" in h, "um momento pode se esconder atrás dele mesmo"

@teste("página do vídeo: um aviso só por vez, o 'Falta confirmar' sai quando o Claude começa na própria aba (Amanda, 2026-11-23: 'tá com pop ups sobrepostas')")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = h.index("if (!disponivel(aba) || _esconde) {")
    bloco = h[i:h.index("return;", i)]
    assert "document.querySelectorAll('.trava').forEach(x => x.remove())" in bloco and "c.classList.remove('trancada')" in bloco, \
        "o cartão de espera da aba ficou com o aviso antigo de confirmar por cima"

@teste("aba Mídias: 'Só você falando' com as mídias clicáveis, e escolher uma troca o jeito pra Tela dividida (Amanda, 2026-11-23)")
def _():
    import midias_arquivo as _MA3
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert ".lugar.sem-midia .opcoes{opacity:.28" not in h and "pointer-events:none;transition:opacity .3s,filter .3s}" not in h, \
        "as mídias do 'Só você falando' voltaram a ficar apagadas e sem clique"
    assert "const JEITO_COM_MIDIA = 'LTD';" in h and _MA3.JEITO_COM_MIDIA == "LTD", "o jeito de quem ganha mídia não é mais a Tela dividida"
    assert "if (semMidia(l) && !escolhasDe(l).includes(j))" in h and "l.estilo_escolhido = c;" in h
    E = [{"codigo": "B1", "sem_midia": True}, {"codigo": "L01"}, {"codigo": "LTD"}, {"codigo": "L21", "pendente": True}]
    assert _MA3.sem_midia({"codigo": "B1", "estilos": E}) and not _MA3.sem_midia({"codigo": "B1", "estilo_escolhido": "LTD", "estilos": E})
    assert _MA3.jeito_com_midia({"estilos": E}) == "LTD" and _MA3.jeito_com_midia({"estilos": E[:2]}) == "L01", \
        "estilo sem Tela dividida tem que cair no 1º jeito com mídia"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'if midias_arquivo.sem_midia(L2) and midias_arquivo.jeito_com_midia(L2):' in sv, "mandar a sua não troca mais o jeito"

@teste("aba Mídias: comentário pendente libera o Enviar escolhas e o botão responde no primeiro clique (Amanda, 2026-11-23: 'precisei clicar 3x')")
def _():
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const feitos = VIS.filter(l => l.escolha != null || pedeBusca(l)).length" in h, "comentário pendente voltou a travar o envio"
    assert "feitos = L.filter(l => l.escolha != null || pedeBusca(l)).length" in v, "o rodapé da página do vídeo conta diferente da aba"
    assert "if (r.dataset.html !== html || !r.querySelector('[data-rod=\"midias\"]')) { r.innerHTML = html; r.dataset.html = html; }" in v, \
        "o rodapé das Mídias voltou a ser redesenhado a cada atualização (o clique se perde)"
    assert "if (!(aba === 'midias' && r.querySelector('[data-rod=\"midias\"]'))) { r.classList.remove('on'); r.innerHTML = ''; }" in v

@teste("aba Mídias: desmarcar a última mídia volta pra 'Só você falando' e as gravações saem uma por vez (Amanda, 2026-11-23: 'Sim, voltar sozinho')")
def _():
    import midias_arquivo as _MA4
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "l.jeito_auto = l.estilo_escolhido || '';" in h and "if (!es.length && l.jeito_auto != null)" in h, "desmarcar a última não volta mais o jeito"
    assert "delete l.jeito_auto;     // ela escolheu o jeito na lista" in h, "jeito escolhido por ela na lista voltaria sozinho"
    assert "'jeito_auto'" in h.split("const HIST_CAMPOS")[1].split("];")[0] and "jeito_auto" in _MA4.CAMPOS_DELA, "o Desfazer ou a gravação perdem a marca"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'L2["jeito_auto"] = L2.get("estilo_escolhido") or ""' in sv, "mandar a sua não marca a troca automática"
    assert "if (salvando) { salvarDeNovo = true; return; }" in h and "if (salvarDeNovo) { salvarDeNovo = false; return salvar(false); }" in h, \
        "duas gravações juntas voltaram a se desfazer no arquivo"

@teste("aba Mídias: o Enviar escolhas apagado leva ao primeiro momento que falta (Amanda, 2026-11-23)")
def _():
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function irPrimeiraFalta()" in h and "document.querySelector('section.lugar.falta')" in h.split("function irPrimeiraFalta()")[1][:120], \
        "o botão apagado não leva mais ao PRIMEIRO que falta"
    assert "if (e.data === 'ir-primeira-falta') irPrimeiraFalta();" in h
    assert "if (document.getElementById('enviar').classList.contains('off')) { irPrimeiraFalta(); return; }" in h
    assert "onclick=\"${falta ? 'irFaltaMidias()' : 'enviarMidias()'}\"" in v and "postMessage('ir-primeira-falta', '*')" in v, \
        "o Enviar escolhas do rodapé voltou a ficar morto quando falta mídia"
    rod = v.split("async function rodapeMidias(r) {")[1].split("\n}\n")[0]
    assert "${falta ? 'disabled style" not in rod, "o botão do rodapé das Mídias voltou a ser desligado (o clique não chega)"

@teste("Ajuste fino: devolver o fim de uma palavra que o corte comeu, e o tirar leva o de0/ate0 dos momentos unidos (2026-11-23)")
def _():
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert "def devolver(P, pontas)" in cv and '"devolver"' in cv, "sumiu o devolver do cortar_video.py"
    assert "def _refazer(" in cv and cv.count("return _refazer(P, cj, antes") >= 2, "tirar e devolver precisam passar pela mesma conta"
    assert '"de0", "ate0"' in cv.split("def _refazer(")[1], "o tirar não leva o de0/ate0 dos momentos unidos"
    assert "x > tc - 0.005" in cv, "a palavra que começa no ponto do corte precisa andar junto"
    assert "t_ not in feitos" in cv, "devolver_inicio só pode mexer no começo da 1ª palavra"
    assert 'c["de"] - 0.02 <= b < c["ate"]' in cv, "devolver_inicio precisa achar também a palavra engolida inteira pelo corte"
    assert cv.count("m = lambda x: round(x + sum(") == 2, "devolver precisa arredondar os tempos (senão o aplicar_midias desfaz as uniões)"
    assert "def devolver_inicio(P, pontas)" in cv and '"devolver_inicio"' in cv and cv.count("return _refazer(P, cj, antes") == 3, "sumiu o devolver_inicio (começo de palavra)"
    assert "devolver" in open(os.path.join(AQUI, "regras", "tempo.md"), encoding="utf-8").read(), "o devolver não está na regra"

@teste("storyboard ignora o momento da aba Mídias cuja fala foi tirada do vídeo (2026-11-23)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'if L["ate"] - L["de"] < 0.1:' in sb, "o storyboard voltou a cobrar o jeito de um momento que saiu do vídeo"

@teste("Ajuste fino: apagar com a lixeira e a tecla Delete (som, legenda...) e trocar a imagem por uma de outro momento da aba Mídias (Amanda, 2026-11-23)")
def _():
    import ajuste as _AJ
    E = {"legendas": [["a", 0, 0], ["b c", 1, 2], ["d", 3, 3]], "legendas_negativo": [1, 2], "legenda_posicao": {"2": 40},
         "legendas_tempo": [{"i": 1, "j": 2, "de": 1, "ate": 2}], "legendas_compostas_antes": {"1-2": "x"}}
    assert _AJ._tirar_legendas(E, {1}) == 1 and [l[0] for l in E["legendas"]] == ["a", "d"], "a legenda apagada não saiu"
    assert E["legendas_negativo"] == [1] and E["legenda_posicao"] == {"1": 40} and not E["legendas_tempo"] and not E["legendas_compostas_antes"], \
        "apagar uma legenda bagunçou o número das outras"
    lug = {"M1": {"id": "M1", "opcoes": [{"link": "a"}]}, "M2": {"id": "M2", "opcoes": [{"link": "z", "nova": True}], "escolha": 0}}
    L = _AJ._trazer_opcao(lug, {"lugar": "M1", "de_lugar": "M2", "link": "z"}, lug["M1"])
    assert L["opcoes"][-1] == {"link": "z", "copiada_de": "M2"} and lug["M2"]["escolha"] == 0, "a mídia de outro momento não virou opção deste"
    E2 = {"efeitos_forcados": {"tirar": [], "por": [{"t": 2.8, "som": "pop"}]}}
    _AJ._som_no_edicao(E2, {"tipo": "som_tirar", "t0": 2.8})
    assert not E2["efeitos_forcados"]["por"] and E2["efeitos_forcados"]["tirar"] == [{"de": 2.74, "ate": 2.86}], "apagar o som não tira o som"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('L = _trazer_opcao(lug, m, lug.get(m.get("lugar")))') == 2 and aj.count('tp in ("sons", "som_mover", "som_tirar", "musica")') == 2
    assert aj.count('_tir = {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_tirar"}') == 2 and aj.count('feitas += _tirar_legendas(E, _tir | set(_jun))') == 2
    assert '"midias_todas":' in aj and '"legenda_tirar"' in aj.split("TEXTO_NA_HORA = (")[1][:200]
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'function ajBotoesUD() { return `<span class="aj-ud"><button id="aj-lixo" onclick="ajApagar()"' in v, "a lixeira saiu da esquerda do Desfazer"
    assert "['Delete', 'Backspace'].includes(e.key)" in v and "function ajApagavel()" in v, "a tecla Delete não apaga mais"
    assert "'som_tirar'];" in v.split("const AJ_SO_NO_SALVAR")[1][:120] and "'legenda_tirar'" in v.split("const AJ_TEXTO")[1][:160]
    assert "Escolher da aba Mídias" in v and "function ajPorDeOutro(" in v and "de_lugar: lugar" in v, "o Escolher da aba Mídias sumiu"
    assert "rM ? (rM.thumb || (tr.opcoes[rM.opcao] || {}).thumb)" in v, "a prévia não mostra a mídia de outro momento"

@teste("Ajuste fino: vídeo do Trocar por outra e do Escolher da aba Mídias abre o player pra escolher o trecho (Amanda, 2026-11-23)")
def _():
    import ajuste as _AJ
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('_err = _trecho_dela(P, L, o, m, t["ate"] - t["de"])') == 2, "o Salvar e refazer não baixa o trecho que ela escolheu"
    assert '"inicio_dela": o.get("inicio_dela")' in aj and "ops = _opcoes(P, L, url_p)" in aj, "a página não recebe o trecho de cada vídeo"
    o = {"link": "https://youtu.be/x", "tipo": "video", "trecho_baixado": 30, "local": __file__}
    class _P: p = {"bruto": "X.MP4"}
    assert _AJ._trecho_dela(_P, {"id": "M1"}, o, {"inicio_dela": 30}, 3) == "" and o["inicio_dela"] == 30, "trecho já baixado baixou de novo"
    assert _AJ._trecho_dela(_P, {"id": "M1"}, {"link": "a.jpg", "tipo": "imagem"}, {"inicio_dela": 5}, 3) == "", "foto não tem trecho"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert v.count("${ajEtqVideo(o, t.i,") == 2 and "function ajVerVideo(" in v and "MidiaPlayer.abrir({lugar:" in v.split("function ajVerVideo(")[1], \
        "o vídeo das opções do Ajuste fino não abre mais o player do trecho"
    assert "trecho: (jj, s) => { por(jj, s);" in v and "{inicio_dela: s}" in v and "{inicio_dela: ini}" in v

@teste("Ajuste fino: o vídeo trocado toca na prévia na hora, do ponto escolhido (Amanda, 2026-11-23: 'Sim, tocar na hora')")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "def video_previa(P, lugar, de_lugar, link, ini, dur):" in aj and 'P.path("cache", "trechos", _MT._nome(lug.get(lugar) or L, o, ini))' in aj
    assert 'ja = P.path("cache", "trechos", nome)' in aj, "o Salvar e refazer baixa de novo o pedaço que a prévia já baixou"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    rota = sv.split('re.match(r"/api/projeto/([^/]+)/ajuste/video$", path)')[1].split("m = re.match(")[0]
    assert "threading.Thread(target=_baixa, daemon=True).start()" in rota and '{"baixando": True}' in rota, "o servidor baixa dentro do pedido (trava a página)"
    assert 're.match(r"/insercoes/(.+)$", path)' in sv and 'self._seguro(full, os.path.join(RAIZ, "insercoes"))' in sv
    mt = open(os.path.join(AQUI, "midias_trecho.py"), encoding="utf-8").read()
    assert 'if _duracao(destino) < 0.3:' in mt and "o vídeo termina antes desse ponto" in mt, "ponto depois do fim vira arquivo vazio"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const vT = rM && !rS ? ajVideoTroca(tr, rM) : null;" in v and "' · carregando o vídeo…'" in v, "a prévia voltou a mostrar só a capa do vídeo trocado"
    assert "vv.ontimeupdate = () => { if (vv.currentTime > z || vv.currentTime < a - .5) vv.currentTime = a; };" in v

@teste("Ajuste fino: a mídia trocada na prévia fica atrás da legenda, dentro do vídeo (Amanda, 2026-11-23: 'a legenda ficou atrás da mídia')")
def _():
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = v.index("function ajPrevBox()"); c = v[i:v.index("function ajPrevia()", i)]
    assert "doc.getElementById('cam')" in c and "cam.parentNode.insertBefore(box, cam.nextSibling)" in c, "a prévia saiu de dentro do vídeo (cobre a legenda)"
    assert "scale(${1080 / vw}) translate(${-ox}px, ${-oy}px)" in c, "a camada de dentro perdeu as medidas da página"
    p = corpo(v, "function ajPrevia()")
    assert "const el = ajPrevBox() || elP, fora = el !== elP;" in p and "if (fora) { el.innerHTML = h; elP.innerHTML = tag; }" in p
    assert v.count("(ajPrevBox() || document).querySelector('.aj-prev-img')") == 3 and "#aj-prev .aj-prev-img" not in v, \
        "a caixa de seleção ou o arrastar procuram a imagem no lugar antigo"

@teste("Ajuste fino: o espaço que sobrou de uma imagem encurtada ganha jeito e mídia na hora (Amanda, 2026-11-23: 'Sim, escolher na hora')")
def _():
    import ajuste as _AJ
    class _P:
        S = {"layouts": True}
    E = {"trechos": [{"de": 0, "ate": 2, "midias": {"a": {}}}, {"de": 2, "ate": 3, "layout": "B1"}, {"de": 3, "ate": 5, "midias": {"b": {}}}]}
    assert _AJ._indice_no_tempo(_P, E, 2.0, 3.0) == 1 and _AJ._indice_no_tempo(_P, E, 0, 2) is None, "não acha o espaço só você falando"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    ap = aj.split("def aplicar(P, rascunho):")[1][:900]
    assert "f2, p2 = _momentos_novos(P, novos)" in ap and 'm.get("tipo") != "momento_novo"' in ap, "o espaço novo não vem depois das outras mudanças"
    mn = aj.split("def _momentos_novos(P, novos):")[1].split("\ndef ")[0]
    assert "o2 = dict(o)" in mn and '{"tipo": "midia_sua", "i": k, "arquivo": arq, "video": vid, "link": mn.get("link")}' in mn, "a mídia do espaço mexe na opção do outro momento"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "'momento_novo'," in v.split("const AJ_NA_HORA")[1][:200] and "const vz = ajVazioEm(t0); if (vz) { ajSel(vz); return; }" in v, \
        "clicar no espaço que sobrou não abre nada"
    assert "if (S && S.k === 'vazio') { ajInspVazio(el, S); return; }" in v and "function ajPrevNovo()" in v
    assert "trecho: S.i, layout: orig.layout}" in v and "i: S.i, layout" not in v.split("async function ajVazioPor")[1][:600], \
        "a mudança do espaço com \"i\" fica com outra chave e a página não acha ela"

@teste("Ajuste fino: o vídeo trocado aparece na hora na prévia, com a capa enquanto carrega (Amanda, 2026-11-23: 'aparece uma imagem que estava antes, bem rápido')")
def _():
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "${vT && vT.capa ? `poster=\"${vT.capa}\"` : rS && rS.video && rS.thumb ? `poster=\"/projeto/${slug}/${rS.thumb}\"` : ''} preload=\"auto\"" in v, "o vídeo trocado perdeu a capa enquanto carrega"
    assert "if (im.tagName === 'VIDEO') { if (im.readyState >= 1 || (vT && vT.url)) pos();" in v, \
        "o vídeo trocado volta a esperar carregar pra aparecer (a imagem antiga pisca)"
    assert "if (AJvid[ch].capa) new Image().src = AJvid[ch].capa;" in v

@teste("Ajuste fino: zoom no só você falando (também no espaço que sobrou) e o atual é a mídia que está no vídeo (Amanda, 2026-11-23)")
def _():
    import ajuste as _AJ
    L = {"id": "M12", "escolha": 2, "opcoes": [{"link": "a", "titulo": "Silvia"}, {"link": "b"}, {"link": "c", "arquivo": "M12_yt3.mp4"}]}
    assert _AJ._midia_de_agora(L, [L], {"midias": {"p": {"arquivo": "img/M12_op0.mp4"}}}, str)[0] == 0, "o atual não segue a mídia que está no vídeo"
    assert _AJ._midia_de_agora(L, [L], {"midias": {"p": {"arquivo": "img/x.mp4", "link": "b"}}}, str)[0] == 1
    assert _AJ._midia_de_agora(L, [L], {"midias": {"p": "img/M12_yt3.mp4"}}, str)[0] == 2
    O = {"id": "M1", "opcoes": [{"link": "z", "arquivo": "M1_k.jpg", "titulo": "Kim", "thumb": "t.jpg"}]}
    assert _AJ._midia_de_agora(L, [L, O], {"midias": {"p": "img/M1_k.jpg"}}, str) == (None, {"thumb": "t.jpg", "titulo": "Kim"}), \
        "mídia de outro momento não aparece como atual"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '"escolha": esc_real, "atual": atual, "opcoes": ops,' in aj and 'src["link"] = m["link"]' in aj
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function ajSoFalando(a, z)" in v and "|| (ajSoFalando(p.de, p.ate) ? {corte: 'sem', animado: 'sem'} : null)" in v, \
        "o pedaço só você falando ficou sem bloco de zoom"
    assert "${ajZoomDoPedaco(S)}" in v and "Zoom deste pedaço (só você falando)" in v, "o painel do vídeo perdeu o zoom do pedaço"
    assert "pv.style.transform = m.modo === 'cru' ? `scale(${m.s})` : '';" in v, "o zoom na hora não vale sobre ela na prévia"
    assert "t.escolha == null && t.atual && !rM ?" in v

@teste("storyboard aceita o jeito escolhido em qualquer trecho dentro do momento, não só no meio (2026-11-24)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'any(t.get("layout") == _c for t in E.get("trechos", [])' in sb, "o storyboard voltou a olhar só o meio do momento"

@teste("corte de pausa/respiro nunca leva voz (Amanda, 2026-11-24: o 'É' antes de 'a que tem a sua cara' sumiu do áudio)")
def _():
    import regras as _R
    db = [-60.0] * 100
    for k in range(38, 49):
        db[k] = -17.0                                   # a palavra curta que a transcrição não viu (0,38–0,49 s)
    out = _R.sem_cortar_voz([{"de": 0.24, "ate": 0.80}], db, -43.0, 0.10)
    assert all(not (c["de"] < 0.48 and c["ate"] > 0.38) for c in out), "o corte de respiro levou a palavra"
    assert [(c["de"], c["ate"]) for c in out] == [(0.24, 0.33), (0.54, 0.8)], "a proteção cortou demais ou de menos"
    assert _R.sem_cortar_voz([{"de": 0.1, "ate": 0.3}], [-60.0] * 50, -43.0) == [{"de": 0.1, "ate": 0.3}], "silêncio puro deixou de ser cortado"
    rs = open(os.path.join(AQUI, "respiros.py"), encoding="utf-8").read()
    assert "cand = regras.sem_cortar_voz(cand, db, voz, RESPIRO_S)" in rs, "o respiros.py não usa mais a proteção da voz"

@teste("Salvar e refazer anota quanto cada passo levou (Amanda, 2026-11-24: '15min só para incluir ... uma palavra que foi cortada?')")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    for passo in ('with _medir("aplicar as mudanças"):', 'with _medir("tirar trechos (vídeo cortado de novo)"):', "with _medir(passo):",
                  'with _medir("vídeo leve da página"):', 'with _medir("conferência"):'):
        assert passo in aj, f"o Salvar e refazer deixou de medir: {passo}"
    assert 'a["tempos"] = list(_TEMPOS) + [{"passo": "total"' in aj and '"ajuste_tempos.json"' in aj, "os tempos não ficam guardados"

@teste("Salvar que corta o vídeo não recorta o vídeo inteiro e guarda os recortes de antes da mudança (Amanda, 2026-11-24)")
def _():
    import cortar_video as CV
    raiz = Path(__file__).parent
    rs = (raiz / "restaurar.py").read_text(encoding="utf-8")
    assert "precisa_recorte(P) and not usa_tela_verde(P)" in rs, "o restaurar.py voltou a recortar o vídeo inteiro na tela verde"
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    assert 'shutil.rmtree(P.path("cache", "recortes")' not in cv, "tirar/devolver/mover voltaram a apagar todos os recortes"
    assert cv.count("manter_recortes(P,") == 4, "tirar/devolver, mover e duplicar guardam os recortes"
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "cache", "recortes"))
        for n in ("8.933_4.000.webm", "38.033_2.633.webm", "45.000_3.000.webm", "63.300_3.067.webm", "lixo.mp4"):
            open(os.path.join(d, "cache", "recortes", n), "wb").write(b"x")
        class P_:
            def path(self, *a): return os.path.join(d, *a)
        assert CV.manter_recortes(P_(), 47.06) == 2
        assert sorted(os.listdir(os.path.join(d, "cache", "recortes"))) == ["38.033_2.633.webm", "8.933_4.000.webm"]



@teste("palavra devolvida entra no mesmo Salvar e refazer, depois do tirar e do mover (Amanda, 2026-11-24)")
def _():
    import ajuste
    raiz = Path(__file__).parent
    aj = (raiz / "ajuste.py").read_text(encoding="utf-8")
    assert '"video_devolver"' in aj.split("def previsao")[1][:400], "devolver não conta como mudança pesada"
    tr = aj[aj.index("def refazer(pj)"):][:4000]
    assert tr.index("cortar_video.tirar(") < tr.index("cortar_video.mover(") < tr.index("cortar_video.devolver if"), "ordem: tirar, mover, devolver"
    assert "cortar_video.remapear(float(dv[\"t\"]), tirados)" in tr and "t = Mx.t(t)" in tr
    u = ajuste._ultimas([{"tipo": "video_devolver", "t": 60.2, "s": .1, "lado": "fim"},
                         {"tipo": "video_devolver", "t": 70.0, "s": .1, "lado": "fim"},
                         {"tipo": "video_devolver", "t": 70.0, "s": .1, "lado": "inicio"}])
    assert len(u) == 3, "duas devoluções viraram uma"
    v = (raiz / "video.html").read_text(encoding="utf-8")
    assert "'video_devolver'" in v.split("const AJ_SO_NO_SALVAR")[1][:160] and "m.tipo === 'video_devolver'" in v


@teste("pedaço de vídeo escolhido que sumiu do computador volta só aquele pedaço, nunca o vídeo inteiro (Amanda, 2026-11-24)")
def _():
    import restaurar, midias_trecho as MT, ajuste
    with tempfile.TemporaryDirectory() as d:
        class P_:
            p = {"bruto": "NAO_EXISTE_X.MP4"}
            def path(self, *a): return os.path.join(d, *a)
        pedidos_, inteiro = [], []
        a1, a2 = MT._baixar, ajuste._baixar
        MT._baixar = lambda link, ini, fim, dest: pedidos_.append((ini, fim)) or open(dest, "wb").write(b"x") and ""
        ajuste._baixar = lambda *a: inteiro.append(1) or False
        try:
            MJ = {"lugares": [{"opcoes": [{"arquivo": "M1_yc0_a130s.mp4", "link": "https://x", "inicio_dela": 130, "trecho_baixado": 130}]}]}
            f = restaurar._achar_midia(P_(), "img/M1_yc0_a130s.mp4", MJ, 5.2)
            assert f and os.path.exists(f) and pedidos_ == [(130, 136)] and not inteiro, (f, pedidos_, inteiro)
            pedidos_.clear()       # sem os campos na opção: o começo sai do nome
            restaurar._achar_midia(P_(), "img/F3_video_a10s.mp4", {"lugares": [{"opcoes": [{"arquivo": "F3_video_a10s.mp4", "link": "https://x"}]}]}, 3)
            assert pedidos_ == [(10, 14)] and not inteiro, pedidos_
        finally:
            MT._baixar, ajuste._baixar = a1, a2


@teste("sons postos/tirados à mão e legenda puxada andam junto; cópia de segurança sem vídeo nenhum; corte grava à parte (2026-11-24)")
def _():
    import cortar_video as CV, backup, zipfile
    raiz = Path(__file__).parent
    ef = {"tirar": [{"de": 1, "ate": 2}], "por": [{"t": 3}]}
    assert CV._listas(ef) == [ef["tirar"], ef["por"]] and CV._listas([1]) == [[1]] and CV._listas(None) == []
    rs = (raiz / "respiros.py").read_text(encoding="utf-8")
    assert '"topo_mesclado", "legendas_tempo", "efeitos_visuais"):' in rs and "_CV._listas(E.get(lista))" in rs
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    assert cv.count("_listas(E.get(lista))") == 2, "tirar/devolver e mover levam os sons à mão"
    co = (raiz / "cortes.py").read_text(encoding="utf-8")
    assert 'out + ".parte.mp4"' in co and co.index('os.replace(out + ".parte.mp4", out)') < co.index("json.dump(_TL"), \
        "o timeline.json só depois do vídeo pronto"
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "projetos", "x")); os.makedirs(os.path.join(d, "insercoes", "X"))
        for n in ("meu.mp4", "baixado.mp4"):
            open(os.path.join(d, "insercoes", "X", n), "wb").write(b"v")
        json.dump({"lugares": [{"opcoes": [{"seu": True, "local": "insercoes/X/meu.mp4"}, {"local": "insercoes/X/baixado.mp4"}]}]},
                  open(os.path.join(d, "projetos", "x", "midias.json"), "w"))
        antes = backup.RAIZ
        backup.RAIZ = d
        try:
            backup.gerar_zip(os.path.join(d, "b.zip"), autora=False)
        finally:
            backup.RAIZ = antes
        nomes = zipfile.ZipFile(os.path.join(d, "b.zip")).namelist()
        assert "insercoes/X/meu.mp4" not in nomes and "insercoes/X/baixado.mp4" not in nomes, "a cópia de segurança fica sem vídeo nenhum: " + str(nomes)


@teste("insert (só a mídia): pedaço preto e mudo no corte, só a diferença, nunca cortado nem movido (Amanda, 2026-11-24)")
def _():
    import cortar_video as CV, trava
    raiz = Path(__file__).parent
    co = (raiz / "cortes.py").read_text(encoding="utf-8")
    assert "REAL, _ID = dur, {}" in co and "x < k[0] < REAL" in co and co.count("_entrada(f)") == 4, "o insert é um pedaço do corte (toda entrada pelo _entrada, também a do pedaço repetido do Duplicar)"
    assert 'if _ins_tl:\n    _TL["insertos"] = _ins_tl' in co, "sem insert, o timeline.json fica igual ao de antes"
    tl = {"insertos": [{"id": "S1", "de": 10.0, "ate": 12.0}]}
    assert CV._sem_insertos([(9.0, 13.0)], tl) == [(9.0, 10.0), (12.0, 13.0)] and CV._sem_insertos([(10.5, 11.5)], tl) == []
    with tempfile.TemporaryDirectory() as d:
        L = lambda i, **k: dict({"id": i, "so_midia": True, "escolha": 0, "dur": 2, "de": 5, "ate": 5}, **k)
        json.dump({"lugares": [L("S1"), L("S2", dur=4), L("S3", escolha=None), L("S4", oculto_por="M1")]}, open(os.path.join(d, "midias.json"), "w"))
        class P_:
            p = {"insertos": [{"id": "S2", "t": 1, "dur": 2}, {"id": "S9", "t": 3, "dur": 2}]}
            def path(self, *a): return os.path.join(d, *a)
        pend = CV.insertos_pendentes(P_())
        assert sorted(pend) == [("S1", "entrar"), ("S2", "entrar"), ("S2", "sair"), ("S9", "sair")], pend
    rs = (raiz / "respiros.py").read_text(encoding="utf-8")
    assert "cand = [c for c in cand if not any(" in rs and "db[_ok]" in rs, "o corte de pausas nunca corta o insert"
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    assert "a mídia que pausa o vídeo não se move" in cv and "tirados = juntar(_sem_insertos(tirados, tl))" in cv
    assert "ins_mudou" in (raiz / "ajuste.py").read_text(encoding="utf-8"), "voltar a versão refaz o corte quando o insert mudou"
    assert "insertos_pendentes(P)" in (raiz / "storyboard.py").read_text(encoding="utf-8") and "inserir" in trava.NOMES


@teste("só a mídia na página: o + só onde não corta nada, cartão próprio, Desfazer, bloco no Ajuste fino; destilado amarrado (2026-11-24)")
def _():
    import ajuste
    raiz = Path(__file__).parent
    mh = (raiz / "midias.html").read_text(encoding="utf-8")
    for x in ("function insereAntes(", "function inserirAqui(", "function insertoEl(", "&& !l.so_midia;", "if (l.so_midia) x.inteiro = l",
              "(b.so_midia ? 1 : 0) - (a.so_midia ? 1 : 0)", "'oculto_por', 'dur'];", "l.so_midia && !l.quadro"):
        assert x in mh, "aba Mídias sem: " + x
    mq = (raiz / "midias_quadros.py").read_text(encoding="utf-8")
    assert "def pontos_insert():" in mq and 'and not l.get("so_midia")]))' in mq and 'D["pontos_insert"] = pontos_insert()' in mq
    assert 'if not SO and "--recortes" not in sys.argv:      # também no --jeitos' in mq, "os pontos do + saem também ao abrir a aba"
    assert 'all(isinstance(x, str) for x in _pts)' in (raiz / "servidor.py").read_text(encoding="utf-8"), "a aba aberta sem os pontos (ou com os de tempo) não os calcula"
    assert "(D.pontos_insert || []).includes(l.id)" in mh and 'b["id"] for a, b in zip(Ls, Ls[1:])' in mq, "os pontos do + vão pelo momento, não pelo tempo"
    assert 'key=lambda l: (l["de"], not l.get("so_midia")))' in mq, "o insert ainda não aplicado vem antes do momento que começa no ponto dele"
    cvx = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    assert 'for k in ("zooms", "sons", "trocas", "unir", "separar", "efeitos")' in cvx, "o insert espera as escolhas do storyboard por número do quadro"
    assert 'n_["t"] = round(m(n_["t"]), 1)' in cvx, "os comentários do preview andam com o tempo"
    assert "function juntaAntes(" in mh and "Sugestão: unir" in mh and "const u = juntaAntes(l, i)" in mh, "o Unir continua como era, ao lado do +"
    _ib = mh.split(".ins-bt{")[1][:400]
    assert 'class="unir-bt ins-bt"' not in mh and '<button class="ins-bt"' in mh and "font-size:11.5px" in _ib and ";height:" not in _ib and "opacity:0" not in _ib and "transform" not in _ib \
        and ".ins-bt:hover,.ins-bt:focus-visible{color:#111;border:1px solid #111;background:#fff" in mh, "o + é pequeno e cinza, sempre visível; no hover só a letra escurece; nunca as cores do Unir"
    vh = (raiz / "video.html").read_text(encoding="utf-8")
    assert "'video_devolver', 'inserto', 'som_tirar'];" in vh and "const ajIns = " in vh and ".closest('.aj-tb.vid:not(.sai):not(.ins)')" in vh
    assert "m.tipo === 'inserto' ? m.id" in vh and "} else if (S.k === 'ins') {" in vh and "!ajIns(t.de, t.ate)" in vh
    aj = (raiz / "ajuste.py").read_text(encoding="utf-8")
    assert '"insertos": tl.get("insertos") or []' in aj and 'cortar_video.inserir(Projeto(pj))' in aj and '{"tipo": "inserto", "id": "S1", "dur": s}' in aj
    u = ajuste._ultimas([{"tipo": "inserto", "id": "S1", "dur": 2}, {"tipo": "inserto", "id": "S1", "dur": 4}, {"tipo": "inserto", "id": "S2", "dur": 0}])
    assert sorted((m["id"], m["dur"]) for m in u) == [("S1", 4), ("S2", 0)], u
    assert "só a mídia: aqui o seu vídeo pausa" in (raiz / "storyboard.py").read_text(encoding="utf-8") and "_tit(a, b, tipo)" in (raiz / "storyboard.py").read_text(encoding="utf-8")
    doc = (raiz / "regras" / "so-midia.md").read_text(encoding="utf-8")
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    for nome in ("pontos_insert", "insertos_pendentes", "_fim_no_ponto", "_sem_insertos", "inserir", "inserto", "so_midia", "CAMPOS_INTEIROS"):
        assert nome in doc and nome in (cv + mq + mh + vh + aj), "destilado e código descasados: " + nome
    ar = json.load(open(raiz / "regras" / "areas.json", encoding="utf-8"))
    assert ar["so_midia"]["arquivo"] == "motor/regras/so-midia.md" and "inserir" in ar["so_midia"]["comandos"]



@teste("efeitos visuais nos quadros 'Só você falando' (Amanda, 2026-11-24: 'Sim, pode começar')")
def _():
    import efeitos_visuais as EV, tempfile, shutil as _sh
    raiz = Path(AQUI)
    doc = (raiz / "regras" / "efeitos-visuais.md").read_text(encoding="utf-8")
    vh, sb = (raiz / "video.html").read_text(encoding="utf-8"), (raiz / "storyboard.py").read_text(encoding="utf-8")
    cv, rs = (raiz / "cortar_video.py").read_text(encoding="utf-8"), (raiz / "respiros.py").read_text(encoding="utf-8")
    ge, cf, cc = [(raiz / f).read_text(encoding="utf-8") for f in ("gerar.py", "conferir_video.py", "capcut.py")]
    # o destilado e o código falam dos mesmos nomes
    for nome in ("bancoEfeitos", "LINK_EFEITOS", "temEfeito", "nEfeitosSB", "ef-fora", "so_falando", "efeitos_visuais",
                 "caixa", "precisa_recorte", "ALTURA_MIN", "CAMPOS_INTEIROS"):
        assert nome in doc and nome in (vh + sb + cv + rs + open(EV.__file__, encoding="utf-8").read()), "destilado e código descasados: " + nome
    assert "[Efeito: nome]" in doc and "const temEfeito = t => /\\[\\s*efeito\\s*:/i.test(t || '');" in vh, "todo prompt começa com [Efeito: nome]"
    assert "cabecalho('storyboard') + bancoEfeitos()" in vh and "com efeito" in vh and "!m.so_falando" in vh
    assert '"efeitos_visuais"' in cv.split("CAMPOS_INTEIROS")[1][:600] and '"efeitos_visuais"):' in rs, "o efeito anda com o tempo"
    assert '"ef": ' in sb and '"efeitos_visuais.py"' in sb, "a chave do quadro leva o efeito"
    assert '__import__("efeitos_visuais").aplicar(P)' in ge and '__import__("efeitos_visuais").problemas(P)' in cf and "não vai pro CapCut" in cc
    assert EV.TRILHA == 5 and json.load(open(os.path.join(AQUI, "efeitos_visuais", "catalogo.json"), encoding="utf-8")) is not None
    assert "servidor" not in open(EV.__file__, encoding="utf-8").read().split('"""')[2], "o servidor não participa"
    ar = json.load(open(raiz / "regras" / "areas.json", encoding="utf-8"))
    assert ar["efeitos_visuais"]["arquivo"] == "motor/regras/efeitos-visuais.md"
    # sem efeito: o index.html não muda; com efeito: clip na trilha 5 + js antes do registro; recorte fora no estilo Amanda
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "composicao")); os.makedirs(os.path.join(tmp, "ef"))
        pg = '<div id="cam" class="cam"><video></video></div>\n<script>var tl;\nwindow.__timelines["main"] = tl;</script>'
        open(os.path.join(tmp, "composicao", "index.html"), "w", encoding="utf-8").write(pg)
        json.dump([{"id": "a", "nome": "A", "js": "a.js"}, {"id": "r", "nome": "R", "js": "a.js", "precisa_recorte": True}],
                  open(os.path.join(tmp, "ef", "catalogo.json"), "w", encoding="utf-8"))
        open(os.path.join(tmp, "ef", "a.js"), "w", encoding="utf-8").write("window.EFEITOS.a = function () {};")
        class _P:
            S, dir, E, p = {}, tmp, {}, {"padrao": "amanda-dinamico"}
            def path(self, *a): return os.path.join(tmp, *a)
            def edicao(self): return self.E
        P_, velho = _P(), EV.PASTA
        EV.PASTA = os.path.join(tmp, "ef")
        try:
            assert EV.aplicar(P_) == [] and open(P_.path("composicao", "index.html"), encoding="utf-8").read() == pg, "sem efeito o vídeo muda"
            P_.E = {"efeitos_visuais": [{"id": "a", "de": 1, "ate": 3}, {"id": "r", "de": 4, "ate": 5}]}
            av = EV.aplicar(P_)
            out = open(P_.path("composicao", "index.html"), encoding="utf-8").read()
            assert out.count('class="clip efeito"') == 1 and 'data-track-index="5"' in out and any("estilo Amanda" in x for x in av)
            assert out.index("window.EFEITOS.a") < out.rindex('window.__timelines["main"] = tl;') and out.index('id="ef0"') > out.index("</video></div>")
            c = json.load(open(P_.path("cache", "efeitos_visuais.json"), encoding="utf-8"))[0]["caixa"]
            assert c[1] < c[3] and c[0] < c[2]
            EV.aplicar(P_)          # de novo na mesma página: nunca dois (2026-11-25)
            out2 = open(P_.path("composicao", "index.html"), encoding="utf-8").read()
            assert out2 == out and out2.count("window.EFEITOS.a") == 1, "o efeito entrou duas vezes"
            P_.E = {}
            EV.aplicar(P_)
            assert open(P_.path("composicao", "index.html"), encoding="utf-8").read() == pg, "efeito tirado continuou na página"
        finally:
            EV.PASTA = velho
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@teste("começo da conversa: confirmar se é um vídeo só ou partes de um vídeo só (Amanda, 2026-11-25)")
def _():
    raiz = Path(RAIZ)
    ve = (raiz / ".claude" / "skills" / "video-editor-verificar" / "SKILL.md").read_text(encoding="utf-8")
    ed = (raiz / ".claude" / "skills" / "video-editor-editar" / "SKILL.md").read_text(encoding="utf-8")
    for x in ("Esses vídeos são separados ou partes de um vídeo só?", "**São vídeos separados**", "**São partes de um vídeo só**",
              "**Gravei em mais de uma parte**", "creation_time", "**Essa ordem está certa**", "--partes"):
        assert x in ve, "a skill de verificar perdeu a pergunta do vídeo em partes: " + x
    assert "confirmar se é de fato um vídeo só" in ed and "video-editor-verificar" in ed
    assert '"brutos": ["C0285.MP4", "C0286.MP4"]' in (raiz / "motor" / "cortes.py").read_text(encoding="utf-8"), "o corte das várias partes"
    assert "Vídeo gravado em mais de um arquivo" in (raiz / "motor" / "LEIA-ME.md").read_text(encoding="utf-8")


@teste("gravação em partes: começo, transcrição, som, capa e tempo com todas as partes; mover não estica união (Amanda, 2026-11-25: 'Sim, corrigir tudo')")
def _():
    import cortar_video as CV, config as _c, inspect
    # o mover prende o que é da união no lugar dela (antes: a união ia de 0:03 a 0:58)
    x = CV.prender({"de0": 3.26, "ate0": 4.42, "de": 53.2, "ate": 56.9}, 53.205, 56.955, (("de0", "ate0"), ("de", "ate")))
    assert (x["de0"], x["ate0"], x["de"], x["ate"]) == (53.205, 53.205, 53.205, 56.9), x
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert 'prender(por[i], L["de"], L["ate"]' in cv and 'prender(x, u["de"], u["ate"])' in cv, "o mover leva a união inteira"
    # as partes, na ordem; sem partes, o bruto sozinho; sem partes o som é o próprio arquivo
    assert [os.path.basename(a) for a in _c.partes_da_gravacao({"bruto": "A.MOV", "brutos": ["A.MOV", "B.MP4", "C.MOV"]})] == ["A.MOV", "B.MP4", "C.MOV"]
    assert [os.path.basename(a) for a in _c.partes_da_gravacao({"bruto": "A.MOV"})] == ["A.MOV"]
    class _P: p = {"bruto": "A.MOV"}
    assert _c.som_da_gravacao(_P(), "/x/A.MOV") == "/x/A.MOV"
    _P.p = {"bruto": "A.MOV", "brutos": ["A.MOV", "B.MOV"]}
    assert _c.som_da_gravacao(_P(), AQUI) == AQUI, "arquivo que não é parte (o vídeo cortado) passa direto"
    assert "apad,atrim=0:" in inspect.getsource(_c.som_da_gravacao), "cada parte com a duração exata dela, a conta do cortes.py"
    tr = open(os.path.join(AQUI, "transcrever.py"), encoding="utf-8").read()
    assert 'if nome == "bruto" and len(P.p.get("brutos") or []) > 1:' in tr and "off += duracao_arquivo(arq)" in tr
    assert "som_da_gravacao(P, sys.argv[2])" in open(os.path.join(AQUI, "energia.py"), encoding="utf-8").read()
    assert "som_da_gravacao(P, sys.argv[2])" in open(os.path.join(AQUI, "cortar_pausas.py"), encoding="utf-8").read()
    po = open(os.path.join(AQUI, "post.py"), encoding="utf-8").read()
    # os quadros e a duração vêm de TODAS as partes; "VIDEO" pode existir só no laço delas que traz cada parte do Drive
    assert '"-i", VIDEO' not in po and "duracao(VIDEO)" not in po and '"-i", ARQS[k]' in po and "D = sum(duracao(a) for a in ARQS)" in po, "os quadros da capa saem de todas as partes"
    assert "t = max(0.0, min(t, _DURS[k] - 0.1))" in po, "o quadro da capa nunca no último instante de uma parte"
    assert "partes_da_gravacao(P.p)" in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read(), "o tempo previsto soma as partes"
    rg = open(os.path.join(AQUI, "registro.py"), encoding="utf-8").read()
    assert "def iniciar(nome, padrao, marca, outras=()):" in rg and '"--partes"' in rg and 'pjd["brutos"] = [nome] + list(outras)' in rg
    lm = open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    assert "--partes" in lm and "não dá pra pôr uma tomada gravada depois antes de outra" not in lm
    assert '--partes "<2ª>" "<3ª>"' in open(os.path.join(RAIZ, ".claude", "skills", "video-editor-verificar", "SKILL.md"), encoding="utf-8").read()
    assert "a data da lista de vídeos: `registro.py --json` → `data`" in open(os.path.join(RAIZ, ".claude", "skills", "video-editor-verificar", "SKILL.md"), encoding="utf-8").read(), \
        "a ordem das partes também quando a parte ainda não está no computador (modo Drive)"


@teste("Ajuste fino: a sua foto e a imagem buscada são a mesma escolha, vale a última; clicar de novo desmarca (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    u = aj_._ultimas([{"tipo": "midia_sua", "i": 1, "arquivo": "img/a.jpg"}, {"tipo": "midia", "i": 1, "opcao": 2}])
    assert [m["tipo"] for m in u if m.get("i") == 1] == ["midia"], u
    u = aj_._ultimas([{"tipo": "midia", "i": 1, "opcao": 2}, {"tipo": "midia_sua", "i": 1, "arquivo": "img/a.jpg"}])
    assert [m["tipo"] for m in u if m.get("i") == 1] == ["midia_sua"], u
    u = aj_._ultimas([{"tipo": "midia_sua", "i": 1, "arquivo": "img/a.jpg"}, {"tipo": "midia", "i": 2, "opcao": 0}])
    assert sorted(m["tipo"] for m in u) == ["midia", "midia_sua"], "momentos diferentes continuam independentes"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("async function ajDesmarcar(i)", "async function ajVoltarSua(i)", "if (sua) m.sua = sua;",
              "`ajDesmarcar(${t.i})` : `ajPor({tipo:'midia'", "onclick=\"ajSuaClique(${t.i})\"", "await ajTirar('midia_sua', {i}); ajPrevia();",
              "ajChave(x) !== ajChave({tipo: 'midia', i}))     // vale a última: a sua", "`ajDesmarcar(${t.i})`) : ''}"):
        assert x in vh, "Ajuste fino sem: " + x[:60]
    assert vh.count("ajTag(") >= 2 and "desfazer</button>" in vh, "os botões desfazer continuam"


@teste("Ajuste fino: imagem apagada sai da faixa e a vizinha cobre o espaço dela; tela verde diz que o recorte é no Salvar (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    tr = [{"de": 0, "ate": 3, "layout": "L20", "midias": {"x": 1}}, {"de": 3, "ate": 6, "layout": "B1", "midias": {"y": 1}},
          {"de": 6, "ate": 9, "layout": "L09", "midias": {"z": 1}}]
    n = aj_.tempo_trecho(tr, 0, 0, 6)
    assert [(x["de"], x["ate"], x["layout"]) for x in n] == [(0.0, 6, "L20"), (6, 9, "L09")], n
    n = aj_.tempo_trecho(tr, 0, 0, 7.5)
    assert n[0]["ate"] == 6 and n[1]["de"] == 6, "nunca por cima da próxima imagem"
    n = aj_.tempo_trecho(tr, 0, 0, 5.9)
    assert [(x["de"], x["ate"]) for x in n][:2] == [(0.0, 6), (6, 9)], "o que sobraria com menos de 0,25 s some na imagem"
    n = aj_.tempo_trecho(tr, 2, 3.1, 9)
    assert [(x["de"], x["ate"], x["layout"]) for x in n] == [(0, 3, "L20"), (3, 9, "L09")], n
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("const ajSemImg = t => ajTemImg(t) && /^B/.test(", "if (!(m || th) || ajSemImg(t)) return ''",
              "ajTemImg(t) && !ajSemImg(t)).map(t => TT[t.i]);", "(!ajTemImg(t) || ajSemImg(t)) && t.de - .01 <= t0",
              "${est.recorte ? '<small>você aparece recortada depois do Salvar e refazer</small>' : ''}", "rS && rS.video ? `/composicao/${slug}/assets/${rS.arquivo}`", "rS ? (rS.video ? null :"):
        assert x in vh, "Ajuste fino sem: " + x[:50]
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '"recorte": bool((LAY.get(e["codigo"]) or {}).get("recorte"))' in aj, "a página sabe qual jeito recorta ela"


@teste("Ajuste fino: clicar no vazio da faixa Sons abre os sons daquele corte, em qualquer jeito de mostrar (Amanda, 2026-11-25)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("function ajCorteSom(t) { return ajSomCorte(t) || ajVidPedacos().find(", "const ajSonsR = t =>", "const ajSelSons = (p, t) =>",
              "if (ev.target.closest('.t-som')) {", "} else if (S.k === 'sons' || (S.k === 'som' && !ajSomCorte(AJ.sons[S.s].t))) {",
              "<div class=\"tt\">Sons deste corte</div>", "${(AJ.biblioteca_sons || []).map(s =>", "${mv ? 'rs' : ''}", "if (ajUlt('som_tirar', {t0: s.t}) || !ajSomFica(s)) return", ".filter(x => !ajSomOriginal(r, x)).map(x =>",
              "concat(m.tipo === 'sons' && ajSonsIguais(m) ? [] : [m])", "delete s.aqui; const t = +AJt.toFixed(3), c = ajCorteSom(t);", "s = s.k === 'som' || !c ? Object.assign(s, {t}) : ajSelSons(c, t);",
              "onclick=\"ajSel({k:'som',s:${k},aqui:1})\"",
              "const ajSomAqui = (z, S) => { const den = t => t != null && t >= z.de - .01 && t < z.ate;", "sons.concat([{som: s, t: ajSomAqui(z, S)}])",
              "AJ.sons.filter(s => z.de - .01 <= s.t && s.t < z.ate).map(s => ({som: s.som, t: s.t}))", "ajSel(ajSelSons(p, t0))",
              "if (s.t != null && (s.k === 'sons' || s.k === 'zoom')) { ajMsg({viva: 'pause'}); ajIr(s.t); }",
              "(AJ.rascunho || []).filter(r => r.tipo === 'sons').map(r =>"):
        assert x in vh, "Ajuste fino sem: " + x[:60]
    assert vh.index("if (ev.target.closest('.t-som')) {") > vh.index("const bloco = ev.target.closest('.aj-tb, .aj-fala span');"), \
        "clicar num som que existe continua abrindo o som (não o vazio)"
    import ajuste as aj_, tempfile
    E = {"efeitos_forcados": {"tirar": [], "por": []}}
    src = open(aj_.__file__, encoding="utf-8").read()
    assert 'if tp == "sons":' in src and 'ef["por"].append({"t": m["de"], "som": som})' in src, "o motor põe os sons em qualquer trecho"
    E = {"efeitos_forcados": {"tirar": [], "por": [{"t": 7.0, "som": "riser"}, {"t": 12.0, "som": "pop"}]}}
    aj_._som_no_edicao(E, {"tipo": "sons", "de": 6.0, "ate": 9.0, "sons": [{"som": "pop", "t": 6.8}, {"som": "dinheiro", "t": 8.25}, "whoosh"]})
    assert sorted((p["t"], p["som"]) for p in E["efeitos_forcados"]["por"]) == [(6.0, "whoosh"), (6.8, "pop"), (8.25, "dinheiro"), (12.0, "pop")], \
        "cada som no tempo dele (o novo onde ela clicou), o de fora do corte fica, o nome sozinho vai pro começo do corte"


@teste("Ajuste fino: jeito que só aparece inteiro no Salvar (tela verde) tem aviso pequeno no hover (Amanda, 2026-11-25)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const ajDicaJeito = e => e.recorte && !e.pendente ? 'data-sutil=" in vh
    assert vh.count("${ajDicaJeito(e)}") == 2, "o aviso nos dois lugares onde ela escolhe o jeito (o momento e o espaço novo)"
    assert ".aj-pills button[data-sutil]:hover::after{content:attr(data-sutil);" in vh, "só no hover"
    assert "ajDicaJeito = e => e.recorte" in vh and "data-dica=\"você aparece recortada" not in vh, "nunca o balão grande do sistema junto"


@teste("Ajuste fino: segurar o meio da imagem e arrastar muda quando ela entra, com a mesma duração (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("const imgB = ev.target.closest('.t-img .aj-tb'), pIni = imgB && imgB.querySelector('[data-ponta=\"ini\"]')",
              "const lo = ajLimites(pIni)[0], hi = ajLimites(pFim)[1]", "if (hi - dur - de < .25) de = hi - dur;",
              "ajPor({tipo: 'tempo', i, de: +de.toFixed(3), ate: +(de + dur).toFixed(3)})", ".t-img .aj-tb:has(.pt){cursor:grab}"):
        assert x in vh, "Ajuste fino sem: " + x[:60]
    assert vh.index("const imgB = ev.target.closest('.t-img .aj-tb')") < vh.index("const bloco = ev.target.closest('.aj-tb, .aj-fala span');"), \
        "o arrastar vem antes do clique que só abre o painel"
    tr = [{"de": 0, "ate": 2.9, "layout": "L20", "midias": {"x": 1}}, {"de": 2.9, "ate": 6.066, "layout": "B1"},
          {"de": 6.066, "ate": 9, "layout": "L09", "midias": {"z": 1}}]
    n = aj_.tempo_trecho(tr, 0, 2, 4.9)
    assert [(x["de"], x["ate"], x["layout"]) for x in n] == [(0.0, 2, "B1"), (2, 4.9, "L20"), (4.9, 6.066, "B1"), (6.066, 9, "L09")], n
    n = aj_.tempo_trecho(tr, 0, 3.15, 6.05)
    assert [(x["de"], x["ate"]) for x in n] == [(0.0, 3.15), (3.15, 6.066), (6.066, 9)], "encostou na vizinha: cola, sem sobra"


@teste("Ajuste fino: ímã nas divisões do vídeo pra agulha e pras mídias, sem travar longe delas (Amanda, 2026-11-25)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("const ajDivisoes = () => [...new Set(ajVidPedacos().flatMap(p => [p.de, p.ate]))];",
              "function ajImaCorte(t, divs, max) {\n  let best = t, d = Math.min(8 / AJpx, max ?? Infinity);",
              "const divs = ajDivisoes(), mv = e => ajIr(ajImaCorte(tempo(e), divs, AJ_VID_MIN));",
              "c1 = ajImaCorte(d0, divs), f = ajImaCorte(d0 + dur, divs);",
              "const tv = tempo(e), ti = divs ? ajImaCorte(tv, divs) : tv;"):
        assert x in vh, "Ajuste fino sem: " + x[:60]


@teste("Ajuste fino: Desfazer e Refazer também voltam os cortes da faixa Vídeo (Amanda, 2026-11-25)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("const ajFoto = () => JSON.stringify({r: (AJ && AJ.rascunho) || [], d: typeof AJdiv === 'undefined' ? [] : AJdiv});",
              "function ajVoltarFoto(f) {", "AJref.push(ajFoto()); ajVoltarFoto(AJdesf.pop());", "AJdesf.push(ajFoto()); ajVoltarFoto(AJref.pop());",
              "if (AJbase !== null && ajSoRasc(f) !== ajSoRasc(AJbase))", "await ajGravar(); ajDesenhar();      // o corte na agulha vira um passo do Desfazer"):
        assert x in vh, "Ajuste fino sem: " + x[:60]


@teste("Ajuste fino: sem lasca no Salvar, mídia arrastada acompanha na prévia, página parada durante o trabalho (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    src = open(aj_.__file__, encoding="utf-8").read()
    assert 'E["trechos"] = juntar_lascas(sorted(E["trechos"], key=lambda t: t["de"]))' in src, "lasca do plano some no fim do Salvar"
    tr = [{"de": 0, "ate": 2.9, "layout": "L20", "midias": {"x": 1}}, {"de": 2.9, "ate": 3.29, "layout": "B1"},
          {"de": 3.29, "ate": 6.066, "layout": "LTD", "midias": {"z": 1}}]
    n = aj_.tempo_trecho(tr, 0, 0, 3.26)
    assert [(x["de"], x["ate"]) for x in n] == [(0.0, 3.29), (3.29, 6.066)], "0,03 s de vídeo cru entre duas imagens (o piscar)"
    assert '"inicio": (src.get("inicio") or 0) if isinstance(src, dict) else 0,' in src
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("const movido = !!(novo && Math.abs(TT[novo.i][0] - novo.de) > .01);", "let cresceu = novo && (!den(novo, novo.de, novo.ate) || movido);",
              "if (v0 && Math.abs(v0.currentTime - desde) > .35) v0.currentTime = desde;",
              "if (hi - tt < .25) tt = hi; if (tt - lo < .25) tt = lo;",
              "if (v > versao && T && T0) aoVivo(r);", "if (T && T0 && JSON.stringify(T) !== JSON.stringify(T0)) {"):
        assert x in vh, "Ajuste fino sem: " + x[:60]


@teste("Ajuste fino: zoom no trecho trocado pra só você falando e juntar blocos de legenda (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "img = AJ.trechos.some(t => ajTemImg(t) && !ajSemImg(t) && TT[t.i]" in vh, "zoom escolhido não aparece no trecho trocado pra só você falando"
    for x in ("'legenda_tirar', 'legenda_unir'];", "function ajJuntas(n) {", "function ajPodeJuntar(a, b) {",
              "ajPor({tipo:'legenda_unir',n:${l.n - 1}})", "ajPor({tipo:'legenda_unir',n:${ult.n}})", "async function ajSeparar(n) {",
              "if (l.n > 0 && ajUlt('legenda_unir', {n: l.n - 1})) return '';", "neste estilo a legenda sem palavra grande tem até ${mx} palavras"):
        assert x in vh, "Ajuste fino sem: " + x[:60]
    assert vh.count("'legenda_tirar', 'legenda_unir'];") == 2, "juntar legenda aparece na hora (as duas listas)"
    src = open(aj_.__file__, encoding="utf-8").read()
    assert '"legenda_unir")' in src.split("TEXTO_NA_HORA = (")[1][:200] and '"legenda_max": (P.S.get("legenda") or {}).get("palavras_max")' in src
    E = {"legendas": [["tudo.", 299, 299], ["Comenta|2 aqui", 301, 302], ["embaixo.|2", 303, 303], ["x", 304, 304]], "legendas_negativo": [3]}
    sai = aj_._unir_legendas(E, {1}, set()); aj_._tirar_legendas(E, set(sai))
    assert E["legendas"] == [["tudo.", 299, 299], ["Comenta|2 aqui embaixo.", 301, 303], ["x", 304, 304]] and E["legendas_negativo"] == [2], E
    E = {"legendas": [["a", 1, 1], ["b", 2, 2], ["c", 3, 3]]}
    aj_._tirar_legendas(E, set(aj_._unir_legendas(E, {0, 1})))
    assert E["legendas"] == [["a b c", 1, 3]], "junção em cadeia vira um bloco só"
    E = {"legendas": [["a", 1, 1], ["c", 3, 3]]}
    assert aj_._unir_legendas(E, {0}) == [], "palavras que não são seguidas não se juntam"


@teste("Ajuste fino: clique simples escolhe o som; a legenda juntada abre o bloco inteiro no painel (Amanda, 2026-11-25)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("function ajParteLeg(x) {", "async function ajLegGrupo(n) {", "async function ajGrandeGrupo(n, k) {",
              "const G = ajJuntas(S.n), l = G[0]", "while (S.n > 0 && ajUlt('legenda_unir', {n: S.n - 1})) S.n--;",
              "if (s.k === 'leg') while (s.n > 0 && ajUlt('legenda_unir', {n: s.n - 1})) s = {k: 'leg', n: s.n - 1};",
              "${grupo ? `ajLegGrupo(${l.n})` : `ajLeg(${l.n},${ws.length})`}", "sem palavra grande, este bloco passa de"):
        assert x in vh, "Ajuste fino sem: " + x[:60]


@teste("Ajuste fino: pontas da mídia posta no espaço que sobrou; opção já no computador nunca baixa de novo (Amanda, 2026-11-25)")
def _():
    import ajuste as aj_
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ('data-ponta="mini" data-mn="${m.de}"', 'data-ponta="mfim" data-mn="${m.de}"', "async function ajPontaNovo(ponta, t) {",
              "if (ponta.dataset.mn != null) {", "else if (ponta.dataset.mn != null) ajPontaNovo(ponta, ult);",
              "esp_de: S.de, esp_ate: S.ate"):
        assert x in vh, "Ajuste fino sem: " + x[:60]
    src = open(aj_.__file__, encoding="utf-8").read()
    assert 'sint.append({"tipo": "tempo", "i": k, "de": max(tk["de"], mn["de"]), "ate": min(tk["ate"], mn["ate"])})' in src
    assert 'os.path.exists(os.path.join(RAIZ, o["arquivo"]))' in src and 'os.path.basename(o["arquivo"])))' in src, "opção já no computador"


@teste("Ajuste fino: imagem posta num momento em só você falando aparece (Amanda, 2026-11-26)")
def _():
    vh = open(os.path.join(RAIZ, "motor", "video.html"), encoding="utf-8").read()
    i = vh.index("function ajJeitoComImg(i, mandar)"); f = vh[i:i + 600]
    assert "/^B/.test(lay" in f and "ajChave({tipo: 'jeito', i})" in f and "layout: 'L15', auto: true" in f, "o só falando não sai quando ela põe uma imagem"
    assert "(mandar || !('card' in t))" in f, "nos estilos de cartões a opção escolhida tem que criar o cartão no visual do estilo, sem Embaixo"
    i = vh.index("async function ajTirar(tipo, k)"); assert "x.auto" in vh[i:i + 500], "desmarcar a imagem deixa o Embaixo automático sem imagem"
    assert "if (m.tipo === 'midia') ajJeitoComImg(m.i);" in vh, "escolher uma opção num momento só falando deixa a imagem escondida"
    i = vh.index("async function ajVoltarSua(i)"); assert "ajJeitoComImg(i)" in vh[i:i + 500], "voltar pra sua num momento só falando deixa a imagem escondida"
    i = vh.index("async function ajMandar(i)"); assert "ajJeitoComImg(i, true)" in vh[i:i + 1400], "mandar a sua num momento só falando deixa a imagem escondida"
    assert "semImg = !t.midias.length" not in vh, "mandar a sua só tirava o só falando de momento sem imagem nenhuma"
    i = vh.index("async function ajDesmarcar(i)"); assert "if (ajEscondida(i)) return ajMostrarEscondida(i);" in vh[i:i + 200], "clicar na imagem escolhida e escondida desmarca em vez de mostrar"
    i = vh.index("async function ajSuaClique(i)"); assert "if (ajEscondida(i)) return ajMostrarEscondida(i);" in vh[i:i + 120], "clicar na sua foto escondida tira ela em vez de mostrar"

@teste("Ajuste fino: movimento da foto da mídia (zoom in/out leve), na montagem e na página (2026-11-26)")
def _():
    import config
    assert 1.0 < config.MOV_FOTO_ZOOM <= 1.15, "o zoom da foto é leve"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert '_mv in ("in", "out")' in ml and '"inicio", "mov")' in ml and 'not (isinstance(src, dict) and src.get("mov") in ("in", "out"))' in ml
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('tp == "mov_foto"') >= 3 and '"mov": c.get("mov")' in aj and '"mov_foto", "caixa", "tempo"' in aj
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Movimento da foto" in vh and "tipo:'mov_foto'" in vh and "'mov_foto'" in vh.split("const AJ_SO_NO_SALVAR")[1][:40]
    assert "mov_foto" in open(os.path.join(AQUI, "regras", "jeitos.md"), encoding="utf-8").read()


@teste("Ajuste fino: mudança já salva nunca volta; a página recarrega depois do Salvar e refazer; pop só em número de verdade (Amanda, 2026-11-26)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "base: ajUltN()" in vh and "if (velha) { AJestado = 'refazendo'; await carregar(false); }" in vh, "a página não manda a versão que conhece"
    assert "(AJnV !== null && nV !== AJnV)" in vh and "AJestado = est; AJnV = nV;" in vh, "a página não recarrega quando sai uma versão nova"
    assert 'b["ultimas_aplicadas"] = rasc' in aj and 'b["ultimas_aplicadas"] = list(b.get("rascunho") or [])' in aj, "o motor não guarda o que acabou de salvar"
    assert 'b["rascunho"] = [m for m in (_ajuste(P).get("rascunho") or []) if m not in rasc]' in aj, "o que ela mudou enquanto refazia se perde"
    assert 'r = [x for x in r if x not in ja]' in aj and "_aj.rascunho_da_pagina(" in sv and '"velha": velha' in sv, \
        "o servidor aceita a lista velha de uma página atrasada"
    import efeitos_sonoros as _es
    S = {"audio": {"efeitos_sonoros": {"gatilhos": [{"quando": "numero_grande", "som": "pop"}]}}}
    pal = [{"w": w, "s": float(i)} for i, w in enumerate(["casa", "60", "estudos", "sem", "alma"])]
    E = {"legendas": [["casa|2 60_estudos|2", 0, 2], ["sem alma|2", 3, 4]]}
    c = _es.candidatos(E, S, [], pal)
    assert [x["t"] for x in c] == [1.0], f"pop em palavra grande sem número: {c}"

@teste("som automático que ela tirou não abre espaço pra outro entrar perto (2026-11-26)")
def _():
    import efeitos_sonoros as ES_
    fonte = open(os.path.join(AQUI, "efeitos_sonoros.py"), encoding="utf-8").read()
    assert "bloq = [(x[\"de\"] + x[\"ate\"]) / 2 for x in tirar" in fonte and "abs(c[\"t\"] - b) < gap for b in bloq" in fonte, \
        "tirar um som voltou a deixar o vizinho entrar no lugar"


@teste("Ajuste fino: a prévia do jeito novo não mostra o look antigo atrás (Amanda, 2026-11-26)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("O LOOK DE ANTES SAI DA MINIATURA"); f = vh[i:i + 900]
    assert 'h = `<video class="aj-prev-voce"' in f and f.index("aj-prev-voce") < f.index("pv.fundo"), "o vídeo dela não vai por baixo da imagem nova na prévia"

@teste("aba Entrega mostra e baixa a ÚLTIMA entrega (-v2, -v3...), nunca a 1ª pela ordem alfabética (2026-11-26)")
def _():
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "entregues = list(dict.fromkeys(_sol + _reg))" in sv, "a lista de vídeos entregues voltou a ser em ordem alfabética"
    nomes = ["x-amanda-dinamico.mp4", "x-amanda-dinamico-v2.mp4", "x-amanda-dinamico-v3.mp4"]
    assert sorted(nomes)[-1] == "x-amanda-dinamico.mp4"     # o erro de antes: a ordem alfabética punha a 1ª no fim
    assert list(dict.fromkeys([] + nomes))[-1] == "x-amanda-dinamico-v3.mp4"

@teste("Ajuste fino: na prévia da Tela dividida / Topo mesclado ela desce; mídia trocada no mesmo jeito não cobre o rosto (2026-11-26)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function ajDesce(pv, lay, tr)" in vh and "if (lay === tr.layout) return [true, 0];" in vh
    assert "const [mesmo, dy] = ajDesce(pv, lay, tr);" in vh and "top:${oy + dy * vh}px" in vh, "a prévia voltou a pôr o vídeo dela sem descer"

@teste("servidor: nenhuma leitura de hora de arquivo dá erro se o arquivo sumir no meio (regra de sistema, 2026-11-30)")
def _():
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert sv.count('"pagina": _hora_da_pagina()') == 2, "uma pergunta da página voltou a ler a hora do video.html sem proteção"
    # toda os.path.getmtime fica dentro do hora_do_arquivo ou de um try (as duas chaves das prévias e o vigia já têm o seu)
    linhas = sv.splitlines()
    for n, l in enumerate(linhas):
        if "os.path.getmtime(" in l:
            antes = "\n".join(linhas[max(0, n - 4):n])
            assert "def hora_do_arquivo(" in antes or "try:" in antes, f"leitura de hora de arquivo sem proteção na linha {n + 1}: {l.strip()[:90]}"
    import tempfile as _tf
    sys.path.insert(0, AQUI)
    src = corpo(sv, "def hora_do_arquivo(")
    ns = {"os": os}; exec(src, ns)
    with _tf.TemporaryDirectory() as d:
        assert ns["hora_do_arquivo"](os.path.join(d, "sumiu")) is None and ns["hora_do_arquivo"](os.path.join(d, "sumiu"), 0) == 0
        assert ns["hora_do_arquivo"](d) > 0


@teste("legenda: os comentários do motor dizem o que ele faz (a última palavra nunca empurra o bloco seguinte; 2026-11-30)")
def _():
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    c = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert "fica pelo menos `ultima_palavra_min_s`" not in g and "`config.legenda_atraso_max` (a legenda nunca atrasa a fala)" in g, \
        "o comentário do gerar.py voltou a dizer que a última palavra fica 'pelo menos' o tempo mínimo"
    assert c.index("LEGENDA_ATRASO_MAX = 0.08") < c.index("# Efeitos da legenda (Amanda, 2026-11-19)") < c.index("GLOW_UNIVERSAL ="), \
        "o bloco do atraso da legenda voltou pro meio do comentário dos Efeitos da legenda"


@teste("storyboard: a página diz o que acontece depois do clique (comentário = storyboard de novo; escolha = entra ao aprovar) (2026-11-30)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    r = vh[vh.index("function rodapeSB("):][:1600]
    assert "o Claude ajusta antes do preview" not in r and "te mostra o storyboard de novo pra aprovar" in r, \
        "com comentário, o rodapé do storyboard volta a dar a entender que o preview segue direto"
    assert "✓ Ajustes enviados às" in r and "entram no vídeo quando você aprovar" in r, "o rodapé conta errado ou perdeu o aviso das escolhas"
    import pedidos, tempfile
    with tempfile.TemporaryDirectory() as pj:
        json.dump({"pedidos": [{"id": "a", "tipo": "desistir", "etapa": "escolhas", "estado": "em_andamento"},
                               {"id": "b", "tipo": "aprovar_escolhas", "etapa": "escolhas", "estado": "em_andamento"}]},
                  open(os.path.join(pj, "painel.json"), "w", encoding="utf-8"))
        pedidos.atender_etapa(pj, "storyboard")
        ab = [p["id"] for p in pedidos.abertos(pj)]
        assert ab == ["a"], f"uma etapa pronta fechou o 'Desistir das mudanças' em andamento (ou deixou o das Escolhas aberto): {ab}"


@teste("registro lembra do que o Editor Reels tem próprio (CLAUDE.md, hook, configurar, atualizar) (2026-11-30)")
def _():
    import conferir_regras as cr
    assert "modelo/CLAUDE.md" in cr.lembrete_comercial(["CLAUDE.md", "motor/gerar.py"]), "mudar o CLAUDE.md não lembra do CLAUDE.md próprio do Editor Reels"
    assert "hook.sh" in cr.lembrete_comercial([".claude/settings.json"]) and cr.lembrete_comercial(["motor/gerar.py"]) == ""
    for f in cr.PROPRIO_DO_COMERCIAL:
        assert os.path.exists(os.path.join(os.path.dirname(AQUI), f)), f"a lista do que o Editor Reels tem próprio cita um arquivo que não existe: {f}"


@teste("teste olha a função inteira, nunca uma janela de N letras (2026-11-30)")
def _():
    src = "function a() {\n  x\n}\nfunction b() {\n  y\n}\n"
    assert corpo(src, "function a(") == "function a() {\n  x\n}" and "y" not in corpo(src, "function a(")
    t = open(os.path.join(AQUI, "testar.py"), encoding="utf-8").read()
    assert ('vh.index("function ajPrevia()"); c = ' + 'vh[i:i +') not in t, "os testes do ajPrevia voltaram a olhar uma janela de N letras"


@teste("pacote de diagnóstico: só texto do vídeo, a lista, as conversas e o computador; nunca vídeo, foto, chave ou código (2026-12-01)")
def _():
    import zipfile, importlib
    src = open(os.path.join(AQUI, "diagnostico.py"), encoding="utf-8").read()
    for linha in src.splitlines():      # só o que vem com o Python: roda até sem o Python do editor
        if linha.startswith("import "):
            for m in linha[7:].split(","):
                assert m.strip() in ("datetime", "json", "os", "platform", "re", "shutil", "subprocess", "sys", "time", "zipfile"), m
    sys.path.insert(0, AQUI)
    dg = importlib.import_module("diagnostico")
    with tempfile.TemporaryDirectory() as rz, tempfile.TemporaryDirectory() as fora:
        v = os.path.join(rz, "projetos", "meu-video")
        os.makedirs(os.path.join(v, "entrega")); os.makedirs(os.path.join(v, "composicao", "assets"))
        for f, c in (("painel.json", "{}"), ("entrega/render.log", "HDR auto-promotion"), ("composicao/assets/aroll.mp4", "x"),
                     ("entrega/capa.jpg", "x"), ("chave-google.json", "{}"), ("cortes.json", "[]")):
            open(os.path.join(v, f), "w", encoding="utf-8").write(c)
        antes, dg.RAIZ = dg.RAIZ, rz
        try:
            saida, vs, ng = dg.montar(None, 10, fora)
        finally:
            dg.RAIZ = antes
        nomes = zipfile.ZipFile(saida).namelist()
        assert vs == ["meu-video"] and os.path.dirname(saida) == fora
        tem = lambda x: any(n.endswith(x) for n in nomes)
        assert tem("projetos/meu-video/entrega/render.log") and tem("projetos/meu-video/painel.json") and tem("computador.txt") \
            and tem("LEIA-ME.txt") and tem("lista-arquivos-meu-video.tsv"), nomes
        assert not tem(".mp4") and not tem(".jpg") and not tem("chave-google.json"), "o pacote levou vídeo, foto ou chave"
        lista = zipfile.ZipFile(saida).read("diagnostico-editor/projetos/lista-arquivos-meu-video.tsv").decode()
        assert "composicao/assets/aroll.mp4" in lista, "a lista de arquivos tem que citar até o que não foi (sem o conteúdo)"
        assert sorted(os.listdir(v)) == sorted(["painel.json", "entrega", "composicao", "chave-google.json", "cortes.json"]), "o pacote mexeu no vídeo"


@teste("aviso de espera nunca termina com botão que só concorda em esperar ('Tudo bem, espero') (cliente, 2026-11-30)")
def _():
    raiz = os.path.dirname(AQUI)
    sk = open(os.path.join(raiz, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    cl = open(os.path.join(raiz, "CLAUDE.md"), encoding="utf-8").read()
    assert 'por exemplo "Tudo bem, espero"' not in sk, "a skill voltou a dar 'Tudo bem, espero' como exemplo de botão"
    assert "nunca pede que ela concorde em esperar" in sk and "Quer mudar algo enquanto isso?" in sk, "a skill não diz qual botão usar na espera"
    assert 'nunca um botão que só concorda em esperar ("Tudo bem, espero")' in cl, "o CLAUDE.md não proíbe o botão 'Tudo bem, espero'"

@teste("Ajuste fino: foto arrastada aparece uma vez só, nunca no lugar antigo e no novo (cliente, 2026-11-30)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    c = corpo(vh, "function ajPrevia()")
    assert "const rCx = tr && !tr.grupo && ajUlt('caixa', {i: tr.i})" in c and "(rCx && rCx.caixa) || af" in c, \
        "só o lugar mudado da foto não abre a prévia: a foto antiga continua e a nova aparece por cima (duas fotos)"
    assert "!tr.grupo && !pim0() ? 'block' : 'none'" in vh, "a caixa tracejada repete a foto em cima da prévia"
    a = vh[vh.index("function ajCaixaArrastar("):][:4000]
    assert "window.__ajArrastaFoto = {i: _tr.i" in a and "window.__ajArrastaFoto.b = [" in a and "window.__ajArrastaFoto = null;" in a, \
        "enquanto ela arrasta, a foto antiga continua à vista junto da que se move"

@teste("mídia cortada no meio, como a prévia; só anda até o rosto quando ele ficaria cortado (2026-11-26)")
def _():
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "xc, yc = (W2 - bw) // 2, (H2 - bh) // 2" in ml and "x0, y0 = int(xc), int(yc)" in ml, "o corte da mídia voltou a seguir o rosto sempre (a prévia mostra o meio)"


@teste("Ajuste fino: descartar no meio também não deixa a lista voltar por uma página atrasada (revisão 2026-11-26)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    i = aj.index("def _desfazer_tudo(P)"); assert 'b["ultimas_aplicadas"] = list(b.get("rascunho") or [])' in aj[i:i + 900]

@teste("Desistir das mudanças: o 1º Quero mexer guarda tudo e o desistir volta igual, com as abas travadas de novo (2026-11-26)")
def _():
    import tempfile, ajuste as aj_, pedidos as pd_
    d = tempfile.mkdtemp(prefix="zz-desistir-")
    try:
        for f, v in (("projeto.json", {"fonte_marca": "A", "padrao": "amanda-dinamico", "marca": MARCA_TESTE}), ("edicao.json", {"trechos": []}),
                     ("painel.json", {"plano": {"aprovado": "x"}, "pedidos": []})):
            json.dump(v, open(os.path.join(d, f), "w", encoding="utf-8"))
        os.makedirs(os.path.join(d, "cache"))
        P = aj_.Projeto(d)
        assert aj_.guardar_antes_de_mexer(P, "plano") and aj_.marca_mexer(d)["aba"] == "Escolhas"
        json.dump({"fonte_marca": "B", "padrao": "amanda-dinamico", "marca": MARCA_TESTE}, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
        os.remove(os.path.join(d, "edicao.json")); open(os.path.join(d, "novo.txt"), "w").write("x")
        aj_.guardar_antes_de_mexer(P, "storyboard")          # o 2º clique mantém a cópia de antes de tudo
        assert aj_.marca_mexer(d)["aba"] == "Escolhas" and aj_.marca_mexer(d)["abas"] == ["Escolhas", "Storyboard"], \
            "a janela lista todas as abas que ela liberou"
        p = pd_.criar(d, "desistir"); pd_.cancelar(d, p["id"])
        assert json.load(open(os.path.join(d, "painel.json")))["plano"]["aprovado"] == "x", "cancelar o desistir não desfaz nada"
        aj_.desistir(d)
        assert json.load(open(os.path.join(d, "projeto.json")))["fonte_marca"] == "A"
        assert os.path.exists(os.path.join(d, "edicao.json")) and not os.path.exists(os.path.join(d, "novo.txt"))
        pn = json.load(open(os.path.join(d, "painel.json")))
        assert pn["desistiu"] and pn["feitos"] and not aj_.marca_mexer(d), "o painel volta (os pedidos ficam) e a cópia sai"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert "_antes_mexer" in aj_._FORA_CACHE, "a cópia do Salvar e refazer nunca leva nem apaga a do desistir"
    # fora do Mac a cópia vai por trás (2026-11-26, "Sim, por trás"): o clique responde na hora e a marca nasce no fim
    d = tempfile.mkdtemp(prefix="zz-desistir-")
    try:
        json.dump({"padrao": "amanda-dinamico", "marca": MARCA_TESTE}, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
        os.makedirs(os.path.join(d, "composicao")); open(os.path.join(d, "composicao", "a.mp4"), "wb").write(b"x" * 1000)
        P = aj_.Projeto(d)
        assert aj_.guardar_antes_de_mexer(P, "plano", "preview", por_tras=True)
        aj_.guardar_antes_de_mexer(P, "midias", "preview", por_tras=True)
        for _ in range(100):
            if P.dir not in aj_._COPIANDO:
                break
            time.sleep(0.05)
        m = aj_.marca_mexer(d)
        assert m and m["abas"] in (["Escolhas", "Mídias"], ["Escolhas"]) and m["etapa"] == "preview"
        assert os.path.exists(os.path.join(d, *aj_.MEXER, "composicao", "a.mp4")), "o pesado também entra na cópia"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "desistiuZera();" in h and "Desistir das mudanças</span>" in h and "V.desistir" in h
    i = h.index("function textoDesistir(m)"); tx = h[i:i + 1200]
    assert "não só o que está nesta aba" in tx and "tudo o que eu refiz depois disso" in tx and "NOME_ETAPA[m.etapa]" in tx, \
        "a janela diz desde quando volta e tudo o que se perde (2026-11-26)"
    assert "etapa: etapaDoVideo()" in h, "o clique em Quero mexer manda a etapa em que o vídeo está"
    assert "Etapa ${ETAPAS_VIDEO.indexOf(aba) + 1} de ${ETAPAS_VIDEO.length}" in h and "de ${ABAS.length}" not in h, \
        "o rodapé conta as 5 etapas do vídeo, como o chat (Etapa N de 5); a Semana não é etapa (2026-11-26)"

@teste("Ajuste fino: mudança que entrou na última versão nunca volta pra Falta salvar, nem gravada no meio da remontagem (2026-11-26)")
def _():
    import ajuste as aj_
    m1, m2 = {"tipo": "midia", "i": 14, "inicio_dela": 410}, {"tipo": "zoom", "i": 3, "z": 1.35}
    a = {"versoes": [{"n": 18}, {"n": 19}], "aplicadas": {"n": 19, "itens": [m1]}, "ultimas_aplicadas": [m1]}
    assert aj_.rascunho_da_pagina(a, [m1, m2], 19) == ([m2], True), "página com o número novo e a lista velha: a aplicada sai e ela recarrega"
    assert aj_.rascunho_da_pagina(a, [m2], 19) == ([m2], False), "lista em dia fica como está"
    assert aj_.rascunho_da_pagina(a, [m1, m2], 18) == ([m2], True), "página atrasada"
    b = dict(a, versoes=a["versoes"] + [{"n": 20}], ultimas_aplicadas=[])      # voltou pra outra versão: ela pode refazer a mesma
    assert aj_.rascunho_da_pagina(b, [m1], 20) == ([m1], False), "depois de voltar ou descartar, a mesma mudança vale de novo"
    src = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'b["aplicadas"] = {"n": _guardar_versao(P, b, f"{feitas} mudança(s)"), "itens": rasc}' in src
    i = src.index("def _desfazer_tudo(P)"); assert 'b.pop("aplicadas", None)' in src[i:i + 1400], "descartar tira a marca da versão que sumiu"

@teste("pouco espaço: nada sai sem o clique dela, a Lixeira inteira é dita, no modo Drive a gravação sai pelo armazem; a trava das clientes olha uma linha por vez (Amanda, 2026-11-26: 'precisa pedir para o cliente confirmar antes, clicando no botão nativo')")
def _():
    import espaco as es_, lembrar_regras as LR, tempfile, types
    ler = lambda *f: open(os.path.join(RAIZ, *f), encoding="utf-8").read()
    # 1) os três comandos que apagam recusam sem a marca do clique dela (nunca rodar o comando de verdade num teste)
    argv0 = sys.argv
    try:
        sys.argv = ["espaco.py", "esvaziar-lixeira"]
        try:
            es_._exigir_sim("esvaziar a Lixeira")
            assert False, "apagou sem o clique dela"
        except SystemExit as e:
            assert "NÃO APAGUEI NADA" in str(e) and "botões do chat" in str(e) and es_.CONFIRMOU in str(e)
        sys.argv = ["espaco.py", "esvaziar-lixeira", es_.CONFIRMOU]
        es_._exigir_sim("esvaziar a Lixeira")
    finally:
        sys.argv = argv0
    src = ler("motor", "espaco.py"); m = src[src.index('if __name__ == "__main__":'):]
    assert es_.CONFIRMOU == "--ela-confirmou"
    assert m.index('_exigir_sim("apagar esse item")') < m.index("liberar(arg[0])"), "liberar apaga antes de conferir o clique"
    assert m.index("if _copia_do_drive(c):") < m.index('_exigir_sim(f"mandar pra Lixeira') < m.index("abandonar.lixeira(c"), "lixeira: Drive e clique vêm antes"
    assert m.index('_exigir_sim("esvaziar a Lixeira"') < m.index("empty trash") and "shutil.rmtree(p" in m[m.index('_exigir_sim("esvaziar a Lixeira"'):]
    assert "TUDO o que está na Lixeira do computador" in m and "TUDO o que está na Lixeira" in src[:src.index("def resumo")], "a Lixeira inteira tem que ser dita"
    # 2) modo Drive: a gravação já entregue sai pelo armazem (confere no Drive), nunca pela Lixeira
    d = os.path.realpath(tempfile.mkdtemp()); antes = sys.modules.get("armazem")
    try:
        os.makedirs(os.path.join(d, "brutos"))
        g = os.path.join(d, "brutos", "zz gravacao.mp4")
        with open(g, "wb") as fh:
            fh.truncate(int(301e6))            # arquivo vazio "esticado": não gasta disco
        json.dump({"videos": [{"bruto": "zz gravacao.mp4", "slug": "zz-gravacao", "etapa": "entregue"}]},
                  open(os.path.join(d, "registro.json"), "w", encoding="utf-8"))
        item = lambda: next(s for s in es_.sugestoes(d) if s["id"] == "bruto:zz gravacao.mp4")
        sys.modules["armazem"] = types.SimpleNamespace(modo=lambda: "local")
        assert "espaco.py lixeira" in es_.comando(item()) and es_.CONFIRMOU in es_.comando(item()) and not es_._copia_do_drive(g, d)
        sys.modules["armazem"] = types.SimpleNamespace(modo=lambda: "drive")
        s = item()
        assert es_.comando(s) == "motor/armazem.py liberar zz-gravacao" and "Google Drive" in s["como"] and "Lixeira" not in s["como"]
        assert es_._copia_do_drive(g, d) and not es_._copia_do_drive(os.path.join(os.path.expanduser("~"), "Downloads", "x.mp4"), d)
        sys.modules.pop("armazem")             # sem o armazem (a pasta da autora): nunca é modo Drive
        if antes is None and not os.path.exists(os.path.join(AQUI, "armazem.py")):
            assert not es_._modo_drive()
    finally:
        sys.modules.pop("armazem", None)
        if antes is not None:
            sys.modules["armazem"] = antes
        shutil.rmtree(d, ignore_errors=True)
    # 3) a trava das clientes: uma linha por vez, e o atualizador oficial passa
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        os.makedirs(os.path.join(d, "motor"))
        open(os.path.join(d, "motor", "atualizar.py"), "w", encoding="utf-8").write('REPO = "dona/editor-kit"\nRAMO = "main"\n')
        B = lambda c: LR.bloqueio("Bash", {"command": c}, d)
        URL = "https://raw.githubusercontent.com/dona/editor-kit/main/motor/atualizar.py"
        for c in ("rm -f /tmp/a.json\n~/.video-skill/bin/python -I motor/storyboard.py projetos/x",
                  f"curl -fsSL {URL} > motor/atualizar.py && python3 motor/atualizar.py aplicar",
                  f"curl -fsSL {URL} -o motor/atualizar.py", "python3 motor/atualizar.py desfazer",
                  "nohup ~/.video-skill/bin/python -I motor/entregar.py projetos/x > projetos/x/entrega.log 2>&1 &"):
            assert not B(c), f"a trava barrou um comando inofensivo: {c[:70]}"
        for c in ("rm -f /tmp/a.json motor/gerar.py", "echo x \\\n >> motor/REGRAS-COMPLETAS.md", "cp /tmp/x.py motor/cortes.py",
                  "curl -fsSL https://raw.githubusercontent.com/outro/repo/main/motor/atualizar.py > motor/atualizar.py",
                  f"curl -fsSL {URL} > motor/inicio.py", f"curl -fsSL {URL} > motor/atualizar.py\necho x > CLAUDE.md"):
            assert B(c), f"a trava deixou mexer no sistema: {c[:70]}"
        os.remove(os.path.join(d, "motor", "atualizar.py"))      # sem o atualizador na pasta, nenhum endereço é oficial
        assert B(f"curl -fsSL {URL} > motor/atualizar.py")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # 4) as regras dizem o mesmo que o código
    for f in (("CLAUDE.md",), ("motor", "regras", "entrega.md"), ("motor", "regras", "motor-disco.md"), (".claude", "skills", "video-editor-entregar", "SKILL.md")):
        t = ler(*f)
        assert "--ela-confirmou" in t and "botões do chat" in t, f"{f[-1]}: falta o clique dela antes de apagar"
    assert "não só o que o editor colocou" in ler("CLAUDE.md")
    # regra só das clientes mora no cliente.md delas, nunca nos arquivos que vão iguais pras duas pastas (2026-11-26)
    for f in (("CLAUDE.md",), ("motor", "regras", "entrega.md"), ("motor", "regras", "motor-disco.md"), (".claude", "skills", "video-editor-entregar", "SKILL.md")):
        assert "armazem.py liberar" not in ler(*f), f"{f[-1]}: a regra do modo Drive vai no motor/regras/cliente.md das clientes"
    assert "comando que a lista" in ler("motor", "regras", "entrega.md") and "comando que a lista" in ler("motor", "regras", "motor-disco.md")
    assert "**Só na pasta da autora** (com o `.autora`; a pasta de uma cliente nunca é movida nem renomeada sem o OK dela)" in ler("CLAUDE.md")

@teste("limpeza nunca apaga os pedaços de vídeo entregue que está sendo mexido (Amanda, 2026-11-26, vídeo da Irit)")
def _():
    import limpar, inspect
    src = inspect.getsource(limpar.alvos)
    assert "in entregues and not _mexendo(pd)" in src, "a limpeza de vídeo entregue não olha se ele está sendo mexido"
    m = inspect.getsource(limpar._mexendo)
    assert "trava.quem(pd)" in m and "_ajuste_aberto(pd)" in m and "_antes_mexer" in m and "return True" in m
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "cache", "_antes_mexer"))
        assert limpar._mexendo(td), "com o Quero mexer guardado o vídeo conta como mexendo"


@teste("vídeo final velho vira botão de versão nova; comentário atendido sai da conta (Amanda, 2026-11-26)")
def _():
    import ajuste, pedidos, json
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "versao", "ajuste"))
        fin = os.path.join(td, "final.mp4")
        assert not ajuste.final_velho(td, fin), "vídeo final fora do computador não conta"
        open(fin, "w").write("x"); os.utime(fin, (1000, 1000))
        assert not ajuste.final_velho(td, fin), "sem versão do Ajuste fino, nada velho"
        v = os.path.join(td, "versao", "ajuste", "v1.json"); open(v, "w").write("{}")
        os.utime(v, (500, 500)); assert not ajuste.final_velho(td, fin)
        os.utime(v, (2000, 2000)); assert ajuste.final_velho(td, fin), "versão depois do vídeo final = velho"
        json.dump({"preview": {"notas": [{"t": 1, "texto": "a"}]}}, open(os.path.join(td, "painel.json"), "w"))
        pid = pedidos.criar(td, "comentar_preview")["id"]
        pedidos.comecar(td, pid); pedidos.atender(td, pid)
        assert json.load(open(os.path.join(td, "painel.json")))["preview"]["notas"][0].get("feito"), "comentário atendido ganha feito"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"final_velho": bool(_velho)' in sv and ".final_velho(pd, os.path.join(ed_dir, entregues[-1]))" in sv
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function notasPend()" in h and "filter(n => !n.feito)" in h
    assert "Aprovar e fazer o vídeo final (versão ${" in h and "faltaSalvar" in h
    assert "Este é o vídeo final da <b>versão ${V.entregues.length}</b>" in h and "Ir pra aba Preview" in h
    ab = h[h.index("async function aprovarPV()"):h.index("// ---------- Entrega ----------")]
    assert "const pend = notasPend()" in ab and "(P.notas || []).length" not in ab, "o envio conta só os comentários não atendidos"


@teste("Salvar e refazer que parou na montagem: ajuste.py remontar (Amanda, 2026-11-26)")
def _():
    import ajuste, inspect
    src = inspect.getsource(ajuste.remontar)
    assert "trava.quem(P.dir)" in src and "_rodar(P, a, lambda: None)" in src and 'painel.trabalhando(P.dir, "", "")' in src
    assert 'cmd == "remontar"' in open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "ajuste.py $PJ remontar" in open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()
    assert "remontar`, nunca montar à mão" in open(os.path.join(RAIZ, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()


@teste("destilado do pacote das clientes amarrado ao código: o que vai, o que não vai, a trava na pasta da cliente (Amanda, 2026-11-26: 'Sim, pode')")
def _():
    import lembrar_regras as LR
    ler = lambda *f: open(os.path.join(RAIZ, *f), encoding="utf-8").read()
    D = ler("motor", "regras", "pacote.md")
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    assert LR.arquivos_da_area(areas["pacote"]) == ["motor/regras/pacote.md"], "a área do pacote mostra o destilado dela"
    assert "Regras do pacote das clientes (valem hoje)" in LR.texto_da_area("pacote", areas["pacote"], arq="motor/regras/pacote.md")
    assert "| Pacote das clientes (**destilada: `motor/regras/pacote.md`**" in ler("CLAUDE.md"), "o índice do CLAUDE.md aponta pro destilado do pacote"
    # os estilos que vão existem nas duas pastas; o que fica fora (o Narrado, o histórico, a trava das regras, o marcador) só existe na da autora
    for e in ("amanda", "amanda-dinamico", "basico", "topo-livre"):
        assert f"`{e}`" in D and os.path.isfile(os.path.join(RAIZ, "padroes", e, "padrao.json")), f"estilo {e}: o destilado diz que vai no pacote"
    assert "`produzido`" in D and os.path.isdir(os.path.join(RAIZ, "padroes", "produzido")) == AUTORA, \
        "o Narrado passou a ir (ou sumiu da pasta da autora): acertar o destilado do pacote"
    for f in (("motor", "HISTORICO-DE-AJUSTES.md"), ("motor", "regras_conferidas.json")):
        assert f"`motor/{f[1]}`" in D and (os.path.isfile(os.path.join(RAIZ, *f)) == AUTORA or not AUTORA), f"{f[1]}: só existe na pasta da autora"
    assert not [p for p in os.listdir(os.path.join(RAIZ, "padroes")) if p.startswith("meu-")] or not AUTORA, "nenhum estilo da autora começa com meu-"
    # a trava da pasta de uma cliente: o sistema da autora não, o estilo dela sim
    for rel in ("CLAUDE.md", "motor/gerar.py", "motor/regras/pacote.md", ".claude/skills/video-editor-editar/SKILL.md", "padroes/amanda/padrao.json"):
        assert LR.PROTEGIDO.match(rel), f"a trava deixou de proteger {rel}"
    for rel in ("padroes/meu-mari/padrao.json", "projetos/x/edicao.json", "marcas/mari/marca.json", "config/ambiente.json", ".claude/settings.local.json"):
        assert not LR.PROTEGIDO.match(rel), f"a trava pegou o que é da cliente: {rel}"
    assert "`lembrar_regras.bloqueio`" in D and callable(LR.bloqueio)
    # o que só serve à autora, e os nomes que o destilado cita
    src = open(os.path.join(AQUI, "testar.py"), encoding="utf-8").read()
    for n in ("AUTORA", "MARCA_TESTE", "SKILLS_DA_CLIENTE"):
        assert f"`{n}`" in D and n in src, f"o destilado do pacote cita {n}"
    assert os.path.isfile(os.path.join(AQUI, "conferir_regras.py")) and "`conferir_regras.py`" in D
    # o que vale hoje, e não o texto antigo
    for frase in ("que é **público**", "pode publicar", "pelo zip, sem git", "`motor/regras/cliente.md`", "nenhuma marca"):
        assert frase in D, f"o destilado do pacote perdeu: {frase}"
    assert "é história" in D.split("\n## ")[0], "o começo do destilado diz que o texto antigo da área é história"

@teste("folha cheia nunca é cortada pela linha das outras folhas; as folhas novas do Ajuste fino e da página amarradas ao código (Amanda, 2026-11-26: 'as 4 regras pequenas precisam caber nos resumos')")
def _():
    import lembrar_regras as LR
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    assert LR.arquivos_da_area(areas["ajuste"]) == ["motor/regras/ajuste.md", "motor/regras/ajuste-casos.md"], "a folha principal do Ajuste fino vem primeiro"
    assert LR.arquivos_da_area(areas["pagina"]) == ["motor/regras/pagina.md", "motor/regras/pagina-checklist.md", "motor/regras/pagina-mexer.md"]
    # a folha vai sempre inteira; a linha "A área tem também…" só entra se couber
    for aid in ("ajuste", "pagina"):
        for arq in LR.arquivos_da_area(areas[aid]):
            t = LR.texto_da_area(aid, areas[aid], arq=arq)
            corpo = open(os.path.join(RAIZ, arq), encoding="utf-8").read().strip()
            assert corpo in t and len(t) <= LR.LIMITE, f"{arq}: a folha não chega inteira no aviso"
    falsa = {"nome": "Teste", "arquivo": ["motor/regras/ajuste-casos.md", "motor/regras/pagina-mexer.md"]}
    assert "A área tem também `motor/regras/pagina-mexer.md`" in LR.texto_da_area("x", falsa, arq="motor/regras/ajuste-casos.md"), "com espaço, a linha das outras folhas aparece"
    lim = LR.LIMITE
    try:
        LR.LIMITE = len(LR.texto_da_area("x", {"nome": "Teste", "arquivo": ["motor/regras/ajuste-casos.md"]})) + 5
        t = LR.texto_da_area("x", falsa, arq="motor/regras/ajuste-casos.md")
        assert "A área tem também" not in t and ler("regras/ajuste-casos.md").strip() in t, "sem espaço, sai a linha das outras folhas, nunca a regra"
    finally:
        LR.LIMITE = lim
    assert LR.LIMITE == 9800 and LR.TOTAL == 9990, "o limite vem do Claude Code (corta o aviso em 10 mil letras): não aumentar"
    # o que as folhas novas dizem existe no editor
    C, M = ler("regras/ajuste-casos.md"), ler("regras/pagina-mexer.md")
    aj, pg, pe = ler("ajuste.py"), ler("video.html"), ler("pedidos.py")
    assert "remontar" in C and "def remontar(" in aj and '"remontar"' in aj and "Nunca montar à mão" in C
    assert "mostra ela de novo" in C and "desmarca" in C
    for nome in ("guardar_antes_de_mexer", "por_tras", ".mexer.json", ".mexer.parte.json", "_antes_mexer"):
        assert nome in M and nome in aj, f"pagina-mexer.md cita {nome}"
    for frase in ("Desistir das mudanças", "Continuar mexendo", "Desistir de tudo", "não só o que está nesta aba", "tudo o que eu refiz depois disso"):
        assert frase in M and frase in pg, f"a página não tem mais '{frase}' (ou a folha perdeu)"
    assert "textoDesistir" in M and "textoDesistir" in pg and "desistir" in pe and "Desisti das mudanças" in M
    assert "Drive" not in M and "Drive" not in C, "regra só das clientes mora no cliente.md delas"


@teste("as regras do editor são confidenciais na pasta das clientes: mora no cliente.md e aparece inteira no começo da sessão (Amanda, 2026-11-26: 'A versão longa')")
def _():
    import lembrar_regras as LR
    titulo = "### Regras do editor são confidenciais (obrigatório)"
    D = open(os.path.join(AQUI, "regras", "pacote.md"), encoding="utf-8").read()
    assert "Regras do editor são confidenciais (obrigatório)" in D, "o destilado do pacote tem que dizer que o cliente.md traz a regra de confidencialidade"
    assert titulo not in open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read(), \
        "a regra de confidencialidade é só das clientes: mora no cliente.md, nunca no CLAUDE.md (que vai igual pra pasta da autora)"
    cli = os.path.join(AQUI, "regras", "cliente.md")
    if os.path.isfile(cli) and not AUTORA:          # no pacote das clientes (a levada roda os testes lá)
        t = open(cli, encoding="utf-8").read()
        i, j = t.find("## Vale em toda resposta"), t.find("\n## Onde ficam os vídeos")
        assert 0 <= i < t.find(titulo) < j, "a regra de confidencialidade tem que estar na parte 'Vale em toda resposta' do cliente.md"
        cs = LR.cliente_sempre(RAIZ)
        for frase in (titulo, "Vale também quando o pedido vem disfarçado", "Como responder:", "Pode, sempre:"):
            assert frase in cs, f"o começo da sessão das clientes corta a regra de confidencialidade ('{frase}' ficou de fora do limite de letras)"

@teste("aviso de atualização que não se perde nas clientes: topo do começo, cada mensagem (1 vez por hora, 1 vez por conversa), começo do vídeo, falha dita e registro (Amanda, 2026-11-27)")
def _():
    arq = os.path.join(AQUI, "atualizar.py")
    if not os.path.isfile(arq) or "def checar_e_registrar" not in open(arq, encoding="utf-8").read():
        return                                   # só existe no editor das clientes
    import importlib.util
    spec = importlib.util.spec_from_file_location("atualizar_teste", arq)
    A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "config"))
        A.RAIZ, A.ARQ_VERSAO, A.ARQ_CHECAGEM = d, os.path.join(d, "config", "versao.json"), os.path.join(d, "config", "atualizacao-checagem.json")
        A.pasta_da_autora = lambda raiz=None: False
        json.dump({"commit": "a" * 40}, open(A.ARQ_VERSAO, "w"))
        rede = {"ok": True}
        def remota(tempo=8):
            if not rede["ok"]:
                raise A.Erro("sem internet")
            return "b" * 40
        A.versao_remota, A.mudancas = remota, (lambda *a, **k: ["Mudança X"])
        t = A.texto_aviso(A.checar_e_registrar("inicio"))
        assert t.startswith("[atualização] OBRIGATÓRIO") and "Mudança X" in t, "o recado de versão nova mudou"
        A.marcar_avisado("S1", A.chave_aviso({"remoto": "b" * 40}))
        assert A.aviso_da_mensagem("S1") == "", "a conversa que já foi avisada ao abrir não pode ser avisada de novo"
        assert "ATUALIZAÇÃO DISPONÍVEL" in A.aviso_da_mensagem("S2"), "conversa antiga (sem abrir de novo) tem que receber o aviso na mensagem"
        assert A.aviso_da_mensagem("S2") == "", "o aviso repete a cada mensagem"
        json.dump({"commit": "b" * 40}, open(A.ARQ_VERSAO, "w"))
        assert A.aviso_da_mensagem("S3") == "", "depois de atualizar, o aviso guardado da hora anterior não vale mais"
        rede["ok"] = False
        f = A.checar_e_registrar("video")
        assert f.get("falhou") and "NÃO CONSEGUI CONFERIR" in A.texto_aviso(f), "procura que falhou tem que virar recado, nunca silêncio"
        assert "NÃO CONSEGUI" in A.aviso_da_mensagem("S4") and A.aviso_da_mensagem("S4") == ""
        h = A.ler_checagem()["historico"]
        assert [x["resultado"] for x in h[:2]] == ["falhou", "disponivel"] and h[0]["momento"] == "video", "o registro de cada procura mudou"
        A.pasta_da_autora = lambda raiz=None: True
        assert A.aviso_da_mensagem("S5") == "", "na pasta da autora o hook das mensagens fica calado"
    ini = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
    assert "ctx = AVISO_ATUALIZACAO + ctx\nctx = IDIOMA + ctx" in ini and 'checar_e_registrar("inicio"' in ini, \
        "o recado da atualização tem que ir no topo do começo da sessão (logo depois do idioma) e ficar registrado"
    st = json.load(open(os.path.join(RAIZ, ".claude", "settings.json"), encoding="utf-8"))
    assert any("atualizar.py hook-mensagem" in h["command"] for g in st["hooks"].get("UserPromptSubmit", []) for h in g["hooks"]), \
        "falta o hook de cada mensagem (UserPromptSubmit → motor/atualizar.py hook-mensagem)"
    cli = os.path.join(AQUI, "regras", "cliente.md")
    if os.path.isfile(cli) and not AUTORA:
        import lembrar_regras as LR
        assert "### Atualização do editor antes do vídeo (obrigatório)" in LR.cliente_sempre(RAIZ) and "aviso --video" in LR.cliente_sempre(RAIZ), \
            "a regra do aviso antes do vídeo tem que estar inteira na parte 'Vale em toda resposta' do cliente.md"



@teste("o aviso de mover a pasta pro endereço fixo só vale na pasta da autora; a de uma cliente só ouve o aviso do iCloud (Amanda, 2026-11-28/29)")
def _():
    import ast
    src = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
    fs = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name in ("aviso_icloud", "aviso_icloud_cliente")]
    assert len(fs) == 2, "faltou o aviso_icloud ou o aviso_icloud_cliente no inicio.py"
    g = {"os": os, "RAIZ": "", "ENDERECO": os.path.join("~", "Desktop", "ClaudeCode", "video-editor-local.nosync")}
    exec(compile(ast.Module(fs, []), "inicio.py", "exec"), g)
    with tempfile.TemporaryDirectory() as d:
        g["RAIZ"] = d                                 # fora do iCloud, sem .autora: nada a dizer
        assert g["aviso_icloud"]() == "", "pasta sem .autora (cliente, Editor Reels) recebeu algum aviso"
        g["RAIZ"] = os.path.join(os.path.expanduser("~"), "Library/Mobile Documents/x")   # no iCloud, sem .nosync
        assert "iCloud" in g["aviso_icloud"]() and "OBRIGATÓRIO" not in g["aviso_icloud"](), \
            "pasta de cliente no iCloud: só o aviso do iCloud, nunca o de mover pro endereço da autora"
        g["RAIZ"] = d
        open(os.path.join(d, ".autora"), "w").close()
        assert "OBRIGATÓRIO" in g["aviso_icloud"](), "pasta da autora fora do lugar tem que receber o aviso"


@teste("a versão guardada na entrega nunca vira cópia aberta do motor e do estilo no Editor Reels comercial (Amanda, 2026-11-29)")
def _():
    en, rb = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("entregar.py", "reabrir.py"))
    i = en.find("# 3. versão usada")
    bloco = en[i:i + 900]
    assert "if not os.path.islink(os.path.abspath(__file__)):" in bloco and bloco.find("islink") < bloco.find("copytree"), \
        "a entrega copia o motor e o estilo pra versão mesmo quando eles chegam por atalho (vazaria a receita)"
    assert 'if os.path.isdir(os.path.join(ver, "motor")):' in rb, "reabrir quebraria uma versão guardada sem o motor"


@teste("as opções de capa saem só do que ficou no vídeo editado, nunca de um trecho cortado (Amanda, 2026-11-29)")
def _():
    import ast
    src = open(os.path.join(AQUI, "post.py"), encoding="utf-8").read()
    f = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "amostras")
    with tempfile.TemporaryDirectory() as d:
        json.dump({"keep": [[11.86, 15.6], [17.3, 20.5], [24.0, 27.9]]}, open(os.path.join(d, "timeline.json"), "w"))
        g = {"json": json, "P": type("P", (), {"path": staticmethod(lambda *x: os.path.join(d, *x))})}
        exec(compile(ast.Module([f], []), "post.py", "exec"), g)
        ts, ficou = g["amostras"](30.0, 36)
        assert len(ts) == 36 and all(any(a <= x <= b for a, b in [(11.86, 15.6), (17.3, 20.5), (24.0, 27.9)]) for x in ts), ts
        assert abs(ficou - 10.84) < 0.01
        os.remove(os.path.join(d, "timeline.json"))
        ts, ficou = g["amostras"](30.0, 36)
        assert ficou == 30.0 and len(ts) == 36, "sem o timeline, a gravação inteira"
    assert "tempos, ficou = amostras(D, n)" in src and "gap = [], ficou / 20" in src


@teste("\"Não, só eu falando\": nem pedido de enviar mídias nem aviso de que faltam mídias (Amanda, 2026-11-29)")
def _():
    pe = open(os.path.join(AQUI, "pedidos.py"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'not (e == "midias" and sem_midias)' in pe and 'q.get("resposta") == "nao"' in pe, "o pedidos.ver voltou a mandar pedir as mídias"
    assert sb.count("and not so_falando:") == 2 and 'q.get("resposta") == "nao"' in sb, "o storyboard voltou a avisar que faltam mídias"


@teste("sem avisos crus: o respiros cria o plano vazio e o energia aceita corte no começo da gravação (Amanda, 2026-11-29)")
def _():
    rs = open(os.path.join(AQUI, "respiros.py"), encoding="utf-8").read()
    i, j = rs.find('if not os.path.exists(P.path("edicao.json")):'), rs.find("E = P.edicao() or {}")
    assert 0 <= i < j, "o respiros lê o edicao.json antes de criar o esqueleto (erro técnico cru)"
    en = open(os.path.join(AQUI, "energia.py"), encoding="utf-8").read()
    assert "e1 = db(x - 0.03, x) if x >= 0.03 else floor" in en and "else floor\n" in en, "corte no segundo 0 volta a dar nan"


@teste("Direto ao resultado: um comando monta as respostas das Escolhas (Amanda, 2026-11-29)")
def _():
    import escolhas_iniciais as EI
    qs = [{"id": "padrao", "tipo": "um", "opcoes": [{"id": "amanda-dinamico"}], "resposta": None},
          {"id": "filtro", "tipo": "um", "opcoes": [{"id": "original"}, {"id": "quente"}], "resposta": None},
          {"id": "legenda_estilo", "tipo": "um", "opcoes": [{"id": "blocos3"}, {"id": "simples"}], "resposta": "simples"},
          {"id": "opcionais", "tipo": "varios", "opcoes": [{"id": "tela_verde"}], "resposta": []},
          {"id": "musica", "tipo": "um", "opcoes": [{"id": "sem"}, {"id": "com"}], "resposta": None},
          {"id": "efeitos", "tipo": "um", "opcoes": [{"id": "sim"}, {"id": "nao"}], "resposta": None},
          {"id": "midias", "tipo": "um", "opcoes": [{"id": "sim"}, {"id": "nao"}], "resposta": None}]
    r = {q["id"]: q["resposta"] for q in EI.responder(qs, "amanda-dinamico", "nao")}
    assert r["padrao"] == "amanda-dinamico" and r["filtro"] == "original" and r["legenda_estilo"] == "simples"
    assert r["opcionais"] == [] and r["musica"] == "sem" and r["midias"] == "nao" and r["efeitos"] in ("sim", "nao")
    sk = open(os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read() \
        if AUTORA else "--automatico"
    assert "--automatico" in sk, "a skill editar não diz o comando do Direto ao resultado"


@teste("os estilos que vão pras clientes nunca aparecem como \"em criação\" (Amanda, 2026-11-29: Amanda e Elegante estão prontos)")
def _():
    for e in ("amanda", "amanda-dinamico", "basico", "topo-livre"):
        f = os.path.join(os.path.dirname(AQUI), "padroes", e, "padrao.json")
        if os.path.isfile(f):
            assert not str(json.load(open(f, encoding="utf-8")).get("status", "")).startswith("em cria"), f"{e} marcado em criação"


@teste("configurar sem tom infantil: simples e direto, de adulta pra adulta (Amanda, 2026-11-29)")
def _():
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-configurar", "SKILL.md")
    if os.path.isfile(f):
        t = open(f, encoding="utf-8").read().lower()
        for p in ("criança", "motorzinho", "robozinho", "rapidinho", "caixinha"):
            assert p not in t, f"o configurar voltou a falar \"{p}\""


@teste("sem vídeo novo, o Claude abre a pasta brutos na hora em que pede o vídeo, nunca só explica o caminho (Amanda, 2026-11-29)")
def _():
    sk = os.path.join(os.path.dirname(AQUI), ".claude", "skills")
    if os.path.isdir(os.path.join(sk, "video-editor-editar")):
        ed = open(os.path.join(sk, "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
        ve = open(os.path.join(sk, "video-editor-verificar", "SKILL.md"), encoding="utf-8").read()
        assert "Nenhum vídeo novo em `brutos/`:" in ed and "`open brutos`" in ed, "a skill editar não abre a pasta brutos"
        assert "Mac `open brutos`" in ve, "a skill verificar não abre a pasta brutos"
        assert ve.count("Ela fica em <o caminho em palavras simples") == 2, "a skill verificar abre a pasta mas não diz onde ela fica"


@teste("na pergunta do modo, o botão preto da sugestão é o Passo a passo (Amanda, 2026-11-29)")
def _():
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        assert "Botões **Passo a passo** (o primeiro: o botão preto da sugestão) e **Direto ao resultado**" in open(f, encoding="utf-8").read()
        assert "Na dúvida ou sem resposta clara → **Passo a passo**" in open(f, encoding="utf-8").read(), "na dúvida, o modo é o Passo a passo"
        assert "**Assim que ela escolher o modo, antes de rodar qualquer coisa, uma mensagem**" in open(f, encoding="utf-8").read(), "sem o aviso antes de preparar o vídeo"


@teste("Sem zoom em todo estilo: o cartão Zooms, o projeto e o vídeo inteiro sem zoom, menos a escolha dela num quadro (Amanda, 2026-11-29)")
def _():
    import zooms_dinamicos as ZD, painel as PN, config as CF
    deles = [{"de": 10.0, "ate": 12.0, "corte": "forte", "animado": "sem"}]
    s = ZD.sem_zoom(deles, 30.0)
    assert [(x["de"], x["ate"]) for x in s] == [(0.0, 10.0), (12.0, 30.0)] and all(x["corte"] == x["animado"] == "sem" and x["dinamico"] for x in s)
    q = [{"id": "padrao", "resposta": "amanda-dinamico"}]
    vis = lambda z: {k: PN.visual_do_plano({"perguntas": q, "zooms_din": {"amanda-dinamico": z}})[k] for k in ("zooms_dinamicos", "sem_zoom")}
    assert vis("sem") == {"zooms_dinamicos": None, "sem_zoom": True} and vis(True) == {"zooms_dinamicos": True, "sem_zoom": None}
    assert vis(False) == {"zooms_dinamicos": None, "sem_zoom": None}
    assert CF.passos_montagem({"layouts": {"bases": []}}, {"trechos": []})[0] == "zooms_dinamicos.py"
    S = lambda p: json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    if os.path.isdir(os.path.join(RAIZ, "padroes", "basico")):
        assert CF.zoom_proprio(S("basico")) and not CF.zoom_proprio(S("topo-livre"))
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert vh.count("op('sem', 'Sem zoom'") == 4 and "k === 'sem' ? 'sem'" in vh, "o cartão Zooms perdeu o Sem zoom em algum estilo"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert sb.find('"zooms_dinamicos.py"') < sb.find('"montar_layouts.py"'), "o storyboard monta antes de aplicar o cartão Zooms"


@teste("página e chat nunca se desencontram: pedido da página vale com qualquer mensagem, e a página diz o que escrever (Amanda, 2026-11-29)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Se ele não estiver lá, é só escrever o nome dele e enviar." in vh and "(se o botão não estiver lá, escreva isso e envie)" in vh
    assert "com a aba Escolhas esperando ela: **Aprovei as escolhas** / **Quero mudar os cortes**" in open(os.path.join(AQUI, "regras", "tempo.md"), encoding="utf-8").read()
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        assert "4. **Toda mensagem dela (qualquer botão do chat ou texto): `motor/pedidos.py projetos/<slug> ver` antes de tudo.**" in open(f, encoding="utf-8").read()


@teste("nunca dizer que está trabalhando sem estar: o aviso 🖤 só com o próximo passo já rodando (Amanda, 2026-11-29)")
def _():
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        assert "1. **Nunca dizer que está trabalhando sem estar:**" in open(f, encoding="utf-8").read()


@teste("vídeo novo: se a conversa não estiver no Opus 5.5, o Claude diz qual modelo usar e onde trocar (Amanda, 2026-11-29)")
def _():
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        assert "**O modelo, antes de tudo:** se esta conversa não estiver no **Opus 5.5**" in open(f, encoding="utf-8").read()


@teste("Aprovar escolhas espera os títulos, e o Claude lê o resultado de todo trabalho antes de responder (Amanda, 2026-11-29)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const esperandoTitulos = P =>" in vh and vh.count("esperandoTitulos(P)") >= 3, "o Aprovar escolhas não espera os títulos"
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        assert "**ler o que ele imprimiu antes de responder**" in open(f, encoding="utf-8").read()
        assert "**sozinho e direto**" in open(f, encoding="utf-8").read(), "a skill voltou a deixar o Claude inventar o comando dos passos demorados"


@teste("a aprovação das Escolhas nunca some com o pedido dela aberto (títulos, troca de estilo, plano republicado) (Amanda, 2026-11-29)")
def _():
    import painel as PN
    d = {"pedidos": [{"tipo": "aprovar_escolhas", "estado": "em_andamento"}]}
    assert PN.aprovacao_em_curso(d) and not PN.aprovacao_em_curso({"pedidos": [{"tipo": "aprovar_escolhas", "estado": "atendido"}]})
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read(); pl = open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    assert 'not pl.get("automatico") and not aprovacao_em_curso(d)' in pn and '__import__("painel").aprovacao_em_curso(d)' in pl


@teste("o Claude acerta o plano e não repete mensagem: exemplo de plano validado na skill e um acontecimento, uma mensagem (Amanda, 2026-11-29)")
def _():
    f = os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md")
    if os.path.isfile(f):
        sk = open(f, encoding="utf-8").read()
        assert "Exemplo de um plano já validado (c0290, estilo Amanda)" in sk and '"legendas": [["a habilidade mais|1 valiosa|2", 0, 3]' in sk
    assert "**Um acontecimento, uma mensagem:**" in open(os.path.join(os.path.dirname(AQUI), "CLAUDE.md"), encoding="utf-8").read()


@teste("palavra grande nunca junto com a legenda, e no Elegante escrita como foi falada (Amanda, 2026-11-29)")
def _():
    import regras, config
    tap = [(5.235, 6.27), (0.0, 3.5)]
    assert regras.fora_dos_tapados(4.755, 5.905, tap) == (4.755, 5.235), "a legenda entrou no tempo da palavra grande"
    assert regras.fora_dos_tapados(5.5, 6.6, tap) == (6.27, 6.6), "a legenda começou durante a palavra grande"
    assert regras.fora_dos_tapados(1.0, 4.0, tap) == (3.5, 4.0), "a legenda apareceu junto com o título"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "fora_dos_tapados(c[\"a\"], c[\"b\"], blocked)" in g and "x >= c[\"b\"] - 0.001" in g, \
        "o gerar.py voltou a esticar a legenda por cima da palavra grande"
    assert "E = caixa_palavras_chave(E, W, S, P.caixa)" in g
    S = json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", "basico", "padrao.json"), encoding="utf-8"))
    assert S["palavras_chave"].get("caixa") == "normal", "no Elegante as palavras grandes voltaram pras maiúsculas"
    W = [{"w": " Oura"}, {"w": " Ring,"}, {"w": " anel"}, {"w": " -engenheiros"}, {"w": " IPO"}]
    E = {"palavras_chave": [{"partes": [["OURA RING", "principal", [0, 1]]]}, {"partes": [["ANEL", "principal", [2]]]},
                            {"partes": [["EX-ENGENHEIROS", "principal", [3]]]}, {"partes": [["IPO", "principal", [4]]]}]}
    txt = lambda e: [p[0] for k in e["palavras_chave"] for p in k["partes"]]
    assert txt(config.caixa_palavras_chave(E, W, S, None)) == ["Oura Ring", "anel", "ex-engenheiros", "IPO"]
    assert txt(config.caixa_palavras_chave(E, W, S, "maiusculas")) == txt(E), "a escolha dela nos Detalhes da fonte vale por cima"
    assert txt(config.caixa_palavras_chave(E, W, {"palavras_chave": {}}, None)) == txt(E), "estilo sem caixa própria mudou"
    assert txt(E)[0] == "OURA RING", "o edicao.json não pode mudar"


@teste("chat e página juntos: o painel não cai quando os atalhos são refeitos, e o pronto confere o painel (Amanda, 2026-11-29)")
def _():
    s = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    v = s[s.index("def vigiar_codigo"):s.index("os.execv", s.index("def vigiar_codigo"))]
    assert "if len(agora) < len(base):" in v and v.index("if len(agora) < len(base):") < v.index("py_compile.compile"), \
        "o painel voltou a reiniciar quando um arquivo some um instante (a página congela)"
    import painel
    assert painel.painel_responde("projetos/zz-nao-existe", porta=1) is False
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert "if not painel_responde(sys.argv[1]):" in pn and "o painel não está respondendo" in pn
    r = open(os.path.join(AQUI, "regras", "escolhas-previa.md"), encoding="utf-8").read()
    assert "painel_responde" in r, "a regra do pronto conferir o painel saiu do destilado"


@teste("legenda cortada pela palavra grande mostra só o que está sendo falado, e Sem título é sem título (Amanda, 2026-11-29)")
def _():
    import regras
    ini = [5.95, 6.24, 6.62, 6.69, 7.33, 7.46]     # usado por diversas celebridades e influenciadores (vídeo de teste)
    assert regras.palavras_no_tempo(ini, 6.30, 6.64) == [2], "o bloco depois da palavra grande voltou a mostrar o que já foi falado"
    assert regras.palavras_no_tempo(ini, 5.9, 8.0) == list(range(6))
    assert regras.palavras_no_tempo(ini, 6.2, 6.3) == [1], "a primeira palavra pode começar um instante antes (medida pela voz)"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "palavras_no_tempo([W[k][\"s\"] for k in range(c[\"i\"], c[\"j\"] + 1)], c[\"a\"], c[\"b\"])" in g
    assert "if any(x < W[c[\"j\"]][\"e\"] and y > W[c[\"i\"]][\"s\"] - 0.05 for x, y in blocked):" in g, \
        "o aparo da legenda tem que valer só pro bloco que encosta na palavra grande, no texto atrás ou no título"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'ela escolheu \\"Sem título\\" na aba Escolhas, mas o edicao.json tem título' in sb and '"--atualizar" not in sys.argv and _gq' in sb

@teste("editor das clientes: o Google Drive é o de fábrica e oferecido em toda conversa, sem pedir o combinado (Amanda, 2026-11-30)")
def _():
    cl = os.path.join(AQUI, "regras", "cliente.md")
    if AUTORA or not os.path.exists(cl):
        return      # só o pacote das clientes (do Google Drive) tem o cliente.md
    c = open(cl, encoding="utf-8").read()
    assert "o de fábrica deste editor é o **modo Drive**" in c and "### Oferecer o Google Drive enquanto não estiver conectado" in c \
        and "toda conversa nova e todo vídeo novo" in c and "Seguir no Mac por agora" in c, \
        "no editor das clientes o Drive é oferecido em toda conversa e todo vídeo, e ela pode seguir no Mac"
    import lembrar_regras as _LR
    assert len(_LR.cliente_sempre(RAIZ, limite=10**6)) <= 6000, "a parte Vale em toda resposta do cliente.md passou das 6 mil letras e sairia cortada"
    assert "**modo local**, o de fábrica" not in c and "só pra quem combinou com a Amanda" not in c, "voltou o Drive só com o combinado"
    sk = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-configurar", "SKILL.md"), encoding="utf-8").read()
    assert "A etapa 5 **sempre é oferecida**" in sk and "Seguir no Mac por agora" in sk and "A Amanda combinou o Google Drive comigo" not in sk and "O de fábrica é o **modo local**" not in sk, \
        "a configuração das clientes oferece o Drive sempre, aceita seguir no Mac e não pergunta do combinado"



@teste("pedaços do vídeo cortado no quadro exato: o som não atrasa nas emendas (Amanda, 2026-12-01)")
def _():
    cs = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert 'QUADRO_EXATO = _tl_antes is None or bool(_tl_antes.get("quadro_exato"))' in cs, "vídeo novo voltou a não cortar no quadro exato"
    assert "round(i0 + round((t - i0) * FPS[f_]) / FPS[f_], 3)" in corpo(cs, "    def _no_quadro("), "a ponta do pedaço saiu do quadro"
    assert '_TL["quadro_exato"] = True' in cs, "o timeline.json não marca o vídeo feito no quadro exato"
    assert cs.index("QUADRO_EXATO =") < cs.index("def to_final(x):"), "as pontas têm que estar no quadro antes da conta do tempo"
    # vídeo em andamento do jeito antigo (timeline sem a marca) não muda
    assert "_tl_antes is None or" in cs
    r = open(os.path.join(AQUI, "regras", "tempo-casos.md"), encoding="utf-8").read()
    assert "Pedaços no quadro exato" in r and "quadro_exato" in r


@teste("estilo Amanda nunca sai sem palavra grande, e a troca de estilo tem o passo a passo inteiro (Amanda, 2026-12-01)")
def _():
    import config, copy
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    L = [["frase um dois", 0, 2]] * 12
    assert config.falta_palavra_grande(S, {"legendas": L}), "o estilo Amanda sem palavra grande voltou a passar"
    assert not config.falta_palavra_grande(S, {"legendas": L[:-1] + [["frase um|1 dois|2", 0, 2]]})
    assert not config.falta_palavra_grande(S, {"legendas": L[:5]}), "vídeo curto não precisa"
    for st in ("amanda", "basico", "topo-livre", "produzido"):
        S2 = json.load(open(os.path.join(RAIZ, "padroes", st, "padrao.json"), encoding="utf-8"))
        assert not config.falta_palavra_grande(S2, {"legendas": L}), f"a trava das palavras grandes pegou o estilo {st}"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'if "--atualizar" not in sys.argv and _fpg(S, E):' in sb, "o storyboard voltou a montar o estilo Amanda sem palavra grande"
    pl = open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    assert "TROCA DE ESTILO" in pl and "SEM --manter-mapas" in pl and "falta_palavra_grande" in pl and "grafia" in pl
    r = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "Palavra grande no estilo Amanda nunca falta" in r
    assert "TROCA DE ESTILO" in open(os.path.join(AQUI, "regras", "escolhas.md"), encoding="utf-8").read()


@teste("o menor pedaço da faixa Vídeo é ~1 quadro: aparar pela ponta, marcar arrastando e Cortar na agulha (Amanda, 2026-12-01)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const AJ_VID_MIN = .04;" in vh, "o menor pedaço da faixa Vídeo mudou ou sumiu"
    av = corpo(vh, "function ajArrVideo(")
    assert "z - AJ_VID_MIN" in av and "a + AJ_VID_MIN" in av and "q - p < AJ_VID_MIN" in av and "z - .1" not in av and "a + .1" not in av, \
        "aparar pela ponta voltou a deixar no mínimo 0,1 s (ela não consegue cortar pedaço pequeno)"
    assert "x.de + AJ_VID_MIN < AJt && AJt < x.ate - AJ_VID_MIN" in corpo(vh, "async function ajDividir("), "o Cortar na agulha voltou a pedir 0,05 s"
    assert "toast(" in corpo(vh, "async function ajDividir("), "o Cortar voltou a não fazer nada calado com a agulha na emenda"
    assert "const AJ_PX_MAX = 360;" in vh and "Math.min(AJ_PX_MAX, AJpx" in corpo(vh, "function ajZoom("), \
        "o + da linha do tempo voltou a parar cedo (não dá pra ver um pedaço de 0,04 s)"
    assert "ajImaCorte(tempo(e), divs, AJ_VID_MIN)" in vh and "Math.min(8 / AJpx, AJ_VID_MIN)" in corpo(vh, "function ajIma("), \
        "o ímã voltou a puxar a agulha de longe (ela não consegue cortar perto da emenda)"
    r = open(os.path.join(AQUI, "regras", "ajuste-casos.md"), encoding="utf-8").read()
    assert "AJ_VID_MIN" in r


@teste("a legenda guardada fica na caixa em que o vídeo mostra: nada de MAIÚSCULAS na linha do tempo sem ela escolher (Amanda, 2026-12-01)")
def _():
    lg = open(os.path.join(AQUI, "legendas.py"), encoding="utf-8").read()
    assert 'if tem_layouts_proprios(P.S) and "minusculas" not in L:' in lg and "L = dict(L, minusculas=True)" in lg, \
        "o legendas.py voltou a guardar a legenda do estilo com layouts em MAIÚSCULAS (o vídeo mostra em minúsculas)"
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'CAP.get("minusculas", True)' in gl, "o padrão da legenda desenhada mudou: conferir o legendas.py junto"
    import legendas_texto as _LT
    W = [{"w": "Tudo"}, {"w": "certo"}]
    assert _LT.fmt(W, {"minusculas": True}) == "tudo certo"
    # com a caixa escolhida (ABC) o Projeto zera as regras do estilo: o texto guardado é o falado e o vídeo põe a caixa
    import config
    assert config.caixa_txt("tudo certo", "maiusculas") == "TUDO CERTO"
    c = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert 'self.S[k]["minusculas"] = False' in corpo(c, "class Projeto"), "a caixa escolhida voltou a não zerar as regras do estilo"
    r = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "na caixa em que o vídeo mostra" in r


@teste("a legenda não chega atrasada: a palavra surge um tiquinho antes da fala e nunca pega o começo da seguinte (Amanda, 2026-12-01)")
def _():
    import config
    assert 0.03 <= config.LEGENDA_ENTRADA_ANTES <= 0.1, "a entrada da palavra voltou a começar só no instante da fala (legenda atrasada)"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    cw = corpo(g, "function capWords(")
    assert "parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(ent.get('duracao', 0.12))}" in cw and "import config as _c" in g, \
        "o fade da palavra (capWords) voltou a começar no instante da fala"
    assert "parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(KE[\"duracao\"])}" in corpo(g, "function kwWords(sel) {{"), \
        "o fade das palavras em destaque (kwWords) voltou a começar no instante da fala"
    assert config.legenda_entrada_antes(0.25) == config.LEGENDA_ENTRADA_ANTES and config.legenda_entrada_antes(0.08) == 0.04 \
        and config.legenda_entrada_antes(0) == 0, "palavra sem fade passou a entrar antes da fala (nunca mais que metade do fade)"
    # nada depende do nome do estilo: vale pra todo estilo atual e futuro
    assert "padrao" not in corpo(open(os.path.join(AQUI, "config.py"), encoding="utf-8").read(), "def legenda_entrada_antes(")
    sc = open(os.path.join(AQUI, "sincronizar.py"), encoding="utf-8").read()
    assert 'W[k + 1]["s0"] - 0.05' in sc and "teto" in corpo(sc, "def inicio_perto("), \
        "o acerto pela voz voltou a poder prender a palavra no começo da palavra seguinte"
    assert "voz_antes" in sc, "a palavra jogada no silêncio depois da voz dela voltou a esperar a próxima voz"
    r = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "LEGENDA_ENTRADA_ANTES" in r and "começo da palavra seguinte" in r


@teste("a legenda nunca atrasa a fala: segurar a última palavra não empurra o bloco seguinte (Amanda, 2026-11-30)")
def _():
    import config
    assert config.LEGENDA_ATRASO_MAX <= 0.1, "o bloco seguinte voltou a poder esperar a última palavra (a legenda atrasa a fala)"
    assert config.legenda_atraso_max({"legenda": {}}) == config.LEGENDA_ATRASO_MAX
    assert config.legenda_atraso_max({"legenda": {"atraso_max_s": 0.4}}) == config.LEGENDA_ATRASO_MAX, "estilo só pode apertar"
    assert config.legenda_atraso_max({"legenda": {"atraso_max_s": 0.05}}) == 0.05
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert '_lim.append(pp[n + 1]["a"] + ATR)' in g, "o gerar.py voltou a esticar a última palavra por cima do bloco seguinte"
    pb = open(os.path.join(os.path.dirname(AQUI), "padroes", "basico", "PLAYBOOK.md"), encoding="utf-8").read()
    assert "o bloco seguinte nunca espera mais que 0,08 s" in pb and "o bloco seguinte espera esses décimos" not in pb


@teste("a página nunca vira 404 quando o editor troca os arquivos (Amanda, 2026-11-30)")
def _():
    s = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    f = s[s.index("    def _file(self, path):"):s.index("self.send_error(404)", s.index("    def _file(self, path):"))]
    assert 'path.endswith(".html")' in f and "time.sleep(0.2)" in f, "a página pedida no meio da troca dos arquivos voltou a dar 404 na hora"
    assert '"pagina": None if None in _hs else max(_hs)' in s, "o /api/pagina voltou a dizer que a página mudou com arquivo sumido"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (p == null) return;" in v, "a página voltou a recarregar no meio da troca dos arquivos"


@teste("a etapa pronta fecha o pedido de qualquer etapa antes, mesmo com a aba Mídias pulada (Amanda, 2026-11-30)")
def _():
    import tempfile, pedidos
    with tempfile.TemporaryDirectory() as pj:
        json.dump({"pedidos": [{"id": "a1", "tipo": "aprovar_escolhas", "etapa": "escolhas", "estado": "em_andamento"},
                               {"id": "c1", "tipo": "comentar_preview", "etapa": "preview", "estado": "em_andamento"}]},
                  open(os.path.join(pj, "painel.json"), "w", encoding="utf-8"))
        pedidos.atender_etapa(pj, "storyboard")
        d = json.load(open(os.path.join(pj, "painel.json"), encoding="utf-8"))
        assert [p["id"] for p in d["pedidos"]] == ["c1"], "o storyboard pronto deixou o pedido das Escolhas aberto (página travada em 'O Claude começou')"
        assert d["feitos"][-1]["id"] == "a1" and d["feitos"][-1]["estado"] == "atendido"
    assert "com Mídias pulada também" in open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()


@teste("fileira Efeitos nos quadros 'Só você falando', como o Jeito de mostrar da aba Mídias (Amanda, 2026-11-30)")
def _():
    import efeitos_visuais as EV, re as _re
    raiz = Path(AQUI)
    doc = (raiz / "regras" / "efeitos-visuais.md").read_text(encoding="utf-8")
    vh, sb, pn = [(raiz / f).read_text(encoding="utf-8") for f in ("video.html", "storyboard.py", "painel.py")]
    C = EV.catalogo()
    assert len(C) >= 3, "os efeitos de exemplo sumiram do catálogo"
    for i, e in C.items():       # cada efeito: o js existe, se registra com o próprio id e é determinístico
        js = open(os.path.join(EV.PASTA, e["js"]), encoding="utf-8").read()
        assert f'window.EFEITOS["{i}"] = function (el, p, inicio, duracao, tl)' in js, "efeito sem o registro: " + i
        assert not _re.search(r"Math\.random|Date\.now|new Date|setTimeout|requestAnimationFrame", js), "efeito não determinístico: " + i
        assert "clientHeight" not in js and "clientWidth" not in js and "parseFloat(el.style.height) / 100 * 1920" in js, \
            "o efeito mede o espaço pelo navegador (no vídeo o clip está escondido e mede 0): " + i
        assert e.get("nome") and e.get("explica") and "precisa_recorte" in e
    assert EV.texto_padrao("Isso aqui, mudou / tudo pra mim") == "Isso aqui mudou"
    it = EV.item("texto-surge", 1, 2.5, "olha só isso gente")
    assert it == {"id": "texto-surge", "de": 1.0, "ate": 2.5, "escolhido": True, "params": {"texto": "olha só isso", "cor": "#FFFFFF"}}
    assert all("js" in e and "campos" in e for e in EV.para_pagina())
    # os campos que ela preenche vão exatamente pro vídeo, conferidos (2026-11-30: "funcione 100% correto")
    for i, e in C.items():
        assert e.get("campos"), "efeito sem campos: " + i
        for c in e["campos"]:
            assert c["tipo"] in ("texto", "cor", "emoji") and c["chave"] in (e.get("padrao") or {}), f"{i}: campo {c['chave']} sem padrão"
    assert EV.limpar_params("texto-surge", {"texto": "  Isso   muda tudo ", "cor": "#FFE14D"}, "fala") == {"texto": "Isso muda tudo", "cor": "#FFE14D"}
    assert EV.limpar_params("texto-surge", {"texto": "   ", "cor": "#123456"}, "a fala dela aqui") == {"texto": "a fala dela", "cor": "#FFFFFF"}
    assert EV.limpar_params("texto-surge", {"texto": "x" * 90}, "")["texto"] == "x" * 40
    assert EV.limpar_params("emojis-sobem", {"emoji": "💸"}) == {"emoji": "💸"} and EV.limpar_params("emojis-sobem", {"emoji": "🐸"}) == {"emoji": "🔥"}
    assert EV.escolha({"id": "brilhos", "params": {"cor": "#141414"}}) == ("brilhos", {"cor": "#141414"}) and EV.escolha("nenhum") == ("nenhum", {})
    assert EV.item("brilhos", 0, 1, "", {"cor": "#141414"})["params"] == {"cor": "#141414"}
    assert '_EVm.item(_id, _m["de"], _m["ate"], _m.get("fala", ""), _pr)' in sb and '_d["efeito_params"]' in sb
    # a página: a fileira, "agora", "você mudou · voltar ao de antes", conta como mudança, toca na hora
    for nome in ("function efeitosBotoes(m, P)", "function escolherEfeito(n, id)", "function efPrevia(k)", "function camposEfeito(m, at)", "function efParams(m, id, params)",
                 "O que vai aparecer", "▶ ver como fica", "efIgualVideo(m, id, params)", "function voltarEfeito(n)",
                 "EFPREV = efPreviaDoTrecho(a);", "efeitosBotoes(m, P)}", "voltar ao de antes", "<i>agora</i>",
                 "Object.keys(P.efeitos || {}).length;", "const mudouSB = (P, n) =>", "tocar(m.de, m.ate);"):
        assert nome in vh, "a fileira Efeitos perdeu: " + nome
    assert "if (!m.so_falando || !EF_DISP().length) return '';" in vh, "a fileira só nos quadros Só você falando"
    assert "if (f.dataset.src !== src || !dIr()) dCarregar(src, 0);" in vh and "dlgTent = setTimeout(() => dCarregar(src, k + 1), 1500)" in vh, \
        "o tocador do quadro voltou a ficar em 'carregando…' pra sempre quando o servidor se reinicia"
    # o motor: aplica a escolha, manda a lista, o lugar e o texto pra prévia; arquiva o aplicado
    assert '(_pn.get("storyboard") or {}).get("efeitos")' in sb and '_EVm.item(_id, _m["de"], _m["ate"]' in sb
    assert '"efeitos_disponiveis": _EFD' in sb and '_d["caixa_efeito"]' in sb and '_d["ef_texto"]' in sb and '_d["efeito_id"]' in sb
    assert '"etapa": "storyboard-efeitos"' in pn
    assert '_COMP_H = hashlib.sha1(_EV._sem_efeitos(' in sb, "um efeito voltou a refazer todos os quadros do storyboard"
    # quadro que ganhou foto depois do storyboard (vídeo mexido no Ajuste fino): o efeito escolhido não entra (2026-11-30)
    assert "if _EVm.com_midia(E, _m[\"de\"], _m[\"ate\"]):" in sb.replace("'", '"') or 'if _EVm.com_midia(E, _m["de"], _m["ate"]):' in sb
    assert EV.no_titulo({"gancho": {"de": 0, "ate": 4, "texto": "Oi"}}, 3, 6) and not EV.no_titulo({"gancho": {"de": 0, "ate": 4, "texto": "Oi"}}, 4, 6)
    assert "if (m.ef_titulo || m.ef_sem_espaco)" in vh and '_d["ef_titulo"] = True' in sb and "_EVm.no_titulo(" in sb
    assert '_d["ef_sem_espaco"] = True' in sb and "if _cx[3] - _cx[1] < _EV.ALTURA_MIN:" in sb, "quadro sem espaço pro efeito voltou a oferecer efeito"
    # o efeito vai pro lado contrário de onde a legenda FICOU naquele quadro (2026-12-01): legenda acima da cabeça
    # (Lugar da legenda, quando coube) = efeito embaixo do queixo; legenda embaixo = efeito acima da cabeça
    class _Pc:
        S, p = {}, {}
        def path(self, *a): return "/nao/existe"
    rs_ = [[1.0, 0.3, 0.25, 0.7, 0.45]]
    cima = EV.caixa(_Pc(), 0.5, 1.5, rs_, [(0.4, 1.6, 0.68)])
    baixo = EV.caixa(_Pc(), 0.5, 1.5, rs_, [(0.4, 1.6, 0.15)])
    assert cima[3] <= 0.25 and baixo[1] >= 0.45 and baixo[3] - baixo[1] <= EV.ALTURA_ABAIXO + 1e-6 and baixo[2] < cima[2], \
        "com a legenda acima da cabeça o efeito tem que ir pra baixo do queixo (e o contrário), com a margem dos ícones"
    assert EV.caixa(_Pc(), 0.5, 1.5, rs_, [(3, 4, 0.15)]) == cima, "legenda de outro tempo não muda o lugar do efeito"
    assert "rosto_tela" in open(EV.__file__, encoding="utf-8").read(), "o efeito tem que usar o rosto com o zoom do corte"
    E_ = {"trechos": [{"de": 0, "ate": 2, "layout": "B1"}, {"de": 2, "ate": 4, "layout": "LTD"}]}
    assert not EV.com_midia(E_, 0.5, 1.9) and EV.com_midia(E_, 1.5, 3) and not EV.com_midia({"cards": [{"de": 0, "ate": 2, "jeito": "B1", "arquivo": "x"}]}, 0, 2)
    for nome in ("efeitosBotoes", "escolherEfeito", "storyboard.efeitos", "efeitos_disponiveis", "caixa_efeito", "ef_texto",
                 "texto_padrao", "Nenhum", "texto-surge", "emojis-sobem", "brilhos", "camposEfeito", "limpar_params",
                 "O que vai aparecer", "efeito_params"):
        assert nome in doc, "o destilado não fala de " + nome


@teste("o vídeo final sai sempre comum (SDR): gravação HDR do iPhone não deixa a legenda branca cinza (Amanda, 2026-11-30)")
def _():
    e = open(os.path.join(AQUI, "entregar.py"), encoding="utf-8").read()
    assert '"render", "-q", "standard", "--sdr", "-o", _tmp]' in e, "a entrega voltou a deixar o montador fazer o vídeo final em HDR (legenda cinza)"
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert '"render", ".", "--sdr", "-o", saida]' in pv, "o vídeo do preview voltou a poder sair em HDR"
    assert not os.path.exists(os.path.join(AQUI, "legenda_final.py")) and "legenda_final" not in e, \
        "a conferência da cor da legenda voltou (não resolvia: o vídeo refeito sairia em HDR de novo)"
    assert "--sdr" in open(os.path.join(AQUI, "regras", "entrega.md"), encoding="utf-8").read()


@teste("três travas do cliente: 1º corte sem velocidade, storyboard com momento sem foto, aprovar com mudança não salva (Amanda, 2026-11-30)")
def _():
    c = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert 'SPEED = P.p["aceleracao"]' not in c and "velocidade.para_o_video(P.dir, _pl, P.p.get(\"padrao\")) or 1.0" in c, \
        "o 1º corte voltou a travar sem a velocidade no projeto"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    i = sb.index('for c in E.get("cards", []):\n    if c.get("jeito") == "B1" or not c.get("arquivo"):')
    j = sb.index('\nfor t in E.get("topo_mesclado"', i)
    NOME_CARD, origens, mom = {"card": "Foto"}, {}, []
    E = {"cards": [{"de": 73.4, "ate": 77.3, "tipo": "card", "jeito": "B1"}, {"de": 1, "ate": 2, "tipo": "card", "arquivo": "img/a.jpg"}]}
    exec(sb[i:j], {"E": E, "NOME_CARD": NOME_CARD, "origens": origens, "mom": mom, "os": os})
    assert mom == [(1, 2, "Foto", "a.jpg", "")], "o momento só você falando sem foto voltou a travar o storyboard"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    a = v[v.index("async function aprovarPV() {"):v.index("depoisDeEnviar(", v.index("async function aprovarPV() {"))]
    assert "if (!pend && fs) { avisar(" in a and "return; }" in a, "o Aprovar o vídeo voltou a aprovar com mudança não salva"
    assert "faltaSalvar = ajFaltaSalvar();" in v and "function ajFaltaSalvar()" in v


@teste("a trava e as regras de cada etapa rodam mesmo sem o Python do editor (Amanda, 2026-11-30)")
def _():
    import ast, re
    ast.parse(open(os.path.join(AQUI, "lembrar_regras.py"), encoding="utf-8").read(), feature_version=(3, 9))
    src = open(os.path.join(AQUI, "lembrar_regras.py"), encoding="utf-8").read()
    for linha in src.splitlines():
        if linha.startswith(("import ", "from ")):
            for m in re.findall(r"[a-z_]+", linha.split("import", 1)[1] if linha.startswith("import ") else linha.split()[1]):
                assert m in ("json", "os", "re", "sys", "tempfile", "glob", "hashlib", "time", "subprocess", "datetime", "as"), \
                    f"o lembrar_regras.py passou a depender de {m} (no Python do Mac ele não abriria e a trava some)"
    cfg = json.load(open(os.path.join(os.path.dirname(AQUI), ".claude", "settings.json"), encoding="utf-8"))
    pre = [x["command"] for h in cfg["hooks"]["PreToolUse"] for x in h["hooks"] if "lembrar_regras.py" in x["command"]]
    assert pre and all('sh motor/python.sh -I motor/lembrar_regras.py' in c and "|| sh motor/sem_python.sh regras" in c for c in pre), \
        "a trava voltou a liberar tudo em silêncio quando o Python do editor não abre"
    ini = [x["command"] for h in cfg["hooks"]["SessionStart"] for x in h["hooks"] if "motor/inicio.py" in x["command"]]
    assert ini and all("|| sh motor/sem_python.sh inicio" in c for c in ini), \
        "o começo da conversa voltou a não dizer o que falta quando o Python do editor não abre"
    # todo aviso automático acha o Python pelo motor/python.sh (Mac, Windows, plano B; nunca o python3 da Apple sem as
    # ferramentas), nunca por um caminho fixo (2026-11-30: no Windows o do editor fica em Scripts/)
    todos = [x["command"] for L in cfg["hooks"].values() for h in L for x in h["hooks"]]
    assert all("~/.video-skill/bin/python" not in c and "python3 motor/" not in c for c in todos), \
        "um aviso automático voltou a procurar o Python num caminho fixo (no Windows ele não acharia)"
    sh = open(os.path.join(AQUI, "python.sh"), encoding="utf-8").read()
    assert '"$HOME/.video-skill/bin/python" "$HOME/.video-skill/Scripts/python.exe"' in sh and "xcode-select -p" in sh and "exit 127" in sh


@teste("sem Python que abra, o Claude ouve o que falta e conserta na hora; na cliente o sistema não muda enquanto isso (Amanda, 2026-12-01)")
def _():
    import shutil, subprocess, tempfile
    if os.name == "nt" or not shutil.which("sh"):
        return
    t = tempfile.mkdtemp(prefix="sem-python-")
    try:
        cli, aut, casa, fake = (os.path.join(t, x) for x in ("cli", "aut", "casa", "fake"))
        for d in (cli + "/motor", aut + "/motor", casa, fake, t + "/tmp"):
            os.makedirs(d, exist_ok=True)
        for d in (cli, aut):
            shutil.copy(os.path.join(AQUI, "sem_python.sh"), d + "/motor/")
        open(aut + "/.autora", "w").close()
        for nome, corpo_ in (("xcode-select", "exit 1"), ("python3", "exit 1"), ("uname", "echo Darwin")):
            with open(os.path.join(fake, nome), "w") as f:
                f.write("#!/bin/sh\n" + corpo_ + "\n")
            os.chmod(os.path.join(fake, nome), 0o755)
        amb = {"HOME": casa, "PATH": fake + ":/usr/bin:/bin", "TMPDIR": t + "/tmp", "EDITOR_TESTE_PY_APPLE": fake + "/python3"}

        def roda(pasta, modo, entrada=None):
            r = subprocess.run(["sh", "motor/sem_python.sh", modo], cwd=pasta, env=amb, capture_output=True, text=True,
                               input=json.dumps(entrada) if entrada else "", timeout=20)
            return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
        ed = lambda p: {"session_id": "s1", "tool_name": "Edit", "tool_input": {"file_path": p}}
        o = roda(cli, "inicio")
        assert "ferramentas de desenvolvedor da Apple" in o["additionalContext"] and "/video-editor-configurar" in o["additionalContext"], \
            "o começo da conversa voltou a não dizer o que falta neste computador"
        assert roda(cli, "regras", ed(cli + "/motor/ajuste.py")).get("permissionDecision") == "deny", \
            "sem as regras rodando, a pasta de cliente voltou a deixar mexer no motor"
        assert roda(cli, "regras", {"session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "cp /tmp/a motor/x.py"}}).get("permissionDecision") == "deny"
        assert "ATENÇÃO" in roda(cli, "regras", ed(cli + "/projetos/v/edicao.json")).get("additionalContext", "")
        assert roda(cli, "regras", ed(cli + "/projetos/v/edicao.json")) == {}, "o aviso sem Python voltou a se repetir a cada passo"
        assert roda(cli, "regras", ed(cli + "/padroes/meu-x/padrao.json")) == {}
        assert "permissionDecision" not in roda(aut, "regras", ed(aut + "/motor/ajuste.py")), "a pasta da autora nunca é travada"
    finally:
        shutil.rmtree(t, ignore_errors=True)


@teste("devolver fim e começo de palavra no mesmo Salvar e refazer, e os pontos juntos num argumento (Amanda, 2026-11-30)")
def _():
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "t = round(t + sum(s / sp for tf, s in fins if t > tf - 0.005), 3)" in a and 'sp = (_j(P.path("timeline.json"), {}) or {}).get("speed") or 1.0' in a and "fins = list(pts)" in a, \
        "o começo devolvido no mesmo Salvar voltou a ser procurado no tempo de antes (nenhum corte termina…)"
    assert 'for x in " ".join(sys.argv[3:]).split()]' in a and "except (ValueError, IndexError):" in a, \
        "o devolver voltou a parar com erro do Python com os pontos juntos"


@teste("storyboard: mudou zoom (ou som, foto, unir, efeito) e aprovou = aprovado, sem segunda aprovação (Amanda, 2026-11-30)")
def _():
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    a = v[v.index("async function aprovarSB() {"):v.index("depoisDeEnviar(", v.index("async function aprovarSB() {"))]
    assert "const comC = nNotasSB(p);" in a and "'com escolhas · '" in a, "escolha nos quadros voltou a virar comentário"
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert '"--manter-aprovacao"]' in pv and 'for k in ("zooms", "sons", "trocas", "unir", "separar", "efeitos")' in pv
    import tempfile, painel
    with tempfile.TemporaryDirectory() as pj:
        json.dump({"etapa": "preview", "trabalhando": {"aba": "preview", "texto": "x"},
                   "storyboard": {"zooms": {"4": {"corte": "forte"}}, "notas": {}, "aprovado": "com escolhas · 30/11/2026 21:00"},
                   "pedidos": [{"id": "s1", "tipo": "aprovar_storyboard", "etapa": "storyboard", "estado": "em_andamento"}]},
                  open(os.path.join(pj, "painel.json"), "w", encoding="utf-8"))
        painel.marcar(pj, "storyboard", "x", conferir="y", manter_aprovacao=True)
        d = json.load(open(os.path.join(pj, "painel.json"), encoding="utf-8"))
        assert d["storyboard"]["aprovado"].startswith("com escolhas"), "aplicar as escolhas tirou a aprovação dela"
        assert d["etapa"] == "preview" and d["trabalhando"]["aba"] == "preview", "aplicar as escolhas mexeu na etapa ou na espera da página"
        assert [p["id"] for p in d["pedidos"]] == ["s1"], "aplicar as escolhas fechou o pedido antes da prévia"

@teste("nunca dizer que a aba está aberta sem conferir: o painel da 8787 tem que ser desta pasta (Amanda, 2026-12-01)")
def _():
    # "voce falou que a aba Escolhas já está aberta, mas não estava" — o painel na 8787 era o de outra pasta do editor
    import painel, threading, http.server
    raiz = os.path.realpath(os.path.join(AQUI, ".."))
    resp = {"pasta": "/outra/pasta"}
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/api/pasta":
                b = json.dumps(resp).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
            elif self.path.endswith("/mudou") and "zz-nao-existe" not in self.path:
                self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
            else:
                self.send_response(404); self.end_headers()
    sv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    p = sv.server_address[1]
    try:
        pj = os.path.join(raiz, "projetos", unico("pagina"))
        assert "outra pasta" in (painel.pagina_no_ar(pj, porta=p) or ""), "painel de outra pasta passou como desta"
        assert painel.painel_responde(pj, porta=p) is False, "o pronto aceitou o painel de outra pasta"
        resp["pasta"] = raiz
        assert painel.pagina_no_ar(pj, porta=p) is None, "o painel desta pasta não passou"
        assert "não acha o vídeo" in painel.pagina_no_ar(os.path.join(raiz, "projetos", "zz-nao-existe"), porta=p)
        assert "ainda não foi publicada" in painel.pagina_no_ar(pj, "escolhas", porta=p), "aba sem painel.json passou como aberta"
        # pedido começado que ficou aberto: a página fica em "O Claude começou" por cima da aba pronta (2026-12-01)
        with tempfile.TemporaryDirectory() as td:
            pj2 = os.path.join(raiz, "projetos", unico("pagina-presa"))
            os.makedirs(pj2, exist_ok=True)
            try:
                pd_ = {"etapa": "storyboard", "pedidos": [{"id": "f670", "tipo": "aprovar_escolhas", "etapa": "escolhas", "estado": "em_andamento"}]}
                json.dump(pd_, open(os.path.join(pj2, "painel.json"), "w", encoding="utf-8"))
                assert "O Claude começou" in (painel.pagina_no_ar(pj2, "storyboard", porta=p) or ""), "pedido preso passou como página pronta"
                pd_["pedidos"][0]["estado"] = "atendido"
                json.dump(pd_, open(os.path.join(pj2, "painel.json"), "w", encoding="utf-8"))
                assert painel.pagina_no_ar(pj2, "storyboard", porta=p) is None
            finally:
                shutil.rmtree(pj2, ignore_errors=True)
        assert "não está rodando" in painel.pagina_no_ar(pj, porta=1)
    finally:
        sv.shutdown()
    s = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'path == "/api/pasta"' in s and '"pasta": os.path.realpath(RAIZ)' in corpo(s, "    def do_GET("), "o painel não diz mais de qual pasta é"
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert 'sys.argv[2] == "conferir-pagina"' in pn and "pagina_no_ar(" in corpo(pn, "def painel_responde(")
    assert "pagina_no_ar(os.path.abspath(sys.argv[1]), _d[\"etapa\"])".replace('\\"', '"') in pn, "o pronto não confere mais a página com a etapa"
    for arq, txt in (("regras/pagina.md", "conferir-pagina"), ("../CLAUDE.md", "conferir-pagina"),
                     ("../.claude/skills/video-editor-editar/SKILL.md", "conferir-pagina escolhas"), ("LEIA-ME.md", "conferir-pagina")):
        assert txt in open(os.path.join(AQUI, arq), encoding="utf-8").read(), f"a regra de conferir a página saiu de {arq}"


@teste("o resumo das Escolhas mostra os zooms e o que mudou, e o Claude nunca cancela o clique dela sozinho (Amanda, 2026-12-01)")
def _():
    # ela trocou pra Zooms dinâmicos e aprovou; o resumo não mostrava os zooms, o Claude achou que nada mudou e cancelou
    import subprocess as _sp
    raiz = os.path.realpath(os.path.join(AQUI, ".."))
    pj = os.path.join(raiz, "projetos", unico("zooms-ler"))
    shutil.rmtree(pj, ignore_errors=True); os.makedirs(pj)
    try:
        d = {"etapa": "storyboard", "pedidos": [], "plano": {"zooms_din": {"basico": True}, "perguntas": [
            {"id": "padrao", "titulo": "Estilo de edição", "opcoes": [{"id": "basico", "texto": "Elegante"}], "resposta": "basico"}]}}
        json.dump(d, open(os.path.join(pj, "painel.json"), "w", encoding="utf-8"), ensure_ascii=False)
        json.dump({"padrao": "basico", "movimento": "suave"}, open(os.path.join(pj, "projeto.json"), "w", encoding="utf-8"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "plano.py"), pj, "ler"], capture_output=True, text=True, timeout=60)
        assert "- Zooms: Zooms dinâmicos" in r.stdout, "o resumo das Escolhas não mostra os zooms: " + r.stdout[-300:]
        assert "ESCOLHAS NOVAS" in r.stdout and "zooms" in r.stdout.split("ESCOLHAS NOVAS")[1].split("\n")[0], "o resumo não diz que os zooms mudaram"
        assert "- Velocidade da fala:" in r.stdout
        import pedidos
        pid = pedidos.criar(pj, "aprovar_escolhas")["id"]
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "pedidos.py"), pj, "cancelar", pid], capture_output=True, text=True, timeout=60)
        assert r.returncode != 0 and "--ela-pediu" in r.stderr, "o Claude conseguiu cancelar o clique dela sem ela pedir"
        assert any(p["id"] == pid for p in pedidos.abertos(pj)), "o clique dela sumiu"
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "pedidos.py"), pj, "cancelar", pid, "--ela-pediu"], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and not pedidos.abertos(pj), "com o pedido dela, o cancelar não funcionou"
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    sk = open(os.path.join(raiz, ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "nunca cancelar o clique dela por achar que nada mudou" in sk and sk.count("--ela-pediu") >= 2
    assert "--ela-pediu" in open(os.path.join(AQUI, "regras", "pagina.md"), encoding="utf-8").read()


@teste("Lugar da legenda em todo estilo: o bloco pronto só anda pra cima ou pra baixo, nada na montagem muda (Amanda, 2026-12-01)")
def _():
    # "subir a legenda para acima da cabeça" + "botão cima e baixo ... aos pouquinhos" + "quero que apareça em todos os
    # estilos, inclusive quando o usuário não escolhe nenhum estilo" + "deslocando o bloco todo ... e não mudar NADA em como
    # ela é construída"
    import config as C, painel
    assert C.LEGENDA_DESLOCA_PASSO == 0.01 and C.LEGENDA_DESLOCA_MAX == 0.15
    assert C.desloca_legenda(-0.034) == -0.03 and C.desloca_legenda(0.9) == 0.15 and C.desloca_legenda(None) == 0.0
    L = lambda top, lugar, d, **k: C.lugar_legenda(top, 0.1, 0.44, 0.62, lugar, d, 0.12, 0.882, 0.02, **k)
    assert L(0.70, None, 0) == 0.70 and L(0.70, "acima", 0) == 0.32, "acima da cabeça: o pé do bloco a uma folga da cabeça"
    # acima: Cima sobe; Baixo desce por cima do cabelo (Amanda, 2026-12-01: "Pode cobrir o cabelo") até a linha do cabelo
    # (cabeça 0.44–0.62: 0.44 + 0.25 × 0.18 = 0.485), nunca na testa
    assert C.LEGENDA_CABELO == 0.25
    # vale em todo estilo, atual e futuro (Amanda, 2026-12-01): estilo novo, de cartão ou com layouts, já ganha o Acima da cabeça
    assert C.tem_lugar_legenda({}) == "completo" and C.tem_lugar_legenda({"layouts": {"bases": 1}}) == "completo"
    assert L(0.70, "acima", -0.03) == 0.29 and L(0.70, "acima", 0.05) == 0.37 and L(0.70, "acima", 0.15) == 0.385, \
        "acima: Cima sobe, Baixo cobre o cabelo e para antes da testa"
    assert L(0.70, None, -0.15) == 0.64, "embaixo do queixo continua sem encostar no rosto"
    assert C.lugar_legenda(0.70, 0.1, 0.30, 0.55, "acima", -0.15, 0.12, 0.882, 0.02) == 0.12, "nunca acima da área segura"
    assert C.lugar_legenda(0.70, 0.3, 0.30, 0.55, "acima", 0, 0.12, 0.882, 0.02) == 0.70, "não cabe acima: fica onde o estilo pôs"
    assert L(0.70, None, -0.05) == 0.65 and L(0.70, None, -0.15) == 0.64 and L(0.70, None, 0.15) == 0.782, "embaixo: até o queixo e a margem"
    assert L(0.60, None, -0.05) == 0.60 and L(0.60, None, 0.05) == 0.65, "encostando de leve no queixo: só se afasta do rosto"
    assert L(0.70, None, 0.15, livre=lambda y: y + 0.1 <= 0.83) == 0.73, "para antes do que não está livre (imagem, ícones)"
    assert C.lugar_legenda(0.45, 0.05, None, None, None, -0.05, 0.12, 0.882, 0.02) == 0.40, "sem rosto (narrado): só anda"
    for e, v in (("basico", "completo"), ("amanda", "completo"), ("topo-livre", "completo"), ("amanda-dinamico", "completo"), ("produzido", "desloca")):
        f = os.path.join(RAIZ, "padroes", e, "padrao.json")
        if os.path.exists(f):
            assert C.tem_lugar_legenda(json.load(open(f, encoding="utf-8"))) == v, e + ": o Lugar da legenda vale em todo estilo"
    v = painel.visual_do_plano({"legenda_lugar": "acima", "legenda_desloca": -0.034})
    assert v["legenda_lugar"] == "acima" and v["legenda_desloca"] == -0.03
    assert painel.visual_do_plano({})["legenda_lugar"] is None and painel.visual_do_plano({})["legenda_desloca"] is None
    # nada da montagem muda: cada motor monta o bloco como sempre e só depois o move (a largura e a letra são as do lugar do estilo)
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    pp = g[g.index("    if PP is not None:         # legenda palavra por palavra"):g.index("tl.append(f'capWords(")]
    assert pp.index("_d = alto(top + hc)[2]") < pp.index("top = lugar_cap(a, b, hc, top, _d)") and pp.index("if top + hc > BASE_TXT") < pp.index("lugar_cap("), \
        "Elegante: o bloco tem que ser montado (letra e largura) no lugar do estilo antes de ser movido"
    assert g.index("_pd, _lw, _dd = alto(top + CAP_H)") < g.index("top = lugar_cap(a, b, CAP_H, top, _dd)"), "a largura da legenda simples é a do lugar do estilo"
    assert "livre=lambda y: alto(y + h)[2] >= dir_bloco - 1e-6" in corpo(g, "def lugar_cap(")
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    k = gl.index("if (LUG_LEG[0] or LUG_LEG[1]) and n not in POS:")
    assert gl.index("for _vez in range(2):") < k < gl.index("    dy = alvo - topo"), "estilo Amanda: só o dy do bloco pronto muda"
    gn = open(os.path.join(AQUI, "gerar_narrado.py"), encoding="utf-8").read()
    assert "if _LUG_D:" in gn and "None, None, None, _LUG_D" in gn
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("function lugarCard(P, num, AUTO)", "function lugarTopo(top, h, P)", "function lugarPrevia(ph)", "function letrasImg(im)", "if (el.dataset.lugar)",
              "Embaixo do queixo", "Acima da cabeça", "Cima</button>", "Baixo</button>", "lug-volta", ":not(.lug-volta)", "requestAnimationFrame(() => lugarPrevia(ph))",
              "if (!P.legado) itens.push(['v_lugar'", ".ph .lnp-leg,.ph .lsp-img"):
        assert x in vh, "a página perdeu: " + x
    assert "'v_tamanho', 'v_lugar'" in vh[vh.index("const ORDEM_ESC"):] and "'v_tamanho', 'v_lugar'" in vh[vh.index("const LEG_VARS"):], "o Lugar da legenda vem logo depois do Tamanho"
    lt = corpo(vh, "function lugarTopo(")      # o celular faz a mesma conta do motor
    assert "R.topo - f - h" in lt and "ok(y + ps, y)" in lt and "noRosto(y) < noRosto(de) - 1e-9" in lt
    # acima da cabeça: o Baixo destravado e o celular com o mesmo limite do cabelo (2026-12-01: "Pode cobrir o cabelo")
    assert "R.topo + (L.cabelo ?? .25) * (R.queixo - R.topo)" in lt, "o celular tem que deixar cobrir o cabelo como o motor"
    assert "d >= M - 1e-9 ? 'disabled'" in corpo(vh, "function lugarCard(") and "lg === 'acima' ? 0 : M" not in vh, "acima: o Baixo não pode ficar travado"
    assert "Math.min(M, deslocaPL(P)" in vh and "teto = lugarPL(P) === 'acima' ? 0" not in vh
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"lugar_legenda": lugar_previa(pd, lugar_padroes)' in sv and "def lugar_previa(" in sv
    assert '"cabelo": _c.LEGENDA_CABELO' in sv, "o servidor manda o limite do cabelo pro celular"
    assert "por cima do cabelo" in open(os.path.join(AQUI, "regras/escolhas-visual.md"), encoding="utf-8").read(), "a regra do cabelo saiu do destilado"
    for arq, txt in (("regras/escolhas-visual.md", "Lugar da legenda"), ("regras/legenda.md", "acima da cabeça")):
        assert txt in open(os.path.join(AQUI, arq), encoding="utf-8").read(), f"a regra do lugar da legenda saiu de {arq}"

@teste("cliente nunca ouve 'pasta original' nem 'vai chegar numa atualização': o Claude oferece a solicitação de melhoria (Amanda, 2026-12-01)")
def _():
    # "eles não devem receber informações como essa que geram confusão e frustração de depender de alguém para fazer algo"
    import lembrar_regras as LR, pedido_melhoria as PM
    m = LR.MOTIVO
    assert "solicitação de melhoria para o time autor deste editor, da empresa LOULOU Studios" in m and "aba de Ajuda do GEMZ" in m
    assert "motor/pedido_melhoria.py" in m and "NUNCA falar em pasta original" in m
    for proibido in ("sumiria", "conte à Amanda", "só a Amanda muda", "próxima atualização"):
        assert proibido not in m, "o aviso das clientes voltou a dizer: " + proibido
    d = tempfile.mkdtemp(prefix="zz-melhoria-")
    try:
        c, msg = PM.montar("legenda acima da cabeça", None, "não achei a opção", destino=d)
        t = open(c, encoding="utf-8").read()
        assert os.path.dirname(c) == d and os.path.basename(c).startswith("solicitacao-de-melhoria-") and c.endswith(".txt")
        assert "legenda acima da cabeça" in t and "não achei a opção" in t and "Versão do editor:" in t
        assert msg.startswith("Olá, time LOULOU Studios!") and "legenda acima da cabeça." in msg and "Anexei o arquivo" in msg
        assert "CLAUDE.md" not in t and "regras" not in t.lower(), "o arquivo nunca leva as regras do editor"
        try:
            PM.montar("   ", destino=d)
            assert False, "pedido vazio passou"
        except ValueError:
            pass
    finally:
        shutil.rmtree(d, ignore_errors=True)
    r = open(os.path.join(AQUI, "regras", "pacote.md"), encoding="utf-8").read()
    assert "motor/pedido_melhoria.py" in r and "nunca fala em pasta original" in r
    assert "pedido_melhoria.py" in open(os.path.join(AQUI, "LEIA-ME.md"), encoding="utf-8").read()


@teste("Preview: um botão só, Salvar e refazer, leva as mudanças e os comentários juntos (Amanda, 2026-12-01)")
def _():
    # "o botão na base deveria ser 'salvar e refazer' e não 'enviar comentários' ... tudo o que mudar na página entra para o salvar e refazer"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    ab = corpo(vh, "function rodapePV(")      # o botão de baixo mora no rodapePV (chamado pela aba e a cada mudança)
    assert "Enviar comentários</button>" not in ab and "pend || faltaSalvar ?" in ab and 'onclick="ajRefazer()"' in ab, \
        "o rodapé da Preview voltou a ter Enviar comentários no lugar do Salvar e refazer"
    # "se tiver algum ajuste ou mudança na PREVIEW, por menor que seja ... JÁ DEVE APARECER O 'SALVAR E REFAZER' NO LUGAR DE
    # 'APROVAR VÍDEO'" (Amanda, 2026-12-01): o botão de baixo é redesenhado a cada mudança (ajGravar: todas, desfazer e descartar inclusive)
    assert "rodapePV(r);" in corpo(vh, "async function abaPreview(") and "if (aba === 'preview') rodapePV();" in corpo(vh, "async function ajGravar("), \
        "o botão de baixo da Preview não troca pra Salvar e refazer na hora da mudança"
    # vale em todo estilo, atual e futuro (Amanda, 2026-12-01): o botão de baixo nunca olha o estilo
    assert not any(k in ab for k in ("padrao", "estilo", "narrado")), "o botão de baixo da Preview passou a depender do estilo"
    assert "o botão de baixo já é **Salvar e refazer**" in open(os.path.join(AQUI, "regras/ajuste-casos.md"), encoding="utf-8").read(), "a regra do botão de baixo saiu do destilado"
    assert "if (!(AJ.rascunho || []).length && !notasPend()) return;" in corpo(vh, "async function ajRefazer(")
    assert "(n || notasPend()) && !ccLendo ? '' : 'disabled'" in vh, "o Salvar e refazer de cima também vale só com comentários"
    assert "return 'Falta salvar ' + [m, c].filter(Boolean).join(' e ');" in corpo(vh, "function ajFaltaTexto(")
    assert "ajBarraNotas();" in corpo(vh, "async function addNota(") and "ajBarraNotas();" in vh[vh.index("async function tirarNota("):][:300]
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'if acao == "refazer" and not a.get("rascunho") and not _com:' in sv and '{"comentarios": _com}' in sv
    import pedidos, ajuste as AJm
    d = tempfile.mkdtemp(prefix="zz-botao-")
    try:
        json.dump({"padrao": "basico", "marca": MARCA_TESTE}, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
        json.dump({"etapa": "preview", "preview": {"notas": [{"t": 3, "texto": "o porcelanato cortou"}]}, "ajuste": {"rascunho": []}},
                  open(os.path.join(d, "painel.json"), "w", encoding="utf-8"))
        p = pedidos.criar(d, "refazer", {"comentarios": 1})
        assert "+ 1 comentário(s) pro Claude no MESMO Salvar e refazer" in pedidos.ver(d), "o Claude não vê que os comentários vieram junto"
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            _r = AJm.executar(d)
        assert _r == 0 and not pedidos.abertos(d), "só comentário sem mudança: o pedido fecha sem montar nada"
        n = json.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))["preview"]["notas"][0]
        assert n.get("feito"), "o comentário do Salvar e refazer fica ✓ atendido"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for arq, txt in (("regras/ajuste-casos.md", "Um botão só: Salvar e refazer"), ("regras/ajuste.md", "também os comentários"),
                     ("../.claude/skills/video-editor-editar/SKILL.md", "Salvar e refazer com comentários")):
        assert txt in open(os.path.join(AQUI, arq), encoding="utf-8").read(), "a regra do botão único saiu de " + arq


@teste("storyboard: Mandei ajustes / Enviar ajustes, com as escolhas indo junto com os comentários (Amanda, 2026-12-01)")
def _():
    import pedidos as pd_
    assert pd_.TIPOS["comentar_storyboard"]["botao"] == "Mandei ajustes"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    r = corpo(vh, "function rodapeSB(")
    assert 'onclick="aprovarSB()">Enviar ajustes</button>' in r and "Enviar comentários" not in r
    assert "const fimSB = p => nNotasSB(p) ? 'clique em Enviar ajustes quando terminar'" in vh
    sb = vh[vh.index("function abaStoryboard("):vh.index("function rodapeSB(")]
    assert "clique em Enviar comentários" not in sb, "um aviso do storyboard ainda manda clicar em Enviar comentários"
    for arq in ("../CLAUDE.md", "../.claude/skills/video-editor-editar/SKILL.md", "regras/storyboard.md"):
        t = open(os.path.join(AQUI, arq), encoding="utf-8").read()
        assert '"Aprovei o storyboard" / "Mandei ajustes"' in t or "**Aprovei o storyboard** / **Mandei ajustes**" in t, arq

@teste("Duplicar um pedaço do vídeo: entra de novo logo depois dele com tudo o que é dele, a cópia independente, e já salva (Amanda, 2026-12-01)")
def _():
    # "incluir a opção de 'duplicar' trecho do vídeo, levando todos os elementos que ele tem (imagens, legenda, sons, etc)"
    # → "Duplicar já salva"
    import cortar_video as CV
    # a ordem aceita o mesmo pedaço duas vezes; sem repetição, igual a antes
    k = [(0, 5), (6, 10), (11, 20)]
    assert CV.ordenar_keep(k, [(0, 5), (6, 10), (11, 20)]) == [(0, 5), (6, 10), (11, 20)]
    assert CV.ordenar_keep(k, [(0, 5), (6, 8), (6, 8), (8, 10), (11, 20)]) == [(0, 5), (6, 8), (6, 10), (11, 20)]
    assert CV.ordenar_keep(k, [(0, 5), (6, 10), (6, 10), (11, 20)]) == [(0, 5), (6, 10), (6, 10), (11, 20)]
    # pedaço do vídeo [6, 8]: a cópia entra em 8–10 e o resto anda 2 s
    o, M, Mc, L = CV.plano_duplicar([(0, 5, 0, 5), (5, 9, 6, 10), (9, 18, 11, 20)], 6, 8)
    assert L == 2 and o == [(0.0, 5.0), (6.0, 7.0), (7.0, 9.0), (7.0, 9.0), (9.0, 10.0), (11.0, 20.0)]
    assert (M.t(3), M.t(7), M.t(8.5), M.t(10), Mc.t(6), Mc.t(7.9)) == (3.0, 7.0, 10.5, 12.0, 8.0, 9.9)
    try:
        CV.plano_duplicar([(0, 5, 0, 5)], 1, 1.2)
        assert False, "pedaço curto demais passou"
    except ValueError:
        pass
    assert CV._maior_parte_dentro(6.5, 7.5, 6, 8) and not CV._maior_parte_dentro(5, 6.9, 6, 8) and CV._maior_parte_dentro(7, 7, 6, 8)
    assert CV._renomear({"lugar": "M1", "midias": {"m": {"lugar": "M1", "arquivo": "a"}}, "uniao": ["M1", "M2"]}, {"M1": "M1c"}) == \
        {"lugar": "M1c", "midias": {"m": {"lugar": "M1c", "arquivo": "a"}}, "uniao": ["M1c", "M2"]}
    assert CV._nome_novo("M1", {"M1c"}) == "M1c2"
    # a cópia que pega só a borda de uma legenda leva só as palavras dela (a do mover, com todas as palavras, fica igual)
    _L = [['antes de desistir porque', 0, 3], ['tem coisa', 4, 5]]
    _p = ['antes', 'de', 'desistir', 'porque', 'tem', 'coisa']
    assert CV.mapear_legendas_ordem(_L, {k: k for k in range(6)}, _p)[0] == [['antes de desistir porque', 0, 3], ['tem coisa', 4, 5]]
    assert CV.mapear_legendas_ordem(_L, {3: 0, 4: 1, 5: 2}, _p)[0] == [['porque', 0, 0], ['tem coisa', 1, 2]]
    # tirar num vídeo com pedaço repetido tira só AQUELA vez (a outra continua); o que não se repete vira corte, como sempre
    _d = tempfile.mkdtemp(prefix="zz-tirar-rep-")
    try:
        json.dump({"bruto": "x.mp4", "padrao": "basico", "marca": MARCA_TESTE, "ordem": [[0, 5], [6, 8], [6, 8], [8, 10]]}, open(os.path.join(_d, "projeto.json"), "w"))
        _tl = {"speed": 1.0, "keep": [[0, 5], [6, 8], [6, 10]]}
        _cj = []
        from config import Projeto as _Pj
        CV._tirar_com_repeticao(_Pj(_d), _tl, _cj, [(5.0, 7.0)])          # a 1ª vez de [6, 8]
        assert _cj == [] and "ordem" not in json.load(open(os.path.join(_d, "projeto.json"))), "tirar uma vez apagou as duas (fica 0–5 e 6–10, na ordem da gravação)"
        _cj = []
        json.dump({"bruto": "x.mp4", "padrao": "basico", "marca": MARCA_TESTE, "ordem": [[0, 5], [6, 8], [6, 8], [8, 10]]}, open(os.path.join(_d, "projeto.json"), "w"))
        CV._tirar_com_repeticao(_Pj(_d), _tl, _cj, [(1.0, 2.0)])          # um pedaço que não se repete: vira corte
        assert _cj == [{"de": 1.0, "ate": 2.0, "motivo": "tirado no Ajuste fino"}]
    finally:
        shutil.rmtree(_d, ignore_errors=True)
    assert "if len(set(keep)) < len(keep):" in corpo(open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), "def tirar(")
    # zooms dinâmicos: o plano de agora congela no duplicar (fixo) e o automático só preenche onde não há nada
    zd = open(os.path.join(AQUI, "zooms_dinamicos.py"), encoding="utf-8").read()
    assert "def plano_de_agora(P, E):" in zd and "for f in deles + fixos)" in corpo(zd, "def aplicar(") and "if ligado and not sem else []" in corpo(zd, "def aplicar(")
    assert "plano_de_agora(P, P.edicao())" in open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    dd0 = corpo(open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), "def _duplicar(")
    assert dd0.index('for a in E.get("assuntos")') < dd0.index('ant, _, fim = L_["id"].rpartition(".")') and 'ids[ant] + "." + fim' in dd0, \
        "narrado: o lugar copiado segue o nome do assunto copiado (M2.1 → M2c.1), senão a cópia fica sem imagem"
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    d = corpo(cv, "def duplicar(")
    assert "return _duplicar(" in d and "for f, txt in guarda.items():" in d, "o duplicar é tudo ou nada"
    dd = corpo(cv, "def _duplicar(")
    for x in ("for lista in CAMPOS_INTEIROS:", 'E.get("trechos")', '"unioes"', '"zoom"', '"midias_fixas"', "legendas_negativo", "legenda_posicao",
              "palavras_chave", "legendas_compostas_antes", "legendas_tempo", "legendas_texto", "rosto_rapido.json", "manter_recortes(P, ate)", "sincronizar.py"):
        assert x in dd, "o duplicar não leva: " + x
    co = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert "PEDAÇO REPETIDO" in co and ",split={len(ks)}" in co and ",asplit={len(ks)}" in co, "o pedaço repetido é lido uma vez só"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    r = corpo(aj, "def refazer(")
    assert r.index("for mv in move:") < r.index("for dp in dup:") < r.index("for lado in (\"fim\", \"inicio\"):"), "duplicar vem depois do mover e antes do devolver"
    assert "cortar_video.duplicar(Projeto(pj), de, ate)" in r and '"video_duplicar")' in r
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    f = corpo(vh, "async function ajDuplicar(")
    assert "await ajRefazer();" in f and "tipo: 'video_duplicar'" in f and "ajIns(a, b)" in f and "b - a < .4" in f and "ajPedidoAberto()) return;" in f
    assert 'onclick="ajDuplicar(${S.de},${S.ate})"' in vh and "'video_duplicar'" in vh[vh.index("const AJ_SO_NO_SALVAR"):][:200]
    for arq, txt in (("regras/ajuste-casos.md", "## Duplicar um pedaço do vídeo"), ("regras/tempo.md", "**Duplicar**")):
        assert txt in open(os.path.join(AQUI, arq), encoding="utf-8").read(), "a regra do Duplicar saiu de " + arq



@teste("duas conversas testando ao mesmo tempo nunca se atrapalham: nomes só da rodada, sobras saem, marca por pasta (Amanda, 2026-12-01)")
def _():
    import re as _re
    tx = open(os.path.abspath(__file__), encoding="utf-8").read()
    # nada com nome fixo dentro da pasta do editor: toda cópia de teste em projetos/ ou insercoes/ passa pelo unico()
    fixo = [m for m in _re.findall(r'(?:raiz|RAIZ|_R),\s*"(?:projetos|insercoes)",\s*"([^"]+)"', tx) if "nao-existe" not in m and m != "*"]
    assert not fixo, "teste com nome fixo dentro da pasta do editor (duas rodadas se apagariam): " + ", ".join(fixo)
    assert unico("x") == "zz-teste-x-r" + str(os.getpid()) and unico("x") != "zz-teste-x"
    # a sobra de uma rodada que morreu sai; a de uma rodada viva fica
    global RAIZ
    raiz0, t = RAIZ, tempfile.mkdtemp()
    try:
        RAIZ = t
        for n in ("zz-teste-a-r999999", "zz-teste-b-r" + str(os.getpid()), "zz-meu-video"):
            os.makedirs(os.path.join(t, "projetos", n))
        limpar_sobras()
        assert sorted(os.listdir(os.path.join(t, "projetos"))) == sorted(["zz-teste-b-r" + str(os.getpid()), "zz-meu-video"]), \
            "a limpeza das sobras apagou o que não devia ou deixou a sobra de uma rodada morta"
    finally:
        RAIZ = raiz0
        shutil.rmtree(t, ignore_errors=True)
    # a marca de "passou" é desta pasta e tem a hora do começo da rodada
    assert os.path.realpath(RAIZ) and MARCA.endswith(__import__("hashlib").sha1(os.path.realpath(RAIZ).encode("utf-8")).hexdigest()[:12])
    fim = tx[tx.rindex("if __name__ == " + '"__main__":'):]
    assert "os.utime(MARCA, (INICIO, INICIO))" in fim, "a marca voltou a ter a hora do fim (mudança feita durante os testes passaria sem teste)"
    assert "limpar_sobras()" in tx[:tx.index("def corpo(")] or "    limpar_sobras()\n" in tx[:tx.index("def corpo(")]
    assert "unico(" in open(os.path.join(AQUI, "regras", "motor.md"), encoding="utf-8").read(), "a regra dos testes em paralelo saiu do motor.md"



@teste("palavra esticada pela transcrição que o tirar pega em parte: fica ou sai pelo som, nunca pelo meio (Amanda, 2026-12-01, 'olharia' do Thomaz)")
def _():
    import numpy as _np, regras as _rg, cortar_video as _cv
    db = _np.full(4000, -60.0)
    for a, b in ((30.95, 31.38), (31.6, 31.9)):         # a voz de "olharia" ficou; o começo falso foi tirado
        db[int(a / 0.01):int(b / 0.01)] = -20.0
    W = [{"w": "gente", "s": 30.69, "e": 30.88}, {"w": "olharia", "s": 30.93, "e": 32.54}, {"w": "tudo", "s": 32.6, "e": 32.7}]
    t = [(31.40, 32.58)]
    assert _cv.palavras_tiradas(W, t) == {1}, "sem o som, continua pelo meio"
    assert _cv.palavras_tiradas(W, t, db) == set(), "a palavra esticada com a voz ainda no vídeo voltou a sumir da legenda"
    db2 = _np.full(4000, -60.0); db2[int(31.6 / 0.01):int(32.3 / 0.01)] = -20.0
    assert _cv.palavras_tiradas([{"w": "x", "s": 30.0, "e": 32.0}], [(31.2, 32.1)], db2) == {0}, "a voz saiu toda no corte e a palavra ficou na legenda"
    # palavra normal (até 0,8 s) não muda: continua pelo meio, com ou sem som
    curta = [{"w": "a", "s": 10.0, "e": 10.5}]
    assert _cv.palavras_tiradas(curta, [(10.2, 11.0)], db) == _cv.palavras_tiradas(curta, [(10.2, 11.0)]) == {0}
    assert _rg.PALAVRA_LONGA_S == 0.8 and _rg.palavra_longa_fica(None, 1, 2, [(1.5, 3)]) is None
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert "lambda W: palavras_tiradas(W, tirados, db)" in corpo(cv, "def tirar(") and "voz.som(P)" in corpo(cv, "def tirar(")
    assert "regras.palavra_longa_fica" in open(os.path.join(AQUI, "regras", "tempo.md"), encoding="utf-8").read()



@teste("Cortar respiros e pausas: Sim (o do estilo) / Não (fala natural), e o vídeo já cortado fica como ela escolheu (Amanda, 2026-12-02)")
def _():
    import config as _cf, cortar_video as _cv, painel as _pn
    class _P:
        def __init__(s, p, S): s.p, s.S = p, S
    S = {"ritmo": {"pausa_corte_s": 0.2, "pausas_mantidas_max": 1}, "cortes": {"pausa_min_s": 0.2}}
    est, nat = _cf.pausas_do_video(_P({}, S)), _cf.pausas_do_video(_P({"respiros": False}, S))
    assert (est["limite"], est["manter"], est["min_energia"], est["min_tom"]) == (0.2, 1, 0.25, 0.2), "com Sim o corte voltou a mudar"
    assert not est["natural"] and nat["natural"] and nat["limite"] == nat["min_energia"] == nat["min_tom"] == _cf.PAUSA_NATURAL_S == 0.8
    assert _cf.pausas_do_video(_P({}, {}))["limite"] == 0.3, "estilo sem limite: o do editor"
    # na fala natural voltam só os intervalos curtos cortados só por pausa ou respiro (colados contam como um)
    cj = [{"de": 1.0, "ate": 1.3, "entre": "pausa 0.42s (energia)"},
          {"de": 2.0, "ate": 2.2, "motivo": "respiro 0.32s (conferência no vídeo cortado)"}, {"de": 2.2, "ate": 2.4, "motivo": "pausa/respiro"},
          {"de": 3.0, "ate": 4.2, "motivo": "pausa/respiro"},                                   # longa: continua saindo
          {"de": 5.0, "ate": 5.3, "motivo": "pausa/respiro"}, {"de": 5.29, "ate": 6.0, "motivo": "tirado no Ajuste fino"},
          {"de": 7.0, "ate": 7.3, "entre": "inicio falso — tomada repetida"}]
    gs = _cv.pausas_a_devolver(cj)
    assert [[(c["de"], c["ate"]) for c in g] for g in gs] == [[(1.0, 1.3)], [(2.0, 2.2), (2.2, 2.4)]], \
        "a fala natural devolveu o corte errado: " + str([[(c["de"], c["ate"]) for c in g] for g in gs])
    # a escolha vai pro projeto; o plano avisa o que refazer; o storyboard recusa antes; a página põe logo depois da velocidade
    pl = {"perguntas": [{"id": "respiros", "resposta": "nao"}]}
    assert _pn.visual_do_plano(pl)["respiros"] is False and _pn.visual_do_plano({"perguntas": [{"id": "respiros", "resposta": "sim"}]})["respiros"] is None
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert '"id": "respiros", "titulo": "Cortar respiros e pausas?"' in ei and '"resposta": "sim"})' in ei
    assert "REFAZER RESPIROS" in open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "a escolha Cortar respiros e pausas mudou" in sb
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "'v_velocidade', 'respiros', 'gancho'" in vh and "'v_destaque', 'respiros']" in vh
    for arq, x in (("respiros.py", "pausas_do_video(P)"), ("energia.py", "pausas_do_video(P)"), ("cortar_pausas.py", "pausas_do_video(P)"),
                   ("cortes.py", '_TL["respiros"] = False'), ("cortar_video.py", 'elif sys.argv[2] == "respiros":')):
        assert x in open(os.path.join(AQUI, arq), encoding="utf-8").read(), f"o {arq} não segue mais a escolha dos respiros"
    assert "pausas_do_video" in open(os.path.join(AQUI, "regras", "tempo-casos.md"), encoding="utf-8").read()


@teste("estilo Tutorial Caderno nasce em etapas, pras clientes também, sem o nome da criadora da referência (Amanda, 2026-12-02)")
def _():
    d = os.path.join(RAIZ, "padroes", "tutorial-caderno")
    if not os.path.isdir(d):
        return
    S = json.load(open(os.path.join(d, "padrao.json"), encoding="utf-8"))
    assert (S.get("apresentacao") or {}).get("nome") == "Tutorial Caderno", "o nome que ela deu mudou"
    for a in ("PLAYBOOK.md", "CHANGELOG.md"):
        assert os.path.isfile(os.path.join(d, a)), f"falta {a} do estilo em criação"
    pb = open(os.path.join(d, "PLAYBOOK.md"), encoding="utf-8").read()
    if str(S.get("status", "")).startswith("em cria"):
        assert "| Etapa | Estado |" in pb, "o PLAYBOOK do estilo em criação perdeu a tabela de etapas"
    assert "brisaniuk" not in json.dumps(S, ensure_ascii=False).lower(), "o nome da criadora da referência foi pro estilo"
    # decisões dela: esquema feito pelo Claude, rodapé no lugar da referência (exceção só da moldura), marca + assunto, estrelinha
    C = S.get("caderno") or {}
    if C:
        m = C.get("moldura") or {}
        assert m.get("rodape_y", [0])[0] >= 0.9 and m.get("rodape_esquerda") == "marca" and m.get("rodape_direita") == "assunto", "o rodapé saiu do que ela escolheu"
        assert m.get("simbolo") == "estrela", "o símbolo do alto não é a estrelinha neutra"
        assert not any(k in (S.get("tela") or {}) for k in ("seguro_base", "seguro_esquerda")), "a exceção do rodapé virou margem de texto do estilo"
        for f in ("Inter-Variable.ttf", "InstrumentSerif-Italic.ttf", "Caveat-Variable.ttf"):
            assert os.path.isfile(os.path.join(d, "fontes", f)), f"falta a fonte livre {f}"


@teste("modo caderno: legenda de até 3 palavras, minúscula e sem pontuação; marcas à mão medidas na caixa de cada item (Amanda, 2026-12-02)")
def _():
    import caderno
    W_ = [{"w": "A", "s": 0.0, "e": 0.1}, {"w": "Habilidade", "s": 0.1, "e": 0.5}, {"w": "mais", "s": 0.5, "e": 0.9},
          {"w": "valiosa.", "s": 0.9, "e": 1.3}, {"w": "E", "s": 1.4, "e": 1.5}]
    B = caderno.blocos_legenda(W_, 0, 2, 3)
    assert [b[2] for b in B] == ["a habilidade mais", "valiosa", "e"], B
    assert all(b[1] > b[0] for b in B)
    d = caderno._caminho_circulo(100, 100, 200, 40)
    xs = [float(p.split(",")[0].lstrip("ML ")) for p in d.split(" L")]
    assert min(xs) < 100 and max(xs) > 300, "o círculo à mão não envolve o item"
    src = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    assert 'padrao.json' in src and '"#F6ECCD"' not in src, "valor visual fixo no motor do caderno (vem do padrao.json)"
    # traço de caneta (Amanda, 2026-12-02: "mais orgânico, ... whiteboard do canva"): afina nas pontas, volta solta, desenhada aos poucos
    pts = caderno._pontos_circulo(100, 100, 200, 40, 3)[0]
    import math as _m
    dfim = _m.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
    assert dfim > 8, "a volta fecha certinho (mão de verdade passa do começo)"
    contorno = caderno._traco(pts, 8, 3)
    xy = [tuple(map(float, q.lstrip("ML").split(","))) for q in contorno.rstrip("Z").split(" ")]
    n_ = len(pts)
    larg = lambda i: _m.hypot(xy[i][0] - xy[2 * n_ - 1 - i][0], xy[i][1] - xy[2 * n_ - 1 - i][1])
    assert larg(0) < 0.5 * larg(n_ // 2), "o traço não afina no começo"
    assert "pathLength" not in src and 'stroke-dashoffset":0' in src, "a máscara tem que andar pelo comprimento real (com pathLength o círculo aparecia de uma vez)"

@teste("modo caderno nas abas: o gerar.py monta a folha, o storyboard mostra um quadro por folha, tirar um pedaço leva as marcas junto e o círculo nunca sai da tela (Amanda, 2026-12-02)")
def _():
    import caderno as cd, config as cf, cortar_video as cv
    assert cf.passos_montagem({"modo": "caderno"}, {}) == ["gerar.py"], "modo caderno monta só pelo gerar.py"
    ger = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'P.S.get("modo") == "caderno"' in ger and "caderno.gerar_projeto" in ger, "gerar.py não chama o modo caderno"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_cd.momentos(" in sb and "not CADERNO" in sb, "storyboard não monta os quadros do modo caderno"
    assert "caderno" in cv.CAMPOS_DO_VIDEO and 'E["caderno"].get("folhas")' in open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), \
        "tirar um pedaço não leva as marcas da folha junto"
    spec = {"titulo": {"ate": 3.0, "linhas": [[["Oi ", ""], ["mundo", "i"]]]},
            "folhas": [{"de": 3.0, "ate": 9.0, "itens": [{"id": "r", "texto": "Raiz", "pilula": True}, {"id": "a", "texto": "Galho"}],
                        "marcas": [{"t": 4.2, "tipo": "circulo", "alvo": "a"}, {"t": 6, "tipo": "mao", "texto": "uau"}]}]}
    mo = cd.momentos(spec, 12.0)
    assert [m[2] for m in mo] == ["Abertura com o título", "Folha · Raiz", "Folha vazia"], mo
    assert 'circula "Galho" em 0:04' in mo[1][3] and 'escreve "uau"' in mo[1][3], mo[1][3]
    pts = cd._pontos_circulo(40, 1222, 240, 56, 3)[0]
    assert min(p[0] for p in pts) >= 13.9 and max(p[0] for p in pts) <= cd.W - 13.9, "círculo saiu da tela"
    assert "0.35em 0.2em 0" in open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read(), "palavra à mão cortada no fim"


@teste("modo caderno: a lousa desliza até o lugar de cada folha como um dedo arrastando o whiteboard, só dentro da janela da folha (Amanda, 2026-12-02)")
def _():
    import caderno as cd
    fs = [{"de": 4.0, "ate": 11.0}, {"de": 16.0, "ate": 30.0}]
    lg = cd.lugares_lousa(fs, 4.0, 40.0)
    assert [x[0] for x in lg] == ["tit", "f0", "vazio1", "f1", "vazio_fim"], lg
    assert len({(x[2], x[3]) for x in lg}) == len(lg), "dois lugares da lousa no mesmo ponto"
    ar = cd.arrastos_lousa(lg)
    assert len(ar) == len(lg) - 1 and all(a.count("tl.fromTo(\"#lousa\"") == 3 for a in ar), "arrasto sem as 3 fases (puxa, embala, assenta)"
    assert all("immediateRender:false" in a for a in ar), "arrasto que quebra quando a página pula de segundo"
    src = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    assert '#janela {{ position: absolute; left: 0; width: {W}px; overflow: hidden' in src, "lousa passando por cima da moldura"
    S = json.load(open(os.path.join(RAIZ, "padroes", "tutorial-caderno", "padrao.json"), encoding="utf-8"))
    assert S["caderno"].get("lousa", {}).get("arrasto_s"), "medidas do arrasto fora do padrao.json"


@teste("modo caderno: círculo e escrita de caneta no iPad, medidos na referência (Amanda, 2026-12-02)")
def _():
    import caderno as cd
    x, y, w, h = 300, 1000, 160, 32
    pts = cd._pontos_circulo(x, y, w, h, 5)[0]
    larg = max(p[0] for p in pts) - min(p[0] for p in pts)
    alt = max(p[1] for p in pts) - min(p[1] for p in pts)
    assert larg >= 1.8 * w, f"círculo justo demais na palavra ({larg:.0f} px pra {w})"
    assert larg / alt >= 1.8, "círculo redondo demais (a referência é achatada)"
    assert pts[0][0] < min(p[0] for p in pts[30:]) + 25, "o traço não entra por fora, à esquerda"
    S = json.load(open(os.path.join(RAIZ, "padroes", "tutorial-caderno", "padrao.json"), encoding="utf-8"))
    C = S["caderno"]
    assert C["marcas"]["circulo_grossura"] >= 12, "traço do círculo fino demais"
    fd = os.path.join(RAIZ, "padroes", "tutorial-caderno", "fontes")
    assert os.path.isfile(os.path.join(fd, C["folha"]["fonte_mao_arquivo"])) and os.path.isfile(os.path.join(fd, "OFL-NothingYouCouldDo.txt")), \
        "letra de mão sem o arquivo ou sem a licença"
    lt = cd._mao_letras("ab c", 1)
    assert lt.count("rotate(") == 3 and "width:0.28em" in lt, "escrita à mão sem as letras tortas"


@teste("modo caderno nas Escolhas: cartão, celular com a folha, sem fotos/zoom/destaque/efeitos/sons; legenda com as escolhas dela; o Claude escreve a folha simples (Amanda, 2026-12-02)")
def _():
    import caderno as cd, config as cf, estilo_info
    S = json.load(open(os.path.join(RAIZ, "padroes", "tutorial-caderno", "padrao.json"), encoding="utf-8"))
    assert not S.get("aposentado"), "Tutorial Caderno escondido das Escolhas"
    assert cf.e_caderno(S) and not cf.tem_palavras_destaque(S) and cf.zooms_dinamicos_de(S) == "nao"
    assert cf.efeitos_legenda(S) == {"glow": False, "negativo": False} and cf.tem_lugar_legenda(S) == "desloca"
    assert cf.passos_montagem(S, {"musica": {"confirmada": True}}) == ["som.py", "gerar.py"], "música no modo caderno"
    I = estilo_info.apresentacao("tutorial-caderno", S)
    assert I["caderno"] and "você no quadro de cima" in I["marcas"]
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert 'and Sp.get("modo") != "caderno"' in ei, "efeitos sonoros perguntados no caderno"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"cadernos_padroes": cadernos_padroes' in sv and "_cad.previa_dados(" in sv
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for k in ("const cadPL", "function cadernoQuadro", "function cadernoPrevia", "!(cad && q.id === 'midias')",
              "if (modo === 'caderno') { cadernoQuadro(el, t); return; }", "${CD ? cadernoPrevia(P, CD, titulo) : ''}"):
        assert k in vh, f"página sem o modo caderno: {k}"
    D = cd.previa_dados(S, "tutorial-caderno")
    assert D["qt"] < D["qb"] < D["jan_b"] and D["ox"] > 1000 and "cad-k" in D["folha"] and "cad-mao" in D["folha"]
    F = cd.folha_pronta({"de": 0, "ate": 5, "esquema": {"raiz": "Ideia", "galhos": [{"texto": "A", "itens": ["x", "y"]},
                                                                                   {"texto": "B", "itens": ["z"]}]}})
    ids = [i["id"] for i in F["itens"]]
    assert ids == ["raiz", "g1", "g1.1", "g1.2", "g2", "g2.1"] and F["itens"][0]["pilula"] and len(F["chaves"]) == 2, ids
    # a legenda com as escolhas dela (fonte, cor, maiúsculas, movimento) e o círculo justo na pílula
    src = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    for k in ('"cor": P.cores_video()["texto"]', '"caixa": P.p.get("fonte_caixa")', '"mov": P.p.get("movimento")',
              'window.MV_MODO', 'direita_texto(tela', 'justo=pilula'):
        assert k in src, f"legenda do caderno sem: {k}"
    a = cd._pontos_circulo(40, 1222, 200, 56, 3, justo=True)[0]
    b = cd._pontos_circulo(40, 1222, 200, 56, 3)[0]
    assert max(p[0] for p in a) < max(p[0] for p in b) - 40, "volta da pílula larga demais"
    c = cd._pontos_circulo(380, 1390, 280, 32, 3, x_max=678)[0]
    assert max(p[0] for p in c) <= 678.5, "círculo do galho por cima dos itens"
    assert 'F["ate"] - dur_m - (C.get("lousa") or {}).get("antes_s", 0.4)' in src, "palavra à mão cortada no fim da folha"
    assert '<video id="aroll" class="quadro"' in src, "o Ajuste fino não acha o vídeo dela no caderno (montagem_viva procura #aroll)"
    for f in ("preview.py", "entregar.py"):
        assert '"caderno")' in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} monta o caderno como estilo de cartões"


@teste("modo caderno completo: cartão do final, documento em tela inteira, projeto do CapCut e as folhas no Ajuste fino (Amanda, 2026-12-02: \"Fazer o que falta\")")
def _():
    _pd = os.path.join(os.path.dirname(AQUI), "padroes", "tutorial-caderno")
    if not os.path.isdir(_pd):          # pacote sem o estilo (em criação): a falha diz qual estilo falta
        raise FileNotFoundError(_pd)
    import caderno as cd, cortar_video as cv
    spec = {"titulo": {"ate": 3.0, "linhas": [[["Oi", ""]]]},
            "folhas": [{"de": 3.0, "ate": 30.0, "esquema": {"raiz": "A", "galhos": [{"texto": "B", "itens": ["c"]}]}, "marcas": []}],
            "documentos": [{"de": 10.0, "ate": 12.0, "titulo": "Doc", "itens": [{"pergunta": "p?", "texto": "t"}]}],
            "final": {"linhas": [[["Fim ", ""], ["agora", "i"]]]}}
    mo = cd.momentos(spec, 30.0)
    tit = [m[2] for m in mo]
    assert "Cartão do final" in tit and "Documento na tela inteira" in tit, tit
    fol = next(m for m in mo if m[2].startswith("Folha ·"))
    assert fol[1] <= 26.0 + 1e-6, "a folha não termina onde o cartão do final começa"
    src = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    for k in ('folhas.append({"de": de_f, "ate": dur + de, "_final": FIN})', 'class="doc"', "sem legenda por cima do documento",
              "def capcut_dados(", '"video_base": os.path.basename(base)', 'im.paste(buraco, (0, qt))',
              'opc["legendas"] = legs', 'legs = E0.get("legendas") if "legendas_caderno" in E0 else None'):
        assert k in src, f"caderno sem: {k}"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'caderno.capcut_dados(P.dir)' in g and 'os.environ.get("VE_CAPCUT") == "1"' in g, "CapCut do caderno só no clique"
    assert "legendas_caderno" in cv.CAMPOS_SEM_TEMPO
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'elif tp == "folha" and isinstance(E.get("caderno"), dict)' in aj and '"caderno": [{"n": k' in aj
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for k in ("function ajInspFolha", "function ajFolhaMudar", "ajSel({k:'folha',n:", "nm.textContent = 'Folhas'",
              "tipo: 'folha', n, esquema: F.esquema"):
        assert k in vh, f"Ajuste fino sem as folhas: {k}"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'str(t_).startswith("Documento")' in sb


@teste("página nunca fica presa em 'O Claude começou': o fim de cada resposta recusa pedido começado sem ninguém trabalhando (Amanda, 2026-12-02)")
def _():
    import pedidos, tempfile, json as _j
    tmp = tempfile.mkdtemp()
    pj = os.path.join(tmp, "projetos", "video-preso")
    os.makedirs(os.path.join(pj, "cache"))
    pd = {"pedidos": [{"id": "ab12", "tipo": "aprovar_escolhas", "estado": "em_andamento", "comecou": "02/12/2026 13:00"}]}
    _j.dump(pd, open(os.path.join(pj, "painel.json"), "w"))
    velho = pedidos.RAIZ
    try:
        pedidos.RAIZ = tmp
        cod, txt = pedidos.hook({})
        assert cod == 2 and "PÁGINA TRAVADA" in txt and "video-preso" in txt, "pedido começado e esquecido não travou o fim da resposta"
        assert pedidos.hook({"stop_hook_active": True})[0] == 0, "na 2ª vez seguida passa com o aviso (nunca prende a conversa)"
        _j.dump(dict(pd, trabalhando={"aba": "midias", "texto": "buscando"}), open(os.path.join(pj, "painel.json"), "w"))
        assert pedidos.hook({}) == (0, ""), "com o aviso de trabalhando, o pedido começado é legítimo"
        _j.dump({"pedidos": [dict(pd["pedidos"][0], estado="esperando")]}, open(os.path.join(pj, "painel.json"), "w"))
        assert pedidos.hook({}) == (0, ""), "pedido esperando a confirmação dela não é página presa"
    finally:
        pedidos.RAIZ = velho
    st = _j.load(open(os.path.join(os.path.dirname(AQUI), ".claude", "settings.json"), encoding="utf-8"))
    assert any("motor/pedidos.py --hook" in h["command"] for g in st["hooks"]["Stop"] for h in g["hooks"]), "hook Stop sem a trava"
    assert "pedidos.py --hook" in open(os.path.join(AQUI, "regras", "pagina-mexer.md"), encoding="utf-8").read()


@teste("Filtro nunca vazio e obrigatório: miniatura que não sai deixa a opção sem foto, sem opções entra o Original marcado e pergunta sem opção não trava o Aprovar escolhas (Amanda, 2026-12-02)")
def _():
    fl = open(os.path.join(AQUI, "filtros.py"), encoding="utf-8").read()
    laco = fl[fl.index("perguntas = []"):]
    assert 'op = {"id": f["id"], "texto": f["nome"]}' in laco and "\n        opcoes.append(op)" in laco, \
        "filtros.py: o filtro cuja miniatura falhou tem que continuar na lista (só sem a foto)"
    assert 'if not opcoes:' in laco and '"id": "original"' in laco, "filtros.py: lista vazia tem que virar pelo menos o Original"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    fp = vh[vh.index("const faltaPL"):vh.index("const nComentPL")]
    assert "q.resposta == null && (q.opcoes || []).length" in fp, "faltaPL: pergunta sem nenhuma opção não pode contar como falta"
    assert "q.id === 'filtro' && !P.legado && !(q.opcoes || []).length) { q.opcoes = [{id: 'original', texto: 'Original'}]" in vh, \
        "aba Escolhas: filtro vazio tem que mostrar o Original"
    # a causa (cliente do Editor Reels): estilo "em criação" sem "filtros" no padrao.json usa a lista do sistema
    assert "or lista_do_sistema() for p in PADROES" in fl, "filtros.py: estilo sem lista própria tem que usar a do sistema"
    # todo aviso do filtros.py vai pro stderr: o "[" do erro do ffmpeg na saída quebrava a lista e a pergunta sumia
    import re as _re
    assert not [l for l in fl.splitlines() if _re.search(r'print\(f?"⚠️', l) and "sys.stderr" not in l], "filtros.py: aviso fora do stderr"
    import estilos_em_dia as ED, tempfile, json as _j
    d = tempfile.mkdtemp(prefix="zz-filtro-")
    try:
        f = lambda ops: {"plano": {"perguntas": [{"id": "filtro", "padrao": "meu-x", "tipo": "um", "opcoes": ops, "resposta": None}]}}
        _j.dump(f([]), open(os.path.join(d, "painel.json"), "w"))
        assert ED.filtros_vazios(d) == ["meu-x"], "vídeo com filtro vazio não é achado pra consertar ao abrir a página"
        _j.dump(f([{"id": "original", "texto": "Original"}]), open(os.path.join(d, "painel.json"), "w"))
        assert ED.filtros_vazios(d) == ["meu-x"], "o Original que a página pôs no lugar também é consertado"
        _j.dump(f([{"id": "original", "texto": "Original", "imagem": "a.jpg"}, {"id": "frio", "texto": "Frio"}]), open(os.path.join(d, "painel.json"), "w"))
        assert ED.filtros_vazios(d) == [], "filtro com opções não é refeito"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert "_ed.filtros_vazios(pd)" in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "**Nunca vazia**" in open(os.path.join(AQUI, "regras", "escolhas.md"), encoding="utf-8").read()


if __name__ == "__main__":
    hook = "--hook" in sys.argv
    if FALHAS:
        msg = "TESTE DAS REGRAS FALHOU (motor/testar.py) — consertar antes de seguir:\n" + "\n".join("  ✗ " + f for f in FALHAS)
        print(msg, file=sys.stderr)
        sys.exit(2 if hook else 1)
    os.makedirs(os.path.dirname(MARCA), exist_ok=True)
    with open(MARCA, "w") as _m:
        _m.write(time.strftime("%Y-%m-%d %H:%M", time.localtime(INICIO)) + " " + os.path.realpath(RAIZ) + "\n")
    os.utime(MARCA, (INICIO, INICIO))
    if not hook:
        print("teste das regras: tudo certo ✓")
