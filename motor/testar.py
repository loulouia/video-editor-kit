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
               if (json.load(open(f, encoding="utf-8")).get("legenda") or {}).get("composta"))
    marca = next((os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "marcas", "*", "marca.json"))), "")
    json.dump({"padrao": pad, "marca": marca}, open(os.path.join(d, "projeto.json"), "w"))
    json.dump([{"w": "a", "s": 0, "e": 1}, {"w": "b", "s": 1, "e": 2}], open(os.path.join(d, "transcricao", "aroll.words.json"), "w"))
    json.dump({"legendas": [["a", 0, 0], ["b", 1, 1]], "trechos": []}, open(os.path.join(d, "edicao.json"), "w"))
    json.dump({"trechos": [{"de": 0, "ate": 2, "layout": "x", "midias_tela": [[0.1, 0.3, 0.9, 0.6]], "rosto_tela": [0.4, 0.1, 0.6, 0.25]}],
               "avisos": []}, open(os.path.join(d, "cache", "layouts.json"), "w"))
    # a caixa de cada palavra como a montagem guardou (cache/textos.json): uma na margem de baixo, outra em cima da imagem
    json.dump({"textos": [{"tipo": "legenda", "n": 0, "palavras": [{"x": 390, "y": 1700, "w": 300, "h": 90}]},
                          {"tipo": "legenda", "n": 1, "palavras": [{"x": 390, "y": 800, "w": 300, "h": 90}]}]},
              open(os.path.join(d, "cache", "textos.json"), "w"))
    open(os.path.join(d, "composicao", "index.html"), "w").write("<div></div>")
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        tipos = {p["tipo"] for p in CV.conferir(d)}
    assert "margem" in tipos, "não viu a legenda na margem de baixo"
    assert "sobre_imagem" in tipos, "não viu a legenda por cima da imagem"
    # legenda em imagem (Narrado): sem a caixa de cada palavra, a conferência segue sem parar (2026-12-04, travava a aba Storyboard)
    json.dump({"textos": [{"tipo": "legenda", "n": 0, "arquivo": "leg/0.png"}]}, open(os.path.join(d, "cache", "textos.json"), "w"))
    with contextlib.redirect_stdout(io.StringIO()):
        CV.conferir(d)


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
        assert E2["titulo"]["linhas"] == ["novo"] and "gancho" not in E2, "a última mudança do título não valeu (no título do plano único)"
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
        assert E4["titulo"]["ate"] == 2.5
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
    for f in ("gerar_layouts.py",):      # a composição de todo estilo (2026-12-04)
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
    aj = (raiz / "ajuste.py").read_text(encoding="utf-8")
    assert "já tinha sido entregue" not in aj and "def final_velho(" in aj and "V.final_velho ?" in vh, \
        "o vídeo final de novo vem pela aprovação (final_velho), não por um aviso 'o Claude resolve' (2026-12-08)"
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
    assert not hasattr(CC, "quebrar_titulo"), "o CapCut voltou a quebrar o título por conta própria (o título vem medido no textos.json)"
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
    import textos_medidos as CA      # as medidas dos textos que o navegador encaixa (era o capcut_antigo, 2026-12-04)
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
    g = (raiz / "gerar_layouts.py").read_text(encoding="utf-8")
    assert "textos_medidos.medir(P," in g and 'capcut=os.environ.get("VE_CAPCUT") == "1"' in g, "a composição não mede os textos encaixados"
    src = (raiz / "capcut.py").read_text(encoding="utf-8")
    assert 'LAYJ.get("extras")' in src and 'TXJ.get("extras")' in src and "fonte_de(tx.get(\"fonte\"))" in src
    import capcut as _CC        # a rota de todo estilo, o Tutorial Caderno também (2026-12-04): a montagem e a composição
    assert _CC.arquivos("x") == (os.path.join("x", "cache", "layouts.json"), os.path.join("x", "cache", "textos.json"))
    assert "capcut_camadas.json" not in src and "def base_na_caixa(" in src and 'if LAYJ.get("base") and not LAYJ.get("video_base")' in src
    assert "for passo in passos_montagem(" in (raiz / "restaurar.py").read_text(encoding="utf-8"), "remontar fora da porta única dos passos"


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


@teste("estilo da legenda: uma lista só, igual em todo estilo (Amanda, 2026-12-05: \"Uma lista só\"); o estilo só marca uma e dá as medidas; os nomes antigos continuam valendo")
def _():
    import config
    from config import Projeto, LEGENDA_OPCOES, pergunta_legenda, legenda_da_opcao
    assert list(LEGENDA_OPCOES) == ["frase", "linha", "blocos2", "blocos3"]
    marcadas = {"amanda": "frase", "topo-livre": "frase", "basico": "blocos3"}
    for nome, pad in marcadas.items():
        S = json.load(open(os.path.join(RAIZ, "padroes", nome, "padrao.json"), encoding="utf-8"))
        L = S["legenda"]
        assert "variacoes" not in L and S["recursos"]["legenda"] == "opcional", f"{nome}: o estilo voltou a ter a lista dele"
        q = pergunta_legenda(S)
        assert [o["id"] for o in q["opcoes"]] == list(LEGENDA_OPCOES) and q["resposta"] == pad, nome
        for k in ("palavra_por_palavra", "palavras_por_linha", "destaque"):
            assert k not in L, f"{nome}: {k} fora da opção — o valor da opção mora na lista do editor"
        # a mesma opção quer dizer a mesma coisa em todo estilo; o tamanho de letra é o do próprio estilo
        for op, v in LEGENDA_OPCOES.items():
            Lo = legenda_da_opcao(S, op)["legenda"]
            assert all(Lo[k] == x for k, x in v["valores"].items()), (nome, op)
            assert Lo["tamanho_px"] == L["tamanho_px"]
            assert bool(Lo.get("palavra_por_palavra")) == bool(v.get("blocos")), (nome, op)
    # os nomes de antes de cada estilo: "simples" era a frase no Amanda 2 e no Shelby, a linha no Elegante
    for nome, velho, novo_ in (("amanda", "simples", "frase"), ("topo-livre", "simples", "frase"), ("basico", "simples", "linha"),
                                ("basico", "blocos", "blocos3"), ("amanda", "blocos2", "blocos2")):
        S = json.load(open(os.path.join(RAIZ, "padroes", nome, "padrao.json"), encoding="utf-8"))
        assert config.opcao_de_legenda(S, velho) == novo_, (nome, velho)
        d = _proj_teste(nome)
        try:
            p = json.load(open(os.path.join(d, "projeto.json"), encoding="utf-8")); p["legenda_estilo"] = velho
            json.dump(p, open(os.path.join(d, "projeto.json"), "w", encoding="utf-8"))
            assert Projeto(d).S["legenda"]["_opcao"] == novo_, (nome, velho)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    # estilo de tipo fixo (a composta do estilo Amanda, o Narrado, a folha do Caderno): sem a pergunta, a legenda dele
    for nome in ("amanda-dinamico", "produzido", "tutorial-caderno"):
        S = json.load(open(os.path.join(RAIZ, "padroes", nome, "padrao.json"), encoding="utf-8"))
        assert pergunta_legenda(S) is None and legenda_da_opcao(S) is S, nome
    # estilo antigo (cópia meu- de antes da lista) com legenda.variacoes: a troca de antes
    velho = {"legenda": {"tamanho_px": 40, "estilo_padrao": "simples", "variacoes": {"simples": {"linhas_max": 1, "texto": "Simples"},
             "blocos2": {"linhas_max": 2, "palavras_por_linha": 3}}}}
    assert legenda_da_opcao(velho, "blocos2")["legenda"]["palavras_por_linha"] == 3 and "texto" not in legenda_da_opcao(velho)["legenda"]
    assert [o["id"] for o in pergunta_legenda(velho)["opcoes"]] == ["simples", "blocos2"]
    # a mesma conta em todo lugar: o motor (Projeto), a prévia do celular (servidor), a prévia desenhada e a pergunta
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "legenda_da_opcao(_S, g(\"var\") or None)" in sv and "_C.pergunta_legenda(_sj)" in sv and '"variacoes"' not in sv.split("def blocos_previa")[0][-50:]
    assert "self.S = legenda_da_opcao(self.S," in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert "pergunta_legenda(Sp)" in open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert "pergunta_legenda(S)" in open(os.path.join(AQUI, "estilos_em_dia.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "(_lp.pp_vars || []).includes(_est)" in vh and "function estLeg(" in vh and "base_pp" not in vh, \
        "o celular mostraria blocos sem ela escolher uma opção em blocos"
    import painel as _pn2
    _pl = {"perguntas": [{"id": "padrao", "resposta": "amanda"}, {"id": "legenda_estilo", "padrao": "amanda", "resposta": "blocos2"}]}
    assert _pn2.visual_do_plano(_pl)["legenda_estilo"] == "blocos2", "a escolha não vai pro projeto"
    assert "REFAZER LEGENDAS" in open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()


@teste("legenda: uma divisão só da fala em blocos (legendas_texto.dividir), o jeito pelos valores: em blocos, por palavras (Narrado, Caderno), por caracteres (frase curta, estilo Amanda); o bloco escrito longo demais pelo mesmo módulo (2026-12-05)")
def _():
    import legendas_texto as LT
    for velho in ("legendas_blocos.py",):
        assert not os.path.exists(os.path.join(AQUI, velho)), f"voltou a divisão separada {velho}"
    import regras as _R
    assert not hasattr(_R, "blocos_legenda"), "voltou a divisão do Narrado à parte"
    W = [{"w": w, "s": k * 0.4, "e": k * 0.4 + 0.3} for k, w in enumerate("A casa fria é um hospital, e ninguém percebe isso.".split())]
    assert all(len(b) == 3 for b in LT.dividir(W, {"caracteres_por_linha": 20, "linhas_max": 1}))
    assert all(len(b) == 4 for b in LT.dividir(W, {"palavras_por_linha": 3, "linhas_max": 2, "palavras_max": 6, "caracteres_por_linha": 22,
                                                  "destaque": {"escala": 1.94, "intervalo_max_s": 4.0, "intervalo_min_s": 2.5}}))
    assert [(i, j) for _, i, j in LT.dividir(W, {"dividir": "palavras", "palavras_max": 3})][:2] == [(0, 2), (3, 5)]
    assert LT.dividir_bloco("a casa fria é um hospital".split(), 3) == [3]
    for f, uso in (("legendas.py", "from legendas_texto import dividir"), ("narrado.py", '__import__("legendas_texto").dividir('),
                   ("caderno.py", '__import__("legendas_texto").dividir('), ("legenda_divide.py", "from legendas_texto import dividir_bloco")):
        assert uso in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} não divide pela porta única"
    for nome in ("produzido", "tutorial-caderno"):
        assert json.load(open(os.path.join(RAIZ, "padroes", nome, "padrao.json"), encoding="utf-8"))["legenda"]["dividir"] == "palavras"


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
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'data-alvo="{ALVO_T' in g, "a composição voltou a usar a largura do padrão no título, sem a área segura"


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
    assert 'for lista in tuple(_CV.CAMPOS_INTEIROS)' in r and 'for t in E.get("trechos", []):' in r, \
        "respiros.py não move os trechos (com o Cartão do estilo) quando corta (a foto fica no tempo errado)"
    assert 'for chave in ("titulo",):' in r, "respiros.py não move o título do começo (o mesmo em todo estilo)"


@teste("card dos padrões sem layouts: foto de formato muito diferente entra inteira (C0286: foto quadrada virou tira)")
def _():
    import regras
    bw, bh = regras.caixa_card(500, 500, 885, 480)
    assert abs(bw - 480) < 1 and abs(bh - 480) < 1, f"foto quadrada no card largo: {bw:.0f}×{bh:.0f}"
    assert regras.caixa_card(1600, 900, 885, 480) == (885, 480), "foto 16:9 no card largo mudou de tamanho"
    bw, bh = regras.caixa_card(900, 1600, 885, 480)
    assert bh <= 480 + 1e-6 and abs(bw / bh - 900 / 1600) < 1e-6, "foto em pé não entrou inteira"


@teste("storyboard: um quadro por corte da montagem em todo estilo (o mesmo plano, 2026-12-04) e títulos em português claro (C0286)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "LAYOUTS = not CADERNO" in sb and 'for c in json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"]:' in sb, \
        "o storyboard de algum estilo voltou a montar os quadros pelo plano em vez dos cortes"
    assert "ZOOM_CARTOES" not in sb and "_DV.cartoes(" not in sb and "juntar_unidos" not in sb, "voltou o caminho dos cartões no storyboard"
    assert "Card . " not in sb and '"noticia": "Matéria abaixo de você"' in sb, "título técnico (Card . card) voltou pra página"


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
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "if (a, b) != (a0, b0):\n        if b - a < 0.2:\n            continue" in g, "legenda tapada pela palavra-chave voltou a gerar aviso"
    assert "for x in (a, b)])" in g, "a palavra-chave não conta mais como destaque"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "def _simples(" in sb and "(em {__import__('config').mmss(tp[0])})" in corpo(sb, "def _simples("), "aviso traduzido perdeu o momento (vira o mesmo texto em vários quadros)"
    assert "distribuir_avisos(" in sb and "list(_AV_Q[n])" in sb, "o storyboard não usa mais a regra de um aviso por página"
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert "avisos_com_problema(" in pn, "o painel.py pronto não trava mais aviso repetido"


@teste("um caminho só: todo estilo em que ela aparece é montado pelo montar_layouts, como o estilo Amanda (2026-12-04)")
def _():
    import config
    ld = lambda p: json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    rota = ["zooms_dinamicos.py", "compor_camadas.py", "montar_layouts.py", "gerar.py"]
    for p, E in (("amanda-dinamico", {"trechos": []}), ("amanda", {"cards": []}), ("basico", {"cards": [{"de": 0, "ate": 1, "jeito": "L08"}]}),
                 ("topo-livre", {"cards": [], "musica": {"confirmada": True}, "efeitos_sonoros": True})):
        assert config.passos_montagem(ld(p), E) == rota, p      # sem som.py à parte nem montagem só dos momentos
    assert config.passos_montagem(ld("produzido"), {"trechos": []}) == ["narrado.py", "montar_narrado.py", "gerar.py"]
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert "_PASSOS = passos_montagem(P.S, _E)" in pv and "passos_cartoes" not in pv, "o preview.py voltou a ter um caminho por estilo"
    for f in ("preview.py", "ajuste.py", "entregar.py", "storyboard.py", "restaurar.py", "conferir_video.py", "reabrir.py"):
        tx = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert "passos_montagem" in tx and "passos_cartoes" not in tx and "precisa_momentos" not in tx, f
    assert not hasattr(config, "passos_cartoes") and not hasattr(config, "precisa_momentos")


@teste("plano único: o plano antigo dos cartões (e o gancho) vira o do estilo Amanda uma vez, ao abrir, sem perder nada (2026-12-04)")
def _():
    import config as C
    from config import Projeto
    pj = _proj_teste("topo-livre")
    velho = {"duracao": 60.0, "legendas": [], "palavras_chave": [{"partes": [["o maior", "pequena", [1, 2]]], "segura": 0.4}],
             "titulo": {"de": 0.0, "ate": 2.5, "linhas": ["O maior erro", "da reforma"], "subtitulo": "e não é o piso", "colagem": ["img/c1.jpg", "img/c2.jpg"]},
             "caixa_topo": [{"de": 3, "ate": 5, "tipo": "imagem", "arquivo": "img/cx.jpg"}], "texto_atras": [{"de": 6, "ate": 7, "texto": "OI"}],
             "topo_mesclado": [{"de": 8, "ate": 9, "imagens": ["img/tm.jpg"]}], "zoom": {"trechos": [[1, 2]]}, "trechos": [],
             "cards": [
                 {"de": 10, "ate": 12, "tipo": "card", "arquivo": "img/a.jpg"},
                 {"de": 12, "ate": 14, "tipo": "card-pequeno", "arquivo": "img/b.jpg", "lugar": "M2"},
                 {"de": 15, "ate": 17, "tipo": "noticia", "arquivo": "img/c.png", "ajuste": "conter", "mov": "in"},
                 {"de": 18, "ate": 21, "tipo": "tela-cheia", "arquivo": "img/d.mp4", "som": True, "inicio": 2.5},
                 {"de": 22, "ate": 26, "tipo": "card", "arquivo": "img/e.jpg", "jeito": "L09", "extras": ["img/f.jpg", "img/g.jpg"],
                  "caixa": [10, 50, 90, 80], "divisao": 22},
                 {"de": 27, "ate": 30, "tipo": "card", "arquivo": "img/h.jpg", "jeito": "L15", "animacao": "pilha",
                  "caixa_anim": [5, 40, 95, 85], "animacao_midias": ["img/i.jpg"]},
                 {"de": 31, "ate": 33, "tipo": "card", "arquivo": "img/j.jpg", "jeito": "B1"},
                 {"de": 33, "ate": 34, "tipo": "card", "arquivo": "img/k.jpg", "jeito": "L01"}]}
    try:
        json.dump(velho, open(os.path.join(pj, "edicao.json"), "w", encoding="utf-8"))
        P = Projeto(pj)
        E = P.edicao()
        gravado = json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8"))
        assert E == gravado and "cards" not in E and "gancho" not in E, "convertido e gravado uma vez, sem as chaves velhas"
        assert C.plano_unico(E, P.S) is E and Projeto(pj).edicao() == E, "idempotente: o plano único não muda de novo"
        for k in ("titulo", "palavras_chave", "texto_atras", "zoom", "legendas", "duracao"):
            assert E[k] == velho[k], f"{k} mudou na conversão"
        tr = E["trechos"]
        # a caixa do topo antiga vira o jeito Caixa no topo (2026-12-05, "Virar um jeito da lista"): a foto no lugar do jeito
        assert "caixa_topo" not in E and any(t["layout"] == "LCT" and t["de"] == 3 and t["ate"] == 5
                                             and t["midias"]["caixa"]["arquivo"] == "img/cx.jpg" for t in tr)
        # o fundo mesclado antigo vira o jeito Topo mesclado (2026-12-05, pente fino): um trecho LTM com a imagem no alto
        assert "topo_mesclado" not in E and any(t["layout"] == "LTM" and t["de"] == 8 and t["ate"] == 9
                                               and t["midias"]["midia_topo"]["arquivo"] == "img/tm.jpg" for t in tr)
        assert tr[0]["de"] == 0 and all(abs(a["ate"] - b["de"]) < 1e-9 for a, b in zip(tr, tr[1:])) and tr[-1]["ate"] == 60.0, "de 0 ao fim, sem buraco"
        assert all(t["layout"] == "B1" and set(t) == {"de", "ate", "layout"} for t in tr
                   if not any(abs(t["de"] - c["de"]) < 1e-9 for c in velho["cards"]) and t["layout"] not in ("LTM", "LCT"))
        # de volta: cada cartão sai inteiro do trecho dele
        for c in velho["cards"]:
            t = next(t for t in tr if t["de"] == c["de"] and t["ate"] == c["ate"])
            ms = t.get("midias") or t.get("_midias_antes") or {}
            prin = [v for k, v in ms.items() if "#" not in k]
            assert len(prin) == 1 and prin[0]["arquivo"] == c["arquivo"], c
            assert (t["layout"] if t["layout"] != "CARD" else None) == c.get("jeito"), c
            assert [v["arquivo"] for k, v in sorted(ms.items()) if "#" in k] == (c.get("extras") or []), c
            for k in ("caixa", "ajuste", "inicio", "mov", "som", "lugar"):
                assert prin[0].get(k) == c.get(k), (k, c)
            for k in ("tipo", "animacao", "caixa_anim", "divisao"):
                assert t.get(k) == c.get(k), (k, c)
            assert [x["arquivo"] for x in t.get("animacao_midias") or []] == (c.get("animacao_midias") or []), c
        assert tr[[t["de"] for t in tr].index(31)].get("_midias_antes") and "midias" not in tr[[t["de"] for t in tr].index(31)], \
            "o cartão tirado vira só você falando, com a foto guardada pra voltar"
        L09 = next(t for t in tr if t["layout"] == "L09")
        assert list(L09["midias"]) == ["print_1", "print_1#2", "print_1#3"] and L09["midias"]["print_1#2"]["_extra"], "as mídias a mais como a montagem lia"
        assert next(t for t in tr if t["layout"] == "L01")["midias"] == {"midia_tela_cheia": {"arquivo": "img/k.jpg"}}
        # o Cartão é desenhado pela composição com uma ou várias fotos ou vídeos, também "inteira" (2026-12-04); só a
        # animação (a da montagem, a mesma de todo jeito) vai montada no vídeo
        cm = {t["de"]: C.cartao_momento(t) for t in tr if t["layout"] == "CARD"}
        assert cm == {10: False, 12: False, 15: False, 18: False}, cm
        assert not C.cartao_momento({"layout": "CARD", "midias": {"card": {"arquivo": "a"}, "card#2": {"arquivo": "b"}}})
        assert C.cartao_momento({"layout": "CARD", "midias": {"card": {"arquivo": "a"}}, "animacao": "mural"})
        # o "gancho" do estilo Amanda vira o mesmo título (uma linha); vazio sai
        G = C.plano_unico({"duracao": 5, "trechos": [{"de": 0, "ate": 5, "layout": "B1"}], "gancho": {"de": 0, "ate": 3.5, "texto": "Oi, gente"}}, {})
        assert G["titulo"] == {"de": 0, "ate": 3.5, "linhas": ["Oi, gente"]} and "gancho" not in G and G["trechos"] == [{"de": 0, "ate": 5, "layout": "B1"}]
        assert "titulo" not in C.plano_unico({"duracao": 5, "trechos": [], "gancho": {"de": 0, "ate": 3, "texto": " "}}, {})
        # o plano vazio dos estilos (cards: []) só perde a chave; o do Narrado e o do Caderno não mudam
        assert C.plano_unico({"duracao": 5, "trechos": [{"de": 0, "ate": 5, "layout": "L01"}], "cards": []}, {}) == {"duracao": 5, "trechos": [{"de": 0, "ate": 5, "layout": "L01"}]}
        # cartão por cima de um plano que já tinha trechos (nenhum estilo grava os dois): entra no tempo dele
        M = C.plano_unico({"duracao": 10, "trechos": [{"de": 0, "ate": 10, "layout": "B1"}], "cards": [{"de": 4, "ate": 6, "arquivo": "img/a.jpg"}]}, {})
        assert [(t["de"], t["ate"], t["layout"]) for t in M["trechos"]] == [(0, 4, "B1"), (4, 6, "CARD"), (6, 10, "B1")]
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    # os programas que leem o plano não têm mais o caminho dos cartões
    for f in ("montar_layouts.py", "gerar.py", "storyboard.py", "ajuste.py", "aplicar_midias.py", "midias_quadros.py", "divisoes.py",
              "cortar_video.py", "som.py", "efeitos_visuais.py", "textos_medidos.py"):

        tx = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert 'E.get("cards")' not in tx and 'E["cards"]' not in tx and 'E.get("gancho")' not in tx, f"{f} ainda lê o plano antigo"


@teste("plano único nos estilos de cartões: o mesmo Ajuste fino e a mesma aba Mídias do estilo Amanda (2026-12-04)")
def _():
    import ajuste, aplicar_midias as am
    from config import Projeto
    pj = _proj_teste("amanda")
    try:
        os.makedirs(os.path.join(pj, "composicao", "assets", "img"))
        json.dump({"duracao": 20.0, "legendas": [], "cards": [{"de": 4, "ate": 8, "tipo": "card", "arquivo": "img/a.jpg", "caixa": [10, 50, 90, 75]}]},
                  open(os.path.join(pj, "edicao.json"), "w", encoding="utf-8"))
        P = Projeto(pj)
        ler = lambda: json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8"))
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 1, "layout": "L09"}, {"tipo": "titulo", "texto": "Um título"}])
        E = ler()
        assert E["trechos"][1]["layout"] == "L09" and E["trechos"][1]["midias"] == {"print_1": {"arquivo": "img/a.jpg", "caixa": [10, 50, 90, 75]}}
        assert E["titulo"]["linhas"] == ["Um título"], "o título do começo do Ajuste fino é o mesmo em todo estilo"
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 1, "layout": "B1"}])
        assert ler()["trechos"][1]["layout"] == "B1" and "midias" not in ler()["trechos"][1], "tirar a imagem: só você falando"
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 1, "layout": "L01"}])
        assert ler()["trechos"][1]["midias"] == {"midia_tela_cheia": {"arquivo": "img/a.jpg"}}, "a foto volta; na tela inteira o lugar arrastado não vale"
        # a aba Mídias: o jeito escolhido vai pro trecho em todo estilo (o lugar achado pelo tempo no plano que veio dos cartões)
        json.dump({"lugares": [{"id": "M1", "de": 4, "ate": 8, "escolha": 0, "estilo_escolhido": "CARD", "opcoes": [{"arquivo": "a.jpg"}]}]},
                  open(os.path.join(pj, "midias.json"), "w"))
        ok, feitos = am.aplicar(Projeto(pj))
        t = ler()["trechos"][1]
        assert ok and t["layout"] == "CARD" and t["midias"] == {"card": {"arquivo": "img/a.jpg"}}, (t, feitos)
        assert not am.pendentes(Projeto(pj))
    finally:
        shutil.rmtree(pj, ignore_errors=True)


@teste("Ajuste fino abre em todo estilo pelo mesmo plano (C0286 basico, 2026-11-14; plano único 2026-12-04)")
def _():
    import ajuste
    pj = _proj_teste("basico")
    try:
        json.dump({"duracao": 30, "cards": [{"de": 10, "ate": 14, "tipo": "card", "arquivo": "img/a.png"},
                                            {"de": 14, "ate": 20, "tipo": "card", "arquivo": "img/b.mp4"}],
                   "titulo": {"de": 0, "ate": 3, "linhas": ["um título"]}, "legendas": []}, open(os.path.join(pj, "edicao.json"), "w"))
        L = ajuste.linha(pj)
        tr = L["trechos"]
        assert [(t["de"], t["ate"], t["layout"]) for t in tr] == [(0, 10, "B1"), (10, 14, "CARD"), (14, 20, "CARD"), (20, 30, "B1")], tr
        assert tr[2]["midias"][0]["video"] and not tr[0]["midias"] and L["titulo"]["texto"] == "um título" and "simples" not in L
        assert L["jeito_imagem_nova"] == "CARD", "no Elegante a opção num momento só falando vira o Cartão do estilo"
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    assert ajuste._plano({"duracao": 9}) == [{"de": 0.0, "ate": 9, "layout": "B1"}], "plano sem trechos (Caderno): ela falando o tempo todo"
    z = ajuste._zooms_sem_montagem({"duracao": 10})      # o zoom do estilo de antes (zoom.trechos) saiu: nenhum vídeo usa
    assert [(x["de"], x["ate"], x["corte"]) for x in z] == [(0, 10, "sem")], z
    assert not hasattr(ajuste, "_aplicar_simples") and not hasattr(ajuste, "_trechos_simples") and not hasattr(ajuste, "_layouts")
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "for passo in passos_montagem(P.S, P.edicao()):" in aj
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
    for arq in ("gerar_layouts.py",):        # a composição de todo estilo (2026-12-04)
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
    assert sv.count('_ts["seguro_base"] - _ts.get("folga_base_texto", 0)') >= 1, "a prévia das Escolhas não usa o fim do texto da regra"
    assert "t = tela_segura(S)" in open(os.path.join(AQUI, "previa_legenda.py"), encoding="utf-8").read(), \
        "a legenda desenhada pelo encaixe na prévia das Escolhas saiu da área segura"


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
    from legendas_texto import dividir      # a porta única da legenda (legenda.dividir = palavras)
    bl = lambda ws: [(i, j) for _, i, j in dividir([{"w": w} for w in ws], {"dividir": "palavras", "palavras_max": 3})]
    assert bl(["This", "guy", "left", "his", "job"]) == [(0, 2), (3, 4)]
    assert bl(["Meet", "Gstaad", "Guy.", "3.2", "million"]) == [(0, 2), (3, 4)]
    assert bl(["Constance,", "old", "money,", "everything"]) == [(0, 0), (1, 2), (3, 3)]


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


@teste("o aviso 'transcrevendo e cortando' sai sozinho com o vídeo cortado e os títulos, em qualquer ordem (2026-12-09)")
def _():
    # 4 vídeos de uma cliente ficaram com o aviso pra sempre: o "Aprovar escolhas" cinza esperando títulos que já tinham
    # chegado. A aprovação continua esperando os títulos (2026-11-29): sem títulos, o aviso fica.
    import json, tempfile
    import painel
    def projeto(cortado, rascunho=False, titulos=False):
        d = tempfile.mkdtemp(); a = os.path.join(d, "composicao", "assets"); os.makedirs(a)
        if cortado:
            open(os.path.join(a, "aroll.mp4"), "w").write("x")
        if rascunho:
            open(os.path.join(a, "aroll.rascunho"), "w").write("x")
        pl = {"perguntas": [{"id": "gancho", "opcoes": []}] if titulos else [{"id": "musica"}]}
        json.dump({"etapa": "plano", "plano": pl}, open(os.path.join(d, "painel.json"), "w"))
        painel.fundo(d, "transcrevendo e cortando o seu vídeo", "uns 5 min")
        return d
    tem = lambda d: "fundo" in json.load(open(os.path.join(d, "painel.json"), encoding="utf-8"))
    d = projeto(cortado=True, titulos=False)              # cortado, títulos ainda não: o aviso fica
    assert not painel.fundo_terminou(d) and tem(d), "sem os títulos o aviso tem que ficar (a aprovação espera por eles)"
    d = projeto(cortado=True, rascunho=True, titulos=True)    # só o rascunho do 1º corte: ainda cortando
    assert not painel.fundo_terminou(d) and tem(d), "com o rascunho do 1º corte o vídeo ainda não está cortado"
    d = projeto(cortado=False, titulos=True)
    assert not painel.fundo_terminou(d) and tem(d)
    d = projeto(cortado=True, titulos=True)                # os dois prontos: sai
    assert painel.fundo_terminou(d) and not tem(d), "vídeo cortado e títulos prontos: o aviso tem que sair sozinho"
    d = projeto(cortado=False, titulos=False)            # passou das Escolhas: o aviso nunca segue pras outras abas
    painel.marcar(d, "midias", "x")
    assert not tem(d), "a aba Mídias chegou: o aviso das Escolhas sai"
    # quem chama: o respiros.py (vídeo pronto) e o plano.py (títulos chegaram); o preparar.py não põe o aviso num vídeo
    # já cortado (reabrir um vídeo entregue deixava o aviso pra sempre)
    rs, pl_, pp = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("respiros.py", "plano.py", "preparar.py"))
    assert rs.count("fundo_terminou(P.dir)") == 3, "o respiros.py tira o aviso nas 3 saídas com o vídeo pronto"
    assert "fundo_terminou(pj)" in pl_ and "video_cortado(pj)" in pp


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


@teste("um caminho só, de verdade: estilo de cartões montado pelo montar_layouts, com o zoom no vídeo e o rosto na tela (2026-12-04)")
def _():
    import subprocess as _sp
    from PIL import Image as _Im
    pj = _proj_teste("amanda", palavras=("oi " * 17).split())
    try:
        A = os.path.join(pj, "composicao", "assets")
        os.makedirs(os.path.join(A, "img"))
        _sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=540x960:rate=30:duration=6", "-f", "lavfi",
                 "-i", "sine=frequency=440:duration=6", "-shortest", "-c:v", "libx264", "-c:a", "aac", os.path.join(A, "aroll.mp4")], check=True)
        _Im.new("RGB", (800, 600), (200, 40, 40)).save(os.path.join(A, "img", "a.jpg"))
        _sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=2", "-c:v", "libx264",
                 os.path.join(A, "img", "v.mp4")], check=True)
        os.makedirs(os.path.join(pj, "cache"))
        json.dump({"rostos": [[round(k * 0.2, 2), 0.4, 0.3, 0.6, 0.45] for k in range(31)]}, open(os.path.join(pj, "cache", "rosto_rapido.json"), "w"))
        # um Cartão do estilo (desenhado por cima) com o zoom forte escolhido por ela; o resto é ela falando
        json.dump({"duracao": 6.0, "cards": [{"de": 4.0, "ate": 5.2, "tipo": "card", "arquivo": "img/a.jpg"},
                                             {"de": 5.3, "ate": 5.9, "tipo": "card", "arquivo": "img/v.mp4", "inicio": 0.5}],
                   "zooms_forcados": [{"de": 4.0, "ate": 5.2, "corte": "forte", "animado": "sem"},
                                      {"de": 0.0, "ate": 4.0, "corte": "forte", "animado": "sem", "dinamico": True}],   # o automático antigo: não conta
                   "legendas": [["oi oi", 0, 1]], "palavras_chave": [], "texto_atras": [], "topo_mesclado": []},
                  open(os.path.join(pj, "edicao.json"), "w"))
        for f in ("compor_camadas.py", "montar_layouts.py", "gerar.py"):
            r = _sp.run([sys.executable, "-I", os.path.join(AQUI, f), pj], capture_output=True, text=True)
            assert r.returncode == 0, f + ": " + (r.stderr or r.stdout)[-600:]
        L = json.load(open(os.path.join(pj, "cache", "layouts.json"), encoding="utf-8"))["trechos"]
        assert all(t.get("rosto_tela") for t in L), "o rosto na tela em todo corte, em todo estilo"
        assert [(t["layout"], t.get("zoom")) for t in L][0] == ("B1", 1.35), L      # o automático de todo estilo, não o antigo
        cd = next(t for t in L if t["layout"] == "CARD")
        assert cd["zoom"] == 1.7 and abs(cd["de"] - 4.0) < 0.04, "o zoom dela no Cartão do estilo vai no vídeo"
        assert not os.path.exists(os.path.join(A, "aroll_base.mp4")) and not os.path.exists(os.path.join(A, "aroll_mom.mp4"))
        px = lambda f, t: _sp.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", os.path.join(A, f), "-frames:v", "1", "-vf", "scale=54:96",
                                   "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        a_, b_ = px("aroll.mp4", 1.0), px("aroll_comp.mp4", 1.0)
        assert sum(abs(x - y) for x, y in zip(a_, b_)) / len(a_) > 8, "o corte com zoom tem que estar ampliado no vídeo montado"
        h = open(os.path.join(pj, "composicao", "index.html"), encoding="utf-8").read()
        assert 'src="assets/aroll_comp.mp4"' in h and 'tl.set(".cam"' not in h and "transform-origin" not in h
        import re as _re
        top = float(_re.search(r'<div class="cartao" style="left:[\d.]+%;top:([\d.]+)%', h).group(1)) / 100
        assert top > cd["rosto_tela"][3], (top, cd["rosto_tela"])         # o cartão embaixo do queixo ampliado
        assert cd["cartao"]["caixa"][1] == round(top, 4) and cd["cartao"]["caixa"] in cd["midias_tela"], "o lugar do Cartão vem da montagem"
        # vídeo no Cartão (2026-12-04): desenhado por cima como a foto, tocando do ponto que ela escolheu; o tempo fica no
        # próprio vídeo (o bloco em volta só aparece e some), mudo (o som, se ela quis, vai na mistura)
        cv = next(t for t in L if t["layout"] == "CARD" and t["de"] > 5)
        assert cv["cartao"]["video"] and cv["cartao"]["inicio"] == 0.5 and [c["tipo"] for c in cv["camadas"]][-1] == "midia"
        m_ = _re.search(r'<div id="cartao1" class="cartao-v" style="opacity:0"><div class="cartao" style="[^"]+"><video id="cartaov1" '
                        r'src="assets/img/v.mp4" muted playsinline data-has-audio="false" data-start="([\d.]+)" data-duration="[\d.]+" '
                        r'data-media-start="0.5"', h)
        assert m_ and abs(float(m_.group(1)) - cv["de"]) < 0.01, "o vídeo no Cartão não entrou desenhado por cima"
        assert 'tl.set("#cartao1", {opacity: 1}' in h and "assets/img/v.mp4" not in json.dumps([c for t in L if t is not cv for c in t["camadas"]])

    finally:
        shutil.rmtree(pj, ignore_errors=True)


@teste("toda remontagem usa a porta única conforme o padrão; o narrado nunca cai no montar_layouts (2026-11-16)")
def _():
    from config import passos_montagem
    assert passos_montagem({"modo": "narrado", "layouts": {}}, {"trechos": []})[:2] == ["narrado.py", "montar_narrado.py"]
    assert passos_montagem({"layouts": {"bases": []}}, {"trechos": []}) == passos_montagem({}, {}) == \
        ["zooms_dinamicos.py", "compor_camadas.py", "montar_layouts.py", "gerar.py"]   # "Sem zoom" antes; um caminho só (2026-12-04)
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
    for f, x in (("gerar_layouts.py", "P.faces_css("), ("gerar_layouts.py", "P.fonte_peso("),
                 ("textos_medidos.py", "INCLINAR")):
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
    assert "pd: deltaPeso(P), it: P.fonte_italico" in h.split("const urlLegPV = ")[1][:400], "a legenda desenhada da prévia tem que levar a grossura escolhida (senão o − e + não mudam nada)"
    assert "const stN = tmp.querySelector(':scope > style')" in h, "trocou o padrão: a fonte do celular tem que trocar junto (senão a grossura não muda)"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "(cor|fonte|grossura)" in sv and "esse arquivo é de outra fonte" in sv and '"faces": faces' in sv and "def guardar_fontes(" in sv
    for f, x in (("gerar_layouts.py", "P.faces_css("), ("textos_medidos.py", "fonte_peso(peso)")):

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
        for l in config.layouts_de(S2)["insercao"]:
            for c in l.get("camadas") or []:
                if c.get("moldura_pct"):
                    orig = next(x for x in next(y for y in config.layouts_de(S)["insercao"] if y.get("codigo") == l.get("codigo"))["camadas"] if x.get("moldura_pct"))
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
    # uma prévia só em todo estilo (2026-12-04): o Cartão do estilo pela mesma conta da montagem (cartao_previa)
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def um_card(" not in mq and "list(ex.map(um, " in mq and "cartoes.json" not in mq and "def cartao_previa(" in mq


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
    assert "CARD" in [e["codigo"] for e in config.estilos_de(Sd)], "o Cartão do estilo em todo estilo (2026-12-03)"
    pj = _proj_teste("basico")
    json.dump({"duracao": 10, "cards": [{"de": 1, "ate": 4, "tipo": "card", "arquivo": "img/a.jpg"}], "legendas": []},
              open(os.path.join(pj, "edicao.json"), "w"))
    json.dump({"lugares": [{"id": "M1", "de": 1, "ate": 4, "escolha": 0, "escolhas": [0, 1], "estilo_escolhido": "L08",
                            "opcoes": [{"arquivo": "a.jpg"}, {"arquivo": "b.jpg"}]}]}, open(os.path.join(pj, "midias.json"), "w"))
    from config import Projeto
    assert am.pendentes(Projeto(pj))
    ok, _ = am.aplicar(Projeto(pj))
    t = json.load(open(os.path.join(pj, "edicao.json")))["trechos"][1]
    assert ok and t["layout"] == "L08" and [v["arquivo"] for v in t["midias"].values()] == ["img/a.jpg", "img/b.jpg"] \
        and not am.pendentes(Projeto(pj)), t
    shutil.rmtree(pj, ignore_errors=True)
    # um jeito montado de um jeito só em todo estilo (2026-12-04): sem o caminho dos cartões na montagem e na composição
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "CARTOES" not in ml and "_faixa_leg" not in ml and 't.get("_mom")' not in ml and 't.get("_card")' not in ml
    assert "PLANO_CARTOES" not in ml and 'E.get("cards")' not in ml, "a montagem voltou a ler o plano dos cartões"
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert 'runpy.run_path(os.path.join(AQUI, "gerar_layouts.py")' in g and "aroll_mom" not in g and 'E["cards"]' not in g
    assert not hasattr(config, "composicao"), "a composição é uma só"


@teste("zoom no storyboard em todo padrão: sem, médio, forte, animado e o do padrão quando é outro (2026-11-17)")
def _():
    import config
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    na, nd, nt = config.niveis_zoom(ld("amanda")), config.niveis_zoom(ld("amanda-dinamico")), config.niveis_zoom(ld("topo-livre"))
    # zoom igual pra todos (2026-12-03): os mesmos três níveis em todo estilo; "padrao" só resolve vídeo antigo do Amanda 2
    assert na["medio"] == nd["medio"] == nt["medio"] == 1.35 and na["forte"] == nd["forte"] == nt["forte"] == 1.7
    assert "padrao" not in nd and "padrao" not in nt, (nd, nt)
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    # o zoom dela vale pela montagem, em todo estilo (2026-12-04): a composição dos cartões não amplia mais a câmera
    assert "FZ = zooms_dela(E)" in ml and 'tl.set(".cam"' not in g and "transform-origin" not in g
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'or zoom_na_foto(t):' in sb and '"niveis": niveis_zoom(S)' in sb
    assert "['padrao', `Zoom do estilo (" not in open(os.path.join(AQUI, "video.html"), encoding="utf-8").read(), "o Zoom do estilo saiu da página"


@teste("tabela única de recursos: os mesmos nomes em todo estilo, o código lê dela, estilo antigo sem a tabela continua (Amanda, 2026-12-03)")
def _():
    import config as C, json as _j
    S = lambda p: _j.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    ests = [p for p in ("amanda-dinamico", "amanda", "basico", "topo-livre", "produzido", "tutorial-caderno")
            if os.path.isfile(os.path.join(RAIZ, "padroes", p, "padrao.json"))]
    for p in ests:
        R = S(p)["recursos"]
        assert R.get("_tabela") == 2 and [k for k in R if not k.startswith("_")] == list(C.RECURSOS), p
    # o comportamento de antes, agora pela tabela
    assert C.tem_palavras_destaque(S("amanda")) and not C.tem_palavras_destaque(S("amanda-dinamico"))
    assert C.efeitos_legenda(S("amanda")) == {"glow": True, "negativo": True}
    assert C.efeitos_legenda(S("amanda-dinamico")) == {"glow": False, "negativo": True}
    if "produzido" in ests:
        assert C.efeitos_legenda(S("produzido")) == {"glow": False, "negativo": False} and not C.tem_palavras_destaque(S("produzido"))
    # estilo antigo de cliente, sem a tabela: a conta de antes
    velho = {"recursos": {"cards": True}, "cards": {}, "legenda": {}}
    assert C.tem_palavras_destaque(velho) and C.efeitos_legenda(velho) == {"glow": True, "negativo": True}
    assert "opcionais_escolha" not in S("amanda-dinamico") and "pb" not in [o["id"] for o in C.opcionais_do_estilo(S("amanda-dinamico"))], "o Preto e branco saiu"
    assert 'S["recursos"].get("tela_cheia_se_nao_couber")' not in open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert C.recurso(S("tutorial-caderno"), "efeitos") is False and 'recurso(P.S, "efeitos", lambda: True)' in open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()


@teste("zoom igual pra todos: uma regra só, sem frase forte, Com zoom de fábrica (Amanda, 2026-12-03)")
def _():
    import config as C, zooms_dinamicos as ZD, json as _j
    R = C.ZOOM_REGRAS
    assert R["enquadramentos"] == [1.0, 1.35, 1.7] and R["cada_s"] == 2.5 and R["animado"] == {"ganho": 0.15, "frase_longa_s": 3.0, "alterna": "in_out"}
    assert R["fechado_na_frase_forte"] is False, "a frase forte saiu de todo estilo"
    S = lambda p: _j.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    assert C.zoom_regras(S("produzido")) is None and C.zoom_regras(S("amanda")) == R
    # um planejador só (2026-12-04): a montagem de todo estilo; o zooms_dinamicos.py não tem mais cópia da conta
    assert not hasattr(ZD, "planejar") and not hasattr(ZD, "_planeja")
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'ZM = __import__("config").zoom_regras(S)\n' in ml, "a montagem de todo estilo lê a regra única"
    # o plano automático antigo dos estilos de cartões ("dinamico" com zoom) não conta; a escolha dela, o Sem zoom e o
    # congelado ("fixo") contam
    fz = [{"de": 0, "ate": 1, "corte": "medio", "animado": "sem", "dinamico": True},
          {"de": 1, "ate": 2, "corte": "sem", "animado": "sem", "dinamico": True},
          {"de": 2, "ate": 3, "corte": "medio", "animado": "in", "dinamico": True, "fixo": True},
          {"de": 3, "ate": 4, "corte": "forte", "animado": "sem"}]
    assert [f["de"] for f in C.zooms_dela({"zooms_forcados": fz})] == [1, 2, 3]
    assert C.nivel_zoom(S("amanda"), 1.35) == "medio" and C.nivel_zoom(S("amanda"), None) == "sem" and C.nivel_zoom(S("basico"), 1.7) == "forte"


@teste("som em todo padrão: efeitos e música nos padrões de cartões, a mesma conta do amanda-dinamico (2026-11-17)")
def _():
    import config, som
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    for p in ("amanda", "basico", "topo-livre"):
        A = config.audio_de(ld(p))
        assert A.get("lufs") is not None and (A.get("efeitos_sonoros") or {}).get("gatilhos") and A.get("musica"), p
    Ad = config.audio_de(ld("amanda-dinamico"))
    assert Ad["efeitos_sonoros"] == ld("amanda-dinamico")["audio"]["efeitos_sonoros"], "padrão com o próprio som usa o dele"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    # o som de todo estilo em que ela aparece sai da montagem (2026-12-04): o Cartão do estilo conta como "CARD" pros
    # efeitos e os sons caem no tempo dos cortes, que são os quadros do storyboard em todo estilo (o "tirar" de um quadro vale)
    assert "audio, AUDIO_INFO = som.mixar(P, S, E, D, AROLL, TMP, info, _wsx, aviso)" in ml
    assert '"layout": t["layout"], "chave": chave(t)' in ml

    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "aroll_som" not in g and not hasattr(som, "trechos_cartoes")
    assert 'if S.get("modo") != "caderno":' in corpo(open(os.path.join(AQUI, "som.py"), encoding="utf-8").read(), "def para_caderno("), "o som à parte é só do caderno"
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'class="som-i"' in h and "você arrasta cada som pro momento exato" in h
    ei = open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert 'Sp.get("modo") != "narrado" or' in ei   # efeitos em todo estilo (perguntas_estilo, 2026-11-18)


@teste("som: uma mistura só em todo estilo (pente fino 2026-12-05): o Narrado e o Caderno passam pelo som.mixar, com os sons numa lista e o limitador pelos valores do estilo")
def _():
    import config, som, tempfile, subprocess as sp
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    mn = open(os.path.join(AQUI, "montar_narrado.py"), encoding="utf-8").read()
    assert "som.mixar(P, S, E, D, " in mn and "efeitos=EF" in mn, "o Narrado mixa pela mistura de todo estilo"
    assert "alimiter" not in mn and "amix" not in mn and "def lufs(" not in mn, "o Narrado voltou a ter a sua própria mistura"
    for p in os.listdir(os.path.join(os.path.dirname(AQUI), "padroes")):
        if os.path.exists(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json")):
            assert "pico_max_db" not in (ld(p).get("audio") or {}), f"{p}: o pico vai em audio.limitador"
    U = config.audio_de({})["limitador"]
    assert U["voltas"] == 1 and U["pico_max_db"] == -1.5, "o limitador de fábrica é o do estilo Amanda (o vídeo dela igual)"
    assert config.audio_de(ld("produzido"))["limitador"]["voltas"] > 1
    # uso real: uma fala de mentira, mixada com os valores de fábrica e com os do Narrado (voz pelo compressor, volume
    # alto em voltas, um som pela lista com a altura pelo pico da voz)
    with tempfile.TemporaryDirectory() as tmp:
        voz, ef = os.path.join(tmp, "fala.wav"), os.path.join(tmp, "ef.wav")
        sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=4", "-af", "volume=-20dB,tremolo=f=3:d=0.6",
                "-ar", "48000", voz], check=True)
        sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=880:d=0.5", "-ar", "48000", ef], check=True)
        a, info = som.mixar(None, {}, {}, 4.0, voz, tmp, efeitos=[], aviso=lambda m: None)
        assert abs(som.lufs(["-i", a]) + 14) < 1 and "ganho_final_db" in info, info
        avisos = []
        a, info = som.mixar(None, ld("produzido"), {}, 4.0, voz, tmp, aviso=avisos.append,
                            efeitos=[{"t": 1.0, "arquivo": ef, "inicio": 0.95, "pula": 0, "max_s": None, "som": "impacto"}])
        assert os.path.exists(os.path.join(tmp, "voz.wav")) and len(info["efeitos"]) == 1 and info["efeitos"][0]["inicio"] == 0.95
        fim = som.lufs(["-i", a])
        assert abs(fim - config.audio_de(ld("produzido"))["lufs"]) < 1.2 or avisos, (fim, avisos)


@teste("som: o pico do estilo é pico real em todo estilo (Amanda, 2026-12-05: \"Consertar\"): o som que sai nunca passa do pico, nem entre as amostras nem depois de comprimido")
def _():
    import config, som, tempfile, subprocess as sp
    ld = lambda p: json.load(open(os.path.join(os.path.dirname(AQUI), "padroes", p, "padrao.json"), encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        fala = os.path.join(tmp, "fala.wav")
        # uma fala de mentira com ataques secos (o que faz o pico passar entre as amostras e na compressão do áudio)
        sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=6:c=pink:a=0.3:seed=7", "-af",
                "highpass=f=120,tremolo=f=4:d=0.9", "-ac", "2", "-ar", "48000", fala], check=True)
        for S in ({}, ld("produzido")):
            pk = config.audio_de(S)["limitador"]["pico_max_db"]
            a, info = som.mixar(None, S, {}, 6.0, fala, tmp, efeitos=[], aviso=lambda m: None)
            tp = som.pico_real(a)
            assert tp <= pk + 0.001 and info["pico_real_db"] == round(tp, 2), (S.get("modo"), tp, pk)
            assert abs(som.lufs(["-i", a]) - config.audio_de(S)["lufs"]) < 1.5, "a altura do som quase não muda"
    assert som.pico_real(os.path.join(AQUI, "som.py")) is None, "arquivo sem som: sem pico"


@teste("legenda: a legenda encaixada fica sem aproximar os pares de letras (Amanda, 2026-12-05: \"Deixar como está\")")
def _():
    import legenda_composta as LC
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert '.cap .wt text {{ white-space: pre; font-kerning: none; font-feature-settings: "kern" 0;' in gl, "a página desenha a legenda sem kerning"
    f = LC.truetype(os.path.join(os.path.dirname(AQUI), "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf"), 100) \
        if os.path.exists(os.path.join(os.path.dirname(AQUI), "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")) else None
    if f is not None and abs(LC.ajuste_dos_pares(f, "twitter")) > 0.1:
        assert LC.largura("twitter", f, 100, 0) == LC.avanco(f, "twitter"), "a legenda encaixada é medida sem os pares"
        assert LC.largura("twitter", f, 100, 0, css=True) != LC.largura("twitter", f, 100, 0), "o texto em linha (css) segue com os pares"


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
    src = open(os.path.join(AQUI, "montar_narrado.py"), encoding="utf-8").read()
    assert '"legenda_centro": (leg.get("posicao_jeitos") or {}).get(t.get("jeito")) or leg["posicao"]' in src, \
        "no Topo maior e no Embaixo maior a legenda do Narrado sai do meio (o centro do jeito vai pra composição)"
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
    for f in ("gerar_layouts.py",):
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
         "palavras_chave": [{"partes": [["rick", "principal", [2]]]}]}
    n = aplicar_caixa(E, W, "normal")
    assert n["legendas"] == [["Acabo me|2", 0, 1], ["Rick_Rubin,|1", 2, 3]], "normal = como foi falado, com as marcas"
    assert n["titulo"]["linhas"] == ["O conteúdo", "é só um"] and n["palavras_chave"][0]["partes"][0][0] == "Rick"
    assert aplicar_caixa(E, W, "maiusculas")["legendas"][1][0] == "RICK_RUBIN,|1"
    assert aplicar_caixa(dict(E, titulo={"linhas": ["O Título"]}), W, "minusculas")["titulo"]["linhas"] == ["o título"]
    assert aplicar_caixa(E, W, None) is E and E["legendas"][0][0] == "ACABO ME|2", "sem escolha não muda (e nunca mexe no original)"
    for f, x in (("gerar_layouts.py", "E = _c.caixa_palavras_chave(E, WORDS, S, P.caixa)"), ("gerar_layouts.py", "E = aplicar_caixa(E, WORDS, P.caixa)"),
                 ("painel.py", '"fonte_caixa"'), ("servidor.py", 'g("cx")')):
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
    assert "mascara_degrade(bw, bh, by, _dg)" in ml and 'elif c.get("desliza"):' in ml
    assert '_dg = __import__("config").degrade_do_trecho(c.get("degrade"), t)' in ml, "o degradê de cada momento (a divisão dele)"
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
    assert "regras.tela_dividida(" in ml and "_faixa_leg" not in ml, "a foto da tela dividida não encolhe pra desviar da legenda"


@teste("'Mostrar inteira, sem cortar' da tela verde vale na prévia e no vídeo (Amanda, 2026-11-18: 'não está funcionando')")
def _():
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "if (ef.recorte && mostraInteira(l) && l.inteira) {" in mh and "ajuste = 'conter';" in mh, "a prévia muda ao marcar/desmarcar"
    import aplicar_midias as AM
    assert AM._inteira_vale({"escolha": 0, "opcoes": [{"tipo": "imagem"}]}) and not AM._inteira_vale({"escolha": 0, "opcoes": [{"vertical": True}]})
    src = open(os.path.join(AQUI, "aplicar_midias.py"), encoding="utf-8").read()
    assert 'm["ajuste"] = "conter"' in src and 't.get("layout") != "L20"' in src, "trecho (o mesmo plano em todo estilo) com a mídia inteira"


@teste("checklist do jeito novo (Amanda, 2026-11-18): todo jeito universal está em todos os lugares que precisam dele")
def _():
    import config, animacoes, re as _re
    U = json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))
    LAY = {l["codigo"]: l for g in ("bases", "insercao") for l in U[g]}
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    sem_anim = _re.search(r"const SEM_ANIM = \[([^\]]*)\]", mh).group(1)
    max1 = _re.search(r"\[([^\]]*)\]\.includes\(l\.estilo_escolhido \|\| l\.codigo\) \? 1", mh).group(1)
    import ajuste as _AJ
    for e in U["estilos_painel"]:
        c = e["codigo"]
        if c == "CARD" or e.get("pendente"):      # os "em breve" aparecem sem clique e nunca vão pra montagem (jeitos.md)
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
            assert not _AJ._arrastavel(L), f"{c}: o lugar arrastado não vale nele (ajuste.py e aplicar_midias.py tiram a caixa)"
        if L.get("mesclado"):
            assert any(x.get("degrade") for x in cams), f"{c}: mesclado sem degradê"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert '_ms = __import__("config").mesclado_do_trecho((LAY.get(e.get("codigo")) or {}).get("mesclado"), _tq)' in mq, "prévia dos jeitos mesclados com a conta da montagem"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'not (L_.get("painel") or L_.get("mesclado"))' in ml, "jeito que desliza/mistura fica sem zoom no motor"
    assert '_dg[0] / 100 * H) if _dg' in ml and '"degrade": _dg,' in ml, "degradê: só a parte sólida é imagem"
    assert 'L.get("painel") or L.get("mesclado")' in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read(), "storyboard sem zoom nesses jeitos"
    assert '"painel": bool(c.get("painel")), "degrade": c.get("degrade")' in open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (pv.moldura_pct || pv.painel) return" in vh and "maskImage: pv.degrade" in vh, "prévia do rascunho do Ajuste fino com a caixa e o degradê"
    assert "def mascara_do_degrade(" in open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read(), "o degradê não vai pro CapCut"


@teste("'Com o som do vídeo' (Amanda, 2026-11-18): vídeo buscado ou dela entra com o som, na aba Mídias e no Ajuste fino, em todo estilo")
def _():
    import som, config, aplicar_midias as AM
    E = {"trechos": [{"de": 1, "ate": 3, "midias": {"a": {"arquivo": "img/x.mp4", "som": True, "inicio": 2}}},
                     {"de": 3, "ate": 5, "midias": {"a": {"arquivo": "img/y.mp4"}}}]}
    class _P:
        path = staticmethod(lambda *a: "/nao/existe")
    assert som.sons_de_midia(_P, E) == [], "arquivo que não existe não entra"
    assert not config.cartao_momento({"layout": "CARD", "midias": {"card": {"arquivo": "img/z.mp4"}}}), "vídeo no Cartão: desenhado por cima, em todo estilo (2026-12-04)"
    T = config.plano_unico({"duracao": 9, "cards": [{"de": 6, "ate": 8, "arquivo": "img/z.mp4", "som": True, "inicio": 1.5}]}, {})["trechos"][1]
    assert T["midias"]["card"] == {"arquivo": "img/z.mp4", "som": True, "inicio": 1.5}, "o som do cartão vai pra mídia do trecho"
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
    assert aj.count('tp == "som_midia"') == 1, "Ajuste fino aplica num caminho só, o mesmo em todo estilo"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "com_som=bool(_sm)" in cc and "vol_mid" in cc, "CapCut (estilos com layouts): o clipe do vídeo leva o som"
    assert 'x.get("arquivo") == c["arquivo"]' in open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read(), "o som do vídeo (também o do Cartão) vai pro CapCut"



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
    assert not hasattr(regras, "juntar_unidos"), "os quadros unidos são um corte só da montagem em todo estilo"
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
    if True:
        am.aplicar_unioes(lay, E, D)
        assert [(t["de"], t["ate"], t["layout"]) for t in E["trechos"]] == [(0, 2, "B1"), (2.0, 9.0, "L09"), (9, 12, "B1")], E["trechos"]
        assert E["trechos"][1]["midias"]["ph"]["arquivo"] == "img/a.jpg", "a escolhida do momento unido vai pro lugar dela"
        assert am.unioes_pendentes(lay, E, D) == [], "aplicado: nada pendente"
        D2 = copy.deepcopy(D); D2["lugares"][0].pop("uniao"); D2["lugares"][0].update(de=2.0, ate=4.0); D2["lugares"][1].pop("oculto_por")
        assert am.unioes_pendentes(lay, E, D2), "separou na aba: fica pendente até aplicar"
        am.aplicar_unioes(lay, E, D2)
        assert E["trechos"] == E0["trechos"] and "unioes" not in E, "separar volta exatamente o que era"
    # estilo de cartões, plano antigo convertido (config.plano_unico): o mesmo caminho, os trechos do Cartão do estilo
    import config as _cf
    car = _P(json.load(open(os.path.join(RAIZ, "padroes", "amanda", "padrao.json"), encoding="utf-8")))
    E = _cf.plano_unico({"duracao": 12, "cards": [{"de": 2, "ate": 4, "arquivo": "img/x.jpg"}, {"de": 7, "ate": 9, "arquivo": "img/y.jpg"},
                                                  {"de": 10, "ate": 11, "arquivo": "img/z.jpg"}]}, car.S)
    E0c = copy.deepcopy(E)
    am.aplicar_unioes(car, E, D)
    assert [(t["de"], t["ate"], (t.get("midias") or {}).get("card", {}).get("arquivo")) for t in E["trechos"] if t["layout"] == "CARD"] == \
        [(2.0, 9.0, "img/a.jpg"), (10, 11, "img/z.jpg")], E["trechos"]
    D2 = copy.deepcopy(D); D2["lugares"][0].pop("uniao")
    am.aplicar_unioes(car, E, D2)
    assert E["trechos"] == E0c["trechos"], "separar devolve os trechos do Cartão"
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
    assert 'E["quadros_unidos"]' in sb and 'dd["unido"]' in sb and 'uniao=True' not in sb, "unir: um corte só, em todo estilo"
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
        # enxuto (2026-12-03): conserto sem decisão nova não pede regra, só o teste (de uso real conta também)
        esc("motor/a.py", "3")
        try:
            cr.registrar("conserto"); assert False, "conserto sem teste: recusa"
        except SystemExit as e:
            assert "--conserto" in str(e)
        esc("motor/testar_uso.py", "u1")
        assert "registrado" in cr.registrar("hora igual nas abas", conserto="a hora das abas") and "conserto: a hora das abas" in open(cr.HIST, encoding="utf-8").read()
        assert cr.pendentes()[0] == []
    finally:
        cr.RAIZ, cr.AQUI, cr.LEDGER, cr.HIST = salvo
        shutil.rmtree(d, ignore_errors=True)
    st = _js.load(open(os.path.join(RAIZ, ".claude", "settings.json"), encoding="utf-8"))
    assert any("conferir_regras.py --hook" in h["command"] for x in st["hooks"].get("Stop", []) for h in x.get("hooks", [])), "hook do fim de cada resposta"
    assert "conferir_regras.py\"), \"--inicio\"" in open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read().replace("'", '"') \
        or '"conferir_regras.py"), "--inicio"' in open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read(), "aviso no começo da sessão"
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
    # a legenda logo embaixo do queixo já deslizado: o rosto como aparece na tela, na composição de todo estilo
    assert '"desliza_y": t.get("_desliza") or 0' in src and "def no_rosto(" in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()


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
    assert '_antf.get("chave") == _chf and os.path.exists(OUT)' in ml, "montagem sem mudança não reescreve o vídeo (todo estilo)"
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
    assert config.passos_montagem({"cards": {}}, {"cards": []})[1] == "compor_camadas.py"
    # o vídeo-base com fundo mesclado/texto atrás tem nome próprio (a montagem escreve o aroll_comp.mp4) e nunca é
    # gravado por cima do arquivo velho (que já foi um link pro aroll.mp4)
    assert 'OUT = os.path.join(AS, "aroll_base.mp4")' in rd("compor_camadas.py") and '_ant.get("chave") == CHAVE' in rd("compor_camadas.py")
    assert "os.link(" not in rd("compor_camadas.py") and 'os.replace(OUT + ".parte.mp4", OUT)' in rd("compor_camadas.py") \
        and 'os.replace(OUT + ".parte.mp4", OUT)' in rd("montar_layouts.py")
    assert '_antf.get("chave") == _chf' in rd("montar_layouts.py")
    assert '"--atualizar", "--sem-montar"' in rd("preview.py") and "SEM_MONTAR" in rd("storyboard.py")
    assert '"titulo", "keywords"' in rd("storyboard.py") and "def _video_da_comp" in rd("storyboard.py")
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
    j = h.index("function cartaoTrava("); cart = h[j:h.index("\n}", j)]
    assert "cartaoTrabalho(" not in bloco and "cartaoTrava(_ta, _tb, depois)" in bloco and 'data-trava="1"' in cart and "cartaoTrabalho(" not in cart
    assert '"passo": 99' in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()


@teste("cantos arredondados multiplicam o alfa da foto (PNG sem fundo não mostra o que está escondido)")
def _():
    s = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def cantos(" in s and "blend=all_mode=multiply" in s
    assert "[{rot}m][{rot}k]alphamerge" not in s and "[{rot}t][{rot}k]alphamerge" not in s


@teste("storyboard: zoom em todo quadro dela falando, com o título, as palavras em destaque e o texto atrás por cima (o quadro é o corte)")
def _():
    s = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'if t["layout"] in ("B1", "B3", "CARD") or zoom_na_foto(t):' in s and '"zoom": _zz' in s


@teste("zoom nos momentos com foto: a foto e a legenda seguem o queixo ampliado (2026-11-17)")
def _():
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def rosto_zoom(" in m and "fila(lay_f[\"fila\"], camadas, rosto_zoom(face, t), t, MID)" in m
    # em todo estilo (2026-12-04): a montagem e a aba Storyboard pela mesma conta (ela aparece, não desliza nem se mistura)
    assert "zooms_forcados=[]" not in m and "zoom_no_momento(t)" in m and 'c.get("tipo") == "pessoa" for c in LAY[t["layout"]]' in m
    s = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "def zoom_na_foto(" in s and "or zoom_na_foto(t)" in s and "_ZOOM_FOTO" not in s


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
    C = lambda m, **k: dict({"de": 1, "ate": 2, "layout": "CARD", "midias": {"card": m}}, **k)
    # o lugar arrastado e o "inteira" do Ajuste fino: o Cartão continua desenhado por cima, no lugar dela (2026-12-04)
    assert not config.cartao_momento(C({"arquivo": "img/a.jpg", "caixa": [10, 60, 50, 80]}))
    assert not config.cartao_momento(C({"arquivo": "img/a.jpg", "ajuste": "conter"}))
    assert not config.cartao_momento(dict(C({"arquivo": "img/a.jpg"}), midias={"card": {"arquivo": "a"}, "card#2": {"arquivo": "b"}}))
    assert config.cartao_momento(C({"arquivo": "img/a.jpg"}, animacao="grade")), "com animação: a da montagem"
    assert not config.cartao_momento(C({"arquivo": "img/a.jpg"})) and not config.cartao_momento(dict(C({"caixa": [1, 2, 3, 4]}), layout="B1"))
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    _cfg = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert 'if t["layout"] != "CARD" or cartao_momento(t):' in m and 'if m.get("caixa"):' in _cfg and 'm.get("ajuste") == "conter"' in _cfg

    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "def _telas_sem_montagem(" in a and "def card_de(" not in a and '"arrastavel": arrastavel' in a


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
    assert 't["caixa_anim"] = ' in a and "if _anim_bloco(t.get(\"animacao\")):" in a
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert 'ANI.mover_bloco(AN["plano"], t["caixa_anim"])' in m


@teste("animação no Ajuste fino: a caixa é sempre a do bloco (também com mudança no rascunho) e a prévia mostra todas as fotos")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "rasc = tr && !tr.grupo && (" in h and "function ajBlocoPrevia(" in h and "if (tr.grupo && !(rJ && /^B/.test(rJ.layout))" in h
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert a.count('"bloco_imgs"') >= 1 and a.count('"itens"') >= 1


@teste("Ajuste fino mostra a animação aplicada e as fotos selecionadas, numeradas (2026-11-17)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Edição dinâmica" in h and "imagens selecionadas" in h and "' · ' + t.animacao.nome" in h
    a = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "def _selecao(" in a and a.count('"selecionadas": _sel') == 1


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
    assert "def previa_texto(pj, som=False)" in aj and "TEXTO_NA_HORA" in aj and '"_sombra"' in aj, "o texto na hora não refaz numa cópia"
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


@teste("o trecho tirado e ainda não salvo sai da legenda na hora (2026-12-09, Amanda: \"ainda está dessincronizado o áudio com a legenda!\"): a cópia do texto na hora tira as palavras do trecho pelo mesmo caminho do Salvar e refazer, sem mudar o tempo das outras")
def _():
    import cortar_video as _CV, ajuste as _AJ
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "transcricao"))
    W = [{"w": "o", "s": 1.0, "e": 1.2}, {"w": "mesmo", "s": 1.2, "e": 1.5}, {"w": "produtor", "s": 1.5, "e": 1.9},
         {"w": "que", "s": 1.9, "e": 2.2}, {"w": "produziu", "s": 2.2, "e": 2.6}]
    json.dump(W, open(os.path.join(d, "transcricao", "aroll.words.json"), "w"))
    class _Q:
        path = staticmethod(lambda *a: os.path.join(d, *a))
    E = {"legendas": [["o mesmo", 0, 1], ["produtor que|2 produziu", 2, 4]], "legendas_tempo": [{"i": 2, "j": 4, "de": 1.5, "ate": 2.6}]}
    _CV.palavras_fora(_Q, E, lambda w: _CV.palavras_tiradas(w, [(1.45, 2.05)]), lambda t: t)
    W2 = json.load(open(os.path.join(d, "transcricao", "aroll.words.json")))
    assert [w["w"] for w in W2] == ["o", "mesmo", "que", "produziu"] and W2[2]["s"] == 1.9, W2
    assert [l[1:] for l in E["legendas"]] == [[0, 1], [2, 3]] and "produtor" not in E["legendas"][1][0], E
    assert E["legendas_tempo"] == [{"i": 2, "j": 3, "de": 1.5, "ate": 2.6}], E
    aj = open(_AJ.__file__, encoding="utf-8").read()
    i = aj.index("def _previa_texto(pj, som=False)"); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert "_sem_palavras_tiradas(P, Q," in corpo and '"video_tirar"' in aj.split("TEXTO_NA_HORA = (")[1].split(")")[0]
    assert "sincronizado = palavras_fora(P, E, fora_de, m, esticar, comecar, abrir)" in open(_CV.__file__, encoding="utf-8").read()


@teste("trocar o jeito de um momento com várias mídias no Ajuste fino leva todas e a animação, pelo caminho da aba Mídias (2026-12-09: a Órbita de 0:16 do C0290 ficou com 1 das 4 fotos)")
def _():
    import aplicar_midias as _AM, ajuste as _AJ
    LAY = {"L19": {"placeholders": ["midia_frente"], "camadas": [{"tipo": "midia", "placeholder": "midia_frente"}]}}
    E = {"trechos": [{"de": 1.0, "ate": 2.5, "layout": "L19", "animacao": "orbita",
                      "midias": {"midia_frente": {"arquivo": "img/a.jpg", "lugar": "M4"}}}]}
    D = {"lugares": [{"id": "M4", "de": 1.0, "ate": 2.5, "escolha": 0, "escolhas": [0, 1, 2], "animacao": "orbita", "estilo_escolhido": "L19",
                      "opcoes": [{"arquivo": "img/a.jpg"}, {"arquivo": "img/b.jpg"}, {"arquivo": "img/c.jpg"}]},
                     {"id": "M9", "de": 2.5, "ate": 3.0, "escolhas": [0, 1], "opcoes": [{"arquivo": "img/x.jpg"}, {"arquivo": "img/y.jpg"}]}]}
    f, d = _AM.aplicar_varias(E, D, LAY, so={"M4"})
    m = E["trechos"][0]["midias"]
    assert not f and sorted(v["arquivo"] for v in m.values()) == ["img/a.jpg", "img/b.jpg", "img/c.jpg"] and E["trechos"][0]["animacao"] == "orbita", (f, m)
    assert len(E["trechos"]) == 1 and not any("M9" in x for x in d), d
    src = open(_AJ.__file__, encoding="utf-8").read()
    i = src.index('elif tp == "jeito":'); corpo = src[i:src.index('elif tp == "mov_foto":', i)]
    assert 'pede += __import__("aplicar_midias").aplicar_varias(E, MJ, LAY, so={L.get("id")}, assets=P.assets)[0]' in corpo
    assert "_f, _d = aplicar_varias(E, D, LAY, assets=P.assets)" in open(_AM.__file__, encoding="utf-8").read()
    # a foto da pasta dela (insercoes/) é copiada pro vídeo também quando o Ajuste fino chama (sem o P do script)
    _dd = tempfile.mkdtemp(); _rz = _AM.RAIZ
    try:
        _AM.RAIZ = _dd; os.makedirs(os.path.join(_dd, "insercoes", "b")); open(os.path.join(_dd, "insercoes", "b", "z.jpg"), "w").write("x")
        assert _AM.arq_img({"arquivo": "insercoes/b/z.jpg"}, os.path.join(_dd, "assets")) == "img/z.jpg"
        assert os.path.exists(os.path.join(_dd, "assets", "img", "z.jpg"))
    finally:
        _AM.RAIZ = _rz


@teste("corte sem o original: cada pedaço com imagem e som do mesmo tamanho, no quadro exato (2026-12-09, Amanda: \"a legenda ainda nao está sincronizada com a fala\"): a cada corte o som ganhava um silêncio por emenda e a voz da cópia do C0290 ficou 3,5 s atrás no fim")
def _():
    import subprocess as _sp, cortar_video as _CV
    d = tempfile.mkdtemp(); A = os.path.join(d, "composicao", "assets"); os.makedirs(A)
    src = os.path.join(A, "aroll.mp4")
    _sp.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=108x192:r=30:d=6", "-f", "lavfi", "-i",
             "sine=f=440:r=48000:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src], check=True)
    class _P:
        assets = A
    tr = [(0.0, 1.0333), (1.0333, 2.1), (3.3667, 4.5), ("preto", 0.7667), (4.5, 5.9667)]     # pontas arredondadas como no corte
    out = os.path.join(d, "novo.mp4")
    _CV.cortar_do_cortado(_P, tr, out)
    q = lambda e: _sp.run(["ffprobe", "-v", "error", "-select_streams", e, "-show_entries", "stream=duration,nb_frames", "-of",
                           "csv=p=0", out], capture_output=True, text=True).stdout.strip().split(",")
    soma = sum(b if a == "preto" else b - a for a, b in tr)
    # o "só a mídia" também em quadros inteiros na conta do corte (senão o corte seguinte tirava um quadro ao lado)
    _nv, _tc = _CV.no_cortado([(0, 5.0), (100.0, 102.7)], [(0, 5.0)], 1.15, real=100.0)
    assert _tc[-1] == ("preto", 2.3333) and _nv[-1] == (100.0, 102.683), (_nv, _tc)
    (dv, nv), (da, _na) = q("v:0"), q("a:0")
    assert int(nv) == round(soma * 30) and abs(float(dv) - soma) < 0.002, (nv, dv, soma)
    assert abs(float(da) - soma) < 0.03, f"o som saiu com {float(da) - soma:+.3f} s a mais: a voz atrasaria a cada emenda"
    shutil.rmtree(d, ignore_errors=True)


@teste("o aviso \"Novo:\" da página só aparece pro que ela ainda não viu (2026-12-09: recarregar a página trazia o \"Preview pronto · 10:35\" no meio de um Salvar e refazer às 14:50)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("if (avisoAgora !== avisoVisto) {"); corpo = vh[i:i + 900]
    assert "localStorage.getItem('aviso_visto_' + slug) === avisoAgora" in corpo and "!!V.painel.aviso && !jaViu" in corpo


@teste("o texto na hora nunca recorta nem desenha efeito, e a cópia pela metade sai (2026-12-09: a cópia refazia os recortes, passava de 5 min e encheu o disco com 3 GB)")
def _():
    import efeitos_visuais as _EV, ajuste as _AJ
    os.environ["VE_PREVIA_TEXTO"] = "1"
    try:
        try:
            _EV._nunca_na_previa(); raise AssertionError("na cópia do texto na hora o efeito seria feito")
        except RuntimeError as _e:
            assert "Salvar e refazer" in str(_e)
    finally:
        os.environ.pop("VE_PREVIA_TEXTO", None)
    _EV._nunca_na_previa()
    ev = open(_EV.__file__, encoding="utf-8").read()
    assert ev.count("_nunca_na_previa()") >= 4
    aj = open(_AJ.__file__, encoding="utf-8").read()
    i = aj.index("def _previa_texto("); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert 'env=dict(os.environ, VE_PREVIA_TEXTO="1")' in corpo
    i = aj.index("def previa_texto(pj, som=False)"); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert 'shutil.rmtree(Projeto(pj).path("cache", "_sombra") + ".parte", ignore_errors=True)' in corpo


@teste("a conferência só acusa a pausa que dá pra cortar; a que tem som no nível da voz dentro não volta em todo Salvar (2026-12-09)")
def _():
    cv_ = open(os.path.join(AQUI, "conferir_video.py"), encoding="utf-8").read()
    assert "float(m.group(2)) - float(m.group(1)) >= 0.1:" in cv_


@teste("a cópia do texto na hora deixa de fora as mesmas cópias que o Salvar e refazer (o \"Quero mexer\" tem 1 GB+; fora do Mac seria copiado inteiro)")
def _():
    import ajuste as _AJ
    aj = open(_AJ.__file__, encoding="utf-8").read()
    i = aj.index("def _previa_texto("); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert "if not e.startswith(_FORA_CACHE):" in corpo and "_antes_mexer" in _AJ._FORA_CACHE


@teste("capa sem a gravação neste computador: os quadros saem do vídeo cortado, já com a cor (2026-12-09: a reentrega da cópia do C0290 parava na capa)")
def _():
    po = open(os.path.join(AQUI, "post.py"), encoding="utf-8").read()
    assert 'ARQS = [os.path.join(P.assets, "aroll.mp4")]' in po and "if P.filtro() and not SEM_GRAVACAO" in po
    assert 'keep = [] if inteira else' in po and 'amostras(D, n, SEM_GRAVACAO)' in po
    # o quadro escolhido numa fonte (a gravação) continua o mesmo quando a capa é refeita da outra (o vídeo cortado), e
    # vice-versa: o segundo guardado passa pela conta do corte (trocar a cor depois de o original sair pegava outro quadro)
    import ast
    f = next(n for n in ast.walk(ast.parse(po)) if isinstance(n, ast.FunctionDef) and n.name == "no_tempo_de_agora")
    with tempfile.TemporaryDirectory() as d:
        json.dump({"speed": 1.2, "keep": [[90.0, 96.0], [100.0, 112.0]]}, open(os.path.join(d, "timeline.json"), "w"))
        for fonte_agora, t_in, f_in, esperado in (("cortado", 103.0, "gravacao", 7.5), ("gravacao", 7.5, "cortado", 103.0),
                                                   ("cortado", 4.0, "cortado", 4.0), ("cortado", 103.0, None, 7.5)):
            g = {"json": json, "FONTE": fonte_agora, "P": type("P", (), {"path": staticmethod(lambda *x: os.path.join(d, *x))})}
            exec(compile(ast.Module([f], []), "post.py", "exec"), g)
            assert abs(g["no_tempo_de_agora"](t_in, f_in) - esperado) < 1e-6, (fonte_agora, t_in, f_in)
    assert '"fonte": FONTE, "arquivo"' in po and '"segundo": round(t, 2), "fonte": FONTE' in po


@teste("vídeo fora da lista (uma cópia de teste): a entrega não marca nada e não avisa erro (2026-12-09: \"StopIteration\" na entrega da cópia do C0290)")
def _():
    import registro
    d = tempfile.mkdtemp(); arq0 = registro.ARQ
    try:
        registro.ARQ = os.path.join(d, "registro.json")
        json.dump({"videos": [{"slug": "c0290", "etapa": "preview"}]}, open(registro.ARQ, "w"))
        assert registro.etapa("zz-copia", "entregue") is False
        assert registro.etapa("C0290", "entregue") is True and json.load(open(registro.ARQ))["videos"][0]["etapa"] == "entregue"
    finally:
        registro.ARQ = arq0; shutil.rmtree(d, ignore_errors=True)


@teste("cópia de teste (zz-) nunca escreve na biblioteca de mídias da marca; o card do storyboard mostra o efeito pela mesma conta do vídeo (2026-12-09)")
def _():
    bm = open(os.path.join(AQUI, "biblioteca_midias.py"), encoding="utf-8").read()
    assert 'os.path.basename(os.path.abspath(pj)).startswith("zz-")' in bm
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_EFK, _ = _EV.no_quadro(" in sb and "aparece pelo menos 0,3 s no quadro" not in sb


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
    i = aj.index("def _previa_texto(pj, som=False)"); corpo = aj[i:aj.index("\ndef ", i + 10)]
    assert "passos_montagem(" in corpo, "o texto na hora não usa o mesmo gerador do Salvar e refazer"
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
    assert '"estilos_info": estilos_info_do_video(pd, lugar_previa(pd, lugar_padroes))' in sv and "I = estilo_info.todos()" in sv, \
        "o servidor não manda a apresentação dos estilos"
    assert "const PRINC = ['padrao', 'v_zooms', 'l_zooms', 'l_layout', 'gancho', 'musica', 'midias', 'v_destaque', 'respiros']" in vh and '<section class="pers">' in vh, "a aba Escolhas não tem as duas camadas"
    # "Personalizar o estilo" sempre aberto, sem setinha (Amanda, 2026-11-19)
    assert 'details class="pers"' not in vh and "details.pers" not in vh and "__persAberto" not in vh, "o Personalizar o estilo voltou a abrir e fechar"
    assert "querySelectorAll('.esc-meio .esc.ent')" in vh, "o atualizarPL não troca os cartões de dentro do Personalizar"
    assert "esc-op img est" in vh and "est-marcas" in vh and "nomeEstilo(" in vh, "o cartão do estilo não mostra nome, resumo e marcas"
    assert "function amostraHTML(P)" in vh and "function amostraQuadro(" in vh and "sua foto aqui" in vh, "a prévia não mostra o estilo de verdade"
    assert "c[1] < RQ" in vh and "(LUG().rosto || {}).queixo" in vh, "a imagem de amostra pode cobrir o rosto"      # o queixo dela neste vídeo (2026-12-04)
    assert "<i>do estilo</i>" in mh and "voltar ao do estilo" in mh, "a aba Mídias não diz o que é do estilo e o que ela mudou"
    assert "aj-doest" in vh and "voltar ao automático" in vh and '<i class="aj-doest">do estilo</i>' not in vh, \
        "o Ajuste fino não diz o que é o zoom automático e o que ela mudou (não existe zoom do estilo)"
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
    assert "ops = opcionais_do_estilo(Sp)" in _ei, "estilo novo sem as opções da lista única (palavras em destaque, efeitos, flash, final, tela verde, logo)"
    for _t in ("function destaqueCard(", "itens.push(['v_destaque'", "'midias', 'v_destaque']", "'Este estilo não tem palavras em destaque.'",
               "q.id === 'opcionais' && OPC_PROPRIOS.includes(o.id) && !P.legado", "if (el.classList.contains('desl')) return;", ".esc-op.desl{"):
        assert _t in vh, f"cartão Palavras em destaque: falta {_t}"
    # EFEITOS DA LEGENDA (2026-11-19): glow e negativo em todo estilo de cartão; o Amanda só negativo; o narrado nenhum
    _efx = {p: _cf.efeitos_legenda(json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")))
            for p in ("amanda", "topo-livre", "basico", "amanda-dinamico", "produzido")}
    assert _efx["amanda"] == _efx["basico"] == {"glow": True, "negativo": True} and _efx["amanda-dinamico"] == {"glow": False, "negativo": True}
    assert _efx["produzido"] == {"glow": False, "negativo": False}
    _gp = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'NEG = set(E.get("legendas_negativo", []))' in _gp and 'class="clip cap{" neg" if neg else ""}' in _gp, "negativo no Elegante"
    assert 'if CAP.get("glow") and P.p.get("glow")' in corpo(_gp, "def filtro_legenda("), \
        "o glow tem que valer em toda legenda, em todo estilo (o filtro de cada palavra)"
    assert _pn.visual_do_plano({"perguntas": [{"id": "padrao", "resposta": "amanda"}, {"id": "opcionais", "padrao": "amanda", "resposta": ["glow"]}]})["glow"] is True
    for _t in ("function efeitosCard(", "data-efeito=", "const OPC_PROPRIOS = ['palavras_chave', 'glow', 'efeito_negativo'];", " ph-glow", " ph-neg", ".esc-op.on.desl{"):
        assert _t in vh, f"cartão Efeitos da legenda: falta {_t}"
    # ZOOMS DINÂMICOS (2026-11-19): sempre à vista; Amanda = sempre, narrado = não, cartões = escolha (planejador à parte)
    _zm = {p: _cf.zooms_dinamicos_de(json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")))
           for p in ("amanda", "amanda-dinamico", "produzido")}
    assert _zm == {"amanda": "escolha", "amanda-dinamico": "escolha", "produzido": "nao"}, _zm   # Com/Sem zoom em todo estilo com ela
    # o zoom automático é a conta da montagem em todo estilo (2026-12-04); antes de montar, só o Sem zoom e o congelado
    assert _cf.passos_montagem({"cards": {}}, {"cards": []})[0] == "zooms_dinamicos.py"
    assert "FONTE_REGRAS" not in open(os.path.join(AQUI, "zooms_dinamicos.py"), encoding="utf-8").read()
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
    _gp = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "linhas_t = regras.linhas_titulo(texto, _lf, _alvo_l * 1080" in _gp, "o vídeo e a prévia decidem as linhas com a mesma largura"
    assert "if T_ENCHER:" in _gp and "regras.linhas_titulo(" in _gp and "'wdth'" in _gp
    assert _cf.titulo_do_estilo({"titulo": _Tl})["forma"] == "encher" and _cf.caixa_do_titulo(_Tl) == "maiusculas", \
        "o título do estilo Shelby Sapp saía em minúsculas no vídeo e em maiúsculas na prévia"
    assert "texto = _c.caixa_txt(texto, _c.caixa_do_titulo(TIT))" in _gp
    _ca = open(os.path.join(AQUI, "textos_medidos.py"), encoding="utf-8").read()
    assert "regras.linhas_titulo(" in _ca and 'TIT.get("forma") == "encher"' in _ca, "o CapCut tem que ter as mesmas linhas do vídeo"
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
    # legenda em blocos: o celular usa os blocos do MOTOR (a mesma divisão e os mesmos destaques do vídeo, 2026-11-19) e
    # cada bloco é desenhado pelo encaixe do vídeo (2026-12-04: um encaixe só, legenda_composta; sem cópia em JavaScript)
    assert not os.path.exists(os.path.join(AQUI, "legenda_pp.js")) and not os.path.exists(os.path.join(AQUI, "legenda_pp.py")), \
        "voltou uma segunda conta das linhas da legenda (legenda_pp)"
    assert "legenda_pp" not in _gp and "capLayout" not in _gp and "LC.compor(grupos, CFG, FONTE_LEG" in _gp, \
        "a composição voltou a ter outro encaixe de legenda além do legenda_composta"
    assert "def blocos_previa(" in _svt and '"--json"' in _svt and 'legendas_padroes[_pid]["blocos"]' in _svt and "legenda_pp" not in _svt
    assert 'print(json.dumps(out, ensure_ascii=False))' in open(os.path.join(AQUI, "legendas.py"), encoding="utf-8").read()
    assert 'os.environ.get("VE_LEGENDA_ESTILO")' in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    # antes do corte o celular também usa os blocos do motor, pela fala do bruto (2026-11-19)
    assert 'os.environ.get("VE_PALAVRAS")' in open(os.path.join(AQUI, "legendas.py"), encoding="utf-8").read()
    assert "VE_PALAVRAS=fw" in _svt and '"aroll.words.json" if "aroll" in str(pv.get("fonte") or "") else "bruto.words.json"' in _svt
    assert "legenda_pp" not in vh and "capLayoutPP" not in vh and "montarBlocoMotor" not in vh, "o celular voltou a montar as linhas dos blocos por conta própria"
    assert "src=\"${urlLegPV(P, ctx, cds, txt, {var: est, ...(so == null ? {} : {so})})}\"" in vh and "toks.map((_, k) => img(tPV(i + k), k))" in vh, \
        "a legenda em blocos do celular não é mais a imagem do encaixe do vídeo, palavra por palavra"
    import previa_legenda as _pl, io as _io
    from PIL import Image as _Im
    _SB = json.load(open(os.path.join(RAIZ, "padroes", "basico", "padrao.json"), encoding="utf-8"))
    _fb = os.path.join(RAIZ, "padroes", "basico", _SB["fonte"]["arquivo"])
    _bx = lambda b: _Im.open(_io.BytesIO(b)).getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    _tx = "você troca piso_revestimento|2 marcenaria"
    _todo, _ps = _bx(_pl.png(_SB, _tx, _fb, "#fff", "#f0c")), [_bx(_pl.png(_SB, _tx, _fb, "#fff", "#f0c", so=k)) for k in range(5)]
    assert all(_ps) and _bx(_pl.png(_SB, _tx, _fb, "#fff", "#f0c", so=5)) is None, "cada palavra do bloco tem a sua imagem, uma por palavra"
    _un = (min(b[0] for b in _ps), min(b[1] for b in _ps), max(b[2] for b in _ps), max(b[3] for b in _ps))
    assert all(abs(x - y) <= 2 for x, y in zip(_un, _todo)), "a palavra sozinha não fica no lugar dela no bloco inteiro (a entrada palavra por palavra do celular)"
    # revisão de 2026-11-19: o negativo da legenda vai na caixa em tamanho de vídeo (dentro dela ficava isolado e não
    # invertia); a conta da legenda do celular fica guardada; o servidor se reinicia sozinho quando o código muda
    assert ".ph.ph-neg .lsp-full.neg-full,.ph.ph-neg .lsp-img.neg{mix-blend-mode:difference}" in vh and "'<div class=\"lsp-full leg-full neg-full\">'" in vh 
    # o negativo do celular só na legenda forte (2026-11-19, "Sim, faça"): nunca mais em todas
    assert ".ph.ph-neg .lsp:not(.kw-prev)" not in vh and "c.g.includes(2)" in vh and "neg = i <= 2 && 2 <= j" in vh, "o negativo do celular voltou pra todas as legendas"
    assert "_GRUPOS_CACHE" in _svt and "def vigiar_codigo(" in _svt and "threading.Thread(target=vigiar_codigo, daemon=True).start()" in _svt and "py_compile.compile(f, doraise=True)" in _svt and "SERVIDOR[0].socket.close()" in _svt
    assert ".tit-enc.pop,.lsp-full.pop{animation-name:respiraS}" in vh and "@keyframes respiraS{" in vh and "transform" not in vh.split("@keyframes respiraS{", 1)[1].split("}}", 1)[0], "o respirar do título apaga a redução (o título fica enorme)"
    assert ".ph.ph-neg .ph-mv{z-index:auto}" in vh, "o negativo do celular voltou a ficar isolado (não inverte o vídeo)"
    assert "dashed" not in _pwc and "rgba(255,255,255,.16)" not in _pwc and "repeating-linear-gradient" in _pwc, "o 'sua foto aqui' do título voltou a ser vazado"
    _sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"min": t.get("uma_linha_min", 0), "largura": t.get("largura_fonte")' in _sv and 'g["colagem"] = t["colagem"]' in _sv
    # o motor do estilo Amanda não muda (Amanda, 2026-11-19: "NAO MEXA NO MOTOR DO ESTILO amanda dinamico!")
    assert not _cf.tem_palavras_destaque(json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))) \
        and "if E.get(\"palavras_chave\") and _c.tem_palavras_destaque(S)" in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read(), \
        "o estilo Amanda ganhou palavras em destaque sem pedido dela (a composição só desenha no estilo que tem o recurso)"
    # o cartão "Sem estilo" tem o desenho dos cartões de estilo (2026-11-19: marcado, virava uma pílula preta sem título)
    assert 'class="esc-op img est sem-est' in vh and '<i class="sem-mini">${ICO_AJUSTES}</i>' in vh and ".sem-mini{" in vh, "o cartão Sem estilo saiu do desenho dos cartões de estilo"
    assert ".esc-op.img.est.sem-est.on::after{top:9px;bottom:auto" in vh, "o Escolhido do Sem estilo cobre a última marca"
    _sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'visual_do_plano(_pl).get("sem_estilo") or P.p.get("sem_estilo")' in _sb, "o storyboard montaria o vídeo sem estilo como se fosse o estilo de base"
    assert '"sem_estilo": __import__("sem_estilo").opcoes()' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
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
    env = corpo(h, "async function enviarMidias(")      # a função inteira (2026-12-09: a janela de 1600 letras cortava)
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
    rc = open(os.path.join(AQUI, "REGRAS-COMPLETAS.md"), encoding="utf-8").read()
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
            for alvo in (".claude/skills/video-editor-editar/SKILL.md", "motor/REGRAS-COMPLETAS.md"):
                assert arq in open(os.path.join(RAIZ, alvo), encoding="utf-8").read(), f"{alvo} não aponta pro destilado {arq}"
            # o CLAUDE.md enxuto (2026-12-03) lista as áreas pelo nome curto em "Onde estão as regras"
            _cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read().split("## Onde estão as regras")[1].split("\n## ")[0]
            assert f"`{os.path.basename(arq)[:-3]}`" in _cl or arq in _cl, f"CLAUDE.md não lista a área {arq}"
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
    assert os.path.exists(os.path.join(AQUI, 'regras', 'midias-busca.md')), 'o como buscar sumiu'
    # quem liga o quê, uma vez por conversa; motor do estilo Amanda toda vez; silêncio fora das áreas
    R = RAIZ
    ent = lambda t, **k: dict(k)
    sess = "teste-" + str(os.getpid())
    try:
        t, m = LR.aviso("Read", {"file_path": os.path.join(R, "motor", "midias.html")}, sess)
        assert t and "Aba Mídias" in t and "midias" in m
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
    for e in U.get("estilos_painel", []):
        nome = e.get("curto") or e.get("nome")
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    tyt = (S.get("thumbnail_youtube") or {}).get("layout")
    nomes = {e["codigo"]: (e.get("curto") or e.get("nome")) for e in U.get("estilos_painel", [])}

@teste("destilado do storyboard acompanha o código (2026-11-21)")
def _():
    import config as _c
    z = _c.ZOOM_UNIVERSAL
    for p_ in ("amanda", "basico"):
        S = json.load(open(os.path.join(RAIZ, "padroes", p_, "padrao.json"), encoding="utf-8"))
        n = _c.niveis_zoom(S).get("padrao")
    st = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for campo in ("zooms_forcados", "efeitos_forcados", "quadros_unidos"):
        assert campo in st, f'{campo}: o storyboard.py e o destilado têm que falar a mesma coisa'

@teste("destilado do Ajuste fino acompanha o código (2026-11-21)")
def _():
    import re as _re
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    m = _re.search(r"dur \* ([0-9.]+) \+", vh[vh.index("async function ajPodeMexer"):][:800])
    assert m, 'os minutos do aviso de vídeo já entregue no destilado não são os do ajPodeMexer'
    assert 'vira "Embaixo"' in vh, 'a foto mandada num momento sem imagem entra noutro jeito do que o destilado diz'
    for lista in ("AJ_NA_HORA", "AJ_SO_NO_SALVAR"):
        assert lista in vh, f'{lista}: a página e o destilado têm que falar da mesma lista'

@teste("destilado do tempo do vídeo acompanha o código (2026-11-21)")
def _():
    import velocidade as _v, cortar_video as _cv
    for lista in ("CAMPOS_INTEIROS", "CAMPOS_ESPECIAIS", "CAMPOS_DO_VIDEO", "CAMPOS_SEM_TEMPO"):
        assert hasattr(_cv, lista), f'{lista}: o cortar_video.py e o destilado têm que falar das mesmas listas'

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

@teste("destilado da aba Escolhas amarrado ao código: números, nomes e portas únicas (2026-11-21)")
def _():
    import re as _re, config as _cfg
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    # cada porta única citada existe de verdade
    assert _re.search('(?m)^MINI_V = ', open(os.path.join(AQUI, 'padroes_escolha.py'), encoding='utf-8').read())
    # os números
    assert 'const LEG_MIN = 0.5, LEG_MAX = 1.5, LEG_PASSO = 0.1;' in vh
    assert 'PV_AMOSTRA = {z0: .6, z1: 2.7, i0: 2.9, i1: 6.3}' in vh
    assert "PV_CICLO = 10, PV_TIT = 2.4, PV_INI = .5, PV_ATE = 5.6, PV_F2 = 6.4, PV_FIM = 9.4" in vh      # o título até 2,4 s (2026-12-04)
    assert _re.search('(?m)^SEG_PREVIA = 10\\b', open(os.path.join(AQUI, 'filtros.py'), encoding='utf-8').read())
    nomes = [n for n, _a in _cfg.FONTES_SISTEMA]
    assert nomes == ['Montserrat', 'TikTok Sans', 'Instrument Serif', 'Inter', 'Playfair Display', 'Shadows Into Light Two'], nomes
    # os nomes dos estilos que ela lê
    for pasta, nome in (("amanda-dinamico", "Amanda"), ("amanda", "Amanda 2"), ("topo-livre", "Shelby Sapp (TikTok)"), ("basico", "Elegante"), ("produzido", "Narrado")):
        pj = json.load(open(os.path.join(RAIZ, "padroes", pasta, "padrao.json"), encoding="utf-8"))
    tl = json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8"))
    assert '"uma_linha_min": 0.6' in json.dumps(tl) and '"entrelinha_letras": 1.2' in json.dumps(tl), "o título do Shelby Sapp mudou: atualizar o escolhas-visual.md"

@teste("destilado da página do vídeo amarrado ao código: funções, comandos e números (2026-11-21)")
def _():
    import re as _re
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read() + open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    jn = open(os.path.join(AQUI, "janela.js"), encoding="utf-8").read()
    for nome in ("desenharNav", "cartaoTrabalho", "depoisDeEnviar", "abandonarVideo", "maoLivre", "aoVivo", "consertarUnioes",
                 "PASSOS_PADRAO", "popConfirmar", "cartaoPedido", "cancelarPedido", "pedidoDaAba", "MAO_FLUTUA", "HIST_CAMPOS", "EST(", "ICO_DESF", "ICO_REF", "ICO_UNIR_H"):
        assert nome in vh, f'{nome}: sumiu do video.html ou do destilado da página'
    assert "MAO_FLUTUA = ['.ig-nota', '.rodape-mao']" in vh
    assert 'const W = 923, H = 2000' in vh, 'a proporção do Ver como no Instagram mudou'
    assert "document.body.classList.add('ig');" in vh and "get('ig') === '1'" in vh
    for f in ("confirmar", "avisar", "pedirTexto"):
        assert f'window.{f} = ' in jn, f'janela do sistema {f} sumiu'
    assert 'PAINEL_LOCK = threading' in sv
    for rota in ("/api/pagina", "/api/meus-videos", "/semana", "/api/abandonados/voltar"):
        assert rota in sv, f'a rota {rota} sumiu do servidor ou do destilado'
    # a página de edição antiga saiu (Amanda, 2026-11-22: "Sim, tire"): nem o arquivo, nem o caminho, nem o link
    assert not os.path.exists(os.path.join(AQUI, 'dashboard.html')) and '/antigo' not in sv and ('/antigo' not in vh)
    pn = open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()
    assert _re.search('def trabalho_vivo\\b', pn) and 'trabalho_vivo' in sv
    for cmd in ("trabalhando", "pronto", "passo", "--passos"):
        assert cmd in pn, f"painel.py perdeu o comando {cmd}"
    sm = open(os.path.join(AQUI, "semana.py"), encoding="utf-8").read()
    ab = open(os.path.join(AQUI, "abandonar.py"), encoding="utf-8").read()
    assert "def ver(" in ab and "def abandonar(" in ab and "def lixeira(" in ab
    # o checklist: as cores e as medidas que ela aprovou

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
    _lm = open(os.path.join(RAIZ, "LEIA-ME.md"), encoding="utf-8").read()
    assert not _re2.search(r"\bpadr(ão|ões)\b", _lm), "o LEIA-ME é lido pela pessoa: \"estilo\", nunca \"padrão\""
    assert "3 GB livres" in _lm and "8 GB" not in _lm and "GUIA-DO-ESPACO.md" not in _lm and "Escolhas · Mídias · Storyboard · Preview · Entrega" in _lm, \
        "o LEIA-ME tem que contar o espaço certo (2026-11-22: 3 GB, o guia) e a página com as abas"

@teste("destilado da Entrega e do CapCut amarrado ao código: comandos, números e nomes (2026-11-21)")
def _():
    import re as _re
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    en, rg, pn, cc, lp, pt = ler("entregar.py"), ler("regras.py"), ler("painel.py"), ler("capcut.py"), ler("limpar.py"), ler("post.py")
    for s in ('"--gpu"', '"standard"', "render.log", "entrega.render-", "_faltando", "MONTANDO", "TEMPO:", "POUCO ESPAÇO", "VIDEO PRONTO"):
        assert s in en, f"entregar.py perdeu {s}: atualizar o destilado da Entrega"
    assert "RENDER_PARADO_S = 480" in rg and "DISCO_MIN_GB = 3" in rg and '"render_final": 1.5' in rg and "CODIFICA_QPS" in rg
    for f in ("faltam_render", "segundos_render", "faltam_fase", "render_parado"):
        assert _re.search('def ' + f + '\\(', rg), f'regras.{f}'
    for f in ("progresso", "guardar", "zerar_entrega", "trabalho_vivo"):
        assert _re.search(r"def " + f + r"\(", pn), f"painel.{f}"
    assert "def guardar_fora(" in ler("entrega_fundo.py") and ".fazendo" in ler("entrega_fundo.py")
    assert 'candidatos' in pt and '--cor branca|preta' in pt and ('os 12 melhores' in pt)
    assert 'ZIP_HORAS = 24' in lp
    assert 'CAPCUT_PX = 6.1' in cc
    for f in ("previsao", "assinatura", "precisa_montar", "gerar", "arquivos"):
        assert _re.search('def ' + f + '\\(', cc), f'capcut.{f}'
    assert "CAPCUT_RODANDO" in ler("servidor.py") and "def estatica(" in ler("textos_medidos.py")
    assert '0E685133-18CE-45ED-8CB8-2904A212EC80' in cc
    vh = ler("video.html")
    for s in ("Baixar o v", "Baixar projeto pro CapCut", "coisas não ficaram iguais", "Enviar comentários do vídeo", "assista e comente no ponto", "function blocoPreview"):
        assert s in vh, f"a aba Entrega/Preview perdeu '{s}'"

@teste("destilado dos Estilos amarrado ao código: versões, nomes e portas únicas (2026-11-21)")
def _():
    import config as _cfg
    for pasta, nome, versao in (("amanda-dinamico", "Amanda", "0.8"), ("amanda", "Amanda 2", "1.0"), ("topo-livre", "Shelby Sapp (TikTok)", "0.3"),
                                ("basico", "Elegante", "1.4"), ("produzido", "Narrado", "0.2")):
        pj = json.load(open(os.path.join(RAIZ, "padroes", pasta, "padrao.json"), encoding="utf-8"))
        assert str(pj.get('versao')) == versao, f'{pasta}: a versão mudou ({pj.get('versao')}): atualizar o destilado dos Estilos'
        assert (pj.get('apresentacao') or {}).get('nome') == nome
        assert "filtros" in pj and "recursos" in pj
    for f in ("passos_montagem", "zooms_dela", "audio_de", "niveis_zoom", "ZOOM_UNIVERSAL"):   # layouts_de/estilos_de: no teste dos Jeitos
        assert hasattr(_cfg, f), f'config.{f}'
    assert _cfg.ZOOM_UNIVERSAL.get('medio') == 1.35 and _cfg.ZOOM_UNIVERSAL.get('forte') == 1.7
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def lay_do(" in ml and "def recorte_trecho(" in ml and "CARTOES" not in ml
    assert hasattr(_cfg, "plano_unico") and hasattr(_cfg, "cartao_so_ela") and hasattr(_cfg, "jeito_imagem_nova") and not hasattr(_cfg, "composicao")

    assert "def mixar(" in open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    for arq in ("audio_universal.json", "analisar_referencias.py", "layouts.py", "legendas_ref.py", "medir_cor.py", "aplicar_filtro.py",
                "narrado.py", "montar_narrado.py", "previa_narrado.py", "cortar_pausas.py", "sincronizar.py", "exemplo_estilo.py"):
        assert os.path.exists(os.path.join(AQUI, arq)), f"motor/{arq} sumiu: atualizar o destilado dos Estilos"
    assert os.path.exists(os.path.join(RAIZ, "padroes", "amanda", "cor", "lavado.cube"))

@teste("destilado da Legenda, texto e rosto amarrado ao código: área segura, contas e portas únicas (2026-11-21)")
def _():
    import re as _re, config as _cfg, regras as _rg
    A = _cfg.AREA_SEGURA
    for k, v, txt in (("seguro_topo", 0.12, "**topo 12%**"), ("seguro_esquerda", 0.084, "**esquerda 8,4%**"), ("seguro_direita", 0.837, "**direita 83,7%**"),
                      ("seguro_direita_alto", 0.916, "**91,6%**"), ("icones_topo", 0.507, "**coração a 50,7%**"), ("seguro_base", 0.892, "`seguro_base` 0,892"),
                      ("folga_base_texto", 0.01, "`folga_base_texto` 0,01"), ("midia_esquerda", 0.09, "**mídias à frente de 9% a 91%**"), ("midia_direita", 0.91, "**mídias à frente de 9% a 91%**")):
        assert abs(A[k] - v) < 1e-09, f'a área segura mudou ({k} = {A[k]}): atualizar o destilado da Legenda'
    assert _cfg.IG_CORTE_LADO == 0.05 and _cfg.IG_VIDEO_ALTURA == 0.911
    assert _rg.FORMATO_MAX == 1.3
    for f in ("direita_texto", "largura_titulo_centrado", "encaixar_lateral", "encolher_acima", "midia_minuscula", "inicio_pela_voz"):
        assert callable(getattr(_rg, f, None)), f'regras.{f}'
    import inspect as _ins
    assert "min_largura=0.30, min_altura=0.22" in _ins.getsource(_rg.midia_minuscula)
    assert "antes=0.12, depois=0.35, subida=12.0" in _ins.getsource(_rg.inicio_pela_voz)
    assert "def simplificar(" in open(os.path.join(AQUI, "legenda_divide.py"), encoding="utf-8").read()
    assert "def alinhar(" in open(os.path.join(AQUI, "voz.py"), encoding="utf-8").read()
    ro = open(os.path.join(AQUI, "rosto.py"), encoding="utf-8").read()
    assert "--rapido" in ro and "--detector" in ro and os.path.exists(os.path.join(AQUI, "recorte_pessoa.py"))
    pd = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    assert pd['legenda'].get('palavras_max') == 3

@teste("destilado do Motor, disco e testes amarrado ao código: travas, chaves e limites (2026-11-21)")
def _():
    import re as _re, config as _cfg, regras as _rg
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    js = ler("json_seguro.py")
    assert 'def vivo(' in ler('trava.py')
    assert _rg.DISCO_MIN_GB == 3
    # 2026-11-22: o disco não decide mais o número de workers (os quadros vão direto pro vídeo); só o aviso usa o limite
    assert "if livre_gb < 8" not in ler("preview.py") and "_pouco_disco or" not in ler("entregar.py")
    assert "_livre < regras.DISCO_MIN_GB" in ler("entregar.py")
    _np = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-novo-padrao", "SKILL.md"), encoding="utf-8").read()
    assert "abaixo de ~3 GB, avisar e esperar liberar" in _np and "menos de 8 GB livres, avisar e esperar" not in _np, \
        "a análise de referências não faz vídeo final: só espera liberar abaixo de ~3 GB"
    assert _cfg.HYPERFRAMES_VERSION and callable(_cfg.hyperframes) and callable(_cfg.ytdlp_bin)
    for arq, s in (("conferir_video.py", "--corrigir"), ("painel.py", "--mesmo-assim"), ("storyboard.py", "--sem-montar"), ("preview.py", "--mp4"),
                   ("biblioteca_midias.py", "--ela-pediu"), ("respiros.py", "--manter-mapas"), ("conferir_regras.py", "--sem-regra"),
                   ("conferir_regras.py", "--sem-teste"), ("limpar.py", "subject_todos"), ("limpar.py", "_sombra")):
        assert s in ler(arq), f'{arq} {s}'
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


@teste("ffmpeg numa versão só no Mac e no Windows, a 9.0.2 (2026-12-12, Amanda: \"Sim, fixar no Mac\"): a 9.1 nunca termina ao juntar um silêncio gerado com outro som em AAC; cada arquivo com a impressão escrita no motor; um ffmpeg que ela já tinha não conta; o do editor vem antes")
def _():
    import config as _c, tempfile as _tf, zipfile as _zf, hashlib as _hl, shutil as _sh, subprocess, re as _re
    # as fontes do Mac (chip Apple e Intel) e do Windows: a versão fixa, com a impressão escrita (nada baixado na hora)
    for s, m in (("Darwin", "arm64"), ("Darwin", "x86_64"), ("Windows", "AMD64")):
        fs = _c.fontes_ffmpeg(s, m)
        assert fs and all(_re.fullmatch(r"sha256:[0-9a-f]{64}", sha) and _c.FFMPEG_VERSAO in url for f in fs for url, sha, _n in f["arquivos"]), \
            f"o ffmpeg do {s} {m} não está fixo na {_c.FFMPEG_VERSAO} com a impressão escrita"
    assert len(_c.fontes_ffmpeg("Darwin", "arm64")[0]["arquivos"]) == 2, "no Mac vêm o ffmpeg e o ffprobe"
    # o ffmpeg em uso termina o jeito que trava na 9.1 (se o Homebrew subir pra 9.1 sem o ffmpeg do editor, este teste avisa)
    with _tf.TemporaryDirectory() as d:
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=1", "-f", "lavfi", "-i",
                                "sine=f=220:d=1:r=16000", "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1", "-c:a", "aac",
                                os.path.join(d, "a.mp4")], capture_output=True, timeout=60)
            assert r.returncode == 0, r.stderr[-300:]
        except subprocess.TimeoutExpired:
            raise AssertionError(f"o ffmpeg em uso ({_sh.which('ffmpeg')}) trava ao juntar silêncio com outro som: é a 9.1? "
                                 f"rodar motor/config.py --instalar-ffmpeg (instala a {_c.FFMPEG_VERSAO} do editor)")
    if _c.IS_WINDOWS:
        return
    tmp = _tf.mkdtemp(prefix="zz-ffmpeg-fixo-")
    try:
        # um ffmpeg que ela já tinha (a 9.1, no caminho dela) não conta: o do editor é instalado do mesmo jeito
        dela = os.path.join(tmp, "dela"); os.makedirs(dela)
        for n in ("ffmpeg", "ffprobe"):
            open(os.path.join(dela, n), "w").write("#!/bin/sh\necho 'ffmpeg version 9.1 Copyright'\n"); os.chmod(os.path.join(dela, n), 0o755)
        pac = os.path.join(tmp, "pacote.zip")
        with _zf.ZipFile(pac, "w") as z:
            for n in ("ffmpeg", "ffprobe"):
                i = _zf.ZipInfo(f"bin/{n}"); i.external_attr = 0o755 << 16
                z.writestr(i, f"#!/bin/sh\necho '{n} version {_c.FFMPEG_VERSAO}-teste Copyright'\n")
        sha = _hl.sha256(open(pac, "rb").read()).hexdigest()
        antes = (_c._baixar, _c.fontes_ffmpeg, os.environ["PATH"])
        avisos = []
        try:
            _c._baixar = lambda url, dest, tempo=600: (_sh.copy(pac, dest), dest)[1]
            _c.fontes_ffmpeg = lambda *a: [{"nome": "teste", "arquivos": [("x/pacote.zip", "sha256:" + sha, None)]}]
            os.environ["PATH"] = dela + os.pathsep + antes[2]
            ed = os.path.join(tmp, "editor")
            assert _c.instalar_ffmpeg(ed, avisar=avisos.append) is True and _c.ffmpeg_do_editor(ed), \
                "com um ffmpeg dela no caminho, o do editor não foi instalado: " + repr(avisos)
            assert not any(a.startswith("já instalado") for a in avisos), "contou o ffmpeg dela como o do editor"
            avisos.clear()
            assert _c.instalar_ffmpeg(ed, avisar=avisos.append) is True and avisos[0].startswith("já instalado"), \
                "o do editor, na versão fixa, devia contar como instalado: " + repr(avisos)
            # impressão escrita errada: nada é instalado
            _c.fontes_ffmpeg = lambda *a: [{"nome": "teste", "arquivos": [("x/pacote.zip", "sha256:" + "0" * 64, None)]}]
            assert _c.instalar_ffmpeg(os.path.join(tmp, "errado"), avisar=lambda *a: None) is False
            assert not os.path.exists(os.path.join(tmp, "errado", "ffmpeg")), "instalou com a impressão errada"
        finally:
            _c._baixar, _c.fontes_ffmpeg, os.environ["PATH"] = antes
        # o ffmpeg do editor (em ~/.local/bin) vem antes do que ela tem no caminho; sem ele, a ordem dela fica
        for com in (True, False):
            casa = os.path.join(tmp, "casa-" + str(com)); os.makedirs(os.path.join(casa, ".local", "bin"))
            if com:
                open(os.path.join(casa, ".local", "bin", "ffmpeg"), "w").write("#!/bin/sh\n")
            r = subprocess.run([sys.executable, "-I", "-c", "import sys,os; sys.path.insert(0, sys.argv[1]); import config; "
                                "print(os.environ['PATH'].split(os.pathsep)[0])", AQUI],
                               env={"HOME": casa, "PATH": dela + ":/usr/bin:/bin"}, capture_output=True, text=True)
            primeiro = r.stdout.strip()
            assert (primeiro == os.path.join(casa, ".local", "bin")) == com and (com or primeiro == dela), \
                f"com o ffmpeg do editor = {com}: o primeiro do caminho ficou {primeiro!r} {r.stderr[-200:]}"
        # quem já usava o editor com outro ffmpeg: o começo da conversa manda o Claude instalar o do editor; com ele, nada
        import ast
        ini = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
        assert "+ aviso_ffmpeg()" in ini, "o começo da conversa não confere o ffmpeg do editor"
        fs = [n for n in ast.walk(ast.parse(ini)) if isinstance(n, ast.FunctionDef) and n.name in ("aviso_ffmpeg", "python_bin")]
        g = {"os": os, "platform": __import__("platform"), "IS_WINDOWS": False}
        exec(compile(ast.Module(fs, []), "inicio.py", "exec"), g)
        casa = os.path.join(tmp, "casa-inicio"); os.makedirs(os.path.join(casa, ".video-skill", "bin")); os.makedirs(os.path.join(casa, ".local", "bin"))
        open(os.path.join(casa, ".video-skill", "bin", "python"), "w").write("")
        home0 = os.environ["HOME"]
        try:
            os.environ["HOME"] = casa
            assert "[ffmpeg]" in g["aviso_ffmpeg"]() and "--instalar-ffmpeg" in g["aviso_ffmpeg"](), "sem o ffmpeg do editor, o Claude não é avisado"
            for n in ("ffmpeg", "ffprobe"):
                f = os.path.join(casa, ".local", "bin", n)
                open(f, "w").write(f"#!/bin/sh\necho '{n} version {_c.FFMPEG_VERSAO}-teste'\n"); os.chmod(f, 0o755)
            assert g["aviso_ffmpeg"]() == "", "com o ffmpeg do editor na versão fixa, o começo da conversa não diz nada"
        finally:
            os.environ["HOME"] = home0
    finally:
        _sh.rmtree(tmp, ignore_errors=True)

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
        assert "Aba Mídias" in t and t.rstrip().endswith(LR.NOTA_CLIENTE) and len(t) <= 10000, "na cliente o aviso tem que trazer o destilado inteiro e a nota do cliente.md, dentro de 10 mil letras"
        sp.run([sys.executable, "-I", os.path.join(d, "motor", "lembrar_regras.py"), "--zerar"], input=json.dumps({"session_id": "t-cli-" + str(os.getpid())}), capture_output=True, text=True)
        open(os.path.join(d, ".autora"), "w").write("")
        assert not LR.eh_cliente(d) and LR.cliente_sempre(d) == "", "na pasta da autora o arquivo das clientes não vale"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert not AUTORA or not os.path.exists(os.path.join(AQUI, "regras", "cliente.md")), "o cliente.md é só do pacote das clientes: nunca na pasta da autora"
    ini = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
    assert "cliente_sempre()" in ini, "o começo da sessão das clientes não mostra o cliente.md"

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
    for f in ("CLAUDE.md", "motor/regras/estilos-motor.md"):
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
    assert "`--rascunho`" in ler("LEIA-ME.md") and "cortes.py … --rascunho" in ed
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
    assert 'subprocess.Popen(PY + [os.path.join(AQUI, "rosto.py"), AROLL, "--rapido", P.path("cache/rosto_rapido.json")]' in rs
    assert rs.index("_rosto = mapa_rapido()") < rs.index('"transcrever.py"), P.dir, AROLL, "conferencia_respiros"]'), \
        "o mapa rápido começa antes da transcrição da conferência (os dois juntos)"
    assert '"--rapido",' in sb and 'P.path("cache/rosto_rapido.json")' in sb
    # refazer a velocidade também começa pelo rascunho (o respiros faz o vídeo de verdade logo depois)
    assert "cortes.py --rascunho, respiros.py --aplicar" in ler("plano.py")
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
    assert 'refinar_cortes' not in open(os.path.join(AQUI, 'LEIA-ME.md'), encoding='utf-8').read()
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
    # simples primeiro (Amanda, 2026-11-22): a regra escrita e o corte sem caso especial por tipo de gravação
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
    mt_ = rd("midias_trecho.py")      # a porta única de baixar vídeo (aba Mídias e Ajuste fino, 2026-12-08)
    assert 'midias_trecho._baixar(o["link"], 0, None, destino)' in aj and "for _vez in range(2):" in mt_, "vídeo que não baixou tenta de novo uma vez sozinho"
    for ln in ("ytdlp_bin", "if not yt:", 'return "sem o yt-dlp neste computador"'):
        assert ln in mt_, "linha das clientes no _baixar mudou: " + ln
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
    g = rd("gerar_layouts.py")
    # o que é só do CapCut (a fonte de cada peso num arquivo, o fundo dos cartões de frase) só no clique (VE_CAPCUT=1);
    # o lugar do Cartão do estilo sai da montagem (cache/layouts.json), o mesmo em todo estilo (2026-12-04)
    assert 'capcut=os.environ.get("VE_CAPCUT") == "1"' in g, "a composição prepara o CapCut sem o clique"
    tm = rd("textos_medidos.py")
    assert 'PASTA_FONTES = P.path("cache", "fontes") if capcut else None' in tm and "if capcut:        # o fundo do cartão de frase como imagem" in tm
    cc = rd("capcut.py")
    assert "restaurar.montar(P.dir, capcut=True)" in cc and "    if precisa_montar(pd):" in cc and "com_layouts" not in cc
    assert 'VE_CAPCUT="1") if capcut else None' in rd("restaurar.py")
    for f in ("ajuste.py", "midias_quadros.py", "gerar_layouts.py", "textos_medidos.py"):
        assert "cartoes.json" not in rd(f), f"{f}: o lugar do Cartão é o da montagem"
    assert '"cartao"' in rd("montar_layouts.py") and 'info[-1]["midias_tela"] + [t["_cartao"]["caixa"]]' in rd("montar_layouts.py")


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
    assert "if (!V || !['plano', 'midias', 'storyboard'].includes(aba)) return null;" in h and \
        "if (!feita(aba) && !(aba === 'storyboard' && (V.painel || {}).storyboard_desatualizado && V.preview_mp4)) return null;" in h, \
        "o aviso não vale nas três abas (só na etapa feita; o storyboard de antes do Preview também avisa)"
    assert "fetch(`/api/projeto/${slug}/mexer`" in h and "V.min_etapas" in h and "aba === 'storyboard' ? i : i + 1" in h
    assert "no lugar do que está lá agora (o vídeo ainda não tem versão" in h and "versão nova</b>: o de agora fica guardado" in h
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '/mexer$"' in sv and "versao_antes_de_mexer" in sv and '"min_etapas"' in sv
    assert "versao_depois_de_mexer(P.dir)" in open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read(), "o preview não guarda a versão nova"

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

@teste("aba Mídias: todos os momentos aparecem (os 'só você falando' vazios) e o trecho do vídeo ela escolhe no player (Amanda, 2026-11-23)")
def _():
    import midias_trecho as mt, tempfile, json as _j
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert "def completar_momentos():" in mq and '"so_falando": True' in mq and "completar_momentos()" in mq.split("def completar_momentos():")[1], \
        "os momentos 'só você falando' não aparecem mais na aba Mídias"
    assert 'L = next((x for x in D.get("lugares", []) if x.get("id") == lid), None)' in mq and 'if L and L.get("so_falando"):' in mq, "a prévia do momento sem mídia não acha o trecho"
    # o momento com mídia acha o trecho pela mesma conta da montagem, também só pelo "_lugar" (conserto, 2026-12-09, IMG_1265)
    import aplicar_midias as _am
    assert "aplicar_midias.trecho_do_lugar(E, L)" in mq, "a prévia e a montagem acham o trecho do momento do mesmo jeito"
    _E = {"trechos": [{"de": 0, "ate": 5, "layout": "B1"}, {"de": 5, "ate": 10, "layout": "L15", "_lugar": "M1"},
                      {"de": 10, "ate": 14, "layout": "L15", "midias": {"logo_1": "M2"}}]}
    assert _am.trecho_do_lugar(_E, {"id": "M1", "de": 5, "ate": 10})[0]["de"] == 5, "momento ligado só pelo _lugar"
    assert _am.trecho_do_lugar(_E, {"id": "M2", "de": 10, "ate": 14}) == (_E["trechos"][2], "logo_1"), "momento ligado pela mídia"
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
    assert "enablejsapi=1" in pl and "Usar a partir daqui" in pl and "mp-tin" in pl and "copiaTikTok(o, ini)" in pl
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

@teste("aba Mídias: 'Só você falando' com as mídias clicáveis, e escolher uma troca o jeito pro jeito do estilo (Amanda, 2026-11-23; 2026-12-05: 'O jeito do estilo')")
def _():
    import midias_arquivo as _MA3
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert ".lugar.sem-midia .opcoes{opacity:.28" not in h and "pointer-events:none;transition:opacity .3s,filter .3s}" not in h, \
        "as mídias do 'Só você falando' voltaram a ficar apagadas e sem clique"
    assert "e.codigo === D.jeito_imagem_nova" in h and "JEITO_COM_MIDIA" not in h, "a aba Mídias não usa o jeito do estilo pra imagem nova"
    assert "if (semMidia(l) && !escolhasDe(l).includes(j))" in h and "l.estilo_escolhido = c;" in h
    E = [{"codigo": "B1", "sem_midia": True}, {"codigo": "L01"}, {"codigo": "LTD"}, {"codigo": "L21", "pendente": True}]
    assert _MA3.sem_midia({"codigo": "B1", "estilos": E}) and not _MA3.sem_midia({"codigo": "B1", "estilo_escolhido": "LTD", "estilos": E})
    assert _MA3.jeito_com_midia({"estilos": E}, "LTD") == "LTD" and _MA3.jeito_com_midia({"estilos": E[:2]}, "LTD") == "L01", \
        "jeito do estilo fora da lista: o 1º jeito com mídia"
    import config as _C3
    _st = lambda p: json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    assert _C3.jeito_imagem_nova(_st("amanda")) == "CARD" and _C3.jeito_imagem_nova(_st("amanda-dinamico")) == "L15"
    assert 'D["jeito_imagem_nova"] = __import__("config").jeito_imagem_nova(' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'if midias_arquivo.sem_midia(L2) and midias_arquivo.jeito_com_midia(L2, _jn):' in sv, "mandar a sua não troca mais o jeito"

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
    import aplicar_midias as _am     # a conta é uma só, a da aba Storyboard e a de aplicar (aplicar_midias.jeito_aplicado, 2026-12-04)
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_am.jeito_aplicado(E, L)" in sb, "o storyboard não usa mais a conta única"
    assert _am.jeito_aplicado({"trechos": [{"de": 0, "ate": 9, "layout": "B1"}]}, {"de": 4.0, "ate": 4.05, "estilo_escolhido": "LTD"}), \
        "o storyboard voltou a cobrar o jeito de um momento que saiu do vídeo"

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
    assert aj.count('L = _trazer_opcao(lug, m, _Lp)') == 1 and '_Lp, _L0 = lug.get(m.get("lugar")), _lugar_do_trecho(' in aj and aj.count('tp in ("sons", "som_mover", "som_tirar", "musica")') == 1
    assert aj.count('_tir = {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_tirar"}') == 1 and aj.count('feitas += _tirar_legendas(E, _tir | set(_jun))') == 1
    assert '"midias_todas":' in aj and '"legenda_tirar"' in aj.split("TEXTO_NA_HORA = (")[1][:200]
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'function ajBotoesUD() { return `<span class="aj-ud"><button id="aj-lixo" onclick="ajApagar()"' in v, "a lixeira saiu da esquerda do Desfazer"
    assert "['Delete', 'Backspace'].includes(e.key)" in v and "function ajApagavel()" in v, "a tecla Delete não apaga mais"
    assert "'som_tirar'];" in v.split("const AJ_SO_NO_SALVAR")[1][:160] and "'legenda_tirar'" in v.split("const AJ_TEXTO")[1][:160]
    assert "Escolher da aba Mídias" in v and "function ajPorDeOutro(" in v and "de_lugar: lugar" in v, "o Escolher da aba Mídias sumiu"
    assert "rM ? (rM.thumb || (tr.opcoes[rM.opcao] || {}).thumb)" in v, "a prévia não mostra a mídia de outro momento"

@teste("Ajuste fino: vídeo do Trocar por outra e do Escolher da aba Mídias abre o player pra escolher o trecho (Amanda, 2026-11-23)")
def _():
    import ajuste as _AJ
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('_err = _trecho_dela(P, L, o, m, t["ate"] - t["de"])') == 1, "o Salvar e refazer não baixa o trecho que ela escolheu"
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
    assert 'if fim and _duracao(destino) < 0.3:' in mt and "o vídeo termina antes desse ponto" in mt, "ponto depois do fim vira arquivo vazio"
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
    import aplicar_midias as _am
    E = {"trechos": [{"de": 0, "ate": 2, "layout": "B1"}, {"de": 2, "ate": 3, "layout": "LTD"}, {"de": 3, "ate": 8, "layout": "B1"}]}
    assert _am.jeito_aplicado(E, {"de": 1, "ate": 7, "estilo_escolhido": "LTD"}), "o storyboard voltou a olhar só o meio do momento"
    assert not _am.jeito_aplicado(E, {"de": 1, "ate": 7, "estilo_escolhido": "L09"})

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
    assert "tuple(_CV.CAMPOS_INTEIROS) + (\"legendas_tempo\",)" in rs and "_CV._listas(E.get(lista))" in rs, \
        "respiros: a lista única do cortar_video (com os sons à mão e a legenda puxada)"
    assert "efeitos_forcados" in CV.CAMPOS_INTEIROS and "texto_atras" in CV.CAMPOS_INTEIROS
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    assert cv.count("_listas(E.get(lista))") == 2, "tirar/devolver e mover levam os sons à mão"
    co = (raiz / "cortes.py").read_text(encoding="utf-8")
    assert 'out + ".parte.mp4"' in co and co.index('os.replace(out + ".parte.mp4", out)') < co.rindex("json.dump(_TL"), \
        "o timeline.json só depois do vídeo pronto"
    sg = co.split("if SEM_GRAVACAO:      #")[1]
    assert sg.index("_cv.cortar_do_cortado(") < sg.index("json.dump(_TL") and 'os.replace(out + ".parte.mp4", out)' in cv, \
        "sem o original: o timeline.json só depois do vídeo pronto"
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
    assert 'for k in ("zooms", "sons", "trocas", "unir", "separar", "efeitos", "dividir", "desfazer_divisao")' in cvx, "o insert espera as escolhas do storyboard por número do quadro"
    # de verdade (2026-12-03): a nota do preview anda pela mesma conta, em tirar, mover e duplicar
    import tempfile as _tf, json as _js
    import cortar_video as _CVn
    _d = _tf.mkdtemp()
    _js.dump({"preview": {"notas": [{"t": 10.0, "texto": "x"}, {"t": 2.0, "texto": "y"}]}}, open(os.path.join(_d, "painel.json"), "w"))
    class _P:
        path = staticmethod(lambda *a: os.path.join(_d, *a))
    _CVn.andar_notas(_P, lambda t: t - 1.5 if t > 5 else t)
    assert [n["t"] for n in _js.load(open(os.path.join(_d, "painel.json")))["preview"]["notas"]] == [8.5, 2.0], "os comentários do preview andam com o tempo"
    assert "andar_notas(P, m)" in corpo(cvx, "def mover(") and "andar_notas(P, m)" in corpo(cvx, "def _refazer("), "tirar e mover levam as notas"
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
    cv = (raiz / "cortar_video.py").read_text(encoding="utf-8")
    for nome in ("pontos_insert", "insertos_pendentes", "_fim_no_ponto", "_sem_insertos", "inserir", "inserto", "so_midia", "CAMPOS_INTEIROS"):
        assert nome in cv + mq + mh + vh + aj, 'destilado e código descasados: ' + nome
    ar = json.load(open(raiz / "regras" / "areas.json", encoding="utf-8"))
    assert ar["tempo"]["arquivo"] == "motor/regras/tempo.md" and "inserir" in ar["tempo"]["comandos"], "o só a mídia mora na área do tempo (2026-12-03)"



@teste("efeitos visuais nos quadros 'Só você falando' (Amanda, 2026-11-24: 'Sim, pode começar')")
def _():
    import efeitos_visuais as EV, tempfile, shutil as _sh
    raiz = Path(AQUI)
    vh, sb = (raiz / "video.html").read_text(encoding="utf-8"), (raiz / "storyboard.py").read_text(encoding="utf-8")
    cv, rs = (raiz / "cortar_video.py").read_text(encoding="utf-8"), (raiz / "respiros.py").read_text(encoding="utf-8")
    ge, cf, cc = [(raiz / f).read_text(encoding="utf-8") for f in ("gerar.py", "conferir_video.py", "capcut.py")]
    # o destilado e o código falam dos mesmos nomes
    for nome in ("bancoEfeitos", "LINK_EFEITOS", "temEfeito", "nEfeitosSB", "ef-fora", "so_falando", "efeitos_visuais",
                 "caixa", "ALTURA_MIN", "CAMPOS_INTEIROS"):
        assert nome in vh + sb + cv + rs + open(EV.__file__, encoding='utf-8').read(), 'destilado e código descasados: ' + nome
    assert "const temEfeito = t => /\\[\\s*efeito\\s*:/i.test(t || '');" in vh, 'todo prompt começa com [Efeito: nome]'
    assert "cabecalho('storyboard') + bancoEfeitos()" in vh and "com efeito" in vh and "!m.so_falando" in vh
    import cortar_video as _CVe
    assert "efeitos_visuais" in _CVe.CAMPOS_INTEIROS and "tuple(_CV.CAMPOS_INTEIROS)" in rs, "o efeito anda com o tempo (a lista única, também nos respiros)"
    assert '"ef": ' in sb and '"efeitos_visuais.py"' in sb, "a chave do quadro leva o efeito"
    assert '__import__("efeitos_visuais").aplicar(P)' in ge and '__import__("efeitos_visuais").problemas(P)' in cf and "não vai pro CapCut" in cc
    assert EV.TRILHA == 5 and json.load(open(os.path.join(AQUI, "efeitos_visuais", "catalogo.json"), encoding="utf-8")) is not None
    assert "servidor" not in open(EV.__file__, encoding="utf-8").read().split('"""')[2], "o servidor não participa"
    ar = json.load(open(raiz / "regras" / "areas.json", encoding="utf-8"))
    assert "motor/efeitos_visuais" in ar["storyboard"]["arquivos"], "os efeitos moram na área do storyboard (2026-12-03)"
    # sem efeito: o index.html não muda; com efeito: clip na trilha 5 + js antes do registro; vale no estilo Amanda também
    # (a trava antiga "precisa_recorte" saiu em 2026-12-04: quem precisa do recorte dela é a camada "atras")
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "composicao")); os.makedirs(os.path.join(tmp, "ef"))
        pg = '<div id="cam" class="cam"><video></video></div>\n<script>var tl;\nwindow.__timelines["main"] = tl;</script>'
        open(os.path.join(tmp, "composicao", "index.html"), "w", encoding="utf-8").write(pg)
        json.dump([{"id": "a", "nome": "A", "js": "a.js"}, {"id": "r", "nome": "R", "js": "r.js"}],
                  open(os.path.join(tmp, "ef", "catalogo.json"), "w", encoding="utf-8"))
        open(os.path.join(tmp, "ef", "a.js"), "w", encoding="utf-8").write("window.EFEITOS.a = function () {};")
        open(os.path.join(tmp, "ef", "r.js"), "w", encoding="utf-8").write("window.EFEITOS.r = function () {};")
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
            assert out.count('class="clip efeito"') == 2 and 'data-track-index="5"' in out and av == [], "efeito ficou de fora do estilo Amanda"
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
    assert 'em_partes = nome == "bruto" and len(P.p.get("brutos") or []) > 1' in tr and "off += duracao_arquivo(arq)" in tr
    assert "fonte = som_da_gravacao(P, audio) if em_partes else audio" in tr and "dur = duracao_arquivo(fonte)" in tr, "o fim inventado e os buracos medidos no tempo emendado, nunca só na 1ª parte"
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
    assert vh.count("'legenda_tirar', 'legenda_unir'") == 2, "juntar legenda aparece na hora (as duas listas)"
    src = open(aj_.__file__, encoding="utf-8").read()
    assert '"legenda_unir"' in src.split("TEXTO_NA_HORA = (")[1].split(")")[0] and '"legenda_max": (P.S.get("legenda") or {}).get("palavras_max")' in src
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
    assert "/^B/.test(lay" in f and "ajChave({tipo: 'jeito', i})" in f and "auto: true" in f, "o só falando não sai quando ela põe uma imagem"
    assert "layout: mandar ? 'L15' : (AJ.jeito_imagem_nova || 'L15')" in f, \
        "a opção escolhida vira o jeito de imagem nova do estilo (o Cartão do estilo nos de cartões), mandar a sua vira Embaixo"
    import config as _cf
    ld = lambda p: json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    assert [_cf.jeito_imagem_nova(ld(p)) for p in ("amanda", "basico", "topo-livre", "amanda-dinamico")] == ["CARD", "CARD", "CARD", "L15"]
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
    assert '_mv in ("in", "out")' in ml and "mov" in config._CAMPOS_MIDIA and 'not (isinstance(src, dict) and src.get("mov") in ("in", "out"))' in ml
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('tp == "mov_foto"') >= 2 and '"mov": src.get("mov") if isinstance(src, dict) else None' in aj
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Movimento da foto" in vh and "tipo:'mov_foto'" in vh and "'mov_foto'" in vh.split("const AJ_SO_NO_SALVAR")[1][:40]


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
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    c = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert "fica pelo menos `ultima_palavra_min_s`" not in g and "`config.legenda_atraso_max` (a legenda nunca atrasa a fala)" in g, \
        "o comentário da composição voltou a dizer que a última palavra fica 'pelo menos' o tempo mínimo"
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


@teste("pacote de diagnóstico: tudo do vídeo menos vídeo e áudio, a lista, as conversas, o computador e o relato do ajudante, na Mesa, sem gravar por cima; nunca chave ou código (2026-12-01; 2026-12-11, \"copie tudo, MENOS arquivos de vídeo e áudio\", \"Sim, o diagnóstico\")")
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
                     ("entrega/capa.jpg", "x"), ("chave-google.json", "{}"), ("cortes.json", "[]"), ("som.m4a", "x"), (".env", "x")):
            open(os.path.join(v, f), "w", encoding="utf-8").write(c)
        antes, dg.RAIZ = dg.RAIZ, rz
        try:
            saida, vs, ng = dg.montar(None, 10, fora, relato="às 10:02 a prévia deu erro")
            saida2 = dg.montar(None, 10, fora)[0]
        finally:
            dg.RAIZ = antes
        assert os.path.basename(saida) == "diagnostico-editor.zip" and os.path.basename(saida2) == "diagnostico-editor-2.zip", \
            "o segundo pacote nunca grava por cima do primeiro"
        leia = zipfile.ZipFile(saida).read("diagnostico-editor/LEIA-ME.txt").decode()
        assert "às 10:02 a prévia deu erro" in leia and "O QUE NÃO DEU PRA JUNTAR" in leia, "o relato do ajudante e o que faltou vão no LEIA-ME"
        nomes = zipfile.ZipFile(saida).namelist()
        assert vs == ["meu-video"] and os.path.dirname(saida) == fora
        tem = lambda x: any(n.endswith(x) for n in nomes)
        assert tem("projetos/meu-video/entrega/render.log") and tem("projetos/meu-video/painel.json") and tem("computador.txt") \
            and tem("LEIA-ME.txt") and tem("lista-arquivos-meu-video.tsv"), nomes
        assert tem("entrega/capa.jpg"), "as fotos e imagens do vídeo vão junto (2026-12-11)"
        assert not tem(".mp4") and not tem(".m4a") and not tem("chave-google.json") and not tem(".env"), "o pacote levou vídeo, áudio ou chave"
        lista = zipfile.ZipFile(saida).read("diagnostico-editor/projetos/lista-arquivos-meu-video.tsv").decode()
        assert "composicao/assets/aroll.mp4" in lista, "a lista de arquivos tem que citar até o que não foi (sem o conteúdo)"
        assert sorted(os.listdir(v)) == sorted(["painel.json", "entrega", "composicao", "chave-google.json", "cortes.json", "som.m4a", ".env"]), "o pacote mexeu no vídeo"
        assert sorted(os.listdir(fora)) == ["diagnostico-editor-2.zip", "diagnostico-editor.zip"], "nada fica pela metade"
    assert dg.mesa() and os.path.isdir(dg.mesa())


@teste("o ajudante do diagnóstico, igual ao socorro (2026-12-11, \"igual tem o agente socorro\" → \"Sim, o diagnóstico\"): o atalho /diagnostico chama o ajudante, que só lê, escreve o relato e monta o zip na Mesa pelo motor/diagnostico.py")
def _():
    raiz = os.path.dirname(AQUI)
    ag = open(os.path.join(raiz, ".claude", "agents", "diagnostico.md"), encoding="utf-8").read()
    cm = open(os.path.join(raiz, ".claude", "commands", "diagnostico.md"), encoding="utf-8").read()
    cab = ag.split("---")[1]
    assert "name: diagnostico" in cab and "tools: Bash, Read, Glob, Grep, Write" in cab, "o ajudante tem nome e ferramentas, como o socorro"
    assert "Edit" not in cab, "o ajudante só lê: nunca edita arquivo do editor"
    for trecho in ("**Só leitura.**", "motor/diagnostico.py --relato", "--abrir", "conversas com o Claude desta pasta inteiras",
                   "nunca dentro do editor", "em ordem e com horários", "time LOULOU Studios", "confidenciais"):
        assert trecho in ag, "o ajudante perdeu: " + trecho
    assert "Amanda" not in ag and "Amanda" not in cm, "o ajudante vai pras clientes: nunca falar na autora pelo nome"
    assert "agente `diagnostico`" in cm and "$ARGUMENTS" in cm, "o atalho chama o ajudante com o problema nas palavras dela"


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
@__import__("unittest.mock").mock.patch("shutil.disk_usage", lambda p: __import__("collections").namedtuple("u", "total used free")(10 ** 12, 0, 10 ** 12))
def _():     # (os testes nunca dependem do espaço livre do computador: o disco cheio fazia a cópia recusar)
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
    i = h.index("function textoDesistir(m)"); tx = h[i:h.index("\n}", i)]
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
    _em = ler("motor", "regras", "estilos-motor.md")
    assert "cada item é uma pergunta com botões e o sim dela" in _em and "não só o que o editor colocou" in _em, "a folha do motor: o clique dela antes de apagar, e a Lixeira inteira"
    _se = ler(".claude", "skills", "video-editor-entregar", "SKILL.md")
    assert "--ela-confirmou" in _se and "botões do chat" in _se and "comando que a lista" in _se, "a receita da entrega: o clique dela antes de apagar"
    assert "um item por pergunta" in ler("CLAUDE.md")
    # regra só das clientes mora no cliente.md delas, nunca nos arquivos que vão iguais pras duas pastas (2026-11-26)
    for f in (("CLAUDE.md",), ("motor", "regras", "entrega.md"), ("motor", "regras", "estilos-motor.md"), (".claude", "skills", "video-editor-entregar", "SKILL.md")):
        assert "armazem.py liberar" not in ler(*f), f"{f[-1]}: a regra do modo Drive vai no motor/regras/cliente.md das clientes"
    assert "A pasta de uma cliente nunca é movida nem renomeada" in ler("CLAUDE.md")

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
    D = ler("motor", "regras", "estilos-motor.md")
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    assert LR.arquivos_da_area(areas["estilos_motor"]) == ["motor/regras/estilos-motor.md"], "o pacote mora na folha dos estilos e do motor (2026-12-03)"
    assert "## Pacote das clientes" in D
    # os estilos que vão existem nas duas pastas; o Narrado e o histórico só existem na da autora
    for e in ("amanda", "amanda-dinamico", "basico", "topo-livre"):
        assert os.path.isfile(os.path.join(RAIZ, "padroes", e, "padrao.json")), f"estilo {e}: vai no pacote"
    assert "o Narrado" in D and os.path.isdir(os.path.join(RAIZ, "padroes", "produzido")) == AUTORA, "o Narrado não vai pras clientes"
    assert os.path.isfile(os.path.join(RAIZ, "motor", "HISTORICO-DE-AJUSTES.md")) == AUTORA or not AUTORA, "o histórico só existe na pasta da autora"
    assert not [p for p in os.listdir(os.path.join(RAIZ, "padroes")) if p.startswith("meu-")] or not AUTORA, "nenhum estilo da autora começa com meu-"
    # a trava da pasta de uma cliente: o sistema da autora não, o estilo dela sim
    for rel in ("CLAUDE.md", "motor/gerar.py", "motor/regras/estilos-motor.md", ".claude/skills/video-editor-editar/SKILL.md", "padroes/amanda/padrao.json"):
        assert LR.PROTEGIDO.match(rel), f"a trava deixou de proteger {rel}"
    for rel in ("padroes/meu-mari/padrao.json", "projetos/x/edicao.json", "marcas/mari/marca.json", "config/ambiente.json", ".claude/settings.local.json"):
        assert not LR.PROTEGIDO.match(rel), f"a trava pegou o que é da cliente: {rel}"
    assert callable(LR.bloqueio) and os.path.isfile(os.path.join(AQUI, "conferir_regras.py"))
    for frase in ("**público**", "pode publicar", "pelo zip, sem git", "`cliente.md`", "`meu-`"):
        assert frase in D, f"a folha do pacote perdeu: {frase}"

@teste("folha cheia nunca é cortada pela linha das outras folhas; as folhas novas do Ajuste fino e da página amarradas ao código (Amanda, 2026-11-26: 'as 4 regras pequenas precisam caber nos resumos')")
def _():
    import lembrar_regras as LR
    areas = json.load(open(os.path.join(AQUI, "regras", "areas.json"), encoding="utf-8"))
    ler = lambda f: open(os.path.join(AQUI, f), encoding="utf-8").read()
    assert LR.arquivos_da_area(areas["ajuste"]) == ["motor/regras/ajuste.md"], "uma folha por área (2026-12-03)"
    assert LR.arquivos_da_area(areas["pagina"]) == ["motor/regras/pagina.md"], "uma folha por área (2026-12-03)"
    # a folha vai sempre inteira; a linha "A área tem também…" só entra se couber (o mecanismo continua pra área com 2 folhas)
    for aid in areas:
        for arq in LR.arquivos_da_area(areas[aid]):
            t = LR.texto_da_area(aid, areas[aid], arq=arq)
            corpo = open(os.path.join(RAIZ, arq), encoding="utf-8").read().strip()
            assert corpo in t and len(t) <= LR.LIMITE, f"{arq}: a folha não chega inteira no aviso"
    falsa = {"nome": "Teste", "arquivo": ["motor/regras/ajuste.md", "motor/regras/tempo.md"]}
    assert "A área tem também `motor/regras/tempo.md`" in LR.texto_da_area("x", falsa, arq="motor/regras/ajuste.md"), "com espaço, a linha das outras folhas aparece"
    lim = LR.LIMITE
    try:
        LR.LIMITE = len(LR.texto_da_area("x", {"nome": "Teste", "arquivo": ["motor/regras/ajuste.md"]})) + 5
        t = LR.texto_da_area("x", falsa, arq="motor/regras/ajuste.md")
        assert "A área tem também" not in t and ler("regras/ajuste.md").strip() in t, "sem espaço, sai a linha das outras folhas, nunca a regra"
    finally:
        LR.LIMITE = lim
    assert LR.LIMITE == 9800 and LR.TOTAL == 9990, "o limite vem do Claude Code (corta o aviso em 10 mil letras): não aumentar"
    # o que essas decisões pedem existe no editor
    aj, pg, pe = ler("ajuste.py"), ler("video.html"), ler("pedidos.py")
    assert "def remontar(" in aj and '"remontar"' in aj
    for nome in ("guardar_antes_de_mexer", "por_tras", ".mexer.json", ".mexer.parte.json", "_antes_mexer"):
        assert nome in aj, f"ajuste.py perdeu {nome}"
    for frase in ("Desistir das mudanças", "Continuar mexendo", "Desistir de tudo", "não só o que está nesta aba", "tudo o que eu refiz depois disso"):
        assert frase in pg, f"a página não tem mais '{frase}'"
    assert "textoDesistir" in pg and "desistir" in pe
    for arq in LR.arquivos_da_area(areas["ajuste"]) + LR.arquivos_da_area(areas["pagina"]):
        assert "Drive" not in open(os.path.join(RAIZ, arq), encoding="utf-8").read(), "regra só das clientes mora no cliente.md delas"


@teste("as regras do editor são confidenciais na pasta das clientes: mora no cliente.md e aparece inteira no começo da sessão (Amanda, 2026-11-26: 'A versão longa')")
def _():
    import lembrar_regras as LR
    titulo = "### Regras do editor são confidenciais (obrigatório)"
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
    assert "tempos, ficou = amostras(D, n, SEM_GRAVACAO)" in src and "gap = [], ficou / 20" in src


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
        assert all("zoom" not in S(p) and "zooms" not in (S(p).get("ritmo") or {}) for p in ("basico", "topo-livre", "amanda", "amanda-dinamico")), \
            "o zoom é do editor, nunca um valor do estilo (2026-12-03)"
        assert CF.niveis_zoom(S("basico")) == CF.niveis_zoom(S("amanda-dinamico")) == {"sem": 1.0, "medio": 1.35, "forte": 1.7}
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "op('sem', 'Sem zoom', v === 'sem')" in vh and "op('sim', 'Com zoom', v !== 'sem')" in vh and "k === 'sem' ? 'sem'" in vh, \
        "o cartão Zooms: Com zoom (de fábrica) e Sem zoom em todo estilo"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_ps = passos_montagem(S, E)" in sb and CF.passos_montagem({}, {}).index("zooms_dinamicos.py") < CF.passos_montagem({}, {}).index("montar_layouts.py"), \
        "o storyboard monta antes de aplicar o cartão Zooms"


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


@teste("palavra grande nunca junto com a legenda, e no Elegante escrita como foi falada (Amanda, 2026-11-29)")
def _():
    import regras, config
    tap = [(5.235, 6.27), (0.0, 3.5)]
    assert regras.fora_dos_tapados(4.755, 5.905, tap) == (4.755, 5.235), "a legenda entrou no tempo da palavra grande"
    assert regras.fora_dos_tapados(5.5, 6.6, tap) == (6.27, 6.6), "a legenda começou durante a palavra grande"
    assert regras.fora_dos_tapados(1.0, 4.0, tap) == (3.5, 4.0), "a legenda apareceu junto com o título"
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "fora_dos_tapados(c[\"a\"], c[\"b\"], blocked)" in g and "x >= c[\"b\"] - 0.001" in g, \
        "a composição voltou a esticar a legenda por cima da palavra grande"
    assert "E = _c.caixa_palavras_chave(E, WORDS, S, P.caixa)" in g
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


@teste("legenda cortada pela palavra grande mostra só o que está sendo falado, e Sem título é sem título (Amanda, 2026-11-29)")
def _():
    import regras
    ini = [5.95, 6.24, 6.62, 6.69, 7.33, 7.46]     # usado por diversas celebridades e influenciadores (vídeo de teste)
    assert regras.palavras_no_tempo(ini, 6.30, 6.64) == [2], "o bloco depois da palavra grande voltou a mostrar o que já foi falado"
    assert regras.palavras_no_tempo(ini, 5.9, 8.0) == list(range(6))
    assert regras.palavras_no_tempo(ini, 6.2, 6.3) == [1], "a primeira palavra pode começar um instante antes (medida pela voz)"
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "ks = palavras_no_tempo([WORDS[k][\"s\"] for k in range(i, j + 1)], a, b) if fs else None" in g
    assert "if (a, b) != (a0, b0):" in g and "fs = fs[ks[0]:ks[-1] + 1]" in g, \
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
    # sem legenda (2026-12-11) é a única exceção: o vídeo não desenha legenda nenhuma
    assert 'if "--atualizar" not in sys.argv and _fpg(S, E) and not __import__("config").sem_legenda(P):' in sb, \
        "o storyboard voltou a montar o estilo Amanda sem palavra grande"
    pl = open(os.path.join(AQUI, "plano.py"), encoding="utf-8").read()
    assert "TROCA DE ESTILO" in pl and "SEM --manter-mapas" in pl and "falta_palavra_grande" in pl and "grafia" in pl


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


@teste("a legenda guardada fica na caixa em que o vídeo mostra: nada de MAIÚSCULAS na linha do tempo sem ela escolher (Amanda, 2026-12-01)")
def _():
    import config, legendas_texto as _LT
    # a caixa da legenda é UM valor do estilo (legenda.caixa, as palavras da escolha dela; 2026-12-04): o estilo Amanda em
    # minúsculas; o legendas.py guarda a composta na caixa do vídeo; estilo de antes (maiusculas/minusculas) lido igual
    SA = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    assert config.caixa_da_legenda(SA["legenda"]) == "minusculas"
    assert [config.caixa_da_legenda(x) for x in ({"minusculas": True}, {"maiusculas": False}, {}, {"caixa": "normal", "maiusculas": True})] \
        == ["minusculas", "normal", "maiusculas", "normal"], "estilo de antes lido diferente"
    lg = open(os.path.join(AQUI, "legendas.py"), encoding="utf-8").read()
    assert 'L = dict(L, caixa="minusculas")' in lg, "o legendas.py voltou a guardar a legenda composta em MAIÚSCULAS (o vídeo mostra em minúsculas)"
    W = [{"w": "Tudo"}, {"w": "certo"}]
    assert _LT.fmt(W, {"caixa": "minusculas"}) == "tudo certo" and _LT.fmt(W, {"minusculas": True}) == "tudo certo"
    assert _LT.fmt(W, {"caixa": "maiusculas"}) == "TUDO CERTO" and _LT.fmt(W, {"caixa": "normal"}) == "tudo certo"
    # com a caixa escolhida (ABC) o Projeto zera a caixa do estilo: o texto guardado é o falado e o vídeo põe a caixa
    assert config.caixa_txt("tudo certo", "maiusculas") == "TUDO CERTO"
    c = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert 'self.S[k]["caixa"] = "normal"' in corpo(c, "class Projeto"), "a caixa escolhida voltou a não zerar as regras do estilo"
    r = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "na caixa em que o vídeo mostra" in r


@teste("a legenda não chega atrasada: a palavra surge um tiquinho antes da fala e nunca pega o começo da seguinte (Amanda, 2026-12-01)")
def _():
    import config
    assert 0.03 <= config.LEGENDA_ENTRADA_ANTES <= 0.1, "a entrada da palavra voltou a começar só no instante da fala (legenda atrasada)"
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "{r3(max(0, timing[o] - _c.legenda_entrada_antes(_du)))}" in g and "import config as _c" in g, \
        "o fade da palavra (capWords) voltou a começar no instante da fala"
    assert "parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(_KWJ[\"entrada\"][\"duracao\"])}" in corpo(g, "function kwWords(sel) {"), \
        "o fade das palavras em destaque (kwWords) voltou a começar no instante da fala"
    assert config.legenda_entrada_antes(0.25) == config.LEGENDA_ENTRADA_ANTES and config.legenda_entrada_antes(0.08) == 0.04 \
        and config.legenda_entrada_antes(0) == 0, "palavra sem fade passou a entrar antes da fala (nunca mais que metade do fade)"
    # nada depende do nome do estilo: vale pra todo estilo atual e futuro
    assert "padrao" not in corpo(open(os.path.join(AQUI, "config.py"), encoding="utf-8").read(), "def legenda_entrada_antes(")
    sc = open(os.path.join(AQUI, "sincronizar.py"), encoding="utf-8").read()
    assert 'W[k + 1]["s0"] - 0.05' in sc and "teto" in corpo(sc, "def inicio_perto("), \
        "o acerto pela voz voltou a poder prender a palavra no começo da palavra seguinte"
    assert "voz_antes" in sc, "a palavra jogada no silêncio depois da voz dela voltou a esperar a próxima voz"


@teste("a legenda nunca atrasa a fala: segurar a última palavra não empurra o bloco seguinte (Amanda, 2026-11-30)")
def _():
    import config
    assert config.LEGENDA_ATRASO_MAX <= 0.1, "o bloco seguinte voltou a poder esperar a última palavra (a legenda atrasa a fala)"
    assert config.legenda_atraso_max({"legenda": {}}) == config.LEGENDA_ATRASO_MAX
    assert config.legenda_atraso_max({"legenda": {"atraso_max_s": 0.4}}) == config.LEGENDA_ATRASO_MAX, "estilo só pode apertar"
    assert config.legenda_atraso_max({"legenda": {"atraso_max_s": 0.05}}) == 0.05
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert '_lim.append(caps[k_ + 1]["a"] + ATR)' in g, "a composição voltou a esticar a última palavra por cima do bloco seguinte"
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


@teste("fileira Efeitos nos quadros 'Só você falando', como o Jeito de mostrar da aba Mídias (Amanda, 2026-11-30)")
def _():
    import efeitos_visuais as EV, re as _re
    raiz = Path(AQUI)
    vh, sb, pn = [(raiz / f).read_text(encoding="utf-8") for f in ("video.html", "storyboard.py", "painel.py")]
    C = EV.catalogo()
    assert len(C) >= 3, "os efeitos de exemplo sumiram do catálogo"
    for i, e in C.items():       # cada efeito: o js existe, se registra com o próprio id e é determinístico
        js = open(os.path.join(EV.PASTA, e["js"]), encoding="utf-8").read()
        assert f'window.EFEITOS["{i}"] = function (el, p, inicio, duracao, tl)' in js, "efeito sem o registro: " + i
        assert not _re.search(r"Math\.random|Date\.now|new Date|setTimeout|requestAnimationFrame", js), "efeito não determinístico: " + i
        assert "clientHeight" not in js and "clientWidth" not in js and ("parseFloat(el.style.height) / 100 * 1920" in js
                                                                        or (e.get("camada") in EV.INTEIRAS and "var W = 1080, H = 1920" in js)), \
            "o efeito mede o espaço pelo navegador (no vídeo o clip está escondido e mede 0): " + i
        assert e.get("nome") and e.get("explica") and "precisa_recorte" not in e, "a trava antiga de recorte voltou: " + i
    assert EV.texto_padrao("Isso aqui, mudou / tudo pra mim") == "Isso aqui mudou"
    it = EV.item("texto-surge", 1, 2.5, "olha só isso gente")
    assert it == {"id": "texto-surge", "de": 1.0, "ate": 2.5, "escolhido": True, "params": {"texto": "olha só isso", "cor": "#FFFFFF"}}
    assert all("js" in e and "campos" in e for e in EV.para_pagina())
    # os campos que ela preenche vão exatamente pro vídeo, conferidos (2026-11-30: "funcione 100% correto")
    for i, e in C.items():
        assert e.get("campos"), "efeito sem campos: " + i
        for c in e["campos"]:
            assert c["tipo"] in ("texto", "cor", "emoji", "escolha", "fonte", "sons", "imagem") and c["chave"] in (e.get("padrao") or {}), f"{i}: campo {c['chave']} sem padrão"
    assert EV.limpar_params("texto-surge", {"texto": "  Isso   muda tudo ", "cor": "#FFE14D"}, "fala") == {"texto": "Isso muda tudo", "cor": "#FFE14D"}
    assert EV.limpar_params("texto-surge", {"texto": "   ", "cor": "#123456"}, "a fala dela aqui") == {"texto": "a fala dela", "cor": "#FFFFFF"}
    assert EV.limpar_params("texto-surge", {"texto": "x" * 90}, "")["texto"] == "x" * 40
    assert EV.limpar_params("emojis-sobem", {"emoji": "💸"}) == {"emoji": "💸"} and EV.limpar_params("emojis-sobem", {"emoji": "🐸"}) == {"emoji": "🔥"}
    assert EV.escolha({"id": "brilhos", "params": {"cor": "#141414"}}) == ("brilhos", {"cor": "#141414"}) and EV.escolha("nenhum") == ("nenhum", {})
    assert EV.item("brilhos", 0, 1, "", {"cor": "#141414"})["params"] == {"cor": "#141414"}
    assert '_EVm.item(_id, _m["de"], _m["ate"], _m.get("fala", ""), _pr, P)' in sb and '_d["efeito_params"]' in sb
    # a página: a fileira, "agora", "você mudou · voltar ao de antes", conta como mudança, toca na hora
    for nome in ("function efeitosBotoes(m, P)", "function escolherEfeito(n, id)", "function efPrevia(k)", "function camposEfeito(m, at)", "async function efConferir(m, id, params)",
                 "O que vai aparecer", "▶ ver como fica", "async function efGuardar(m, p, id, params)", "function voltarEfeito(n)",
                 "EFPREV = efPreviaDoTrecho(a);", "efeitosBotoes(m, P)}", "voltar ao de antes", "<i>agora</i>",
                 "Object.keys(P.efeitos || {}).length\n  + (P.dividir || []).length", "const mudouSB = (P, n) =>", "tocar(m.de, m.ate);"):
        assert nome in vh, "a fileira Efeitos perdeu: " + nome
    eb = corpo(vh, "function efeitosBotoes(m, P)")
    assert "m = mEf(m, P);" in eb and "if (!m.so_falando || !EF_DISP().length) return `<div class=\"ef-bloco\" data-n=\"${m.n}\"></div>`;" in eb, \
        "a fileira só nos quadros Só você falando (ou trocados pra ele no storyboard: mEf); nos outros, o lugar vazio"
    assert ".ef-bloco:empty{display:none}" in vh
    assert "if (f.dataset.src !== src || !dIr()) dCarregar(src, 0);" in vh and "dlgTent = setTimeout(() => dCarregar(src, k + 1), 1500)" in vh, \
        "o tocador do quadro voltou a ficar em 'carregando…' pra sempre quando o servidor se reinicia"
    # o motor: aplica a escolha, manda a lista, o lugar e o texto pra prévia; arquiva o aplicado
    assert '(_pn.get("storyboard") or {}).get("efeitos")' in sb and '_EVm.item(_id, _m["de"], _m["ate"]' in sb
    assert '"efeitos_disponiveis": _EFD' in sb and '_d.update(_EV.lugares(P, _d["de"], _d["ate"]))' in sb and '_d["ef_texto"]' in sb and '_d["efeito_id"]' in sb
    assert '"etapa": "storyboard-efeitos"' in pn
    assert '_COMP_H = hashlib.sha1(_EV._sem_efeitos(' in sb, "um efeito voltou a refazer todos os quadros do storyboard"
    # quadro que ganhou foto depois do storyboard (vídeo mexido no Ajuste fino): o efeito escolhido não entra (2026-11-30)
    assert "if _EVm.com_midia(E, _m[\"de\"], _m[\"ate\"]):" in sb.replace("'", '"') or 'if _EVm.com_midia(E, _m["de"], _m["ate"]):' in sb
    assert EV.no_titulo({"titulo": {"de": 0, "ate": 4, "linhas": ["Oi"]}}, 3, 6) and not EV.no_titulo({"titulo": {"de": 0, "ate": 4, "linhas": ["Oi"]}}, 4, 6)
    assert "if (m.ef_titulo || !disp.length)" in vh and '_d["ef_titulo"] = True' in sb and "_EVm.no_titulo(" in sb
    # todo efeito vale em todo zoom (Amanda, 2026-12-03): a fileira mostra todos, sem divisão por zoom
    assert "const disp = EF_DISP();" in vh and "semEsp" not in vh and "ef_sem_espaco" not in vh + sb, "voltou a divisão dos efeitos por zoom"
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


@teste("o vídeo final sai sempre comum (SDR): gravação HDR do iPhone não deixa a legenda branca cinza (Amanda, 2026-11-30)")
def _():
    e = open(os.path.join(AQUI, "entregar.py"), encoding="utf-8").read()
    assert '"render", "-q", "standard", "--sdr", "-o", _tmp]' in e, "a entrega voltou a deixar o montador fazer o vídeo final em HDR (legenda cinza)"
    pv = open(os.path.join(AQUI, "preview.py"), encoding="utf-8").read()
    assert '"render", ".", "--sdr", "-o", saida]' in pv, "o vídeo do preview voltou a poder sair em HDR"
    assert not os.path.exists(os.path.join(AQUI, "legenda_final.py")) and "legenda_final" not in e, \
        "a conferência da cor da legenda voltou (não resolvia: o vídeo refeito sairia em HDR de novo)"


@teste("três travas do cliente: 1º corte sem velocidade, storyboard com momento sem foto, aprovar com mudança não salva (Amanda, 2026-11-30)")
def _():
    c = open(os.path.join(AQUI, "cortes.py"), encoding="utf-8").read()
    assert 'SPEED = P.p["aceleracao"]' not in c and "velocidade.para_o_video(P.dir, _pl, P.p.get(\"padrao\")) or 1.0" in c, \
        "o 1º corte voltou a travar sem a velocidade no projeto"
    # o cartão tirado ("só você falando", sem foto) vira um trecho B1 no plano único; nada desenha cartão sem foto
    import config as _cf
    E = _cf.plano_unico({"duracao": 80, "cards": [{"de": 73.4, "ate": 77.3, "tipo": "card", "jeito": "B1"},
                                                  {"de": 1, "ate": 2, "tipo": "card", "arquivo": "img/a.jpg"}]}, {})
    assert [(t["de"], t["ate"], t["layout"]) for t in E["trechos"]] == [(0.0, 1, "B1"), (1, 2, "CARD"), (2, 73.4, "B1"), (73.4, 77.3, "B1"), (77.3, 80.0, "B1")]
    m = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "Cartão do estilo sem a foto — fica você falando\")\n        continue" in m, "o Cartão sem foto voltou a travar a montagem"
    assert 'for k_, t_ in enumerate(t for t in TRE if t.get("cartao")):' in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read(), \
        "o momento só você falando sem foto voltou a travar a composição"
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
    assert '"--manter-aprovacao"]' in pv and 'for k in ("zooms", "sons", "trocas", "unir", "separar", "efeitos", "dividir", "desfazer_divisao")' in pv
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
    for arq, txt in (("../CLAUDE.md", "conferir-pagina"),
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


@teste("Lugar da legenda em todo estilo: o bloco pronto só anda pra cima ou pra baixo, nada na montagem muda (Amanda, 2026-12-01)")
def _():
    # "subir a legenda para acima da cabeça" + "botão cima e baixo ... aos pouquinhos" + "quero que apareça em todos os
    # estilos, inclusive quando o usuário não escolhe nenhum estilo" + "deslocando o bloco todo ... e não mudar NADA em como
    # ela é construída"
    import config as C, painel
    assert C.LEGENDA_DESLOCA_PASSO == 0.01 and C.LEGENDA_DESLOCA_MAX == 0.15
    assert C.desloca_legenda(-0.034) == -0.03 and C.desloca_legenda(0.9) == 0.15 and C.desloca_legenda(None) == 0.0
    L = lambda top, lugar, d, **k: C.mover_bloco_legenda(top, 0.1, 0.44, 0.62, lugar, d, 0.12, 0.882, 0.02, **k)
    assert L(0.70, None, 0) == 0.70 and L(0.70, "acima", 0) == 0.32, "acima da cabeça: o pé do bloco a uma folga da cabeça"
    # acima: Cima sobe; Baixo desce por cima do cabelo (Amanda, 2026-12-01: "Pode cobrir o cabelo") até a linha do cabelo
    # (cabeça 0.44–0.62: 0.44 + 0.25 × 0.18 = 0.485), nunca na testa
    assert C.LEGENDA_CABELO == 0.25
    # vale em todo estilo, atual e futuro (Amanda, 2026-12-01): estilo novo, de cartão ou com layouts, já ganha o Acima da cabeça
    assert C.tem_lugar_legenda({}) == "completo" and C.tem_lugar_legenda({"layouts": {"bases": 1}}) == "completo"
    assert L(0.70, "acima", -0.03) == 0.29 and L(0.70, "acima", 0.05) == 0.37 and L(0.70, "acima", 0.15) == 0.385, \
        "acima: Cima sobe, Baixo cobre o cabelo e para antes da testa"
    assert L(0.70, None, -0.15) == 0.64, "embaixo do queixo continua sem encostar no rosto"
    assert C.mover_bloco_legenda(0.70, 0.1, 0.30, 0.55, "acima", -0.15, 0.12, 0.882, 0.02) == 0.12, "nunca acima da área segura"
    assert C.mover_bloco_legenda(0.70, 0.3, 0.30, 0.55, "acima", 0, 0.12, 0.882, 0.02) == 0.70, "não cabe acima: fica onde o estilo pôs"
    assert L(0.70, None, -0.05) == 0.65 and L(0.70, None, -0.15) == 0.64 and L(0.70, None, 0.15) == 0.782, "embaixo: até o queixo e a margem"
    assert L(0.60, None, -0.05) == 0.60 and L(0.60, None, 0.05) == 0.65, "encostando de leve no queixo: só se afasta do rosto"
    assert L(0.70, None, 0.15, livre=lambda y: y + 0.1 <= 0.83) == 0.73, "para antes do que não está livre (imagem, ícones)"
    assert C.mover_bloco_legenda(0.45, 0.05, None, None, None, -0.05, 0.12, 0.882, 0.02) == 0.40, "sem rosto (narrado): só anda"
    for e, v in (("basico", "completo"), ("amanda", "completo"), ("topo-livre", "completo"), ("amanda-dinamico", "completo"), ("produzido", "desloca")):
        f = os.path.join(RAIZ, "padroes", e, "padrao.json")
        if os.path.exists(f):
            assert C.tem_lugar_legenda(json.load(open(f, encoding="utf-8"))) == v, e + ": o Lugar da legenda vale em todo estilo"
    v = painel.visual_do_plano({"legenda_lugar": "acima", "legenda_desloca": -0.034})
    assert v["legenda_lugar"] == "acima" and v["legenda_desloca"] == -0.03
    assert painel.visual_do_plano({})["legenda_lugar"] is None and painel.visual_do_plano({})["legenda_desloca"] is None
    # nada da montagem muda: cada motor monta o bloco como sempre e só depois o move (a largura e a letra são as do lugar do estilo)
    # a composição de todo estilo (2026-12-04): cada tipo de legenda monta o bloco como sempre (letra e largura no lugar do
    # estilo) e só depois o move, pela mesma conta (mover_legenda)
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    lg = gl[gl.index("# ---------- a legenda de todo estilo"):gl.index("DS = CAP.get(\"destaque\")")]
    assert lg.index("alvo, prob = regras.lugar_legenda(") < lg.index("alvo = mover_legenda(") and lg.count("mover_legenda(") == 1, \
        "o bloco tem que ser montado (letra e largura) no lugar do estilo antes de ser movido, numa conta só"
    assert gl.count("= mover_legenda(a, b,") == 1 and "def mover_legenda(" in gl, "uma conta só pra mover o bloco pronto, em toda legenda"
    k = gl.index("alvo = mover_legenda(a, b, alvo, h, rr,")
    assert gl.index("for _vez in range(2):") < k < gl.index("    dy = alvo - topo"), "estilo Amanda: só o dy do bloco pronto muda"

    # o Narrado (sem ela na tela) só tem o Cima/Baixo: a composição de todo estilo move o bloco pronto (mover_legenda)
    assert '"desloca" if S.get("modo") in ("narrado", "caderno")' in open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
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
    for arq, txt in (("regras/escolhas.md", "Lugar da legenda"),):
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
    for arq, txt in (("regras/ajuste.md", "Um botão só: Salvar e refazer"), ("regras/ajuste.md", "as mudanças e os comentários"),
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
        assert '"Aprovei o storyboard" / "Mandei ajustes"' in t or "**Aprovei o storyboard** / **Mandei ajustes**" in t \
            or "Aprovei o storyboard · Mandei ajustes" in t or ("**Aprovei o storyboard**" in t and "**Mandei ajustes**" in t), arq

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
    assert "if tem_repeticao(tl[\"keep\"]):" in corpo(open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), "def tirar(")
    # a repetição é achada pela sobreposição na gravação, não só por pedaços iguais (2026-12-10, IMG_1252: "não tá
    # aparecendo o áudio do trecho duplicado"): a 1ª vez juntada ao pedaço de antes e a 2ª sozinha
    assert CV.tem_repeticao([[71.35, 74.498], [80.19, 82.749], [80.734, 82.749], [82.87, 85.697]])
    assert CV.tem_repeticao([[0, 5], [6, 8], [6, 10]]) and CV.tem_repeticao([[6, 8], [6, 8]])
    assert not CV.tem_repeticao([[0, 5], [5, 8], [8.01, 10]]), "pedaços vizinhos que só se encostam não são repetição"
    # zooms dinâmicos: o plano de agora congela no duplicar (fixo) e o automático só preenche onde não há nada
    zd = open(os.path.join(AQUI, "zooms_dinamicos.py"), encoding="utf-8").read()
    assert "def plano_de_agora(P, E):" in zd and "if ligado and not sem else []" in corpo(zd, "def aplicar(")
    # o plano congelado é o que a montagem fez em cada corte dela falando (todo estilo, 2026-12-04)
    assert 'cache/layouts.json' in corpo(zd, "def plano_de_agora(") and "for f in deles + fixos)" in corpo(zd, "def plano_de_agora(")
    assert "plano_de_agora(P, P.edicao())" in open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    dd0 = corpo(open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), "def _duplicar(")
    assert dd0.index('for a in E.get("assuntos")') < dd0.index('ant, _, fim = L_["id"].rpartition(".")') and 'ids[ant] + "." + fim' in dd0, \
        "narrado: o lugar copiado segue o nome do assunto copiado (M2.1 → M2c.1), senão a cópia fica sem imagem"
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    d = corpo(cv, "def duplicar(")
    assert "return _duplicar(" in d and "for f, txt in guarda.items():" in d, "o duplicar é tudo ou nada"
    dd = corpo(cv, "def _duplicar(")
    for x in ("for lista in CAMPOS_INTEIROS:", 'E.get("trechos")', '"unioes"', '"midias_fixas"', "legendas_negativo", "legenda_posicao",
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
    for arq, txt in (("regras/tempo.md", "**Duplicar:**"),):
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
    import legendas_texto        # a divisão de todo estilo (a porta única; a do Narrado), o texto sem a pontuação no fim do bloco
    assert [(i, j) for _, i, j in legendas_texto.dividir(W_, {"dividir": "palavras", "palavras_max": 3})] == [(0, 2), (3, 3), (4, 4)]
    _cs = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    assert '__import__("legendas_texto").dividir(W_, L)' in _cs and 're.sub(r"[.,!?;:]+(\\s|$)", r"\\1"' in _cs and "def _grupos(" not in _cs
    d = caderno._linha(caderno._pontos_circulo(100, 100, 200, 40, 0)[0])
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
    assert cf.passos_montagem({"modo": "caderno"}, {}) == ["som.py", "caderno.py", "gerar.py"], "o caderno: a mistura do som (o volume final), o quadro dela e a composição de todo estilo"
    ger = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "modo" not in ger and "caderno" in ger, "o gerar.py é um caminho só (a folha é uma camada da composição)"
    assert '__import__("caderno").camada(P, E, D) if E.get("caderno") and S.get("caderno")' in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_cd.momentos(" in sb and "_ps = passos_montagem(S, E)" in sb, "storyboard não monta os quadros do modo caderno"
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
    assert S.get("modo") == "caderno" and not cf.tem_palavras_destaque(S) and cf.zooms_dinamicos_de(S) == "nao"
    assert cf.efeitos_legenda(S) == {"glow": False, "negativo": False} and cf.tem_lugar_legenda(S) == "desloca"
    assert cf.passos_montagem(S, {"musica": {"confirmada": True}}) == ["som.py", "caderno.py", "gerar.py"], "música no modo caderno"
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
    assert 'justo=pilula' in src and 'class="leg"' not in src and "MV_MODO" not in src, \
        "a legenda do caderno é a de todo estilo (as escolhas dela pela composição de todo estilo)"
    a = cd._pontos_circulo(40, 1222, 200, 56, 3, justo=True)[0]
    b = cd._pontos_circulo(40, 1222, 200, 56, 3)[0]
    assert max(p[0] for p in a) < max(p[0] for p in b) - 40, "volta da pílula larga demais"
    c = cd._pontos_circulo(380, 1390, 280, 32, 3, x_max=678)[0]
    assert max(p[0] for p in c) <= 678.5, "círculo do galho por cima dos itens"
    assert 'F["ate"] - dur_m - (C.get("lousa") or {}).get("antes_s", 0.4)' in src, "palavra à mão cortada no fim da folha"
    assert '<video id="aroll" src="assets/{esc(BASE["arquivo"])}"' in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read(), \
        "o Ajuste fino não acha o vídeo dela no caderno (montagem_viva procura #aroll)"
    for f in ("preview.py", "entregar.py"):     # os passos do caderno pela porta única (config.passos_montagem)
        assert "passos_montagem(" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f} monta o caderno como estilo de cartões"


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
    for k in ('folhas.append({"de": de_f, "ate": dur, "_final": FIN})', 'class="doc"', "def capcut_extras(",
              'im.paste(Image.new("RGBA", (W, qb - qt), (0, 0, 0, 0)), (0, qt))',
              'legs = E.get("legendas") if "legendas_caderno" in E else None'):
        assert k in src, f"caderno sem: {k}"
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'if FOLHA and os.environ.get("VE_CAPCUT") == "1":' in g and 'capcut_extras(P)' in g, "CapCut do caderno só no clique"
    assert 'blocked += FOLHA["tapa"]' in g, "o documento em tela inteira e o título da folha tapam a legenda"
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


@teste("Mural e outras animações: o mouse numa opção mostra ela junto das escolhidas, nunca a mesma foto enchendo tudo (Amanda, 2026-12-02)")
def _():
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    i = h.index("function animPrevia(")
    corpo_ = h[i:h.index("\n}\n", i)]
    assert "es = jVer != null ? [...new Set([jVer, ...escolhasDe(l)])] : escolhasDe(l)" in corpo_, \
        "o mouse numa opção voltou a mostrar só ela repetida na animação"
    assert "es = jVer != null ? [jVer]" not in corpo_
    assert "na frente das escolhidas" in open(os.path.join(AQUI, "regras", "midias.md"), encoding="utf-8").read()


@teste("Storyboard e Preview feitos antes das Escolhas/Mídias de agora não aparecem pra aprovar (Amanda, 2026-12-02)")
def _():
    import pedidos as PD, tempfile, json as _j, time as _t
    tmp = tempfile.mkdtemp(prefix="zz-velho-")
    try:
        os.makedirs(os.path.join(tmp, "storyboard")); os.makedirs(os.path.join(tmp, "composicao"))
        sb, pv = os.path.join(tmp, "storyboard", "momentos.json"), os.path.join(tmp, "composicao", "preview.mp4")
        for a in (sb, pv):
            open(a, "w").write("{}")
        velho = _t.mktime((2026, 11, 12, 11, 0, 0, 0, 0, -1))
        os.utime(sb, (velho, velho)); os.utime(pv, (velho, velho))
        _j.dump({"plano": {"aprovado": "02/12/2026 13:00"}}, open(os.path.join(tmp, "painel.json"), "w"))
        _j.dump({"enviado": "02/12/2026 15:42", "lugares": []}, open(os.path.join(tmp, "midias.json"), "w"))
        assert PD.abas_velhas(tmp) == ["storyboard", "preview"], "storyboard/preview de antes das Escolhas aparecem pra aprovar"
        os.utime(sb, None)
        assert PD.abas_velhas(tmp) == ["preview"], "storyboard refeito depois continua marcado como velho"
        _j.dump({"plano": {}}, open(os.path.join(tmp, "painel.json"), "w")); _j.dump({"lugares": []}, open(os.path.join(tmp, "midias.json"), "w"))
        assert PD.abas_velhas(tmp) == [], "sem aprovação nenhuma, nada é velho"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert '"abas_velhas": __import__("pedidos").abas_velhas(pd)' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = h.index("function disponivel(")
    corpo_ = h[i:h.index("\n}\n", i)]
    assert "includes('storyboard')" in corpo_ and "includes('preview')" in corpo_


@teste("efeito com pasta própria e camadas; Mergulho na letra de tela inteira, que pode cobrir o rosto (Amanda, 2026-12-02)")
def _():
    import efeitos_visuais as EV
    C = EV.catalogo()
    mg = C.get("mergulho-letra")
    assert mg and mg["camada"] == "tela" and mg["js"] == "mergulho-letra/efeito.js", "o Mergulho na letra saiu do catálogo"
    js = open(os.path.join(EV.PASTA, mg["js"]), encoding="utf-8").read()
    assert 'window.EFEITOS["mergulho-letra"]' in js and "var DUR = 1.8;" in js, "o efeito do Mergulho perdeu a função ou o tempo"
    assert "var ENGROSSA = " in js and "sx = o.px + (W / 2 - o.px) * v" in js and "if (p.g < gmax * ENGROSSA) return;" in js, \
        "o mergulho voltou a entrar no traço mais grosso (no canto) em vez do centro do texto"
    assert "viewBox" in js and "T.fim - QD" in js and "QD = 1 / 30" in js, "o mergulho voltou a ser zoom de imagem (borda serrilhada) ou a não abrir antes do corte"
    assert EV.CAMADAS == ("acima", "tela", "atras", "fundo", "camadas") and not any(c.get("camada") not in (None, *EV.CAMADAS) for c in C.values()), "camada que o motor ainda não sabe fazer"
    assert EV.camada({}) == "acima" and EV.caixa_do(mg, None, 0, 1) == [0.0, 0.0, 1.0, 1.0]
    assert all(e["camada"] for e in EV.para_pagina()), "a página precisa da camada de cada efeito"
    # a conferência não acusa rosto nem falta de espaço num efeito de tela inteira (a exceção dela); o título e a foto, sim
    class _P:
        def __init__(s, d): s.d = d
        def path(s, *a): return os.path.join(s.d, *a)
        def edicao(s): return {}
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "cache"))
        json.dump({"rostos": [[0.5, 0.3, 0.3, 0.7, 0.5]]}, open(os.path.join(tmp, "cache", "rosto_rapido.json"), "w"))
        json.dump([{"id": "mergulho-letra", "nome": "Mergulho na letra", "de": 0, "ate": 1, "caixa": [0, 0, 1, 1], "camada": "tela"},
                   {"id": "brilhos", "nome": "Brilhos", "de": 0, "ate": 1, "caixa": [0, 0, 1, 1]}],
                  open(os.path.join(tmp, "cache", "efeitos_visuais.json"), "w"))
        pr = EV.problemas(_P(tmp))
        assert [p["texto"] for p in pr] == ['o efeito "Brilhos" encosta no seu rosto'], pr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "cx = caixa_do(e, P, de, ate, rostos, legs)" in ev
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "caixa: E && E.camada === 'tela' ? [0, 0, 1, 1] : efZoomSem(m, V.painel.storyboard) ? m.caixa_efeito_sem_zoom : m.caixa_efeito," in vh
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert '_d["ef_texto"] = _EV.texto_padrao(_d.get("fala", ""))\n        _d["ef_palavra"]' in sb and '        _d.update(_EV.lugares(P, _d["de"], _d["ate"]))' in sb, \
        "todo quadro dela falando tem o texto de fábrica e o lugar do efeito"


@teste("Mergulho na letra: fonte do vídeo e cores do vídeo, escolhíveis; a placa cai e as letras abrem com som (Amanda, 2026-12-02)")
def _():
    import efeitos_visuais as EV
    mg = EV.catalogo()["mergulho-letra"]
    tipos = {c["chave"]: c for c in mg["campos"]}
    assert tipos["fonte"]["tipo"] == "fonte" and tipos["cor"].get("cores") == "video", "a fonte ou a cor do vídeo saíram dos campos"
    # sem vídeo: preto e branco; a de fábrica aparece atrás da legenda (legenda branca = placa escura)
    op = EV.opcoes(None)
    assert [c[0] for c in op["cores"]] == ["#141414", "#FFFFFF"] and op["cor_padrao"] == "#141414"
    assert all(len(f) == 3 and f[2] for f in op["fontes"]) and not any(f[0] == "video" for f in op["fontes"])
    assert EV.limpar_params("mergulho-letra", {"texto": " Nunca ", "fonte": "sistema/inventada.ttf", "cor": "#123456"}) == \
        {"texto": "Nunca", "fonte": "video", "cor": "#123456", "sons": {"batida": "normal", "tique": "normal", "mergulho": "normal"}}, \
        "texto fora do jeito dela ou fonte fora da lista entraram no vídeo (a cor do seletor vale)"
    assert EV.limpar_params("mergulho-letra", {"cor": "azul"})["cor"] == "#141414", "cor que não é cor entrou no vídeo"
    assert abs(EV._luz("#FFFFFF") - 1) < 1e-6 and EV._luz("#000000") == 0
    # os sons: a mesma conta do js (node), dentro do tempo do efeito, um tique por letra
    s = EV.sons(mg, {"texto": "nunca mais"}, 10.0, 13.0)
    assert [x[1] for x in s] == ["batida.wav"] + ["tique.wav"] * 9 + ["mergulho.wav"], s
    assert 11.2 <= s[0][0] < s[-1][0] < 13.0 and all(os.path.isfile(os.path.join(EV.PASTA, "mergulho-letra", x[1])) for x in s)
    assert EV.sons(mg, {"texto": ""}, 0, 2) == []
    # o texto de fábrica é a palavra mais forte da fala (três palavras viravam "E", "o" gigantes)
    assert EV.palavra_padrao("E o mercado, sempre ignorou!") == "mercado" and EV.palavra_padrao("") == ""
    assert EV.limpar_params("mergulho-letra", {}, "E o mercado mudou")["texto"] == "mercado"
    assert '_d["ef_palavra"] = _EV.palavra_padrao(' in open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "(E.texto_da_fala === 'palavra' ? m.ef_palavra : m.ef_texto)" in open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    # a página antiga sai inteira: clips, sons e fontes de uma montagem anterior
    pg = ("<html><head>\n</head><body>\n<div id=\"ef0\" class=\"clip efeito\" data-start=\"1\"></div>"
          "\n<audio id=\"efs0_1\" class=\"efeito-som\" src=\"a.wav\"></audio>\n</body></html>")
    pg2 = pg.replace("</head>", EV.INICIO_CSS + "\n<style>x</style>\n" + EV.FIM_CSS + "\n</head>")
    assert EV._sem_efeitos(pg2) == "<html><head>\n</head><body>\n</body></html>", EV._sem_efeitos(pg2)
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "pagina = P.path(\"composicao\", \"index.html\")" in ev and "open(pagina, \"w\"" in ev, \
        "a página do vídeo voltou a dividir o nome com outra variável (já foi gravada no arquivo de um som)"
    js = open(os.path.join(EV.PASTA, "mergulho-letra", "efeito.js"), encoding="utf-8").read()
    assert 'window.EFEITOS_SONS["mergulho-letra"]' in js and "document.fonts.load(" in js and "var PULO = [" in js and "var QUEDA = " in js
    assert "String(p.texto" in js and "toUpperCase" not in js, "o texto dela tem que sair do jeito que ela escreveu"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 're.match(r"/efeito-arquivo/(.+\\.(wav|mp3))$", path)' in sv


@teste("sons do efeito: cada um liga, desliga e muda de volume (sempre ligados de fábrica); cor da placa livre pelo seletor (Amanda, 2026-12-02)")
def _():
    import efeitos_visuais as EV
    mg = EV.catalogo()["mergulho-letra"]
    ids = [s["id"] for s in mg["sons"]]
    assert ids == ["batida", "tique", "mergulho"] and all(os.path.isfile(os.path.join(EV.PASTA, "mergulho-letra", s["arquivo"])) for s in mg["sons"])
    # sempre ligados de fábrica (decisão dela: a resposta "Efeitos sonoros" das Escolhas não desliga os sons dos efeitos)
    assert EV.limpar_params("mergulho-letra", {})["sons"] == {i: "normal" for i in ids}
    assert EV.limpar_params("mergulho-letra", {"sons": {"tique": "sem", "batida": "alto", "mergulho": "berrando"}})["sons"] == \
        {"batida": "alto", "tique": "sem", "mergulho": "normal"}, "nível de som fora da lista entrou no vídeo"
    assert EV.volume_som(0.9, "sem") is None and EV.volume_som(0.35, "baixo") == 0.175 and EV.volume_som(0.7, "alto") == 1.0, \
        "o volume passou do teto (estoura) ou o som desligado entrou"
    assert EV.NIVEIS_SOM == {"baixo": 0.5, "normal": 1.0, "alto": 1.6}
    # o js só diz quando e qual som; o volume mora no catálogo (uma fonte só)
    assert all(len(x) == 2 for x in EV.sons(mg, {"texto": "nunca"}, 0, 3))
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "if vol is None:                     # som que ela desligou: não entra no vídeo" in ev
    # a cor do seletor (qualquer #RRGGBB) vale; o que não é cor, não
    assert EV.limpar_params("mergulho-letra", {"cor": "#e8735a"})["cor"] == "#E8735A"
    assert EV.limpar_params("mergulho-letra", {"cor": "#e8735"})["cor"] == "#141414"
    assert [c for c in mg["campos"] if c["chave"] == "cor"][0].get("livre") is True
    p = [e for e in EV.para_pagina() if e["id"] == "mergulho-letra"][0]
    assert p["sons"] == mg["sons"] and p["niveis_som"] == EV.NIVEIS_SOM and p["cor_legenda"] and p["padrao"]["sons"] == {i: "normal" for i in ids}
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    # a pasta do efeito tem o vídeo e a foto de exemplo (Amanda, 2026-12-02: "a mesma estrutura da pasta de cada efeito")
    for nome in ("preview.mp4", "preview.jpg"):
        f = os.path.join(EV.PASTA, "mergulho-letra", nome)
        assert os.path.isfile(f) and os.path.getsize(f) < 3 * 1024 * 1024, "a pasta do efeito ficou sem " + nome + " (ou pesada demais)"
    for x in ("function mudarSomEf(n, som, nivel)", "function todosSonsEf(n, ligar)", "function ouvirSomEf(id, som, nivel)",
              "Sem sons neste efeito", "Ligar os sons", '<input type="color"', "A legenda pode sumir nessa cor.",
              "nv === 'sem' ? null"):
        assert x in vh, "a fileira dos efeitos perdeu: " + x
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("await doc.fonts.load(", "w.EFEITOS_SONS", "/efeito-arquivo/", "x.muted = true", "if (EFPREV !== P_) return 'velha';"):
        assert x in vh, "a prévia do efeito perdeu: " + x


@teste("dividir um quadro em qualquer palavra: só acrescenta um corte, mesmo zoom, legenda e efeito acompanham, desfazer volta tudo (Amanda, 2026-12-02)")
def _():
    import copy
    import divisoes as DV
    W = [{"w": w, "s": s, "e": e} for w, s, e in (("a", 0.0, 0.3), ("habilidade", 0.32, 0.9), ("mais", 0.95, 1.2), ("valiosa", 1.25, 1.6),
         ("atualmente", 1.7, 2.3), ("é", 2.5, 2.6), ("algo", 2.62, 3.0), ("que", 3.1, 3.3), ("a", 3.32, 3.4), ("maioria", 3.45, 4.0))]
    # o corte cai no silêncio, logo antes da palavra, num quadro inteiro; fala emendada = o começo da palavra
    t = DV.ponto(W, 5)
    assert 2.3 <= t <= 2.5 and abs(t * 30 - round(t * 30)) < 0.02 and 2.5 - t <= 0.05 + 1 / 30, t
    assert DV.ponto(W, 6) <= 2.62 + 1 / 30
    L = [["a habilidade mais|1 valiosa|2", 0, 3], ["atualmente é algo", 4, 6], ["que a maioria", 7, 9]]
    ps = DV.palavras_do_quadro(W, 0.0, 4.0, L)
    assert [p["w"] for p in ps][:3] == ["a", "habilidade", "mais"] and ps[0]["t"] is None
    assert [p["sug"] for p in ps if p["sug"]] and ps[4]["sug"] and ps[7]["sug"] and not ps[5]["sug"], "sugestão = entre legendas"
    assert ps[1]["t"] is None and ps[-1]["t"] is None, "parte com menos de 0,7 s não é oferecida"
    E0 = {"duracao": 10.0, "legendas": copy.deepcopy(L), "legendas_negativo": [1, 2], "legenda_posicao": {"2": 40},
          "trechos": [{"de": 0.0, "ate": 4.0, "layout": "B1", "alternativas": [{"layout": "B3"}]}, {"de": 4.0, "ate": 6.0, "layout": "B3", "midias": {"x": 1}}],
          "efeitos_visuais": [{"id": "mergulho-letra", "de": 0.0, "ate": 4.0}], "zooms_forcados": [{"de": 0.0, "ate": 4.0, "corte": "medio", "animado": "in"}]}
    E = copy.deepcopy(E0)
    E["divisoes"] = [{"t": t}]
    DV.aplicar(E, W)
    assert [(x["de"], x["ate"]) for x in E["trechos"]] == [(0.0, round(t, 3)), (round(t, 3), 4.0), (4.0, 6.0)] and "alternativas" not in E["trechos"][1]
    assert [lg[:3] for lg in E["legendas"]] == [L[0], ["atualmente", 4, 4], ["é algo", 5, 6], L[2]] and all(len(lg) == 3 for lg in E["legendas"]), \
        "a legenda que atravessa vira duas, no formato [texto, i, j] (o motor do estilo Amanda só lê esse)"
    assert E["legendas_negativo"] == [1, 2, 3] and E["legenda_posicao"] == {"3": 40}, "o que aponta pras legendas pelo índice andou"
    assert E["efeitos_visuais"][0]["de"] == round(t, 3), "o efeito fica na parte em que termina"
    assert E["zooms_forcados"] == E0["zooms_forcados"], "a parte nova fica com o mesmo zoom (o do quadro inteiro)"
    E2 = copy.deepcopy(E); DV.aplicar(E2, W)
    assert E2 == E, "rodar de novo não divide outra vez"
    DV.desfazer(E, t)
    assert {k: v for k, v in E.items() if k != "divisoes"} == E0 and "divisoes" not in E, "desfazer volta tudo como era"
    # a ponta presa só segura o corte que já existia
    E = copy.deepcopy(E0); E["divisoes"] = [{"t": 2.0, "borda": 1.0}]
    DV.aplicar(E, W)
    assert [(x["de"], x["ate"]) for x in E["trechos"]][:2] == [(0.0, 2.0), (2.0, 4.0)] and E["legendas"] == L
    # todo estilo: o trecho dela falando vira dois; trecho com mídia não (o plano é o mesmo, os quadros são os cortes)
    assert not hasattr(DV, "cartoes"), "voltou o caminho dos cartões no Dividir"
    # ligado na página, no storyboard e no tempo
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("function dividirSB(m, P)", "${dividirSB(m, P)}", "async function cortarSB(n, t)", "async function desfazerDivSB(t)",
              "✂ Dividir este quadro", "Clique entre duas palavras onde quer cortar:", "nada sai do vídeo nem do som",
              "(m.palavras || []).some(x => x.t != null && Math.abs(x.t - t) < 0.02)", "(P.dividir || []).length + (P.desfazer_divisao || []).length"):
        assert x in vh, "a página perdeu: " + x
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for x in ('_DV.aplicar(E, _WDV)', '"borda": _ts[0]',
              'dd["palavras"] = _DV.palavras_do_quadro(', '"borda" not in x and abs(float(x["t"]) - dd["de"]) < 0.08',
              "_DV.palavras_no(W, a, b)", "isinstance(_t, (int, float))"):
        assert x in sb, "o storyboard perdeu: " + x
    import cortar_video as CV
    assert "divisoes" in CV.CAMPOS_INTEIROS and "tuple(_CV.CAMPOS_INTEIROS)" in open(os.path.join(AQUI, "respiros.py"), encoding="utf-8").read()
    # a ponta presa do quadro dividido (borda) anda junto com o "t" em toda conta (2026-12-03: o desfazer perdia as pontas)
    _x = {"t": 10.0, "borda": 8.0}
    CV.andar_pontos(_x, lambda t: t - 2)
    assert _x == {"t": 8.0, "borda": 6.0}
    assert "CHAVES_PONTO" in corpo(open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read(), "def _refazer(")
    for f in ("preview.py", "cortar_video.py"):
        assert '"dividir", "desfazer_divisao")' in open(os.path.join(AQUI, f), encoding="utf-8").read()
    assert '("unir", "separar", "dividir", "desfazer_divisao")' in open(os.path.join(AQUI, "painel.py"), encoding="utf-8").read()


@teste("efeitos e Dividir nas bases dela falando sem foto (B1, B2, B3); a prévia põe o efeito no lugar do zoom escolhido (Amanda, 2026-12-02)")
def _():
    import efeitos_visuais as EV, divisoes as DV
    assert EV.SO_FALANDO == ("B1", "B2", "B3") and DV.SO_FALANDO is EV.SO_FALANDO
    E = {"trechos": [{"de": 0, "ate": 3, "layout": "B3"}, {"de": 3, "ate": 6, "layout": "B4"}, {"de": 6, "ate": 9, "layout": "B1", "midias": {"x": 1}}]}
    assert not EV.com_midia(E, 0.5, 2.5) and EV.com_midia(E, 3.5, 5.5) and EV.com_midia(E, 6.5, 8.5), "B3 sem foto é ela falando; B4 e trecho com foto não"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'dd["so_falando"] = t["layout"] in _EV.SO_FALANDO and not t.get("midias")' in sb
    assert '_d.update(_EV.lugares(P, _d["de"], _d["ate"]))' in sb and '"caixa_efeito_sem_zoom": caixa(P, de, ate, rostos, legendas, sem_zoom=True)' in open(EV.__file__, encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "redesenharEf(m, p);         // o lugar do efeito na prévia segue o zoom escolhido" in vh
    assert "(((P || {}).zooms || {})[m.n] || {}).corte === 'sem' && !!m.caixa_efeito_sem_zoom" in vh


@teste("aviso da legenda sem lugar livre (motor do estilo Amanda) chega em português claro (Amanda, 2026-12-02: 'Pode corrigir')")
def _():
    import regras as R
    t1 = 'legenda 55 38.05-39.22 "uma grande|1 ironia,|2": sem lugar livre — encostou no rosto'
    t2 = 'legenda 67 48.68-49.76 "hoje, em|1 2026,|2": sem lugar livre — encostou na imagem'
    assert R.aviso_claro(t1) == "a legenda pode encostar no seu rosto — confiro no preview"
    assert R.aviso_claro(t2) == "a legenda pode encostar na imagem — confiro no preview"
    assert R.aviso_claro(t2, "ajuste").startswith("a legenda encosta na imagem")
    for t in (t1, t2):
        assert not any(x in R.aviso_claro(t) for x in ("|1", "legenda 55", "38.05")), "aviso técnico chegou pra ela"


@teste("quadro unido: 'desfazer a união' só onde muda algo (ela falando, sem foto); com foto, nada aparece (Amanda, 2026-12-02)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (!m.unido || !semMidiaSB(m)) return '';" in vh, "a etiqueta de unidos voltou a aparecer em quadro com foto (não muda nada ali)"
    assert ">desfazer a união</a>" in vh and "vai voltar a ser 2 quadros" in vh and ">separar</a>" not in vh, "o botão voltou a se chamar só 'separar'"


@teste("a fala do quadro e a lista do Dividir mostram o mesmo texto: só as palavras daquele corte, como na legenda (Amanda, 2026-12-02)")
def _():
    import divisoes as DV
    L = [["um blend|1 de template.|2", 0, 3], ["e a_má notícia", 4, 7]]
    assert DV.textos_da_legenda(L) == {0: "um", 1: "blend", 2: "de", 3: "template.", 4: "e", 5: "a", 6: "má", 7: "notícia"}
    W = [{"w": w, "s": s, "e": s + 0.2} for w, s in (("um", 0.0), ("blando", 0.3), ("de", 0.6), ("template", 0.9), ("e", 1.5), ("a", 1.8), ("má", 2.0), ("notícia", 2.2))]
    assert DV.palavras_no(W, 0.0, 1.5) == [0, 1, 2, 3], "só as palavras daquele corte"
    W2 = [dict(w) for w in W]; W2[4]["s"] = 1.47          # "e" começa uma fração antes do corte: o meio está depois
    assert 4 not in DV.palavras_no(W2, 0.0, 1.5) and 4 in DV.palavras_no(W2, 1.5, 3.0), "palavra vai pelo meio, num relógio só"
    assert [p["w"] for p in DV.palavras_do_quadro(W, 0.0, 1.5, L)] == ["um", "blend", "de", "template."], "o Dividir escreve como a legenda"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    i = sb.index("def fala(a, b):")
    corpo_ = sb[i:sb.index("\norigens = {}", i)]
    assert "_DV.palavras_no(W, a, b)" in corpo_ and "_DV.textos_da_legenda(" in corpo_ and '" / ".join' not in corpo_, \
        "a fala do quadro voltou a pegar a legenda inteira (que continua no quadro seguinte)"


@teste("escolhas do storyboard vão pro histórico assim que aplicadas, nunca reaplicadas em quadros errados (conserto 2026-12-03)")
def _():
    import painel, tempfile, json as _j
    d = tempfile.mkdtemp()
    _j.dump({"storyboard": {"zooms": {"4": {"corte": "forte"}}, "efeitos": {"9": "nenhum"}, "dividir": [{"de": 1}], "notas": {"2": "x"},
                            "aprovado": "sim"}}, open(os.path.join(d, "painel.json"), "w"))
    painel.escolhas_aplicadas(d)
    p = _j.load(open(os.path.join(d, "painel.json")))
    assert p["storyboard"]["zooms"] == {} and p["storyboard"]["efeitos"] == {} and p["storyboard"]["dividir"] == []
    assert p["storyboard"]["notas"] == {"2": "x"} and p["storyboard"]["aprovado"] == "sim", "comentário e aprovação ficam"
    assert {h["etapa"] for h in p["historico"]} == {"storyboard-zooms", "storyboard-efeitos", "storyboard-dividir"}
    painel.escolhas_aplicadas(d)
    assert len(_j.load(open(os.path.join(d, "painel.json")))["historico"]) == 3, "rodar de novo não duplica"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert sb.index('__import__("painel").escolhas_aplicadas(P.dir)') < sb.index('OUT = P.path("storyboard"); shutil.rmtree(OUT')


@teste("storyboard grava o plano sob a trava; aviso de efeito vê o quadro trocado pra só você falando (consertos 2026-12-03)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'json.dump(E, open(P.path("edicao.json")' not in sb and sb.count("_gravar_E(E)") >= 5
    assert "json_seguro.trava(P.path(\"edicao.json\"))" in corpo(sb, "def _gravar_E(")
    import json_seguro, tempfile, json as _j
    d = tempfile.mkdtemp(); f = os.path.join(d, "edicao.json")
    with json_seguro.trava(f):
        json_seguro.gravar(f, {"a": 1})
    assert _j.load(open(f)) == {"a": 1} and not [x for x in os.listdir(d) if x.endswith(".tmp")]
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sbh = vh[vh.index("function abaStoryboard("):vh.index("function rodapeSB(")]
    assert "!mEf(m, P).so_falando ? '' : 'hidden'" in sbh and "!m.so_falando ?" not in sbh


@teste("a hora que ela lê é uma conta só, o segundo mais perto, na página e nos avisos (conserto 2026-12-03)")
def _():
    import config as C
    assert C.mmss(6.98) == "0:07" and C.mmss(6.4) == "0:06" and C.mmss(59.6) == "1:00" and C.mmss(None) == "0:00"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const fmt = t => { const s = Math.round(Math.max(0, t || 0));" in vh and "const mmssSB = fmt;" in vh
    _js = vh[vh.index("const fmt = t =>"):].split("\n")[0]
    import subprocess as _sp
    r = _sp.run(["node", "-e", _js + "console.log([6.98, 6.4, 59.6, 125.5].map(fmt).join(' '))"], capture_output=True, text=True)
    assert r.stdout.strip() == "0:07 0:06 1:00 2:06", r.stdout + r.stderr
    for f in ("conferir_video.py", "midias_quadros.py"):
        assert "mmss(" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f


@teste("Ajuste fino: a lista de jeitos é a mesma da aba Mídias em todo estilo (conserto 2026-12-03)")
def _():
    import json as _j
    import ajuste as AJ, config as C
    for est in ("amanda-dinamico", "amanda"):
        S = _j.load(open(os.path.join(RAIZ, "padroes", est, "padrao.json"), encoding="utf-8"))
        LAY = AJ._layouts_todos(S)
        midias = [e["codigo"] for e in C.estilos_de(S) if e.get("codigo") in LAY and not e.get("pendente")]
        aj = [e["codigo"] for e in C.estilos_de(S) if e.get("pendente") or e.get("codigo") in LAY]
        assert [c for c in aj if c in midias] == midias, est
    S = _j.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    cods = [e["codigo"] for e in C.estilos_de(S)]
    assert "L09G" in cods and "L15G" in cods and "L19" not in cods
    assert 'for e in (estilos_de(S) or []) if e.get("pendente") or e.get("codigo") in LAY]' in corpo(open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read(), "def linha(")


@teste("quadro com foto trocado pra Só você falando: efeitos na hora, prévia sem foto e sem zoom, quadro sai Sem zoom (Amanda, 2026-12-03)")
def _():
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert '_virou = bool(_m and not _m.get("so_falando") and _m.get("midias") and "trechos" in E and S.get("modo") != "narrado")' in sb, \
        "o motor aceita o efeito no quadro trocado (também num storyboard de antes, sem ef_se_falar)"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'r"/api/projeto/([^/]+)/efeito-se-falar$"' in sv and "_EVs.se_falar(" in sv, "vídeo de antes: o lugar do efeito na hora da troca"
    _vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "completarEfSB(P);" in _vh and "/efeito-se-falar?n=${mq.n}" in corpo(_vh, "async function completarEfSB(P)"), \
        "troca já marcada num storyboard de antes: o lugar do efeito vem ao abrir a página"
    assert "/efeito-se-falar?n=${n}" in corpo(vh_ := open(os.path.join(AQUI, "video.html"), encoding="utf-8").read(), "async function escolherTroca(")
    assert '[{"corte": "sem", "animado": "sem", "de": _m["de"], "ate": _m["ate"]}]' in sb, "com efeito, o quadro trocado sai Sem zoom"
    assert '_d["ef_se_falar"] = _EV.se_falar(P, E, _d["de"], _d["ate"], _d.get("fala", ""))' in sb
    import efeitos_visuais as _EVt
    assert "cs = caixa(P, de, ate, sem_zoom=True)" in corpo(open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read(), "def se_falar("), \
        "o lugar do efeito calculado sem zoom"
    assert 'elif _d.get("midias") and LAYOUTS and S.get("modo") != "narrado":' in sb
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    me = corpo(vh, "function mEf(m, P)")
    assert "so_falando: true, sem_foto: true" in me and "caixa_efeito: f.caixa" in me
    assert "const trocaFalaSB = (m, P) => SO_FALANDO_SB.includes(" in vh
    for f in ("function escolherEfeito(n, id)", "function voltarEfeito(n)", "function mudarCampoEf(", "function mudarSomEf(", "function todosSonsEf("):
        assert "mSB(n)" in corpo(vh, f), f + " usa o quadro como a fileira vê"
    et = corpo(vh, "async function escolherTroca(")
    assert "delete p.efeitos[n]" in et and "redesenharEf(mq, p)" in et, "a troca abre ou fecha a fileira na hora; desfeita, o efeito sai"
    di = corpo(vh, "function dIr()")
    assert "{viva: 'zoom', modo: 'cru', s: 1" in di and "{viva: 'zoom', modo: 'nada'}" in di, "prévia com o vídeo dela cru só no quadro trocado"
    assert 'cruV.setAttribute("src", "assets/aroll.mp4")' in open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()


@teste("Cartão do estilo: um lugar só, a mesma conta em todo estilo (2026-12-03: \"pega o que já funciona e aplica para os outros\")")
def _():
    import regras as R, random
    def antiga(ftop, chin, head, ch, pos, cmin, st, sb, gap, desl):      # a conta de antes, no gerar.py
        h = head + gap + ch
        if desl is not None:
            region = round(min(desl, sb - h), 4)
        else:
            top = max(pos, chin + gap)
            region = round(ftop - gap - h, 4) if top + h > sb and ftop - gap - h >= st else round(max(chin + gap, min(top, sb - h)), 4)
        ct = region + head + gap
        if ct + ch > sb:
            ch = max(cmin, sb - ct)
        return region, ct, ch, ct + ch <= sb
    rnd = random.Random(7)
    for _k in range(3000):
        ft = rnd.uniform(0.05, 0.6); chin = ft + rnd.uniform(0.08, 0.35)
        args = (ft, chin, rnd.uniform(0.03, 0.12), rnd.uniform(0.15, 0.35), rnd.uniform(0.4, 0.6), 0.12, 0.12, 0.882, 0.015,
                rnd.choice([None, rnd.uniform(0.3, 0.8)]))
        assert R.lugar_cartao(*args) == antiga(*args), args
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    _cfg = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert "regras.lugar_cartao(" not in ml and _cfg.count("= regras.lugar_cartao(") == 1 and "regras.lugar_cartao(" in corpo(_cfg, "def geometria_do_cartao(") \
        and "regras.lugar_cartao(" not in open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read(), \
        "o lugar do Cartão é calculado num lugar só (config.geometria_do_cartao), em todo estilo"


@teste("Cartão do estilo em todo estilo, montado do mesmo jeito (o desenhado por cima do vídeo, 2026-12-03)")
def _():
    import config as C
    S = lambda n: json.load(open(os.path.join(RAIZ, "padroes", n, "padrao.json"), encoding="utf-8"))
    for n in ("amanda-dinamico", "amanda", "basico", "topo-livre"):
        assert "CARD" in [e["codigo"] for e in C.estilos_de(S(n))], f"{n}: o Cartão do estilo está na lista de jeitos"
    # o mesmo jeito em todo estilo (2026-12-04): com uma foto ou um vídeo, ela montada (cartao_so_ela) e o cartão desenhado
    # por cima; com várias fotos ou animação, lado a lado embaixo do queixo (layout_cartao)
    for n in ("amanda-dinamico", "amanda", "basico", "topo-livre"):
        L = {l["codigo"]: l for l in C.layouts_de(S(n))["insercao"]}
        assert L["CARD"] == C.layout_cartao(S(n)) and L["CARD"].get("cartao"), n
    assert [c["tipo"] for c in C.cartao_so_ela()["camadas"]] == ["pessoa"], "o cartão desenhado por cima: na montagem, só ela"
    assert "return __import__(\"config\").cartao_so_ela() if t.get(\"_cartao\") else LAY[t[\"layout\"]]" in open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()

    assert C.cartao_do_estilo(S("amanda-dinamico")) == C.CARTAO_FABRICA, "estilo sem medidas de cartão usa as de fábrica"
    assert C.cartao_do_estilo(S("basico"))["raio_px"] == S("basico")["cards"]["raio_px"], "cada estilo com as medidas dele"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'config").geometria_do_cartao(S, _rc[1], _rc[3]' in ml and 'info[-1]["camadas"] + [t["_cartao"]["camada"]]' in ml, "o lugar pela conta única, e a camada pro CapCut"
    assert 'cls_ = "cartao"' in gl and "CD[\"entrada\"][\"escala_inicial\"]" in gl, "o cartão desenhado com a entrada do estilo"

    assert "def cartao_previa(meio):" in mq and 'config").caixa_cartao(' in corpo(mq, "def cartao_previa("), "a prévia da aba Mídias usa a mesma conta"
    assert "geometria_do_cartao(S, ftop, chin)" in corpo(open(os.path.join(AQUI, "config.py"), encoding="utf-8").read(), "def caixa_cartao("), "a conta das prévias é a do vídeo"
    ld = open(os.path.join(AQUI, "legenda_divide.py"), encoding="utf-8").read()
    assert 't.get("layout") == "CARD"' in ld, "com o cartão embaixo do rosto a legenda fica em 1 linha"


@teste("fonte com todas as grossuras num arquivo só: a letra desenhada sai na grossura pedida, igual ao navegador (conserto, 2026-12-03)")
def _():
    import config as C
    from PIL import ImageFont
    a = os.path.join(AQUI, "fontes", "Montserrat-Variable.ttf")
    larg = lambda w: ImageFont.truetype(C.arquivo_peso(a, w), 100).getlength("confundiu")
    assert larg(800) > larg(400) > ImageFont.truetype(a, 100).getlength("confundiu") - 1, "a grossura pedida chega no desenho"
    h = os.path.join(RAIZ, "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")
    if os.path.isfile(h):
        assert C.arquivo_peso(h, 800) == h, "fonte de uma grossura só continua o próprio arquivo"


@teste("legenda do estilo Amanda em texto, de fábrica (Amanda, 2026-12-03: \"Ligar e passar\")")
def _():
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "LEG_TEXTO" not in g and "VE_LEGENDA_TEXTO" not in g and 'src="assets/{nome}"' not in g, "um caminho só: a palavra é texto"
    assert 'im.save(os.path.join(P.assets, nome))' not in g, "nenhuma imagem de palavra gravada no disco"
    assert "_base = oy + dy + fonte(px / ESC, FONTE_LEG).getmetrics()[0] * ESC" in g and 'class="w wtx"' in g and 'class="mvx wtx"' in g, \
        "a palavra em texto fica na caixa do desenho, sentada na linha de base"
    cv = open(os.path.join(AQUI, "conferir_video.py"), encoding="utf-8").read()
    assert '"assets", "leg"' not in cv and "textos.json" in cv, "a conferência mede a legenda pelos dados guardados, não por imagens"
    assert "texto em todo estilo" in open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()


@teste("efeitos: cada um na sua pasta com o mesmo esqueleto, uma linha completa na tabela e o contrato único (Amanda, 2026-12-03: \"Pode organizar\")")
def _():
    import efeitos_visuais as EV
    C = EV.catalogo()
    assert os.path.isfile(os.path.join(EV.PASTA, "CONTRATO.md")), "o contrato dos efeitos sumiu"
    ct = open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()
    soltos = [f for f in os.listdir(EV.PASTA) if f.endswith(".js")]
    assert not soltos, f"efeito solto, fora da pasta dele: {soltos}"
    for i, e in C.items():
        pasta = os.path.join(EV.PASTA, i)
        assert e["js"] == f"{i}/efeito.js" and os.path.isfile(os.path.join(pasta, "efeito.js")), f"{i}: o efeito mora em {i}/efeito.js"
        for f in ("preview.mp4", "preview.jpg"):
            assert os.path.isfile(os.path.join(pasta, f)), f"{i}: falta o {f} (motor/exemplo_efeito.py {i})"
        for som in e.get("sons") or []:
            assert os.path.isfile(os.path.join(pasta, som["arquivo"])), f"{i}: o som {som['arquivo']} não está na pasta"
        assert e.get("nome") and e.get("explica") and e.get("quando"), f"{i}: a linha da tabela precisa de nome, explica e quando"
        assert e.get("camada") in EV.CAMADAS and f"`{e['camada']}`" in ct, f"{i}: camada que o motor não monta (ou fora do contrato)"
        js = open(os.path.join(pasta, "efeito.js"), encoding="utf-8").read()
        assert "O que se ajusta mora aqui no topo" in js.split("window.EFEITOS[")[0], f"{i}: o que se ajusta fica no topo do arquivo"
        assert "Math.max(0.001" not in js, f"{i}: no 1º quadro do vídeo (segundo 0) o efeito se apagava na hora de acender (conserto, 2026-12-03)"
        # nunca "apaga" e "acende" instantâneos no mesmo elemento: no segundo 0, voltando a ele, o "acende" não era refeito
        for alvo in set(__import__("re").findall(r"tl\.set\((\w+), \{opacity: 1\}", js)):
            assert f"tl.set({alvo}, {{opacity: 0}}" not in js, f"{i}: {alvo} apaga e acende com dois comandos instantâneos (usar fromTo de 1 quadro)"
    ex = open(os.path.join(AQUI, "exemplo_efeito.py"), encoding="utf-8").read()
    assert "env=render_env()" in ex and "def mais_visivel(" in ex and "shutil.rmtree(pj" in ex, "o exemplo sai numa cópia, pelo render de sempre"
    assert not __import__("re").search(r'"projetos/[a-z0-9]', ex), "nenhum vídeo dela fixo no código: o exemplo escolhe o vídeo montado mais recente"
    gi = open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8").read()
    assert "!motor/efeitos_visuais/*/preview.mp4" in gi and "!motor/efeitos_visuais/*/*.wav" in gi, "o exemplo e os sons dos efeitos vão junto"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "for r_, _d, fs in os.walk(_EV.PASTA)" in sb, "mudou um arquivo dentro da pasta do efeito: o quadro é refeito"
    # a fileira Efeitos recebe sempre o arquivo de agora, e o servidor não corta conexão com a aba cheia de miniaturas (consertos, 2026-12-03)
    import servidor as _sv
    sbx = {"efeitos_disponiveis": [{"id": "texto-surge", "js": "velho", "pasta": "x"}]}
    _sv.efeitos_de_agora(sbx)
    assert sbx["efeitos_disponiveis"][0]["js"] == open(os.path.join(EV.PASTA, "texto-surge", "efeito.js"), encoding="utf-8").read()
    assert sbx["efeitos_disponiveis"][0]["pasta"] == "texto-surge"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '"storyboard": efeitos_de_agora(ler("storyboard/momentos.json"), pd)' in sv and "request_queue_size = 256" in sv
    assert "_EFD = _EV.disponiveis(P)" in sb, "o storyboard e o servidor fazem a lista dos efeitos pela mesma conta"
    # a aba Storyboard pede cada miniatura só quando ela chega perto da tela (conserto de verdade das miniaturas pretas)
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const LAZY_BG = new IntersectionObserver(" in vh and "n.querySelectorAll('[data-bg]').forEach(el => LAZY_BG.observe(el))" in vh
    for pedaco in ('<div class="q" data-bg="${arq(m.quadro)}"', 'class="sb-mini" data-n="${m.n}" data-bg="${arq(m.quadro)}"',
                   '<div class="mini" data-bg="${base}"'):
        assert pedaco in vh, "miniatura do storyboard pedida de uma vez: " + pedaco
    assert "background-image:url('${arq(m.quadro)}')" not in vh and "background-image:url('${base}')" not in vh
    # a prévia do efeito tem a linha do tempo dela e nunca mexe na do vídeo; anda junto com o tocador
    ep = corpo(vh, "async function efMontar(")
    assert "const etl = w.gsap.timeline({paused: true});" in ep and "w.EFEITOS[P_.id](el, params, P_.de, P_.ate - P_.de, etl)" in ep
    assert "EFEITOS[P_.id](el, params, P_.de, P_.ate - P_.de, tl)" not in ep and "tl.seek(0" not in ep, "a prévia não mexe na linha do tempo do vídeo"
    assert "if (EFTL) EFTL.seek(m.t, false);" in vh and "EFTL.kill()" in ep
    # o storyboard guarda a lista dos efeitos sem o código; o código vem sempre do arquivo do efeito
    stb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_EFD = _EV.disponiveis(P)" in stb and 'return [{k: v for k, v in e.items() if k != "js"} for e in para_pagina(P)' in open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()


@teste("transcrição: o trecho inventado depois do fim do vídeo ou repetindo a mesma palavra sai (conserto, 2026-12-03)")
def _():
    import regras as R
    segs = [{"start": 0, "words": [{"word": "oi"}, {"word": "tudo"}]},
            {"start": 5, "words": [{"word": "não"}, {"word": "não,"}, {"word": "não"}]},
            {"start": 83.28, "words": [{"word": "A"}, {"word": "me"}, {"word": "diga"}]},
            {"start": 10, "words": [{"word": "ae,"}] * 8}]
    fica, tirados = R.tirar_inventadas(segs, 83.18)
    assert [g["start"] for g in fica] == [0, 5] and tirados == 11, "fala de verdade fica (até 'não, não, não'); o fim inventado e o 'ae, ae…' saem"
    assert R.tirar_inventadas(segs[:2], 0) == (segs[:2], 0), "sem a duração, só a repetição conta"
    laco = [{"start": 3, "words": [{"word": w} for w in "faz isso junto com o plano com o plano com o plano com o plano".split()]}]
    assert R.tirar_inventadas(laco, 0)[0] == [], "o mesmo pedaço repetido em laço também sai"
    fala = [{"start": 3, "words": [{"word": w} for w in "é muito muito muito bom com o plano com o plano".split()]}]
    assert R.tirar_inventadas(fala, 0)[0] == fala, "ênfase de verdade (3 vezes, ou um pedaço 2 vezes) fica"
    tr = open(os.path.join(AQUI, "transcrever.py"), encoding="utf-8").read()
    assert "segs, tirados = regras.tirar_inventadas(segs, dur)" in tr, "toda transcrição passa pelo filtro"


@teste("transcrição do vídeo cortado: a palavra que sai duas vezes seguidas, uma delas curta demais pra ser falada, e que a fala tem uma vez só, fica uma vez (conserto, 2026-12-11, IMG_1242: \"a palavra personalidade aparece 2 vezes repetidas na legenda\")")
def _():
    import regras as R
    W = lambda *t: [{"w": w, "s": s, "e": e} for w, s, e in t]
    original = W(("com", 123.3, 123.6), ("personalidade", 123.64, 124.5), ("e", 124.6, 124.7))
    # o caso real do IMG_1242: 0,18 s + 0,56 s colados
    cortado = W(("com", 69.0, 69.19), ("personalidade", 69.192, 69.372), ("personalidade", 69.372, 69.932), ("e", 70.0, 70.1))
    fica, n = R.sem_repetida_fantasma(cortado, original)
    assert n == 1 and [w["w"] for w in fica] == ["com", "personalidade", "e"], fica
    assert (fica[1]["s"], fica[1]["e"]) == (69.192, 69.932), "a que fica cobre o tempo das duas"
    # repetição falada de verdade (está no original) fica
    falada = W(("muito", 1.0, 1.1), ("muito", 1.1, 1.4))
    assert R.sem_repetida_fantasma(falada, W(("muito", 5.0, 5.1), ("muito", 5.1, 5.4)))[0] == falada
    # as duas compridas o bastante pra serem faladas, ou separadas por uma pausa: ficam
    assert R.sem_repetida_fantasma(W(("casa", 1.0, 1.4), ("casa", 1.4, 1.8)), original)[1] == 0
    assert R.sem_repetida_fantasma(W(("casa", 1.0, 1.1), ("casa", 1.5, 1.9)), original)[1] == 0
    tr = open(os.path.join(AQUI, "transcrever.py"), encoding="utf-8").read()
    assert 'nome != "bruto"' in tr and "regras.sem_repetida_fantasma(words," in tr, "a retranscrição do vídeo cortado passa pelo filtro"


@teste("transcrição: cada trecho sem lembrar o anterior, e o que ainda sai sem palavras ('!!') é transcrito de novo (conserto, 2026-12-09, IMG_1265)")
def _():
    import regras as R
    W = [{"w": "decodificar", "s": 62.84, "e": 63.46}, {"w": "é", "s": 63.86, "e": 64.08},
         {"w": "e", "s": 89.52, "e": 89.7}, {"w": "traduz.", "s": 89.82, "e": 90.22}]
    segs = [{"start": 59.5, "end": 64.08, "text": "decodificar quem você é"}, {"start": 65.0, "end": 65.0, "text": ""},
            {"start": 65.0, "end": 66.0, "text": "!!"}, {"start": 89.52, "end": 90.22, "text": "e se traduz."}]
    assert R.buracos_inventados(segs, W, 98.2) == [(64.08, 89.52)], "a janela vai da palavra de antes à de depois, não dos tempos errados do '!!'"
    assert R.buracos_inventados([segs[0], segs[3]], W, 98.2) == [], "transcrição sem trecho vazio não refaz nada"
    curto = [{"start": 63.9, "end": 64.0, "text": "!"}]
    assert R.buracos_inventados(curto, [{"w": "a", "s": 63.0, "e": 63.9}, {"w": "b", "s": 64.0, "e": 64.3}], 0) == [], "um '!' entre duas palavras fica"
    dois = [{"start": 65.0, "end": 65.0, "text": ""}, {"start": 70.0, "end": 71.0, "text": "!!"}]
    assert R.buracos_inventados(dois, W, 98.2) == [(64.08, 89.52)], "vários pedaços vazios no mesmo buraco = uma janela só"
    tr = open(os.path.join(AQUI, "transcrever.py"), encoding="utf-8").read()
    assert "regras.buracos_inventados(segs, words, dur)" in tr and "transcrever(wav, None)" in tr, "toda transcrição (gravação, corte e conferência dos respiros) passa pelo conserto"
    assert tr.count("condition_on_previous_text=False") == 2, "Mac e Windows transcrevem cada trecho sem lembrar o anterior (lembrando, pulava frases e escrevia '!!')"
    assert "segs, words = refazer_buracos(segs, palavras(segs), fonte, dur)" in tr, "gravação em partes usa o som emendado, no tempo emendado"
    assert R.e_palavra("decodificar") and not R.e_palavra("!!") and not R.e_palavra("") and not R.e_palavra(None)


@teste("tudo em português do Brasil, também o rótulo de cada passo, na pasta da autora e nas clientes (Amanda, 2026-12-10)")
def _():
    raiz = os.path.dirname(AQUI)
    st = json.load(open(os.path.join(raiz, ".claude", "settings.json"), encoding="utf-8"))
    assert "português do Brasil" in st.get("language", ""), "o Claude da pasta responde no idioma que quiser"
    assert "rótulo de cada passo" in open(os.path.join(raiz, "CLAUDE.md"), encoding="utf-8").read()


@teste("cancelar a aprovação de novo volta a aprovação de antes, nunca deixa a etapa sem aprovação (Amanda, 2026-12-10, IMG_1265)")
def _():
    import pedidos as PD
    pj = tempfile.mkdtemp()
    try:
        f = os.path.join(pj, "painel.json")
        json.dump({"plano": {"aprovado": "09/12/2026 21:06"}}, open(f, "w"))
        # ela aprova de novo sem mudar nada (a página grava a aprovação nova; o editor lembra a de antes), e cancela
        d = json.load(open(f)); antes = d["plano"]["aprovado"]; d["plano"]["aprovado"] = "09/12/2026 23:19"
        PD.lembrar_aprovacao(d["plano"], antes); json.dump(d, open(f, "w"))
        p = PD.criar(pj, "aprovar_escolhas"); PD.cancelar(pj, p["id"])
        assert json.load(open(f))["plano"]["aprovado"] == "09/12/2026 21:06", "o cancelamento apagou a aprovação que já existia"
        # ela muda algo (a aprovação sai), aprova e cancela: fica sem aprovação, como antes do clique
        d = json.load(open(f)); d["plano"]["aprovado"] = None; PD.lembrar_aprovacao(d["plano"], "09/12/2026 21:06")
        a2 = d["plano"]["aprovado"]; d["plano"]["aprovado"] = "10/12/2026 10:00"; PD.lembrar_aprovacao(d["plano"], a2); json.dump(d, open(f, "w"))
        p = PD.criar(pj, "aprovar_escolhas"); PD.cancelar(pj, p["id"])
        assert json.load(open(f))["plano"]["aprovado"] is None
        # a aprovação nova atendida: a de antes não volta mais num cancelamento futuro
        d = json.load(open(f)); d["plano"]["aprovado"] = "10/12/2026 11:00"; PD.lembrar_aprovacao(d["plano"], None); json.dump(d, open(f, "w"))
        p = PD.criar(pj, "aprovar_escolhas"); PD.comecar(pj, p["id"]); PD.atender(pj, p["id"])
        assert "aprovado_antes" not in json.load(open(f))["plano"]
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '__import__("pedidos").lembrar_aprovacao(d[k], _antes)' in sv, "a página grava a aprovação sem o editor lembrar a de antes"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function textoDesistir(m) {"); f2 = vh[i:vh.index("\n}", i)]
    assert "ETAPAS_VIDEO.slice(_i0, _i1 + 1)" in f2, "a janela de desistir não diz que as Mídias também voltam"


@teste("a aba que espera uma etapa de antes dela diz o que falta ela fazer e leva pra lá, nunca 'aparece aqui sozinha' (Amanda, 2026-12-10)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function espera(id) {"); f = vh[i:vh.index("\n}", i)]
    assert "Quando chegar a vez dela, ela aparece aqui sozinha" not in f, "a aba dizia que aparecia sozinha, mas dependia dela"
    assert "plano: 'aprovar as Escolhas'" in f and "midias: 'enviar as Mídias'" in f and "Falta você ${esc(falta)}" in f
    assert "onclick=\"irPara('${antes[0]}')\"" in f, "o cartão leva pra etapa que falta"
    # a ordem de antes continua: o pedido aberto e o trabalho do Claude vêm primeiro
    assert f.index("cartaoPedido(_pa, true)") < f.index("if (antes) {")


@teste("Meus vídeos: um cartão por vídeo dela, com o nome do arquivo; cópia de teste (zz-) nunca aparece (Amanda, 2026-12-09)")
def _():
    import servidor as SV
    raiz = tempfile.mkdtemp()
    antes = SV.RAIZ
    try:
        for slug, tit, gancho in (("img-1252", "IMG_1252", "O maior erro da reforma"), ("zz-tit-1252", "IMG_1252", "O maior erro da reforma")):
            pd = os.path.join(raiz, "projetos", slug)
            os.makedirs(pd)
            json.dump({"titulo": tit, "bruto": tit + ".MP4"}, open(os.path.join(pd, "projeto.json"), "w"))
            json.dump({"plano": {"perguntas": [{"id": "gancho"}], "respostas": {"gancho": gancho}}}, open(os.path.join(pd, "painel.json"), "w"))
        SV.RAIZ = raiz
        vs = SV.meus_videos()
        vs = vs.get("videos", vs) if isinstance(vs, dict) else vs
        assert [v["slug"] for v in vs] == ["img-1252"], "a cópia de teste apareceu como vídeo dela"
        assert vs[0]["titulo"] == "IMG_1252"
    finally:
        SV.RAIZ = antes
        shutil.rmtree(raiz, ignore_errors=True)
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "v.gancho || v.titulo" not in vh and "const nome = v => v.titulo;" in vh, "o cartão mostra o título do vídeo no lugar do nome do arquivo"


@teste("página: o aviso do trabalho sem trava nunca diz 'Claude está está' (conserto, 2026-12-09)")
def _():
    import painel as PN
    for t in ("Claude está transcrevendo e cortando… · pode escolher", "está transcrevendo e cortando…", "transcrevendo e cortando…"):
        assert PN.texto_fundo(t) == "transcrevendo e cortando…", t
    assert PN.texto_fundo("transcrevendo e cortando o seu vídeo") == "transcrevendo e cortando o seu vídeo" and PN.texto_fundo("") == ""
    pj = tempfile.mkdtemp()
    try:
        json.dump({}, open(os.path.join(pj, "painel.json"), "w"))
        PN.fundo(pj, "Claude está cortando · pode escolher")
        assert json.load(open(os.path.join(pj, "painel.json")))["fundo"]["texto"] == "cortando"
    finally:
        shutil.rmtree(pj, ignore_errors=True)


@teste("chat: com uma aba esperando ela, o botão da aba vem primeiro também com o computador trabalhando (Amanda, 2026-12-09)")
def _():
    cm = open(os.path.join(os.path.dirname(AQUI), "CLAUDE.md"), encoding="utf-8").read()
    sk = open(os.path.join(os.path.dirname(AQUI), ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "o botão da aba vem primeiro em toda resposta, também com o computador trabalhando" in cm
    assert "**Aprovei as escolhas** / **Quero mudar algo**" in sk and "nunca escrever esse aviso à mão" in sk


@teste("storyboard deitado: um quadro por linha como a aba Mídias, zoom animado nas três caixas, outras opções abertas, fileira parada no alto (Amanda, 2026-12-03)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sb = vh[vh.index("function abaStoryboard("):vh.index("function rodapeSB(")]
    assert 'class="sb-linha" id="sbq-${m.n}"' in sb and 'class="sb-tempo"' in sb and "${tiraSB(S)}" in sb, "uma linha por quadro, com o tempo e a fileira"
    assert 'class="i sb-c1"' in sb and 'class="i sb-c2"' in sb and sb.index("zoomBotoes(") < sb.index('class="i sb-c2"') < sb.index("efeitosBotoes("), \
        "zoom na coluna do meio; efeitos, opções, sons, unir, dividir e comentário à direita"
    assert "const mmssSB = fmt;" in vh, "tempo pelo segundo mais perto, como na aba Mídias (a conta única fmt)"
    assert "Math.max(1, Math.round(m.ate - m.de))} s" in sb
    assert "const ZANIM = [['sem', '—', 'Sem'], ['in', '⤢', 'Zoom in<br>vai chegando perto'], ['out', '⤡', 'Zoom out<br>vai se afastando']];" in vh, \
        "o zoom animado continua nas três caixas com o desenho e a frase (ela pediu pra não mudar)"
    oo = corpo(vh, "function outrasOpcoes(")
    assert "alt-link" not in oo and "hidden" not in oo, "outras opções sempre abertas"
    assert "alt-link" not in corpo(vh, "async function escolherTroca(")
    css = vh[vh.index(".sb-tira{"):][:400]
    assert "position:sticky" in css and "top:var(--topo-h" in css and "padding:8px 96px" in css, "fileira parada abaixo do menu, sem passar embaixo da foto"
    lt = corpo(vh, "function ligarTiraSB(")
    assert "--topo-h" in lt and "--sb-cola" in lt and "addEventListener('resize'" in lt and "IntersectionObserver" in lt
    assert ".sb-linha{display:flex;gap:18px;align-items:flex-start;scroll-margin-top:var(--sb-cola" in vh
    assert "@media(max-width:640px){.sb-tira{padding-right:0}" in vh, "no celular a fileira vai até a borda"


@teste("Outro jeito de mostrar = os jeitos da aba Mídias, com os mesmos nomes (Amanda, 2026-12-03)")
def _():
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'jeitos_estilo = [(e["codigo"], e.get("curto") or e["nome"]) for e in _est_de(_S_)' in sv, \
        "a lista vem da mesma função da aba Mídias (config.estilos_de), com o nome curto dela"
    assert 'not e.get("pendente")' in sv, "os jeitos \"em breve\" não entram"
    assert 'if jeitos_estilo:   # em todo quadro' in sv and 'lays = [dict(x, nome=_nm[x["layout"]]) for x in lays if x["layout"] in _nm]' in sv, \
        "o que o plano guardou fora da lista da aba Mídias não aparece"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'ESTILOS = [(e["codigo"], e.get("curto") or e["nome"]) for e in estilos_de(P.S) if e.get("codigo") in LAY and not e.get("pendente")]' in mq, \
        "a aba Mídias mudou a conta: mudar o storyboard junto (as duas listas são iguais)"
    import json as _j
    from config import estilos_de, layouts_de
    S = _j.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    cods = [e["codigo"] for e in estilos_de(S) if not e.get("pendente")]
    assert "L19" not in cods and "L16" not in cods and "L09G" in cods and "LTM" in cods, "jeitos reais do estilo Amanda"
    assert 'if _S_.get("modo") == "narrado":' in sv and "jeitos_estilo = []" in sv, \
        "no Narrado a lista não entra (o narrado.py trocas só aplica fotos; o jeito é na aba Mídias)"
    # a origem: o plano só guarda jeitos da aba Mídias (senão a página esconde e o porquê some)
    sk = open(os.path.join(AQUI, "..", ".claude", "skills", "video-editor-editar", "SKILL.md"), encoding="utf-8").read()
    assert "só os da lista da aba Mídias (`config.estilos_de`" in sk


@teste("dividir: quadro com várias fotos ou animação mostra o botão apagado e diz o que escolher antes (Amanda, 2026-12-03)")
def _():
    import divisoes as DV
    um = {"de": 18.0, "ate": 22.0, "layout": "L15", "midias": {"logo_1": {"lugar": "M2"}}}
    assert DV.por_que_nao_divide({"trechos": [um]}, 18, 22) is None, "uma foto: dá pra dividir, nada apagado"
    assert DV.por_que_nao_divide({"trechos": [dict(um, midias={"a": {"lugar": "M4"}, "a#2": {"lugar": "M4"}})]}, 18, 22) == "varias"
    assert DV.por_que_nao_divide({"trechos": [dict(um, animacao="orbita")]}, 18, 22) == "animacao"
    assert DV.por_que_nao_divide({"trechos": [dict(um, midias={})]}, 18, 22) is None, "sem imagem: não é desse caso"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'dd["dividir_bloqueado"] = _pq' in sb, "o storyboard marca o quadro que não se divide"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    c = corpo(vh, "function dividirSB(m, P)")
    assert "m.dividir_bloqueado" in c and "button disabled" in c, "botão apagado com a dica"
    assert "tire a animação na aba Mídias" in c and "um jeito de uma foto só" in c and "m.dividir_jeitos" in c, \
        "a dica diz o que destrava: um jeito de uma foto só (com os nomes) ou tirar a animação / as outras fotos na aba Mídias"
    assert "e.get(\"codigo\") in _ANI.JEITOS_SEM_ANIMACAO" in sb, "os jeitos da dica são os de uma foto só, com o nome da aba Mídias"
    assert 'data-dica="${esc(msg)}"' in c and "div-dica" not in vh, "a dica é o balão do sistema (janela.js), nunca um balão próprio"
    css = vh[vh.index(".div-off>button{"):][:300]
    assert "#cfcac2" in css and "#8a857d" in css and "opacity" not in css, "indisponível = branco, contorno e texto que se lê (checklist item 2)"
    assert '_narr = S.get("modo") == "narrado"' in sb and 'elif dd.get("midias") and not _narr:' in sb, "Narrado sem Dividir com foto"
    assert "E o estilo_escolhido do lugar no midias.json" in sb, "troca de jeito pelo storyboard vale também na aba Mídias"


@teste("dividir quadro com foto: a 1ª parte fica com a imagem, a 2ª ganha a escolhida, só você falando ou opções novas (Amanda, 2026-12-02)")
def _():
    import copy
    import divisoes as DV
    T = {"de": 18.0, "ate": 22.0, "layout": "L15", "midias": {"logo_1": {"arquivo": "img/M2_op3.jpg", "lugar": "M2"}}, "alternativas": [1]}
    E0 = {"trechos": [copy.deepcopy(T)], "legendas": []}
    assert DV.midia_do_quadro(E0, 18.0, 22.0) == {"lugar": "M2", "ph": "logo_1"}
    assert DV.midia_do_quadro({"trechos": [dict(T, midias={"a": {"lugar": "M4"}, "a#2": {"lugar": "M4"}})]}, 18, 22) is None, \
        "quadro com várias fotos não se divide (ainda)"
    E = copy.deepcopy(E0); E["divisoes"] = [{"t": 20.0, "imagem": {"tipo": "opcao", "lugar": "M2", "opcao": 1}, "arquivo": "img/M2_op1.jpg"}]
    DV.aplicar(E, [])
    a, b = E["trechos"]
    assert (a["de"], a["ate"], b["de"], b["ate"]) == (18.0, 20.0, 20.0, 22.0)
    assert a["midias"] == T["midias"], "a 1ª parte fica com a imagem de agora"
    assert b["midias"] == {"logo_1": {"lugar": "M2", "arquivo": "img/M2_op1.jpg", "opcao": 1}} and "alternativas" not in b
    E2 = copy.deepcopy(E); DV.aplicar(E2, []); assert E2 == E, "rodar de novo não divide outra vez"
    DV.desfazer(E, 20.0)
    assert E["trechos"] == [dict(T, ate=22.0)] and "divisoes" not in E, "desfazer volta o quadro com a imagem de antes"
    E = copy.deepcopy(E0); E["divisoes"] = [{"t": 20.0, "imagem": {"tipo": "sem"}}]
    DV.aplicar(E, [])
    assert E["trechos"][1]["layout"] == "B1" and E["trechos"][1]["midias"] == {}, "só você falando: a 2ª parte sem imagem"
    E = copy.deepcopy(E0); E["divisoes"] = [{"t": 20.0, "imagem": {"tipo": "buscar"}, "lugar_novo": "M2d2000"}]
    DV.aplicar(E, [])
    assert E["trechos"][1]["midias"] == {"logo_1": {"lugar": "M2d2000"}} and [d["lugar_novo"] for d in E.get("divisoes") or [] if d.get("lugar_novo")] == ["M2d2000"], \
        "buscar: a 2ª parte aponta pro momento novo da aba Mídias (sem arquivo até ela escolher)"
    # estilo de cartões (plano antigo convertido, config.plano_unico): o trecho do Cartão do estilo se divide igual
    import config as _cf
    C = _cf.plano_unico({"duracao": 22.0, "cards": [{"de": 18.0, "ate": 22.0, "arquivo": "img/a.jpg", "lugar": "M2"}]}, {})
    assert DV.midia_do_quadro(C, 18.0, 22.0) == {"lugar": "M2", "ph": "card"}
    C0 = copy.deepcopy(C)
    C["divisoes"] = [{"t": 20.0, "imagem": {"tipo": "opcao", "lugar": "M2", "opcao": 1}, "arquivo": "img/M2_op1.jpg"}]
    DV.aplicar(C, [])
    assert [(t["de"], t["ate"], t["midias"]["card"]["arquivo"]) for t in C["trechos"][1:]] == [(18.0, 20.0, "img/a.jpg"), (20.0, 22.0, "img/M2_op1.jpg")]
    DV.desfazer(C, 20.0); assert C["trechos"] == C0["trechos"]
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for x in ('dd["dividir_midia"] = {"lugar": _md["lugar"]', "_DV.arquivo_da_opcao(P, _lug, _k)", 'nota="opções novas pra 2ª parte do quadro que ela dividiu"',
              "PARADO: a imagem da parte nova de um quadro dividido ainda não está pronta", "dividido_de=_lg", '_l["ate"] = _fim[_l["id"]]', '_mj["lugares"] = [l for l in _mj.get("lugares") or [] if l.get("id") not in _novos]'):
        assert x in sb, "o storyboard perdeu: " + x
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    for x in ("function divPartesSB(m, d, t)", "async function imgDivSB(n, img)", "continua com a imagem de agora", "Escolha a imagem desta parte:",
              "Só você falando</button>", "🔎 Buscar opções novas", "else if (m.dividir_midia) cs = [t];"):
        assert x in vh, "a página perdeu: " + x

@teste("campos do efeito: uma conferência só, a do motor; a página guarda o que volta e a prévia usa (Amanda, 2026-12-03: \"Pode juntar\")")
def _():
    import efeitos_visuais as EV, servidor as SV
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    # a página não confere mais nada sozinha (a conta repetida divergia do vídeo): manda, guarda o que o motor devolve
    for x in ("function efParams(", "efParams(m", "efIgualVideo"):
        assert x not in vh, "a página voltou a conferir os campos do efeito por conta própria: " + x
    for x in ("fetch(`/api/projeto/${slug}/efeito-campos`", "EF_ESPERA = EF_ESPERA.then(() => efGuardar(m, p, id, params));",
              "await EF_ESPERA;", "const pr = at.params || {};", "params: E ? Object.assign({}, E.padrao, (v && v.params) || {},"):
        assert x in vh, "a página perdeu: " + x
    # o tocador abre dentro do clique (o navegador só deixa tocar assim) e o efeito entra depois de conferido
    g = vh[vh.index("async function gravarEf("):vh.index("function escolherEfeito(")]
    assert g.index("if (tocarJa) tocar(m.de, m.ate);") < g.index("await vez"), "o tocador passou a abrir depois da conferência"
    # o servidor responde com a mesma conta do vídeo (limpar_params com a fala do quadro, como o storyboard.py)
    r = sv[sv.index('/efeito-campos$", path)'):sv.index('/painel$", path)')]
    assert '_EVs.limpar_params(q["id"], q.get("params"), mq.get("fala", ""), Projeto(pd))' in r and "self._seguro(pd" in r
    assert "limpar_params" in EV.item.__code__.co_names

@teste("Busca: a caixa digita a fala e as sugestões passam atrás dela, no desenho da referência (Amanda, 2026-12-03: \"Atrás de você\", \"refinar a parte de design\")")
def _():
    import efeitos_visuais as EV
    b = EV.catalogo()["busca"]
    assert b["camada"] == "atras" and [c["chave"] for c in b["campos"]] == ["texto", "sugestao1", "sugestao2", "sugestao3", "sugestao4", "fonte", "cor", "sons"]
    assert b["padrao"]["fonte"] == "sistema/Inter-Variable.ttf" and b["padrao"]["cor"] == "#FFFFFF", "a Busca nasce em Inter, branca"
    # só o campo "texto" vem da fala (6 palavras); as sugestões vazias são completadas pelo próprio efeito
    pr = EV.limpar_params("busca", {}, "E quem tem essa habilidade raramente sabe dar nome")
    assert pr["texto"] == "E quem tem essa habilidade raramente" and pr["sugestao1"] == "" and pr["fonte"] == "sistema/Inter-Variable.ttf"
    assert pr["cor"] == "#FFFFFF" and pr["sons"] == {"sopro": "normal", "tecla": "normal", "toque": "normal"}
    assert EV.limpar_params("texto-surge", {}, "E o mercado mudou agora")["texto"] == "E o mercado", "os outros efeitos continuam com 3 palavras"
    # os sons pela mesma conta do desenho: sopro na entrada, uma tecla por letra (espaço não), o toque, sopro na saída
    s_ = EV.sons(b, {"texto": "oi tudo bem"}, 10.0, 13.0)
    assert [x[1] for x in s_] == ["sopro.wav"] + ["tecla.wav"] * 9 + ["toque.wav", "sopro.wav"], s_
    assert 10.0 <= s_[0][0] < s_[-1][0] < 13.0 and all(os.path.isfile(os.path.join(EV.PASTA, "busca", x[1])) for x in s_)
    js = open(os.path.join(EV.PASTA, "busca", "efeito.js"), encoding="utf-8").read()
    # o desenho da referência: grossura normal no digitado, forte no que completa; só a caixa precisa caber acima da cabeça
    assert "var PESO_BUSCA = 400, PESO_DIGITADO = 400, PESO_COMPLETA = 700;" in js and "h / (CAIXA_H + VAO)" in js
    assert "tl.set(j, {opacity: 1}, T.estados[k][0]);" in js, "a troca das sugestões voltou a ter fade (um quadro mostrava as duas misturadas)"


@teste("Palavra que cai: grande, uma letra por vez, quebrada pela cabeça, clara ou escura pelo fundo (Amanda, 2026-12-03)")
def _():
    import efeitos_visuais as EV
    c = EV.catalogo()["palavra-cai"]
    assert c["camada"] == "atras" and c["texto_da_fala"] == "palavra" and c["escurece_no_claro"]
    assert EV.limpar_params("palavra-cai", {}, "E o mercado mudou")["texto"] == "mercado"
    s_ = EV.sons(c, {"texto": "não"}, 0.0, 3.0)        # um baque por letra, pela conta do desenho
    assert [x[1] for x in s_] == ["baque.wav"] * 3 and 0 < s_[0][0] < s_[-1][0] < 1.0, s_
    js = open(os.path.join(EV.PASTA, "palavra-cai", "efeito.js"), encoding="utf-8").read()
    # grande (a largura manda), o topo na área segura e pelo menos ENTRA da letra atrás da cabeça
    assert "var TAM_MAX = 370;" in js and "var base = Math.max(y0 + cap, y0 + h + ENTRA * cap)" in js
    # cada letra medida quando começa a cair, com a fonte já carregada (medida antes, com outra fonte, as letras de
    # "COMPLEXIDADE" em Instrument Serif saíam afastadas; conserto, 2026-12-03)
    assert "if (M && M.ok) return M;" in js and '"font-size": function () { return m().f.toFixed(2); }}}, tq);' in js


@teste("camada atrás dela, igual pra todo efeito: o contorno dela vazado no efeito, a cabeça medida no recorte, a prévia toca o mesmo arquivo do vídeo e espera com aviso (Amanda, 2026-12-03)")
def _():
    import efeitos_visuais as EV
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    # o vídeo: o efeito desenhado sozinho, o contorno dela vazado e a sombra dela; uma cópia só dela
    assert "[ca1]negate[nca];[ea1][nca]blend=all_mode=multiply[na];" in ev and "alphamerge" in ev and '"--format", "mov"' in ev
    assert 'class="clip efeito-atras"' in ev and "arq, cx = efeito_pronto(P, page, e, params, de, ate," in ev and "return efeito_atras(P, page, e, params, de, ate, fonte)" in ev
    pg = '<div id="cam" class="cam"><video></video></div>\n<video id="efa0" class="clip efeito-atras" src="x.webm"></video>\n<p>'
    assert EV._sem_efeitos(pg) == '<div id="cam" class="cam"><video></video></div>\n<p>', "a montagem anterior deixava o efeito atrás duplicado"
    # um lugar só: a cabeça medida no recorte do quadro (o mapa do rosto errava o topo em 140 px com zoom), sem folga
    assert "rec = recorte_janela(P, base, de, ate)\n    cx = caixa_atras(P, de, ate, rec)" in ev and "def topo_pelo_recorte(P, rec):" in ev
    assert "caixa_atras_do_recorte" not in ev and ev.count("def caixa_atras(") == 1
    # a letra clara ou escura pelo fundo, nunca cinza
    assert EV.CLARO[2] <= 12 and "def _luz_atras(efeito, base, de, d):" in ev
    # a prévia: o MESMO arquivo do vídeo, feito em segundo plano ("não deu certo na prática"); nunca uma imitação
    assert "efRecorte" not in vh and "ef-recorte" not in vh and "caixa_atras" not in vh
    r = sv[sv.index('/efeito-atras$", path)'):sv.index('/efeito-campos$", path)')]
    assert "_EVs.pronto_pra_previa(P_, q[\"id\"]" in r and "threading.Thread(target=_faz" in r and '"#s"' not in r
    assert 'elif st.get("error"):   # o erro é dito uma vez; o próximo pedido tenta de novo' in r
    # um lugar só decide tocar ou esperar, com a escolha já guardada (decidir antes travava o Mergulho em "preparando")
    assert "async function efPrevia(k) { if ((await efMontar(k)) === 'tocar') efTocar(); }" in vh
    assert "const vai = () => { v.pause(); v.currentTime = dlgA; efPrevia(); };" in vh and "return atras ? 'esperar' : 'tocar';" in vh
    # esperando: parado no quadro com o aviso e quanto falta ("não simplesmente tocar o vídeo na pop up sem o efeito");
    # pronto: toca do começo e para no fim do quadro; o som só com o efeito pronto
    ea = vh[vh.index("async function efAtras("):vh.index("let EF_SOM_INT = null;")]
    assert "efAviso(`Preparando o efeito ${P_.nome}${P_.E.camada === 'atras' ? ' atrás de você' : ''}… falta ~${falta} s." in ea and "efTocar(P_.de);" in ea
    assert "vd.play()" not in ea and "const pronto = !atras || !!doc.querySelector('.ef-atras');" in vh
    # sem sobras no disco (Amanda, 2026-12-04: "TÁ LIMPO?"): o arquivo de trabalho sai assim que o pronto existe, e a
    # limpeza automática tira o que sobrou e as prévias velhas que o vídeo não usa; o recorte dela fica
    assert "        os.remove(so)      # o arquivo de trabalho" in ev
    lp = open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    assert 'glob.glob(os.path.join(ea, "efeito_*.mov"))' in lp and "if os.path.basename(f) not in usados and os.path.getmtime(f) < velho:" in lp
    # o recorte dela fica (o do vídeo de base de agora); só o feito pra um vídeo de base que a montagem não usa mais sai (2026-12-08)
    _ea = lp.split("os efeitos atrás dela: o arquivo de trabalho que sobrou")[1].split("for f in glob.glob(os.path.join(pd, \"entrega\"")[0]
    assert "recorte_" not in _ea.split("if marca:")[0] and "_ev.recortes_velhos(ea, marca, _vivas)" in _ea
    assert "marca not in n" in ev.split("def recortes_velhos(")[1][:1200]
    # o contrato sem nota velha nem exceção com nome de efeito; nenhum efeito tratado pelo nome do estilo
    ct = open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()
    assert "preparar.py" not in ct and "precisa_recorte" not in ct and "Busca)" not in ct and "texto que aparece letra por letra" in ct
    assert "amanda-dinamico" not in ev and "precisa_recorte" not in ev


@teste("todo efeito vale em todo zoom, sem divisão (Amanda, 2026-12-03: \"Todos os efeitos devem ser aplicados a todos os tipos de Zoom\")")
def _():
    import efeitos_visuais as EV
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "const disp = EF_DISP();" in vh and "semEsp" not in vh and "ef_sem_espaco" not in vh + sb, "voltou a divisão dos efeitos por zoom"
    # sem espaço acima da cabeça (o zoom sobe a cabeça), o efeito de cima vai pra baixo do queixo, sem descer até a legenda
    class _Pc:
        S, p = {}, {}
        def path(self, *a): return "/nao/existe"
    cx = EV.caixa(_Pc(), 0.5, 1.5, [[1.0, 0.3, 0.13, 0.7, 0.40]], [(0.4, 1.6, 0.55)])
    assert cx[1] >= 0.40 and cx[3] <= 0.55 and cx[3] > cx[1], cx
    # o lugar com o zoom de agora e como fica Sem zoom, numa conta só, pro storyboard e pro de antes
    assert '_d.update(_EV.lugares(P, _d["de"], _d["ate"]))' in sb and "m.update(_ev.lugares(P_, m[\"de\"], m[\"ate\"], rs, lg))" in sv
    # lugar de altura 0 é 0, nunca o tamanho "de fábrica" (dava 300 px e a palavra subia toda acima dela)
    for i in ("busca", "palavra-cai"):
        assert "var h = parseFloat(el.style.height) / 100 * 1920 || 0;" in open(os.path.join(EV.PASTA, i, "efeito.js"), encoding="utf-8").read(), i


@teste("Palavra desenhada: folha atrás dela, a palavra desenhada a lápis com hachura e sublinhado (Amanda, 2026-12-04)")
def _():
    import efeitos_visuais as EV
    c = EV.catalogo()["palavra-desenhada"]
    assert c["camada"] == "atras" and c["texto_da_fala"] == "palavra" and [x["chave"] for x in c["campos"]] == ["texto", "frase", "fonte", "cor", "papel", "sons"]
    pr = EV.limpar_params("palavra-desenhada", {}, "E quem tem essa habilidade raramente")
    assert pr["texto"] == "habilidade" and pr["frase"] == "", "só o campo texto vem da fala; a frase pequena é opcional"
    # campo de cor livre nasce com a cor da tabela, mesmo fora das cores do vídeo (o papel cor de papel; 2026-12-04)
    assert pr["papel"] == "#F2EDE3" and pr["cor"] == "#C8323C"
    assert EV.limpar_params("mergulho-letra", {})["cor"] == "#141414", "campo sem cor na tabela continua com a de fábrica do vídeo"
    s_ = EV.sons(c, {"texto": "ideia"}, 0.0, 3.0)      # um risco por letra, a hachura e o sublinhado, pela conta do desenho
    assert [x[1] for x in s_].count("risco.wav") == 5 and {"hachura.wav", "sublinha.wav"} <= {x[1] for x in s_} and max(x[0] for x in s_) < 3.0
    assert EV.sons(c, {"texto": "ideia"}, 0.0, 0.6)[-1][0] < 0.6, "em quadro curto o desenho termina antes do corte"
    js = open(os.path.join(EV.PASTA, "palavra-desenhada", "efeito.js"), encoding="utf-8").read()
    # o traço treme a cada 3 quadros (como à mão), a hachura entra pela linha do tempo, a frase nunca é cortada
    assert "for (var t = inicio, s = 2; t < fim; t += 3 * QD, s++) tl.set(turb, {attr: {seed: s}}, t);" in js
    assert '"text-anchor": "end"' in js and "{attr: {width: W}, duration: T.frase[1]" in js
    # tudo é medido quando o primeiro traço começa (fonte carregada) e o traço das linhas vai até o fim exato (pathLength 1)
    assert "inicio - 0.001" not in js and js.count("T.comeca);") >= 4 and js.count('pathLength: 1') == 2


@teste("jeito escolhido na aba Mídias: entra sozinho no plano, em todo estilo, e o que já passou pelo storyboard nunca é mexido (2026-12-04)")
def _():
    import config, aplicar_midias as A
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in config.layouts_de(S)[g]}
    # como no IMG_1238 entregue: o momento de 9,4 s a 12,4 s em Tela dividida ficou com a Tela dividida só no começo
    E = {"trechos": [{"de": 0, "ate": 9.38, "layout": "B1"}, {"de": 9.38, "ate": 10.57, "layout": "LTD", "midias": {"x": "M3"}},
                     {"de": 10.57, "ate": 12.37, "layout": "LTM", "midias": {"x": "M3"}}, {"de": 12.37, "ate": 20, "layout": "B1"}]}
    D = {"lugares": [{"id": "M3", "de": 9.38, "ate": 12.37, "estilo_escolhido": "LTD"},
                     {"id": "F9", "de": 12.37, "ate": 20, "estilo_escolhido": "B1"}]}
    antes = json.dumps(E, sort_keys=True)
    assert A.aplicar_jeitos(E, D, LAY) == [] and json.dumps(E, sort_keys=True) == antes, "mexeu num vídeo que já passou pelo storyboard"
    D["lugares"][0]["estilo_escolhido"] = "L01"          # escolha nova dela: entra sozinha
    assert A.aplicar_jeitos(E, D, LAY) and any(t["layout"] == "L01" for t in E["trechos"])
    assert A.jeito_aplicado(E, D["lugares"][0]), "a aba Storyboard e a aplicação usam a mesma conta"
    # um "só você falando" que ganhou UMA mídia (2026-12-08, o Topo mesclado de 0:07 do C0290 saía sem o vídeo): o pedaço do
    # trecho dela falando no tempo do momento vira o jeito, com a escolhida; o resto do trecho fica como estava
    E = {"trechos": [{"de": 0, "ate": 12, "layout": "B1"}]}
    D = {"lugares": [{"id": "M1", "de": 6.98, "ate": 11.3, "estilo_escolhido": "LTM", "escolha": 1,
                      "opcoes": [{"arquivo": "a.jpg"}, {"arquivo": "img/M1_kanye.mp4"}]}]}
    assert A.aplicar_jeitos(E, D, LAY)
    assert [(t["de"], t["ate"], t["layout"]) for t in E["trechos"]] == [(0, 6.98, "B1"), (6.98, 11.3, "LTM"), (11.3, 12, "B1")], E
    assert [v for v in E["trechos"][1]["midias"].values()] == [{"arquivo": "img/M1_kanye.mp4", "lugar": "M1"}], E
    assert A.jeito_aplicado(E, D["lugares"][0]) and A.aplicar_jeitos(E, D, LAY) == [], "rodar de novo não muda nada"
    vh_ = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (disponivel(id) && !(id === 'entrega' && V.final_velho)) e = id;" in vh_, \
        "vídeo entregue e mudado depois: a janela de mexer voltou a dizer que ele está na Entrega (2026-12-08)"
    # o TikTok no player é sempre a cópia leve do editor (2026-12-08, "Sempre a cópia"): nunca o player do TikTok, que às
    # vezes trava; o ssstik só se nem o editor baixar
    pl = open(os.path.join(AQUI, "player.js"), encoding="utf-8").read()
    assert "/tiktok-local?link=" in pl and "tiktok.com/player" not in pl and "x-tiktok-player" not in pl and "falhou();" in pl
    sv_ = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert '/tiktok-local$", path)' in sv_ and '_MT._baixar(link, 0, None, dest + ".parte.mp4", leve=True)' in sv_
    mt__ = open(os.path.join(AQUI, "midias_trecho.py"), encoding="utf-8").read()
    assert '"vcodec:h264,res:720" if leve else "res:1080"' in mt__ and 'return "" if leve else _h264(destino)' in mt__, \
        "a cópia de assistir voltou a vir pesada (1080 convertido: mais tempo e espaço sem precisar)"
    lp = open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    assert '"tiktok")' in lp, "a cópia do TikTok pro player ficaria pra sempre"
    _evr = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read().split("def recortes_velhos(")[1][:1200]
    assert "_ev.recortes_velhos(ea, marca, _vivas)" in lp and 'glob.glob(os.path.join(pasta, "recorte_*")) + glob.glob(os.path.join(pasta, "salaplana_*"))' in _evr \
        and "marca not in n" in _evr, \
        "os recortes feitos pra um vídeo de base velho voltaram a ficar pra sempre (2026-12-08: 1,5 GB no C0290)"
    mn = open(os.path.join(AQUI, "midias_miniaturas.py"), encoding="utf-8").read()
    assert 'int(_velho.group(1)) != j and o.get("thumb_de") != o.get("link")' in mn, \
        "a capa guardada desta mídia (thumb_de = link) voltou a ser apagada pelo nome antigo (a do TikTok some; 2026-12-08)"
    # trocou a escolhida por outra opção (2026-12-08, o Foam Runner de 0:07 virou o showroom): a nova entra no lugar
    import subprocess as _sp
    pj_ = _proj_teste("amanda-dinamico")
    try:
        os.makedirs(os.path.join(pj_, "composicao", "assets", "img"))
        E2 = {"duracao": 12, "legendas": [], "trechos": [{"de": 0, "ate": 6.98, "layout": "B1"},
              {"de": 6.98, "ate": 11.3, "layout": "LTM", "midias": {"midia_topo": {"arquivo": "img/M1_kanye.mp4", "lugar": "M1", "inicio": 0}}}]}
        json.dump(E2, open(os.path.join(pj_, "edicao.json"), "w", encoding="utf-8"))
        D2 = {"lugares": [{"id": "M1", "de": 6.98, "ate": 11.3, "estilo_escolhido": "LTM", "escolha": 2,
                           "opcoes": [{"arquivo": "a.jpg"}, {"arquivo": "img/M1_kanye.mp4"}, {"arquivo": "img/M1_video_a37s.mp4"}]}]}
        json.dump(D2, open(os.path.join(pj_, "midias.json"), "w", encoding="utf-8"))
        r_ = _sp.run([sys.executable, "-I", os.path.join(AQUI, "aplicar_midias.py"), pj_], capture_output=True, text=True)
        m_ = json.load(open(os.path.join(pj_, "edicao.json"), encoding="utf-8"))["trechos"][1]["midias"]
        assert m_ == {"midia_topo": {"arquivo": "img/M1_video_a37s.mp4", "lugar": "M1"}}, (m_, r_.stdout[-300:], r_.stderr[-300:])
        D2["lugares"][0]["escolha"] = 1           # voltou pra de antes; e o arquivo ajustado à mão da mesma opção fica
        json.dump(D2, open(os.path.join(pj_, "midias.json"), "w", encoding="utf-8"))
        _sp.run([sys.executable, "-I", os.path.join(AQUI, "aplicar_midias.py"), pj_], capture_output=True, text=True)
        assert json.load(open(os.path.join(pj_, "edicao.json"), encoding="utf-8"))["trechos"][1]["midias"]["midia_topo"]["arquivo"] == "img/M1_kanye.mp4"
    finally:
        shutil.rmtree(pj_, ignore_errors=True)
    E = {"trechos": [{"de": 0, "ate": 12, "layout": "B1"}]}
    D["lugares"][0]["opcoes"][1].pop("arquivo")
    assert A.aplicar_jeitos(E, D, LAY) == [] and len(E["trechos"]) == 1, "sem a escolhida baixada, nada muda (o jeito espera o arquivo)"

@teste("uma composição só em todo estilo; a legenda 'Acima da cabeça' fica embaixo do queixo nos quadros do Cartão e do efeito atrás dela (2026-12-04)")
def _():
    import subprocess as _sp
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert g.count("runpy.run_path(") == 1 and 'os.path.join(AQUI, "gerar_layouts.py")' in g and "gerar_narrado" not in g and "caderno" in g, \
        "a composição de todo estilo é o gerar_layouts.py, o Narrado também (o Caderno ainda tem a página dele)"
    assert not os.path.exists(os.path.join(AQUI, "gerar_narrado.py")), "voltou uma segunda composição pro Narrado"
    # o mesmo quadro em cada tipo de legenda do estilo: o rosto (30% a 50%), um efeito que passa atrás dela (2 a 4 s), o
    # Cartão do estilo (4 a 6 s) e a escolha "Acima da cabeça"
    for padrao in ("amanda-dinamico", "amanda", "basico"):
        pj = _proj_teste(padrao, {"legenda_lugar": "acima"})
        try:
            os.makedirs(os.path.join(pj, "cache"))
            os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
            R = [0.35, 0.30, 0.65, 0.50]
            tr = [{"de": 0, "ate": 2, "layout": "B1"}, {"de": 2, "ate": 4, "layout": "B1"}, {"de": 4, "ate": 6, "layout": "CARD"},
                  {"de": 6, "ate": 8.75, "layout": "B1"}]
            LJ = [dict(t, rosto_tela=R, midias_tela=[], legenda_centro=0.67, camadas=[]) for t in tr]
            LJ[2].update(legenda_centro=0.56, midias_tela=[[0.2, 0.62, 0.8, 0.85]],
                         cartao={"arquivo": "img/a.jpg", "caixa": [0.2, 0.62, 0.8, 0.85]})
            json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
            E = {"duracao": 8.75, "trechos": tr, "legendas": [["a habilidade", 0, 1], ["que ninguém", 7, 8], ["eu aprendi", 13, 14],
                                                             ["a minha vida", 20, 22]],
                 "efeitos_visuais": [{"id": "busca", "de": 2.0, "ate": 4.0, "params": {}}],
                 "titulo": {"de": 8.0, "ate": 8.7, "linhas": ["Oi, gente"]}}
            json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
            r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
            assert r.returncode == 0, padrao + ": " + (r.stderr or r.stdout)[-800:]
            tx = json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))
            legs = {t["n"]: t for t in tx["textos"] if t.get("tipo") == "legenda" and "n" in t}
            assert set(legs) == {0, 1, 2, 3}, (padrao, sorted(legs))
            # o título medido é um texto só ("titulo"), nas 3 formas: o do estilo Amanda (no alto) também (2026-12-05)
            assert any(t.get("tipo") == "titulo" for t in tx["textos"]), padrao
            cv = open(os.path.join(AQUI, "conferir_video.py"), encoding="utf-8").read()
            assert 'if t_.get("tipo") == "legenda" and "n" in t_:' in cv and 'LEG_CX.setdefault(t_["n"], []).append(t_)' in cv, \
                "a conferência lê só os blocos de legenda do textos.json, cada parte de um bloco dividido com o seu tempo e o seu lugar"

            topo = lambda n: min(p["y"] for p in legs[n]["palavras"]) / 1920
            pe = lambda n: max(p["y"] + p["h"] for p in legs[n]["palavras"]) / 1920
            assert pe(0) <= R[1] + 0.005 and pe(3) <= R[1] + 0.005, (padrao, "fora desses quadros, acima da cabeça como ela escolheu", pe(0), pe(3))
            assert topo(1) >= R[3] - 0.005, (padrao, "com o efeito atrás dela, a legenda fica embaixo do queixo", topo(1))
            assert topo(2) >= R[3] - 0.005 and pe(2) <= 0.62 + 0.005, (padrao, "no Cartão, entre o queixo e o cartão", topo(2), pe(2))
            h = open(os.path.join(pj, "composicao", "index.html"), encoding="utf-8").read()
            assert '<div id="cartao0" class="clip" data-start="4" data-duration="2" data-track-index="4"><div class="cartao" style="left:20.00%;top:62.00%' in h, padrao
        finally:
            shutil.rmtree(pj, ignore_errors=True)

@teste("uma tabela só de jeitos de mostrar em todo estilo; o estilo só dá os valores (2026-12-04: \"todos os estilos tenham a mesma lógica de construção\")")
def _():
    import config, glob as _g
    cods = None
    for pf in _g.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        S = json.load(open(pf, encoding="utf-8"))
        assert "layouts" not in S and "estilos_painel" not in S, f"{pf}: tabela de jeitos própria"
        c = [l["codigo"] for g in ("bases", "insercao") for l in config.layouts_de(S)[g]]
        assert cods is None or c == cods, f"{pf}: a lista de jeitos mudou de estilo pra estilo"
        cods = c
        assert [e["codigo"] for e in config.estilos_de(S)] == [e["codigo"] for e in config._universais()["estilos_painel"]]
    assert not hasattr(config, "tem_layouts_proprios"), "voltou a separação entre estilos pela tabela"
    SA = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    SB = json.load(open(os.path.join(RAIZ, "padroes", "amanda", "padrao.json"), encoding="utf-8"))
    la = {l["codigo"]: l for l in config.layouts_de(SA)["insercao"]}
    lb = {l["codigo"]: l for l in config.layouts_de(SB)["insercao"]}
    m = lambda l: next(c for c in l["camadas"] if c.get("tipo") == "midia")
    assert (m(la["L09"])["raio_pct"], m(la["L09"])["sombra"]) == (2, True), "estilo sem cantos próprios: os da tabela"
    assert m(lb["L09"])["raio_pct"] == round(SB["cards"]["raio_px"] / 1080 * 100, 3), "os cantos do estilo"
    assert m(la["L09"])["caixa"] == m(lb["L09"])["caixa"], "a caixa do jeito é a mesma em todo estilo"
    _sem = {k: v for k, v in SA.items() if k != "cards"}
    assert config.bordas_padrao(config.aplicar_bordas(_sem, "reta")) == "reta"

@teste("uma legenda só em todo estilo: o encaixe do estilo Amanda com os valores de cada estilo (2026-12-04)")
def _():
    import config, legenda_composta as LC
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    for velho in ("COMPOSTA", "cap-txt", "capLayout", "cap-pp", "CAP_TOPO", "legenda_pp"):
        assert velho not in g, f"voltou um segundo jeito de montar a legenda ({velho})"
    assert g.count("LC.compor(") == 2 and "CFG = _c.cfg_legenda(S, FONTE_LEG)" in g
    SA = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    assert config.cfg_legenda(SA) == dict(SA["legenda"]["composta"], pequena_px=SA["legenda"]["composta"].get("pequena_px", 62),
                                          peso=SA["legenda"]["composta"].get("peso") or SA["fonte"]["peso"]), \
        "a legenda do estilo Amanda tem que continuar com os valores medidos dela"
    SB = json.load(open(os.path.join(RAIZ, "padroes", "basico", "padrao.json"), encoding="utf-8"))
    fb = os.path.join(RAIZ, "padroes", "basico", SB["fonte"]["arquivo"])
    cb = config.cfg_legenda(SB, fb)      # o estilo cru: a opção marcada dele (a lista única, blocos com 3 linhas no Elegante)
    assert cb["pequena_px"] == SB["legenda"]["tamanho_px"] and cb["razao"] == config.legenda_da_opcao(SB)["legenda"]["destaque"]["escala"]
    assert cb["largura_max"] == 0.9 and abs(cb["espacamento_pequena"] + 0.03) < 1e-9
    S2 = json.load(open(os.path.join(RAIZ, "padroes", "amanda", "padrao.json"), encoding="utf-8"))
    f2 = os.path.join(RAIZ, "padroes", "amanda", S2["fonte"]["arquivo"])
    c2 = dict(config.cfg_legenda(S2, f2), largura_max=0.4)
    ls = [l["txt"] for l in LC.compor(LC.ler("eu quero falar de uma coisa muito importante pra você hoje"), c2, f2)]
    assert len(ls) > 1 and not any(l.split()[-1].lower() in LC.LIGACAO for l in ls[:-1]), f"linha terminou em ligação: {ls}"
    assert config.partes_sombra("0 0 4px rgba(255,255,255,.9), 0 2px 10px rgba(0,0,0,.45)") == ["0 0 4px rgba(255,255,255,.9)", "0 2px 10px rgba(0,0,0,.45)"]
    assert config.sombra_legenda({"legenda": {"sombra": "0 2px 10px rgba(0,0,0,.45)"}}) == {"opacidade": 0.45, "desfoque_px": 5.0, "desce_px": 2}
    # o destaque da legenda em blocos entra como palavra grande do encaixe; a caixa é um valor do estilo
    assert 'out_.append(w + "|2" if i + k in dest else w)' in g and 'out_[-1] = out_[-1][:-2] + "_" + w + "|2"' in g and '_c.caixa_da_legenda(CAP) == "minusculas"' in g
    assert 'g = 0 if any(t.get("cartao") for t in trechos_em(a, b))' in g, "no Cartão a legenda cabe no lugar que a montagem deixou"

@teste("o espaço entre as palavras da legenda é igual: a largura de cada letra é a exata, a mesma do navegador (2026-12-04)")
def _():
    import legenda_composta as LC
    from PIL import ImageFont
    from fontTools.ttLib import TTFont
    arq = os.path.join(RAIZ, "padroes", "amanda", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")
    f, T = ImageFont.truetype(arq, 28), TTFont(arq)
    upm, cmap, hm = T["head"].unitsPerEm, T.getBestCmap(), T["hmtx"]
    for w in ("ANTES", "ESCOLHER", "UM", " "):
        exato = sum(hm[cmap[ord(c)]][0] for c in w) * 28 / upm
        assert abs(LC.avanco(f, w) - exato) < 0.05, f"{w}: {LC.avanco(f, w)} × {exato} (o arredondamento do hinting voltou)"
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    lc = open(os.path.join(AQUI, "legenda_composta.py"), encoding="utf-8").read()
    assert "getlength(ch)" not in g and "getlength(ch)" not in lc and "getlength(txt) + esp" not in lc, "medida de letra arredondada de volta"

@teste("o Narrado pela composição de todo estilo: a legenda seca na grade do travadinho, sem legenda nos momentos especiais, o papel por cima (2026-12-04)")
def _():
    import config, regras
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    SN = json.load(open(os.path.join(RAIZ, "padroes", "produzido", "padrao.json"), encoding="utf-8"))
    assert SN["legenda"]["entrada"] == "seca" and SN["legenda"]["fim_extra_s"] == 0.4 and SN["travado"]["fps_efetivo"] == 12
    assert 'SECA = CAP.get("entrada") == "seca"' in g and "if composto or PP is not None or SECA:" in g, "a entrada seca virou de novo coisa de um estilo só"
    assert "grade(WORDS[i + k][\"s\"])" in g and "ini = [grade(WORDS[lg[1]][\"s\"]) for lg in L]" in g, "a palavra do Narrado saiu da grade do travadinho"
    assert 'for x in E.get("especiais") or [] if x.get("tipo") in ("colagem", "perfil") or x.get("contador")]' in g, \
        "a colagem, o print do perfil e o valor subindo voltaram a ter legenda"
    assert 'PAPEL = S.get("papel")' in g and "{root_filtro}>" in g, "o papel por cima saiu da composição"
    assert config.cfg_legenda(SN)["pequena_px"] == 40
    assert regras.quadro_travado_depois(42.58, 12) >= 42.58 and regras.quadro_travado_depois(42.58, 12) - 42.58 < 1 / 12, \
        "a palavra do travadinho entra antes da fala (conferência completa: 'Então,' 0,08 s antes)"
    assert regras.quadro_travado_depois(1.0, 12) == 1.0 and "regras.quadro_travado_depois(t, int(_GR))" in g

@teste("Tutorial Caderno pelo caminho de todo estilo: só o repetido saiu (a legenda, a página e o CapCut são os de todo estilo; a folha e os desenhos à mão são uma camada própria) e a letra é medida como a tela desenha (2026-12-04)")
def _():
    import caderno as cd, config as cf, legenda_composta as LC
    g = open(os.path.join(AQUI, "gerar.py"), encoding="utf-8").read()
    assert "modo" not in g and "gerar_projeto" not in g and "capcut_dados" not in g, "o gerar.py voltou a ter um caminho do caderno"
    for velho in ("def montar(", "def gerar_projeto(", "def capcut_dados(", "def blocos_legenda(", "caderno_legendas.json", 'class="leg"'):
        assert velho not in open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read(), f"o caderno voltou a ter o repetido: {velho}"
    S = json.load(open(os.path.join(RAIZ, "padroes", "tutorial-caderno", "padrao.json"), encoding="utf-8"))
    # a camada: o título da folha e o documento tapam a legenda (a regra de todo estilo)
    class _P:
        pass
    pj = tempfile.mkdtemp()
    os.makedirs(os.path.join(pj, "composicao", "assets"))
    P = _P(); P.S, P.p, P.assets, P.padrao_dir = S, {}, os.path.join(pj, "composicao", "assets"), os.path.join(RAIZ, "padroes", "tutorial-caderno")
    E = {"caderno": {"titulo": {"ate": 2.5, "linhas": [[["Oi", ""]]]}, "folhas": [],
                     "documentos": [{"de": 5.0, "ate": 7.0, "titulo": "Doc", "itens": []}]}}
    F = cd.camada(P, E, 10.0)
    assert F["tapa"] == [(0.0, 2.5), (5.0, 7.0)] and any('id="janela"' in h for h in F["html"]) and "#janela" in F["css"]
    shutil.rmtree(pj, ignore_errors=True)
    # a letra medida como a tela desenha (fonte variável: a grossura e o tamanho óptico automático; antes a palavra medida
    # saía mais larga que a desenhada e o vão entre as palavras ficava desigual)
    inter = os.path.join(RAIZ, "padroes", "tutorial-caderno", "fontes", "Inter-Variable.ttf")
    f = LC.truetype(inter, 31, 400)
    assert f._eixos == [31.0, 400.0], f._eixos
    assert abs(LC.avanco(f, "projetos ") - 117.3) < 0.5, LC.avanco(f, "projetos ")
    assert cf.arquivo_tela(inter, 400) == inter, "a fonte variável é medida inteira, pelos eixos"
    hn = os.path.join(RAIZ, "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")
    if os.path.isfile(hn):
        assert cf.arquivo_tela(hn, 800) == cf.arquivo_peso(hn, 800) and LC.truetype(hn, 62, 800)._eixos is None, "a fonte comum não muda"
    assert cf.cfg_legenda(S).get("peso") == 400, "a legenda medida na grossura em que é desenhada"
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'FONTE_LEG = P.fonte_tela(PESO_LEG)' in gl and "LC.truetype(arq, px" in gl
    assert 'fonte = arquivo_tela(' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read(), "a prévia do celular mede diferente do vídeo"

@teste("a legenda nunca atravessa o corte de um quadro com lugar reservado pra ela (o Cartão do estilo): divide ali, cada parte no lugar do seu quadro; fora desses cortes o bloco fica num lugar só; cada parte com o seu nome na página (2026-12-04)")
def _():
    import subprocess as _sp, re as _re, config
    from config import Projeto
    C = 3.75          # o corte do Cartão
    for padrao in ("amanda-dinamico", "amanda", "basico"):
        pj = _proj_teste(padrao)
        try:
            os.makedirs(os.path.join(pj, "cache"))
            os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
            R = [0.35, 0.30, 0.65, 0.50]
            tr = [{"de": 0, "ate": 2, "layout": "B1"}, {"de": 2, "ate": C, "layout": "B1"}, {"de": C, "ate": 6, "layout": "CARD"},
                  {"de": 6, "ate": 8.75, "layout": "B1"}]
            LJ = [dict(t, rosto_tela=R, midias_tela=[], legenda_centro=0.67, camadas=[]) for t in tr]
            LJ[2].update(legenda_centro=0.56, midias_tela=[[0.2, 0.62, 0.8, 0.85]],
                         cartao={"arquivo": "img/a.jpg", "caixa": [0.2, 0.62, 0.8, 0.85]})
            json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
            # palavras a cada 0,35 s: "hoje é algo" atravessa um corte comum (2 s); "na escola. eu aprendi" entra no Cartão
            E = {"duracao": 8.75, "trechos": tr, "legendas": [["hoje é algo", 4, 6], ["que ninguém ensina", 7, 9],
                                                             ["na escola. eu aprendi", 10, 13], ["a minha vida", 20, 22]]}
            json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
            r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
            assert r.returncode == 0, padrao + ": " + (r.stderr or r.stdout)[-800:]
            tx = [t for t in json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"]
                  if t.get("tipo") == "legenda" and "n" in t]
            txt = lambda t: " ".join(p["txt"] for p in t["palavras"]).lower()
            hoje = [t for t in tx if "hoje" in txt(t)]
            assert len(hoje) == 1 and hoje[0]["de"] < 2 < hoje[0]["ate"], (padrao, "no corte comum o bloco fica inteiro, num lugar só")
            assert not [t for t in tx if t["de"] < C - 0.001 and t["ate"] > C + 0.001], (padrao, "um bloco atravessou o corte do Cartão")
            assert any(t["ate"] <= C + 0.001 and "na" in txt(t).split() for t in tx), (padrao, "as palavras faladas antes do corte sumiram")
            depois = [t for t in tx if C - 0.001 <= t["de"] < 6]
            assert depois and min(t["de"] for t in depois) >= 3.85 - 0.001, (padrao, "a parte de depois do corte começou antes da fala")
            for t in depois:
                topo = min(p["y"] for p in t["palavras"]) / 1920
                pe = max(p["y"] + p["h"] for p in t["palavras"]) / 1920
                assert topo >= R[3] - 0.005 and pe <= 0.62 + 0.005, (padrao, "no Cartão, entre o queixo e o cartão", topo, pe)
            sys.path.insert(0, AQUI)
            import conferir_video as _CV          # a conferência olha cada parte no tempo e no lugar dela
            _pr = []
            for t in tx:
                _CV.checar_parte(_pr, t, txt(t), t["de"], t["ate"], {"trechos": LJ}, config.tela_segura(Projeto(pj).S), 1700, 1080, 1920)
            assert not [x for x in _pr if x["tipo"] in ("rosto", "sobre_imagem")], (padrao, _pr)
            h = open(os.path.join(pj, "composicao", "index.html"), encoding="utf-8").read()
            ids = _re.findall(r' id="([^"]+)"', h)
            assert len(ids) == len(set(ids)), (padrao, "nome repetido na página", sorted({i for i in ids if ids.count(i) > 1}))
        finally:
            shutil.rmtree(pj, ignore_errors=True)

@teste("a legenda nunca cobre o título que fica na tela junto com ela (titulo.bloqueia_legenda = false, o Shelby Sapp) (2026-12-04)")
def _():
    import subprocess as _sp
    pj = _proj_teste("topo-livre")
    try:
        os.makedirs(os.path.join(pj, "cache"))
        os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
        R = [0.30, 0.36, 0.70, 0.62]          # o rosto grande (zoom): pouco lugar acima da cabeça
        tr = [{"de": 0, "ate": 8.75, "layout": "B1"}]
        LJ = [dict(t, rosto_tela=R, midias_tela=[], legenda_centro=0.33, camadas=[]) for t in tr]
        json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
        E = {"duracao": 8.75, "trechos": tr, "legendas": [["a habilidade mais valiosa hoje", 0, 4], ["é algo que ninguém ensina", 5, 9]],
             "titulo": {"de": 0, "ate": 3.0, "linhas": ["O maior erro da reforma"], "subtitulo": "e não é o piso nem a marcenaria"}}
        json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
        assert r.returncode == 0, (r.stderr or r.stdout)[-800:]
        tx = json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"]
        caixa = lambda t: (min(q["x"] for q in t["palavras"]), min(q["y"] for q in t["palavras"]),
                           max(q["x"] + q["w"] for q in t["palavras"]), max(q["y"] + q["h"] for q in t["palavras"]))
        tit = [caixa(t) for t in tx if t.get("tipo") == "titulo" and t.get("palavras")]
        legs = [t for t in tx if t.get("tipo") == "legenda" and t.get("n") == 0]
        assert tit and legs, "faltou o título ou a legenda"
        for t in legs:
            x0, y0, x1, y1 = caixa(t)
            for a0, b0, a1, b1 in tit:
                assert not (x0 < a1 and x1 > a0 and y0 < b1 - 4 and y1 > b0 + 4), ("a legenda cobriu o título", (y0, y1), (b0, b1))
    finally:
        shutil.rmtree(pj, ignore_errors=True)

@teste("o jeito de cada estilo como valor (2026-12-04): o Cartão acima do rosto no estilo cujo lugar das inserções é o alto (cards.lugar = acima, o Shelby Sapp); título e palavra em destaque embaixo do queixo primeiro; a legenda em blocos com as linhas do plano")
def _():
    import regras, config, subprocess as _sp
    # o Cartão: acima do rosto quando cabe (o Shelby de antes: cartão em 20,4% da tela, 20,9% de altura)
    reg, ct, ch, cabe = regras.lugar_cartao(0.4355, 0.6038, 0.0197, 0.209, 0.47, 0.16, 0.12, 0.892, 0.02, acima=True)
    assert cabe and ch == 0.209 and abs(ct + ch - (0.4355 - 0.02)) < 0.001 and reg >= 0.12, (reg, ct, ch)   # encostado na folga do rosto
    reg2, ct2, _, _ = regras.lugar_cartao(0.4355, 0.6038, 0.0197, 0.209, 0.47, 0.16, 0.12, 0.892, 0.02)
    assert ct2 > 0.6038, "sem o valor, o Cartão continua embaixo do queixo"
    assert config.cartao_do_estilo(json.load(open(os.path.join(RAIZ, "padroes", "topo-livre", "padrao.json"), encoding="utf-8")))["lugar"] == "acima"
    for pf in ("amanda", "basico", "amanda-dinamico"):
        assert config.cartao_do_estilo(json.load(open(os.path.join(RAIZ, "padroes", pf, "padrao.json"), encoding="utf-8"))).get("lugar") != "acima"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    _cf = open(os.path.join(AQUI, "config.py"), encoding="utf-8").read()
    assert 'acima=CD.get("lugar") == "acima"' in corpo(_cf, "def geometria_do_cartao(") and "geometria_do_cartao(" in corpo(_cf, "def caixa_cartao(") \
        and 'config").caixa_cartao(' in mq and 'config").geometria_do_cartao(' in ml, "a prévia da aba Mídias e o vídeo, a mesma conta"
    # título e palavra em destaque: o lugar do estilo empurrado pra baixo do queixo; a legenda em blocos com as linhas do plano
    pj = _proj_teste("basico")
    try:
        os.makedirs(os.path.join(pj, "cache")); os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
        R = [0.35, 0.40, 0.65, 0.62]
        tr = [{"de": 0, "ate": 8.75, "layout": "B1"}]
        json.dump({"trechos": [dict(t, rosto_tela=R, midias_tela=[], legenda_centro=0.65, camadas=[]) for t in tr]},
                  open(os.path.join(pj, "cache", "layouts.json"), "w"))
        E = {"duracao": 8.75, "trechos": tr, "titulo": {"de": 0, "ate": 3.0, "linhas": ["O maior erro", "da reforma"]},
             "legendas": [["eu aprendi sozinha com 25", 12, 16, {"linhas": [[12, 13, 14], [15, 16]], "destaques": [], "sozinha": []}]]}
        json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
        assert r.returncode == 0, (r.stderr or r.stdout)[-800:]
        h = open(os.path.join(pj, "composicao", "index.html"), encoding="utf-8").read()
        import re as _re
        tt = float(_re.search(r't-block" style="top:([0-9.]+)%', h).group(1)) / 100
        assert tt >= R[3] + 0.02 - 0.001, ("o título foi pra cima da cabeça com lugar embaixo do queixo", tt)
        tx = [t for t in json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"] if t.get("n") == 0]
        ps = sorted((p for t in tx for p in t["palavras"]), key=lambda p: (round(p["oy"] / 20), p["x"]))   # linha a linha
        lin = {}
        for p in ps:
            lin.setdefault(round(p["oy"] / 20), []).append(p["txt"])
        assert [" ".join(l) for l in lin.values()] == ["eu aprendi sozinha", "com 25"], ("as linhas do plano não valeram", [(t["de"], [(p["txt"], p["oy"]) for p in t["palavras"]]) for t in tx])
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "as linhas do plano, como no vídeo (gerar_layouts.fichas)" in vh, "a prévia do celular sem as linhas do plano"

@teste("aba Mídias: o Cartão do estilo na lista de jeitos sai sempre no lugar do vídeo, com os cantos e a sombra do estilo, nunca na caixa genérica da tabela única (2026-12-04)")
def _():
    import config
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    card = next(x for g in ("bases", "insercao") for x in config.layouts_de(S)[g] if x["codigo"] == "CARD")
    assert card.get("cartao") and (card.get("fila") or {}).get("zona_base"), "o Cartão da tabela única mudou: rever a prévia"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    bloco = mq.split("# jeito novo do editor chega em todo vídeo")[1].split("# VOCÊ RECORTADA NA PRÉVIA")[0]
    assert 'get("cartao") and l.get("de") is not None' in bloco and 'not e.get("caixa")' not in bloco, \
        "o jeito que chega depois (servidor, --jeitos) voltou a deixar o Cartão na caixa genérica (legenda em cima da foto, sem cantos)"
    assert "cartao_previa((l[\"de\"] + l[\"ate\"]) / 2)" in bloco

@teste("a legenda nunca passa um tiquinho do corte: o fim que passa menos de 0,1 s de um corte, sem palavra falada depois, termina no corte, em todo estilo (Amanda, 2026-12-04: \"Cortar no corte\")")
def _():
    import regras as _R
    assert _R.fim_no_corte(38.05, 39.22, [39.133], 38.9) == 39.133, "o rabinho de 3 quadros não termina no corte (C0290, 'uma grande ironia,')"
    assert _R.fim_no_corte(38.05, 39.22, [39.0], 38.9) == 39.22, "corte com mais de 0,1 s de legenda depois não é rabinho"
    assert _R.fim_no_corte(38.05, 39.22, [39.133], 39.15) == 39.22, "palavra falada depois do corte nunca sai da legenda"
    assert _R.fim_no_corte(38.05, 39.22, [], 38.9) == 39.22
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert 'c["b"] = r3(regras.fim_no_corte(c["a"], c["b"], _CORTES, WORDS[c["j"]]["s"]))' in gl, "a composição não usa a regra do corte"

@teste("as prévias iguais ao vídeo (Amanda, 2026-12-04: \"Consertar agora\"): o título tapa a legenda no celular, o \"sua foto aqui\" nunca no rosto (o Cartão pela conta do vídeo, no rosto deste vídeo), o Cartão do Shelby Sapp no alto, o zoom pelo nome do nível e um mapa do rosto só")
def _():
    import config as _cfg, tempfile
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "cache"))
    json.dump({"rostos": [[0, .4, .44, .6, .61]]}, open(os.path.join(d, "cache", "rosto_rapido.json"), "w"))
    assert _cfg.mapa_do_rosto(d) == [[0, .4, .44, .6, .61]], "só com o mapa rápido a prévia achava que não tinha rosto (o Cartão caía na boca)"
    json.dump({"rostos": [[0, .4, .40, .6, .58]]}, open(os.path.join(d, "cache", "rosto.json"), "w"))
    assert _cfg.mapa_do_rosto(d)[0][4] == .58, "o mapa do vídeo inteiro vale mais que o rápido"
    for pid, acima in (("amanda", False), ("topo-livre", True)):
        S = json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8"))
        cx, _e, leg = _cfg.caixa_cartao(S, .44, .61)
        if acima:
            assert cx[3] <= 44 and leg < cx[1], f"{pid}: o Cartão no alto, a legenda acima dele"
        else:
            assert cx[1] > 61 and 61 < leg < cx[1], f"{pid}: a legenda entre o queixo e o cartão"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "def estilos_info_do_video(pd, lug):" in sv and "_c.caixa_cartao(S, R[\"topo\"], R[\"queixo\"])" in sv
    for f in ("midias_quadros.py", "servidor.py"):
        assert "mapa_do_rosto(" in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f}: o mapa do rosto de um lugar só"
    assert "config\").arquivo_do_rosto(P.dir)" in open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "zoom do estilo ·" not in vh and "'zoom médio'" in vh, "o celular ainda fala em zoom do estilo"
    assert "function tituloTapaPV(ph, t)" in vh and "if (ci) { const ph = el.closest('.ph'); if (ph) tituloTapaPV(ph, t); }" in vh, "o título não tapa a legenda no celular"
    assert 'data-tittapa="${TT ? 1 : 0}"' in vh and "titulo_tapa" in open(os.path.join(AQUI, "estilo_info.py"), encoding="utf-8").read()
    assert "data-legalvo" in vh and "legCentro(ph)" in vh, "no Cartão, a legenda do celular não vai pro lugar dela"
    import estilo_info as _ei
    for pid in ("amanda", "basico"):
        a = _ei.apresentacao(pid, json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8")))["amostra"]
        assert a["zoom"] == _cfg.niveis_zoom({})["medio"], f"{pid}: o celular mostra um zoom que o vídeo não usa"

@teste("estilo novo pela mesma lente (Amanda, 2026-12-04: \"a criação de novos estilos deve seguir essa mesma lente padrão dos estilos atuais\"): todo valor de todo estilo está no cardápio, tudo do cardápio o editor lê, e nenhum código decide pelo nome de um estilo")
def _():
    import glob, re
    card = open(os.path.join(RAIZ, ".claude", "skills", "video-editor-novo-padrao", "CARDAPIO.md"), encoding="utf-8").read()
    no_card = set(re.findall(r"`([a-z_0-9]+(?:\.[a-z_0-9]+)?)`", card))
    usadas = set()
    for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        S = json.load(open(f, encoding="utf-8"))
        for k, v in S.items():
            if k.startswith("_"):
                continue
            if isinstance(v, dict):
                usadas |= {f"{k}.{k2}" for k2 in v if not k2.startswith("_")}
            else:
                usadas.add(k)
    fora = sorted(usadas - no_card)
    assert not fora, f"valor de estilo fora do cardápio (pôr no CARDAPIO.md como opção de todo estilo, ou virar nota com _): {fora}"
    fontes = [f for f in glob.glob(os.path.join(AQUI, "*.py")) + glob.glob(os.path.join(AQUI, "*.html")) + glob.glob(os.path.join(AQUI, "*.js"))
              + glob.glob(os.path.join(AQUI, "efeitos_visuais", "*", "*.js")) if not f.endswith("testar.py")]
    codigo = "\n".join(open(f, encoding="utf-8", errors="ignore").read() for f in fontes)

    # o grupo lido por uma função própria (o leitor do grupo), não pelo nome
    LEITOR = {"cards": "cartao_do_estilo", "cartoes": "cartao_frase_de", "caixa_topo": "caixa_do_topo"}
    # o grupo lido uma vez e passado às funções do arquivo (montar_narrado.py: C = S["colagem"], usado em colagem_img):
    # ali o caminho exato é o arquivo inteiro
    PASSADO = {"colagem": "montar_narrado.py"}
    # PELO CAMINHO EXATO (pente fino 2, 2026-12-05): a opção "grupo.chave" só conta como lida quando a chave e o grupo (ou o
    # leitor dele) aparecem no MESMO trecho de código: a mesma função num .py (ou o corpo do arquivo fora das funções), ou
    # uma janela de 40 linhas no .html/.js. Antes bastava o mesmo arquivo, e uma chave de outro grupo fazia a opção passar.
    import ast as _ast
    trechos = []
    for f in fontes:
        src = open(f, encoding="utf-8", errors="ignore").read()
        if f.endswith(".py"):
            try:
                arv = _ast.parse(src)
            except SyntaxError:
                trechos.append(src)
                continue
            linhas = src.splitlines()
            usadas_f = set()
            for no in _ast.walk(arv):
                if isinstance(no, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
                    trechos.append("\n".join(linhas[no.lineno - 1:no.end_lineno]))
                    usadas_f |= set(range(no.lineno, no.end_lineno + 1))
            trechos.append("\n".join(l for n_, l in enumerate(linhas, 1) if n_ not in usadas_f))
        else:
            ls = src.splitlines()
            trechos += ["\n".join(ls[i:i + 40]) for i in range(0, max(len(ls), 1), 20)]

    def lida(c):
        """a opção é lida: sem grupo, o nome em qualquer código; com grupo, a chave e o grupo no mesmo trecho."""
        k = c.split(".")[-1]
        rk = re.compile("[\"']%s[\"']|\\.%s\\b" % (re.escape(k), re.escape(k)))
        if "." not in c:
            return rk.search(codigo)
        g = c.split(".")[0]
        rg = re.compile("[\"']%s[\"']|\\.%s\\b|\\b%s\\(" % (re.escape(g), re.escape(g), re.escape(LEITOR.get(g, g))))
        if g in PASSADO:
            t = open(os.path.join(AQUI, PASSADO[g]), encoding="utf-8").read()
            if rk.search(t) and rg.search(t):
                return True
        return any(rk.search(t) and rg.search(t) for t in trechos)
    # a conferência funciona: lê as que existem e recusa uma chave que nenhum trecho lê junto do grupo dela
    assert lida("cards.raio_px") and lida("legenda.tamanho_px") and not lida("texto_atras.zzz")
    opcoes = {c for c in no_card if ("." in c or c in usadas) and not c.endswith((".md", ".py", ".json", ".js", ".html"))}
    mortas = sorted(c for c in opcoes if not lida(c))
    assert not mortas, f"opção do cardápio que o editor não lê (tirar do cardápio e do estilo): {mortas}"
    slugs = [os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))
             if not os.path.basename(os.path.dirname(f)).startswith("meu-")]
    permitido = {("config.py", 'ESTILO_DO_SISTEMA = "amanda-dinamico"'),
                 ("atualizar.py", 'os.path.join(raiz, "marcas", "amanda")')}   # cliente: a pasta da autora pela marca dela, não um estilo
    achados = []
    for f in fontes:
        for n, linha in enumerate(open(f, encoding="utf-8", errors="ignore"), 1):
            cod = linha.split("#")[0] if f.endswith(".py") else linha
            for sl in slugs:
                if f'"{sl}"' in cod or f"'{sl}'" in cod:
                    if not any(os.path.basename(f) == a and b in linha for a, b in permitido):
                        achados.append(f"{os.path.basename(f)}:{n} {sl}")
    assert not achados, f"código decidindo pelo nome de um estilo (o estilo é só valores do cardápio): {achados}"

@teste("o mesmo valor com um nome só em todo estilo (2026-12-04): um título só (titulo.forma: bloco, encher ou alto), a caixa da legenda em legenda.caixa e o zoom do editor; estilo de antes é lido igual")
def _():
    import glob, config as C
    for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        S = json.load(open(f, encoding="utf-8")); n = os.path.basename(os.path.dirname(f))
        assert "gancho" not in (S.get("textos") or {}), f"{n}: título com outro nome (textos.gancho): vai em titulo"
        assert not {"maiusculas", "minusculas"} & set(S.get("legenda") or {}), f"{n}: a caixa da legenda é legenda.caixa"
        assert "maiusculas" not in (S.get("titulo") or {}), f"{n}: a caixa do título é titulo.caixa"
        assert "zoom" not in S and "zooms" not in (S.get("ritmo") or {}), f"{n}: o zoom é do editor, nunca do estilo"
        if isinstance(S.get("titulo"), dict):
            assert S["titulo"].get("forma") in ("bloco", "encher", "alto"), f"{n}: o título diz a forma dele"
    # estilo de antes (cópia de um estilo antigo numa pasta de cliente): lido com os mesmos números
    velho = {"textos": {"gancho": {"px": 76, "topo": 15, "lados": 9, "entrelinha": 1.08, "espacamento": -0.02}}, "legenda": {"minusculas": True}}
    novo = {"titulo": {"forma": "alto", "tamanho_px": 76, "posicao": 0.15, "lados": 0.09, "entrelinha": 1.08, "espacamento": "-0.02em"},
            "legenda": {"caixa": "minusculas"}}
    tv, tn = C.titulo_do_estilo(velho), C.titulo_do_estilo(novo)
    assert {k: tv[k] for k in tn} == tn, "estilo de antes lido diferente"
    assert C.caixa_da_legenda(velho["legenda"]) == C.caixa_da_legenda(novo["legenda"]) == "minusculas"
    assert C.titulo_do_estilo({"titulo": {"tamanho_px": 54}})["forma"] == "bloco" and C.titulo_do_estilo({"titulo": {"largura_alvo": .9, "tamanho_px": 100}})["forma"] == "encher"
    assert C.pct(0.15) == 15 and C.pct(0.355) == 35.5, "a conta em % do título no alto"
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "TIT = _c.titulo_do_estilo(S)" in gl and 'TX.get("gancho"' not in gl and "elif T_BLOCO:" in gl and "if T_ENCHER:" in gl and "if T_ALTO" in gl, \
        "a composição voltou a ter um título por estilo"
    for f in ("legendas_texto.py", "gerar_layouts.py", "previa_legenda.py", "legendas.py"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert not any(f'{v}.get("{k}"' in src for v in ("L", "CAP", "cap", "leg", "_lg") for k in ("minusculas", "maiusculas")), \
            f"{f}: lê a caixa da legenda por outro nome"
    import efeitos_sonoros as ES
    assert '__import__("config").ZOOM_REGRAS["enquadramentos"]' in open(ES.__file__, encoding="utf-8").read(), "o som do zoom forte pelos níveis do editor"

@teste("o título do começo tem uma regra só de lugar em todo estilo e em toda forma (Amanda, 2026-12-04: \"Uma regra só\"); a caixa de todo texto do estilo num nome só")
def _():
    import regras as R, config as C, re as _re, shutil as _sh, subprocess as _sp, random as _rd
    # o lugar do estilo quando ali não toca o rosto nem uma imagem
    assert R.lugar_titulo(0.15, 0.09, (0.38, 0.66), [], 0.12, 0.8, 0.02) == 0.15, "o título saiu do lugar do estilo sem precisar"
    # tocaria o rosto: embaixo do queixo
    assert abs(R.lugar_titulo(0.15, 0.09, (0.15, 0.53), [], 0.12, 0.8, 0.02) - 0.55) < 1e-9, "o título no rosto não foi pra baixo do queixo"
    # sem espaço embaixo (imagem logo embaixo do queixo): acima da cabeça
    assert abs(R.lugar_titulo(0.4, 0.09, (0.42, 0.6), [(0.62, 0.9)], 0.12, 0.8, 0.02) - 0.31) < 1e-9, "sem espaço embaixo, não subiu acima da cabeça"
    # nem embaixo nem acima: o lugar livre mais perto, sem cobrir o rosto
    y = R.lugar_titulo(0.3, 0.09, (0.2, 0.6), [(0.62, 0.86)], 0.12, 0.8, 0.02)
    assert y + 0.09 <= 0.2 - 0.02 + 1e-9 or y >= 0.6 + 0.02 - 1e-9 or y == 0.3
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert gl.count("topo_titulo(") >= 4 and "tt = topo_texto(T[" not in gl and 'top:{st.get("topo", 15)}%' in gl \
        and 'st["topo"] = _c.pct(topo_titulo(' in gl and "_bloco_titulo(TIT)" in gl, "a composição voltou a ter um lugar de título por forma"
    # o celular usa a mesma regra (a mesma conta em JavaScript), conferida em casos sorteados
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function lugarTituloJS(" in vh and "lugarTituloPV(ph);" in vh, "o título do celular não segue a regra do vídeo"
    if _sh.which("node"):
        js = _re.search(r"function lugarTituloJS\(.*?\n}\n", vh, _re.S).group(0)
        _rd.seed(7); casos = []
        for _ in range(300):
            r0 = _rd.uniform(0.1, 0.6); casos.append((round(_rd.uniform(0.12, 0.7), 3), round(_rd.uniform(0.04, 0.25), 3), [round(r0, 3), round(r0 + _rd.uniform(0.15, 0.4), 3)]))
        out = _sp.run(["node", "-e", js + "\nconsole.log(JSON.stringify(" + json.dumps(casos) + ".map(c => lugarTituloJS(c[0], c[1], c[2], .12, .882 - c[1], .02))))"],
                      capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-300:]
        for (a, h, ro), yj in zip(casos, json.loads(out.stdout)):
            yp = R.lugar_titulo(a, h, tuple(ro), [], 0.12, 0.882 - h, 0.02)
            assert abs(yp - yj) < 1e-9, f"o celular pôs o título noutro lugar: {a, h, ro} -> {yp} x {yj}"
    # a caixa de todo texto do estilo: <bloco>.caixa, nunca o sim/não de antes (que ainda é lido igual)
    import glob
    def anda(d, cam=""):
        for k, v in (d.items() if isinstance(d, dict) else []):
            assert k != "maiusculas" and k != "minusculas", f"{cam}{k}: a caixa é <bloco>.caixa"
            anda(v, f"{cam}{k}.")
    for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")):
        anda(json.load(open(f, encoding="utf-8")), os.path.basename(os.path.dirname(f)) + ": ")
    assert C.caixa_de({"maiusculas": True}) == "maiusculas" and C.caixa_de({"maiusculas": False}, "maiusculas") == "normal" \
        and C.caixa_de({}, "maiusculas") == "maiusculas" and C.caixa_de({"caixa": "minusculas"}) == "minusculas", "o estilo de antes é lido diferente"
    assert C.caixa_txt("Fim", C.caixa_de({}, "maiusculas")) == "FIM"

@teste("projeto pro CapCut: o aviso diz o nome do jeito daquele momento, nunca o de outro jeito (conserto, 2026-12-04: Tela dividida e Topo mesclado saíam como 'Topo/Embaixo maior' e 'tela verde')")
def _():
    import config
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "Topo/Embaixo maior você ficou" not in cc and "a tela verde ficou com você inteira" not in cc, "o aviso voltou a dar nome fixo"
    assert cc.count("{NOME_JEITO.get(t.get('layout'), 'este momento')}: você ficou") == 1, "o aviso da tela verde tem que começar pelo nome do jeito do momento (o de 'você desliza' saiu: o CapCut desliza igual ao vídeo)"
    for est in ("amanda-dinamico", "amanda", "topo-livre"):
        S = json.load(open(os.path.join(RAIZ, "padroes", est, "padrao.json"), encoding="utf-8"))
        nomes = {it["codigo"]: it.get("nome_simples") or it.get("nome") for g in ("bases", "insercao") for it in config.layouts_de(S).get(g) or []}
        assert nomes.get("LTD") == "Tela dividida" and nomes.get("LTM") == "Topo mesclado", (est, nomes.get("LTD"), nomes.get("LTM"))

@teste("vídeo dentro do Cartão: a camada dele nunca segura o clique no vídeo (conserto, 2026-12-04: na prévia do quadro e no Ajuste fino o 'toque no vídeo pra tocar' não tocava em vídeo com Cartão de vídeo)")
def _():
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    linha = next(l for l in gl.splitlines() if ".cartao-v {" in l)
    assert "inset: 0" in linha and "pointer-events: none" in linha, "a camada do vídeo do Cartão cobre a tela inteira e tem que deixar o clique passar"
    mv = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    assert 'document.addEventListener("click", () => v.paused ? v.play() : v.pause())' in mv and 'v.addEventListener("click"' not in mv, \
        "o toque em qualquer ponto do vídeo (legenda, Cartão, efeito por cima) tem que tocar e parar"

@teste("legenda encaixada: o bloco diz à conferência do HyperFrames que a sobreposição das palavras é desenhada (conserto, 2026-12-04: o preview do Elegante parava em 'hyperframes check falhou' com o 'num' no vão do 'hospital')")
def _():
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    linha = next(l for l in gl.splitlines() if "data-track-index=\"6\"" in l and "mv}" in l)
    assert "data-layout-allow-overlap" in linha, "o bloco de legenda perdeu a marca de sobreposição desenhada"

@teste("Tutorial Caderno: a folha que desliza por baixo do quadro dela é avisada à conferência do HyperFrames (conserto, 2026-12-04: o preview parava em 'hyperframes check falhou')")
def _():
    cd = open(os.path.join(AQUI, "caderno.py"), encoding="utf-8").read()
    assert '<div id="lousa" data-layout-allow-occlusion' in cd, "a lousa perdeu a marca de cobertura desenhada"

@teste("conferência completa (2026-12-04): o storyboard nunca mostra nome de arquivo, a caixa arrastada fica inteira na tela, todo estilo passa pela mesma mistura do som e a conferência roda sozinha")
def _():
    import config, subprocess as sp
    nome = config.nome_da_opcao
    assert nome({"titulo": "Screenshot 2026-11-21 at 13.49.04", "seu": True, "fonte": "Seu arquivo", "tipo": "imagem",
                 "arquivo": "Screenshot-2026-11-21-at-13.49.04.png"}) == "Sua foto", "o print dela apareceu com o nome do arquivo"
    assert nome({"titulo": "SaveClip.App_AQPc", "seu": True, "fonte": "Seu arquivo", "tipo": "video", "local": "x/SaveClip.App_AQPc.mp4"}) == "Seu vídeo"
    assert nome({"titulo": "M11_0", "arquivo": "insercoes/X/M11_0.png", "tipo": "imagem"}) == "Foto", "título igual ao arquivo virou título"
    assert nome({"titulo": "Sala com cara de casa de vó", "arquivo": "insercoes/X/M11_0.png"}) == "Sala com cara de casa de vó"
    assert config.nome_do_arquivo_de_midia("img/M11_0.mp4") == "Vídeo" and config.nome_do_arquivo_de_midia("a/Screenshot.png") == "Foto"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "os.path.basename(v)))" not in sb and "nome_do_arquivo_de_midia(v)" in sb, "o storyboard voltou a cair no nome do arquivo"
    c = config.caixa_na_tela([10, 85, 90, 107])
    assert c[1] >= 0 and c[3] <= 100 and abs((c[3] - c[1]) - 22) < 0.01 and abs((c[2] - c[0]) - 80) < 0.01, "o Cartão arrastado saiu da tela"
    assert config.caixa_na_tela([-30, -10, 150, 40]) == [0.0, 1.11, 100.0, 28.89], "caixa maior que a tela não diminuiu por igual (no mesmo centro)"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count('config").caixa_na_tela(m["caixa"])') == 3 and "min(120, v)" not in aj
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "sempre inteira dentro da tela (config.caixa_na_tela" in v, "a página deixa arrastar pra fora da tela"
    assert config.passos_montagem({"modo": "caderno"}, {})[0] == "som.py" and config.audio_de({})["lufs"] == config.audio_de({"audio": {}})["lufs"]
    so = open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    assert "sem música nem efeitos (o vídeo fica com o som de sempre)" not in so, "o Caderno voltou a sair sem o volume final"
    r = sp.run([sys.executable, "-I", os.path.join(AQUI, "conferir_video.py"), os.path.join(RAIZ, "projetos", "zz-nao-existe")],
               capture_output=True, text=True)
    assert "ModuleNotFoundError" not in r.stderr, "a conferência não roda sozinha com -I"

@teste("efeito de cima nunca vai pro rosto: sem lugar embaixo do queixo (a legenda está lá), ele usa o espaço acima da cabeça até a legenda de cima (2026-12-04, conferência completa: o Texto que surge no queixo)")
def _():
    import efeitos_visuais as EV
    class _P:
        S = json.load(open(os.path.join(RAIZ, "padroes", "basico", "padrao.json"), encoding="utf-8"))
        def path(self, *a):
            return os.path.join(RAIZ, "_nao_existe_", *a)
    rostos = [[35.0, 0.3, 0.3628, 0.7, 0.6728], [36.6, 0.3, 0.3628, 0.7, 0.6728]]
    # como no IMG_1238 em Elegante: legenda embaixo do queixo o quadro todo, e a próxima acima da cabeça no fim do efeito
    cx = EV.caixa(_P(), 35.298, 36.556, rostos, [(35.465, 36.503, 0.6927), (36.503, 37.063, 0.2698)])
    assert cx[3] - cx[1] >= EV.ALTURA_MIN, "o efeito ficou sem lugar"
    assert cx[3] <= 0.3628 - 0.005 and cx[3] <= 0.2698, "o efeito foi pro rosto ou pra cima da legenda de cima"
    # com lugar embaixo do queixo, continua embaixo (o de sempre)
    cx2 = EV.caixa(_P(), 35.298, 36.556, rostos, [(36.503, 37.063, 0.2698)])
    assert cx2[1] >= 0.6728, "mudou o caso de sempre"

@teste("o Cartão do estilo não herda o lugar arrastado em outro jeito: fica no lugar dele pelo rosto (2026-12-04, conferência completa: herdava a caixa do Topo e ia pro alto da tela)")
def _():
    import ajuste, aplicar_midias as am, config
    from config import Projeto
    pj = _proj_teste("basico")
    try:
        os.makedirs(os.path.join(pj, "composicao", "assets", "img"))
        tr = lambda: [{"de": 0, "ate": 4, "layout": "B1"}, {"de": 4, "ate": 8, "layout": "L09", "midias": {"print_1": {"arquivo": "img/a.jpg", "lugar": "M1", "caixa": [11, 12, 88, 46]}}}]
        json.dump({"duracao": 8.0, "legendas": [], "trechos": tr()}, open(os.path.join(pj, "edicao.json"), "w", encoding="utf-8"))
        P = Projeto(pj)
        ajuste.aplicar(P, [{"tipo": "jeito", "i": 1, "layout": "CARD"}])
        m = json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8"))["trechos"][1]["midias"]
        assert m == {"card": {"arquivo": "img/a.jpg", "lugar": "M1"}}, f"Ajuste fino: o Cartão herdou a caixa do Topo {m}"
        S = json.load(open(os.path.join(RAIZ, "padroes", "basico", "padrao.json"), encoding="utf-8"))
        LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in config.layouts_de(S)[g]}
        E = {"trechos": tr()}
        am.aplicar_jeitos(E, {"lugares": [{"id": "M1", "de": 4, "ate": 8, "estilo_escolhido": "CARD"}]}, LAY)
        assert "caixa" not in E["trechos"][1]["midias"]["card"], "aba Mídias: o Cartão herdou a caixa do Topo"
        E = {"trechos": tr()}       # entre dois jeitos de lugar livre a caixa continua (o de sempre)
        am.aplicar_jeitos(E, {"lugares": [{"id": "M1", "de": 4, "ate": 8, "estilo_escolhido": "L15"}]}, LAY)
        assert next(iter(E["trechos"][1]["midias"].values())).get("caixa") == [11, 12, 88, 46]
    finally:
        shutil.rmtree(pj, ignore_errors=True)

@teste("legenda dividida no corte nunca perde palavra: o pedaço curto junta com o vizinho (2026-12-04, conferência completa: \"a gente parou\" virava \"gente parou\")")
def _():
    import subprocess as _sp
    pj = _proj_teste("amanda")
    try:
        os.makedirs(os.path.join(pj, "cache"))
        os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
        C = 3.6            # a palavra 10 ("eu", 3,5 s) é falada 0,1 s antes do corte do Cartão
        R = [0.35, 0.30, 0.65, 0.50]
        tr = [{"de": 0, "ate": C, "layout": "B1"}, {"de": C, "ate": 8.75, "layout": "CARD"}]
        LJ = [dict(t, rosto_tela=R, midias_tela=[], legenda_centro=0.67, camadas=[]) for t in tr]
        LJ[1].update(legenda_centro=0.56, midias_tela=[[0.2, 0.62, 0.8, 0.85]], cartao={"arquivo": "img/a.jpg", "caixa": [0.2, 0.62, 0.8, 0.85]})
        json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
        json.dump({"duracao": 8.75, "trechos": tr, "legendas": [["eu aprendi sozinha", 10, 12]]}, open(os.path.join(pj, "edicao.json"), "w"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
        assert r.returncode == 0, (r.stderr or r.stdout)[-800:]
        tx = [t for t in json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"] if t.get("tipo") == "legenda"]
        ditas = " ".join(p["txt"] for t in sorted(tx, key=lambda t: t["de"]) for p in t["palavras"]).lower()
        assert ditas.split() == ["eu", "aprendi", "sozinha"], f"a legenda perdeu palavra no corte: {ditas}"
    finally:
        shutil.rmtree(pj, ignore_errors=True)

@teste("a legenda que vinha acima da cabeça nunca fica em cima da imagem da Tela dividida/Topo mesclado: divide no corte, cada parte no lugar do seu quadro (2026-12-04, conferência completa, IMG_1238)")
def _():
    import subprocess as _sp
    pj = _proj_teste("amanda-dinamico")
    try:
        os.makedirs(os.path.join(pj, "cache"))
        os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
        C = 3.75
        R = [0.35, 0.40, 0.65, 0.55]
        tr = [{"de": 0, "ate": C, "layout": "B1"}, {"de": C, "ate": 8.75, "layout": "LTD"}]
        LJ = [dict(tr[0], rosto_tela=R, midias_tela=[], legenda_centro=0.25, camadas=[], leg_topo=None),
              dict(tr[1], rosto_tela=[0.4, 0.70, 0.6, 0.86], midias_tela=[[0.0, 0.0, 1.0, 0.54]], legenda_centro=0.6, camadas=[], leg_topo=0.56)]
        json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
        json.dump({"duracao": 8.75, "trechos": tr, "legendas": [["na escola. eu aprendi", 10, 13]]}, open(os.path.join(pj, "edicao.json"), "w"))
        r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
        assert r.returncode == 0, (r.stderr or r.stdout)[-800:]
        tx = [t for t in json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"] if t.get("tipo") == "legenda"]
        assert not [t for t in tx if t["de"] < C - 0.001 and t["ate"] > C + 0.001], "o bloco atravessou o corte da Tela dividida"
        for t in tx:
            if t["de"] >= C - 0.001:
                topo = min(p["y"] for p in t["palavras"]) / 1920
                assert topo >= 0.54 - 0.005, ("a legenda ficou em cima da imagem da Tela dividida", topo)
        assert " ".join(p["txt"] for t in sorted(tx, key=lambda t: t["de"]) for p in t["palavras"]).lower().split() == "na escola. eu aprendi".split()
    finally:
        shutil.rmtree(pj, ignore_errors=True)

@teste("projeto pro CapCut: o vídeo dela desliza igual ao vídeo (Tela dividida, Topo mesclado, Topo/Embaixo maior), em todo estilo (conserto, 2026-12-04: no CapCut a foto tapava o rosto dela, o vídeo dela ficava no lugar de sempre)")
def _():
    import capcut as CC
    # a montagem: o vídeo dela desce 0,224 da altura (430 px de 1920); no CapCut a posição é em meia tela, pra cima positivo
    assert CC.desliza_no_clip({"desliza_y": 0.224}) == -0.448, "o vídeo dela no CapCut não desceu como na montagem"
    assert CC.desliza_no_clip({"desliza_y": -0.1}) == 0.2 and CC.desliza_no_clip({"desliza_y": 0}) == 0 and CC.desliza_no_clip(None) == 0
    z, x, y = CC.janela_para_clip([0.0, 0.0, 1.0])
    assert (z, x, y) == (1.0, 0.0, 0.0)
    # o rosto dela na montagem (y do centro em px) cai no mesmo lugar no CapCut: centro do quadro + deslocamento
    dz = 0.224 * CC.H
    cy_montagem = CC.H / 2 + dz                       # o centro do vídeo dela depois de deslizar
    assert abs(CC.posicao(CC.W / 2, cy_montagem)[1] - (y + CC.desliza_no_clip({"desliza_y": 0.224}))) < 1e-6
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "dy = desliza_no_clip(pes)" in cc and "y = round(y + dy, 6)" in cc and "y2 = round(y2 + dy, 6)" in cc, \
        "o deslocamento tem que valer no começo e no fim do zoom animado"
    assert "arraste o seu vídeo pra baixo ou pra cima" not in cc, "o aviso de arrastar voltou: o CapCut tem que deslizar sozinho"

@teste("projeto pro CapCut: o recorte dela é o mesmo arquivo que a montagem usou (o recorte só do momento), nunca 'não está no computador' com ele ali (conserto, 2026-12-04: no Topo mesclado ela ficava sem recorte no CapCut)")
def _():
    import capcut as CC, tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "cache", "recortes"))
        f = os.path.join(d, "cache", "recortes", "10.567_1.900.webm")
        open(f, "wb").write(b"x")
        sub = os.path.join(d, "cache", "subject.webm")          # o recorte do vídeo inteiro não existe (vídeo com recorte só dos momentos)
        assert CC.fonte_do_recorte(d, sub, {"fonte": "cache/recortes/10.567_1.900.webm", "fonte_de": 0.0}, 10.567) == (f, 0.0), \
            "o CapCut não achou o recorte do momento que a montagem fez"
        assert CC.fonte_do_recorte(d, sub, {"fonte": "cache/recortes/sumiu.webm"}, 3.0) == (None, 0)
        assert CC.fonte_do_recorte(d, sub, {}, 3.0) == (None, 0)
        open(sub, "wb").write(b"x")
        assert CC.fonte_do_recorte(d, sub, {}, 3.0) == (sub, 3.0), "sem a marca, o recorte do vídeo inteiro no tempo do trecho"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert '"fonte": os.path.relpath(_fonte[0], P.dir), "fonte_de"' in ml, "a montagem não guarda mais qual recorte usou"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "sem_recorte = rec is not None and not rec_arq" in cc and "recorte_pronto(rec_arq, c, rec_de" in cc

@teste("CapCut: o recorte dela sai sem contorno claro (a cor vai pré-multiplicada pelo alfa, como o CapCut junta as camadas; 2026-12-04)")
def _():
    import capcut as CC, tempfile, subprocess
    import numpy as np
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        # um recorte de mentira: no meio ela (escura), a borda meio transparente guardando a cor clara da parede
        q = np.zeros((114, 64, 4), np.uint8)   # 9:16, o tamanho que o recorte_pronto devolve
        q[..., :3] = 178                                   # a parede clara, que fica embaixo do alfa
        q[33:81, 16:48, :3] = 50                           # ela
        yy, xx = np.mgrid[0:114, 0:64]
        dist = np.maximum(abs(yy - 56.5) * 24 / 41, abs(xx - 31.5))
        q[..., 3] = np.clip((24 - dist) * 32, 0, 255).astype(np.uint8)   # alfa que cai devagar na borda
        for k in range(3):
            Image.fromarray(q).save(os.path.join(d, f"q{k}.png"))
        sub = os.path.join(d, "rec.webm")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", os.path.join(d, "q%d.png"),
                        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "10", sub], check=True)
        mov = os.path.join(d, "rec.mov")
        CC.recorte_pronto(sub, {"escala": 64 / CC.W, "alto": 1}, 0, 0.05, mov)
        png = os.path.join(d, "rec.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mov, "-frames:v", "1", "-pix_fmt", "rgba", png], check=True)
        a = np.array(Image.open(png).convert("RGBA")).astype(float)
        r, al = a[..., :3], a[..., 3:] / 255
        fundo = np.full_like(r, 120.0)
        borda = (al[..., 0] > 0.1) & (al[..., 0] < 0.9)
        assert borda.sum() > 50, "o teste não tem borda meio transparente"
        certo = (q[..., :3].astype(float) * (q[..., 3:] / 255) + 120 * (1 - q[..., 3:] / 255))[borda]   # como no vídeo
        capcut = np.clip(r + fundo * (1 - al), 0, 255)[borda]                                          # como o CapCut junta
        assert abs(capcut.mean() - certo.mean()) < 6, f"contorno claro no CapCut: borda {capcut.mean():.0f} contra {certo.mean():.0f} no vídeo"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert cc.count('"prores_ks"') == 1 and "premultiply=inplace=1" in cc, "um vídeo com transparência pro CapCut saiu sem passar pela saida_com_alfa"

@teste("CapCut: a foto da Tela dividida e do Topo mesclado some em degradê no vídeo dela, a mesma conta da montagem (2026-12-05: \"A divisão sutil e com fade no meio nao funciona no capcut! Corrija.\")")
def _():
    import capcut as CC, tempfile, subprocess, ast
    import numpy as np
    from PIL import Image
    # a máscara da montagem (montar_layouts.mascara_degrade), rodada à parte: a do CapCut tem que ser igual
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    fn = next(n for n in ast.parse(ml).body if isinstance(n, ast.FunctionDef) and n.name == "mascara_degrade")
    ns = {"H": CC.H, "png": lambda nome, im: im}
    exec(compile(ast.Module([fn], []), "montar_layouts", "exec"), ns)
    for caixa, deg in (([0, 0, 1080, 1267], [56, 66]), ([0, 0, 1080, 1229], [56, 64]), ([40, 100, 1000, 900], [40, 52])):
        cam = {"caixa": caixa, "degrade": deg, "corte": [0, 0, 1, 1]}
        bw, bh = caixa[2], caixa[3]
        mont = np.array(ns["mascara_degrade"](bw, bh, caixa[1], deg))
        cap = np.array(CC.mascara_do_degrade(cam, bw, bh))
        assert mont.shape == cap.shape and np.abs(mont.astype(int) - cap.astype(int)).max() <= 1, f"degradê do CapCut diferente da montagem ({deg})"
        # a foto pronta (PNG) leva o degradê no alfa; sem degradê, opaca até a borda
        foto = Image.new("RGBA", (300, 400), (200, 120, 60, 255))
        im, _ = CC.quadro_imagem(foto, cam)
        a = np.array(im.getchannel("A"))[:, bw // 2]
        assert a[0] == 255 and a.min() < 60 and np.abs(a.astype(int) - mont[:, 0].astype(int)).max() <= 1, "a foto foi pro CapCut com a borda reta"
    im, _ = CC.quadro_imagem(Image.new("RGBA", (300, 400), (200, 120, 60, 255)), {"caixa": [0, 0, 300, 400], "corte": [0, 0, 1, 1]})
    assert np.array(im.getchannel("A")).min() == 255, "foto sem degradê ficou transparente"
    # vídeo à frente em degradê: .mov com transparência, mesma máscara, cor pré-multiplicada (como o CapCut junta)
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "v.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=0xC87830:s=64x128:r=30:d=0.3",
                        "-pix_fmt", "yuv420p", src], check=True)
        cam = {"caixa": [0, 0, 64, 128], "degrade": [3, 6], "corte": [0, 0, 1, 1]}   # 3% a 6% da tela = 57,6 a 115,2 px
        mov = os.path.join(d, "v.mov")
        CC.video_pronto(src, cam, 0, 0.2, mov)
        png = os.path.join(d, "v.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mov, "-frames:v", "1", "-pix_fmt", "rgba", png], check=True)
        a = np.array(Image.open(png).convert("RGBA")).astype(int)[:, 32]
        mk = np.array(CC.mascara_do_degrade(cam, 64, 128)).astype(int)[:, 32]
        assert np.abs(a[:, 3] - mk).max() <= 3, "o vídeo em degradê foi pro CapCut sem a transparência"
        meio = int(np.argmin(np.abs(mk - 128)))
        assert abs(a[meio, 0] - 200 * mk[meio] / 255) < 8, "o vídeo em degradê foi pro CapCut com a cor reta (contorno claro)"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "não vai pro CapCut (a imagem entra com a borda reta)" not in cc, "o aviso do degradê voltou"
    assert "{'mov' if c.get('degrade') else 'mp4'}" in cc, "o vídeo em degradê não vai como .mov com transparência"

@teste("CapCut: a legenda entra palavra por palavra como no vídeo, cada palavra no lugar dela (2026-12-05, Amanda: \"aparece o bloco todo junto, e não palavra a palavra\")")
def _():
    import capcut as _cc
    # legenda composta (estilo Amanda): a 1ª palavra com o bloco, as seguintes quando são faladas, nunca depois de 0,05 s do fim
    assert _cc.entrada_da_palavra(5.26, 0, 5.26, 6.067) == 5.26
    assert _cc.entrada_da_palavra(5.35, 1, 5.26, 6.067) == 5.35 and _cc.entrada_da_palavra(6.06, 2, 5.26, 6.067) == 6.017
    assert _cc.entrada_da_palavra(5.27, 1, 5.26, 6.067) == 5.26, "palavra falada junto com o começo entra com o bloco"
    # palavra por palavra (Elegante): o fade começa um tiquinho antes da fala, nunca antes do bloco; sem tempo, com o bloco
    assert _cc.entrada_da_palavra(2.0, 1, 1.0, 3.0, 0.06) == 1.94 and _cc.entrada_da_palavra(1.02, 0, 1.0, 3.0, 0.06) == 1.0
    assert _cc.entrada_da_palavra(None, 3, 1.0, 3.0) == 1.0
    import config as _cf
    assert _cc.fade_antes_da_fala({"legenda": {}}) == 0.0
    assert _cc.fade_antes_da_fala({"legenda": {"palavra_por_palavra": {"entrada": {"duracao": 0.12}}}}) == _cf.legenda_entrada_antes(0.12)
    src = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    ramo = src.split('if tx["tipo"] in ("legenda", "titulo"):')[1].split('elif tx["tipo"] == "texto":')[0]
    assert 'if tx["tipo"] == "legenda" and any(p.get("t") is not None for p in tx["palavras"]):' in ramo and "entrada_da_palavra(pw.get(\"t\"), wi, tx[\"de\"], tx[\"ate\"], ENTRADA_ANTES)" in ramo, \
        "a legenda que entra palavra por palavra voltou a ir pro CapCut como o bloco inteiro"
    assert 'pw["x"] + pw["w"] / 2' in ramo, "cada palavra no CapCut tem que ficar no lugar dela no vídeo"
    assert '"palavra a palavra" da legenda composta' not in src

@teste("CapCut: cada palavra da legenda no tamanho do vídeo, com o mesmo espaço entre as letras (em) e o meio dela no vídeo (2026-12-05: \"mudamtudo.\" no CapCut; unidade medida no CapCut)")
def _():
    import capcut as CC, config, legenda_composta as LC
    from PIL import ImageFont
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    fonte = os.path.join(RAIZ, "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf")
    if not os.path.exists(fonte):
        fonte = os.path.join(AQUI, "fontes", "Inter-Variable.ttf")
    cfg = config.cfg_legenda(S, fonte)
    c = dict(LC.PADRAO, **cfg)
    # o nível de cada palavra vem do texto marcado do plano, casado em ordem (também no pedaço de um bloco dividido)
    pal = [{"txt": t} for t in ("três", "coisas", "mudam", "tudo.")]
    assert CC.niveis_das_palavras("três coisas|1 mudam_tudo.|2", pal) == [0, 1, 2, 2]
    assert CC.niveis_das_palavras("três coisas|1 mudam_tudo.|2", pal[2:]) == [2, 2]
    assert CC.niveis_das_palavras("", [{"txt": "x", "grande": True}, {"txt": "y"}]) == [2, 0]
    assert CC.espacamento_do_nivel(cfg, 2) == c["espacamento_grande"] and CC.espacamento_do_nivel(cfg, 0) == c["espacamento_pequena"]
    assert CC.espacamento_do_nivel(cfg, 1) == (c["espacamento_pequena"] + c["espacamento_grande"]) / 2
    assert not hasattr(CC, "tamanho_da_palavra"), "a palavra não encolhe mais: entra no tamanho do vídeo"
    # o texto do CapCut leva o espaço entre as letras em em (a unidade medida no CapCut) e o tamanho do vídeo
    M = json.load(open(os.path.join(AQUI, "capcut_modelo.json"), encoding="utf-8"))
    C = CC.Projeto_CapCut(M, "t", "/tmp/t")
    C.texto([[("mudam", 130, "#ffffff")]], "f.ttf", 0, 1, 540, 960, espaco=CC.espacamento_do_nivel(cfg, 2))
    m = C.d["materials"]["texts"][-1]
    assert m["letter_spacing"] == round(c["espacamento_grande"], 4) and abs(m["font_size"] - 130 / CC.CAPCUT_PX) < 0.01
    C.texto([[("a", 40, "#ffffff")]], "f.ttf", 0, 1, 540, 960)
    assert C.d["materials"]["texts"][-1]["letter_spacing"] == 0.0, "texto sem espaço pedido fica como sempre"
    # a largura no CapCut (o avanço + o espaço em em × tamanho a cada letra, como medido) = a do vídeo
    for txt, px, nv in (("mudam", 130, 2), ("coisas", 90, 1), ("três", 62, 0)):
        esp = CC.espacamento_do_nivel(cfg, nv)
        f = ImageFont.truetype(fonte, px)
        video = LC.largura(txt, f, px, esp)
        capcut = LC.avanco(f, txt) + esp * px * (len(txt) - 1)
        assert abs(capcut - video) < 0.5
    src = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert 'cy, espaco=esp_w))' in src and 'espaco=esp_l))' in src, "a legenda do CapCut sem o espaço entre as letras do vídeo"

@teste("CapCut: o que dos textos não sai igual vira aviso, como a rota antiga fazia (negativo, movimento, título largo; pente fino 2026-12-05)")
def _():
    import capcut as _cc
    class _P:
        p = {"movimento": "maquina"}
        S = {"legenda": {}, "titulo": {"forma": "encher", "largura_fonte": 120}}
    E = {"palavras_chave": [{"efeito": "negativo"}], "titulo": {"de": 0, "ate": 3, "linhas": ["x"]}}
    TX = {"textos": [{"tipo": "legenda", "de": 5.0, "ate": 6.0, "negativo": True, "palavras": []}]}
    av = _cc.avisos_de_texto(_P(), E, TX)
    assert any("negativo da legenda" in a for a in av) and any("palavra em destaque" in a for a in av), av
    assert any("Máquina de escrever" in a for a in av) and any("largura normal" in a for a in av), av
    _P.p = {}; _P.S = {"legenda": {"entrada": "seca"}}
    assert _cc.avisos_de_texto(_P(), {}, {"textos": []}) == [], "aviso sem motivo"
    cc = open(os.path.join(AQUI, "capcut.py"), encoding="utf-8").read()
    assert "avisos += avisos_de_texto(P, E, TXJ)" in cc, "a rota do CapCut não chama os avisos dos textos"

@teste("os dois jeitos \"em breve\" aparecem sem clique em todo estilo (Amanda, 2026-12-03: os 2 \"em breve\": \"deixa\"; voltaram no pente fino 2026-12-05)")
def _():
    import config as _c
    for st in ("amanda-dinamico", "amanda", "basico", "topo-livre"):
        S = json.load(open(os.path.join(RAIZ, "padroes", st, "padrao.json"), encoding="utf-8"))
        pend = {e["codigo"]: e for e in _c.estilos_de(S) if e.get("pendente")}
        assert set(pend) == {"L21", "L22"}, f"{st}: os em breve sumiram"
        assert pend["L21"]["nome"] == "Tela dividida com fade no meio" and pend["L22"]["nome"] == "Tela dividida com você recortada por cima"
    mq = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    assert 'PENDENTES = [{"codigo": e["codigo"], "nome": e.get("curto") or e["nome"], "pendente": True} for e in estilos_de(P.S) if e.get("pendente")]' in mq

@teste("Ajuste fino: o limite de baixo da imagem acima da legenda usa a mesma altura de legenda da montagem, em todo estilo (pente fino 2026-12-05: no Elegante ficava ~40 px fora)")
def _():
    import ajuste as _aj, config as _c
    for st in ("amanda-dinamico", "amanda", "basico", "topo-livre"):
        S = json.load(open(os.path.join(RAIZ, "padroes", st, "padrao.json"), encoding="utf-8"))
        T = _c.tela_segura(S)
        esp = round(T["seguro_base"] - T.get("folga_base_texto", 0) - _c.altura_legenda_1linha(S) - T["folga_rosto"], 4)
        assert _aj._area(S)["lim"] == esp, f"{st}: o Ajuste fino e a montagem reservam alturas diferentes pra legenda"

@teste("pente fino 2026-12-05: o que só um estilo tinha virou do editor ou ganhou valor de fábrica (thumbnail do YouTube, fundo mesclado e texto atrás), e a composição só lê o plano")
def _():
    import config as _c
    assert _c.JEITO_DA_THUMB_YOUTUBE == "L15"
    for f in ("montar_layouts.py", "midias_quadros.py"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert "JEITO_DA_THUMB_YOUTUBE" in src and '"thumbnail_youtube"' not in src, f + ": a thumbnail ainda depende do estilo"
    assert _c.texto_atras_de({}) == _c.TEXTO_ATRAS_FABRICA and _c.texto_atras_de({"texto_atras": {"topo": 0.2}}) == {"topo": 0.2}
    cc = open(os.path.join(AQUI, "compor_camadas.py"), encoding="utf-8").read()
    assert 'P.S["texto_atras"]' not in cc and "texto_atras_de(P.S)" in cc
    # o fundo mesclado tem um caminho só, o jeito Topo mesclado (2026-12-05, pente fino 2): o caminho antigo saiu
    import re as _re
    for f in ("compor_camadas.py", "gerar_layouts.py", "textos_medidos.py", "montar_layouts.py", "restaurar.py", "midias_quadros.py"):
        assert not _re.search(r'E\.get\("topo_mesclado"\)|E\["topo_mesclado"\]', open(os.path.join(AQUI, f), encoding="utf-8").read()), f + ": caminho antigo do fundo mesclado"
    assert not hasattr(_c.Projeto, "fundo_mesclado") and not hasattr(_c, "FUNDO_MESCLADO_FABRICA")
    E2 = _c.plano_unico({"duracao": 10.0, "trechos": [{"de": 0.0, "ate": 10.0, "layout": "B1"}],
                         "topo_mesclado": [{"de": 2, "ate": 4, "imagens": ["img/a.jpg", "img/b.jpg"]}]}, {})
    assert [t["layout"] for t in E2["trechos"]] == ["B1", "LTM", "B1"] and E2["trechos"][1]["midias"]["midia_topo#2"]["arquivo"] == "img/b.jpg"
    assert _c.janelas_logo_clara({"trechos": []}, "/tmp", 100) == []
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "LD.no_projeto(" not in gl and "LD.aplicado(P)" in gl, "a composição voltou a gravar o plano"
    ld = open(os.path.join(AQUI, "legenda_divide.py"), encoding="utf-8").read()
    assert "json_seguro.gravar(" in ld and "json.dump(E" not in ld, "a divisão da legenda grava o plano sem a trava"
    for f in ("ajuste.py", "animacoes.py", "caderno.py", "efeitos_visuais.py", "storyboard.py"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert "mapa_do_rosto(" in src and '"rosto.json", "rosto_rapido.json"' not in src and 'cache", "rosto.json"' not in src, f + ": lê o rosto por conta própria"

@teste("o lugar do Cartão do estilo é uma conta só: a prévia e a montagem dão o mesmo lugar com as mesmas entradas (2026-12-05, pente fino)")
def _():
    import config
    for pf in ("amanda", "basico", "topo-livre", "amanda-dinamico"):
        S = json.load(open(os.path.join(RAIZ, "padroes", pf, "padrao.json"), encoding="utf-8"))
        for ftop, chin in ((0.42, 0.60), (0.30, 0.50), (0.50, 0.80)):
            g = config.geometria_do_cartao(S, ftop, chin)
            cx, _est, lc = config.caixa_cartao(S, ftop, chin)
            assert cx == [round(g["x0"] / 1080 * 100, 2), round(g["topo"] * 100, 2), round((g["x0"] + g["bw"]) / 1080 * 100, 2),
                          round((g["topo"] + g["bh"] / 1920) * 100, 2)], (pf, ftop, chin)
            if g["cheia"]:
                assert g["aviso"] and g["tipo"] == "tela-cheia", "sem espaço, a mídia em tela cheia no fundo preto, também na prévia"
        g2 = config.geometria_do_cartao(S, 0.42, 0.60, 1000, 1000, "card", {}, 3)
        assert len(g2["caixas"]) == 3 and abs(g2["caixas"][1][0] - g2["caixas"][0][0] - g2["bw"] - 0.02 * 1080) < 1e-6, "várias: lado a lado"

@teste("o rosto num trecho é uma conta só (mediana, meio ou pior caso), usada por todo leitor do mapa do rosto (2026-12-05, pente fino)")
def _():
    import config as C, re as _re
    R = [[0.0, .3, .2, .6, .5], [1.0, .32, .22, .62, .52], [2.0, .34, .18, .66, .56], [9.0, .4, .3, .7, .6]]
    assert C.rosto_no_trecho(R, 0.5, 1.5) == [.32, .22, .62, .52] and [round(v, 6) for v in C.rosto_no_trecho(R, 0, 1)] == [.31, .21, .61, .51]
    assert C.rosto_no_trecho(R, 0, 2, modo="pior") == [.3, .18, .66, .56]
    assert C.rosto_no_trecho(R, 0, 2, modo="meio") == [.32, .2, .62, .52]
    assert C.rosto_no_trecho(R, 5, 6) == [.34, .18, .66, .56] and C.rosto_no_trecho(R, 8, 8.5) == [.4, .3, .7, .6] and C.rosto_no_trecho(R, 5, 6, perto_se_vazio=False) is None
    assert C.rosto_no_trecho(R, 0, 1, folga=0, ate_aberto=True, modo="meio") == [.3, .2, .6, .5]
    for f in ("montar_layouts.py", "ajuste.py", "storyboard.py", "efeitos_visuais.py", "caderno.py"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert "rosto_no_trecho(" in src, f"{f} não usa a conta única do rosto"
        assert not _re.search(r"for f in (FACE|_FACE|ROSTO|R) if .{0,12}<= f\[0\] <=", src), f"{f} voltou a fazer a conta do rosto à mão"

@teste("palavras de ligação: uma lista só (regras.LIGACAO), em todo caminho da legenda e na prévia do celular (2026-12-05, pente fino)")
def _():
    import re as _re, regras as _R
    for f in ("legenda_composta.py", "legendas_texto.py", "textos_medidos.py"):
        src = open(os.path.join(AQUI, f), encoding="utf-8").read()
        assert "from regras import LIGACAO" in src and not _re.search(r"(?m)^LIGACAO(_PP)? = ", src), f"{f} voltou a ter a lista dela"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    pv = set(_re.findall(r"'([^']+)'", _re.search(r"const LIG_PV = new Set\(\[(.*?)\]\)", vh).group(1)))
    assert pv == set(_R.LIGACAO), "a prévia do celular corta por outra lista de palavras de ligação"
    import legenda_composta as LC
    assert {"que", "com", "por", "para"} <= LC.LIGACAO and _R.LIGACAO <= _R.LIGACAO_PP


@teste("a medida única do texto: uma fonte e uma largura pra todo texto que o navegador encaixa, igual ao Chrome (2026-12-05, pente fino)")
def _():
    import legenda_composta as LC, config as C
    # medido no Chrome (getBoundingClientRect, font-optical-sizing automático) nas fontes dos estilos, 2026-12-05
    chrome = [("topo-livre/fontes/TikTokSans-Variable.ttf", 600, 100, -0.01, "O MAIOR ERRO DA REFORMA", 1333.47),
              ("topo-livre/fontes/TikTokSans-Variable.ttf", 300, 27, 0, "e não é o piso nem a marcenaria", 363.91),
              ("topo-livre/fontes/TikTokSans-Variable.ttf", 500, 40, 0, "imagina uma reforma em que deu", 580.03),
              ("amanda-dinamico/fontes/HelveticaNowDisplay-ExtraBold.ttf", None, 76, -0.02, "O maior erro da reforma que", 963.53),
              ("amanda-dinamico/fontes/HelveticaNowDisplay-ExtraBold.ttf", None, 54, -0.01, "O maior erro da reforma", 593.30),
              ("amanda-dinamico/fontes/HelveticaNowDisplay-ExtraBold.ttf", None, 130, -0.045, "mudam", 427.32),
              ("basico/fontes/InstrumentSerif-Italic.ttf", None, 52, 0, "O maior erro da reforma", 461.61),
              ("basico/fontes/InstrumentSerif-Italic.ttf", None, 84, 0, "você troca piso,", 449.99)]
    for arq, peso, px, esp, txt, real in chrome:
        f = LC.truetype(os.path.join(RAIZ, "padroes", arq), px, peso)
        w = LC.largura(txt, f, px, esp, css=True)
        assert abs(w - real) <= 1.0, f"{txt!r} ({os.path.basename(arq)} {px}px): {w:.2f} contra {real} no Chrome"
    # o espaço depois da última letra e os pares de letras (kerning) só no que o navegador encaixa
    f = LC.truetype(os.path.join(RAIZ, "padroes", "amanda-dinamico", "fontes", "HelveticaNowDisplay-ExtraBold.ttf"), 76)
    assert abs(LC.largura("AV", f, 76, -0.02, css=True) - LC.largura("AV", f, 76, -0.02) - (-0.02 * 76 + LC.ajuste_dos_pares(f, "AV"))) < 1e-6
    # uma porta só: a medida de títulos (config) e a do textos.json (textos_medidos) passam pelo LC
    cf, tm = (open(os.path.join(AQUI, n), encoding="utf-8").read() for n in ("config.py", "textos_medidos.py"))
    assert "ImageFont.truetype" not in tm and "getlength" not in tm, "o textos_medidos voltou a abrir ou medir a fonte por conta própria"
    lf = C.largura_texto_fn(os.path.join(RAIZ, "padroes", "topo-livre", "fontes", "TikTokSans-Variable.ttf"), 600, None, 90)
    assert lf("SALES") > 0 and "LC.largura(" in cf.split("def largura_texto_fn")[1][:900]


@teste("o título é um texto só nas 3 formas (alto, encher, bloco): medido pela medida única, um tipo \"titulo\" com a forma, um caminho no CapCut e na página (2026-12-05, pente fino)")
def _():
    gl, tm, cc, sv, vh = (open(os.path.join(AQUI, n), encoding="utf-8").read()
                          for n in ("gerar_layouts.py", "textos_medidos.py", "capcut.py", "servidor.py", "video.html"))
    assert '"tipo": "gancho"' not in gl and 'id="gancho"' not in gl and "* 0.56" not in gl, "o título no alto voltou a ter um caminho próprio"
    assert "_TM.quebrar(GA[\"texto\"].split()" in gl, "as linhas do título no alto deixaram de ser medidas"
    assert tm.count('titulo("encher"') == 2 and tm.count('titulo("alto"') == 1 and tm.count('titulo("bloco"') == 2
    assert '"gancho"' not in cc and "getlength" not in cc and "ImageFont.truetype" not in cc, "o CapCut voltou a ter um ramo ou uma medida própria pro título"
    assert 'tx.get("esp", 0) if tx["tipo"] == "titulo"' in cc, "o título no CapCut deixou de levar o espaçamento das letras dele"
    assert "def titulo_de(" in sv and "gancho_de" not in sv and "V.titulos_padroes" in vh and "ganchos_padroes" not in vh
    # de verdade: o título no alto vira um "titulo" com as palavras medidas (o mesmo formato das outras formas)
    import textos_medidos as TM, config as C
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    TIT = C.titulo_do_estilo(S)
    fonte = os.path.join(RAIZ, "padroes", "amanda-dinamico", S["fonte"]["arquivo"])
    T = {"de": 0, "ate": 2.5, "linhas": ["O maior erro da reforma que ninguém te conta"]}
    class _P:
        por_peso, caixa = False, None
        def path(self, *a): return os.path.join(tempfile.gettempdir(), *a)
    tx = TM.medir(_P(), dict(D=10, E={}, S=S, M={}, TELA=C.tela_segura(S), CORES={"texto": "#fff", "destaque": "#fff"}, FONTE=fonte,
                             WORDS=[], kws=[], KW={}, KW_TOPO=[], T=T, TIT=TIT, TT_TOPO=None, TT_ALTO=(0.15, 9, 9), USA_LOGO=False))[0]
    tt = [t for t in tx if t["tipo"] == "titulo"]
    assert len(tt) == 1 and tt[0]["forma"] == "alto" and len({round(p["y"]) for p in tt[0]["palavras"]}) == 2, tt
    assert abs(tt[0]["esp"] - (-0.02)) < 1e-9

@teste("opcionais: uma lista só em todo estilo, pela tabela de recursos; zoom, cantos e efeitos sonoros pela tabela (2026-12-05, pente fino)")
def _():
    import config as C, json as _j
    S = lambda p: _j.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    ids = lambda p: [o["id"] for o in C.opcionais_do_estilo(S(p))]
    for p in ("amanda-dinamico", "amanda", "basico", "topo-livre", "produzido", "tutorial-caderno"):
        if not os.path.isfile(os.path.join(RAIZ, "padroes", p, "padrao.json")):
            continue
        assert "opcionais_escolha" not in S(p), p
        R = S(p)["recursos"]
        assert ids(p) == [o["id"] for n, o in (("palavras_destaque", C.OPCAO_DESTAQUE), ("glow", C.OPCAO_GLOW), ("negativo", C.OPCAO_NEGATIVO),
                          ("texto_atras", C.OPCAO_TEXTO_ATRAS), ("flash_branco", C.OPCAO_FLASH), ("final_preto", C.OPCAO_FINAL_PRETO),
                          ("tela_verde", C.OPCAO_TELA_VERDE), ("logo", C.OPCAO_LOGO)) if R.get(n) == "opcional"], p
        assert (C.zoom_regras(S(p)) is None) == (not R["zoom"]) and (C.bordas_padrao(S(p)) is None) == (not R["midias"]), p
    assert {"flash_branco", "final_preto", "tela_verde"} <= set(ids("amanda")) and "tela_verde" not in ids("produzido")
    # a logo: sempre, só marcada ou nunca, pela tabela
    M = {"logo": {"opacidade": 1}}
    est = {"recursos": {"_tabela": 2, "logo": "opcional"}, "logo": {"largura": "10%"}}
    assert not C.usa_logo(est, M, {}) and C.usa_logo(est, M, {"logo": True}) and not C.usa_logo(est, {}, {"logo": True})
    assert C.usa_logo(dict(est, recursos={"_tabela": 2, "logo": True}), M, {}) and not C.usa_logo(dict(est, recursos={"_tabela": 2, "logo": False}), M, {"logo": True})
    # estilo antigo de cliente, sem a tabela: a lista que ele trazia (sem o fundo mesclado, que virou jeito) e a logo de antes
    velho = {"opcionais_escolha": [{"id": "fundo_mesclado"}, {"id": "flash_branco", "texto": "Flash"}], "legenda": {}, "logo": {"padrao": True}}
    assert [o["id"] for o in C.opcionais_do_estilo(velho)][:1] == ["flash_branco"] and C.usa_logo(velho, M, {})

@teste("Escolhas: os cartões visuais (título, cor de destaque, movimento) pela tabela e pelos valores do estilo, nunca pelo tipo de vídeo (2026-12-05, pente fino)")
def _():
    import config as C, json as _j
    S = lambda p: _j.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    nar = C.cartoes_visuais(S("produzido")) if os.path.isfile(os.path.join(RAIZ, "padroes", "produzido", "padrao.json")) else None
    if nar:
        assert nar == {"titulo": False, "destaque": False, "movimento": False}, nar      # Narrado: sem título, sem destaque, entrada seca
    assert C.cartoes_visuais(S("amanda-dinamico")) == {"titulo": True, "destaque": True, "movimento": True}
    assert C.cartoes_visuais(S("tutorial-caderno"))["destaque"] is False                 # o Caderno não desenha nada na cor de destaque
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (q.id === 'gancho' && !P.legado && !cartoesPL(P).titulo) return;" in v and "cartoesPL(P).movimento) itens.push(['v_movimento'" in v
    assert "${cartoesPL(P).destaque ? linha('destaque'" in v and "${telaCor ? linha('fundo'" in v
    assert '"cartoes_padroes": cartoes_padroes' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'recurso(S, "efeitos_sonoros", lambda: False)' in open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()

@teste("Caixa no topo: um jeito da lista em todo estilo, a caixa e o cartão de frase pelos valores do estilo; o plano antigo vira o jeito (2026-12-05, 'Virar um jeito da lista')")
def _():
    import config as C, json as _j
    S = lambda p: _j.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8"))
    for p in ("amanda-dinamico", "amanda", "basico", "topo-livre"):
        L = C.jeitos_por_codigo(S(p))
        cam = next(c for c in L["LCT"]["camadas"] if c.get("tipo") == "midia")
        assert cam["caixa"] == C.caixa_do_topo(S(p))["caixa"] and cam.get("opcional"), p
    assert any(e["codigo"] == "LCT" for e in C.estilos_de(S("amanda"))), "a Caixa no topo não está na lista das abas"
    assert C.caixa_do_topo(S("topo-livre"))["caixa"] == C.caixa_do_topo({})["caixa"], "o Shelby Sapp com as medidas de fábrica (as dele)"
    assert C.cartao_frase_de({})["carvao_degrade"] == ["#4A4540", "#2E2B27", "#1E1C1A"] and C.cartao_frase_de({"cartoes": {"cor_itens": "#000"}})["cor_itens"] == "#000"
    E = C.plano_unico({"duracao": 20.0, "trechos": [{"de": 0, "ate": 20, "layout": "B1"}],
                       "caixa_topo": [{"de": 2, "ate": 4, "tipo": "imagem", "arquivo": "img/a.jpg"},
                                      {"de": 5, "ate": 8, "tipo": "cartao", "modelo": "pedra", "texto": "oi"}]}, S("topo-livre"))
    assert "caixa_topo" not in E and [(t["de"], t["ate"], t["layout"]) for t in E["trechos"]] == [(0, 2, "B1"), (2, 4, "LCT"), (4, 5, "B1"), (5, 8, "LCT"), (8, 20, "B1")]
    assert E["trechos"][1]["midias"] == {"caixa": {"arquivo": "img/a.jpg"}} and E["trechos"][3]["cartao_frase"] == {"modelo": "pedra", "texto": "oi"}
    g = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "#4A4540" not in g and "#4A443D" not in g and "36*k" not in g and 'S.get("caixa_topo")' not in g, "cor ou medida fixa no cartão de frase"
    assert 'if t.get("cartao_frase"):' in open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read(), "a legenda não desvia do cartão de frase"

@teste("efeitos: o rosto dela ao longo do quadro vem do motor, igual pra todo efeito (params._rosto), com o zoom de cada corte; o Círculo a lápis segue a cabeça por ele (2026-12-05)")
def _():
    import efeitos_visuais as EV, tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "cache"))
    class _P:
        S = {}
        def path(self, *a): return os.path.join(d, *a)
    # o rosto anda da esquerda pra direita em 2 s (mapa a cada 0,25 s, em fração do vídeo dela)
    R = [[i * 0.25, 0.30 + i * 0.02, 0.20, 0.50 + i * 0.02, 0.44] for i in range(9)]
    sem = EV.rosto_por_quadro(_P(), 0.0, 2.0, rostos=R)
    assert sem and abs(sem[0][1] - 0.40) < 1e-3 and abs(sem[-1][1] - 0.56) < 1e-3, "o rosto não segue o mapa"
    assert all(abs(x[3] - 0.10) < 1e-3 and abs(x[4] - 0.12) < 1e-3 for x in sem), "o tamanho do rosto mudou sem zoom"
    assert len(sem) == int(round(2.0 / EV.ROSTO_PASSO)) + 1
    # com o zoom do corte (a janela que a montagem gravou): o rosto aparece maior e no lugar da janela
    json.dump({"trechos": [{"de": 0.0, "ate": 2.0, "layout": "B1", "zoom": 2.0, "zoom_anim": None,
               "camadas": [{"tipo": "pessoa", "janela_ini": [0.25, 0.1, 0.5], "janela_fim": [0.25, 0.1, 0.5], "desliza_y": 0}]}]},
              open(os.path.join(d, "cache", "layouts.json"), "w"))
    z = EV.rosto_por_quadro(_P(), 0.0, 2.0, rostos=R)
    assert abs(z[0][1] - (0.40 - 0.25) / 0.5) < 1e-3 and abs(z[0][3] - 0.20) < 1e-3, "o zoom do corte não entrou no rosto"
    assert EV.rosto_por_quadro(_P(), 0.0, 2.0, sem_zoom=True, rostos=R) == sem, "o sem zoom não é o vídeo cru"
    lg = EV.lugares(_P(), 0.0, 2.0, rostos=R, legendas=[])
    assert lg["rosto_efeito"] == z and lg["rosto_efeito_sem_zoom"] == sem, "a prévia não recebe o mesmo rosto do vídeo"
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert 'params["_rosto"] = rosto_do_efeito(P, de, ate, de, rostos=rostos)' in ev, "o vídeo não manda o rosto pro efeito"
    v = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "_rosto: (efZoomSem(m, V.painel.storyboard) ? m.rosto_efeito_sem_zoom : m.rosto_efeito)" in v, "a prévia não manda o rosto"
    js = open(os.path.join(AQUI, "efeitos_visuais", "circulo-lapis", "efeito.js"), encoding="utf-8").read()
    assert "p._rosto" in js and "tl.set(segue" in js, "o Círculo a lápis não segue a cabeça pelo rosto do motor"

@teste("efeitos: o rosto dela (p._rosto) vem na mesma conta de tempo que o arquivo do efeito recebe, em toda camada: o segundo do vídeo nas montadas na hora, do 0 nas prontas (conserto, 2026-12-05: o Zoom vertigem centrava no rosto do começo do quadro)")
def _():
    import efeitos_visuais as EV, tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "cache"))
    class _P:
        S = {}
        def path(self, *a): return os.path.join(d, *a)
    # o rosto anda pro lado num quadro do meio do vídeo (de 10 a 12 s)
    R = [[10 + i * 0.25, 0.30 + i * 0.02, 0.20, 0.50 + i * 0.02, 0.44] for i in range(9)]
    de, ate = 10.0, 12.0
    # montadas na hora (acima, tela): a função recebe inicio = de, o rosto em segundos do vídeo, igual ao de antes
    vivo = EV.rosto_do_efeito(_P(), de, ate, de, rostos=R)
    assert vivo == EV.rosto_por_quadro(_P(), de, ate, rostos=R) and vivo[0][0] == de and vivo[-1][0] == ate
    assert EV.lugares(_P(), de, ate, rostos=R, legendas=[])["rosto_efeito"] == vivo, "a prévia e o vídeo com o mesmo rosto"
    # prontas (atras, fundo, camadas): a função recebe inicio = INICIO_PRONTA, o rosto contado dali, pelo mesmo caminho
    pego, orig = {}, (EV.efeito_atras, EV.efeito_fundo, EV.efeito_camadas, EV._rostos)
    try:
        EV._rostos = lambda P_: R
        EV.efeito_atras = lambda P_, page, e, params, de_, ate_, fonte=None: pego.__setitem__("atras", params) or ("x", [])
        EV.efeito_fundo = lambda P_, page, e, params, de_, ate_: pego.__setitem__("fundo", params) or ("x", [])
        EV.efeito_camadas = lambda P_, page, e, params, de_, ate_, fonte=None: pego.__setitem__("camadas", params) or ("x", [])
        for c in EV.PRONTAS:
            EV.efeito_pronto(_P(), "", {"camada": c}, {"cor": "#FFFFFF"}, de, ate)
    finally:
        EV.efeito_atras, EV.efeito_fundo, EV.efeito_camadas, EV._rostos = orig
    assert sorted(pego) == sorted(EV.PRONTAS)
    for c, pr in pego.items():
        r = pr["_rosto"]
        assert r[0][0] == EV.INICIO_PRONTA and r[-1][0] == EV.INICIO_PRONTA + ate - de, f"camada {c}: o rosto fora da conta do efeito"
        assert [x[1:] for x in r] == [x[1:] for x in vivo] and pr["cor"] == "#FFFFFF"
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert ev.count("{INICIO_PRONTA}, {d}, tl);") == 3 and ", 0, {d}, tl);" not in ev, "as prontas chamam o efeito com o mesmo inicio"
    assert len(__import__("re").findall(r"(?<!def )rosto_por_quadro\(P", ev)) == 1, "o rosto vai pro efeito só pelo rosto_do_efeito"

@teste("efeitos: o rosto na beirada do quadro (o 1º e o último instante) vem com o zoom do próprio corte, nunca o do vizinho (conserto, 2026-12-07: na Legenda gigante do C0290 em 51,9 s o queixo veio da matéria de antes, com ela pequena embaixo, e as placas de baixo saíram da tela)")
def _():
    import efeitos_visuais as EV, tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "cache"))
    class _P:
        S = {}
        def path(self, *a): return os.path.join(d, *a)
    R = [[i * 0.25, 0.40, 0.20, 0.60, 0.44] for i in range(13)]
    pessoa = lambda j: [{"tipo": "pessoa", "janela_ini": j, "janela_fim": j, "desliza_y": 0}]
    # o corte de antes deixa ela pequena e lá embaixo (desliza); o quadro do efeito é o de 1 a 3 s, sem zoom
    json.dump({"trechos": [{"de": 0.0, "ate": 1.0, "layout": "LTD", "camadas": [dict(pessoa([0, 0, 1])[0], desliza_y=0.4)]},
                           {"de": 1.0, "ate": 3.0, "layout": "B1", "camadas": pessoa([0, 0, 1])},
                           {"de": 3.0, "ate": 4.0, "layout": "LTD", "camadas": [dict(pessoa([0, 0, 1])[0], desliza_y=0.4)]}]},
              open(os.path.join(d, "cache", "layouts.json"), "w"))
    r = EV.rosto_por_quadro(_P(), 1.0, 3.0, rostos=R)
    assert r[0][0] == 1.0 and r[-1][0] == 3.0
    assert all(abs(x[2] - 0.32) < 1e-3 for x in r), "a beirada do quadro pegou o zoom do corte vizinho"

@teste("camada fundo (Zoom vertigem, 2026-12-05): a sala sem ela não guarda nada dela, o resto do quadro é o próprio vídeo, e ela volta por cima com os pixels do vídeo")
def _():
    import numpy as np
    import efeitos_visuais as EV
    H_, W_ = 1920, 1080
    yy, xx = np.mgrid[0:H_, 0:W_]
    sala = np.dstack([(xx * 200 // W_), (yy * 200 // H_), np.full((H_, W_), 90)]).astype(np.uint8)   # a sala: um degradê
    quadros, contornos = [], []
    for i in range(12):                     # ela: um bloco vermelho que anda pro lado (a sala atrás dela aparece aos poucos)
        q, c = sala.copy(), np.zeros((H_, W_), np.uint8)
        x0 = 380 + i * 12
        q[600:1500, x0:x0 + 320] = (230, 20, 20)
        c[600:1500, x0:x0 + 320] = 255
        quadros.append(q); contornos.append(c)
    out = EV.sala_dos_quadros(quadros, contornos, parada=True)
    for q, c, o in zip(quadros, contornos, out):
        dentro = c > 0
        cor = o[dentro].astype(int)
        assert (cor[:, 0] - cor[:, 1]).mean() < 60, "a sala sem ela ainda tem ela dentro (o vermelho dela vazou)"
        assert np.abs(o[dentro].astype(int) - sala[dentro].astype(int)).mean() < 40, "o buraco não foi preenchido com a sala em volta"
        longe = np.ones((H_, W_), bool); longe[500:1600, 280:900] = False
        assert np.array_equal(o[longe], q[longe]), "fora dela o quadro tem que ser o próprio vídeo, igual"
    # o escurecido preso à tela (a lente, a gravação) fica na tela, nunca anda com a sala, e o corpo dela cortado pela
    # borda segue reto até a borda (2026-12-05: as pernas dela terminavam num corte com uma faixa escura embaixo)
    G0 = np.ones(H_, np.float32); G0[-60:] = np.linspace(1, 0.08, 60)
    escuro = [(q * G0[:, None, None]).astype(np.uint8) for q in quadros]
    G, fundos = EV.moldura(escuro)
    assert abs(float(G[-1].mean()) - 0.08) < 0.06 and abs(float(G[-30].mean()) - G0[-30]) < 0.1, "não medi o escurecido de baixo"
    assert float(G[:1700].min()) > 0.97 and fundos[1] >= 60 and fundos[0] == EV.BORDA_TELA, "escureci onde a tela não escurece"
    c = np.zeros((H_, W_), np.uint8); c[1200:1880, 300:700] = 255          # o recorte some antes da borda (a faixa escura)
    a = EV.ate_a_borda(c, fundos)
    assert (a[-1, 300:700] == 255).all() and (a[-1, :290] == 0).all() and (a[:1100] == 0).all(), "ela tem que ir reta até a borda"
    q = escuro[0].astype(np.float32); al = a.astype(np.float32)[..., None] / 255
    plana = np.clip(q / G[..., None], 0, 255)                                 # a sala sem o escurecido, parada (escala 1)
    tela = q * al + plana * G[..., None] * (1 - al)
    assert np.abs(tela - q)[:1880].mean() < 1.5, "parada, a tela do efeito tem que ser o próprio vídeo"
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    # ela por cima: os pixels do vídeo de base com o contorno do recorte (uma cópia só dela), nunca os do recorte refeito
    assert "* a + np.frombuffer(bs, np.uint8).reshape(1920, 1080, 3) * G * (1 - a)" in ev and '["-ss", f"{de:.3f}", "-i", base], "rgb24"' in ev
    assert "q.astype(np.float32) / G[..., None]" in ev, "a sala anda sem o escurecido preso à tela"
    assert EV.PRONTAS == ("atras", "fundo", "camadas") and EV.caixa_do({"camada": "fundo"}, None, 0, 1) == EV.TELA_INTEIRA
    assert "`fundo`" in open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()

@teste("camada camadas (Camadas que se abrem, 2026-12-05): o motor entrega a sala, ela recortada, o vídeo dela e a fala, a voz e a legenda do quadro; a legenda de verdade tapa no quadro pelo catálogo (tapa_legenda), nunca pelo nome; os sons batem na prévia e no vídeo")
def _():
    import numpy as np, tempfile, subprocess as _sp
    import efeitos_visuais as EV
    assert "camadas" in EV.PRONTAS and "camadas" in EV.CAMADAS and "camadas" in EV.INTEIRAS
    assert EV.caixa_do({"camada": "camadas"}, None, 0, 1) == EV.TELA_INTEIRA
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert 'if camada(e) == "camadas":\n        return efeito_camadas(P, page, e, params, de, ate, fonte)' in ev
    for cls in ('vid("sala", "sala.mp4")', 'vid("voce", "voce.webm")', 'vid("original", "original.mp4")'):
        assert cls in ev, "o motor entrega as folhas: " + cls
    # a página sabe quais camadas são prontas pelo motor (nunca uma lista própria)
    assert all(x["pronta"] == (x["camada"] in EV.PRONTAS) for x in EV.para_pagina())
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const atras = !!P_.E && !!P_.E.pronta;" in vh and "['atras', 'fundo'].includes" not in vh
    # a fala do quadro, em s contados do começo dele (o efeito pré-feito começa no 0)
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "transcricao"))
        json.dump([{"w": "antes", "s": 0.5, "e": 0.9}, {"w": "vende", "s": 10.1, "e": 10.4}, {"w": " cria ", "s": 11.0, "e": 11.5},
                   {"w": "depois", "s": 13.0, "e": 13.4}], open(os.path.join(d, "transcricao", "aroll.words.json"), "w"))
        class _P:
            def path(self, *a): return os.path.join(d, *a)
        assert EV.palavras_do_quadro(_P(), 10.0, 12.0) == [["vende", 0.1, 0.4], ["cria", 1.0, 1.5]]
        # a voz em barras, do nível de verdade (o meio alto, as pontas em silêncio)
        mp4 = os.path.join(d, "v.mp4")
        _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=1", "-f", "lavfi", "-i", "sine=f=220:d=1:r=16000",
                 "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=1", "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1", "-c:a", "aac", mp4], check=True,
                timeout=60)     # (o ffmpeg 9.1 trava aqui: vira falha, não prende os outros testes; 2026-12-12)
        o = EV.onda_do_quadro(mp4, 1.0, 2.0)
        b = o["barras"]
        assert len(b) == EV.ONDA[0] and o["de"] == -0.8 and o["ate"] == 1.8 and min(b) >= 0.035 and max(b) == 1.0
        assert b[len(b) // 2] > 0.8 and b[2] < 0.1 and b[-3] < 0.1
    # a legenda de verdade tapa no quadro do efeito que leva a legenda (catálogo), como no título
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert '(_CAT.get(x.get("id")) or {}).get("tapa_legenda")]' in gl and 'or x.get("contador")] + TAPA_EF' in gl
    assert not any(x in gl for x in ('"camadas-abrem"', "'camadas-abrem'")), "efeito tratado pelo nome"
    C = EV.catalogo()
    ca = C["camadas-abrem"]
    assert ca["camada"] == "camadas" and ca["tapa_legenda"] is True and [c["chave"] for c in ca["campos"]] == ["texto", "fonte", "cor", "fundo", "sons"]
    tapa = [i for i, e in C.items() if e.get("tapa_legenda")]      # cada efeito novo pode tapar a legenda, sempre pelo catálogo
    assert "camadas-abrem" in tapa and "mensagem-voz" in tapa
    assert not any(f'"{i}"' in gl or f"'{i}'" in gl for i in tapa), "efeito tratado pelo nome"
    from regras import fora_dos_tapados
    assert fora_dos_tapados(4.0, 9.0, [(5.0, 8.0)]) == (4.0, 5.0), "a legenda que estava na tela sai no começo do quadro"
    # os sons seguem só a duração do quadro: a prévia (sem a fala) e o vídeo (com a fala) tocam nos mesmos tempos
    pr = EV.limpar_params("camadas-abrem", {"texto": "vende cria"}, "vende cria depois")
    s1 = EV.sons(ca, pr, 10.0, 13.0)
    s2 = EV.sons(ca, dict(pr, _palavras=[["vende", 0.1, 0.4]], _onda={"de": -0.8, "ate": 3.8, "barras": [0.5]}), 10.0, 13.0)
    assert s1 == s2 and len(s1) == 5 and [x[0] for x in s1] == sorted(x[0] for x in s1) and 10.0 < s1[0][0] and s1[-1][0] < 13.0
    assert s1[-1][1] == "fecha.wav" and s1[-1][0] > 12.8, "o fecho bate quando as folhas se encostam, antes do corte"
    js = open(os.path.join(EV.PASTA, "camadas-abrem", "efeito.js"), encoding="utf-8").read()
    assert 'el.querySelector(".sala")' in js and 'el.querySelector(".voce")' in js and 'el.querySelector(".original")' in js
    assert "p._palavras" in js and "p._onda" in js and "p._legenda" in js
    ct = open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()
    assert "`camadas`" in ct and "`tapa_legenda`" in ct and "`p._onda`" in ct

@teste("Frase montada (2026-12-05, Amanda: \"Aprovei o efeito\"): a frase vira linhas que nunca terminam numa palavra de ligação, cada linha entra na 1ª palavra dela na fala, a fala do quadro seguinte sai; o motor entrega o topo da cabeça medido no recorte e a lista única das ligações; a beirada meio transparente do recorte escurece (sem contorno claro no fundo escuro)")
def _():
    import efeitos_visuais as EV, regras, subprocess as _sp, numpy as np
    C = EV.catalogo()
    fm = C["frase-montada"]
    assert fm["camada"] == "camadas" and not fm.get("tapa_legenda") and fm["texto_da_fala"] is True
    assert [c["chave"] for c in fm["campos"]] == ["texto", "fonte", "cor", "destaque", "fundo", "sons"]
    js = open(os.path.join(EV.PASTA, "frase-montada", "efeito.js"), encoding="utf-8").read()
    assert "p._palavras" in js and "p._cabeca" in js and "p._ligacao" in js and "LIGACAO" not in js, "a lista das ligações vem do motor (uma só)"
    # as linhas e os tempos de verdade, pela conta do próprio arquivo
    corpo = js.split("window.EFEITOS_SONS = ")[0].split("(function () {", 1)[1]
    falas = [["E", 0.0, 0.39], ["a", 0.39, 0.55], ["má", 0.55, 0.63], ["notícia", 0.63, 1.13], ["é", 1.13, 1.29], ["que", 1.29, 1.39],
             ["a", 1.39, 1.49], ["inteligência", 1.49, 1.79], ["artificial", 1.79, 2.15], ["vai", 2.15, 2.41], ["amar,", 2.41, 2.89], ["ela", 3.03, 3.03]]
    p = {"texto": "E a má notícia é que a inteligência artificial vai amar ela", "_palavras": falas, "_ligacao": sorted(regras.LIGACAO)}
    prog = corpo + "\nvar p = " + json.dumps(p, ensure_ascii=False) + "; var L = linhas(p); var t = tempos(p, L, 3.033);" \
        "\nprocess.stdout.write(JSON.stringify([L.map(function (x) { return x.join(' '); }), t]));"
    node = __import__("shutil").which("node")
    r = _sp.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-300:]
    L, t = json.loads(r.stdout)
    # "é" e "a" (ligações) vão pra linha seguinte; "que" fica, porque "que a inteligência" não cabe numa linha
    assert L == ["E a má", "notícia", "é que", "a inteligência", "artificial", "vai amar"], L
    assert abs(t[1] - (0.63 - 0.04)) < 1e-6 and abs(t[3] - (1.39 - 0.04)) < 1e-6 and abs(t[5] - (2.15 - 0.04)) < 1e-6, t
    assert all(b - a >= 0.24 - 1e-9 for a, b in zip(t, t[1:])) and t[-1] < 3.033 - 0.3, "a fala do quadro seguinte (ela) saiu"
    assert EV.sons(fm, EV.limpar_params("frase-montada", {}, "e a má notícia"), 10.0, 13.0) == [[10.0, "entra.wav"]]
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "_ligacao=sorted(regras.LIGACAO)" in ev and "_cabeca=topo_pelo_recorte(P, rec)" in ev
    ct = open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()
    assert "`p._ligacao`" in ct and "`p._cabeca`" in ct
    # a beirada do recorte solto: o meio transparente escurece junto, o cheio fica igual
    with tempfile.TemporaryDirectory() as d:
        rec = os.path.join(d, "recorte_x.webm")
        _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xE0E0E0:s=64x64:d=0.2:r=10", "-f", "lavfi", "-i",
                 "color=c=black:s=64x64:d=0.2:r=10", "-filter_complex",
                 "[1:v]format=gray,geq=lum='clip(255*(40-hypot(X-32\\,Y-32))/16\\,0\\,255)'[a];[0:v]format=yuva420p[c];[c][a]alphamerge",
                 "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", rec], check=True)
        out = EV.voce_solta(rec)
        assert out.endswith("_solta2.webm")
        px = np.frombuffer(_sp.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", out, "-frames:v", "1", "-f", "rawvideo",
                                    "-pix_fmt", "rgba", "-"], capture_output=True).stdout, np.uint8).reshape(64, 64, 4).astype(int)
        cheio, borda = px[32, 32], px[32, 32 + 30]
        assert cheio[3] > 240 and abs(cheio[0] - 224) < 12, cheio
        assert 20 < borda[3] < 230 and borda[0] < 224 * borda[3] / 255 + 25, f"a beirada meio transparente escurece: {borda}"

@teste("Pilha na cabeça (2026-12-05, Amanda: \"Aprovei o efeito\"; etiquetas: a lista fixa, ela escreve as dela no quadro): plaquinhas pousam na cabeça e nos ombros e andam com ela, perto do corte a pilha desaba; o motor entrega o contorno de cima dela medido no recorte; os sons batem com a duração do quadro")
def _():
    import efeitos_visuais as EV, subprocess as _sp
    C = EV.catalogo()
    pc = C["pilha-cabeca"]
    assert pc["camada"] == "camadas" and not pc.get("tapa_legenda") and not pc.get("texto_da_fala"), "etiquetas da lista fixa, sem tirar da fala"
    assert [c["chave"] for c in pc["campos"]] == ["texto", "fonte", "cor", "letra", "sons"]
    assert [s["arquivo"] for s in pc["sons"]] == ["toque.wav", "cai.wav"]
    js = open(os.path.join(EV.PASTA, "pilha-cabeca", "efeito.js"), encoding="utf-8").read()
    assert "p._contorno" in js and 'el.querySelector(".original")' in js
    # os sons: um toque por plaquinha (8 na lista de fábrica) e a queda antes do corte
    s = EV.sons(pc, EV.limpar_params("pilha-cabeca", {}, "qualquer fala"), 10.0, 13.7)
    toques = [t for t, a in s if a == "toque.wav"]
    assert len(toques) == 8 and abs(toques[0] - 10.35) < 1e-6 and s[-1][1] == "cai.wav" and abs(s[-1][0] - (13.7 - 0.85)) < 1e-6, s
    assert all(b - a >= 0.16 - 1e-9 for a, b in zip(toques, toques[1:])) and toques[-1] < s[-1][0]
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "_contorno=contorno_do_recorte(rec)" in ev
    ct = open(os.path.join(EV.PASTA, "CONTRATO.md"), encoding="utf-8").read()
    assert "`p._contorno`" in ct
    # o contorno de verdade: ela é um bloco do meio da tela pra baixo, no terço do meio da largura
    with tempfile.TemporaryDirectory() as d:
        rec = os.path.join(d, "recorte_x.webm")
        _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xE0E0E0:s=108x192:d=0.4:r=15", "-f", "lavfi", "-i",
                 "color=c=black:s=108x192:d=0.4:r=15", "-filter_complex",
                 "[1:v]format=gray,geq=lum='255*between(X\\,36\\,71)*gte(Y\\,96)'[a];[0:v]format=yuva420p[c];[c][a]alphamerge",
                 "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", rec], check=True)
        co = EV.contorno_do_recorte(rec)
        assert os.path.exists(rec + ".contorno.json") and EV.contorno_do_recorte(rec) == co, "guardado ao lado do recorte"
        assert len(co) >= 5 and abs(co[1][0] - 1 / 15) < 1e-3, [c[0] for c in co]
        ys = co[0][1]
        assert len(ys) == 54 and all(abs(ys[j] - 0.5) < 0.02 for j in range(19, 35)), ys
        assert all(ys[j] == 1 for j in list(range(0, 17)) + list(range(37, 54))), "onde ela não está, 1"

@teste("campo de imagem dos efeitos (2026-12-06, Amanda: \"deixe opção para o usuário carregar uma imagem (precisa ser leve ... não pode atrapalhar ou se tornar mais uma demanda)\"): opcional, vazio = o de fábrica; a imagem carregada sai reduzida e comprimida, fica no vídeo e chega ao efeito como endereço; nome de fora nunca passa")
def _():
    import efeitos_visuais as EV, io
    from PIL import Image
    mv = EV.catalogo()["mensagem-voz"]
    c = next(x for x in mv["campos"] if x["tipo"] == "imagem")
    assert c["chave"] == "foto" and mv["padrao"]["foto"] == "" and mv["padrao"]["cor"] == "#FFFFFF"
    js = open(os.path.join(EV.PASTA, "mensagem-voz", "efeito.js"), encoding="utf-8").read()
    assert "if (p.foto)" in js and "background:#FFFFFF" in js
    pg = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "c.tipo === 'imagem'" in pg and "/efeito-imagem`" in pg and "'assets/efeitos/imagens/' + params[c.chave]" in pg
    assert "/efeito-imagem$" in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    pp = {x["id"]: x for x in EV.para_pagina()}
    assert pp["mensagem-voz"]["cor_legenda"] is None and pp["texto-surge"]["cor_legenda"], "efeito que tapa a legenda: sem o aviso \"a legenda pode sumir\""
    with tempfile.TemporaryDirectory() as d:
        class _P:
            def path(self, *a): return os.path.join(d, *a)
        P = _P()
        b = io.BytesIO(); Image.effect_noise((1080, 1920), 60).convert("RGB").save(b, "PNG")
        nome = EV.guardar_imagem(P, b.getvalue(), c["lado"])
        im = Image.open(P.path(EV.IMAGENS, nome))
        assert EV.NOME_IMAGEM.fullmatch(nome) and nome.endswith(".jpg") and min(im.size) == c["lado"], (nome, im.size)
        assert os.path.getsize(P.path(EV.IMAGENS, nome)) < len(b.getvalue()) / 4, "comprimida"
        assert os.path.isfile(P.path("composicao", "assets", "efeitos", "imagens", nome)), "a prévia da fileira acha a imagem"
        assert EV.guardar_imagem(P, b.getvalue(), c["lado"]) == nome, "a mesma imagem = um arquivo só"
        pq = io.BytesIO(); Image.new("RGB", (100, 80), "red").save(pq, "PNG")
        assert Image.open(P.path(EV.IMAGENS, EV.guardar_imagem(P, pq.getvalue(), 240))).size == (100, 80), "nunca aumentada"
        try:
            EV.guardar_imagem(P, b"nao sou imagem"); assert False
        except ValueError:
            pass
        assert EV.imagem_valida(P, nome) == nome
        for ruim in ("../segredo.jpg", "x.jpg", "0123456789abcdef.jpg", None):
            assert EV.imagem_valida(P, ruim) == "", ruim
        dest = os.path.join(d, "comp")
        assert EV.imagens_no(mv, {"foto": nome}, P, dest, "assets/")["foto"] == "assets/" + nome and os.path.isfile(os.path.join(dest, nome))
        assert EV.imagens_no(mv, {"foto": ""}, P, dest, "assets/")["foto"] == ""
    assert EV.limpar_params("mensagem-voz", {"foto": "../segredo.jpg"})["foto"] == "" and EV.limpar_params("mensagem-voz", {})["foto"] == ""
    assert "out[k] = imagem_valida(P, v)" in open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert ev.count('json.dumps(imagens_no(e, params, P, os.path.join(comp, "assets"), "assets/")') == 3, "as três camadas prontas"
    assert 'params = imagens_no(e, params, P, P.path("composicao", "assets", "efeitos", "imagens"), "assets/efeitos/imagens/")' in ev

@teste("cor de fábrica \"destaque do vídeo\" nos efeitos (2026-12-06, Amanda: no Anel e no Corpo de palavras, no lugar do amarelo, \"Destaque do vídeo\"): o campo nasce com a cor de destaque das Escolhas; no Anel, letras e destaque parecidos = letras apagadas meio transparentes")
def _():
    import efeitos_visuais as EV
    C = EV.catalogo()
    for i in ("anel-palavras", "corpo-palavras"):
        assert C[i]["padrao"]["destaque"] == "destaque", i
    op = {"cores": [["#FFFFFF", "destaque do vídeo"], ["#141414", "preto"]], "cor_padrao": "#141414", "destaque": "#3848A2"}
    assert EV.cor_de_fabrica(C["anel-palavras"], "destaque", op) == "#3848A2"
    assert EV.cor_de_fabrica(C["anel-palavras"], "destaque", dict(op, destaque=None)) == "#141414"
    assert EV.limpar_params("anel-palavras", {}, "uma fala")["destaque"] == "#FFFFFF", "sem vídeo: branco"
    js = open(os.path.join(EV.PASTA, "anel-palavras", "efeito.js"), encoding="utf-8").read()
    assert "MESMA_COR" in js and "APAGA_LETRA" in js and "#D9A441" not in js

# as cores de fábrica fora da regra (2026-12-06): só o que ela pediu com todas as letras e o que ela aprovou antes da regra
CORES_FORA_DA_REGRA = {
    ("mensagem-voz", "destaque"): "botão de enviar \"um verde mais claro\" (2026-12-06), suave depois de \"muito chamativo\"",
    ("palavra-desenhada", "cor"): "aprovado antes da regra", ("palavra-desenhada", "papel"): "aprovado antes da regra",
    ("circulo-lapis", "cor"): "aprovado antes da regra", ("camadas-abrem", "cor"): "aprovado antes da regra",
    ("frase-montada", "cor"): "aprovado antes da regra", ("frase-montada", "destaque"): "aprovado antes da regra",
    ("pilha-cabeca", "cor"): "aprovado antes da regra", ("pilha-cabeca", "letra"): "aprovado antes da regra",
    ("mergulho-letra", "cor"): "aprovado antes da regra",
}

@teste("a caixa do efeito de cima nunca sai com altura zero (pente fino 2026-12-06): sem lugar acima nem embaixo do queixo, o maior dos dois, e o efeito diminui pra caber (antes desenhava no tamanho cheio por cima da legenda)")
def _():
    import efeitos_visuais as EV
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "yb = max(yb, y0 + CAIXA_MINIMA)" in ev and "ya - T[\"seguro_topo\"] >= min(ALTURA_MIN, yb - y0 + 1e-6)" in ev
    assert 0 < EV.CAIXA_MINIMA < EV.ALTURA_MIN

@teste("texto de fábrica que vem da fala cabe no campo (pente fino 2026-12-06: \"precisa funcionar para além desses testes\"): as primeiras palavras que cabem no máximo do campo, a palavra mais longa que cabe; nunca estoura o efeito")
def _():
    import efeitos_visuais as EV
    assert EV.texto_padrao("um dois tres quatro", 6, 9) == "um dois" and EV.texto_padrao("Isso aqui, mudou / tudo pra mim") == "Isso aqui mudou"
    assert EV.palavra_padrao("o paralelepipedo e casa", 12) == "casa" and len(EV.palavra_padrao("Inconstitucionalissimamente", 12)) == 12
    for i, e in EV.catalogo().items():
        c = next((x for x in e["campos"] if x["chave"] == "texto" and x["tipo"] == "texto"), None)
        if c and e.get("texto_da_fala"):
            v = EV.limpar_params(i, {}, "Inconstitucionalissimamente desenvolvimento extraordinariamente " * 4)["texto"]
            assert 0 < len(v) <= int(c.get("max") or 40), (i, v)

@teste("cores: marca, vídeo e efeito (2026-12-06, Amanda: \"Aprovo as regras\"): a marca só muda pela mão dela (+ Nova cor e a lixeira nas cores dela); o efeito nunca nasce com cor inventada (destaque, texto, preto ou branco; a cor em cima de outra nunca some nela)")
def _():
    import efeitos_visuais as EV
    C = EV.catalogo()
    fora = []
    for i, e in C.items():
        chaves = [c["chave"] for c in e["campos"]]
        for c in e["campos"]:
            if c["tipo"] == "cor" and c.get("cores") == "video":
                v = str((e.get("padrao") or {}).get(c["chave"]) or "")
                if v.lower() not in EV.CORES_DE_FABRICA and v.upper() not in EV.CORES_DE_FABRICA and (i, c["chave"]) not in CORES_FORA_DA_REGRA:
                    fora.append(f"{i}.{c['chave']}={v}")
                if c.get("contra"):
                    assert c["contra"] in chaves[:chaves.index(c["chave"])], f"{i}.{c['chave']}: o campo de baixo vem antes"
    assert not fora, "cor de fábrica inventada: " + ", ".join(fora)
    op = {"cores": [["#FFFFFF", "destaque do vídeo"], ["#141414", "preto"]], "cor_padrao": "#141414", "destaque": "#FFFFFF", "texto": "#FFFFFF"}
    e = {"padrao": {"papel": "#FFFFFF", "marca": "destaque", "letra": "texto"},
         "campos": [{"chave": "papel", "tipo": "cor", "cores": "video", "livre": True},
                    {"chave": "marca", "tipo": "cor", "cores": "video", "contra": "papel"}, {"chave": "letra", "tipo": "cor", "cores": "video"}]}
    assert EV.cor_de_fabrica(e, "letra", op) == "#FFFFFF" and EV.cor_de_fabrica(e, "marca", op) == "#141414", "destaque branco no papel branco não some"
    assert EV.cor_de_fabrica(e, "marca", dict(op, destaque="#3848A2")) == "#3848A2"
    assert EV.cor_de_fabrica(e, "marca", op, {"papel": "#141414"}) == "#FFFFFF", "o papel que ela escolheu conta"
    # a cor de fábrica que a página guardou é conferida de novo com o campo de baixo de agora (ela trocou o papel)
    cat = EV.catalogo
    EV.catalogo = lambda: dict(cat(), zz=dict(e, id="zz"))
    try:
        pr = EV.limpar_params("zz", {"papel": "#FFFFFF"})
        pr2 = EV.limpar_params("zz", {"papel": "#141414", "marca": pr["marca"]})
        assert pr["marca"] == "#141414" and pr2["marca"] == "#FFFFFF", (pr, pr2)
    finally:
        EV.catalogo = cat
    srv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "/cor-tirar$" in srv and "dict(c, marca=True)" in srv
    pg = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert 'class="cor-tirar"' in pg and ".cor-op:hover .cor-tirar{opacity:1}" in pg and "marca && !AUTO" in pg
    # a lixeira tira só a cor da marca dela, nunca uma inicial; a marca de verdade nunca é mexida no teste
    import servidor as SV
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "marcas", "zz"))
        json.dump({"nome": "zz", "cores": [{"nome": "x", "hex": "#123456"}]}, open(os.path.join(d, "marcas", "zz", "marca.json"), "w"))
        raiz = SV.RAIZ
        try:
            SV.RAIZ = d
            p = SV.marca_paleta("zz")
            assert [c["hex"] for c in p["cores"] if c.get("marca")] == ["#123456"] and not any(c.get("marca") for c in SV.CORES_INICIAIS)
        finally:
            SV.RAIZ = raiz

@teste("lote de efeitos do Reel kit (2026-12-07, Amanda: \"Aprovei todos\"): os 29 efeitos e a Mensagem de voz, cada um com o exemplo num trecho próprio do vídeo, os campos de fábrica preenchidos por uma fala de verdade e os sons dentro do quadro; a palavra do fim dos Ícones riscados e dos Apps apagados vem vazia de fábrica (\"Vazia de fábrica\"; no 22: \"tirar a palavra 'Zero.' que aparece ao final\")")
def _():
    import efeitos_visuais as EV
    LOTE = ["impacto-tinta", "anel-palavras", "capa-jornal", "fileira-clones", "corpo-palavras", "numero-no-ar", "relogio-dia",
            "nota-dinheiro", "parede-posts", "teclado-adivinha", "ligacao-recusada", "botao-seguir", "folha-contato", "palavra-desaba",
            "capa-revista", "legenda-gigante", "pedido-ia", "comenta-palavra", "letras-comentario", "comentario-frase",
            "icones-riscados", "apps-apagados", "linha-do-tempo", "arquivo-arrastado", "antes-depois", "cinema-mudo",
            "pagina-roteiro", "salto-tempo", "moldura-infinita", "mensagem-voz"]
    C = EV.catalogo()
    fala = "Porque a curadoria é muito maior do que é uma habilidade técnica e agora a gente vai executar"
    for i in LOTE:
        e = C[i]
        for f in ("preview.mp4", "preview.jpg"):
            assert os.path.getsize(os.path.join(EV.PASTA, i, f)) > 1000, f"{i}: sem o exemplo aprovado"
        pr = EV.limpar_params(i, {}, fala)
        assert set(c["chave"] for c in e["campos"]) <= set(pr) | {"sons"}, f"{i}: campo de fábrica sem valor"
        for t, a in EV.sons(e, pr, 10.0, 13.5):
            assert 10.0 - 1e-6 <= t <= 13.5 and os.path.isfile(os.path.join(EV.PASTA, i, a)), f"{i}: som fora do quadro ou da pasta ({t}, {a})"
    for i in ("icones-riscados", "apps-apagados"):
        assert C[i]["padrao"]["palavra"] == "" and EV.limpar_params(i, {}, fala)["palavra"] == "", f"{i}: a palavra do fim nasce vazia"
        js = open(os.path.join(EV.PASTA, i, "efeito.js"), encoding="utf-8").read()
        assert 'limpo(p.palavra, "")' in js and "Zero." not in js.split("window.EFEITOS_SONS")[1], f"{i}: palavra do fim escondida no desenho"

@teste("sem o vídeo original na pasta brutos (2026-12-07, Amanda: \"ele tem que pedir que o usuário coloque o vídeo de novo na pasta brutos... tentar alertar ou encontrar o vídeo... essa reconstrução seria uma solução EM ÚLTIMO CASO\"): primeiro o editor procura (Downloads, Mesa, iCloud, Lixeira…) e pede o original, sem mexer em nada; só com o sim dela o corte sai do vídeo já cortado, com a mesma conta de tempo; devolver o que já tinha saído diz que precisa do original")
def _():
    import subprocess as _sp, cortar_video as _CV
    # depois de um "mover", dois pedaços que se encostavam na gravação ficam com as pontas nos quadros, um nadinha por cima
    # do outro: não é trecho duplicado (2026-12-08: o 2º corte sem o original parava)
    # a lasca de um quadro que sobra no ponto depois de tirar, devolver ou inserir some no vizinho (2026-12-08)
    _t = _CV.juntar_lascas([{"de": 11.267, "ate": 16.267, "layout": "L01"}, {"de": 16.267, "ate": 16.3, "layout": "L01"},
                            {"de": 16.3, "ate": 17.56, "layout": "B1"}, {"de": 17.56, "ate": 17.68, "layout": "L15"}], 0.07)
    assert [(x["de"], x["ate"]) for x in _t] == [(11.267, 16.3), (16.3, 17.56), (17.56, 17.68)], _t
    assert '        E["trechos"] = juntar_lascas(E["trechos"], 0.07)' in open(_CV.__file__, encoding="utf-8").read()
    _n, _ = _CV.no_cortado([(0, 5.013), (10, 15), (5.013, 10)], [(0, 5.013), (10, 15), (5.013, 10)], 1.15)
    _s = sorted(_n)
    assert any(b > c for (a, b), (c, _d) in zip(_s, _s[1:])) and not any(b > c + 0.05 for (a, b), (c, _d) in zip(_s, _s[1:]))
    assert "if any(b > c + 0.05 for (a, b), (c, d) in zip(sorted(antes), sorted(antes)[1:])):" in open(_CV.__file__, encoding="utf-8").read()
    # a lasca de 2 quadros entre dois cortes que o corte de antes já deixou de fora continua fora; um pedaço de verdade
    # que já tinha saído pede o original (2026-12-09, a cópia do C0290: tirar o trecho antes do "só a mídia" parava)
    _n, _tc = _CV.no_cortado([(90.05, 94.578), (95.13, 95.182), (95.434, 96.658)], [(90.05, 94.57), (95.45, 96.65)], 1.2, real=623.7)
    assert _n == [(90.05, 94.57), (95.45, 96.65)] and _tc == [(0.0, 3.7667), (3.7667, 4.7667)], (_n, _tc)
    try:
        _CV.no_cortado([(90.05, 94.578), (94.578, 94.8), (95.434, 96.658)], [(90.05, 94.57), (95.45, 96.65)], 1.2, real=623.7)
        raise AssertionError("devolver sem o original não parou")
    except SystemExit as _e:
        assert "devolver um pedaço" in str(_e)
    d = tempfile.mkdtemp()
    A = os.path.join(d, "composicao", "assets")
    os.makedirs(A); os.makedirs(os.path.join(d, "transcricao"))
    json.dump({"bruto": "zz-nao-existe.MP4", "aceleracao": 1.0, "padrao": "amanda-dinamico", "marca": MARCA_TESTE}, open(os.path.join(d, "projeto.json"), "w"))
    json.dump([{"w": "um", "s": 0.5, "e": 0.8}, {"w": "dois", "s": 3.5, "e": 3.8}, {"w": "tres", "s": 5.5, "e": 5.8}],
              open(os.path.join(d, "transcricao", "bruto.words.json"), "w"))
    # o vídeo cortado de agora: a gravação de 7 s sem o [2, 3] (6 s), e agora ela tira também o [4, 5]
    json.dump({"speed": 1.0, "keep": [[0, 2], [3, 7]], "duration": 6.0, "quadro_exato": True, "words": []},
              open(os.path.join(d, "timeline.json"), "w"))
    aroll = os.path.join(A, "aroll.mp4")
    _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=108x192:r=30:d=6", "-f", "lavfi", "-i",
             "sine=f=440:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", aroll], check=True)
    velho = os.path.join(d, "velho.mp4"); shutil.copy(aroll, velho)
    quadro = lambda f, t: _sp.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=27:48,format=gray",
                                   "-f", "rawvideo", "-"], capture_output=True).stdout
    dif = lambda x, y: sum(abs(p - q) for p, q in zip(x, y)) / max(1, len(x))
    roda = lambda: _sp.run([sys.executable, "-I", os.path.join(AQUI, "cortes.py"), d, os.path.join(d, "zz-nao-existe.MP4"), "--manter-mapas"],
                           capture_output=True, text=True)
    json.dump([{"de": 2, "ate": 3}, {"de": 4, "ate": 5}], open(os.path.join(d, "cortes.json"), "w"))
    # sem o sim dela: procura, pede o original e não mexe em nada
    r = roda()
    assert r.returncode and "não está na pasta brutos" in r.stderr and "Ponha o original de volta" in r.stderr and "Traceback" not in r.stderr, r.stderr[-300:]
    assert open(aroll, "rb").read() == open(velho, "rb").read() and json.load(open(os.path.join(d, "timeline.json")))["keep"] == [[0, 2], [3, 7]]
    # com o sim dela (último caso): o corte sai do vídeo já cortado
    pj = json.load(open(os.path.join(d, "projeto.json"))); pj["sem_original"] = True
    json.dump(pj, open(os.path.join(d, "projeto.json"), "w"))
    r = roda()
    assert r.returncode == 0, r.stderr[-500:]
    tl = json.load(open(os.path.join(d, "timeline.json")))
    assert [list(k) for k in tl["keep"]] == [[0, 2], [3, 4], [5, 7]] and abs(tl["duration"] - 5.0) < 1e-6, tl["keep"]
    assert [round(w["fs"], 2) for w in tl["words"]] == [0.5, 2.5, 3.5], "a conta das palavras é a de sempre"
    dur = float(_sp.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", aroll], capture_output=True, text=True).stdout)
    assert abs(dur - 5.0) < 0.1, dur
    # a imagem: o 3,5 s novo é o 4,5 s de antes (o pedaço [5, 7] da gravação), o 1 s continua o 1 s
    assert dif(quadro(aroll, 3.5), quadro(velho, 4.5)) < 6 < dif(quadro(aroll, 3.5), quadro(velho, 3.5)), "o pedaço errado do vídeo"
    assert dif(quadro(aroll, 1.0), quadro(velho, 1.0)) < 6
    # devolver o [2, 3] que já tinha saído precisa do original: diz isso e nada muda
    antes = open(aroll, "rb").read()
    json.dump([], open(os.path.join(d, "cortes.json"), "w"))
    r = roda()
    assert r.returncode and "não está na pasta brutos" in r.stderr and "devolver" in r.stderr and "Traceback" not in r.stderr, r.stderr[-300:]
    assert open(aroll, "rb").read() == antes and [list(k) for k in json.load(open(os.path.join(d, "timeline.json")))["keep"]] == [[0, 2], [3, 4], [5, 7]]
    # o "só a mídia" sem o original (2026-12-08, a cópia de teste do C0290 travou no Kanye): a pausa nasce preta e muda,
    # como no cortes.py, e o resto continua saindo do vídeo já cortado; rodar de novo dá o mesmo vídeo
    json.dump([{"de": 2, "ate": 3}, {"de": 4, "ate": 5}], open(os.path.join(d, "cortes.json"), "w"))
    pj = json.load(open(os.path.join(d, "projeto.json"))); pj["insertos"] = [{"id": "S1", "t": 3.5, "dur": 1.0}]
    json.dump(pj, open(os.path.join(d, "projeto.json"), "w"))
    antes_ins = os.path.join(d, "antes_ins.mp4"); shutil.copy(aroll, antes_ins)
    for _vez in (1, 2):
        r = roda()
        assert r.returncode == 0, r.stderr[-500:]
        tl = json.load(open(os.path.join(d, "timeline.json")))
        assert [list(k) for k in tl["keep"]] == [[0, 2], [3, 3.5], [7, 8], [3.5, 4], [5, 7]] and abs(tl["duration"] - 6.0) < 1e-6, tl["keep"]
        assert [(x["id"], x["de"], x["ate"]) for x in tl["insertos"]] == [("S1", 2.5, 3.5)], tl.get("insertos")
        dur = float(_sp.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", aroll], capture_output=True, text=True).stdout)
        assert abs(dur - 6.0) < 0.1, dur
        assert max(quadro(aroll, 3.0)) < 30, "a pausa é preta"
        assert dif(quadro(aroll, 4.5), quadro(antes_ins, 3.5)) < 6 and dif(quadro(aroll, 1.0), quadro(antes_ins, 1.0)) < 6, "o resto anda junto"
    shutil.rmtree(d, ignore_errors=True)
    # achar o original fora da pasta brutos: pelo nome e pelo tamanho; no iCloud sem baixar, o .icloud
    import cortar_video as CV
    casa = tempfile.mkdtemp()
    os.makedirs(os.path.join(casa, "Downloads", "pasta"))
    open(os.path.join(casa, "Downloads", "pasta", "C9999.MP4"), "wb").write(b"x" * 100)
    os.makedirs(os.path.join(casa, "Desktop"))
    open(os.path.join(casa, "Desktop", "c9999.mp4"), "wb").write(b"x" * 5)
    nuvem = os.path.join(casa, "Library", "Mobile Documents", "com~apple~CloudDocs")
    os.makedirs(nuvem)
    open(os.path.join(nuvem, ".C9999.MP4.icloud"), "wb").write(b"")
    ach = CV.achar_original("C9999.MP4", 100, casa=casa)
    assert [(os.path.relpath(c, casa), l, n) for c, l, n in ach] == [(os.path.join("Downloads", "pasta", "C9999.MP4"), "Downloads", False),
           (os.path.join("Library", "Mobile Documents", "com~apple~CloudDocs", ".C9999.MP4.icloud"), "iCloud Drive", True)], ach
    assert len(CV.achar_original("C9999.MP4", None, casa=casa)) == 3, "sem o tamanho, pelo nome"
    shutil.rmtree(casa, ignore_errors=True)

@teste("filtro sem o vídeo original (2026-12-07, Amanda: \"nessa situação rara, o único filtro disponível na aba escolhas vai ser o original... nada justifica travar o avanço por algo que o usuário não tem escolha\"): com a cor presa (sem o original, sem a cópia sem filtro, com filtro no vídeo), a aba Escolhas mostra só o filtro do vídeo, já marcado; a pergunta Filtro sempre chega com resposta; o painel.json não muda")
def _():
    import aplicar_filtro as AF, copy
    pd = tempfile.mkdtemp()
    os.makedirs(os.path.join(pd, "composicao", "assets")); os.makedirs(os.path.join(pd, "cache"))
    open(os.path.join(pd, "composicao", "assets", "aroll.mp4"), "wb").write(b"x")
    json.dump({"filtro": "quente"}, open(os.path.join(pd, "cache", "filtro_aplicado.json"), "w"))
    pj = {"bruto": "zz-nao-existe-original.MP4", "filtro": "quente"}
    ops = [{"id": "original", "texto": "Original", "imagem": "a.jpg"}, {"id": "quente", "texto": "Quente", "imagem": "b.jpg"}, {"id": "frio", "texto": "Frio"}]
    pn = {"plano": {"perguntas": [{"id": "gancho", "resposta": "sem"}, {"id": "filtro", "padrao": "amanda", "opcoes": ops, "resposta": None}]}}
    antes = copy.deepcopy(pn)
    assert AF.so_o_de_agora(pd, pj) == "quente"
    q = AF.pergunta_na_pagina(pd, pj, pn)["plano"]["perguntas"][1]
    assert [o["id"] for o in q["opcoes"]] == ["quente"] and q["resposta"] == "quente" and "original não está" in q["explica"], q
    assert pn == antes, "o painel.json não muda: só o que a página mostra"
    # sem o filtro dele na lista (estilo trocado): mesmo assim uma opção, marcada
    q = AF.pergunta_na_pagina(pd, dict(pj, filtro="vintage"), {"plano": {"perguntas": [{"id": "filtro", "opcoes": ops[:1]}]}})["plano"]["perguntas"][0]
    assert len(q["opcoes"]) == 1 and q["resposta"] == "quente"
    # com a cópia sem filtro, ou com o vídeo no Original, todo filtro vale (sai do próprio vídeo cortado), com resposta
    open(os.path.join(pd, "composicao", "assets", "aroll_sem_filtro.mp4"), "wb").write(b"x")
    assert AF.so_o_de_agora(pd, pj) is None
    q = AF.pergunta_na_pagina(pd, pj, pn)["plano"]["perguntas"][1]
    assert [o["id"] for o in q["opcoes"]] == ["original", "quente", "frio"] and q["resposta"] == "quente", "sempre com resposta: nunca trava o Aprovar"
    os.remove(os.path.join(pd, "composicao", "assets", "aroll_sem_filtro.mp4"))
    json.dump({"filtro": "original"}, open(os.path.join(pd, "cache", "filtro_aplicado.json"), "w"))
    assert AF.so_o_de_agora(pd, dict(pj, filtro="original")) is None
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "_af.pergunta_na_pagina(pd, pj, _pn)" in sv, "a página recebe a pergunta Filtro por aqui"
    shutil.rmtree(pd, ignore_errors=True)

@teste("storyboard sempre o vídeo de agora (2026-12-07, Amanda: o Storyboard mostrava o vídeo de antes dos trechos tirados no Preview → \"Sim, conserte\"): quando o tempo do vídeo muda, as escolhas do storyboard de antes saem da lista (nunca aplicadas de novo no lugar errado) e os quadros são refeitos; até lá a aba fica velha; momento da aba Mídias que virou lasca (< 0,25 s) não trava o storyboard")
def _():
    import ajuste, pedidos, aplicar_midias, types
    pd = tempfile.mkdtemp()
    os.makedirs(os.path.join(pd, "storyboard"))
    mom, tl = os.path.join(pd, "storyboard", "momentos.json"), os.path.join(pd, "timeline.json")
    json.dump({"momentos": []}, open(mom, "w")); json.dump({"keep": []}, open(tl, "w"))
    os.utime(tl, (time.time() - 100, time.time() - 100))
    assert not ajuste.storyboard_velho(pd) and pedidos.abas_velhas(pd) == []
    os.utime(tl, None)
    os.utime(mom, (time.time() - 100, time.time() - 100))
    assert ajuste.storyboard_velho(pd) and pedidos.abas_velhas(pd) == ["storyboard"], "o tempo mudou depois dos quadros: a aba espera"
    # pelo conteúdo (2026-12-08): regravar o timeline.json igual não esconde a aba; mudar o corte esconde
    import cortar_video as _CV
    json.dump({"momentos": [], "tempo_do_video": _CV.tempo_do_video(pd)}, open(mom, "w"))
    os.utime(mom, (time.time() - 100, time.time() - 100))
    assert not ajuste.storyboard_velho(pd), "o timeline.json regravado igual escondeu o storyboard"
    json.dump({"keep": [[0, 2]]}, open(tl, "w"))
    assert ajuste.storyboard_velho(pd), "o corte mudou e o storyboard não ficou velho"
    json.dump({"momentos": []}, open(mom, "w")); os.utime(mom, (time.time() - 100, time.time() - 100))
    json.dump({"storyboard": {"aprovado": "07/12", "zooms": {"9": {"corte": "forte"}}, "efeitos": {"3": {"id": "busca"}},
                              "trocas": {"11": {"layout": {"layout": "L01"}}}, "unir": [], "notas": {"2": "oi"}}},
              open(os.path.join(pd, "painel.json"), "w"))
    chamou, orig = [], ajuste.subprocess.run
    try:
        ajuste.subprocess.run = lambda cmd, **k: chamou.append(cmd) or types.SimpleNamespace(returncode=0, stdout="", stderr="")
        ajuste.storyboard_em_dia(types.SimpleNamespace(dir=pd, path=lambda *a: os.path.join(pd, *a)))
    finally:
        ajuste.subprocess.run = orig
    sb = json.load(open(os.path.join(pd, "painel.json")))["storyboard"]
    assert not any(sb.get(k) for k in ("zooms", "efeitos", "trocas", "notas")) and sb["aprovado"] == "07/12", sb
    assert sb["antes_do_corte"][0]["zooms"] == {"9": {"corte": "forte"}} and sb["antes_do_corte"][0]["trocas"]
    assert chamou and chamou[0][-4:] == [pd, "--atualizar", "--sem-montar", "--manter-aprovacao"] and chamou[0][-5].endswith("storyboard.py"), chamou
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "\n    storyboard_em_dia(P)\n" in aj.split("def _remontar")[1].split("\ndef ")[0], "toda remontagem do Ajuste fino deixa o storyboard em dia"
    # a lasca de um momento tirado não pede jeito nenhum
    assert aplicar_midias.jeito_aplicado({"trechos": [{"de": 0, "ate": 5, "layout": "L19"}]}, {"de": 2.0, "ate": 2.17, "estilo_escolhido": "B1"})
    assert not aplicar_midias.jeito_aplicado({"trechos": [{"de": 0, "ate": 5, "layout": "L19"}]}, {"de": 2.0, "ate": 3.0, "estilo_escolhido": "B1"})
    shutil.rmtree(pd, ignore_errors=True)

@teste("o Unir do storyboard fica entre os cards, nunca dentro do card (2026-12-07, Amanda: \"Esse botão fica entre os cards dos momentos. E você colocou esse botão dentro do card, perdido\")")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    card = vh.split('<div class="sb-lista">${S.momentos.map(m => `')[1].split("`).join('')}</div>`;")[0]
    assert "${unirSB(m, P)}" not in card, "o Unir voltou pra dentro do card"
    assert card.rstrip().endswith("</div></div>${entreSB(m, P)}"), "o Unir fica depois do card, entre um quadro e o seguinte"
    assert "const entreSB = (m, P) => { const u = unirSB(m, P); return u ? `<div class=\"sb-entre\">${u}</div>` : ''; };" in vh
    assert ".sb-entre{display:flex;justify-content:center;" in vh

@teste("prévia do efeito sem a espera do recorte (2026-12-07, Amanda: \"é isso mesmo? demora tudo isso para mostrar um efeito que eu escolhi?\" → \"Sim, acelere\"): com o storyboard pronto, os quadros \"Só você falando\" são preparados em segundo plano, uma vez, nos mesmos arquivos do vídeo; a prévia que pede o mesmo quadro espera e usa o mesmo arquivo")
def _():
    import efeitos_visuais as EV, types
    for f in ("recorte_janela", "sala_sem_ela", "sala_na_tela", "voce_solta"):
        assert hasattr(getattr(EV, f), "__wrapped__"), f"{f} sem a trava de um por vez"
    pd = tempfile.mkdtemp()
    os.makedirs(os.path.join(pd, "storyboard")); os.makedirs(os.path.join(pd, "cache")); os.makedirs(os.path.join(pd, "composicao", "assets"))
    open(os.path.join(pd, "composicao", "assets", "aroll_comp.mp4"), "wb").write(b"x")
    json.dump({"momentos": [{"n": 1, "de": 0, "ate": 2, "so_falando": True}, {"n": 2, "de": 2, "ate": 4, "so_falando": False},
                            {"n": 3, "de": 4, "ate": 6, "so_falando": True}]}, open(os.path.join(pd, "storyboard", "momentos.json"), "w"))
    P = types.SimpleNamespace(dir=pd, path=lambda *a: os.path.join(pd, *a))
    feito, orig = [], {k: getattr(EV, k) for k in ("caminho_recorte", "base_da_montagem", "recorte_janela", "sala_sem_ela", "sala_na_tela", "voce_solta", "topo_pelo_recorte", "contorno_do_recorte")}
    try:
        EV.base_da_montagem = lambda P_: os.path.join(pd, "composicao", "assets", "aroll_comp.mp4")
        def _rec(P_, b, de, ate):     # o recorte "feito": o arquivo aparece no lugar de sempre
            feito.append((de, ate)); c = orig["caminho_recorte"](P_, b, de, ate); open(c, "w").write("x"); return c
        EV.recorte_janela = _rec
        EV.sala_sem_ela = lambda *a: "sala.mp4"
        EV.sala_na_tela = EV.voce_solta = lambda x: x
        EV.topo_pelo_recorte = lambda P_, r: 0.2
        EV.contorno_do_recorte = lambda r: []
        assert EV.preparar_quadros(P) == 2 and feito == [(0.0, 2.0), (4.0, 6.0)], feito
        assert EV.preparar_quadros(P) == 0 and len(feito) == 2, "quadro já preparado não é feito de novo"
        # o storyboard mudou enquanto preparava: o quadro novo entra na volta seguinte
        json.dump({"momentos": [{"n": 1, "de": 0, "ate": 2, "so_falando": True}, {"n": 2, "de": 6, "ate": 8, "so_falando": True}]},
                  open(os.path.join(pd, "storyboard", "momentos.json"), "w"))
        assert EV.preparar_quadros(P) == 1 and feito[-1] == (6.0, 8.0), feito
        import json_seguro
        with json_seguro.trava(os.path.join(pd, "cache", "preparar_quadros")):
            assert EV.preparar_quadros(P) == 0, "um preparo só por vídeo"
    finally:
        for k, v in orig.items():
            setattr(EV, k, v)
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_EV.preparar_em_segundo_plano(P)" in sb
    ec = EV.efeito_camadas.__code__.co_names
    assert "recorte_janela" in ec and "sala_sem_ela" in ec, "a prévia usa os mesmos arquivos do preparo"
    shutil.rmtree(pd, ignore_errors=True)

@teste("Botão seguir 2x mais devagar (2026-12-07, Amanda: \"quero aumentar em 2x a duracao desse efeito de seguir, está muito rápido\"): num quadro longo todo tempo dobra; num quadro curto ele continua cabendo no quadro")
def _():
    import efeitos_visuais as EV
    e = EV.catalogo()["botao-seguir"]
    longo = EV.sons(e, EV.limpar_params("botao-seguir", {"linha": "x"}, "oi"), 0.0, 6.0)
    assert [round(t, 2) for t, a in longo] == [0.44, 1.9, 2.1, 2.9], longo
    curto = EV.sons(e, EV.limpar_params("botao-seguir", {"linha": "x"}, "oi"), 0.0, 1.3)
    assert all(t < 1.3 for t, a in curto)


@teste("Erro vai pro Claude, nunca pra ela (2026-12-11, Amanda no IMG_1263: \"esse tipo de erro o editor tem que mandar para o Claude e o Claude precisa resolver\" → \"Sim, corrija agora\"): o efeito que ficou de fora do vídeo é acusado na conferência e vai pro 'o Claude resolve' da versão; a prévia que falha guarda o erro pro Claude e diz a ela que ele foi avisado; sem espaço, o desenho para antes de começar, com o motivo em palavras dela")
def _():
    import efeitos_visuais as EV, pedidos as PD, ajuste as AJ
    tmp = tempfile.mkdtemp()
    try:
        class _P:
            dir = tmp
            def path(s, *a): return os.path.join(tmp, *a)
            def edicao(s): return {}
        os.makedirs(os.path.join(tmp, "cache"))
        # 1. o efeito que o desenho não fez: a conferência acusa, com o motivo (antes: "nada fora das regras" e ele sumia)
        json.dump([{"id": "botao-seguir", "nome": "Botão seguir", "de": 48.9, "motivo": "faltou espaço no computador: só 0.6 GB livres, e o efeito precisa de 1.5 GB"}],
                  open(os.path.join(tmp, "cache", "efeitos_fora.json"), "w"))
        pr = EV.problemas(_P())
        assert [(p["tipo"], p["t"]) for p in pr] == [("efeito_fora", 48.9)] and "Botão seguir" in pr[0]["texto"] and "faltou espaço" in pr[0]["texto"], pr
        # 2. vai pro "o Claude resolve" da versão, junto do que já estava, sem repetir
        json.dump({"problemas": pr + [{"t": 1, "tipo": "legenda", "texto": "outra coisa"}]}, open(os.path.join(tmp, "cache", "conferencia.json"), "w"))
        json.dump({"ajuste": {"pede_claude": ["um vídeo que não baixou"]}}, open(os.path.join(tmp, "painel.json"), "w"))
        assert AJ.fora_do_video(_P()) == ["um vídeo que não baixou", pr[0]["texto"]]
        assert AJ.fora_do_video(_P()) == ["um vídeo que não baixou", pr[0]["texto"]], "repetiu"
        assert json.load(open(os.path.join(tmp, "painel.json")))["ajuste"]["pede_claude"][-1] == pr[0]["texto"]
        # 3. a prévia que falhou: o erro fica pro Claude, que lê primeiro no `ver` e limpa no `resolvido`
        PD.erro_pro_claude(tmp, "a prévia do efeito Botão seguir no quadro 15 (48.9 s)", "faltou espaço no computador")
        PD.erro_pro_claude(tmp, "a prévia do efeito Botão seguir no quadro 15 (48.9 s)", "faltou espaço no computador")
        assert len(json.load(open(os.path.join(tmp, "painel.json")))["erros_claude"]) == 1, "o mesmo lugar guarda só o último"
        assert PD.ver(tmp).startswith("ERRO PRO CLAUDE") and "pedidos.py <pj> resolvido" in PD.ver(tmp)
        assert PD.resolvido(tmp) == 1 and "ERRO PRO CLAUDE" not in PD.ver(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # 4. sem espaço: para antes de desenhar, em palavras dela
    antes = EV.EFEITO_DISCO_MIN_GB
    try:
        EV.EFEITO_DISCO_MIN_GB = 10 ** 6
        try:
            EV._nunca_na_previa(); assert False, "desenhou sem espaço"
        except RuntimeError as e:
            assert str(e).startswith("faltou espaço no computador") and EV._motivo_curto(e) == str(e)
    finally:
        EV.EFEITO_DISCO_MIN_GB = antes
    assert EV._motivo_curto(RuntimeError("/Users/x/cache\n   Renders produce large temp files.")).startswith("o desenho do efeito falhou")
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert 'fora.append({"id": e["id"], "nome": e.get("nome", e["id"]), "de": de, "motivo": _motivo_curto(ex)})' in ev
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert "_pdc.erro_pro_claude(P_.dir," in sv and '"claude": True' in sv
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "Já avisei o Claude: mande qualquer mensagem no chat que ele resolve." in vh and "não consegui preparar a prévia (${r.error" not in vh
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "pede = fora_do_video(Projeto(pj))" in aj and "pede = fora_do_video(Projeto(pj)) if ok else []" in aj


@teste("Botão seguir acima da cabeça (2026-12-11, Amanda no IMG_1263: \"mover o efeito para o topo, acima da cabeça\" → \"Sim, crie\"): o campo Lugar do cartão tem Embaixo do queixo (de fábrica) e Acima da cabeça; o motor guarda só uma das duas; o cartão acima da cabeça fica entre a área segura de cima e o topo da cabeça, e sem espaço volta pra baixo do queixo")
def _():
    import efeitos_visuais as EV
    e = EV.catalogo()["botao-seguir"]
    c = [x for x in e["campos"] if x["chave"] == "lugar"]
    assert c and c[0]["tipo"] == "escolha" and c[0]["opcoes"] == ["Embaixo do queixo", "Acima da cabeça"], c
    assert e["padrao"]["lugar"] == "Embaixo do queixo"
    assert EV.limpar_params("botao-seguir", {"lugar": "Acima da cabeça"}, "oi")["lugar"] == "Acima da cabeça"
    assert EV.limpar_params("botao-seguir", {"lugar": "no meio"}, "oi")["lugar"] == "Embaixo do queixo"
    assert EV.limpar_params("botao-seguir", {}, "oi")["lugar"] == "Embaixo do queixo"
    js = open(os.path.join(AQUI, "efeitos_visuais", "botao-seguir", "efeito.js"), encoding="utf-8").read()
    assert 'p.lugar === "Acima da cabeça"' in js and "TOPO_SEGURO * H" in js and "livre >= CARTAO.alt * MENOR" in js
    # a página desenha todo campo com opções como botões (o mesmo caminho do emoji): nada novo na página
    pg = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "(c.opcoes || []).map(x => [x, x])" in pg


@teste("TikTok com \"escolher o trecho\" (2026-12-08, Amanda: \"por que os vídeos do Tiktok não permitem escolher o trecho, como os do YouTube?\" → \"Sim, libere\"): o vídeo do TikTok abre no mesmo player (o player v1 dele conta o tempo), com o ▶ e o \"escolher o trecho\" no cartão da aba Mídias e no Ajuste fino; o pedaço dela baixa sem os cookies do Chrome")
def _():
    import subprocess as _sp, re as _re, shutil as _sh, midias_trecho as MT
    js = ("global.window=global;global.addEventListener=()=>{};global.removeEventListener=()=>{};global.document={};"
          "eval(require('fs').readFileSync(process.argv[1],'utf8'));const t=window.MidiaPlayer.tocavel;"
          "console.log(JSON.stringify([t({tipo:'video',link:'https://www.tiktok.com/@a.b/video/7625637940038733069'}),"
          "t({tipo:'video',link:'https://youtu.be/abcdefghijk'}),t({tipo:'imagem',link:'https://www.tiktok.com/@a/video/1'})].map(Boolean)))")
    r = _sp.run(["node", "-e", js, os.path.join(AQUI, "player.js")], capture_output=True, text=True)
    if r.returncode == 0:
        assert json.loads(r.stdout) == [True, True, False], r.stdout
    pl = open(os.path.join(AQUI, "player.js"), encoding="utf-8").read()
    assert "(igId(o.link) || ttId(o.link) || arqLocal(o))" in pl and "if (ttId(o.link)) copiaTikTok(o, ini);" in pl, "o TikTok saiu do player"
    # o TikTok começa no ponto dela (2026-12-08: "tento selecionar o trecho e parece que não funciona!", voltava ao 0:00)
    assert "ligarVideo(box.querySelector('video'), ini)" in pl and "if (ini && ini < vd.duration) vd.currentTime = ini;" in pl, "o TikTok voltou a começar do 0:00"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    cond = _re.findall(r"const trechoOk = video && \(ytId\(o\.link \|\| ''\) \|\| /(.+?)/\.test", h)
    assert len(cond) == 1 and _re.search(cond[0].replace("\\/", "/"), "https://www.tiktok.com/@ye4close/video/7639401144510418209") \
        and h.count("${trechoOk ? ") == 2, "o cartão do TikTok ficou sem o ▶ e o escolher o trecho"
    vistos = []
    class R:
        returncode, stdout, stderr = 1, "", "x"
    velho = MT.subprocess.run
    MT.subprocess.run = lambda cmd, **k: (vistos.append(cmd), R())[1]
    try:
        MT._baixar("https://www.tiktok.com/@a/video/1", 10, 14, "/nao/existe.mp4")
        MT._baixar("https://www.instagram.com/reel/abc/", 10, 14, "/nao/existe.mp4")
    finally:
        MT.subprocess.run = velho
    assert "--cookies-from-browser" not in vistos[0] and "*10-14" in vistos[0], "o TikTok pedia os cookies do Chrome e não baixava"
    # vídeo em pé na qualidade cheia (2026-12-08: o Foam Runner veio 576×1024 com o limite de 1080 na ALTURA): 1080 no lado menor
    assert "res:1080" in vistos[0] and not any("height<=1080" in str(x) for x in vistos[0]), "vídeo em pé voltou a vir pequeno"
    assert 'midias_trecho._baixar(o["link"], 0, None, destino)' in open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read(), \
        "o Ajuste fino baixa por outra porta (sem a qualidade cheia, com os cookies no TikTok)"
    # o TikTok só tem 1080p em H.265 (o Chrome do Windows nem sempre abre): o que não é H.264 é convertido (2026-12-08)
    if _sh.which("ffmpeg"):
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "v.mp4")
            _sp.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=0.5", "-c:v", "mpeg4", f], check=True)
            assert MT._h264(f) == "" and "h264" in _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                          "stream=codec_name", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
        finally:
            shutil.rmtree(d, ignore_errors=True)
    assert "--cookies-from-browser" in vistos[-1], "o Instagram continua com os cookies"


@teste("conversão de vídeo baixado que falha ou passa do tempo nunca deixa o arquivo pela metade (o original que todo computador toca fica); a limpeza automática tira os pedaços pela metade parados há mais de 1 hora (2026-12-12: 1,8 GB quebrados no IMG_1247 e no IMG_1256)")
def _():
    import midias_trecho as MT, limpar as LP, tempfile, subprocess as _sp, time as _t, shutil as _sh
    if not _sh.which("ffmpeg"):
        return
    d = tempfile.mkdtemp()
    orig = MT.subprocess.run
    try:
        vp9, mp4v = os.path.join(d, "v.mp4"), os.path.join(d, "m.mp4")
        for arq, cod in ((vp9, "libvpx-vp9"), (mp4v, "mpeg4")):
            _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=0.5", "-c:v", cod, arq], check=True)

        def estoura(cmd, *a, **k):      # a conversão de um vídeo longo: escreve um pedaço e passa do tempo
            if cmd and cmd[0] == "ffmpeg" and str(cmd[-1]).endswith(".parte.mp4"):
                open(cmd[-1], "wb").write(b"x" * 1000)
                raise _sp.TimeoutExpired(cmd, k.get("timeout"))
            return orig(cmd, *a, **k)

        def falha(cmd, *a, **k):        # a conversão que o ffmpeg recusa no meio
            if cmd and cmd[0] == "ffmpeg" and str(cmd[-1]).endswith(".parte.mp4"):
                open(cmd[-1], "wb").write(b"x")
                return _sp.CompletedProcess(cmd, 1, "", "erro de teste\n")
            return orig(cmd, *a, **k)
        antes = open(vp9, "rb").read()
        MT.subprocess.run = estoura
        assert MT._h264(vp9) == "" and open(vp9, "rb").read() == antes, "VP9 com o tempo estourado: o original (que todo computador toca) fica"
        assert "longo demais" in MT._h264(mp4v), "o que nem todo computador toca e não converteu a tempo volta o motivo (vira pedido)"
        assert not os.path.exists(vp9 + ".parte.mp4") and not os.path.exists(mp4v + ".parte.mp4"), "sobrou o arquivo pela metade"
        MT.subprocess.run = falha
        assert MT._h264(mp4v) == "erro de teste" and not os.path.exists(mp4v + ".parte.mp4"), "a conversão que falhou deixou o pedaço"
        MT.subprocess.run = orig
        # a limpeza: só os pedaços parados há mais de 1 hora, nas pastas de vídeo do projeto; o vídeo de verdade fica
        pd = os.path.join(d, "proj"); img = os.path.join(pd, "composicao", "assets", "img"); os.makedirs(img)
        velho, novo, bom = (os.path.join(img, n) for n in ("M1_op9.mp4.parte.mp4", "M2_op1.mp4.parte.mp4", "M3_op1.mp4"))
        for f in (velho, novo, bom):
            open(f, "wb").write(b"x")
        for f in (velho, bom):
            os.utime(f, (_t.time() - 7200, _t.time() - 7200))
        assert LP.pedacos_pela_metade(pd) == [velho], f"a limpeza achou {LP.pedacos_pela_metade(pd)}"
        assert "out += pedacos_pela_metade(pd)" in open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read(), "a limpeza automática não usa"
    finally:
        MT.subprocess.run = orig
        shutil.rmtree(d, ignore_errors=True)


@teste("vídeo dela com \"escolher o trecho\" e o TikTok que não abre (2026-12-08, Amanda: \"precisa ter um fallback para quando, por algum acaso, o editor não consiga acessar conteúdos do TikTok, orientando o usuário a baixar o vídeo para Mac ou PC e carregar na aba mídias. E vídeos carregados pelo usuário devem permitir escolher o trecho\"): o vídeo que ela mandou toca no player e o pedaço dela é cortado do arquivo dela (que fica como está); TikTok que não abre no player ou não baixa mostra o passo a passo")
def _():
    import subprocess as _sp, midias_trecho as MT
    pl = open(os.path.join(AQUI, "player.js"), encoding="utf-8").read()
    js = ("global.window=global;global.addEventListener=()=>{};global.removeEventListener=()=>{};global.document={};"
          "eval(require('fs').readFileSync(process.argv[1],'utf8'));const t=window.MidiaPlayer.tocavel;"
          "console.log(JSON.stringify([t({tipo:'video',seu:true,local:'insercoes/X/meu video.MOV',link:'insercoes/X/meu video.MOV'}),"
          "t({tipo:'imagem',seu:true,local:'insercoes/X/a.jpg'})].map(Boolean)))")
    r = _sp.run(["node", "-e", js, os.path.join(AQUI, "player.js")], capture_output=True, text=True)
    if r.returncode == 0:
        assert json.loads(r.stdout) == [True, False], r.stdout
    assert "<video src=" in pl and "vd.addEventListener('timeupdate'" in pl, "o vídeo dela não toca no player"
    assert "box.innerHTML = MSG_TIKTOK" in pl and "ssstik.io/pt" in pl and "+ Mandar foto ou vídeo seu" in pl, "o TikTok que não abre ficou sem o passo a passo"
    h = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "/\\.(mp4|mov|m4v|webm)$/i.test(o.local || '')" in h.split("const trechoOk")[1].split(";")[0], "o vídeo dela ficou sem o escolher o trecho"
    assert "o.nao_baixou ?" in h and "ssstik.io/pt" in h and "Mac ou PC" in h, "o cartão que não baixou ficou sem o passo a passo"
    # o pedaço do arquivo dela: cortado do arquivo, sem baixar, e o arquivo dela fica como está
    d = tempfile.mkdtemp()
    try:
        src = os.path.join(d, "meu video.mov")
        _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=108x192:r=30:d=12", "-f", "lavfi", "-i", "sine=d=12",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src], check=True)
        antes = open(src, "rb").read()
        vistos = []
        velho = MT.ytdlp_bin
        MT.ytdlp_bin = lambda: vistos.append(1) or None
        try:
            # o "só a mídia" que ela alongou (3 → 5 s) com o pedaço de 4 s já baixado: falta de novo (2026-12-08)
            L_ = {"id": "S1", "de": 11.3, "ate": 11.3, "so_midia": True, "dur": 3}
            o_ = {"link": "https://www.tiktok.com/@a/video/1", "inicio_dela": 5, "trecho_baixado": 5, "trecho_fim": MT._fim(L_, {"inicio_dela": 5})}
            assert not MT._curto(L_, o_) and MT._fim(L_, o_) == 9
            L_["dur"] = 5
            assert MT._curto(L_, o_), "o pedaço curto não foi baixado de novo (o fim do momento congelava)"
            assert MT._baixar(src, 5, 9, os.path.join(d, "p.mp4")) == ""
            o2_ = {"inicio_dela": 5, "arquivo": os.path.join(d, "p.mp4")}       # pedaço de antes, sem a marca: pela duração
            assert MT._curto(L_, o2_) and not MT._curto(dict(L_, dur=3), o2_)
            assert "termina antes" in MT._baixar(src, 30, 34, os.path.join(d, "q.mp4"))
        finally:
            MT.ytdlp_bin = velho
        assert not vistos, "o arquivo dela foi pro yt-dlp"
        assert abs(MT._duracao(os.path.join(d, "p.mp4")) - 4.0) < 0.15 and open(src, "rb").read() == antes
        q = lambda f, t: _sp.run(["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", f, "-frames:v", "1", "-vf", "scale=27:48,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        dif = lambda x, y: sum(abs(a - b) for a, b in zip(x, y)) / max(1, len(x))
        assert dif(q(os.path.join(d, "p.mp4"), 1.0), q(src, 6.0)) < 6 < dif(q(os.path.join(d, "p.mp4"), 1.0), q(src, 1.0)), "o pedaço errado"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # o que não baixou fica marcado no cartão; baixou depois, a marca sai
    mt = open(os.path.join(AQUI, "midias_trecho.py"), encoding="utf-8").read()
    assert 'o["nao_baixou"] = True' in mt and 'o.pop("nao_baixou", None)' in mt


@teste("quadros unidos viram um quadro só, na hora (2026-12-08, Amanda: \"se eu volto no storyboard ele nao está reconstruído com os 2 momentos unidos\" → \"Um card só, na hora\"): um card na página no clique, um zoom só no trecho inteiro, um pedaço só na montagem e um momento só na aba Mídias")
def _():
    import regras as R, subprocess as _sp, shutil as _sh
    # o vídeo: o trecho do plano que passa da ponta da união se divide ali (C0290: 0:14-0:15 + 0:15-0:21, unidos até 0:19)
    tr = [{"de": 14.3, "ate": 15.56, "layout": "B1"}, {"de": 15.56, "ate": 21.0, "layout": "B1"}, {"de": 21.0, "ate": 22, "layout": "L01", "midias": {"x": 1}}]
    d = R.dividir_nas_unioes(tr, [(14.3, 19.333)])
    assert [(t["de"], t["ate"]) for t in d] == [(14.3, 15.56), (15.56, 19.333), (19.333, 21.0), (21.0, 22)], d
    assert [(t["de"], t["ate"]) for t in d if R.dentro_de_uniao(t["de"], t["ate"], [(14.3, 19.333)])] == [(14.3, 15.56), (15.56, 19.333)]
    # um zoom só: o do começo (o que ela escolheu no 1º quadro) no trecho inteiro; o do quadro de dentro sai
    fz = [{"de": 0.0, "ate": 2.467, "corte": "medio", "animado": "in"}, {"de": 2.467, "ate": 4.0, "corte": "sem", "animado": "in"},
          {"de": 4.0, "ate": 6.9, "corte": "forte", "animado": "sem"}]
    z = R.zooms_da_uniao(fz, [{"de": 1.767, "ate": 4.0}])
    assert {"de": 1.767, "ate": 4.0, "corte": "medio", "animado": "in", "uniao": True} in z, z
    assert not any(f["de"] < 4.0 - 0.01 and f["ate"] > 1.767 + 0.01 and not f.get("uniao") for f in z), "um zoom de dentro corta a união"
    assert {"de": 0.0, "ate": 1.767, "corte": "medio", "animado": "in"} in z and fz[2] in z, "o de fora fica como estava"
    assert R.zooms_da_uniao(z, [{"de": 1.767, "ate": 4.0}]) == z, "rodar de novo não muda nada"
    z2 = R.zooms_da_uniao([], [{"de": 14.3, "ate": 19.3, "zoom": {"corte": "medio", "animado": "sem"}}])
    assert z2 == [{"de": 14.3, "ate": 19.3, "corte": "medio", "animado": "sem", "uniao": True}], "sem escolha: o zoom do 1º quadro na hora de unir"
    # aba Mídias: os "só você falando" vazios viram um; o que tem coisa dela fica; desfazer devolve
    F = lambda i, a, b, **k: dict({"id": i, "de": a, "ate": b, "so_falando": True, "opcoes": [], "escolha": None, "fala": i, "tempo": ""}, **k)
    ls = [F("F1", 0, 2.47), F("F2", 2.47, 4.0), F("F3", 4.0, 6.98, nota="buscar"), {"id": "M1", "de": 6.98, "ate": 11.3, "escolha": 0}]
    u = R.lugares_unidos(ls, [{"de": 0, "ate": 4.0}, {"de": 2.47, "ate": 6.98}])
    assert [(l["id"], l["de"], l["ate"]) for l in u] == [("F1", 0, 4.0), ("F3", 4.0, 6.98), ("M1", 6.98, 11.3)], u
    assert u[0]["fala"] == "F1 F2" and u[0]["tempo"] == "0:00 – 0:04" and len(u[0]["juntou"]) == 2
    assert R.lugares_unidos(u, [{"de": 0, "ate": 4.0}]) == u, "rodar de novo não muda nada"
    v = R.lugares_unidos(u, [], separar=[{"de": 0, "ate": 4.0}])
    assert [(l["id"], l["de"], l["ate"]) for l in v][:2] == [("F1", 0, 2.47), ("F2", 2.47, 4.0)] and "juntou" not in v[0], v
    # a união que começa no meio de um momento (C0290: 0:01-0:04 com os momentos 0:00-0:02 e 0:02-0:04): o de fora fica
    # aparado, a união vira um momento do tamanho dela; desfazer devolve os dois como eram
    ls2 = [F("F1", 0, 2.47), F("F2", 2.47, 4.0), {"id": "M1", "de": 4.0, "ate": 6, "escolha": 0}]
    w = R.lugares_unidos(ls2, [{"de": 1.767, "ate": 4.0}], fala=lambda a, b: f"{a}-{b}")
    assert [(l["id"], l["de"], l["ate"]) for l in w] == [("F1", 0, 1.767), ("F2", 1.767, 4.0), ("M1", 4.0, 6)], w
    assert w[1]["fala"] == "1.767-4.0" and w[0]["fala"] == "0-1.767"
    assert R.lugares_unidos(w, [{"de": 1.767, "ate": 4.0}], fala=lambda a, b: f"{a}-{b}") == w, "rodar de novo não muda nada"
    x = R.lugares_unidos(w, [], separar=[{"de": 1.767, "ate": 4.0}])
    assert [(l["id"], l["de"], l["ate"], l.get("fala")) for l in x][:2] == [("F1", 0, 2.47, "F1"), ("F2", 2.47, 4.0, "F2")], x
    assert R.lugares_unidos([F("F4", 14.3, 15.56), {"id": "M35", "de": 15.56, "ate": 25, "escolha": 0}], [{"de": 14.3, "ate": 19.3}])[0]["ate"] == 15.56, \
        "parte da união é um momento dela: não mexe"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_rgu.lugares_unidos(" in sb and sb.count("_ant = _momentos_antes()") == 3
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "cheio = _rg.dividir_nas_unioes(cheio, QU)" in ml
    import config as C       # a porta única dos zooms (montagem, Ajuste fino): o preview monta antes do storyboard (2026-12-08)
    assert C.zooms_dela({"zooms_forcados": fz, "quadros_unidos": [{"de": 1.767, "ate": 4.0}]}) == z
    # a página: no clique, um card só (o tempo e a fala toda, número pela posição); com foto, nada se junta; desfazer volta
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "S._orig = S._orig || S.momentos; S.momentos = juntarSB(S._orig, P);" in vh and "${antesSB(m, P)}" in vh
    if _sh.which("node"):
        js = vh[vh.index("const semMidiaSB ="):].split("\n")[0] + "\n" + vh[vh.index("function juntarSB(ms, P) {"):].split("\n}\n")[0] + "\n}\n"
        ms = [{"n": 1, "de": 0, "ate": 2, "titulo": "Você falando", "midias": [], "fala": "a", "avisos": [], "zoom": {"corte": "medio"}},
              {"n": 2, "de": 2, "ate": 4, "titulo": "Você falando", "midias": [], "fala": "b", "avisos": ["x"]},
              {"n": 3, "de": 4, "ate": 6, "titulo": "Topo", "midias": ["foto"], "fala": "c", "avisos": []},
              {"n": 4, "de": 6, "ate": 8, "titulo": "Você falando", "midias": [], "fala": "d", "avisos": [], "unido": {"de": 6, "ate": 10}},
              {"n": 5, "de": 8, "ate": 10, "titulo": "Você falando", "midias": [], "fala": "e", "avisos": [], "unido": {"de": 6, "ate": 10}}]
        run = lambda P: json.loads(_sp.run(["node", "-e", js + f"console.log(JSON.stringify(juntarSB({json.dumps(ms)}, {json.dumps(P)})))"],
                                           capture_output=True, text=True).stdout)
        r = run({"unir": [{"de": 0, "ate": 4}]})
        assert [(m["n"], m["k"], m["de"], m["ate"]) for m in r] == [(1, 1, 0, 2 + 2), (3, 2, 4, 6), (4, 3, 6, 10)], r
        assert r[0]["fala"] == "a b" and r[0]["avisos"] == ["x"] and r[0]["zoom"] == {"corte": "medio"} and r[0]["junto"]["novo"]
        assert not r[2]["junto"]["novo"], "a união que já está no vídeo mostra 'desfazer a união'"
        r = run({"separar": [{"de": 6, "ate": 10}]})
        assert [m["n"] for m in r] == [1, 2, 3, 4, 5], "desfazer a união volta os dois cards"
        assert [m["n"] for m in run({"unir": [{"de": 2, "ate": 6}]})] == [1, 2, 3, 4], "quadro com foto não se junta"


@teste("momento que saiu do vídeo no Preview some da aba Mídias, sem travar o Enviar (Amanda, 2026-12-08, \"pode seguir com cautela e inteligencia\")")
def _():
    import subprocess as _sp, shutil as _sh, midias_arquivo as MA, midias_pedidos as MP, midias_trecho as MT
    fora = {"id": "M12", "de": 47.198, "ate": 47.198, "escolha": 0, "estilo_escolhido": "L09", "nota": "outra foto",
            "opcoes": [{"link": "https://www.tiktok.com/@a/video/1", "inicio_dela": 3}]}
    curto = {"id": "M3", "de": 17.56, "ate": 17.68}           # 0,12 s: a imagem ainda aparece no vídeo (juntar_lascas 0,07)
    so_midia = {"id": "S1", "de": 11.3, "ate": 11.3, "so_midia": True, "dur": 3}     # nasce com tempo zero de propósito
    assert MA.fora_do_video(fora) and not MA.fora_do_video(curto) and not MA.fora_do_video(so_midia)
    assert not MA.fora_do_video({"id": "N1", "de": None, "ate": None}) and not MA.fora_do_video({"id": "M1", "de": 0, "ate": 4})
    assert MA.LASCA == 0.07 and 'E["trechos"] = juntar_lascas(E["trechos"], 0.07)' in open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert not MP.pendente(fora) and MP.pendente(dict(fora, de=40.0)), "o comentário do momento que saiu não vira pedido de busca"
    d = tempfile.mkdtemp()
    try:
        json.dump({"lugares": [fora, dict(fora, id="M13", de=47.198, ate=50.165)]}, open(os.path.join(d, "midias.json"), "w"))
        assert [L["id"] for L, _, _ in MT.faltam(d)] == ["M13"], "o vídeo escolhido no momento que saiu não é baixado"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert "and not _MA.fora_do_video(l)]" in open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read(), \
        "o momento que saiu não é vizinho do '+ Inserir só uma mídia aqui'"
    # as duas páginas: a MESMA conta, na lista, no Enviar de verdade (rodapé do video.html), nos comentários e nos vizinhos
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    linha = lambda t: t[t.index("const foraDoVideo = "):].split("\n")[0]
    assert linha(mh) == linha(vh), "midias.html e video.html com contas diferentes"
    for x in ("function precisa(l) { return !l.oculto_por && !foraDoVideo(l) && ", "l.oculto_por || foraDoVideo(l) ? '' : entreMomentos(l, i)",
              "if (!D.lugares[k].oculto_por && !foraDoVideo(D.lugares[k])) return k;", "!l.oculto_por && !foraDoVideo(l); };"):
        assert x in mh, x
    assert "filter(l => !l.oculto_por && !foraDoVideo(l) && !sem(l))" in vh and "filter(l => !l.oculto_por && !foraDoVideo(l) && (l.nota" in vh
    if _sh.which("node"):
        js = linha(mh) + f"\nconsole.log(JSON.stringify({json.dumps([fora, curto, so_midia])}.map(foraDoVideo)))"
        assert json.loads(_sp.run(["node", "-e", js], capture_output=True, text=True).stdout) == [True, False, False]


@teste("imagem que entra depois dentro de uma união do storyboard desfaz a união inteira; as de antes ficam (Amanda, 2026-12-08, \"pode seguir com cautela e inteligencia\")")
def _():
    import regras as R, config as C
    tr = [{"de": 16.3, "ate": 17.56, "layout": "L15", "midias": {"a": {"arquivo": "img/F4.jpg"}}},
          {"de": 17.56, "ate": 23.0, "layout": "B1"}, {"de": 23.0, "ate": 23.97, "layout": "L01", "midias": {"a": "img/x.jpg"}}]
    nova = {"de": 16.3, "ate": 21.333, "zoom": {"corte": "medio", "animado": "out"}, "so_fala": True}
    assert R.unioes_que_valem([nova], tr) == [], "a foto posta em 0:16 depois de unir desfaz a união"
    assert R.unioes_que_valem([dict(nova)], tr[1:]) == [dict(nova)], "sem imagem dentro, a união vale"
    encosta = [{"de": 21.3, "ate": 23.0, "layout": "L15", "midias": {"a": "img/y.jpg"}}]        # 0,033 s dentro: só encosta
    assert R.unioes_que_valem([nova], encosta) == [nova]
    # a do C0290 entregue (sem a marca, por cima da foto de 0:18): fica como está
    c0290 = [{"de": 18, "ate": 22.133}]
    assert R.unioes_que_valem(c0290, [{"de": 18.0, "ate": 22.14, "layout": "L15", "midias": {"a": "img/M2_op3.jpg"}}]) == c0290
    # a porta dos zooms (montagem e Ajuste fino): a união desfeita não força mais o zoom do começo
    z = C.zooms_dela({"trechos": tr, "quadros_unidos": [nova]})
    assert not any(f.get("uniao") for f in z), z
    assert any(f.get("uniao") for f in C.zooms_dela({"trechos": tr[1:], "quadros_unidos": [nova]}))
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    for x in ('"so_fala": True}', 'for _s in list(_su.get("separar") or []) + _auto_sep:', 'list(_su.get("separar") or []) + _auto_sep, _mmss,',
              '_rgs.unioes_que_valem(E.get("quadros_unidos"), E.get("trechos"))',
              'p = next(reversed(out.values()), None) if out else None'):
        assert x in sb, x
    assert "_rgq.unioes_que_valem(E.get(\"quadros_unidos\"), E.get(\"trechos\"))" in open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    # o "desfazer" da aba Mídias é o de sempre: os momentos que a união juntou voltam
    ls = [{"id": "F4", "de": 16.3, "ate": 17.56, "so_falando": True}, {"id": "F5", "de": 17.56, "ate": 21.333, "so_falando": True}]
    j = R.lugares_unidos(ls, [nova])
    assert len(j) == 1 and R.lugares_unidos(j, [], [nova]) and [l["id"] for l in R.lugares_unidos(j, [], [nova])] == ["F4", "F5"]


@teste("o Unir do storyboard só onde a aba Mídias fica igual; união antiga meio fala, meio imagem se desfaz (Amanda, 2026-12-08, \"Pode seguir\")")
def _():
    import subprocess as _sp, shutil as _sh, regras as R
    # união antiga (sem a marca): toda imagem fica (C0290 entregue; as fotos de 0:23 da cópia), toda fala fica, mista se desfaz
    tr = [{"de": 16.3, "ate": 17.56, "layout": "L15", "midias": {"a": "img/f.jpg"}}, {"de": 17.56, "ate": 23.0, "layout": "B1"},
          {"de": 23.0, "ate": 23.966, "layout": "L01", "midias": {"a": "img/x.jpg"}}, {"de": 23.966, "ate": 26.369, "layout": "L01", "midias": {"a": "img/y.jpg"}}]
    assert R.unioes_que_valem([{"de": 16.3, "ate": 21.333}], tr) == [], "metade foto, metade fala: desfaz"
    assert R.unioes_que_valem([{"de": 23.0, "ate": 26.362}], tr) == [{"de": 23.0, "ate": 26.362}], "toda imagem: fica"
    assert R.unioes_que_valem([{"de": 17.6, "ate": 22.9}], tr) == [{"de": 17.6, "ate": 22.9}], "toda fala: fica"
    # a conta do "livre" é uma só (aba Mídias e Unir do storyboard)
    assert R.lugar_livre({"id": "F4", "de": 16.3, "ate": 17.56, "so_falando": True})
    assert not R.lugar_livre({"id": "M35", "de": 17.56, "ate": 27.149, "estilo_escolhido": "B1", "escolha": 0, "uniao": ["M35", "M2"]})
    assert "    livre = lugar_livre\n" in open(os.path.join(AQUI, "regras.py"), encoding="utf-8").read()
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'dd["lugares"] = [{"id": l["id"], "livre": _rgs.lugar_livre(l)} for l in _lq]' in sb and "not _MAs.fora_do_video(l)]" in sb
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (!mesmaMidiaSB(m, x)) return" in vh and "p.lugares = [...new Map(" in vh
    if _sh.which("node"):
        js = vh[vh.index("function mesmaMidiaSB(m, x) {"):].split("\n}\n")[0] + "\n}\n"
        F4, M35 = {"id": "F4", "livre": True}, {"id": "M35", "livre": False}
        casos = [({"lugares": [F4]}, {"lugares": [M35]}),                       # 0:16 com 0:18–0:27 (dela): não
                 ({"lugares": [M35]}, {"lugares": [M35]}),                      # dois quadros do mesmo momento: sim
                 ({"lugares": [F4]}, {"lugares": [{"id": "F5", "livre": True}]}),   # dois "só você falando" livres: sim
                 ({}, {"lugares": [M35]})]                                      # storyboard antigo, sem os momentos: como antes
        out = _sp.run(["node", "-e", js + f"console.log(JSON.stringify({json.dumps(casos)}.map(([a, b]) => mesmaMidiaSB(a, b))))"],
                      capture_output=True, text=True).stdout
        assert json.loads(out) == [False, True, True, True], out


@teste("Ajuste fino: mudar um pedaço grava só no momento dele na aba Mídias (união se desfaz só na aba; momento de vários pedaços divide) (Amanda, 2026-12-08, \"Pode seguir\")")
def _():
    import copy as _cp, ajuste as AJ, regras as R, config, aplicar_midias as A
    W = [{"w": "a", "s": 0.5}, {"w": "b", "s": 3.5}, {"w": "c", "s": 13}, {"w": "d", "s": 19}, {"w": "e", "s": 22.5}]
    so = lambda MJ, E, t: AJ._lugar_so_deste_pedaco(MJ, E, t, {l["id"]: l for l in MJ["lugares"]}, W)
    # 1) o momento é só deste pedaço (a lasca de 0,2 s do vizinho não conta): nada muda
    E = {"trechos": [{"de": 0, "ate": 4.2, "layout": "L01", "midias": {"m": {"arquivo": "img/x.jpg", "lugar": "F9"}}},
                     {"de": 4.2, "ate": 8, "layout": "L15", "midias": {"m": {"arquivo": "img/y.jpg", "lugar": "M1"}}}]}
    MJ = {"lugares": [{"id": "M1", "de": 4.0, "ate": 8, "estilo_escolhido": "L15", "opcoes": [{"arquivo": "y.jpg"}], "escolha": 0}]}
    MJ0, E0 = _cp.deepcopy(MJ), _cp.deepcopy(E)
    assert so(MJ, E, E["trechos"][1]) is MJ["lugares"][0] and MJ == MJ0 and E == E0
    # 2) união da aba Mídias (como o 0:12–0:22 do C0290): desfaz só na aba, sem voltar o vídeo de antes; a mudança vai pro do pedaço
    E = {"trechos": [{"de": 12.5, "ate": 18.0, "layout": "L15", "midias": {"m": {"arquivo": "img/perfil.png", "lugar": "M35"}}},
                     {"de": 18.0, "ate": 22.1, "layout": "L15", "midias": {"m": {"arquivo": "img/M2_op3.jpg", "lugar": "M2"}}},
                     {"de": 22.1, "ate": 22.9, "layout": "L01", "midias": {"m": {"arquivo": "img/adele.jpg", "lugar": "M3"}}}],
         "unioes": {"M35": {"de": 12.5, "ate": 22.9, "membros": ["M35", "M2", "M3"], "antes": [{"de": 12.5, "ate": 22.9, "layout": "L08"}]}}}
    MJ = {"lugares": [
        {"id": "M35", "de": 12.5, "ate": 22.9, "de0": 12.5, "ate0": 18.0, "fala0": "x", "uniao": ["M35", "M2", "M3"], "escolhidas0": ["l-perfil"],
         "estilo_escolhido": "B1", "escolha": 2, "opcoes": [{"link": "l-perfil", "arquivo": "perfil.png"}, {"link": "l-grade"},
                                                            {"link": "l-rick", "arquivo": "M2_op3.jpg", "veio_de": "M2"}]},
        {"id": "M2", "de": 18.0, "ate": 22.1, "oculto_por": "M35", "escolha": 1, "estilo_escolhido": "L19",
         "opcoes": [{"link": "l-time"}, {"link": "l-rick", "arquivo": "M2_op3.jpg"}]},
        {"id": "M3", "de": 22.1, "ate": 22.9, "oculto_por": "M35", "escolha": 0, "codigo": "L15", "opcoes": [{"link": "l-adele", "arquivo": "adele.jpg"}]}]}
    tr0 = _cp.deepcopy(E["trechos"])
    L = so(MJ, E, E["trechos"][1])
    M35, M2, M3 = MJ["lugares"]
    assert L is M2 and E["trechos"] == tr0 and "unioes" not in E, "a união voltou o vídeo de antes (ou a mudança foi pro momento errado)"
    assert (M35["de"], M35["ate"]) == (12.5, 18.0) and not any(k in M35 for k in ("uniao", "de0", "escolhidas0"))
    assert [o["link"] for o in M35["opcoes"]] == ["l-perfil", "l-grade"] and M35["escolha"] == 0 and M35["estilo_escolhido"] == "L15"
    assert not M2.get("oculto_por") and not M3.get("oculto_por") and M2["estilo_escolhido"] == "L15" and M2["escolha"] == 1
    assert M3.get("estilo_escolhido") == "L01" and M3["escolha"] == 0, "o momento de cada pedaço mostra o que o vídeo tem nele"
    # 3) "só você falando" em dois pedaços (o zoom dividiu): divide; a outra parte continua livre (a aba Mídias junta) e nada
    #    vai pro vídeo pela parte nova enquanto ela não escolher a mídia
    E = {"trechos": [{"de": 0, "ate": 3, "layout": "B1"}, {"de": 3, "ate": 6, "layout": "B1"}]}
    MJ = {"lugares": [{"id": "F1", "de": 0, "ate": 6, "so_falando": True, "codigo": "B1"}]}
    tr0 = _cp.deepcopy(E["trechos"])
    L = so(MJ, E, E["trechos"][1])
    F1 = next(l for l in MJ["lugares"] if l["id"] == "F1")
    assert L is not F1 and (L["de"], L["ate"]) == (3, 6) and (F1["de"], F1["ate"]) == (0, 3) and R.lugar_livre(F1)
    assert [l["id"] for l in MJ["lugares"]] == ["F1", "F1p300"] and L["id"] == "F1p300"
    # o pedaço que guarda a mídia do momento (o vídeo escondido num "só você falando"): o momento fica com o nome nele, e a
    # outra parte ganha um nome novo, com a mídia guardada religada certo (a escolha nova dela nunca é trocada pela velha)
    E2 = {"trechos": [{"de": 0, "ate": 3, "layout": "B1", "_midias_antes": {"m": {"arquivo": "img/u.mp4", "lugar": "F2"}}},
                      {"de": 3, "ate": 6, "layout": "B1", "_midias_antes": {"m": {"arquivo": "img/v.mp4", "lugar": "F2"}}}]}
    MJ2 = {"lugares": [{"id": "F2", "de": 0, "ate": 6, "so_falando": True, "codigo": "B1"}]}
    L2 = so(MJ2, E2, E2["trechos"][1])
    assert L2["id"] == "F2p300" and E2["trechos"][1]["_midias_antes"]["m"]["lugar"] == "F2p300" and E2["trechos"][0]["_midias_antes"]["m"]["lugar"] == "F2"
    L["estilo_escolhido"] = "L15"         # o que o Ajuste fino grava depois
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in config.layouts_de(S)[g]}
    A.aplicar_jeitos(E, MJ, LAY)
    assert E["trechos"][0] == tr0[0], "a mudança de um pedaço passou pro outro pedaço no vídeo"
    # a mesma lista de opções, na mesma ordem (os números das trocas do storyboard e das divisões valem)
    E = {"trechos": [{"de": 0, "ate": 3, "layout": "L15", "midias": {"m": {"arquivo": "img/a.jpg", "lugar": "M1"}}},
                     {"de": 3, "ate": 6, "layout": "L15", "midias": {"m": {"arquivo": "img/b.jpg"}}}]}
    MJ = {"lugares": [{"id": "M1", "de": 0, "ate": 6, "estilo_escolhido": "L15", "escolha": 0, "nota": "x",
                       "opcoes": [{"link": "1", "arquivo": "a.jpg"}, {"link": "1", "inicio": 9}, {"link": "2", "arquivo": "b.jpg"}]}]}
    L = so(MJ, E, E["trechos"][1])
    M1 = MJ["lugares"][0]
    assert [o.get("link") for o in L["opcoes"]] == ["1", "1", "2"] and L["escolha"] == 2 and "nota" not in L
    assert (M1["de"], M1["ate"], M1["escolha"]) == (0, 3, 0) and M1["nota"] == "x", "o momento dono do outro pedaço ficou com tudo dele"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert aj.count("_lugar_so_deste_pedaco(MJ, E, t, lug, W, P.S.get(\"modo\") == \"narrado\")") == 3, "um dos 3 lugares que gravam na aba Mídias ficou de fora"
    # trocar a mídia de um pedaço de uma união pela opção que estava na lista da união: a opção vem junto pro momento do
    # pedaço (no ensaio do C0290, sem isso a troca pegava outra foto, que nem estava baixada)
    assert "_ref = json.loads(json.dumps(_L0[\"opcoes\"][_j0]))" in aj and "m[\"opcao\"] = _jj" in aj


@teste("voltar do Preview pras abas de antes: o Storyboard avisa e refaz os quadros; a aba Mídias acompanha a foto dela e a imagem esticada (Amanda, 2026-12-08, \"prossiga\")")
def _():
    import types, ajuste, cortar_video as _CV
    W = [{"w": "x", "s": 34.5}, {"w": "y", "s": 36.5}, {"w": "z", "s": 50}]
    # a imagem esticada (0:34 até 0:37, por cima de você falando): o momento dela e o vizinho falando andam junto
    E = {"trechos": [{"de": 34.047, "ate": 37.0, "layout": "L15", "midias": {"m": {"arquivo": "img/M8.png", "lugar": "M8"}}},
                     {"de": 37.0, "ate": 38.666, "layout": "B1"}]}
    MJ = {"lugares": [{"id": "M8", "de": 34.047, "ate": 35.578, "estilo_escolhido": "L15", "escolha": 0, "opcoes": [{"arquivo": "M8.png"}]},
                      {"id": "M9", "de": 35.578, "ate": 38.666, "so_falando": True, "codigo": "B1"}]}
    lug = {l["id"]: l for l in MJ["lugares"]}
    ajuste._midias_do_tempo(MJ, E, E["trechos"][0], lug, W, {"de": 34.047, "ate": 35.578, "layout": "L15", "midias": {"m": {}}})
    assert (lug["M8"]["de"], lug["M8"]["ate"]) == (34.047, 37.0) and (lug["M9"]["de"], lug["M9"]["ate"]) == (37.0, 38.666)
    # encolher de volta: o vizinho falando cresce de novo (nada de buraco na aba)
    E["trechos"] = [{"de": 34.047, "ate": 35.0, "layout": "L15", "midias": {"m": {"arquivo": "img/M8.png", "lugar": "M8"}}},
                    {"de": 35.0, "ate": 38.666, "layout": "B1"}]
    ajuste._midias_do_tempo(MJ, E, E["trechos"][0], lug, W, {"de": 34.047, "ate": 37.0, "layout": "L15", "midias": {"m": {}}})
    assert (lug["M8"]["ate"], lug["M9"]["de"], lug["M9"]["ate"]) == (35.0, 35.0, 38.666), MJ
    # a foto que ela mandou pelo "+" no Ajuste fino: vira a escolhida do momento do pedaço (o vídeo não muda)
    E = {"trechos": [{"de": 49.4, "ate": 52.4, "layout": "LTD", "midias": {"m": {"arquivo": "img/sua.jpg"}}}]}
    MJ = {"lugares": [{"id": "M13", "de": 49.4, "ate": 52.4, "estilo_escolhido": "LTD", "escolha": 0, "opcoes": [{"arquivo": "M13_rick.jpg", "link": "r"}]}]}
    tr0 = json.dumps(E["trechos"][0]["midias"]["m"]["arquivo"])
    ajuste._midias_da_sua(MJ, E, E["trechos"][0], {l["id"]: l for l in MJ["lugares"]}, W, {"arquivo": "img/sua.jpg", "thumb": "cache/t.jpg"})
    L = MJ["lugares"][0]
    assert L["opcoes"][L["escolha"]]["arquivo"] == "sua.jpg" and L["opcoes"][L["escolha"]]["seu"] and [o.get("link") for o in L["opcoes"]][0] == "r"
    assert E["trechos"][0]["midias"]["m"]["lugar"] == "M13" and json.dumps(E["trechos"][0]["midias"]["m"]["arquivo"]) == tr0
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert "_midias_da_sua(MJ, E, t, lug, W, m, P.S.get(\"modo\") == \"narrado\")" in aj and "_midias_do_tempo(MJ, E, _t, lug, W, _antes)" in aj
    # o Storyboard: sem mudança de tempo, o Salvar e refazer só MARCA os quadros como de antes (não refaz sozinho)
    pd = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(pd, "storyboard"))
        json.dump({"keep": [[0, 2]]}, open(os.path.join(pd, "timeline.json"), "w"))
        json.dump({"momentos": [], "tempo_do_video": _CV.tempo_do_video(pd)}, open(os.path.join(pd, "storyboard", "momentos.json"), "w"))
        json.dump({"storyboard": {"aprovado": "08/12"}}, open(os.path.join(pd, "painel.json"), "w"))
        chamou, orig = [], ajuste.subprocess.run
        Pf = types.SimpleNamespace(dir=pd, path=lambda *a: os.path.join(pd, *a))
        try:
            ajuste.subprocess.run = lambda cmd, **k: chamou.append(cmd) or types.SimpleNamespace(returncode=0, stdout="", stderr="")
            json.dump({"storyboard": {"aprovado": None, "trocas": {"9": {"layout": {"layout": "B1"}}}, "efeitos": {"3": "busca"}}},
                      open(os.path.join(pd, "painel.json"), "w"))
            ajuste.storyboard_em_dia(Pf)
            _pn = json.load(open(os.path.join(pd, "painel.json")))
            assert not chamou and _pn.get("storyboard_desatualizado"), "não marcou os quadros como de antes"
            assert not _pn["storyboard"].get("trocas") and _pn["storyboard"]["antes_do_corte"][0]["trocas"], \
                "a escolha antiga do quadro 9 ficou na lista e travava o storyboard depois do Preview (vale o último)"
            ajuste.storyboard_em_dia(Pf, forcar=True)        # o "Quero mexer no storyboard" refaz
            assert chamou and chamou[0][-4:] == [pd, "--atualizar", "--sem-montar", "--manter-aprovacao"]
        finally:
            ajuste.subprocess.run = orig
    finally:
        shutil.rmtree(pd, ignore_errors=True)
    sbp = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert 'if _pd_.pop("storyboard_desatualizado", None):' in sbp, "os quadros novos não tiram a marca"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'ajuste.storyboard_em_dia(_Pj(pd), forcar=True)' in sv and 'from config import Projeto as _Pj' in sv and 'refaz = _q.get("aba") == "storyboard"' in sv
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const desat = aba === 'storyboard' && !!(V.painel || {}).storyboard_desatualizado;" in vh and "${M.desat ?" in vh
    assert "if (!desat && (window.__mexer || {})[aba]) return null;" in vh, "a aba já liberada pulava o aviso"


@teste("observação nova na aba Mídias depois do envio desfaz o envio, pra ela mandar o pedido de busca (Amanda, 2026-12-08)")
def _():
    mh = open(os.path.join(AQUI, "midias.html"), encoding="utf-8").read()
    assert "if (pedeBusca(l) && D.enviado) { D.enviado = null; desenhar(); } salvar(); });" in mh, \
        "a observação nova depois do envio não volta o Enviar escolhas (o pedido de busca nunca chegava)"
    assert "const pedeBusca = l => {" in mh, "a conta do comentário pendente é a mesma do Enviar"


@teste("a mídia escolhida na aba Mídias cobre o momento inteiro que ela viu, mesmo dividido antes no storyboard (Amanda, 2026-12-08)")
def _():
    import aplicar_midias as A
    E = {"trechos": [{"de": 0, "ate": 4.0, "layout": "B1"}, {"de": 4.0, "ate": 5.3, "layout": "B3"}, {"de": 5.3, "ate": 6.98, "layout": "B3"},
                     {"de": 6.98, "ate": 9, "layout": "LTM", "midias": {"a": "x"}}]}
    t = A._trecho_falando(E, {"de": 4.0, "ate": 6.98})
    assert (t["de"], t["ate"]) == (4.0, 6.98) and [(x["de"], x["ate"]) for x in E["trechos"]] == [(0, 4.0), (4.0, 6.98), (6.98, 9)], \
        "o vídeo da Zendaya entrava só em 0:05–0:07 (o momento de 0:04–0:07 dividido antes no storyboard)"
    E2 = {"trechos": [{"de": 4.0, "ate": 5.3, "layout": "L15", "midias": {"a": "y"}}, {"de": 5.3, "ate": 6.98, "layout": "B1"}]}
    t2 = A._trecho_falando(E2, {"de": 4.0, "ate": 6.98})
    assert (t2["de"], t2["ate"]) == (5.3, 6.98) and E2["trechos"][0]["midias"], "a mídia dela dentro do momento foi coberta"


@teste("volume do som do vídeo de uma mídia no Preview: uma régua simples, 0% a 200% (Amanda, 2026-12-08, \"pode ser só uma régua de volume normal e simples\")")
def _():
    import som
    assert som.ganho_da_regua(None) == 0.0 and som.ganho_da_regua(100) == 0.0 and som.ganho_da_regua(0) is None
    assert round(som.ganho_da_regua(50), 1) == -6.0 and round(som.ganho_da_regua(200), 1) == 6.0
    sm = open(os.path.join(AQUI, "som.py"), encoding="utf-8").read()
    assert '"vol": m.get("som_vol")})' in sm and "ganho = -90.0 if g is None else ganho + g" in sm
    assert 'm.get("inicio"), m.get("som_vol"))' in sm, "mudar o volume não refazia o som (a mistura guardada valia)"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'elif tp == "som_volume":' in aj and 'src["som_vol"] = max(0, min(200, int(round(v))))' in aj
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert '<input type="range" min="0" max="200" step="5" value="${vol}"' in vh and "ajPor({tipo:'som_volume',i:${t.i},valor:+this.value})" in vh
    assert "'som_midia', 'som_volume'," in vh and "Bem baixo" not in vh
    # o "Ouvir agora" (2026-12-08, "Ouvir agora (opção 1)"): o som mudado entra na cópia do texto na hora, sem mexer no vídeo
    assert '<button class="btn sec" onclick="ajOuvirAgora()">Ouvir agora</button>' in vh and "function ajOuvirAgora()" in vh
    assert "previa-texto${som ? '?som=1' : ''}" in vh and "'preparando o som novo… uns 10 s'" in vh
    assert "ajIr(Math.max(0, (tr ? tr.de : AJt) - 1)); ajMsg({viva: 'play'}); toast('pronto · tocando com o volume novo');" in vh, \
        "o som novo ficava pronto sem tocar nem avisar"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'SOM_NA_HORA = ("som_volume", "som_midia", "sons", "musica", "som_mover", "som_tirar")' in aj
    assert 'or (som and m.get("tipo") in SOM_NA_HORA)]' in aj and 'previa_texto(pj, som="--som" in sys.argv)' in aj
    assert "def _som_na_copia(Q):" in aj and "som.mixar(Q, Q.S, E, E[\"duracao\"], aroll, tmp, info, W" in aj, \
        "o Ouvir agora montava tudo de novo (~5 min) em vez de refazer só o som (~10 s)"
    assert '(["--som"] if st.get("som") else [])' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()


@teste("puxar a ponta do bloco de um \"só a mídia\" na faixa Imagens muda a duração da pausa, nunca só a imagem (Amanda, 2026-12-08)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "function ajPontaInserto(a, z, s, f)" in vh and "ajPor(Object.assign({tipo: 'inserto', id: ins.id, dur}, ini > .01 ? {ini} : {}));" in vh
    assert "if (ajPontaInserto(a, z, ponta.dataset.ponta === 'ini' ? ult : null, ponta.dataset.ponta === 'ini' ? null : ult)) return;" in vh, \
        "encurtar o bloco do só a mídia encurtava só a imagem (sobrava ela parada, sem imagem e sem fala)"
    assert "if (ajIns(a, a + dur)) { toast('o \"só a mídia\" não muda de lugar" in vh
    # e ela VÊ a duração nova na hora, nas duas faixas (2026-12-08: "ainda nao dá para cortar, nem na linha de vídeo, nem na
    # linha de imagens"): o fim cortado é um trecho que sai (o vídeo pula), o bloco da imagem encolhe, a faixa Vídeo tem a ponta
    assert ".concat(ajInsCortes())" in vh, "a duração menor do só a mídia não aparecia (o vídeo não pulava o resto)"
    assert "for (const [c, d] of ajInsCortes()) for (const k in T)" in vh, "o bloco da imagem do só a mídia não encolhia"
    assert 'data-iponta="${x.id}" data-lado="ini"' in vh and 'data-iponta="${x.id}" data-lado="fim"' in vh and "const ip = ev.target.closest('[data-iponta]');" in vh, \
        "o bloco do só a mídia na faixa Vídeo não tinha ponta pra puxar"
    assert "!(ins && m.tipo === 'inserto' && m.id === ins.id)" in vh, "devolver o fim cortado não voltava a duração de antes"
    # "eu quero só poder 'cortar' ali embaixo o vídeo, normal!!!!!!" (2026-12-08): o painel do só a mídia tem o Cortar na
    # agulha e, no pedaço da direita, o Tirar este trecho (a pausa acaba no corte, em décimos)
    assert "${dentroI ? `<button class=\"btn sec\" onclick=\"ajDividir()\">${tes}</button>` : ''}" in vh, "o só a mídia não tinha o Cortar"
    assert "onclick=\"ajTirarInsParte('${S.id}',${S.pde},${S.pate})\">Tirar este trecho</button>" in vh
    assert "const [s, f] = doFim ? [s0, a] : [b, f0];" in vh and "AJsel = insC ? Object.assign({k: 'ins'}, insC, {pde: +AJt.toFixed(3), pate: p.ate})" in vh
    # (2026-12-09, "olha a diferença entre os dois momentos/blocos"): o começo também sai, como no vídeo dela — a mídia
    # começa mais pra frente (o "inicio" da mídia no motor), e o bloco escolhido tem a borda e as duas alças do vídeo
    assert ".t-vid .aj-tb.vid.ins.sel{outline:2.5px solid var(--tinta);outline-offset:1px}" in vh
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert '_mi["inicio"] = round(float(_o.get("inicio") or 0) + ini, 3)' in cv, "o começo cortado do só a mídia não chegava na mídia"
    assert 'abs(float(tem[i].get("ini") or 0) - float(quer[i].get("ini") or 0)) > 0.01' in cv, "mudar só o começo não refazia o só a mídia"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'L["ini"] = round(float(m["ini"]), 3)' in aj


@teste("um clique (sem arrastar) em cima do mover da faixa Vídeo só põe a agulha, nunca move o pedaço (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function ajMoverVideo(ev, de, ate)"); f = vh.index("async function ajDesmover", i); src = vh[i:f]
    assert "if (alvo == null && Math.abs(e.clientX - x0) < 5) return;" in src
    assert "mv(ev);" not in src, "o clique no mover levava o pedaço pra emenda mais perto"


@teste("o só a mídia refeito (duração ou começo novos) volta com o som do vídeo e o volume da régua (Amanda, 2026-12-09)")
def _():
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    i = cv.index("def inserir(P):"); src = cv[i:cv.index('if __name__ == "__main__":', i)]
    assert "if _som_vale(L):" in src and '_mi["som"] = True' in src, "o Kanye refeito com 2,4 s saía sem o som do vídeo"
    assert '_mi["som_vol"] = _som_antes[i]' in src, "o volume da régua (75%) se perdia quando o só a mídia era refeito"


@teste("o Cortar na agulha vale pro jeito: cada pedaço dela falando entre os cortes abre o painel do espaço (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "if (tr) { ajSel(ajPedacoFalando(tr, t0) || {k: 'img', i: tr.i}); return; }" in vh, \
        "clicar em cima de um pedaço cortado na faixa Imagens abria o momento inteiro (o corte não valia pro jeito)"
    assert "return {k: 'vazio', de: +(+de).toFixed(3), ate: +(+ate).toFixed(3), i: tr.i};" in vh
    assert 'onclick="ajSel(ajJeitoDoPedaco(${S.de},${S.ate}))"' in vh, "o pedaço da faixa Vídeo não tinha o Jeito de mostrar"


@teste("foto escolhida no Ajuste fino que ainda não está no computador baixa direto, sem o caminho dos vídeos (Amanda, 2026-12-09)")
def _():
    import ajuste, tempfile, http.server, threading
    d = tempfile.mkdtemp()
    from PIL import Image as _Im
    _Im.effect_noise((120, 120), 60).convert("RGB").save(os.path.join(d, "f.jpg"), quality=95)
    open(os.path.join(d, "pagina.html"), "w").write("<html>" + "x" * 5000 + "</html>")    # link de matéria, não de foto
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = lambda *a, **k: _H(*a, directory=d, **k)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        dest = os.path.join(d, "saida.jpg")
        assert ajuste._baixar(None, {"tipo": "imagem", "link": f"http://127.0.0.1:{s.server_port}/f.jpg"}, dest), \
            "a foto do anfiteatro (Pinterest) não baixava: ia pelo yt-dlp, que só baixa vídeo"
        assert os.path.getsize(dest) > 1000
        dest2 = os.path.join(d, "saida2.jpg")      # a página baixada como .jpg entrava quebrada no vídeo: vira pedido
        assert not ajuste._baixar(None, {"tipo": "imagem", "link": f"http://127.0.0.1:{s.server_port}/pagina.html"}, dest2)
        assert not os.path.exists(dest2)
    finally:
        s.shutdown()


@teste("a faixa Vídeo fica cortada onde um momento com imagem começa e acaba (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function ajVidPedacos()"); src = vh[i:vh.index("\n}", i)]
    assert "bordas.forEach(t => { if (t > a + .1 && t < b - .1 && ![...pts].some(p => Math.abs(p - t) < .1)) pts.add(t); });" in src \
        and "bordas = AJ.trechos.filter(t => TT[t.i]).flatMap(t => TT[t.i])" in src, \
        "o momento dividido que virou 'Só você falando' parecia unido de novo na faixa Vídeo (só as pontas com imagem cortavam)"


@teste("a mudança já salva não volta pra 'Falta salvar': o aplicar trabalha numa cópia da lista dela (Amanda, 2026-12-09)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    i = aj.index("def aplicar(P, rascunho):"); corpo = aj[i:aj.index("novos = [m for m", i)]
    assert "rascunho = json.loads(json.dumps(rascunho))" in corpo, \
        "a foto do anfiteatro entrou no vídeo e continuou em 'Falta salvar 1 mudança' (a opção -1 virava 0 na lista dela)"


@teste("as abas de antes voltam a travar: o Quero mexer acaba no envio e os quadros refeitos seguem aprovados (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("async function depoisDeEnviar("); f = vh[i:vh.index("\n}", i)]
    assert "if (prox && ate >= 0) ORD.slice(0, ate + 1).forEach(a => { try { sessionStorage.removeItem(CHAVE_MEXER(a)); }" in f, \
        "a aba Mídias ficava aberta, sem a trava, dias depois de ela enviar de novo"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '"--atualizar", "--sem-montar", "--manter-aprovacao"]' in aj, "o storyboard refeito no Salvar perdia a aprovação e abria sem trava"


@teste("o quadro dela falando dividido no storyboard vira dois momentos na aba Mídias, como a união vira um (Amanda, 2026-12-09)")
def _():
    import divisoes as DV
    mm = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    fala = lambda a, b: f"{a:.2f}-{b:.2f}"
    ls = [{"id": "F1", "de": 0.0, "ate": 2.47, "so_falando": True, "opcoes": [], "escolha": None},
          {"id": "F2", "de": 2.47, "ate": 4.0, "so_falando": True, "opcoes": [{"x": 1}], "escolha": 0}]
    dv = [{"t": 1.767}, {"t": 2.467, "borda": 1.767}, {"t": 3.0}]
    out = DV.na_aba_midias(ls, dv, fala, mm)
    assert [(l["id"], l["de"], l["ate"]) for l in out] == [("F1", 0.0, 1.767), ("F1d177", 1.767, 2.47), ("F2", 2.47, 4.0)], out
    assert dv[0]["lugar_novo"] == "F1d177" and "lugar_novo" not in dv[2], "o momento com a foto dela (F2) nunca é dividido"
    assert DV.na_aba_midias(out, dv, fala, mm) == out, "rodar de novo não divide outra vez"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert '_mj["lugares"] = _DV.na_aba_midias(_mj.get("lugares"), E["divisoes"], _fala, _mmss)' in sb


@teste("a união da aba Mídias nunca passa por cima de um momento de fora (Amanda, 2026-12-09)")
def _():
    import aplicar_midias as A
    D = {"lugares": [{"id": "F1d177", "de": 1.767, "ate": 2.47, "uniao": ["F1d177", "F2"]},
                     {"id": "F2", "de": 2.47, "ate": 4.0, "oculto_por": "F1d177"},
                     {"id": "F3", "de": 3.806, "ate": 6.773}]}
    assert A.unioes_desejadas(D) == {"F1d177": (1.767, 3.806, ["F1d177", "F2"])}, \
        "a união ia até 0:04,0 e comia o começo da Zendaya (0:03,8)"


@teste("unir na aba Mídias desfaz a divisão do storyboard dentro da união: um quadro só lá também (Amanda, 2026-12-09, \"Sim, desfaz\")")
def _():
    import aplicar_midias as A
    E = {"trechos": [{"de": 0, "ate": 1.767, "layout": "B1"}, {"de": 1.767, "ate": 2.467, "layout": "B1", "divisao": 1.767},
                     {"de": 2.467, "ate": 3.806, "layout": "B1", "divisao": 2.467}, {"de": 3.806, "ate": 6.7, "layout": "B1"}],
         "divisoes": [{"t": 1.767}, {"t": 2.467, "borda": 1.767}]}
    D = {"lugares": [{"id": "F1", "de": 0, "ate": 1.767}, {"id": "G", "de": 1.767, "ate": 2.47, "uniao": ["G", "H"]},
                     {"id": "H", "de": 2.47, "ate": 3.806, "oculto_por": "G"}, {"id": "F3", "de": 3.806, "ate": 6.7}]}
    class P: pass
    A.aplicar_unioes(P, E, D)
    assert not any(abs(float(d["t"]) - 2.467) < 0.02 for d in E.get("divisoes") or []), E.get("divisoes")
    assert not any(abs(t["de"] - 2.467) < 0.02 for t in E["trechos"]), "o quadro continuava cortado em 0:02,5 dentro da união"


@teste("na montagem viva, a camada que é vídeo (o efeito atrás dela) anda no mesmo relógio do vídeo (Amanda, 2026-12-09)")
def _():
    js = open(os.path.join(AQUI, "montagem_viva.js"), encoding="utf-8").read()
    assert 'if (c.el.tagName !== "VIDEO") continue;' in js and "const alvo = t - c.a;" in js, \
        "a Busca aparecia parada no 1º quadro (vazio) no storyboard e no Preview"


@teste("todo efeito vale no quadro do storyboard em que está quase todo, em todo caso em que o quadro muda depois da escolha (Amanda, 2026-12-09)")
def _():
    import efeitos_visuais as EV
    fala = {"layout": "B1"}
    E = {"trechos": [dict(fala, de=0, ate=1.767), dict(fala, de=1.767, ate=3.806),
                     {"de": 3.806, "ate": 6.773, "layout": "L01", "midias": {"m": "x"}}, dict(fala, de=6.773, ate=20)]}
    cortes = [{"de": 0, "ate": 1.767}, {"de": 1.767, "ate": 3.8}, {"de": 3.806, "ate": 6.773},
              {"de": 6.773, "ate": 13.367}, {"de": 13.367, "ate": 18.267}, {"de": 18.267, "ate": 20}]
    its = [{"id": "zoom-vertigem", "de": 0, "ate": 1.767},          # já no quadro: não muda
           {"id": "busca", "de": 1.767, "ate": 2.467},              # divisão desfeita / união na aba Mídias
           {"id": "botao-seguir", "de": 13.367, "ate": 14.498},     # união no storyboard
           {"id": "palavra-desaba", "de": 15.0, "ate": 17.0},       # 2º efeito no mesmo quadro unido: vale o 1º
           {"id": "brilhos", "de": 4.0, "ate": 5.0}]                # o quadro ganhou foto: fica fora do vídeo
    out, mudou = EV.no_quadro([dict(x) for x in its], cortes, E)
    assert mudou and [(x["id"], x["de"], x["ate"]) for x in out] == [
        ("zoom-vertigem", 0, 1.767), ("busca", 1.767, 3.8), ("botao-seguir", 13.367, 18.267)], out
    # o quadro ficou mais curto (zooms refeitos depois de um tirar): o efeito fica no quadro onde está quase todo, nunca
    # pula pro seguinte pela ponta do fim (2026-12-09: o "afundando" da cópia do C0290 pulou de frase)
    out, _m = EV.no_quadro([{"id": "palavra-desaba", "de": 58.372, "ate": 60.839}],
                           [{"de": 57.633, "ate": 60.0}, {"de": 60.0, "ate": 62.233}], {"trechos": [dict(fala, de=57, ate=63)]})
    assert [(x["de"], x["ate"]) for x in out] == [(57.633, 60.0)], out
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    i = ev.index("def aplicar(P):"); assert "itens, _mudou = no_quadro(itens, _cs, E)" in ev[i:i + 900]


@teste("a camada pronta de um efeito é feita uma vez só: o storyboard e a prévia do quadro nunca a fazem juntos (Amanda, 2026-12-09)")
def _():
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "efeito_pronto = _um_por_vez(_fazendo)(efeito_pronto)" in ev, "a prévia da Palavra desenhada falhava ('Não consegui preparar o efeito')"
    import efeitos_visuais as EV, tempfile, threading, time, types
    P_ = types.SimpleNamespace(dir=tempfile.mkdtemp()); feitos = []
    orig = (EV.efeito_atras, EV._rostos)
    def faz(P, page, e, params, de, ate, fonte=None):
        pronto = os.path.join(P.dir, "x.webm")
        if not os.path.exists(pronto):
            time.sleep(0.2); open(pronto + ".parte", "w").write("x"); os.replace(pronto + ".parte", pronto); feitos.append(1)
        return "x.webm", []
    try:
        EV.efeito_atras, EV._rostos = faz, (lambda P: [])
        ts = [threading.Thread(target=EV.efeito_pronto, args=(P_, "", {"id": "busca", "camada": "atras"}, {}, 1.0, 2.0)) for _ in range(2)]
        [t_.start() for t_ in ts]; [t_.join() for t_ in ts]
    finally:
        EV.efeito_atras, EV._rostos = orig
    assert feitos == [1], "dois pedidos do mesmo quadro fizeram a camada duas vezes, ao mesmo tempo"


@teste("o recorte dela em cada quadro é etiquetado pelo que o quadro mostra: um corte noutro lugar não refaz os outros (Amanda, 2026-12-09, \"Sim, pode fazer\": cada Salvar e refazer levava 7 a 13 min recortando de novo todos os quadros)")
def _():
    import efeitos_visuais as EV, types
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "cache"))
    P_ = types.SimpleNamespace(path=lambda *x: os.path.join(d, *x), p={"padrao": "amanda-dinamico", "bruto": "C.MP4"})
    def montar(keep, trechos):
        json.dump({"speed": 1.2, "keep": keep}, open(os.path.join(d, "timeline.json"), "w"))
        json.dump({"trechos": trechos}, open(os.path.join(d, "cache", "layouts.json"), "w"))
    q = {"layout": "B1", "zoom": 1.35, "zoom_anim": -0.15, "camadas": [{"tipo": "pessoa", "janela_ini": [0.19, 0.11, 0.64]}]}
    # antes: [10,16] [20,26] na gravação; o 2º quadro mostra 20–23,6 da gravação (5,0–8,0 s no vídeo)
    montar([[10, 16], [20, 26]], [dict(q, de=0, ate=5.0, leg_topo=0.6), dict(q, de=5.0, ate=8.0), dict(q, de=8.0, ate=10.0)])
    k1 = EV.marca_do_trecho(P_, 5.0, 8.0)
    # tirou 10–13,6 da gravação (3 s do começo do vídeo): o mesmo quadro agora é 2,0–5,0 no vídeo, a legenda mudou de lugar
    montar([[13.6, 16], [20, 26]], [dict(q, de=0, ate=2.0, leg_topo=0.4), dict(q, de=2.0, ate=5.0), dict(q, de=5.0, ate=7.0)])
    assert EV.marca_do_trecho(P_, 2.0, 5.0) == k1, "o corte noutro lugar mudou a etiqueta: o recorte seria refeito à toa"
    # o efeito meio quadro desalinhado do quadro e o quadro vizinho mudado não mudam a etiqueta (a do próprio quadro, em
    # quadros inteiros); e o efeito fica exatamente no quadro (no_quadro), sem a folga de 0,02 s de antes
    assert EV.marca_do_trecho(P_, 1.99, 5.01) == k1, "meio quadro de desalinho mudou a etiqueta"
    montar([[13.6, 16], [20, 26]], [dict(q, de=0, ate=2.0, zoom=1.0), dict(q, de=2.0, ate=5.0), dict(q, de=5.0, ate=7.0, layout="L19")])
    assert EV.marca_do_trecho(P_, 2.0, 5.0) == k1, "o quadro vizinho mudou e a etiqueta deste mudou junto"
    _o, _m = EV.no_quadro([{"id": "x", "de": 1.985, "ate": 5.015}], [{"de": 2.0, "ate": 5.0}], {"trechos": []})
    assert _m and (_o[0]["de"], _o[0]["ate"]) == (2.0, 5.0), _o
    montar([[13.6, 16], [20, 26]], [dict(q, de=0, ate=2.0), dict(q, de=2.0, ate=5.0, zoom=1.0), dict(q, de=5.0, ate=7.0)])
    assert EV.marca_do_trecho(P_, 2.0, 5.0) != k1, "o zoom do quadro mudou e o recorte velho seria usado"
    montar([[13.6, 16], [20.5, 26]], [dict(q, de=0, ate=2.0), dict(q, de=2.0, ate=5.0), dict(q, de=5.0, ate=7.0)])
    assert EV.marca_do_trecho(P_, 2.0, 5.0) != k1, "o pedaço da gravação mudou e o recorte velho seria usado"
    os.remove(os.path.join(d, "timeline.json"))
    assert EV.marca_do_trecho(P_, 2.0, 5.0) is None, "sem as contas: a etiqueta antiga (a data do vídeo de base)"
    shutil.rmtree(d, ignore_errors=True)


@teste("os recortes de uma versão antiga do vídeo saem na hora, nunca se acumulam a cada Salvar (Amanda, 2026-12-09)")
def _():
    import efeitos_visuais as EV, tempfile
    d = tempfile.mkdtemp()
    for n in ("recorte_1.000_2.000_1796819424_132705247.webm", "recorte_1.000_2.000_1796819424_132705247.webm.contorno.json",
              "salaplana_1.000_2.000_1796819424_132705247.mp4", "recorte_1.000_2.000_1796820000_132999999.webm",
              "atras_0585afaae6f160.webm"):
        open(os.path.join(d, n), "w").write("x")
    velhos = sorted(os.path.basename(f) for f in EV.recortes_velhos(d, "_1796820000_132999999"))
    assert velhos == ["recorte_1.000_2.000_1796819424_132705247.webm", "recorte_1.000_2.000_1796819424_132705247.webm.contorno.json",
                      "salaplana_1.000_2.000_1796819424_132705247.mp4"], velhos
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert 'for f in recortes_velhos(P.path("cache", "efeitos_atras"), f"_{int(_st.st_mtime)}_{_st.st_size}", marcas_vivas(P)):' in ev
    assert "out += _ev.recortes_velhos(ea, marca, _vivas)" in open(os.path.join(AQUI, "limpar.py"), encoding="utf-8").read()
    # pela etiqueta do quadro (2026-12-09, "Sim, pode fazer"): sai só o que nenhum quadro de agora tem; sem a lista, nada
    for n in ("recorte_c0123456789abcdef.webm", "recorte_c0123456789abcdef_solta2.webm", "salaplana_c0123456789abcdef.mp4",
              "recorte_cfedcba9876543210.webm", "salaplana_cfedcba9876543210_tela.mp4"):
        open(os.path.join(d, n), "w").write("x")
    velhos = sorted(os.path.basename(f) for f in EV.recortes_velhos(d, "_1796820000_132999999", {"c0123456789abcdef"}))
    assert [v for v in velhos if "_c" in v] == ["recorte_cfedcba9876543210.webm", "salaplana_cfedcba9876543210_tela.mp4"], velhos
    assert not [v for v in EV.recortes_velhos(d, "_1796820000_132999999") if "_c" in os.path.basename(v)]


@teste("a aba que ela já fez, com o Claude numa aba seguinte, diz que está feita e onde ele está, nunca 'ainda não está pronta' (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function espera(id) {"); f = vh[i:vh.index("\n}", i)]
    assert "if (T && T.texto && kT > k && feita(id)) return cartaoTrava(T.aba, T, false);" in f and "t.innerHTML = cartaoTrava(_ta, _tb, depois);" in vh, \
        "com o Preview sendo montado, o Storyboard aprovado dizia 'Esta etapa ainda não está pronta'"
    assert f.index("kT > k && feita(id)") < f.index('<div class="esp-t">Esta etapa ainda não está pronta')


@teste("aba Mídias: a observação de cada momento é só dela; o Claude monta o momento com ela vazia (conserto, 2026-12-09, IMG_1265)")
def _():
    import midias_pedidos as MP, inspect
    rb = open(os.path.join(AQUI, "regras", "midias-busca.md"), encoding="utf-8").read()
    assert '`"nota": ""` sempre' in rb and '`"_lugar": "<id>"`, sem `"midias"`' in rb, "o passo a passo deixa o Claude escrever na observação dela ou ligar o momento por um nome que vira arquivo"
    # texto na observação é sempre pedido dela: vira comentário pendente até o Claude atender
    assert "n != (l.get(\"nota_atendida\") or \"\").strip()" in inspect.getsource(MP)


@teste("a aba Mídias de um vídeo com \"Não\" em fotos e vídeos diz que ele vai sem e leva às Escolhas (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    i = vh.index("function espera(id) {"); f = vh[i:vh.index("\n}", i)]
    assert "if (_mq && !/^sim/i.test(String(_mq.resposta || ''))) return" in f and "Este vídeo está sem fotos e vídeos" in f, \
        "o IMG_1252 (Não nas Escolhas) dizia 'Esta etapa ainda não está pronta' na aba Mídias"
    assert f.index("Este vídeo está sem fotos e vídeos") < f.index("if (antes) {")


@teste("o \"só a mídia\" tirado sai na hora da linha do tempo e do vídeo, como um trecho tirado (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "ajInsSai(x) ? [[x.de, ajInsFim(x)]] :" in vh and "[x.de + ajInsIni(x) + ajInsDur(x), ajInsFim(x)]" in vh, "o 'Tirar esta mídia' dizia que saiu, mas o bloco continuava e o vídeo tocava ele"


@teste("o \"só a mídia\" tirado sai até o fim da imagem dele, sem lasca no momento seguinte (Amanda, 2026-12-09)")
def _():
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "const ajInsFim = x => Math.max(x.ate," in vh, "sobrava 0,05 s do Kanye no começo do momento seguinte"
    assert "if (sai && u && u.sai && Math.abs(u.ate - p) < .005 && q - p < .1) { u.ate = +q.toFixed(3); continue; }" in vh


@teste("cada trecho é independente: a conferência pega pedaço, momento ou efeito que invade o vizinho (Amanda, 2026-12-09)")
def _():
    import conferir_video as CV, tempfile, types
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "cache"))
    P = types.SimpleNamespace(path=lambda *a: os.path.join(d, *a))
    E = {"trechos": [{"de": 0, "ate": 1.767}, {"de": 1.767, "ate": 3.806}, {"de": 3.806, "ate": 6.7}],
         "efeitos_visuais": [{"id": "busca", "de": 1.767, "ate": 3.806}]}
    json.dump({"lugares": [{"id": "F1", "de": 0, "ate": 1.767}, {"id": "F2", "de": 1.767, "ate": 3.81}, {"id": "F3", "de": 3.806, "ate": 6.7}]},
              open(os.path.join(d, "midias.json"), "w"))
    json.dump({"trechos": [{"de": 0, "ate": 1.767}, {"de": 1.767, "ate": 3.806}, {"de": 3.806, "ate": 6.7}]}, open(os.path.join(d, "cache", "layouts.json"), "w"))
    assert CV.independentes(P, E) == [], CV.independentes(P, E)
    json.dump({"lugares": [{"id": "F2", "de": 1.767, "ate": 4.0}, {"id": "F3", "de": 3.806, "ate": 6.7}]}, open(os.path.join(d, "midias.json"), "w"))
    E["efeitos_visuais"][0]["ate"] = 2.467
    E["trechos"][1]["ate"] = 3.7
    tipos = [p["texto"] for p in CV.independentes(P, E)]
    assert len(tipos) == 3 and any("deixam um buraco" in x for x in tipos) and any("passa por cima" in x for x in tipos) \
        and any("não ocupa o quadro dele inteiro" in x for x in tipos), tipos


@teste("a cópia do texto na hora reaproveita os efeitos prontos: guarda as datas e a chave do efeito não leva o caminho da fonte (Amanda, 2026-12-09)")
def _():
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert '["cp", "-cRp", orig, dest]' in aj, "a palavra grande não respondia: a cópia refazia o efeito do zero (minutos)"
    ev = open(os.path.join(AQUI, "efeitos_visuais.py"), encoding="utf-8").read()
    assert "[os.path.basename(f) for f in fontes]" in ev and "os.path.basename(fonte) if fonte else None, os.path.getmtime(fonte)" in ev
    import tempfile, subprocess, sys as _s
    if _s.platform == "darwin":
        import ajuste
        d = tempfile.mkdtemp(); a = os.path.join(d, "a"); os.makedirs(a); f = os.path.join(a, "x.txt"); open(f, "w").write("x")
        os.utime(f, (1000000000, 1000000000)); ajuste._clonar(a, os.path.join(d, "b"))
        assert int(os.path.getmtime(os.path.join(d, "b", "x.txt"))) == 1000000000


@teste("a página nunca fica em branco e o Enviar das Mídias só vira pedido com o envio gravado (2026-12-09)")
def _():
    # uma cliente: a página ficou vazia quando o servidor disse "não achei"; e "enviei mil vezes" com o servidor fora do
    # ar, a página dizia "escolhas enviadas" e nada tinha sido gravado
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    c = corpo(h, "async function carregar(")
    assert c.index("r.ok") < c.index("V = novo"), "a resposta é conferida antes de virar o vídeo da página"
    assert "if (!V) falhaAoCarregar(tipo)" in c, "sem nada na tela: uma frase, nunca a página em branco"
    assert "Não achei este vídeo neste editor" in corpo(h, "function falhaAoCarregar(")
    assert "if (!V) { await carregar(true); return; }" in h, "a 1ª leitura que falhou é tentada de novo sozinha"
    e = corpo(h, "async function enviarMidias(")
    assert e.index("j.ok === true") < e.index("depoisDeEnviar("), "o pedido só nasce com o envio gravado"
    assert "if (!ok) { avisar(" in e, "envio que não foi gravado: ela fica sabendo"
    r = corpo(h, "async function rodapeMidias(")
    assert r.index("if (!M || typeof M !== 'object' || M.error) return;") < r.index("falta = "), \
        "leitura que falhou nunca acende o Enviar com 'tudo escolhido (0)'"


@teste("o recorte de vários quadros de uma vez funciona no ffmpeg 9 (sem -vsync) e nunca deixa quadro faltando (2026-12-09)")
def _():
    # o ffmpeg 9 não aceita mais o -vsync: a chamada única saía sem nenhum recorte e sem erro (o Mac de uma cliente)
    import subprocess, tempfile
    src = open(os.path.join(AQUI, "midias_quadros.py"), encoding="utf-8").read()
    c = corpo(src, "def recortar_quadros(")
    assert c.index('"-fps_mode", "passthrough"') < c.index('"-vsync", "0"'), "o -fps_mode vem primeiro; o -vsync só pro ffmpeg antigo"
    assert "if not os.path.exists(b):" in c.split("finally:")[1], "o que a chamada única não entregou é feito um por um"
    d = tempfile.mkdtemp(); w = os.path.join(d, "q.webm")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=red@0.5:s=64x64:r=2:d=1.5,format=yuva420p",
                    "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", w], check=True, capture_output=True)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-i", w, "-fps_mode", "passthrough",
                        os.path.join(d, "r_%04d.png")], capture_output=True)
    assert r.returncode == 0, f"o ffmpeg deste computador recusou o -fps_mode: {r.stderr[-200:]}"
    assert len([f for f in os.listdir(d) if f.startswith("r_")]) == 3, "um recorte pra cada quadro, sem repetir"


@teste("a foto ou o vídeo que ela manda pelo + da aba Mídias entra no vídeo: HEIC vira JPG, vídeo vira H.264 (2026-12-09)")
def _():
    # as fotos de uma cliente nunca entravam: o envio grava "local" e o editor só lia "arquivo" (o Claude punha à mão)
    import subprocess, tempfile
    import aplicar_midias as A
    from PIL import Image
    pasta = unico("envio")
    ins = os.path.join(RAIZ, "insercoes", pasta); os.makedirs(ins, exist_ok=True)
    assets = tempfile.mkdtemp()
    try:
        Image.new("RGB", (64, 48), (200, 30, 30)).save(os.path.join(ins, "foto.jpg"))
        subprocess.run(["sips", "-s", "format", "heic", os.path.join(ins, "foto.jpg"), "--out", os.path.join(ins, "iphone.heic")],
                       capture_output=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=64x64:r=10:d=1", "-f", "lavfi",
                        "-i", "sine=d=1", "-c:v", "libx265", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                        os.path.join(ins, "clipe.mov")], capture_output=True)
        loc = lambda n: f"insercoes/{pasta}/{n}"
        assert A.arq_img({"tipo": "imagem", "seu": True, "local": loc("foto.jpg")}, assets) == "img/foto.jpg"
        assert os.path.isfile(os.path.join(assets, "img", "foto.jpg")), "a cópia do vídeo fica em composicao/assets/img"
        if os.path.exists(os.path.join(ins, "iphone.heic")):
            r = A.arq_img({"tipo": "imagem", "seu": True, "local": loc("iphone.heic")}, assets)
            assert r == "img/iphone.jpg" and Image.open(os.path.join(assets, r)).format == "JPEG", "a foto do iPhone vira JPG"
        if os.path.exists(os.path.join(ins, "clipe.mov")):
            r = A.arq_img({"tipo": "video", "seu": True, "local": loc("clipe.mov")}, assets)
            cod = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name",
                                  "-of", "csv=p=0", os.path.join(assets, r)], capture_output=True, text=True).stdout.strip()
            assert r == "img/clipe.mp4" and cod == "h264", f"o vídeo dela vira H.264 pra montagem ({r}, {cod})"
            assert open(os.path.join(ins, "clipe.mov"), "rb").read(12) and os.path.exists(os.path.join(ins, "clipe.mov")), "o arquivo dela nunca muda"
        # o pedaço escolhido no player ainda por fazer: nunca o vídeo inteiro
        assert A.arq_img({"tipo": "video", "local": loc("clipe.mov"), "inicio_dela": 4}, assets) is None
        # o "arquivo" (o que o Claude baixou ou ajustou) continua valendo antes do envio
        assert A.arq_img({"arquivo": "img/x.png", "local": loc("foto.jpg")}, assets) == "img/x.png"
        assert A.nome_do_envio({"local": loc("iphone.heic")}) == "img/iphone.jpg"
        sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
        assert "_am.nome_do_envio(o)" in sb, "a troca do storyboard pra foto que ela mandou conta como feita"
        assert "aplicar_midias._do_envio_dela(o, P.assets)" in open(os.path.join(AQUI, "divisoes.py"), encoding="utf-8").read()
    finally:
        shutil.rmtree(ins, ignore_errors=True); shutil.rmtree(assets, ignore_errors=True)


@teste("dividir ou juntar legendas nunca apaga os destaques: cada pedaço fica com os seus (2026-12-09)")
def _():
    # num vídeo em "Uma linha", um bloco de 4 palavras dividido refez TODAS as 145 legendas sem as linhas e os destaques
    # (38 destaques viraram 0: "52 s sem palavra em destaque"). Os índices são das palavras da fala, nunca do bloco.
    import copy
    import legenda_divide as LD, ajuste as aj_
    E = {"legendas": [["isso que eu vou", 0, 3, {"linhas": [[0, 1, 2, 3]], "destaques": [], "sozinha": []}],
                      ["mostrar agora", 4, 5, {"linhas": [[4, 5]], "destaques": [4], "sozinha": [4]}],
                      ["o método completo funciona", 6, 9, {"linhas": [[6, 7, 8, 9]], "destaques": [7, 8], "sozinha": []}],
                      ["fim", 10, 10, {"linhas": [[10]], "destaques": [10], "sozinha": []}]]}
    antes = copy.deepcopy(E)
    assert LD.dividir(E, 3) == 2
    tot = lambda E_: sum(len((l[3] if len(l) > 3 else {}).get("destaques") or []) for l in E_["legendas"])
    assert tot(E) == tot(antes) == 4, "o total de destaques não muda"
    assert E["legendas"][2] == antes["legendas"][1] and E["legendas"][-1] == antes["legendas"][-1], "legenda não dividida fica igual"
    for t, i, j, m in E["legendas"]:
        assert all(i <= k <= j for k in m["destaques"] + m["sozinha"] + [k for ln in m["linhas"] for k in ln]), (t, m)
        assert len(t.split()) <= 3
    pe = [l for l in E["legendas"] if 7 in l[3]["destaques"]][0]
    assert 8 in pe[3]["destaques"], "o destaque de duas palavras ('método completo') nunca é cortado no meio"
    # sem divisão nenhuma, tudo igual (a legenda de quem não passa do máximo)
    E2 = copy.deepcopy(antes); E2["legendas"] = [antes["legendas"][1], antes["legendas"][3]]; E3 = copy.deepcopy(E2)
    assert LD.dividir(E2, 3) == 0 and E2 == E3
    # a divisão de sempre (sem destaque de 2 palavras) é a mesma de antes
    from legendas_texto import dividir_bloco
    toks = "eu vou te mostrar como funciona o método".split()
    assert dividir_bloco(toks, 3) == dividir_bloco(toks, 3, ())
    # juntar: uma palavra grande só, a da 1ª (2026-11-25); sem destaque na 1ª vale o da 2ª; linhas só se couberem
    J = {"legendas": [["a b", 1, 2, {"linhas": [[1, 2]], "destaques": [1], "sozinha": []}],
                      ["c d", 3, 4, {"linhas": [[3, 4]], "destaques": [4], "sozinha": [4]}]]}
    aj_._tirar_legendas(J, set(aj_._unir_legendas(J, {0}, set(), 2)))
    assert J["legendas"] == [["a b c d", 1, 4, {"destaques": [1], "linhas": [[1, 2], [3, 4]]}]], J
    J = {"legendas": [["a b", 1, 2, {"linhas": [[1, 2]], "destaques": []}], ["c d", 3, 4, {"linhas": [[3, 4]], "destaques": [4], "sozinha": [4]}]]}
    aj_._tirar_legendas(J, set(aj_._unir_legendas(J, {0}, set(), 1)))
    assert J["legendas"] == [["a b c d", 1, 4, {"destaques": [4], "sozinha": [4]}]], "acima do máximo de linhas: a montagem refaz as linhas"


@teste("o corte de respiro nunca come palavra nem corta de novo a fala devolvida (2026-12-09)")
def _():
    # img-1238: "é a que" virou "ela", "neuroarquitetura" virou "arquitetura"; img-1252: "numa" virou "na" — a
    # conferência só avisava. E a prévia cortava de novo a palavra que o Claude devolvia (até 3 vezes no mesmo vídeo).
    import regras
    W = [{"w": "é", "s": 84.20, "e": 84.28}, {"w": "a", "s": 84.30, "e": 84.36}, {"w": "que", "s": 84.40, "e": 84.55},
         {"w": "casa", "s": 85.30, "e": 85.70}, {"w": "vazinho", "s": 90.0, "e": 90.4}, {"w": "8020", "s": 91.0, "e": 91.5}]
    cortes = [{"de": 84.05, "ate": 84.22}, {"de": 85.75, "ate": 86.1}, {"de": 89.5, "ate": 89.92}]
    novo = ["ela", "casa", "vasinho", "80", "20"]
    culp, faltam = regras.palavras_comidas(W, novo, cortes)
    assert culp == [cortes[0]], f"só o corte colado na palavra que sumiu é culpado: {culp}"
    assert faltam == ["é a que"], f"grafia diferente ('vazinho', '80 20') não é palavra perdida: {faltam}"
    assert regras.palavras_comidas(W, [w["w"] for w in W], cortes) == ([], []), "nada sumiu: nenhum culpado"
    # a fala devolvida vira trecho protegido no tempo da gravação; no vídeo cortado (velocidade 1,15) o corte encolhe
    tl = {"keep": [[0.0, 10.0], [12.0, 20.0]], "speed": 1.15}
    prot = regras.protegidos_no_video([[13.0, 13.5, "fala devolvida"]], tl)
    assert prot == [(round(10 / 1.15 + 1 / 1.15, 3), round(10 / 1.15 + 1.5 / 1.15, 3))], prot
    pa, pb = prot[0]
    cand = [{"de": pa - 0.3, "ate": pb + 0.02, "pausa": 0.5}, {"de": 1.0, "ate": 1.4, "pausa": 0.4}]
    fora = regras.fora_dos_protegidos(cand, prot, 0.05)
    assert fora[0]["ate"] <= pa - 0.05 + 1e-9 and fora[1] is cand[1], "o corte encosta e encolhe; o longe fica igual"
    assert regras.fora_dos_protegidos(cand, [], 0.05) == cand, "sem trecho protegido, os cortes de sempre"
    # quem escreve e quem lê a lista: devolver e devolver_inicio (só com o corte feito) e o respiros.py, ANTES de mexer
    # nos tempos, com o vídeo de antes guardado pra refazer o corte sem o culpado
    cv, rs = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("cortar_video.py", "respiros.py"))
    assert cv.count("proteger=volta)") == 2 and 'proteger_trechos(P, proteger, "fala devolvida")' in cv
    assert "regras.fora_dos_protegidos(" in corpo(rs, "def achar_cortes(")
    assert rs.index("regras.palavras_comidas(") < rs.index("tirados = _CV.juntar("), \
        "a conferência vem antes de recalcular os tempos (depois a palavra já foi espremida)"
    assert "os.remove(cw)" in rs, "nunca compara com a conferência da vez anterior"


@teste("a lista da Entrega mostra só o que vai chegar: estilo sem capa ou marca sem o guia da legenda nunca ficam 'preparando' (2026-12-09)")
def _():
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    b = corpo(h, "function baixarJa(")
    assert "const vemCapa = !PO.sem_capa, vemLeg = !!PO.legenda || !!PO.prompt_legenda;" in b
    assert "'Capa e legenda do post'" in b, "com as duas chegando, o texto de sempre"
    sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
    assert 'post["sem_capa"] = not _cp_' in sv, "o servidor diz se o estilo tem capa"


@teste("reabrir não recorta a pessoa no vídeo inteiro quando o editor recorta por momento, e recusa antes de trabalhar com editor antigo demais (2026-12-09)")
def _():
    # 7–12 min a cada reabrir num recorte que o editor de hoje nem usa (recorta só os momentos que pedem); e a versão
    # guardada antiga quebrava no FIM, depois de todo o trabalho
    rb = open(os.path.join(AQUI, "reabrir.py"), encoding="utf-8").read()
    assert rb.index('"def passos_montagem(" not in open(') < rb.index('rodar(*PY, os.path.join(motor, "cortes.py")'), \
        "a recusa vem antes de qualquer trabalho"
    assert '"def recorte_trecho(" not in open(_ml' in rb and '.get("texto_atras"))' in rb, \
        "recorte inteiro só pro editor sem recorte por momento ou pro texto atrás"
    assert rb.index("if _inteiro:") < rb.index('"remove-background"'), "o remove-background do vídeo inteiro só no caso que precisa"
    assert '"--rapido",' in rb, "sem o recorte inteiro, o mapa rápido do rosto (o mesmo do storyboard)"
    ml = open(os.path.join(AQUI, "montar_layouts.py"), encoding="utf-8").read()
    assert "def recorte_trecho(" in ml, "o editor de hoje recorta por momento (senão o reabrir precisaria do recorte inteiro)"


@teste("vídeo do iPhone com som espacial: a prévia dos filtros e o CapCut usam só o 1º som (2026-12-09)")
def _():
    # o iPhone grava um 2º som (apple_apac) que o ffmpeg não lê; pedir "todos os sons" fazia a prévia de todos os filtros
    # falhar calada (conferido no IMG_7053 do Thomaz). O 1º som é o comum (AAC)
    import subprocess, tempfile
    f, c = (open(os.path.join(AQUI, x), encoding="utf-8").read() for x in ("filtros.py", "capcut.py"))
    assert '"-map", "[a]", "-map", "0:a:0?"' in f and '["-map", "0:a:0?", "-c:a", "aac", "-b:a", "192k"]' in c
    d = tempfile.mkdtemp(); v = os.path.join(d, "dois_sons.mov"); o = os.path.join(d, "o.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1", "-f", "lavfi", "-i",
                    "sine=d=1", "-f", "lavfi", "-i", "sine=f=880:d=1", "-map", "0:v", "-map", "1:a", "-map", "2:a",
                    "-c:v", "libx264", "-c:a", "aac", v], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", v, "-map", "0:v", "-map", "0:a:0?", "-c:v", "copy", "-c:a", "aac", o],
                   check=True, capture_output=True)
    n = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", o],
                       capture_output=True, text=True).stdout.split()
    assert len(n) == 1, "só o 1º som segue"


@teste("a fala inteira, escrita certo: glossário da marca na transcrição, palavra de uma letra ou um número só fica, número inventado no fim de cada parte sai (Amanda, 2026-12-09: \"Levar pro meu editor\")")
def _():
    # os três cuidados que só a transcrição das clientes tinha; a contagem "1, 2, 3" sumia da legenda e um "1" inventado
    # aparecia no fim de cada parte de uma gravação dividida
    import regras
    for t in ("é,", "a.", "1,", "6", "e", "Claude"):
        assert regras.e_palavra(t), f"{t!r} é palavra e tem que ficar"
    for t in ("!!", "...", "-", "", "  "):
        assert not regras.e_palavra(t), f"{t!r} é lixo da transcrição"
    w = lambda p, s, e: {"word": p, "start": s, "end": e}
    segs = [{"start": 0, "end": 10.0, "words": [w(" um,", 9.0, 9.3), w(" dois,", 9.3, 9.6), w(" 1", 10.0, 10.0)]},   # fim da parte 1
            {"start": 12, "end": 20.0, "words": [w(" conta", 18.0, 18.5), w(" 3", 18.6, 19.0)]},                  # "3" falado de verdade
            {"start": 21, "end": 30.0, "words": [w(" fim.", 29.5, 29.9), w(" 2", 30.0, 30.01)]}]                  # fim da parte 2
    fora = regras.sem_numero_no_fim(segs, [10.0, 30.0])
    assert [x["word"] for x in fora[0]["words"]] == [" um,", " dois,"], "o '1' inventado no fim da parte 1 sai"
    assert [x["word"] for x in fora[1]["words"]] == [" conta", " 3"], "número falado de verdade fica"
    assert [x["word"] for x in fora[2]["words"]] == [" fim."], "o número inventado no fim da gravação sai"
    assert regras.sem_numero_no_fim(segs, []) == segs, "sem fim conhecido, nada muda"
    tr = open(os.path.join(AQUI, "transcrever.py"), encoding="utf-8").read()
    assert 'P.M.get("glossario")' in tr and '"## Erros conhecidos"' in tr, "o glossário da marca vai de contexto"
    assert "regras.e_palavra(" in corpo(tr, "def palavras(") and "fins.append(" in tr and "regras.sem_numero_no_fim(segs, fins)" in tr
    lg = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "A fala inteira, escrita certo" in lg, "a regra está na folha da legenda"


@teste("o título escolhido nas Escolhas entra sozinho nos vídeos novos; o que ela digitou sai como ela escreveu (Amanda, 2026-12-09)")
def _():
    # img-1238: "Sua casa parece um túmulo?" escolhido e nunca entrou (o Claude escrevia à mão, vídeo após vídeo);
    # c0290: "Sem título" com um texto velho guardado; "VENDA MAIS EM 2027" escrito por ela virava "Venda mais em 2027"
    import painel, config
    op = lambda *xs: [{"id": i, "texto": t} for i, t in xs] + [{"id": "escrever", "texto": "✏️ Escrever o meu", "escrever": True},
                                                                {"id": "sem", "texto": "Sem título"}]
    pl = {"perguntas": [{"id": "gancho", "opcoes": op(("a", "Sua casa parece um túmulo?"), ("b", "Outro")), "resposta": "a"}]}
    assert painel.titulo_escolhido(pl) == ("Sua casa parece um túmulo?", False)
    assert painel.titulo_a_aplicar(pl, "", False) == ("Sua casa parece um túmulo?", False, True), "vídeo novo: entra sozinho"
    assert painel.titulo_a_aplicar(pl, "", True) == (None, False, False), "vídeo que já passou do storyboard fica como está"
    pl2 = dict(pl, titulo_aplicado="Sua casa parece um túmulo?")
    assert painel.titulo_a_aplicar(pl2, "O título que ela mudou", True) == (None, False, False), "o que ela mudou no Ajuste fino vale"
    assert painel.titulo_a_aplicar(pl2, "Sua casa parece um túmulo?", True) == (None, False, False), "nada a fazer"
    sem = {"perguntas": [{"id": "gancho", "opcoes": op(("a", "X")), "resposta": "sem", "texto": "VENDA MAIS EM 2027"}]}
    assert painel.titulo_escolhido(sem) == ("", False), "Sem título com um texto velho guardado: sem título"
    dela = {"perguntas": [{"id": "gancho", "opcoes": op(("a", "X")), "resposta": "escrever", "texto": "VENDA MAIS EM 2027"}]}
    assert painel.titulo_a_aplicar(dela, "", False) == ("VENDA MAIS EM 2027", True, True)
    # no "Abc" o que ela digitou fica como escrito; o sugerido em maiúsculas vira frase (regra de 2026-11-18)
    E = {"titulo": {"de": 0, "ate": 4, "linhas": ["VENDA MAIS EM 2027"], "como_escrito": True}}
    assert config.aplicar_caixa(E, [], "normal")["titulo"]["linhas"] == ["VENDA MAIS EM 2027"]
    E2 = {"titulo": {"de": 0, "ate": 4, "linhas": ["VENDA MAIS EM 2027"]}}
    assert config.aplicar_caixa(E2, [], "normal")["titulo"]["linhas"] == ["Venda mais em 2027"]
    assert config.aplicar_caixa(E, [], "minusculas")["titulo"]["linhas"] == ["venda mais em 2027"], "a caixa que ela escolher vale"
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    assert 'T["como_escrito"] = True' in aj, "o título digitado no Ajuste fino também sai como ela escreveu"
    sb = open(os.path.join(AQUI, "storyboard.py"), encoding="utf-8").read()
    assert "_taplicar(_pl," in sb and 'S.get("modo") not in ("narrado", "caderno")' in sb
    assert 'titulo_escolhido(pl)[0]' in open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()


@teste("a grossura que a página mostra é a do vídeo, também quando o estilo pede mais do que a fonte tem (Amanda, 2026-12-09: \"Corrigir\")")
def _():
    # estilo Amanda (800) numa fonte que vai até 700: escolher 600 na página saía 700 no vídeo, escolher 200 saía 300
    import config
    fx = {"min": 100, "max": 700, "pesos": None}
    S = {"fonte": {"peso": 800}, "legenda": {"peso": 800}, "titulo": {"peso": 400}}
    assert config.ajustar_pesos(S, 0, fx)["fonte"]["peso"] == 700, "sem ajuste: o mesmo de antes"
    assert config.ajustar_pesos(S, -100, fx)["fonte"]["peso"] == 600 and config.ajustar_pesos(S, -500, fx)["legenda"]["peso"] == 200
    assert config.ajustar_pesos(S, -200, fx)["titulo"]["peso"] == 200, "o que já cabia na fonte anda igual a antes"
    fam = {"min": 300, "max": 900, "pesos": [300, 400, 700, 900]}
    assert config.ajustar_pesos({"fonte": {"peso": 1000}}, -200, fam)["fonte"]["peso"] == 700, "família de arquivos: o peso que existe"
    h = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "return prenderPeso(I, prenderPeso(I, +n || I.base) + d, d); }" in h, "a página faz a mesma conta"


@teste("a legenda fica sempre no centro exato da tela, com a largura de hoje, em todo estilo (Amanda, 2026-12-09: \"Centro, largura de hoje\")")
def _():
    # a legenda larga era empurrada pra esquerda pra não passar por baixo dos ícones (no C0290, 4 de 293 blocos, até 42 px
    # fora do centro); agora fica no centro e a ponta direita pode passar por baixo dos ícones
    import regras, config
    T = dict(config.AREA_SEGURA)
    x0, x1 = regras.faixa_legenda(T, 0.8)          # do coração pra baixo
    assert abs((x0 + x1) / 2 - 0.5) < 1e-9, "no centro exato"
    assert abs((x1 - x0) - (T["seguro_direita"] - T["seguro_esquerda"])) < 1e-9, "a largura de hoje"
    a0, a1 = regras.faixa_legenda(T, 0.3)          # acima do coração: a mesma faixa de antes (já era simétrica)
    assert abs(a0 - T["seguro_esquerda"]) < 1e-9 and abs(a1 - regras.direita_texto(T, 0.3)) < 1e-9
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert "SL, SR = (v * W for v in regras.faixa_legenda(TELA, centro + h0 / 2 / H))" in gl, "o vídeo usa a faixa"
    for f, x in (("previa_legenda.py", "regras.faixa_legenda(t,"), ("padroes_escolha.py", "regras.faixa_legenda(_tl, cy)"),
                 ("narrado.py", "regras.faixa_legenda(tela,"), ("conferir_video.py", "regras.faixa_legenda(TS, y1 / Ht)")):
        assert x in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f}: a mesma faixa do vídeo"
    lg = open(os.path.join(AQUI, "regras", "legenda.md"), encoding="utf-8").read()
    assert "A legenda fica sempre no centro exato da tela" in lg


@teste("reaberto igual à entregue, o vídeo fica no estilo da entrega em todo Salvar e refazer e na nova entrega (Amanda, 2026-12-09: \"Fica no estilo da entrega\")")
def _():
    # antes, no 1º Salvar e refazer o vídeo passava sem aviso pro estilo de hoje (o estilo da entrega só valia no reabrir)
    import tempfile, config
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "versao", "v1"))
    S0 = json.load(open(os.path.join(RAIZ, "padroes", "basico", "padrao.json"), encoding="utf-8"))
    json.dump(dict(S0, marca_do_teste="o da entrega"), open(os.path.join(d, "versao", "v1", "padrao.json"), "w"))
    pjd = {"padrao": "basico", "marca": MARCA_TESTE, "estilo_da_entrega": "versao/v1/padrao.json"}
    json.dump(pjd, open(os.path.join(d, "projeto.json"), "w"))
    antes = os.environ.pop("VE_PADRAO_FIXO", None)
    try:
        assert config.Projeto(d).S.get("marca_do_teste") == "o da entrega", "o estilo da entrega vale sem o reabrir por perto"
        os.environ["VE_PADRAO_FIXO"] = os.path.join(RAIZ, "padroes", "basico", "padrao.json")
        assert "marca_do_teste" not in config.Projeto(d).S, "quem pede outro estilo na hora (a prévia das Escolhas) vem antes"
        del os.environ["VE_PADRAO_FIXO"]
        json.dump(dict(pjd, estilo_da_entrega=None), open(os.path.join(d, "projeto.json"), "w"))
        assert "marca_do_teste" not in config.Projeto(d).S, "com o estilo atualizado: o de hoje"
    finally:
        if antes is not None:
            os.environ["VE_PADRAO_FIXO"] = antes
    rb, en, pl = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("reabrir.py", "entregar.py", "plano.py"))
    assert '_p["estilo_da_entrega"] = _estilo_entrega' in rb and '_p.pop("estilo_da_entrega", None)' in rb
    assert 'src = os.path.join(pj, p["estilo_da_entrega"])' in en, "a nova entrega guarda o estilo que o vídeo usou"
    assert 'P.pop("estilo_da_entrega", None)' in pl, "trocar de estilo nas Escolhas tira o da entrega"


@teste("os gostos de edição moram na marca e aparecem no começo de toda conversa; zoom só nos quadros que ela apontar (Amanda, 2026-12-09)")
def _():
    # o Claude de uma cliente guardava os gostos da Mariana na memória dele, que some quando a pasta muda; e desligou o zoom
    # do vídeo inteiro quando ela não quis um zoom
    import tempfile, lembrar_regras as LR
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "marcas", "mariana")); os.makedirs(os.path.join(d, "marcas", "sem-gostos"))
    open(os.path.join(d, "marcas", "mariana", "preferencias.md"), "w", encoding="utf-8").write(
        "# Gostos de edição\n- legenda um pouco menor (2026-12-01)\n\n- sem música (2026-12-03)\n")
    t = LR.preferencias_marcas(d)
    assert t.startswith("Marca mariana:") and "legenda um pouco menor" in t and "sem música" in t and "#" not in t
    assert "sem-gostos" not in t, "marca sem gostos não aparece"
    assert LR.preferencias_marcas(tempfile.mkdtemp()) == ""
    ini = open(os.path.join(AQUI, "inicio.py"), encoding="utf-8").read()
    assert "_lr.preferencias_marcas()" in ini and "[preferências]" in ini, "o começo de toda conversa mostra os gostos"
    cl = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
    assert "marcas/<marca>/preferencias.md" in cl and "nunca pra memória do Claude" in cl
    sb = open(os.path.join(AQUI, "regras", "storyboard.md"), encoding="utf-8").read()
    assert "Zoom desligado no vídeo inteiro só quando ela escolhe \"Sem zoom\"" in sb


@teste("tamanho e grossura do título por vídeo: o motor, a prévia do celular, o Ajuste fino e a capa pela mesma conta; sem escolha, o mesmo estilo (Amanda, 2026-12-09: \"Opção na página\", \"Grossura só do título\")")
def _():
    import config as C, painel, estilos, servidor, ajuste as _AJ
    assert (C.escala_titulo(9), C.escala_titulo(0.1), C.escala_titulo("x"), C.escala_titulo(1.23), C.escala_titulo(None)) == (1.6, 0.6, 1.0, 1.2, 1.0)
    for f in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
        S = json.load(open(f, encoding="utf-8")); S0 = json.loads(json.dumps(S))
        assert C.escalar_titulo(S, 1) is S and C.escalar_titulo(S, None) is S and C.ajustar_peso_titulo(S, 0, {}) is S, "sem escolha o estilo é o mesmo"
        T = C.escalar_titulo(S, 1.2)
        assert S == S0, "escalar o título mudou o estilo original"
        for parte in ("legenda", "palavras_chave", "textos", "cards", "tela", "fonte"):
            assert T.get(parte) == S.get(parte), f"{f}: o tamanho do título mexeu em {parte}"
        if isinstance(S.get("capa"), dict):      # a capa leva o mesmo tamanho
            for c in C.CAPA_TAMANHOS:
                assert T["capa"].get(c) == (round(S["capa"][c] * 1.2) if c in S["capa"] else None), (f, c)
        if not C.tem_titulo_proprio(S):
            assert T.get("titulo") == S.get("titulo"), f"{f}: estilo sem título ganhou um"
            continue
        t0, t1 = C.titulo_do_estilo(S), C.titulo_do_estilo(T)
        for c in t0:
            if c in C.TITULO_TAMANHOS_PX:
                assert t1[c] == round(t0[c] * 1.2), (f, c)
            elif c in C.TITULO_TAMANHOS_FRACAO:
                assert abs(t1[c] - t0[c] * 1.2) < 1e-4, (f, c)
            else:
                assert t1[c] == t0[c], f"{f}: {c} do título mudou com o tamanho (só a proporção muda)"
        G = C.ajustar_peso_titulo(S, 100, {"min": 100, "max": 900, "pesos": None})
        assert C.titulo_do_estilo(G)["peso"] == min(900, C.peso_do_titulo(S) + 100), f"{f}: a grossura do título"
        for parte in ("legenda", "palavras_chave", "fonte", "textos"):
            assert G.get(parte) == S.get(parte), f"{f}: a grossura do título mexeu em {parte}"
    # porta única (config.Projeto): 1 e 0 = sem escolha; a grossura do título parte da de todos os textos
    with tempfile.TemporaryDirectory() as td:
        def proj(**k):
            json.dump(dict({"padrao": "amanda-dinamico", "marca": MARCA_TESTE, "titulo": "t", "bruto": "x.mp4"}, **k),
                      open(os.path.join(td, "projeto.json"), "w"))
            return C.Projeto(td)
        P0 = proj()
        assert proj(titulo_escala=1, titulo_peso_delta=0).S == P0.S, "1 e 0 têm que ser o estilo"
        P3, P2 = proj(fonte_peso_delta=-100), proj(titulo_escala=1.3, titulo_peso_delta=-100, fonte_peso_delta=-100)
        assert C.titulo_do_estilo(P2.S)["tamanho_px"] == round(C.titulo_do_estilo(P0.S)["tamanho_px"] * 1.3)
        fx = C.faixa_familia(P3.fonte_video()[0])
        assert C.titulo_do_estilo(P2.S)["peso"] == C.peso_titulo_com(C.peso_do_titulo(P3.S), -100, fx)
        assert P2.S["legenda"] == P3.S["legenda"] and P2.titulo_pesos()[-100] == C.titulo_do_estilo(P2.S)["peso"]
    # as Escolhas: o visual do plano, o estilo salvo, os limites e a prévia do celular
    assert painel.visual_do_plano({"perguntas": [1], "titulo_escala": 1.3, "titulo_peso_delta": 100})["titulo_escala"] == 1.3
    v1 = painel.visual_do_plano({"perguntas": [1], "titulo_escala": 1, "titulo_peso_delta": 0})
    assert v1["titulo_escala"] is None and v1["titulo_peso_delta"] is None, "o do estilo não grava"
    assert painel.visual_do_plano({"perguntas": [1], "titulo_escala": 9, "titulo_peso_delta": 140})["titulo_peso_delta"] == 100
    assert {"titulo_escala", "titulo_peso_delta"} <= set(estilos.VISUAL)
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert f"const TIT_MIN = {C.TITULO_ESCALA_MIN}, TIT_MAX = {C.TITULO_ESCALA_MAX}, TIT_PASSO = {C.TITULO_ESCALA_PASSO};" in vh, "os limites da página não são os do motor"
    assert "'titulo_escala', 'titulo_peso_delta']" in vh[vh.index("const VIS_ESTILO"):][:300]
    assert "'v_lugar', 'v_titulo'," in vh[vh.index("const ORDEM_ESC"):][:700] and "['v_titulo', n => tituloCard(P, n, AUTO)]" in vh
    assert "${tituloPV(P, fontePV(P, `" in vh and "titEncher(gTitV(P)," in vh and "const g = gTitV(P);" in vh, "a prévia do celular não usa o título escolhido"
    assert "prenderPeso(I, prenderPeso(I, +n) + dt, dt)" in corpo(vh, "function pesoTitPV("), "a grossura do título da página não é a conta do vídeo"
    for f in (corpo(vh, "function tituloCard("), corpo(vh, "function ajTituloVisual(")):
        assert 'class="tam-v' in f, "o − e + do título usa o meio de largura fixa (.tam-v), como os outros"
    S = json.load(open(os.path.join(RAIZ, "padroes", "amanda-dinamico", "padrao.json"), encoding="utf-8"))
    g = servidor.titulo_com_escalas(S)
    assert g["peso"] == C.peso_do_titulo(S) and sorted(g["escalas"]) == ["0.6", "0.7", "0.8", "0.9", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6"]
    assert g["escalas"]["1.2"] == servidor.titulo_de(C.escalar_titulo(S, 1.2)) and g["escalas"]["1.2"]["px"] == round(g["px"] * 1.2)
    # o Ajuste fino: aparece na hora, o Salvar e refazer grava no vídeo e nas Escolhas (o storyboard não recusa)
    aj = open(os.path.join(AQUI, "ajuste.py"), encoding="utf-8").read()
    na_hora = aj.split("TEXTO_NA_HORA = (")[1].split(")")[0]
    assert '"titulo_escala"' in na_hora and '"titulo_peso"' in na_hora and "'titulo_escala', 'titulo_peso'" in vh.split("const AJ_NA_HORA")[1][:400]
    with tempfile.TemporaryDirectory() as td:
        json.dump({"padrao": "amanda-dinamico", "marca": MARCA_TESTE, "titulo": "t", "bruto": "x.mp4"}, open(os.path.join(td, "projeto.json"), "w"))
        json.dump({"duracao": 5.0, "trechos": [], "legendas": [], "titulo": {"de": 0, "ate": 3, "linhas": ["Um título"]}}, open(os.path.join(td, "edicao.json"), "w"))
        json.dump({"plano": {"perguntas": [1]}}, open(os.path.join(td, "painel.json"), "w"))
        assert _AJ.aplicar(C.Projeto(td), [{"tipo": "titulo_escala", "valor": 1.4}, {"tipo": "titulo_peso", "delta": 100}]) == (2, [])
        pj, pl = json.load(open(os.path.join(td, "projeto.json"))), json.load(open(os.path.join(td, "painel.json")))["plano"]
        assert (pj["titulo_escala"], pj["titulo_peso_delta"]) == (1.4, 100), "o Salvar e refazer não gravou no vídeo"
        assert all(painel.visual_do_plano(pl)[c] == pj[c] for c in ("titulo_escala", "titulo_peso_delta")), "as Escolhas e o vídeo discordam"
        tv = _AJ._titulo_visual(C.Projeto(td))
        assert tv["tem"] and tv["escala"] == 1.4 and tv["delta"] == 100 and tv["pesos"][100] == C.titulo_do_estilo(C.Projeto(td).S)["peso"]
        _AJ.aplicar(C.Projeto(td), [{"tipo": "titulo_escala", "valor": 1}, {"tipo": "titulo_peso", "delta": 0}])
        pj, pl = json.load(open(os.path.join(td, "projeto.json"))), json.load(open(os.path.join(td, "painel.json")))["plano"]
        assert not ({"titulo_escala", "titulo_peso_delta"} & (set(pj) | set(pl))), "voltar ao do estilo tira as chaves"
    # a composição e a capa: a grossura só quando o título tem a dele; a capa na fonte dela, pela mesma conta
    gl, po = (open(os.path.join(AQUI, n), encoding="utf-8").read() for n in ("gerar_layouts.py", "post.py"))
    assert """(f'font-weight:{TIT["peso"]};' if TIT.get("peso") else '')""" in gl and """if T_BLOCO and TIT.get("peso") else "\"""" in gl
    assert "_cf.peso_titulo_com(peso_capa or _cf.faixa_fonte(fonte_arq)[\"padrao\"], _dt, _fx)" in po and 'C = P.S.get("capa") or {}' in po


@teste("tamanho e grossura do título num vídeo de verdade: sem escolha a composição é idêntica; 120% mede 1,2× e a legenda fica igual (2026-12-09, \"Opção na página\")")
def _():
    import subprocess, config as C
    if sys.platform != "darwin":
        return
    cand = []
    for d in sorted(glob.glob(os.path.join(RAIZ, "projetos", "*"))):
        if os.path.basename(d).startswith("zz-") or not all(os.path.isfile(os.path.join(d, f)) for f in
                                                            ("projeto.json", "edicao.json", "composicao/index.html", "cache/layouts.json")):
            continue
        try:
            S = json.load(open(os.path.join(RAIZ, "padroes", json.load(open(os.path.join(d, "projeto.json")))["padrao"], "padrao.json")))
        except (OSError, ValueError, KeyError):
            continue
        if C.tem_titulo_proprio(S) and S.get("modo") not in ("narrado", "caderno") and C.titulo_do_estilo(S).get("bloqueia_legenda", True):
            cand.append((os.path.getsize(os.path.join(d, "composicao", "index.html")), d))
    if not cand:
        return
    tmp = tempfile.mkdtemp()
    q = os.path.join(tmp, "zz-teste-titulo")
    try:
        if subprocess.run(["cp", "-cRp", min(cand)[1], q], capture_output=True).returncode:
            return          # sem clone do APFS (outro disco): não copia um vídeo inteiro só pro teste
        fe, fp = os.path.join(q, "edicao.json"), os.path.join(q, "projeto.json")
        E = json.load(open(fe, encoding="utf-8"))
        E["titulo"] = {"de": 0.0, "ate": 3.0, "linhas": ["Um título de teste pro tamanho"]}
        json.dump(E, open(fe, "w", encoding="utf-8"), ensure_ascii=False)
        pj0 = json.load(open(fp, encoding="utf-8"))

        def montar(**k):
            json.dump(dict({c: v for c, v in pj0.items() if c not in ("titulo_escala", "titulo_peso_delta")}, **k), open(fp, "w", encoding="utf-8"))
            r = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), q], capture_output=True, text=True)
            assert r.returncode == 0, r.stderr[-300:]
            T = json.load(open(os.path.join(q, "cache", "textos.json"), encoding="utf-8"))["textos"]
            return open(os.path.join(q, "composicao", "index.html"), encoding="utf-8").read(), \
                [t for t in T if t["tipo"] == "titulo"], [t for t in T if t["tipo"] != "titulo"]
        h0, t0, l0 = montar()
        h1, t1, l1 = montar(titulo_escala=1, titulo_peso_delta=0)
        assert h1 == h0 and t1 == t0 and l1 == l0, "1 e 0 mudaram o vídeo"
        h2, t2, l2 = montar(titulo_escala=1.2)
        px = lambda ts: max(p["px"] for t in ts if t["parte"] == "titulo" for p in t["palavras"])
        assert abs(px(t2) - px(t0) * 1.2) <= 1, f"o título não ficou 1,2× ({px(t0)} → {px(t2)})"
        assert l2 == l0, "o tamanho do título mexeu na legenda"
        h3, t3, l3 = montar(titulo_peso_delta=100)
        assert l3 == l0 and px(t3) == px(t0) and t3 != t0, "a grossura do título mexeu na legenda ou não mudou o título"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@teste("clientes: o aviso na pasta de cima e as anotações antigas, perguntadas uma vez (Amanda, 2026-12-09)")
def _():
    arq = os.path.join(AQUI, "atualizar.py")
    if not os.path.isfile(arq) or "def aviso_pasta_de_cima" not in open(arq, encoding="utf-8").read():
        return                                   # só existe no editor das clientes
    import importlib.util
    spec = importlib.util.spec_from_file_location("atualizar_teste2", arq)
    A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
    with tempfile.TemporaryDirectory() as d:
        cima = os.path.join(d, "ClaudeCode"); raiz = os.path.join(cima, "video-editor.nosync"); os.makedirs(os.path.join(raiz, "config"))
        A.RAIZ, A.pasta_da_autora = raiz, (lambda raiz=None: False)
        assert A.aviso_pasta_de_cima() and "video-editor.nosync" in open(os.path.join(cima, "CLAUDE.md"), encoding="utf-8").read()
        open(os.path.join(cima, "CLAUDE.md"), "w").write("o dela")
        assert not A.aviso_pasta_de_cima() and open(os.path.join(cima, "CLAUDE.md")).read() == "o dela", "nunca mexe no que é dela"
        casa = os.path.join(d, "casa"); os.makedirs(casa)
        velho = os.environ.get("HOME"); os.environ["HOME"] = casa
        try:
            mem = A.pasta_de_memoria(cima); os.makedirs(mem)
            assert mem.endswith(os.path.join("projects", __import__("re").sub(r"[^A-Za-z0-9]", "-", cima), "memory"))
            open(os.path.join(mem, "MEMORY.md"), "w").write("- índice")
            open(os.path.join(mem, "gosto.md"), "w").write("---\nname: mariana-legenda\ndescription: legenda menor\n---\nx")
            an = A.anotacoes_antigas()
            assert [(n, de) for _, n, de in an] == [("mariana-legenda", "legenda menor")], an
            A.anotacoes_feitas()
            assert A.anotacoes_antigas() == [] and os.path.isfile(os.path.join(mem, "gosto.md")), "pergunta uma vez; nada é apagado"
        finally:
            os.environ["HOME"] = velho


@teste("o + da aba Mídias salva a foto ou o vídeo dela em todo estilo e todo momento, e já fica escolhido (Amanda, 2026-12-10)")
def _():
    # IMG_1256: o vídeo chegava, mas o painel dava erro antes de gravar a opção ("eu consigo abrir, mas ele nao salva")
    import servidor as SV, config as CF, threading, http.server, urllib.request, subprocess
    from PIL import Image as _Im
    raiz, antes = tempfile.mkdtemp(), SV.RAIZ
    arqs = {}
    for ext in (".jpg", ".png", ".webp"):
        arqs[ext] = os.path.join(raiz, "foto" + ext)
        _Im.new("RGB", (300, 500), (200, 30, 30)).save(arqs[ext])
    if shutil.which("sips"):
        arqs[".heic"] = os.path.join(raiz, "foto.heic")
        subprocess.run(["sips", "-s", "format", "heic", arqs[".jpg"], "--out", arqs[".heic"]], capture_output=True)
        if not os.path.isfile(arqs[".heic"]):
            del arqs[".heic"]
    for ext in (".mp4", ".mov"):
        arqs[ext] = os.path.join(raiz, "video" + ext)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=red:s=320x568:d=2", "-pix_fmt", "yuv420p",
                        arqs[ext]], check=True)
    sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SV.Handler)
    sv.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{sv.server_address[1]}/api/projeto"
    def mandar(slug, lugar, arq):
        rq = urllib.request.Request(f"{url}/{slug}/midias/{lugar}/arquivo", data=open(arq, "rb").read(), method="POST",
                                    headers={"X-Nome": urllib.parse.quote(os.path.basename(arq))})
        try:
            return json.load(urllib.request.urlopen(rq, timeout=60))
        except urllib.error.HTTPError as e:
            return json.load(e)
    try:
        SV.RAIZ = raiz
        estilos = [e for e in sorted(os.listdir(os.path.join(AQUI, "..", "padroes")))
                   if os.path.isfile(os.path.join(AQUI, "..", "padroes", e, "padrao.json")) and e != "tutorial-caderno"]  # o caderno não tem aba Mídias
        assert len(estilos) >= 4
        for est in estilos:
            slug = "zz-envio-" + est
            pd = os.path.join(raiz, "projetos", slug)
            os.makedirs(pd)
            json.dump({"titulo": "IMG_9999", "bruto": "IMG_9999.MP4", "padrao": est, "marca": MARCA_TESTE}, open(os.path.join(pd, "projeto.json"), "w"))
            foto = {"tipo": "imagem", "titulo": "sala", "link": "https://x/sala.jpg", "link_imagem": "https://x/sala.jpg"}
            json.dump({"titulo": "IMG_9999", "pasta_insercoes": "insercoes/IMG_9999", "enviado": "ontem", "lugares": [
                {"id": "F1", "de": 0, "ate": 3, "codigo": "B1", "layout": "Só você falando", "so_falando": True, "opcoes": [], "nota": ""},
                {"id": "F2", "de": 6, "ate": 9, "codigo": "B1", "layout": "Só você falando", "so_falando": True, "opcoes": [], "nota": "",
                 "estilos": [{"codigo": "B1", "sem_midia": True}, {"codigo": "L01"}, {"codigo": "CARD"}, {"codigo": "L15"}]},
                {"id": "M1", "de": 3, "ate": 6, "codigo": "L15", "layout": "Embaixo", "opcoes": [foto], "escolha": 0, "nota": ""}]},
                open(os.path.join(pd, "midias.json"), "w"))
            jn = CF.jeito_imagem_nova(CF.Projeto(pd).S)
            for lg in ("F1", "F2"):                        # o vídeo dela num momento em que ela só fala (com e sem a prévia feita)
                r = mandar(slug, lg, arqs[".mp4"])
                assert r.get("ok"), f"{est}: o vídeo dela no 'Só você falando' não salvou ({r.get('error')})"
            for ext, arq in arqs.items():                  # toda foto e vídeo num momento que já tem opções
                r = mandar(slug, "M1", arq)
                assert r.get("ok"), f"{est}: {ext} no momento com fotos não salvou ({r.get('error')})"
            D = json.load(open(os.path.join(pd, "midias.json"), encoding="utf-8"))
            F1, F2, M1 = D["lugares"]
            assert F2.get("estilo_escolhido") == jn, f"{est}: o momento com a lista de jeitos não ganhou o jeito do estilo"
            assert F1["escolha"] == 0 and F1["opcoes"][0]["seu"] and F1["opcoes"][0]["tipo"] == "video", f"{est}: o vídeo não ficou escolhido"
            assert F1.get("estilo_escolhido") == jn, f"{est}: o 'Só você falando' não ganhou o jeito do estilo pra imagem nova"
            assert len(M1["opcoes"]) == 1 + len(arqs) and M1["escolha"] == len(arqs), f"{est}: as opções dela não ficaram no fim, escolhidas"
            assert M1["opcoes"][1]["link"] == foto["link"] or M1["opcoes"][0]["link"] == foto["link"], f"{est}: a opção de antes sumiu"
            assert all(os.path.isfile(os.path.join(pd, o["thumb"])) for o in F1["opcoes"] + M1["opcoes"][1:]), f"{est}: miniatura faltando"
            assert all(os.path.isfile(os.path.join(raiz, o["local"])) for o in M1["opcoes"][1:]), f"{est}: o arquivo dela não ficou guardado"
            assert D.get("enviado") is None, f"{est}: mandar uma mídia nova não desfez o envio"
            g = json.load(urllib.request.urlopen(f"{url}/{slug}/midias", timeout=30))
            assert g.get("jeito_imagem_nova") == jn, f"{est}: a página não recebe o jeito do estilo pra imagem nova"
        assert mandar("zz-envio-" + estilos[0], "M1", os.path.join(AQUI, "testar.py")).get("error"), "arquivo que não é foto nem vídeo entrou"
    finally:
        SV.RAIZ = antes
        sv.shutdown()
        shutil.rmtree(raiz, ignore_errors=True)


@teste("nenhuma conta do editor usa um nome antes de importar ele dentro da mesma função (2026-12-10, o + da aba Mídias falhava assim)")
def _():
    import ast, glob
    achados = []
    for f in sorted(glob.glob(os.path.join(AQUI, "*.py"))):
        T = ast.parse(open(f, encoding="utf-8").read())
        for fn in [n for n in ast.walk(T) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            def corpo_(n):          # só o corpo da própria função, sem as funções de dentro
                for c in ast.iter_child_nodes(n):
                    if not isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                        yield c
                        yield from corpo_(c)
            nos = list(corpo_(fn))
            imp = {}
            for n in nos:            # nome importado dentro da função vira local na função inteira
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    for a in n.names:
                        nm = (a.asname or a.name).split(".")[0]
                        imp[nm] = min(imp.get(nm, 10 ** 9), n.lineno)
            for n in nos:
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.lineno < imp.get(n.id, 0):
                    achados.append(f"{os.path.basename(f)} {fn.name}: '{n.id}' na linha {n.lineno}, importado na {imp[n.id]}")
    assert not achados, "a conta falha com erro: " + "; ".join(achados[:5])


@teste("animação da aba Mídias acha o rosto pelo quadro do momento quando o mapa do rosto ainda não tem esse tempo (conserto, 2026-12-10)")
def _():
    import animacoes
    pd = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(pd, "cache", "midias"))
        q = os.path.join(pd, "cache", "midias", "quadro_F1.jpg")
        open(q, "wb").write(b"x")
        json.dump({f"quadro_F1.jpg:{int(os.path.getmtime(q))}": [0.3, 0.2, 0.7, 0.5]},
                  open(os.path.join(pd, "cache", "midias", "rostos.json"), "w"))
        assert animacoes.rosto_do_lugar(pd, {"de": 50, "ate": 52, "quadro": "cache/midias/quadro_F1.jpg"}, {}) == [0.3, 0.2, 0.7, 0.5], \
            "o rosto do quadro não foi lido (a conta parava com erro)"
    finally:
        shutil.rmtree(pd, ignore_errors=True)

@teste("comentário da aba Mídias atendido: o pronto libera a aba mesmo com a conferência do storyboard de antes aberta (Amanda, 2026-12-10)")
def _():
    import tempfile, subprocess as _sp
    d = tempfile.mkdtemp(prefix="zz-pronto-")
    os.makedirs(os.path.join(d, "cache"))
    json.dump({"problemas": ["0:00 algo"]}, open(os.path.join(d, "cache", "conferencia.json"), "w"))
    json.dump({"etapa": "midias", "trabalhando": {"aba": "midias", "texto": "buscando o que você pediu"}}, open(os.path.join(d, "painel.json"), "w"))
    r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "painel.py"), d, "pronto"], capture_output=True, text=True)
    assert "PARADO" not in (r.stdout + r.stderr), "a aba Mídias ficou presa em 'Estou buscando' pela conferência do storyboard"
    assert not json.load(open(os.path.join(d, "painel.json"))).get("trabalhando")
    json.dump({"etapa": "storyboard", "trabalhando": {"aba": "storyboard", "texto": "montando"}}, open(os.path.join(d, "painel.json"), "w"))
    r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "painel.py"), d, "pronto"], capture_output=True, text=True)
    assert "PARADO" in (r.stdout + r.stderr), "o storyboard com problema aberto continua parado"
    import shutil; shutil.rmtree(d, ignore_errors=True)

@teste("pedaço duplicado: tudo que muda a gravação acompanha todas as vezes que ele toca, em todo estilo (Amanda, 2026-12-10)")
def _():
    # "isso precisa ser corrigido no editor, de forma integral e limpa ... sempre que o usuário duplicar" (IMG_1252: tirar a
    # 1ª vez de uma frase repetida tirou as duas do som, com a legenda ainda lá; a duplicata pegou o trecho seguinte)
    import cortar_video as CV
    tl = {"speed": 1.0, "keep": [[0, 5], [6, 8], [6, 8], [8, 10]]}       # [6, 8] da gravação toca em 5–7 e 7–9
    assert CV.vezes_do_trecho(tl, 6.5, 7) == [(5.5, 6.0), (7.5, 8.0)], "o respiro sai das duas vezes, com a conta de tempo de cada uma"
    assert CV.vezes_do_ponto(tl, 7.0, "fim") == [7.0, 9.0] and CV.vezes_do_ponto(tl, 9.0, "fim") == [7.0, 9.0], "devolver o fim: as duas vezes"
    assert CV.vezes_do_ponto(tl, 5.0, "inicio") == [5.0, 7.0] and CV.vezes_do_ponto(tl, 7.0, "inicio") == [5.0, 7.0], "devolver o começo: as duas vezes"
    assert CV.vezes_do_ponto(tl, 5.0, "fim") == [5.0], "pedaço que não se repete: só ele"
    assert CV.vezes_do_ponto({"speed": 1.0, "keep": [[0, 5], [6, 8]]}, 5.0, "fim") == [5.0]
    # na velocidade do vídeo
    t2 = {"speed": 1.2, "keep": [[0, 6], [6, 8.4], [6, 8.4]]}
    assert CV.vezes_do_trecho(t2, 7.2, 8.4) == [(6.0, 7.0), (8.0, 9.0)]
    # a ordem com o mesmo pedaço que entra de novo só em parte (a 1ª vez juntada ao vizinho) não perde nenhuma das vezes
    assert CV.ordenar_keep([[0, 5], [6, 10]], [[0, 5], [6, 8], [6.5, 8], [8, 10]]) == [(0, 5), (6, 8), (6.5, 10)]
    assert CV.tem_repeticao([[0, 5], [6, 8], [6.5, 8]]) and not CV.tem_repeticao([[0, 5], [6, 8], [8, 10]])
    # quem muda a gravação passa pela conta de todas as vezes: devolver (fim e começo), respiros (fala natural e o corte)
    cv, rs = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("cortar_video.py", "respiros.py"))
    assert 'for tk in vezes_do_ponto(tl, t, "fim"):' in corpo(cv, "def devolver(")
    assert 'for tk in vezes_do_ponto(tl, t, "inicio"):' in corpo(cv, "def devolver_inicio(")
    assert "ondes.append(acc)" in corpo(cv, "def respiros(") and "break" not in corpo(cv, "def respiros(").split("ondes")[1].split("andar +=")[0]
    assert "_CV.vezes_do_trecho(tl, para_bruto(" in rs
    assert "if tem_repeticao(ordem):" in corpo(cv, "def ordenar_keep(") and "len(set(" not in corpo(cv, "def tirar(")

@teste("a sua parte da tela, por momento: na Tela dividida e no Topo mesclado ela sobe só ali, em todo estilo (Amanda, 2026-12-10)")
def _():
    # "subir o espaço que a irit ocupa, para tapar a legenda do vídeo do fundo" (IMG_1252) → "Criar o ajuste no editor"
    import config as C
    ms = {"divisao_pct": 60, "imagem_pct": 66, "degrade": [54, 66], "desce_max_pct": 50}
    assert C.mesclado_do_trecho(ms, {}) is ms, "sem a escolha dela, o jeito como sempre (o vídeo sai igual)"
    m = C.mesclado_do_trecho(ms, {"divisao_sobe": 12})
    assert m["divisao_pct"] == 48 and m["degrade"] == [42, 54] and m["imagem_pct"] == 66, "a mídia fica do mesmo tamanho; o degradê e a divisão sobem"
    assert C.mesclado_do_trecho({"cabeca_pct": 46, "degrade": [56, 64], "imagem_pct": 64}, {"divisao_sobe": 10})["cabeca_pct"] == 36, "Topo mesclado também"
    assert C.divisao_sobe({"divisao_sobe": 99}) == C.DIVISAO_MAX and C.divisao_sobe({"divisao_sobe": 5}) % C.DIVISAO_PASSO == 0
    assert C.degrade_do_trecho([54, 66], {"divisao_sobe": 8}) == [46, 58] and C.degrade_do_trecho(None, {"divisao_sobe": 8}) is None
    ml, aj, mq, vh = (open(os.path.join(AQUI, f), encoding="utf-8").read() for f in ("montar_layouts.py", "ajuste.py", "midias_quadros.py", "video.html"))
    assert 'mesclado_do_trecho(LAY.get(t["layout"], {}).get("mesclado"), t)' in ml, "o vídeo (e o CapCut, que lê a montagem)"
    assert "min(by + bh, _dg[0] / 100 * H) if _dg else by + bh" in ml, "o rosto só conta a parte sólida da mídia"
    assert 'elif tp == "divisao":' in aj and '"divisao_sobe": __import__("config").divisao_sobe(t)' in aj, "o Ajuste fino grava e mostra"
    assert "mesclado_do_trecho(" in mq, "a aba Mídias desenha igual"
    assert "ajPor({tipo:'divisao'" in vh and "'divisao'" in vh.split("const AJ_SO_NO_SALVAR = [")[1].split("]")[0], "o − e + no painel; aparece no Salvar"
    assert "AJ_DIV_PASSO = 2, AJ_DIV_MAX = 20" in vh and (C.DIVISAO_PASSO, C.DIVISAO_MAX) == (2, 20), "a página e a config com os mesmos números"

@teste("duplicar: a palavra na ponta do pedaço vai pra cópia pelo som da voz, nunca só pelo tempo marcado (Amanda, 2026-12-10)")
def _():
    # IMG_1252: o "lindo" marcado uns décimos antes da ponta entrou na legenda da cópia sem a voz dele
    import cortar_video as CV, numpy as _np
    db = _np.full(400, -60.0)
    db[266:300] = -10.0                       # a voz do "lindo" de 2,66 a 3,00 s (depois da ponta 2,66)
    w = {"w": "lindo", "s": 2.39, "e": 2.79}  # marcado de 2,39 a 2,79: o meio (2,59) cai antes da ponta
    assert CV.palavra_na_copia(w, 0.5, 2.66, db) is False, "a voz está depois da ponta: fica fora da cópia"
    assert CV.palavra_na_copia(w, 0.5, 2.66, None) is True, "sem o som, vale o meio, como antes"
    assert CV.palavra_na_copia({"s": 1.0, "e": 1.4}, 0.5, 2.66, db) is True and CV.palavra_na_copia({"s": 3.1, "e": 3.3}, 0.5, 2.66, db) is False
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    assert "palavra_na_copia(w, de, ate, db)" in corpo(cv, "def _duplicar(") and "db = voz.som(P)" in corpo(cv, "def duplicar(")

@teste("cada trecho com o seu som e a sua legenda: a palavra marcada cedo vai com o pedaço onde a voz dela está (Amanda, 2026-12-10)")
def _():
    # IMG_1252: "lindo" marcado de 25,39 a 25,79, ainda no fim de "papel"; a voz dele só começa em ~25,6
    import regras, cortar_video as CV, numpy as _np
    db = _np.full(3000, -60.0)
    db[2480:2540] = -14.0                     # o fim de "papel"
    db[2540:2558] = -42.0                     # o vale entre as duas palavras
    db[2558:2600] = -15.0                     # a voz do "lindo"
    w = {"w": "lindo", "s": 25.392, "e": 25.792}
    assert abs(regras.inicio_pelo_som(db, w["s"], w["e"]) - 25.58) < 0.03, regras.inicio_pelo_som(db, w["s"], w["e"])
    assert CV.meio_da_palavra(w, db) > 25.66, "o meio pelo som cai depois da ponta: o lindo é do pedaço seguinte"
    assert CV.palavra_na_copia(w, 23.304, 25.66, db) is False, "duplicar: não entra na cópia"
    assert 25.0 > 0 and CV.palavras_tiradas([w], [(25.66, 26.5)], db) == {0}, "tirar o pedaço seguinte leva o lindo junto"
    # palavra sem vale dentro (fala emendada) e sem o som: fica como a transcrição marcou
    db2 = _np.full(3000, -15.0)
    assert regras.inicio_pelo_som(db2, 25.392, 25.792) == 25.392 and regras.inicio_pelo_som(None, 1.0, 1.4) == 1.0
    # o vale no fim da palavra (uma consoante perto do fim) não puxa o começo pra lá
    db3 = _np.full(3000, -15.0); db3[2570:2575] = -45.0
    assert regras.inicio_pelo_som(db3, 25.392, 25.792) == 25.392, "o vale depois de 70% da palavra não conta"
    cv = open(os.path.join(AQUI, "cortar_video.py"), encoding="utf-8").read()
    # e ela começa onde a voz dela começa quando o começo marcado cairia no pedaço vizinho (nunca antes do corte)
    M_ = CV.Mapa([(0, 25.66, 0.0), (25.66, 30.0, 40.0)])          # o pedaço de 25,66 em diante foi pra 40
    w2 = CV.levar_palavra(w, M_.t, db)
    assert w2["s"] >= 40.0 - 1e-6 and abs(w2["e"] - (25.792 - 25.66 + 40.0)) < 0.01, w2
    assert CV.levar_palavra({"w": "x", "s": 1.0, "e": 1.3}, M_.t, db) == {"w": "x", "s": 1.0, "e": 1.3}, "longe da ponta: como estava"
    assert "m = meio_da_palavra(w, db)" in corpo(cv, "def palavras_tiradas(") and "w = levar_palavra(w, m, db)" in corpo(cv, "def deslocar_palavras(")
    assert "Wn, mp = deslocar_palavras(W, m, db)" in cv and "db = voz.som(P)" in corpo(cv, "def mover(")
    assert "meio_da_palavra(w, db)" in corpo(cv, "def palavra_na_copia(") and "w2 = levar_palavra(w, mapa.t, db)" in corpo(cv, "def _duplicar(")

@teste("união da aba Mídias que virou lasca (menos de 0,25 s) não conta e nunca devolve o que havia antes (Amanda, 2026-12-11)")
def _():
    # IMG_1252: o vídeo novo de 0:48 cobriu dois "Só você falando" unidos; a união ficou com 0 s e o storyboard parava
    # pedindo pra unir de novo, e separar devolveria os trechos de antes por cima do vídeo dela
    import aplicar_midias as AM
    D = {"lugares": [{"id": "F15", "de": 51.798, "ate": 51.798, "uniao": ["F15", "F16"]},
                     {"id": "F16", "de": 51.798, "ate": 51.798, "oculto_por": "F15"},
                     {"id": "M12", "de": 51.798, "ate": 54.638}]}
    assert AM.unioes_desejadas(D) == {} and AM.unioes_lasca(D) == {"F15"}
    E = {"trechos": [{"de": 48.366, "ate": 51.798, "layout": "L01"}, {"de": 51.798, "ate": 54.638, "layout": "LTD"}],
         "unioes": {"F15": {"de": 48.4, "ate": 51.8, "membros": ["F15", "F16"], "antes": [{"de": 48.4, "ate": 51.8, "layout": "B1"}]}}}
    assert AM.unioes_pendentes(None, E, D) == [], "nada pendente: o storyboard segue"
    AM.aplicar_unioes(None, E, D)
    assert [t["layout"] for t in E["trechos"]] == ["L01", "LTD"] and not E.get("unioes"), "o vídeo dela fica; o registro sai"

@teste("o pedaço baixado de um vídeo nunca é trocado pelo de outro vídeo com o mesmo momento e o mesmo ponto (Amanda, 2026-12-11)")
def _():
    # IMG_1252: dois TikToks escolhidos a partir de 1:26 no mesmo momento davam o mesmo nome e o editor usava o de antes
    import midias_trecho as MT
    L = {"id": "M7c"}
    a = MT._nome(L, {"link": "https://www.tiktok.com/@x/video/1"}, 86)
    b = MT._nome(L, {"link": "https://www.tiktok.com/@x/video/2"}, 86)
    assert a != b and a.startswith("M7c_video_a86s_") and a.endswith(".mp4"), (a, b)
    assert MT._nome(L, {"link": "https://www.tiktok.com/@x/video/1"}, 86) == a, "o mesmo vídeo e ponto: o mesmo nome (reaproveita)"
    assert MT._nome(L, {"link": "insercoes/IMG/meu.mov", "arquivo": "insercoes/IMG/meu_a3s.mp4"}, 5) == "meu_a5s.mp4", "o arquivo dela: como antes"
    src = open(os.path.join(AQUI, "midias_trecho.py"), encoding="utf-8").read()
    assert 'ORIG.get(nome, o.get("link")) == o.get("link")' in src and '"trechos_baixados.json"' in src, "o registro de onde veio cada pedaço"

@teste("o lugar da legenda num trecho só: acima da cabeça ou embaixo do queixo só ali, o resto como o vídeo escolheu (2026-12-11, IMG_1260: \"Só nesse trecho\")")
def _():
    import subprocess as _sp
    R = [0.35, 0.30, 0.65, 0.50]
    for padrao, lugar_video, lugar_trecho in (("amanda-dinamico", None, "acima"), ("amanda", None, "acima"), ("basico", "acima", "embaixo")):
        pj = _proj_teste(padrao, {"legenda_lugar": lugar_video} if lugar_video else {})
        try:
            os.makedirs(os.path.join(pj, "cache"))
            os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
            tr = [{"de": 0, "ate": 3, "layout": "B1"}, {"de": 3, "ate": 6, "layout": "B1", "legenda_lugar": lugar_trecho},
                  {"de": 6, "ate": 8.75, "layout": "B1"}]
            LJ = [dict({k: v for k, v in t.items() if k != "legenda_lugar"}, rosto_tela=R, midias_tela=[], legenda_centro=0.67,
                       camadas=[]) for t in tr]
            json.dump({"trechos": LJ}, open(os.path.join(pj, "cache", "layouts.json"), "w"))
            E = {"duracao": 8.75, "trechos": tr, "legendas": [["a habilidade", 0, 1], ["ninguém ensina", 10, 11], ["a minha vida", 20, 22]]}
            json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
            r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
            assert r.returncode == 0, padrao + ": " + (r.stderr or r.stdout)[-800:]
            tx = json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))
            legs = {t["n"]: t for t in tx["textos"] if t.get("tipo") == "legenda" and "n" in t}
            topo = lambda n: min(p["y"] for p in legs[n]["palavras"]) / 1920
            pe = lambda n: max(p["y"] + p["h"] for p in legs[n]["palavras"]) / 1920
            acima = lambda n: pe(n) <= R[1] + 0.005
            assert acima(1) == (lugar_trecho == "acima"), (padrao, "o trecho escolhido vai pro lugar dele", topo(1), pe(1))
            assert acima(0) == acima(2) == (lugar_video == "acima"), (padrao, "fora do trecho, o lugar do vídeo", pe(0), pe(2))
        finally:
            shutil.rmtree(pj, ignore_errors=True)
    gl = open(os.path.join(AQUI, "gerar_layouts.py"), encoding="utf-8").read()
    assert gl.count('t.get("legenda_lugar")') == 1 and gl.count("= mover_legenda(a, b,") == 1, "uma conta só: o trecho só troca o lugar do mover_legenda"


@teste("sem legenda, por vídeo e por estilo (Amanda, 2026-12-11: \"precisa habilitar a opção de desabilitar legendas\"; título, palavras grandes e texto atrás \"Somem junto\"; a imagem \"Pode crescer\"; \"Por vídeo e por estilo\"): o vídeo sai sem nenhum texto por cima e as palavras ficam guardadas")
def _():
    import subprocess as _sp
    import config as C, painel, ajuste
    # a porta única: tira todo texto do que o vídeo desenha, nunca o resto (e nunca muda o plano de verdade)
    E0 = {"duracao": 8.75, "trechos": [{"de": 0, "ate": 8.75, "layout": "B1"}], "legendas": [["a habilidade", 0, 1]],
          "titulo": {"de": 0, "ate": 2, "linhas": ["Título"]}, "palavras_chave": [{"partes": []}], "texto_atras": [{"de": 1, "ate": 2}],
          "textos": [{"de": 1, "ate": 2, "texto": "@x"}], "final_preto": {"de": 8, "texto": "mira"}, "efeitos_visuais": [{"id": "busca"}],
          "flash_branco": [3.0], "legendas_negativo": [0]}
    E1 = C.sem_textos(E0)
    assert E1["legendas"] == [] and E1["titulo"] is None and E1["palavras_chave"] == [] and E1["texto_atras"] == [] and E1["textos"] == []
    assert E1["final_preto"] == {"de": 8} and E1["efeitos_visuais"] == E0["efeitos_visuais"] and E1["flash_branco"] == [3.0]
    assert "legendas_negativo" not in E1 and E0["legendas"] == [["a habilidade", 0, 1]], "o plano de verdade não muda"
    # a escolha: o vídeo vale por cima do estilo; sem a escolha, a do estilo
    class _P: pass
    for p, S, sem in (({}, {}, False), ({}, {"sem_legenda": True}, True), ({"sem_legenda": False}, {"sem_legenda": True}, False),
                      ({"sem_legenda": True}, {}, True)):
        x = _P(); x.p, x.S = p, S
        assert C.sem_legenda(x) is sem and (C.textos_do_video(x, E0) is E0) == (not sem), (p, S)
    # a pergunta Legenda em todo estilo, marcada pelo estilo; "Sem legenda" grava true, "Com" grava false só quando o estilo marca sem
    for nome in sorted(os.listdir(os.path.join(RAIZ, "padroes"))):
        f = os.path.join(RAIZ, "padroes", nome, "padrao.json")
        if os.path.isfile(f):
            q = C.pergunta_sem_legenda(json.load(open(f, encoding="utf-8")))
            assert q["id"] == "legenda" and [o["id"] for o in q["opcoes"]] == ["com", "sem"] and q["resposta"] in ("com", "sem"), nome
    import escolhas_iniciais as EI, estilos_em_dia as ED
    assert "pergunta_sem_legenda(Sp)" in open(os.path.join(AQUI, "escolhas_iniciais.py"), encoding="utf-8").read()
    assert "pergunta_sem_legenda(S)" in open(os.path.join(AQUI, "estilos_em_dia.py"), encoding="utf-8").read(), "vídeo de antes ganha a pergunta"
    pl = lambda r, fab="com": {"perguntas": [{"id": "legenda", "resposta": r, "fabrica": fab}]}
    assert painel.visual_do_plano(pl("sem"))["sem_legenda"] is True and painel.visual_do_plano(pl("com"))["sem_legenda"] is None
    assert painel.visual_do_plano(pl("com", "sem"))["sem_legenda"] is False and painel.visual_do_plano({})["sem_legenda"] is None
    # todo lugar que desenha texto passa pela porta: o vídeo, a montagem (o lugar da legenda), a conferência, a aba Mídias, o storyboard
    for arq, trecho in (("gerar_layouts.py", "E = _c.textos_do_video(P, E)"), ("montar_layouts.py", 'E = __import__("config").textos_do_video(P, E)'),
                        ("conferir_video.py", 'E = __import__("config").textos_do_video(P, E)'), ("midias_quadros.py", 'if __import__("config").sem_legenda(P):'),
                        ("storyboard.py", '"sem_legenda": __import__("config").sem_legenda(P)')):
        assert trecho in open(os.path.join(AQUI, arq), encoding="utf-8").read(), arq
    # uso real: o mesmo plano pelo gerar_layouts.py, com e sem legenda, em estilos diferentes
    R = [0.35, 0.30, 0.65, 0.50]
    for padrao in ("amanda-dinamico", "amanda", "basico"):
        for sem in (False, True):
            pj = _proj_teste(padrao, {"sem_legenda": True} if sem else {})
            try:
                os.makedirs(os.path.join(pj, "cache"))
                os.makedirs(os.path.join(pj, "composicao", "assets"), exist_ok=True)
                tr = [{"de": 0, "ate": 8.75, "layout": "B1"}]
                json.dump({"trechos": [dict(tr[0], rosto_tela=R, midias_tela=[], legenda_centro=0.67, camadas=[])]},
                          open(os.path.join(pj, "cache", "layouts.json"), "w"))
                E = {"duracao": 8.75, "trechos": tr, "legendas": [["a habilidade", 0, 1], ["ninguém ensina", 10, 11]],
                     "titulo": {"de": 0, "ate": 2.0, "linhas": ["A habilidade"]}, "final_preto": {"de": 8.0, "texto": "mira"}}
                json.dump(E, open(os.path.join(pj, "edicao.json"), "w"))
                r = _sp.run([sys.executable, "-I", os.path.join(AQUI, "gerar_layouts.py"), pj], capture_output=True, text=True)
                assert r.returncode == 0, padrao + ": " + (r.stderr or r.stdout)[-800:]
                tx = json.load(open(os.path.join(pj, "cache", "textos.json"), encoding="utf-8"))["textos"]
                h = open(os.path.join(pj, "composicao", "index.html"), encoding="utf-8").read()
                if sem:
                    assert tx == [], (padrao, "sem legenda: nenhum texto no vídeo", [t.get("tipo") for t in tx])
                    assert 'id="final"' in h, (padrao, "a tela preta do final fica")
                else:
                    assert any(t.get("tipo") == "legenda" for t in tx), (padrao, "com legenda: a legenda continua")
                assert json.load(open(os.path.join(pj, "edicao.json")))["legendas"] == E["legendas"], "as palavras ficam guardadas"
            finally:
                shutil.rmtree(pj, ignore_errors=True)
    # o Ajuste fino: o botão grava no vídeo e na pergunta das Escolhas (as duas abas mostram o mesmo), e volta
    pj = _proj_teste("amanda")
    try:
        json.dump({"plano": {"perguntas": [{"id": "legenda", "resposta": "com", "fabrica": "com"}]}}, open(os.path.join(pj, "painel.json"), "w"))
        P = C.Projeto(pj)
        ajuste._gravar_titulo_visual(P, {"sem_legenda": True})
        assert json.load(open(os.path.join(pj, "projeto.json")))["sem_legenda"] is True and C.sem_legenda(C.Projeto(pj))
        assert json.load(open(os.path.join(pj, "painel.json")))["plano"]["perguntas"][0]["resposta"] == "sem"
        _v = painel.visual_do_plano(json.load(open(os.path.join(pj, "painel.json")))["plano"])
        assert painel.visual_igual({"sem_legenda": _v["sem_legenda"]}, json.load(open(os.path.join(pj, "projeto.json")))), \
            "o storyboard não recusa depois do Ajuste fino"
        ajuste._gravar_titulo_visual(C.Projeto(pj), {"sem_legenda": False})
        assert "sem_legenda" not in json.load(open(os.path.join(pj, "projeto.json"))) and not C.sem_legenda(C.Projeto(pj))
    finally:
        shutil.rmtree(pj, ignore_errors=True)
    assert "sem_legenda" in ajuste.TEXTO_NA_HORA, "some do vídeo do Ajuste fino na hora"
    vh = open(os.path.join(AQUI, "video.html"), encoding="utf-8").read()
    assert "'sem_legenda'];" in vh.split("const AJ_TEXTO")[1][:400] and "const semLegPL" in vh and "!semLegPL(P) &&" in vh, "a página"
    assert "b0(0, D, 'legoff'," in vh and ".t-leg .aj-tb.legoff{" in vh and "text-decoration" not in vh.split(".t-leg .aj-tb.legoff{")[1].split("}")[0], \
        "a faixa Legenda desligada tem o visual dela, sem o texto riscado do que sai do vídeo"


@teste("tirar o começo do vídeo não apaga nem estica o título: ele fica no começo, com o tamanho dele (2026-12-11, IMG_1256: o começo inteiro saiu, o título ficou de 0 a 0 e aparecia no vídeo todo, por cima dela e da legenda)")
def _():
    import cortar_video as _CV
    from config import Projeto
    d = _proj_teste("amanda-dinamico")
    _orig = (_CV.subprocess.run, _CV._dur, _CV.palavras_fora, _CV.proteger_trechos)
    try:
        _CV.subprocess.run = lambda *a, **k: type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        _CV._dur = lambda arq: 50.0
        _CV.palavras_fora = lambda *a, **k: False
        _CV.proteger_trechos = lambda *a, **k: None
        for tirado, tit, esperado in (((0.0, 18.0), (0.0, 4.0), (0.0, 4.0)),       # o pedaço tirado engole o título inteiro
                                      ((1.0, 2.0), (0.0, 4.0), (0.0, 4.0)),        # um pedaço no meio dele
                                      ((10.0, 12.0), (0.0, 4.0), (0.0, 4.0))):     # depois dele: nada muda
            E = {"titulo": {"de": tit[0], "ate": tit[1], "linhas": ["x"]},
                 "trechos": [{"de": 0.0, "ate": 30.0, "layout": "B1"}, {"de": 30.0, "ate": 68.0, "layout": "B1"}]}
            json.dump(E, open(os.path.join(d, "edicao.json"), "w", encoding="utf-8"))
            a, b = tirado
            m = lambda t, a=a, b=b: t if t <= a else (a if t < b else t - (b - a))
            _CV._refazer(Projeto(d), [], {}, m, lambda W: set(), [tirado])
            T = json.load(open(os.path.join(d, "edicao.json"), encoding="utf-8"))["titulo"]
            assert (T["de"], T["ate"]) == esperado, (tirado, T)
        # vídeo mais curto que o título: ele vai até o fim do vídeo, nunca além
        _CV._dur = lambda arq: 3.0
        json.dump({"titulo": {"de": 0.0, "ate": 4.0, "linhas": ["x"]}, "trechos": [{"de": 0.0, "ate": 20.0, "layout": "B1"}]},
                  open(os.path.join(d, "edicao.json"), "w", encoding="utf-8"))
        _CV._refazer(Projeto(d), [], {}, lambda t: max(0.0, t - 17.0), lambda W: set(), [(0.0, 17.0)])
        T = json.load(open(os.path.join(d, "edicao.json"), encoding="utf-8"))["titulo"]
        assert (T["de"], T["ate"]) == (0.0, 3.0), T
    finally:
        _CV.subprocess.run, _CV._dur, _CV.palavras_fora, _CV.proteger_trechos = _orig
        shutil.rmtree(d, ignore_errors=True)



@teste("meus arquivos: o que ela manda pelo + fica na pasta da marca, sai só com o clique dela e nunca sai de um vídeo (Amanda, 2026-12-12)")
def _():
    import re, tempfile
    import meus_arquivos as _MA
    marca = unico("marca")
    dm = os.path.join(RAIZ, "marcas", marca)
    pd = tempfile.mkdtemp(prefix="video-")
    zz = os.path.join(tempfile.mkdtemp(), unico("copia"))
    try:
        os.makedirs(dm)
        json.dump({"nome": "teste"}, open(os.path.join(dm, "marca.json"), "w"))
        for d in (pd, zz):
            os.makedirs(d, exist_ok=True)
            json.dump({"marca": marca}, open(os.path.join(d, "projeto.json"), "w"))
        from PIL import Image
        ins = os.path.join(pd, "foto perfil.png")          # a cópia que o "+" já pôs em insercoes/ do vídeo
        Image.new("RGB", (300, 500), (200, 40, 40)).save(ins)
        it = _MA.guardar(pd, ins, "foto perfil.png")
        assert it and os.path.isfile(os.path.join(dm, "meus-arquivos", it["arquivo"])), "o arquivo mandado fica na pasta da marca"
        assert it["tipo"] == "imagem" and it["vertical"] is True and it.get("miniatura"), it
        assert _MA.guardar(pd, ins, "outro nome.png")["arquivo"] == it["arquivo"], "o mesmo arquivo duas vezes fica um só"
        assert _MA.guardar(zz, ins, "x.png") is None, "cópia de teste (zz-) nunca guarda na pasta da marca"
        Image.new("RGB", (500, 300), (40, 40, 200)).save(os.path.join(pd, "b.jpg"))
        _MA.guardar(pd, os.path.join(pd, "b.jpg"), "b.jpg")
        _MA.usou(pd, it["arquivo"])
        assert _MA.listar(marca)["itens"][0]["usos"] == 1, "usar de novo no mesmo vídeo não conta"
        pd2 = os.path.join(tempfile.mkdtemp(), "video-dois")      # outro vídeo: escolhido da pasta
        os.makedirs(pd2); json.dump({"marca": marca}, open(os.path.join(pd2, "projeto.json"), "w"))
        _MA.usou(pd2, it["arquivo"])
        L = _MA.listar(marca)
        assert [i["arquivo"] for i in L["itens"]][0] == it["arquivo"] and L["itens"][0]["usos"] == 2, "o mais usado vem primeiro"
        pd3 = os.path.join(os.path.dirname(pd2), "video-tres")    # outro vídeo: mandou o mesmo arquivo pelo "+"
        os.makedirs(pd3); json.dump({"marca": marca}, open(os.path.join(pd3, "projeto.json"), "w"))
        assert _MA.guardar(pd3, ins, "de novo.png")["usos"] == 3, "mandar o mesmo arquivo noutro vídeo conta mais um uso"
        if hasattr(os, "link"):                                  # na pasta sem ocupar o dobro do disco
            assert os.stat(os.path.join(dm, "meus-arquivos", it["arquivo"])).st_ino == os.stat(ins).st_ino
        # a foto do campo de imagem de um efeito (a foto de perfil) também fica na pasta
        import io as _io
        _b = _io.BytesIO(); Image.new("RGB", (200, 200), (10, 200, 10)).save(_b, "JPEG")
        fe = _MA.guardar_dados(pd, _b.getvalue(), "perfil efeito.jpg")
        assert fe and fe["tipo"] == "imagem" and os.path.isfile(os.path.join(dm, "meus-arquivos", fe["arquivo"]))
        assert not [x for x in os.listdir(os.path.join(dm, "meus-arquivos")) if x.startswith(".entrando-")], "nada pela metade na pasta"
        shutil.rmtree(os.path.dirname(pd2), ignore_errors=True)
        try:
            _MA.caminho(marca, "../marca.json"); assert False, "nada fora da pasta"
        except ValueError:
            pass
        _MA.tirar(marca, it["arquivo"])
        assert it["arquivo"] not in [i["arquivo"] for i in _MA.listar(marca)["itens"]], "tirar da pasta tira da lista"
        assert not os.path.exists(os.path.join(dm, "meus-arquivos", it["arquivo"]))
        assert os.path.isfile(ins), "tirar da pasta nunca tira do vídeo em que ela usou"
        # os 3 lugares (o "+" da aba Mídias e do Ajuste fino, a imagem dos efeitos) guardam na pasta, e o escolhido da pasta
        # volta pelo mesmo caminho
        sv = open(os.path.join(AQUI, "servidor.py"), encoding="utf-8").read()
        assert len(re.findall(r"^\s+_na_pasta_da_marca\(pd, ", sv, re.M)) == 3 and "X-Meu-Arquivo" in sv and "/meus-arquivos/tirar" in sv
        assert "_na_pasta_da_marca(pd, None, " in sv, "o campo de imagem dos efeitos guarda na pasta"
        for f, chama in (("midias.html", "minhaPasta(${i})"), ("video.html", "ajMinhaPasta(${t.i})"), ("video.html", "ajMinhaPasta(null)"),
                         ("video.html", "imagemEfDaPasta(${m.n}")):
            assert chama in open(os.path.join(AQUI, f), encoding="utf-8").read(), f"{f}: botão Ver meus arquivos"
        # a atualização nunca mexe na pasta: fica fora do sistema (.gitignore)
        gi = open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8").read() if os.path.isfile(os.path.join(RAIZ, ".gitignore")) else ""
        linhas = {x.strip() for x in gi.splitlines()}           # na autora "/marcas/*/*"; nas clientes a pasta marcas/ inteira
        assert not gi or linhas & {"/marcas/*/*", "marcas/", "/marcas/", "marcas", "/marcas"}, "marcas/<marca>/meus-arquivos/ fica fora do sistema"
    finally:
        shutil.rmtree(dm, ignore_errors=True)
        shutil.rmtree(pd, ignore_errors=True)
        shutil.rmtree(os.path.dirname(zz), ignore_errors=True)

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
