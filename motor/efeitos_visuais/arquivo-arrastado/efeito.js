/* Arquivo arrastado (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Logo
   depois do corte o vídeo dela encolhe e vira a miniatura de um cartão de arquivo (o nome, o tempo do quadro e o tamanho
   da tela), seguro no alto, sobre a sala dela desfocada e escura; embaixo abre uma caixa tracejada ("Solte o arquivo
   aqui") com os tracinhos andando. O cartão levanta, cai na caixa e quica; a caixa pega o arquivo (o tracejado vira uma
   linha cheia na cor de destaque). Aí a miniatura abre num tocador grande, com ela falando ao vivo, a barra correndo e a
   etiqueta do tempo em cima; um selo discreto de sucesso (um certinho num círculo e a palavra) aparece e assenta no
   peito dela (nunca no rosto), sem pancada. Perto do
   corte o tocador abre de volta até a tela inteira, no vídeo dela, um quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original": a miniatura, o tocador e
   a volta) e a sala sem ela ("sala": o fundo desfocado); e os dados do quadro: p._rosto (o queixo, pro selo) e
   p._legenda (a fonte e o destaque do vídeo). Sons: pega, solta, abre e sucesso (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, só pela duração do quadro).
   params: texto (o nome do arquivo), carimbo (a palavra do selo; vazia = sem selo), etiqueta (as palavras depois
   do tempo, em cima do tocador; vazia = sem etiqueta), fonte (o motor manda _familia e _peso), fundo (a caixa e as letras
   do cartão), cor (o cartão, a etiqueta e o fundo do selo), destaque (a linha cheia, a seta, a barra e o tempo; vazia =
   o destaque do vídeo), tinta (o círculo do certinho), sons. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MEIO_X = 497;              // px: o centro de tudo (o meio da área segura dos lados: de 91 a 904)
  var TOCADOR = {esc: 0.5, topo: 330, raio: 64};    // o tocador: o tamanho do vídeo nele, o alto dele (px) e o canto (px do vídeo cheio)
  var CARTAO = {larg: 700, alt: 190, raio: 26, folga: 15, vao: 26};  // px: o cartão do arquivo (a miniatura tem a altura menos a folga)
  var SEGURO_Y = 420;            // px: o centro do cartão seguro no alto, antes de cair na caixa
  var CAIXA = {larg: 800, alt: 500, raio: 40, traco: [18, 12]};      // px: a caixa tracejada (o centro é o do tocador), e o tracejado
  var AVISO = "Solte o arquivo aqui";                     // o que a caixa diz enquanto espera
  var NOME = {letra: 40, info: 24};                       // px: o nome do arquivo e a linha do tempo e do tamanho
  var ETIQUETA = {alt: 80, letra: 44, vao: 20};           // px: a etiqueta em cima do tocador (altura, letra, vão até ele)
  var SELO = {alt: 76, letra: 34, circulo: 50, folga: 44};  // px: o selo de sucesso (abaixo do queixo, longe do rosto): altura, letra, o círculo do certinho e o vão até o queixo
  var FUNDO = {desfoque: 22, luz: 0.5, veu: 0.45};        // a sala atrás: o desfoque (px), o brilho e o véu da cor do fundo por cima
  // os tempos (s), num quadro de REF segundos; num quadro mais curto tudo encolhe junto
  var PEGA = [0.10, 0.34];       // o vídeo encolhe pro cartão: quando começa e quanto leva
  var CAIXA_ABRE = [0.16, 0.22]; // a caixa abre
  var CARTAO_SURGE = [0.30, 0.16];   // o cartão aparece em volta da miniatura
  var LEVANTA = [0.52, 0.12];    // o cartão é levantado (gira um pouco e cresce)
  var SOLTA = 0.82, QUEDA = 0.2; // o cartão pousa na caixa (a queda leva QUEDA antes disso)
  var ABRE = [1.04, 0.4];        // a miniatura abre no tocador
  var ETIQ = 0.16;               // s depois de abrir: a etiqueta entra
  var SELO_T = 1.5;              // o selo aparece e assenta (o certinho se desenha logo depois)
  var SAI = 0.34;                // o tocador abre até a tela inteira (acaba um quadro antes do corte)
  var REF = 3.0;
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  var PW = W * TOCADOR.esc, PH = H * TOCADOR.esc, PX = MEIO_X - PW / 2, CY = TOCADOR.topo + PH / 2;
  var TH = CARTAO.alt - 2 * CARTAO.folga, TE = TH / H, TW = W * TE;      // a miniatura: altura, escala e largura
  var CX0 = MEIO_X - CARTAO.larg / 2, CY0 = SEGURO_Y - CARTAO.alt / 2;   // o cartão seguro no alto
  var DESCE = CY - SEGURO_Y;     // px: quanto o cartão desce até o meio da caixa

  function tempos(duracao) {
    var k = Math.min(1, duracao / REF), fim = duracao - QD;
    return {k: k, pega: PEGA[0] * k, solta: SOLTA * k, abre: ABRE[0] * k, selo: SELO_T * k,
            sai: fim - SAI * k, fim: fim};
  }
  function carimbo(p) { return String(p && p.carimbo != null ? p.carimbo : "Enviado").replace(/\s+/g, " ").trim(); }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["arquivo-arrastado"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.pega, "pega.wav"], [inicio + Math.max(0, T.solta - 0.01), "solta.wav"],
                                  [inicio + T.abre, "abre.wav"]];
    if (carimbo(p)) s.push([inicio + T.selo + 0.1 * T.k, "sucesso.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function mix(a, pct, b) { return "color-mix(in srgb, " + a + " " + pct + "%, " + (b || "transparent") + ")"; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function clara(c) { return luz(c) > 0.45; }                        // a cor é clara? (pro certinho sair escuro nela)
  function perto(a, b) { return Math.abs(luz(a) - luz(b)) < 0.25; }  // quase a mesma luz (uma sumiria em cima da outra)
  function tempo(s) { s = Math.max(1, Math.round(s)); return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60); }

  window.EFEITOS["arquivo-arrastado"] = function (el, p, inicio, duracao, tl) {
    var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
    if (!orig) return;
    var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
    var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
    var L = p._legenda || {};
    var fundo = hex(p.fundo, "#141414"), cor = hex(p.cor, "#FFFFFF"), dest = hex(p.destaque, hex(L.destaque, "#FFFFFF")),
        tinta = hex(p.tinta, dest);
    // o destaque igual ao cartão (os dois brancos, como no C0290): o que fica em cima do cartão vai na cor da caixa
    var destNoCartao = perto(dest, cor) ? fundo : dest, seloCor = perto(tinta, cor) ? fundo : tinta;
    var destNaCaixa = perto(dest, fundo) ? cor : dest;   // e o destaque igual à caixa: a linha cheia e a seta vão na cor do cartão
    var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 700;
    var nome = String(p.texto || "").trim() || "meu-video.mov", palavra = carimbo(p), etiq = String(p.etiqueta || "").trim();
    function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
    function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var n in a) e.setAttribute(n, a[n]); pai.appendChild(e); return e; }
    if (voce) voce.style.opacity = 0;

    // o fundo: a sala sem ela, desfocada e escura, com um véu da cor do fundo
    var bg = div(el, CHEIA + "overflow:hidden;background:" + fundo + ";opacity:0");
    if (sala) {
      sala.style.cssText = CHEIA + "object-fit:cover;transform:scale(1.08);filter:blur(" + FUNDO.desfoque + "px) brightness(" + FUNDO.luz + ")";
      bg.appendChild(sala);
    }
    div(bg, CHEIA + "background:" + mix(fundo, Math.round(FUNDO.veu * 100)));

    // a caixa tracejada (o tracejado anda enquanto espera; a linha cheia acende quando o arquivo pousa) e o aviso
    var cxL = MEIO_X - CAIXA.larg / 2, cxT = CY - CAIXA.alt / 2;
    var caixa = div(el, "position:absolute;left:" + cxL + "px;top:" + cxT + "px;width:" + CAIXA.larg + "px;height:" + CAIXA.alt + "px;" +
                        "border-radius:" + CAIXA.raio + "px;background:" + mix(fundo, 88) + ";box-shadow:0 18px 44px " + mix("#000", 35) +
                        ";transform-origin:50% 50%;opacity:0");
    var svg = no(caixa, "svg", {width: CAIXA.larg, height: CAIXA.alt, viewBox: "0 0 " + CAIXA.larg + " " + CAIXA.alt});
    svg.style.cssText = "position:absolute;left:0;top:0";
    var r = {x: 18, y: 18, width: CAIXA.larg - 36, height: CAIXA.alt - 36, rx: CAIXA.raio - 14, fill: "none"};
    var tracos = no(svg, "rect", Object.assign({stroke: cor, "stroke-opacity": 0.5, "stroke-width": 3, "stroke-dasharray": CAIXA.traco.join(" ")}, r));
    var cheia = no(svg, "rect", Object.assign({stroke: destNaCaixa, "stroke-width": 5, opacity: 0}, r));
    var aviso = div(caixa, "position:absolute;left:0;top:" + (CAIXA.alt / 2 - 66) + "px;width:" + CAIXA.larg + "px;text-align:center;color:" + cor +
                           ";font-family:" + fam + ";font-weight:600;font-size:36px;line-height:1;letter-spacing:-.01em;white-space:nowrap");
    var seta = no(aviso, "svg", {width: 64, height: 64, viewBox: "0 0 64 64"});
    seta.style.cssText = "display:block;margin:0 auto 22px";
    ["M32 8v32M19 28l13 13 13-13", "M10 40v12h44V40"].forEach(function (d) {
      no(seta, "path", {d: d, fill: "none", stroke: destNaCaixa, "stroke-width": 4, "stroke-linecap": "round", "stroke-linejoin": "round"});
    });
    aviso.appendChild(doc.createTextNode(AVISO));

    // o que cai: o cartão e o vídeo dela (a miniatura, depois o tocador); gira em volta do centro do cartão
    var queda = div(el, CHEIA + "transform-origin:" + MEIO_X + "px " + SEGURO_Y + "px");
    var cartao = div(queda, "position:absolute;left:" + CX0 + "px;top:" + CY0 + "px;width:" + CARTAO.larg + "px;height:" + CARTAO.alt + "px;" +
                            "border-radius:" + CARTAO.raio + "px;background:" + cor + ";box-shadow:0 16px 36px " + mix("#000", 40) +
                            ";transform-origin:50% 50%;opacity:0");
    var mL = CARTAO.folga + TW + CARTAO.vao;
    var meta = div(cartao, "position:absolute;left:" + mL + "px;top:0;width:" + (CARTAO.larg - mL - 28) + "px;height:" + CARTAO.alt +
                           "px;display:flex;flex-direction:column;justify-content:center");
    var nm = div(meta, "font-family:" + fam + ";font-weight:" + peso + ";font-size:" + NOME.letra + "px;line-height:1.12;letter-spacing:-.02em;color:" +
                       fundo + ";white-space:nowrap;overflow:hidden;text-overflow:ellipsis");
    nm.textContent = nome;
    var info = div(meta, "margin-top:12px;font-family:" + fam + ";font-weight:500;font-size:" + NOME.info + "px;line-height:1;letter-spacing:.04em;" +
                         "font-variant-numeric:tabular-nums;color:" + mix(fundo, 55, cor) + ";white-space:nowrap");
    info.textContent = tempo(duracao) + "  ·  1080×1920";

    var tremor = div(queda, CHEIA);
    var R0 = "inset(0px 0px 0px 0px round 0px)", R1 = "inset(0px 0px 0px 0px round " + TOCADOR.raio + "px)";
    orig.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0";
    tremor.appendChild(orig);
    // a moldura do tocador e a barra (no lugar dele depois da queda: o que cai já desceu DESCE)
    var plT = TOCADOR.topo - DESCE;
    var moldura = div(tremor, "position:absolute;left:" + (PX - 3) + "px;top:" + (plT - 3) + "px;width:" + (PW + 6) + "px;height:" + (PH + 6) + "px;" +
                              "box-sizing:border-box;border:3px solid " + cor + ";border-radius:" + (TOCADOR.raio * TOCADOR.esc + 3) + "px;" +
                              "box-shadow:0 18px 44px " + mix("#000", 45) + ";opacity:0");
    var barra = div(moldura, "position:absolute;left:20px;right:20px;bottom:40px;height:6px;border-radius:3px;overflow:hidden;background:" +
                             (perto(dest, cor) ? mix(fundo, 45) : mix(cor, 38)));
    var cheio = div(barra, "width:100%;height:100%;background:" + dest + ";transform-origin:0 50%;transform:scaleX(0)");

    // o selo de sucesso: no peito dela, abaixo do queixo mais baixo do quadro (nunca no rosto), dentro do tocador
    var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
    var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : 0.5 * H;
    var selo = null, circ = null, risco = null;
    if (palavra) {
      var sTop = Math.min(plT + queixo * TOCADOR.esc + SELO.folga, plT + PH - 90 - SELO.alt);
      selo = div(tremor, "position:absolute;left:" + (MEIO_X - PW / 2) + "px;top:" + Math.round(sTop) + "px;width:" + PW + "px;height:" + SELO.alt +
                         "px;text-align:center;transform-origin:50% 50%;opacity:0");
      var pilula = div(selo, "display:inline-flex;align-items:center;gap:16px;height:" + SELO.alt + "px;box-sizing:border-box;padding:0 34px 0 " +
                             (SELO.alt - SELO.circulo) / 2 + "px;border-radius:" + SELO.alt / 2 + "px;background:" + cor + ";box-shadow:0 10px 28px " +
                             mix("#000", 24) + ", 0 2px 6px " + mix("#000", 14) + ", inset 0 0 0 1.5px " + mix(fundo, 8));
      circ = div(pilula, "flex:none;width:" + SELO.circulo + "px;height:" + SELO.circulo + "px;border-radius:50%;background:" + seloCor + ";transform-origin:50% 50%");
      var ck = no(circ, "svg", {width: SELO.circulo, height: SELO.circulo, viewBox: "0 0 50 50"});
      ck.style.cssText = "display:block";
      risco = no(ck, "path", {d: "M15 25.5 L22 32.5 L35.5 18.5", fill: "none", stroke: clara(seloCor) ? "#1A1A1A" : "#FFFFFF", "stroke-width": 4.6,
                              "stroke-linecap": "round", "stroke-linejoin": "round", pathLength: 1, "stroke-dasharray": 1, "stroke-dashoffset": 1});
      var pal = div(pilula, "font-family:" + fam + ";font-weight:" + Math.min(700, Math.max(600, peso)) + ";font-size:" + SELO.letra + "px;line-height:1;" +
                            "letter-spacing:-.01em;color:" + fundo + ";white-space:nowrap");
      pal.textContent = palavra;
    }

    // a etiqueta: o tempo do quadro (na cor de destaque) e as palavras dela, em cima do tocador
    var lb = null;
    if (etiq) {
      lb = div(el, "position:absolute;left:" + (MEIO_X - 450) + "px;top:" + (TOCADOR.topo - ETIQUETA.vao - ETIQUETA.alt) + "px;width:900px;height:" +
                   ETIQUETA.alt + "px;text-align:center;transform-origin:50% 50%;opacity:0");
      var pill = div(lb, "display:inline-block;height:" + ETIQUETA.alt + "px;box-sizing:border-box;padding:0 28px;border-radius:" + (ETIQUETA.alt / 2) +
                         "px;background:" + cor + ";color:" + fundo + ";font-family:" + fam + ";font-weight:" + Math.max(700, peso) + ";font-size:" +
                         ETIQUETA.letra + "px;line-height:" + ETIQUETA.alt + "px;letter-spacing:-.02em;white-space:nowrap;box-shadow:0 10px 26px " + mix("#000", 35));
      var num = doc.createElement("span"); num.style.color = destNoCartao; num.textContent = tempo(duracao); pill.appendChild(num);
      pill.appendChild(doc.createTextNode(" " + etiq));
    }

    // 1) o vídeo dela encolhe pra miniatura do cartão seguro no alto; o fundo, a caixa e o cartão aparecem
    var mx = CX0 + CARTAO.folga, my = CY0 + CARTAO.folga;
    tl.fromTo(bg, {opacity: 0}, {opacity: 1, duration: 0.2 * k, ease: "none", immediateRender: true}, at(T.pega));
    tl.fromTo(orig, {x: 0, y: 0, scale: 1, clipPath: R0}, {x: mx, y: my, scale: TE, clipPath: R1, duration: PEGA[1] * k, ease: "expo.inOut",
              immediateRender: false}, at(T.pega));
    tl.fromTo(caixa, {opacity: 0, scale: 0.94}, {opacity: 1, scale: 1, duration: CAIXA_ABRE[1] * k, ease: "power3.out", immediateRender: true}, at(CAIXA_ABRE[0] * k));
    tl.fromTo(tracos, {attr: {"stroke-dashoffset": 0}}, {attr: {"stroke-dashoffset": -60}, duration: Math.max(QD, T.solta - CAIXA_ABRE[0] * k),
              ease: "none", immediateRender: false}, at(CAIXA_ABRE[0] * k));
    tl.fromTo(cartao, {opacity: 0, scale: 0.92}, {opacity: 1, scale: 1, duration: CARTAO_SURGE[1] * k, ease: "power3.out", immediateRender: true},
              at(CARTAO_SURGE[0] * k));

    // 2) o cartão é levantado e cai na caixa, quica; a caixa pega o arquivo
    tl.fromTo(queda, {y: 0, rotation: 0, scale: 1}, {rotation: -5, scale: 1.04, duration: LEVANTA[1] * k, ease: "power2.out", immediateRender: false},
              at(LEVANTA[0] * k));
    tl.fromTo(queda, {y: 0, rotation: -5, scale: 1.04}, {y: DESCE, rotation: 2, scale: 1, duration: QUEDA * k, ease: "power3.in", immediateRender: false},
              at(T.solta - QUEDA * k));
    tl.fromTo(queda, {y: DESCE, rotation: 2}, {y: DESCE - 10, rotation: -0.6, duration: 0.07 * k, ease: "power2.out", immediateRender: false}, at(T.solta));
    tl.fromTo(queda, {y: DESCE - 10, rotation: -0.6}, {y: DESCE, rotation: 0, duration: 0.09 * k, ease: "power2.in", immediateRender: false},
              at(T.solta + 0.07 * k));
    tl.fromTo(aviso, {opacity: 1}, {opacity: 0, duration: 0.08 * k, ease: "none", immediateRender: false}, at(T.solta - QUEDA * k));
    tl.fromTo(tracos, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(T.solta));
    tl.fromTo(cheia, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.solta));
    tl.fromTo(caixa, {scale: 1}, {scale: 0.985, duration: 0.06 * k, ease: "power2.out", immediateRender: false}, at(T.solta));
    tl.fromTo(caixa, {scale: 0.985}, {scale: 1, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, at(T.solta + 0.06 * k));

    // 3) a miniatura abre no tocador; o cartão e a caixa caem embaixo dele; a barra corre até o fim
    tl.fromTo(orig, {x: mx, y: my, scale: TE}, {x: PX, y: plT, scale: TOCADOR.esc, duration: ABRE[1] * k, ease: "expo.inOut", immediateRender: false}, at(T.abre));
    tl.fromTo(cartao, {opacity: 1}, {opacity: 0, duration: 0.14 * k, ease: "none", immediateRender: false}, at(T.abre + 0.04 * k));
    tl.fromTo(caixa, {scale: 1, opacity: 1}, {scale: 0.9, opacity: 0, duration: 0.26 * k, ease: "power2.in", immediateRender: false}, at(T.abre + 0.06 * k));
    tl.fromTo(moldura, {opacity: 0}, {opacity: 1, duration: 0.1 * k, ease: "none", immediateRender: false}, at(T.abre + (ABRE[1] - 0.06) * k));
    tl.fromTo(cheio, {scaleX: 0}, {scaleX: 1, duration: Math.max(QD, T.sai - T.abre), ease: "none", immediateRender: false}, at(T.abre));
    if (lb) tl.fromTo(lb, {opacity: 0, scale: 0.94}, {opacity: 1, scale: 1, duration: 0.16 * k, ease: "power3.out", immediateRender: false},
                      at(T.abre + ETIQ * k));

    // 4) o selo de sucesso aparece e assenta (sem pancada); o círculo cresce macio e o certinho se desenha
    if (selo) {
      var ts = at(T.selo);
      tl.fromTo(selo, {opacity: 0, y: 18, scale: 0.94}, {opacity: 1, y: 0, scale: 1, duration: 0.32 * k, ease: "power3.out", immediateRender: false}, ts);
      tl.fromTo(circ, {scale: 0.6}, {scale: 1, duration: 0.3 * k, ease: "back.out(1.7)", immediateRender: false}, ts + 0.04 * k);
      tl.fromTo(risco, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: 0.24 * k, ease: "power2.out", immediateRender: false},
                ts + 0.1 * k);
    }

    // 5) a saída: o selo, a etiqueta e a moldura saem; o tocador abre até a tela inteira, no vídeo dela, um quadro antes do corte
    var sai = [moldura].concat(selo ? [selo] : [], lb ? [lb] : []);
    tl.fromTo(sai, {opacity: 1}, {opacity: 0, duration: 0.1 * k, ease: "none", immediateRender: false}, at(T.sai));
    tl.fromTo(orig, {x: PX, y: plT, scale: TOCADOR.esc, clipPath: R1}, {x: 0, y: -DESCE, scale: 1, clipPath: R0, duration: SAI * k, ease: "power2.inOut",
              immediateRender: false}, at(T.sai));
  };
})();
