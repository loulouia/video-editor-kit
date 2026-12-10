/* Pedido pra IA (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). Uma barra
   de pedido pra IA abre de uma bolinha no espaço livre acima da cabeça dela e digita o pedido, palavra por palavra (as
   letras rápidas, um respiro entre as palavras). Depois o pedido é enviado: o botão afunda, a seta sai pra cima, um anel
   gira no lugar dela, a etiqueta pequena vira "ENVIADO" e uma linha corre pela base da barra. Quando a linha chega no fim,
   o pedido sobe e o resultado entra no lugar dele, a etiqueta vira "FEITO" e o anel vira um certinho que se desenha. Perto
   do corte a barra fecha de volta na bolinha e some, um quadro antes do corte.
   No canto de cima, à esquerda da barra, o logo da IA: de fábrica uma faísca desenhada aqui (raios arredondados saindo
   do centro, laranja-terracota); ela pode trocar por outro logo (campo logo, uma imagem).
   O lugar é o espaço livre acima da cabeça que o editor dá (a caixa do efeito); sem espaço ali, embaixo do queixo. A barra
   diminui pra caber na caixa, nunca no rosto. O botão, a linha e o cursor vêm na cor do campo destaque (preto de
   fábrica); a letra sai clara ou escura sozinha pela cor da barra.
   Sons: abre, teclas (uma por letra, no máximo uma a cada 0,055 s), envia e pronto (nesta pasta; o motor põe no vídeo
   pelo EFEITOS_SONS, só pela duração do quadro, a mesma conta do desenho).
   params: texto (o pedido), resultado (o que volta), fonte (o motor manda _familia, _peso e _faixa), fundo (a barra),
   destaque (o botão, a linha, o cursor), logo (o endereço da imagem do logo; "" = a faísca de fábrica), sons. Só tweens na `tl`; as letras aparecem com `display` (texto digitado).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LARG = 960, ALT = 148;    // px: a barra no tamanho cheio (diminui pra caber na caixa que o editor dá)
  var MENOR = 0.5;              // a barra nunca diminui mais que isso
  var DESCE = 42;               // px: a barra fica até isso abaixo do topo da caixa (centrada quando a caixa é baixa)
  var RAIO = 34;                // px: o canto da barra
  var MARGEM = 46;              // px: onde a etiqueta e o texto começam
  var ROTULO = {y: 24, alt: 28, letra: 20};          // px: a etiqueta pequena em cima do texto
  var LOGO = {lado: 42, vao: 12};                    // px: o logo no canto de cima, à esquerda, e o vão até a etiqueta
  var LOGO_COR = "#D97757";     // a faísca de fábrica (laranja-terracota)
  var RAIOS = [0, 4, -3, 2, -4, 3, 0, -2, 4, -3, 2, -1];             // graus: o desvio de cada um dos 12 raios da faísca
  var RAIO_LEN = [35, 29, 33, 27, 35, 30, 32, 28, 34, 29, 33, 27];   // o comprimento de cada raio (de 80 = o lado)
  var CAMPO = {y: 56, larg: 770, alt: 72, letra: 44, resultado: 50};   // px: o texto digitado e o resultado
  var MENOR_TXT = 0.62;         // o pedido nunca diminui mais que isso (o que passar, a janela corta no fim)
  var BOTAO = {x: 844, y: 32, d: 84};                // px: o botão de enviar
  var FAIXA = 6;                // px: a linha que corre pela base
  var ETIQUETAS = ["PEDIDO", "ENVIADO", "FEITO"];    // a etiqueta: esperando, enviado, feito
  var ABRE = 0.36;              // s: a bolinha abre na barra
  var TIPO0 = 0.3;              // s depois do começo: a 1ª letra
  var TIPO1 = 1.35;             // s antes do corte: a última letra
  var ENVIA = 1.15;             // s antes do corte: o toque no enviar
  var PRONTO = 0.62;            // s antes do corte: o resultado entra
  var FECHA = 0.3;              // s antes do corte: a barra começa a fechar (some 0,06 s antes do corte)
  var RESPIRO = 2.2;            // o vão entre duas palavras vale isso em letras (o digitar respira entre as palavras)
  var PISCA = 0.27;             // s: o cursor pisca enquanto espera o enviar
  var GIRO = 0.6;               // s: uma volta do anel
  var TECLA_MIN = 0.055;        // s: o menor tempo entre dois sons de tecla
  var CURTO = 2.6;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, NS = "http://www.w3.org/2000/svg";

  function pedido(p) { return String(p.texto || "").replace(/\s+/g, " ").trim(); }

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto (nunca corta no meio)
  function tempos(txt, duracao) {
    var k = Math.min(1, duracao / CURTO), D = duracao / k;      // D: o quadro "de casa" (nunca menor que CURTO)
    var a = TIPO0 * k, b = (D - TIPO1) * k, ch = Array.from(txt), peso = [], soma = 0;
    ch.forEach(function (c) { var w = c === " " ? RESPIRO : 1; peso.push(soma); soma += w; });
    var letras = ch.map(function (c, i) { return a + (b - a) * (soma > 1 ? peso[i] / (soma - 1) : 0); });
    return {k: k, letras: letras, fimTipo: b, envia: (D - ENVIA) * k, pronto: (D - PRONTO) * k, fecha: (D - FECHA) * k};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["pedido-ia"] = function (p, inicio, duracao) {
    var txt = pedido(p), T = tempos(txt, duracao), s = [[inicio, "abre.wav"]], ult = -1;
    if (!txt) return [];                                         // sem pedido, sem desenho: sem som também
    Array.from(txt).forEach(function (c, i) {
      if (c !== " " && T.letras[i] - ult >= TECLA_MIN) { s.push([inicio + T.letras[i], "teclas.wav"]); ult = T.letras[i]; }
    });
    return s.concat([[inicio + T.envia, "envia.wav"], [inicio + T.pronto, "pronto.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function svg(px, corpo) {
    return '<svg xmlns="' + NS + '" width="' + px + '" height="' + px + '" viewBox="0 0 80 80" style="position:absolute;left:0;top:0;display:block">' + corpo + "</svg>";
  }

  window.EFEITOS["pedido-ia"] = function (el, p, inicio, duracao, tl) {
    var txt = pedido(p); if (!txt) return;
    var res = String(p.resultado || "Pronto").replace(/\s+/g, " ").trim();
    var T = tempos(txt, duracao), k = T.k;
    var fundo = hex(p.fundo, "#FFFFFF"), dest = hex(p.destaque, "#141414");
    var tinta = luz(fundo) > 0.4 ? "#16161A" : "#FFFFFF";
    var apagada = luz(fundo) > 0.4 ? "rgba(22,22,26,.5)" : "rgba(255,255,255,.58)";
    if (Math.abs(luz(dest) - luz(fundo)) < 0.12) dest = tinta;  // destaque igual à barra: o botão sumiria, vai na cor da letra
    var icone = luz(dest) > 0.4 ? "#16161A" : "#FFFFFF";
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif";
    var varia = /\d+\s+\d+/.test(String(p._faixa || "")), pesoTxt = varia ? 500 : (p._peso || 500), pesoRes = varia ? 700 : (p._peso || 700);

    // o lugar pelo que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede
    var bw = parseFloat(el.style.width) / 100 * W || 898, bh = parseFloat(el.style.height) / 100 * 1920 || ALT;
    var s = Math.max(MENOR, Math.min(1, bw / LARG, bh / ALT));
    function v(x) { return Math.round(x * s * 10) / 10; }
    var cw = v(LARG), ch = v(ALT), x0 = Math.round((bw - cw) / 2 * 10) / 10, y0 = Math.max(0, Math.min((bh - ch) / 2, v(DESCE)));
    var rH = v(CAMPO.alt), lH = v(ROTULO.alt), bd = v(BOTAO.d);
    var PILL = "inset(0px " + (cw - ch) + "px 0px 0px round " + (ch / 2) + "px)", FULL = "inset(0px 0px 0px 0px round " + v(RAIO) + "px)";

    function div(css, pai, html) { var d = document.createElement("div"); d.style.cssText = css; if (html) d.innerHTML = html; (pai || el).appendChild(d); return d; }

    // a barra: a caixa que aparece e sai (com a sombra, que segue o recorte), e o cartão que abre da bolinha
    var caixa = div("position:absolute;left:" + x0 + "px;top:" + y0 + "px;width:" + cw + "px;height:" + ch + "px;opacity:0;" +
      "filter:drop-shadow(0 " + v(14) + "px " + v(17) + "px rgba(0,0,0,.26)) drop-shadow(0 2px 3px rgba(0,0,0,.16));");
    var card = div("position:absolute;inset:0;overflow:hidden;background:" + fundo + ";clip-path:" + PILL + ";" +
      "box-shadow:inset 0 0 0 1.5px rgba(0,0,0,.06);border-radius:" + v(RAIO) + "px;font-family:" + fam + ";color:" + tinta + ";", caixa);

    // o logo, no canto de cima à esquerda: a imagem que ela carregou, ou a faísca desenhada aqui
    var lg = v(LOGO.lado), logo = div("position:absolute;left:" + v(MARGEM) + "px;top:" + (v(ROTULO.y) + (lH - lg) / 2) + "px;width:" + lg + "px;height:" + lg + "px;", card);
    if (p.logo) {
      var img = document.createElement("img");
      img.src = p.logo;
      img.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;object-fit:contain";
      logo.appendChild(img);
    } else {
      logo.innerHTML = svg(lg, RAIOS.map(function (d, i) {
        var a = (i * 30 + d - 90) * Math.PI / 180, L = RAIO_LEN[i];
        return '<line x1="40" y1="40" x2="' + (40 + L * Math.cos(a)).toFixed(2) + '" y2="' + (40 + L * Math.sin(a)).toFixed(2) + '"/>';
      }).join("").replace(/^/, '<g stroke="' + LOGO_COR + '" stroke-width="8.5" stroke-linecap="round">') + "</g>");
    }

    // a etiqueta: três palavras empilhadas numa janela da altura de uma (a de agora sobe e a próxima entra por baixo)
    var rot = div("position:absolute;left:" + (v(MARGEM) + lg + v(LOGO.vao)) + "px;top:" + v(ROTULO.y) + "px;width:" + v(400) + "px;height:" + lH + "px;overflow:hidden;", card);
    var labs = ETIQUETAS.map(function (t, i) {
      var l = div("position:absolute;left:0;top:" + (i ? lH : 0) + "px;height:" + lH + "px;line-height:" + lH + "px;white-space:nowrap;" +
        "font-weight:600;font-size:" + v(ROTULO.letra) + "px;letter-spacing:.18em;color:" + apagada + ";", rot);
      l.textContent = t;
      return l;
    });

    // o campo: o pedido, letra por letra, sempre inteiro na barra (diminui junto pra caber, medido quando a barra
    // aparece). O resultado espera logo abaixo, na mesma janela.
    var linha = div("position:absolute;left:" + v(MARGEM) + "px;top:" + v(CAMPO.y) + "px;width:" + v(CAMPO.larg) + "px;height:" + rH + "px;overflow:hidden;", card);
    var campo = div("position:absolute;left:0;top:0;width:max-content;transform-origin:0% 50%;height:" + rH + "px;line-height:" + rH + "px;white-space:pre;" +
      "font-weight:" + pesoTxt + ";font-size:" + v(CAMPO.letra) + "px;letter-spacing:-.018em;", linha);
    var letras = Array.from(txt).map(function (c) { var sp = document.createElement("span"); sp.textContent = c; sp.style.display = "none"; campo.appendChild(sp); return sp; });
    var cursor = document.createElement("span");
    cursor.style.cssText = "display:inline-block;width:" + Math.max(2.5, v(4)) + "px;height:" + v(50) + "px;margin-left:" + v(3) + "px;vertical-align:" + (-v(9)) +
      "px;border-radius:1px;background:" + dest + ";";
    campo.appendChild(cursor);
    var feito = div("position:absolute;left:0;top:" + rH + "px;height:" + rH + "px;line-height:" + rH + "px;white-space:nowrap;transform-origin:0% 50%;" +
      "font-weight:" + pesoRes + ";font-size:" + v(CAMPO.resultado) + "px;letter-spacing:-.015em;", linha);
    feito.textContent = res;

    // o botão: a seta, o anel que gira, o certinho que se desenha
    var btn = div("position:absolute;left:" + v(BOTAO.x) + "px;top:" + v(BOTAO.y) + "px;width:" + bd + "px;height:" + bd + "px;overflow:hidden;" +
      "border-radius:50%;background:" + dest + ";", card);
    var traco = 'fill="none" stroke="' + icone + '" stroke-linecap="round" stroke-linejoin="round"';
    var seta = div("position:absolute;inset:0;", btn, svg(bd, '<path d="M40 55 V25 M28 37 L40 25 L52 37" ' + traco + ' stroke-width="4.5"/>'));
    var anel = div("position:absolute;inset:0;opacity:0;", btn, svg(bd, '<circle cx="40" cy="40" r="13" ' + traco + ' stroke-width="4" opacity=".3"/>' +
      '<path d="M40 27 A13 13 0 0 1 53 40" ' + traco + ' stroke-width="4"/>'));
    var certo = div("position:absolute;inset:0;", btn, svg(bd, '<path d="M27 41 L36 50 L54 31" ' + traco + ' stroke-width="5" pathLength="1" ' +
      'stroke-dasharray="1" stroke-dashoffset="1"/>'));
    var certoP = certo.querySelector("path");

    // a linha que corre pela base
    var faixa = div("position:absolute;left:0;bottom:0;width:" + cw + "px;height:" + v(FAIXA) + "px;background:" + dest + ";transform-origin:0% 50%;transform:scaleX(0);", card);

    // o pedido e o resultado cabem na janela: medidos quando a barra aparece (a fonte já carregou)
    var cv = document.createElement("canvas"), cx = cv.getContext("2d");
    tl.set(campo, {scale: function () {
      cx.font = pesoTxt + " " + v(CAMPO.letra) + "px " + fam;
      var m = (cx.measureText(txt).width || v(CAMPO.letra) * 0.55 * txt.length) + v(12);   // + o cursor
      return Math.max(MENOR_TXT, Math.min(1, v(CAMPO.larg) / m));
    }}, inicio + Math.min(T.letras[0] || 0, 0.1));
    tl.set(feito, {scale: function () {
      cx.font = pesoRes + " " + v(CAMPO.resultado) + "px " + fam;
      var m = cx.measureText(res).width || v(CAMPO.resultado) * 0.56 * res.length;
      return Math.min(1, v(CAMPO.larg) / m);
    }}, inicio + Math.min(T.letras[0] || 0, 0.1));

    // a chegada: aparece no corte e a bolinha abre na barra (o botão aparece por último)
    tl.fromTo(caixa, {opacity: 0, y: v(16)}, {opacity: 1, y: 0, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, inicio);
    tl.fromTo(card, {clipPath: PILL}, {clipPath: FULL, duration: ABRE * k, ease: "expo.out", immediateRender: false}, inicio);

    // o pedido: cada letra no seu tempo (o cursor anda junto, sozinho)
    letras.forEach(function (sp, i) { tl.set(sp, {display: "inline"}, inicio + T.letras[i]); });

    // o cursor: firme enquanto digita, pisca esperando o enviar, some no enviar
    var tv = inicio + T.envia;
    for (var bt = inicio + T.fimTipo + PISCA, bv = 0; bt < tv - 0.12; bt += PISCA, bv = 1 - bv) tl.set(cursor, {opacity: bv}, bt);
    tl.set(cursor, {opacity: 0}, tv);

    // o enviar: o botão afunda, a seta sai pra cima, o anel entra girando, a etiqueta vira ENVIADO, o pedido apaga um pouco
    var tp = inicio + T.pronto;
    tl.fromTo(btn, {scale: 1}, {scale: 0.84, duration: 0.07 * k, ease: "power2.in", immediateRender: false}, tv);
    tl.fromTo(btn, {scale: 0.84}, {scale: 1, duration: 0.32 * k, ease: "back.out(1.8)", immediateRender: false}, tv + 0.07 * k);
    tl.fromTo(seta, {y: 0}, {y: -v(70), duration: 0.14 * k, ease: "power2.in", immediateRender: false}, tv + 0.02 * k);
    tl.fromTo(anel, {opacity: 0, scale: 0.4}, {opacity: 1, scale: 1, duration: 0.2 * k, ease: "back.out(1.6)", immediateRender: false}, tv + 0.16 * k);
    tl.fromTo(anel, {rotation: 0}, {rotation: 360 * Math.max(1, Math.ceil((tp - tv) / GIRO)), duration: Math.max(0.1, tp - tv - 0.16 * k), ease: "none",
      immediateRender: false, transformOrigin: "50% 50%"}, tv + 0.16 * k);
    tl.fromTo(labs[0], {y: 0}, {y: -lH, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, tv);
    tl.fromTo(labs[1], {y: 0}, {y: -lH, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, tv);
    tl.fromTo(campo, {opacity: 1}, {opacity: 0.5, duration: 0.2 * k, ease: "power2.out", immediateRender: false}, tv + 0.06 * k);
    tl.fromTo(faixa, {scaleX: 0}, {scaleX: 1, duration: Math.max(0.1, tp - tv - 0.1 * k), ease: "power1.inOut", immediateRender: false}, tv + 0.1 * k);

    // feito: o pedido sobe e sai enquanto o resultado entra por baixo (uma faixa só, nunca se misturam), a etiqueta vira
    // FEITO, o anel vira um certinho que se desenha e o botão dá um pulinho
    var t1 = tp - 0.04 * k;
    tl.fromTo(campo, {y: 0}, {y: -rH, duration: 0.26 * k, ease: "power3.inOut", immediateRender: false}, t1);
    tl.fromTo(feito, {y: 0}, {y: -rH, duration: 0.26 * k, ease: "power3.inOut", immediateRender: false}, t1);
    tl.fromTo(labs[1], {y: -lH}, {y: -2 * lH, duration: 0.22 * k, ease: "power3.inOut", immediateRender: false}, t1);
    tl.fromTo(labs[2], {y: 0}, {y: -lH, duration: 0.22 * k, ease: "power3.inOut", immediateRender: false}, t1);
    tl.fromTo(anel, {opacity: 1}, {opacity: 0, duration: 0.1 * k, ease: "power2.in", immediateRender: false}, t1);
    tl.fromTo(certoP, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: 0.2 * k, ease: "power2.out", immediateRender: false}, tp);
    tl.fromTo(btn, {scale: 1}, {scale: 1.12, duration: 0.08 * k, ease: "power2.out", immediateRender: false}, tp);
    tl.fromTo(btn, {scale: 1.12}, {scale: 1, duration: 0.2 * k, ease: "back.out(2)", immediateRender: false}, tp + 0.08 * k);

    // a saída: a barra fecha de volta na bolinha e sobe um pouco, sumindo antes do corte
    var tf = inicio + T.fecha;
    tl.fromTo(card, {clipPath: FULL}, {clipPath: PILL, duration: 0.2 * k, ease: "expo.in", immediateRender: false}, tf);
    tl.fromTo(caixa, {opacity: 1, y: 0}, {opacity: 0, y: -v(14), duration: 0.08 * k, ease: "power2.in", immediateRender: false}, tf + 0.16 * k);
  };
})();
