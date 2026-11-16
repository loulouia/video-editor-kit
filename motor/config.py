"""Carrega a configuração de um projeto: projeto.json + padrão (padroes/<nome>/padrao.json) + marca (marcas/<nome>/marca.json).

Motor = como editar (igual pra todos). Padrão = o visual. Marca = o criador (só o nome é obrigatório; logo opcional).
"""
import json, os, platform, shutil, sys

RAIZ = os.environ.get("VE_RAIZ") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HYPERFRAMES_VERSION = "0.8.192"
IS_WINDOWS = platform.system() == "Windows"


def python_bin():
    """Caminho do interpretador Python dentro do venv do projeto."""
    home = os.path.expanduser("~")
    if IS_WINDOWS:
        return os.path.join(home, ".video-skill", "Scripts", "python.exe")
    return os.path.join(home, ".video-skill", "bin", "python")


def ytdlp_bin():
    """o yt-dlp (baixa vídeos das redes): no Python do editor, no Homebrew ou em ~/.local/bin. None se não está instalado
    — quem chama segue sem ele (o Claude pede o arquivo na pasta de inserções)."""
    for c in (os.path.join(os.path.dirname(python_bin()), "yt-dlp"), shutil.which("yt-dlp") or "",
              os.path.expanduser("~/.local/bin/yt-dlp"), "/opt/homebrew/bin/yt-dlp"):
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def venv_exists():
    return os.path.exists(python_bin())


def ensure_dirs():
    """Cria as pastas locais se não existirem."""
    for d in ("brutos", "editados", "insercoes", "projetos", "_backup",
              os.path.join("_audio", "musicas"), os.path.join("_audio", "efeitos"), "_transicoes"):
        os.makedirs(os.path.join(RAIZ, d), exist_ok=True)


# ---- tamanho da legenda por vídeo (Amanda, 2026-11-14) ----------------------------------------------------------------
# Aba Escolhas, "Tamanho da legenda": botões − e + mudam a PROPORÇÃO de 10% em 10%, de 50% a 150% do tamanho do padrão.
# Tudo do padrão continua igual (destaque na mesma proporção, espaçamento, linhas, quebra, posição, área segura); só os
# tamanhos da LEGENDA são multiplicados. Título, palavras-chave, etiquetas e capa não mudam. Grava em projeto.json ->
# "legenda_escala" (1 = o padrão; sem a chave = 1). Os valores ficam só no vídeo: o padrão nunca muda.
LEGENDA_ESCALA_MIN, LEGENDA_ESCALA_MAX, LEGENDA_ESCALA_PASSO = 0.5, 1.5, 0.1
LEGENDA_TAMANHOS = ("tamanho_px", "tamanho_pct_altura", "altura", "gigante_px")      # em legenda
LEGENDA_TAMANHOS_COMPOSTA = ("pequena_px",)                                           # em legenda.composta


def escala_legenda(v):
    """o valor válido mais perto: entre 0,5 e 1,5, em passos de 0,1 (qualquer outra coisa = 1)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    if v != v:
        return 1.0
    return round(min(LEGENDA_ESCALA_MAX, max(LEGENDA_ESCALA_MIN, round(v / LEGENDA_ESCALA_PASSO) * LEGENDA_ESCALA_PASSO)), 2)


def escalar_legenda(S, k):
    """cópia do padrão com os tamanhos da legenda × k (só a proporção; nada mais muda). k = 1 devolve o mesmo dict."""
    k = escala_legenda(k if k is not None else 1)
    if k == 1.0:
        return S
    import copy
    S = copy.deepcopy(S)
    leg = S.get("legenda")
    if not isinstance(leg, dict):
        return S
    for c in LEGENDA_TAMANHOS:
        if isinstance(leg.get(c), (int, float)) and not isinstance(leg.get(c), bool):
            leg[c] = round(leg[c] * k, 4) if c in ("tamanho_pct_altura", "altura") else round(leg[c] * k)
    comp = leg.get("composta")
    if isinstance(comp, dict):
        for c in LEGENDA_TAMANHOS_COMPOSTA:
            if isinstance(comp.get(c), (int, float)):
                comp[c] = round(comp[c] * k)
    return S


class Projeto:
    def __init__(self, pasta):
        self.dir = os.path.abspath(pasta)
        self.p = json.load(open(self.path("projeto.json"), encoding="utf-8"))
        self.padrao_dir = os.path.join(RAIZ, "padroes", self.p["padrao"])
        self.marca_dir = os.path.join(RAIZ, "marcas", self.p["marca"])
        fixo = os.environ.get("VE_PADRAO_FIXO")
        self.S = json.load(open(fixo or os.path.join(self.padrao_dir, "padrao.json"), encoding="utf-8"))
        # Estilo de legenda DENTRO do padrão (padrão basico, Amanda 2026-11-13): o padrão que tem legenda.variacoes oferece
        # as suas variações nas Escolhas; projeto.json -> "legenda_estilo" (sem escolha: legenda.estilo_padrao). A variação
        # só troca os valores que ela define (ex.: linhas_max = 1). Padrão sem "variacoes" não muda nada.
        leg = self.S.get("legenda") or {}
        if leg.get("variacoes"):
            estilo = self.p.get("legenda_estilo") or leg.get("estilo_padrao")
            estilo = (leg.get("estilos_apelidos") or {}).get(estilo, estilo)
            if estilo in leg["variacoes"]:
                leg.update({k: v for k, v in leg["variacoes"][estilo].items() if k not in ("texto", "explica", "_sobre")})
        # Tamanho da legenda escolhido nas Escolhas (Amanda, 2026-11-14): PORTA ÚNICA — todo o motor lê o padrão por aqui,
        # então montagem, storyboard, preview, conferência, Ajuste fino e CapCut usam o mesmo tamanho. Só a proporção muda.
        self.S = escalar_legenda(self.S, self.p.get("legenda_escala"))
        self.M = json.load(open(os.path.join(self.marca_dir, "marca.json"), encoding="utf-8"))

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def padrao(self, *p):
        return os.path.join(self.padrao_dir, *p)

    def marca(self, *p):
        return os.path.join(self.marca_dir, *p)

    @property
    def assets(self):
        return self.path("composicao", "assets")

    def edicao(self):
        return json.load(open(self.path("edicao.json"), encoding="utf-8"))

    def lut(self):
        g = self.p.get("grading")
        # "marca" = cor da marca do editor antigo dos clientes (a cor agora é o filtro do vídeo): ignorada
        if not g or g == "marca" or not os.path.isfile(os.path.join(RAIZ, g)):
            return None
        return os.path.join(RAIZ, g)

    def filtro(self):
        """cadeia ffmpeg do filtro escolhido pro vídeo inteiro (projeto.json -> "filtro": id da lista do padrão,
        padrao.json -> "filtros"); sem filtro escolhido, a LUT antiga do "grading" (vídeos de antes dos filtros).
        Devolve "" quando é o original."""
        fid = self.p.get("filtro")
        lista = {f["id"]: f for f in (self.S.get("filtros") or {}).get("lista", [])}
        if fid and fid in lista:
            ff = lista[fid].get("ffmpeg") or ""
            return ff.replace("{RAIZ}", RAIZ.replace("\\", "/"))
        return f"lut3d='{self.lut()}'" if self.lut() else ""

    def fonte_video(self):
        """fonte da legenda e do gancho deste vídeo: a da marca escolhida na aba Escolhas (projeto.json ->
        "fonte_marca": "fontes/<arquivo>" dentro de marcas/<marca>/), ou a do padrão. Devolve (caminho, é_da_marca)."""
        fm = self.p.get("fonte_marca")
        if fm and os.path.isfile(self.marca(fm)):
            return self.marca(fm), True
        return self.padrao(self.S["fonte"]["arquivo"]), False

    def cores_video(self):
        """cores deste vídeo escolhidas na aba Escolhas (projeto.json -> "cores": {"texto": "#hex", "destaque": "#hex"},
        da paleta da marca). texto = legenda e gancho; destaque = palavras grandes/palavras-chave, etiquetas.
        Sem escolha: o texto do padrão (cor_texto, ou branco) e o destaque igual ao texto."""
        c = self.p.get("cores") or {}
        texto = c.get("texto") or self.S.get("cor_texto") or "#ffffff"
        return {"texto": texto, "destaque": c.get("destaque") or texto, "escolhido": bool(c)}

    def fundo_mesclado(self):
        cfg = dict(self.S["fundo_mesclado"])
        cfg.update(self.edicao().get("fundo_mesclado_ajuste", {}))
        return cfg

    def zoom(self):
        z = dict(self.S["zoom"])
        z.update({k: v for k, v in self.edicao().get("zoom", {}).items() if k != "trechos"})
        z["trechos"] = self.edicao().get("zoom", {}).get("trechos", [])
        return z


def e_thumb_youtube(o):
    """opção do midias.json que é a thumbnail de um vídeo do YouTube (foto 16:9 com título escrito): nunca é cortada
    (Amanda, 2026-11-11) — entra inteira; no celular (layout com moldura) vira o layout de padrao.json -> thumbnail_youtube."""
    if not isinstance(o, dict):
        return False
    if o.get("thumb_youtube"):
        return True
    alvo = (o.get("link") or "") + " " + (o.get("url") or "") + " " + (o.get("thumb") or "")
    return o.get("tipo") == "imagem" and any(k in alvo for k in ("youtube.com", "youtu.be", "ytimg.com"))


# Área segura do celular — REGRA UNIVERSAL de legendas e títulos (Amanda, 2026-11-14: "deve ser uma regra universal das
# legendas e títulos para a visualização 'Ver como no Instagram'. EM TUDO"). Vale pra TODO padrão, e nenhum padrão muda
# estas margens de texto (tela_segura ignora o "tela" do padrão pra elas). O vídeo é entregue em 9:16 (1080x1920).
# MEDIDO nos prints dela (vídeo da galeria × o mesmo vídeo no Instagram, 2026-11-14): no Instagram o vídeo é ampliado 1,11×,
# vai do topo da tela até a barra de baixo (sem cortar em cima nem embaixo) e perde 5,0% de cada lateral (IG_CORTE_LADO).
# As medidas valem pras 3 telas (grade do perfil, Explorar, aberto pelo direct): pior caso de cada lado, em fração do VÍDEO:
# - seguro_topo 0,12: seta/"+", "Reels Amigos" e foto+nome de quem mandou no direct vão até 11,8%
# - seguro_esquerda 0,084: onde começam o @ e o texto do post
# - icones_topo 0,507: o coração (1º ícone) começa a 52,7% (perfil e direct; no Explorar, 55%), menos 2% de folga
# - seguro_direita 0,837: a coluna de ícones começa a 85,7%, menos 2% de folga (do coração pra baixo)
# - seguro_direita_alto 0,916: acima do coração, o espelho da esquerda
# - seguro_base 0,892 com folga_base_texto 0,01: o texto termina a 88,2%, logo acima da foto e do nome do perfil (89,2% no
#   Explorar, o mais alto). Ela escolheu ir até quase encostar no nome (2026-11-14), sabendo que as pílulas que o Instagram
#   mostra só às vezes ("Feito com o Edits", busca sugerida, local, quem repostou, ~80–88%) podem ficar por cima.
# - midia_esquerda/midia_direita 0,09/0,91: foto, print e vídeo à frente, centrados; na tela sobram ~4,5% de cada lado.
#   Podem passar um pouco por baixo da coluna de ícones; legenda e título NUNCA (seguro_esquerda/seguro_direita).
AREA_SEGURA = {"seguro_topo": 0.12, "seguro_base": 0.892, "seguro_esquerda": 0.084, "seguro_direita": 0.837, "folga_rosto": 0.02,
               "folga_base_texto": 0.01, "midia_esquerda": 0.09, "midia_direita": 0.91,
               "icones_topo": 0.507, "seguro_direita_alto": 0.916}
IG_CORTE_LADO = 0.05     # o Instagram corta 5% de cada lateral do vídeo (medido, 2026-11-14)
IG_VIDEO_ALTURA = 0.911  # na tela do celular (923×2000), o vídeo ocupa 91,1% da altura; embaixo, a barra do Instagram
# margens de texto: universais, nenhum padrão muda (Amanda, 2026-11-14)
TEXTO_UNIVERSAL = ("seguro_topo", "seguro_base", "seguro_esquerda", "seguro_direita", "icones_topo", "seguro_direita_alto",
                   "folga_base_texto")


def tela_segura(S):
    """área segura do vídeo: a do editor (AREA_SEGURA). As margens de texto são universais (nenhum padrão muda); o padrão só
    pode apertar as margens das mídias e mudar a folga do rosto."""
    t = dict(AREA_SEGURA)
    p = {k: v for k, v in ((S or {}).get("tela") or {}).items() if k not in TEXTO_UNIVERSAL}   # texto: regra universal
    for k in ("midia_esquerda",):
        if k in p:
            t[k] = max(t[k], p[k])
    for k in ("midia_direita",):
        if k in p:
            t[k] = min(t[k], p[k])
    if "folga_rosto" in p:
        t["folga_rosto"] = p["folga_rosto"]
    return t


def passos_montagem(S, E):
    """os programas que remontam o vídeo, na ordem, conforme o padrão (porta única: preview, Ajuste fino, conferência,
    restauração). Padrão narrado (produzido): plano das trocas + vídeo das imagens + composição; com layouts
    (amanda-dinamico): montar_layouts + gerar; os antigos (amanda, topo-livre, basico): compor_camadas + gerar.
    alex-cooper-video, 2026-11-16: o preview chamava o montar_layouts.py num padrão narrado e quebrava."""
    if (S or {}).get("modo") == "narrado":
        return ["narrado.py", "montar_narrado.py", "gerar.py"]
    if (S or {}).get("layouts") and "trechos" in (E or {}):
        return ["montar_layouts.py", "gerar.py"]
    return ["compor_camadas.py", "gerar.py"]
