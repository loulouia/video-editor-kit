/* Letras no comentário (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   pedido de comentário dela, com a resposta: no corte um campo de comentário sobe no espaço livre acima da cabeça e as
   letras da palavra (QUERO) pulam grandes logo acima dele, uma depois da outra, seguram um instante e caem com peso
   dentro do campo, que leva a pancada de cada uma e digita a letra. O comentário é publicado ("você · agora"), sobe pra
   abrir lugar e a resposta dela desce embaixo dele, presa por um fio de conversa, palavra por palavra; o comentário ganha
   a curtida dela e, perto do corte, os dois sobem e somem, um quadro antes do corte.
   O lugar é o espaço livre acima da cabeça que o editor dá (a caixa do efeito); sem espaço ali, embaixo do queixo. Tudo
   diminui junto pra caber na caixa, nunca no rosto. As letras grandes vêm na cor de destaque com uma borda da cor dos
   cartões (leem em parede clara e em roupa escura); a letra dos cartões sai clara ou escura sozinha pela cor deles.
   Sons: chega, cai (uma por letra, no máximo uma a cada 0,05 s), envia, resposta e curtida (nesta pasta; o motor põe no
   vídeo pelo EFEITOS_SONS, só pela duração do quadro, a mesma conta do desenho).
   params: texto (a palavra do comentário), resposta, perfil (o @ dela), fonte (o motor manda _familia, _peso e _faixa),
   fundo (os cartões), destaque, sons. Só tweens na `tl`; as larguras das letras são uma tabela fixa (nada medido).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LARG = 900;               // px: a largura do efeito no tamanho cheio (diminui pra caber na caixa que o editor dá)
  var MENOR = 0.5;              // o efeito nunca diminui mais que isso pela largura (pela altura, o que a caixa pedir)
  var FILA = 170;               // px: a altura da fila das letras grandes, acima do campo
  var GRANDE = 150;             // px: a letra grande (menor quando a palavra é comprida)
  var FILA_LARG = 860;          // px: a palavra grande nunca passa disso de largura
  var BORDA = 0.05;             // a borda das letras grandes, em "letras" (da cor dos cartões)
  var VAO = 24;                 // px: entre a fila das letras e o campo
  var CAMPO = {alt: 104, raio: 52, postado: 26};             // px: o campo (canto de campo; canto de comentário postado)
  var FOTO = {x: 22, d: 60};    // px: a foto de quem comenta (o bonequinho)
  var TEXTO_X = 104;            // px: onde o texto começa no campo
  var LETRA = {dica: 33, palavra: 40, nome: 23};             // px: a dica do campo vazio, a palavra digitada, o "você · agora"
  var DESCE_TEXTO = 16;         // px: o quanto a palavra desce quando o comentário é postado (abre lugar pro nome)
  var BOTAO = {larg: 150, alt: 62, dir: 22, letra: 27};      // px: o botão Publicar
  var CORACAO = {d: 46, dir: 30};                            // px: o coração
  var RESP = {x: 104, larg: 796, alt: 112, vao: 22, foto: 56, texto: 33};   // px: o cartão da resposta dela (embaixo, recuado)
  var FIO = {x: 52, grossura: 5};                            // px: o fio da conversa (sai de baixo da foto do comentário)
  var VOCE = "você", AGORA = "agora", DICA = "Adicione um comentário…", PUBLICAR = "Publicar";
  var LETRA0 = 0.3;             // s depois do corte: a 1ª letra grande pula (em quadro longo vem mais tarde, pelo ESTICA)
  var ESTICA = 0.3;             // de cada s a mais que o CURTO, isso vai pra antes das letras (o resto fica na resposta pronta)
  var PULA = 0.07;              // s entre duas letras pulando
  var PULA_MAX = 0.42;          // s: todas as letras pulam dentro disso (palavra comprida = mais juntas)
  var SEGURA = 0.12;            // s: a letra fica no ar antes de cair
  var QUEDA = 0.26;             // s: a queda até o campo
  var POSTA = 0.14;             // s depois da última letra: o toque no Publicar
  var RESPONDE = 0.32;          // s depois do Publicar: a resposta dela desce
  var PALAVRA_T = 0.1;          // s entre duas palavras da resposta
  var PALAVRA_MAX = 0.5;        // s: a resposta inteira nunca leva mais que isso
  var CURTE = 0.2;              // s depois da última palavra da resposta: o coração enche
  var SAI = 0.3;                // s antes do corte: os dois sobem e somem (sumidos 1 quadro antes do corte)
  var PISCA = 0.27;             // s: o cursor pisca esperando
  var CAI_MIN = 0.05;           // s: o menor tempo entre dois sons de letra caindo
  var CURTO = 2.8;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  function limpo(v, d) { return String(v || d || "").replace(/\s+/g, " ").trim(); }
  // a largura de cada letra, em "letras" (tabela fixa: sai igual toda vez, sem medir no navegador)
  function larg(c) {
    if (c === " ") return 0.3;
    if ("Iil1|!.,'".indexOf(c) >= 0) return 0.34;
    if ("JjftrÍ".indexOf(c) >= 0) return 0.46;
    if ("MWmw".indexOf(c) >= 0) return 0.9;
    return c === c.toUpperCase() ? 0.7 : 0.58;
  }

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto (nunca corta no meio)
  function tempos(n, nr, duracao) {
    var k = Math.min(1, duracao / CURTO), D = duracao / k, extra = Math.max(0, D - CURTO);
    var t0 = LETRA0 + ESTICA * extra, passo = Math.min(PULA, PULA_MAX / Math.max(1, n)), pulos = [], cai = [];
    for (var i = 0; i < n; i++) { pulos.push(t0 + i * passo); cai.push(t0 + i * passo + SEGURA + QUEDA); }
    var posta = cai[n - 1] + POSTA, resp = posta + RESPONDE, pp = Math.min(PALAVRA_T, PALAVRA_MAX / Math.max(1, nr)), pals = [];
    for (var j = 0; j < nr; j++) pals.push(resp + 0.08 + j * pp);
    var curte = pals[nr - 1] + CURTE, sai = Math.min((D - SAI) * k, duracao - QD - 0.22 * k);
    function e(x) { return x * k; }
    return {k: k, pulos: pulos.map(e), cai: cai.map(e), passo: e(passo), posta: e(posta), resp: e(resp), pals: pals.map(e),
            curte: Math.min(e(curte), sai - 0.3 * k), sai: sai};
  }
  function letrasDe(p) { return Array.from(limpo(p.texto, "QUERO")).slice(0, 10); }   // até 10 letras, como o campo
  function palavrasDe(p) { return limpo(p.resposta, "Te mandei no direct!").split(" "); }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["letras-comentario"] = function (p, inicio, duracao) {
    var L = letrasDe(p), T = tempos(L.length, palavrasDe(p).length, duracao), s = [[inicio, "chega.wav"]], ult = -1;
    L.forEach(function (c, i) {
      if (c !== " " && T.cai[i] - ult >= CAI_MIN) { s.push([inicio + T.cai[i], "cai.wav"]); ult = T.cai[i]; }
    });
    return s.concat([[inicio + T.posta, "envia.wav"], [inicio + T.resp, "resposta.wav"], [inicio + T.curte, "curtida.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function mistura(a, b, t) {   // a cor a com t de força sobre a cor b
    var o = "#";
    [1, 3, 5].forEach(function (i) {
      var x = Math.round(parseInt(a.substr(i, 2), 16) * t + parseInt(b.substr(i, 2), 16) * (1 - t));
      o += ("0" + x.toString(16)).slice(-2);
    });
    return o;
  }

  window.EFEITOS["letras-comentario"] = function (el, p, inicio, duracao, tl) {
    var L = letrasDe(p), PAL = palavrasDe(p), perfil = limpo(p.perfil, "@seu.perfil");
    if (!L.length) return;
    var T = tempos(L.length, PAL.length, duracao), k = T.k, n = L.length;
    var fundo = hex(p.fundo, "#FFFFFF"), dest = hex(p.destaque, "#FFFFFF");
    var tinta = luz(fundo) > 0.4 ? "#141414" : "#FFFFFF";
    if (Math.abs(luz(dest) - luz(fundo)) < 0.12) dest = tinta;  // destaque igual aos cartões: sumiria, vai na cor da letra
    var icone = luz(dest) > 0.4 ? "#141414" : "#FFFFFF";
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif";
    var varia = /\d+\s+\d+/.test(String(p._faixa || ""));
    var pG = varia ? 800 : (p._peso || 800), pPal = varia ? 700 : (p._peso || 700), pDica = varia ? 500 : (p._peso || 500);

    // o tamanho: tudo diminui junto pra caber na caixa (medida pelo lugar que o editor dá, % da tela de 1080×1920)
    var bw = parseFloat(el.style.width) / 100 * W || 898, bh = parseFloat(el.style.height) / 100 * 1920 || 300;
    var fy = FILA + VAO, ALTO = fy + CAMPO.alt, FASE2 = CAMPO.alt + RESP.vao + RESP.alt, yA = (ALTO - FASE2) / 2;
    var s = Math.min(Math.max(MENOR, Math.min(1, bw / LARG)), bh / ALTO);   // caixa baixinha: diminui mais, nunca desce pro rosto
    function v(x) { return Math.round(x * s * 10) / 10; }
    var pw = v(LARG), ph = v(ALTO), fh = v(CAMPO.alt);
    var y0 = Math.max(0, Math.round((bh - ph) / 2 * 10) / 10);

    // as letras: as larguras da tabela; a grande e a digitada na mesma conta, cada uma no seu tamanho
    var LW = L.map(larg), SOMA = LW.reduce(function (a, b) { return a + b; }, 0);
    var G = Math.min(GRANDE, FILA_LARG / SOMA);
    var Tp = Math.min(LETRA.palavra, (LARG - TEXTO_X - BOTAO.larg - BOTAO.dir - 24) / SOMA);
    function xDe(i, tam, esq) { var x = esq; for (var j = 0; j < i; j++) x += LW[j] * tam; return x; }
    var gEsq = (LARG - SOMA * G) / 2;

    function div(css, pai, html) { var d = document.createElement("div"); d.style.cssText = css; if (html) d.innerHTML = html; (pai || el).appendChild(d); return d; }
    function svg(px, vb, corpo, py) {
      return '<svg xmlns="' + NS + '" width="' + px + '" height="' + (py || px) + '" viewBox="0 0 ' + vb + " " + (py ? vb * py / px : vb) +
        '" style="position:absolute;left:0;top:0;display:block;overflow:visible">' + corpo + "</svg>";
    }
    var pilha = div("position:absolute;left:" + Math.round((bw - pw) / 2 * 10) / 10 + "px;top:" + y0 + "px;width:" + pw + "px;height:" + ph +
      "px;opacity:0;font-family:" + fam + ";");
    var sombra = "filter:drop-shadow(0 " + v(14) + "px " + v(17) + "px rgba(0,0,0,.24)) drop-shadow(0 2px 3px rgba(0,0,0,.14));";

    // o fio da conversa: do pé da foto do comentário (já na altura de depois do Publicar) até o meio da resposta
    var fy1 = yA + CAMPO.alt, fy2 = fy1 + RESP.vao + RESP.alt / 2, fx2 = RESP.x;
    var fioCx = div("position:absolute;left:0;top:0;width:" + pw + "px;height:" + ph + "px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.2));", pilha,
      svg(pw, LARG, '<path d="M' + FIO.x + " " + (fy1 - 6) + " V" + (fy2 - 26) + " Q" + FIO.x + " " + fy2 + " " + (FIO.x + 26) + " " + fy2 + " H" + (fx2 + 4) +
        '" fill="none" stroke="' + fundo + '" stroke-width="' + FIO.grossura + '" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>', ph));
    var fio = fioCx.querySelector("path");

    // a resposta dela: a foto com a inicial do @ na cor de destaque, o @ e a hora, e a frase (palavra por palavra)
    var rTop = v(yA + CAMPO.alt + RESP.vao), rw = v(RESP.larg), rh = v(RESP.alt);
    var respCx = div("position:absolute;left:" + v(RESP.x) + "px;top:" + rTop + "px;width:" + rw + "px;height:" + rh + "px;opacity:0;transform-origin:50% 0%;" + sombra, pilha);
    var resp = div("position:absolute;inset:0;overflow:hidden;background:" + fundo + ";border-radius:" + v(CAMPO.postado) + "px;color:" + tinta + ";", respCx);
    var rf = v(RESP.foto);
    var ini = (perfil.replace(/^@+/, "").match(/[0-9A-Za-zÀ-ÿ]/) || ["•"])[0].toUpperCase();
    var rfoto = div("position:absolute;left:" + v(FOTO.x) + "px;top:" + Math.round((rh - rf) / 2) + "px;width:" + rf + "px;height:" + rf + "px;border-radius:50%;" +
      "background:" + dest + ";color:" + icone + ";text-align:center;line-height:" + rf + "px;font-weight:" + pG + ";font-size:" + v(26) + "px;", resp);
    rfoto.textContent = ini;
    var tx = v(TEXTO_X - 8), livre = RESP.larg - (TEXTO_X - 8) - 26;
    var rMeta = div("position:absolute;left:" + tx + "px;top:" + v(20) + "px;white-space:nowrap;line-height:1;font-weight:" + pDica + ";font-size:" +
      v(Math.min(LETRA.nome, livre / (Math.max(1, perfil.length + 8) * 0.55))) + "px;color:" + mistura(tinta, fundo, 0.55) + ";", resp);
    rMeta.innerHTML = '<b style="font-weight:' + pPal + ";color:" + tinta + '"></b><i style="font-style:normal;padding:0 ' + v(6) + 'px">·</i><span></span>';
    rMeta.querySelector("b").textContent = perfil; rMeta.querySelector("span").textContent = AGORA;
    var frase = PAL.join(" "), tamR = Math.min(RESP.texto, livre / (Math.max(1, frase.length) * 0.54));
    var rTxt = div("position:absolute;left:" + tx + "px;top:" + v(50) + "px;white-space:pre;line-height:" + v(44) + "px;font-weight:" + pPal + ";font-size:" +
      v(tamR) + "px;letter-spacing:-.01em;", resp);
    var rPal = PAL.map(function (w, i) {
      if (i) rTxt.appendChild(document.createTextNode(" "));
      var sp = document.createElement("span"); sp.style.cssText = "display:inline-block;opacity:0;"; sp.textContent = w; rTxt.appendChild(sp); return sp;
    });

    // o campo: a sombra no de fora (segue o recorte), o cartão recortado em pílula, que vira comentário postado
    var R0 = "inset(0px 0px 0px 0px round " + v(CAMPO.raio) + "px)", R1 = "inset(0px 0px 0px 0px round " + v(CAMPO.postado) + "px)";
    var campoCx = div("position:absolute;left:0;top:" + v(fy) + "px;width:" + pw + "px;height:" + fh + "px;opacity:0;transform-origin:50% 50%;" + sombra, pilha);
    var mola = div("position:absolute;inset:0;transform-origin:50% 100%;", campoCx);   // leva a pancada de cada letra
    var campo = div("position:absolute;inset:0;overflow:hidden;background:" + fundo + ";clip-path:" + R0 + ";color:" + tinta + ";", mola);
    var fd = v(FOTO.d);
    var foto = div("position:absolute;left:" + v(FOTO.x) + "px;top:" + Math.round((fh - fd) / 2) + "px;width:" + fd + "px;height:" + fd + "px;overflow:hidden;" +
      "border-radius:50%;background:" + mistura(tinta, fundo, 0.32) + ";", campo,
      svg(fd, 48, '<circle cx="24" cy="18.5" r="8.2" fill="' + fundo + '"/><path d="M8.5 47 C9.5 35 16 29.5 24 29.5 C32 29.5 38.5 35 39.5 47 Z" fill="' + fundo + '"/>'));
    var ctx = v(TEXTO_X);
    var nome = div("position:absolute;left:" + ctx + "px;top:" + v(19) + "px;white-space:nowrap;line-height:1;opacity:0;font-weight:" + pDica +
      ";font-size:" + v(LETRA.nome) + "px;color:" + mistura(tinta, fundo, 0.55) + ";", campo);
    nome.innerHTML = '<b style="font-weight:' + pPal + ";color:" + tinta + '"></b><i style="font-style:normal;padding:0 ' + v(6) + 'px">·</i><span></span>';
    nome.querySelector("b").textContent = VOCE; nome.querySelector("span").textContent = AGORA;
    var dica = div("position:absolute;left:" + ctx + "px;top:0;height:" + fh + "px;line-height:" + fh + "px;white-space:nowrap;font-weight:" + pDica +
      ";font-size:" + v(LETRA.dica) + "px;letter-spacing:-.01em;color:" + mistura(tinta, fundo, 0.45) + ";", campo);
    dica.textContent = DICA;
    // a palavra digitada: cada letra na sua casa (a mesma tabela das grandes), na cor de destaque
    var digit = div("position:absolute;left:" + ctx + "px;top:0;width:" + v(SOMA * Tp + 10) + "px;height:" + fh + "px;", campo);
    var tps = L.map(function (c, i) {
      return div("position:absolute;left:" + v(xDe(i, Tp, 0)) + "px;top:0;width:" + v(LW[i] * Tp) + "px;height:" + fh + "px;line-height:" + fh +
        "px;text-align:center;white-space:pre;opacity:0;transform-origin:50% 70%;font-weight:" + pG + ";font-size:" + v(Tp) + "px;color:" + dest + ";", digit, "")
        .appendChild(document.createTextNode(c)).parentNode;
    });
    var cursor = div("position:absolute;left:0;top:" + Math.round((fh - v(42)) / 2) + "px;width:" + Math.max(2.5, v(3.5)) + "px;height:" + v(42) +
      "px;border-radius:1px;background:" + dest + ";opacity:0;", digit);

    // o Publicar (apagado até a 1ª letra cair, aí acende na cor de destaque) e o coração no lugar dele depois
    var bW = v(BOTAO.larg), bH = v(BOTAO.alt), bY = Math.round((fh - bH) / 2);
    var envCx = div("position:absolute;right:" + v(BOTAO.dir) + "px;top:" + bY + "px;width:" + bW + "px;height:" + bH + "px;transform-origin:50% 50%;", campo);
    var env = div("position:absolute;inset:0;overflow:hidden;border-radius:" + bH / 2 + "px;transform-origin:50% 50%;background:" + mistura(tinta, fundo, 0.1) + ";", envCx);
    var pl = "position:absolute;inset:0;text-align:center;line-height:" + bH + "px;font-weight:" + pPal + ";font-size:" + v(BOTAO.letra) + "px;letter-spacing:-.01em;";
    div(pl + "color:" + mistura(tinta, fundo, 0.42) + ";", env).textContent = PUBLICAR;
    var aceso = div(pl + "opacity:0;background:" + dest + ";color:" + icone + ";", env);
    aceso.textContent = PUBLICAR;
    var cd = v(CORACAO.d), cy = Math.round((fh - cd) / 2);
    var COR = "M24 41 C11 32 5 25 5 17.5 C5 11.5 9.5 7 15 7 C19 7 22 9.5 24 13 C26 9.5 29 7 33 7 C38.5 7 43 11.5 43 17.5 C43 25 37 32 24 41 Z";
    var corCx = div("position:absolute;right:" + v(CORACAO.dir) + "px;top:" + cy + "px;width:" + cd + "px;height:" + cd + "px;opacity:0;transform-origin:50% 50%;", campo);
    var anel = div("position:absolute;inset:0;opacity:0;transform-origin:50% 50%;", corCx, svg(cd, 48, '<circle cx="24" cy="24" r="21" fill="none" stroke="' + dest + '" stroke-width="2.5"/>'));
    var cor = div("position:absolute;inset:0;transform-origin:50% 50%;", corCx, svg(cd, 48, '<path d="' + COR + '" fill="none" stroke="' + tinta +
      '" stroke-width="3.4" stroke-linejoin="round"/>'));
    var cheio = div("position:absolute;inset:0;opacity:0;", cor, svg(cd, 48, '<path d="' + COR + '" fill="' + dest + '" stroke="' + dest + '" stroke-width="3.4" stroke-linejoin="round"/>'));

    // as letras grandes: na cor de destaque com uma borda da cor dos cartões, na frente de tudo (caem dentro do campo)
    var bo = Math.max(2, v(G * BORDA)), aneis = [];
    for (var a = 0; a < 16; a++) {
      var ang = a / 16 * 2 * Math.PI;
      aneis.push((Math.cos(ang) * bo).toFixed(1) + "px " + (Math.sin(ang) * bo).toFixed(1) + "px 0 " + fundo);
    }
    var fila = div("position:absolute;left:0;top:0;width:" + pw + "px;height:" + v(FILA) + "px;filter:drop-shadow(0 " + v(10) + "px " + v(14) + "px rgba(0,0,0,.28));", pilha);
    var grandes = L.map(function (c, i) {
      var w = div("position:absolute;left:" + v(xDe(i, G, gEsq)) + "px;top:0;width:" + v(LW[i] * G) + "px;height:" + v(FILA) + "px;opacity:0;", fila);
      var g = div("position:absolute;inset:0;text-align:center;white-space:pre;line-height:" + v(FILA) + "px;font-weight:" + pG + ";font-size:" + v(G) +
        "px;color:" + dest + ";text-shadow:" + aneis.join(",") + ";transform-origin:50% 50%;", w);
      g.textContent = c;
      return [w, g];
    });

    // a chegada: o campo sobe no corte e o que tem dentro assenta; o cursor pisca esperando as letras
    tl.fromTo(pilha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
    tl.fromTo(campoCx, {opacity: 0, y: v(26), scale: 0.97}, {opacity: 1, y: 0, scale: 1, duration: 0.26 * k, ease: "power3.out", immediateRender: false}, inicio);
    tl.fromTo(dica, {opacity: 0, x: v(12)}, {opacity: 1, x: 0, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, inicio + 0.08 * k);
    var c0 = inicio + T.cai[0], cN = inicio + T.cai[n - 1], tp = inicio + T.posta;
    var bv = 1, bt = inicio + 0.14 * k;
    for (; bt < c0 - 0.06; bt += PISCA, bv = 1 - bv) tl.set(cursor, {opacity: bv}, bt);

    // cada letra: pula grande, segura, cai com peso (e encolhe) até a casa dela no campo; o campo leva a pancada
    var esc = Tp / G, mol = Math.min(0.035 * k, T.passo / 2);
    L.forEach(function (c, i) {
      var w = grandes[i][0], g = grandes[i][1], tA = inicio + T.pulos[i], tC = inicio + T.cai[i], tQ = tC - QUEDA * k;
      var dx = v(TEXTO_X + xDe(i, Tp, 0) + LW[i] * Tp / 2 - (xDe(i, G, gEsq) + LW[i] * G / 2));
      var dy = v(fy + CAMPO.alt / 2 - FILA / 2);
      tl.fromTo(w, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tA);
      tl.fromTo(g, {scale: 0.5, y: v(24)}, {scale: 1, y: 0, duration: 0.11 * k, ease: "back.out(2.4)", immediateRender: false}, tA);
      tl.fromTo(w, {y: 0}, {y: dy, duration: QUEDA * k, ease: "power2.in", immediateRender: false}, tQ);
      tl.fromTo(w, {x: 0}, {x: dx, duration: QUEDA * k, ease: "power3.in", immediateRender: false}, tQ);
      tl.fromTo(g, {scale: 1}, {scale: esc, duration: QUEDA * k, ease: "power3.in", immediateRender: false}, tQ + 0.001);
      tl.set(w, {opacity: 0}, tC);
      tl.fromTo(tps[i], {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tC);
      tl.fromTo(tps[i], {scaleY: 0.55, scaleX: 1.3, y: v(6)}, {scaleY: 1, scaleX: 1, y: 0, duration: 0.2 * k, ease: "back.out(3)", immediateRender: false}, tC);
      tl.fromTo(mola, {y: 0}, {y: v(Math.max(3, 9 - i)), duration: mol, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, tC);
      tl.set(cursor, {opacity: 1, x: v(xDe(i + 1, Tp, 0) + 2)}, tC);
    });
    tl.fromTo(dica, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, c0);
    tl.fromTo(aceso, {opacity: 0}, {opacity: 1, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, c0);
    for (bt = cN + PISCA * 0.5, bv = 0; bt < tp - 0.06; bt += PISCA, bv = 1 - bv) tl.set(cursor, {opacity: bv}, bt);
    tl.set(cursor, {opacity: 0}, tp + 0.067 * k);

    // o Publicar: o botão afunda e some, o coração aparece; o campo vira comentário postado e sobe pra abrir lugar
    tl.fromTo(env, {scale: 1}, {scale: 0.86, duration: 0.067 * k, ease: "power2.in", immediateRender: false}, tp);
    tl.fromTo(env, {scale: 0.86}, {scale: 1, duration: 0.18 * k, ease: "back.out(1.8)", immediateRender: false}, tp + 0.067 * k);
    tl.fromTo(envCx, {opacity: 1, scale: 1}, {opacity: 0, scale: 0.6, duration: 0.14 * k, ease: "power2.in", immediateRender: false}, tp + 0.15 * k);
    tl.fromTo(corCx, {opacity: 0, scale: 0.5}, {opacity: 1, scale: 1, duration: 0.24 * k, ease: "back.out(1.7)", immediateRender: false}, tp + 0.22 * k);
    var tq = tp + 0.1 * k;
    tl.fromTo(digit, {y: 0}, {y: v(DESCE_TEXTO), duration: 0.26 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(nome, {opacity: 0, y: -v(8)}, {opacity: 1, y: 0, duration: 0.24 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(campo, {clipPath: R0}, {clipPath: R1, duration: 0.26 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(campoCx, {y: 0}, {y: -v(fy - yA), duration: 0.3 * k, ease: "power3.out", immediateRender: false}, tq);

    // a resposta dela: o fio desce, o cartão cai no lugar e as palavras entram uma a uma
    var tr = inicio + T.resp;
    tl.fromTo(fio, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: 0.24 * k, ease: "power2.out", immediateRender: false}, tr - 0.06 * k);
    tl.fromTo(respCx, {opacity: 0, y: -v(30), scaleY: 0.75}, {opacity: 1, y: 0, scaleY: 1, duration: 0.26 * k, ease: "back.out(1.6)", immediateRender: false}, tr);
    rPal.forEach(function (sp, i) {
      tl.fromTo(sp, {opacity: 0, y: v(10)}, {opacity: 1, y: 0, duration: 0.14 * k, ease: "power3.out", immediateRender: false}, inicio + T.pals[i]);
    });

    // a curtida dela: o coração enche, dá um pulo e solta um anel
    var tk = inicio + T.curte;
    tl.fromTo(cheio, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tk);
    tl.fromTo(cor, {scale: 1.4}, {scale: 1, duration: 0.3 * k, ease: "back.out(2)", immediateRender: false}, tk);
    tl.fromTo(anel, {opacity: 0.9, scale: 0.7}, {opacity: 0, scale: 1.8, duration: 0.36 * k, ease: "power2.out", immediateRender: false}, tk);

    // o fecho: os dois sobem e somem, o comentário um pouco antes da resposta; sumidos 1 quadro antes do corte
    var tS = inicio + T.sai;
    tl.fromTo([campoCx, fioCx], {opacity: 1}, {opacity: 0, duration: 0.16 * k, ease: "power2.in", immediateRender: false}, tS);
    tl.fromTo(respCx, {opacity: 1}, {opacity: 0, duration: 0.16 * k, ease: "power2.in", immediateRender: false}, tS + 0.05 * k);
    tl.fromTo(pilha, {y: 0}, {y: -v(90), duration: 0.21 * k, ease: "power3.in", immediateRender: false}, tS);
  };
})();
