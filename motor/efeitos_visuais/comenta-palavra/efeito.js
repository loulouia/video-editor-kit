/* Comenta a palavra (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   pedido de comentário dela, em cena: no corte um recado pula no espaço livre acima da cabeça ("Comenta QUERO que eu te
   mando") e logo embaixo sobe um campo de comentário. A palavra é digitada no campo, letra por letra, e a mesma palavra
   acende no recado, junto com cada letra, na cor de destaque. Um toque envia: o botão afunda, a seta sai, o campo vira um
   comentário postado ("você · agora") e aparece o coração, que logo enche (a curtida dela). Perto do corte o comentário
   sobe e entra no recado, que dá um pulinho com a pancada e some, um quadro antes do corte.
   O lugar é o espaço livre acima da cabeça que o editor dá (a caixa do efeito); sem espaço ali, embaixo do queixo. O
   recado vai em 1 ou 2 linhas, o que deixar tudo maior, e tudo diminui pra caber na caixa, nunca no rosto. A letra sai
   clara ou escura sozinha pela cor dos cartões; o botão, o cursor, a marca da palavra e o coração vêm na cor de destaque.
   Sons: chega, teclas (uma por letra, no máximo uma a cada 0,055 s), envia e curtida (nesta pasta; o motor põe no vídeo
   pelo EFEITOS_SONS, só pela duração do quadro, a mesma conta do desenho).
   params: texto (o recado), palavra (o que é comentado), fonte (o motor manda _familia, _peso e _faixa), fundo (os
   cartões), destaque, sons. Só tweens na `tl`; as letras aparecem com `display` (texto digitado).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LARG = 960;               // px: a largura do efeito no tamanho cheio (diminui pra caber na caixa que o editor dá)
  var MENOR = 0.5;              // o efeito nunca diminui mais que isso pela largura (pela altura, o que a caixa pedir)
  var RECADO = {letra: 54, linha: 78, lado: 26, raio: 16};    // px: o recado (letra, altura de cada linha, margem do lado, canto)
  var LETRA_LARG = 0.56;        // a largura média de uma letra do recado, em "letras" (só pra escolher 1 ou 2 linhas)
  var VAO = 22;                 // px: entre o recado e o campo
  var CAMPO = {larg: 900, alt: 104, raio: 52, postado: 26};  // px: o campo (canto de campo; canto de comentário postado)
  var FOTO = {x: 22, d: 60};    // px: a foto de quem comenta (o bonequinho)
  var TEXTO_X = 104;            // px: onde o texto começa no campo
  var LETRA = {dica: 33, palavra: 37, nome: 23};             // px: a dica do campo vazio, a palavra digitada, o "você · agora"
  var DESCE_TEXTO = 16;         // px: o quanto a palavra desce quando o comentário é postado (abre lugar pro nome)
  var BOTAO = {d: 60, dir: 22}; // px: o botão de enviar (diâmetro, distância da direita)
  var CORACAO = {d: 48, dir: 28};                            // px: o coração
  var MARCA = 6;                // px: o quanto a marca da palavra passa das letras, pros lados
  var AFASTA = 7;               // px: o espaço a mais dos dois lados da palavra marcada (a marca não encosta nas vizinhas)
  var VOCE = "você", AGORA = "agora", DICA = "Adicione um comentário…";   // o nome, a hora e a dica do campo vazio
  var CAMPO_SOBE = 0.08;        // s depois do corte: o campo sobe embaixo do recado
  var TIPO0 = 0.5;              // s depois do corte: a 1ª letra (em quadro longo vem mais tarde, pelo ESTICA)
  var ESTICA = 0.35;            // de cada s a mais que o CURTO, isso vai pra antes de digitar (o resto fica no comentário pronto)
  var LETRA_T = 0.075;          // s entre duas letras
  var TIPO_MAX = 0.6;           // s: a palavra inteira nunca leva mais que isso
  var POSTA = 0.28;             // s depois da última letra: o toque no enviar
  var CURTE = 0.4;              // s depois do enviar: o coração enche
  var FECHA = 0.62;             // s antes do corte: o comentário sobe e entra no recado
  var SAI = 0.2;                // s antes do corte: o recado some (sumido 0,06 s antes do corte)
  var PISCA = 0.27;             // s: o cursor pisca esperando
  var TECLA_MIN = 0.055;        // s: o menor tempo entre dois sons de tecla
  var CURTO = 2.6;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  function limpo(v, d) { return String(v || d || "").replace(/\s+/g, " ").trim(); }
  function chave(t) { return t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]/g, ""); }

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto (nunca corta no meio)
  function tempos(n, duracao) {
    var k = Math.min(1, duracao / CURTO), D = duracao / k, extra = Math.max(0, D - CURTO);
    var t0 = TIPO0 + ESTICA * extra, passo = Math.min(LETRA_T, TIPO_MAX / Math.max(1, n)), letras = [];
    for (var i = 0; i < n; i++) letras.push((t0 + i * passo) * k);
    var fim = t0 + Math.max(0, n - 1) * passo, posta = fim + POSTA;
    var sai = Math.min((D - SAI) * k, duracao - QD - 0.14 * k);
    return {k: k, letras: letras, tipo0: t0 * k, fimTipo: fim * k, passo: passo * k, posta: posta * k, curte: (posta + CURTE) * k,
            fecha: Math.min((D - FECHA) * k, sai - 0.38 * k), sai: sai};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["comenta-palavra"] = function (p, inicio, duracao) {
    var pal = Array.from(limpo(p.palavra, "QUERO")), T = tempos(pal.length, duracao), s = [[inicio, "chega.wav"]], ult = -1;
    pal.forEach(function (c, i) {
      if (c !== " " && T.letras[i] - ult >= TECLA_MIN) { s.push([inicio + T.letras[i], "teclas.wav"]); ult = T.letras[i]; }
    });
    return s.concat([[inicio + T.posta, "envia.wav"], [inicio + T.curte, "curtida.wav"]]);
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

  // o recado em palavras, com o pedaço que é a palavra do comentário marcado (sem as aspas e a pontuação em volta)
  function partes(txt, pal) {
    var ws = txt.split(" "), alvo = pal.split(" ").map(chave), de = -1;
    for (var i = 0; i + alvo.length <= ws.length && de < 0; i++) {
      if (ws.slice(i, i + alvo.length).every(function (w, j) { return chave(w) === alvo[j] && alvo[j]; })) de = i;
    }
    return {ws: ws, de: de, ate: de < 0 ? -1 : de + alvo.length};
  }
  // onde quebrar em 2 linhas: as duas do tamanho mais parecido, nunca no meio da palavra do comentário
  function quebra(P) {
    var melhor = -1, nota = 1e9;
    for (var j = 1; j < P.ws.length; j++) {
      if (P.de >= 0 && j > P.de && j < P.ate) continue;
      var a = P.ws.slice(0, j).join(" ").length, b = P.ws.slice(j).join(" ").length;
      if (Math.max(a, b) < nota) { nota = Math.max(a, b); melhor = j; }
    }
    return melhor;
  }

  window.EFEITOS["comenta-palavra"] = function (el, p, inicio, duracao, tl) {
    var txt = limpo(p.texto, "Comenta QUERO que eu te mando"), pal = limpo(p.palavra, "QUERO");
    if (!txt || !pal) return;
    var T = tempos(Array.from(pal).length, duracao), k = T.k;
    var fundo = hex(p.fundo, "#FFFFFF"), dest = hex(p.destaque, "#FFFFFF");
    var tinta = luz(fundo) > 0.4 ? "#141414" : "#FFFFFF";
    if (Math.abs(luz(dest) - luz(fundo)) < 0.12) dest = tinta;  // destaque igual aos cartões: sumiria, vai na cor da letra
    var icone = luz(dest) > 0.4 ? "#141414" : "#FFFFFF";
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif";
    var varia = /\d+\s+\d+/.test(String(p._faixa || ""));
    var pRec = varia ? 800 : (p._peso || 800), pPal = varia ? 700 : (p._peso || 700), pDica = varia ? 500 : (p._peso || 500);

    // 1 ou 2 linhas: a que deixar tudo maior na caixa (medida pelo lugar que o editor dá, % da tela de 1080×1920)
    var bw = parseFloat(el.style.width) / 100 * W || 898, bh = parseFloat(el.style.height) / 100 * 1920 || 280;
    var P = partes(txt, pal), j = quebra(P);
    var opc = [[P.ws]].concat(j > 0 ? [[P.ws.slice(0, j), P.ws.slice(j)]] : []).map(function (ls) {
      var larg = Math.max.apply(null, ls.map(function (l) { return l.join(" ").length; })) * LETRA_LARG * RECADO.letra + 2 * RECADO.lado;
      var alt = ls.length * RECADO.linha + VAO + CAMPO.alt;
      return {ls: ls, alt: alt, s: Math.min(1, bw / Math.max(CAMPO.larg, Math.min(LARG, larg)), bh / alt)};
    });
    var esc = opc.length > 1 && opc[1].s >= opc[0].s ? opc[1] : opc[0];
    var s = Math.min(Math.max(MENOR, esc.s), bh / esc.alt);    // caixa baixinha: diminui mais, nunca desce pro rosto
    function v(x) { return Math.round(x * s * 10) / 10; }
    var lh = v(RECADO.linha), recH = esc.ls.length * lh, fw = v(CAMPO.larg), fh = v(CAMPO.alt), fx = Math.round((bw - fw) / 2 * 10) / 10;
    var fy = recH + v(VAO), y0 = Math.max(0, Math.round((bh - (fy + fh)) / 2 * 10) / 10);

    function div(css, pai, html) { var d = document.createElement("div"); d.style.cssText = css; if (html) d.innerHTML = html; (pai || el).appendChild(d); return d; }
    function svg(px, vb, corpo) {
      return '<svg xmlns="' + NS + '" width="' + px + '" height="' + px + '" viewBox="0 0 ' + vb + " " + vb +
        '" style="position:absolute;left:0;top:0;display:block;overflow:visible">' + corpo + "</svg>";
    }
    var pilha = div("position:absolute;left:0;top:" + y0 + "px;width:" + bw + "px;height:" + (fy + fh) + "px;opacity:0;font-family:" + fam + ";");

    // o recado: cada linha numa faixa dos cartões, as linhas coladas; a palavra do comentário ganha uma marca na cor de
    // destaque por cima (com a letra clara ou escura), que se abre da esquerda pra direita junto com a digitação
    var ajuste = div("position:absolute;left:0;top:0;width:" + bw + "px;height:" + recH + "px;transform-origin:50% 100%;", pilha);
    var rec = div("position:absolute;inset:0;transform-origin:50% 50%;", ajuste);
    var marca = null, palRec = null, pos = 0, linhasTxt = [];
    esc.ls.forEach(function (ws, i) {
      var faixa = div("position:absolute;left:0;top:" + (i * lh - (i ? 1 : 0)) + "px;width:100%;height:" + (lh + (i ? 1 : 0)) + "px;text-align:center;", rec);
      var sp = document.createElement("span");
      sp.style.cssText = "display:inline-block;height:" + lh + "px;line-height:" + lh + "px;padding:0 " + v(RECADO.lado) + "px;white-space:pre;" +
        "background:" + fundo + ";color:" + tinta + ";border-radius:" + v(RECADO.raio) + "px;font-weight:" + pRec + ";font-size:" + v(RECADO.letra) +
        "px;letter-spacing:-.025em;";
      faixa.appendChild(sp);
      linhasTxt.push(ws.join(" "));
      ws.forEach(function (w, n) {
        var g = pos + n;
        if (n) sp.appendChild(document.createTextNode(" "));
        if (g < P.de || g >= P.ate) { sp.appendChild(document.createTextNode(w)); return; }
        // a palavra do comentário: a pontuação de fora (aspas) fica fora da marca
        var m = w.match(/^([^0-9A-Za-zÀ-ÿ]*)(.*?)([^0-9A-Za-zÀ-ÿ]*)$/) || ["", "", w, ""];
        if (g === P.de && m[1]) sp.appendChild(document.createTextNode(m[1]));
        var miolo = (g === P.de ? m[2] : m[1] + m[2]) + (g === P.ate - 1 ? "" : m[3]);
        if (!palRec) {
          palRec = document.createElement("span");
          palRec.style.cssText = "position:relative;display:inline-block;margin:0 " + v(AFASTA) + "px;transform-origin:50% 50%;";
          sp.appendChild(palRec);
        } else palRec.appendChild(document.createTextNode(" "));
        palRec.appendChild(document.createTextNode(miolo));
        if (g === P.ate - 1 && m[3]) sp.appendChild(document.createTextNode(m[3]));
      });
      pos += ws.length;
    });
    if (palRec) {
      var mg = v(MARCA), mv = Math.round(lh * 0.12);
      marca = document.createElement("span");
      marca.style.cssText = "position:absolute;left:" + (-mg) + "px;right:" + (-mg) + "px;top:" + mv + "px;height:" + (lh - 2 * mv) + "px;line-height:" +
        (lh - 2 * mv) + "px;padding-left:" + mg + "px;white-space:pre;text-align:left;background:" + dest + ";color:" + icone + ";border-radius:" + v(10) +
        "px;clip-path:inset(0% 100% 0% 0%);";
      marca.textContent = palRec.textContent;
      palRec.appendChild(marca);
    }

    // o campo: a sombra no de fora (segue o recorte), o cartão recortado em pílula, que vira comentário postado
    var R0 = "inset(0px 0px 0px 0px round " + v(CAMPO.raio) + "px)", R1 = "inset(0px 0px 0px 0px round " + v(CAMPO.postado) + "px)";
    var campoCx = div("position:absolute;left:" + fx + "px;top:" + fy + "px;width:" + fw + "px;height:" + fh + "px;opacity:0;transform-origin:50% 50%;" +
      "filter:drop-shadow(0 " + v(14) + "px " + v(17) + "px rgba(0,0,0,.24)) drop-shadow(0 2px 3px rgba(0,0,0,.14));", pilha);
    var campo = div("position:absolute;inset:0;overflow:hidden;background:" + fundo + ";clip-path:" + R0 + ";color:" + tinta + ";", campoCx);
    var fd = v(FOTO.d), fo = v(FOTO.x);
    var foto = div("position:absolute;left:" + fo + "px;top:" + Math.round((fh - fd) / 2) + "px;width:" + fd + "px;height:" + fd + "px;overflow:hidden;" +
      "border-radius:50%;opacity:0;background:" + mistura(tinta, fundo, 0.32) + ";", campo,
      svg(fd, 48, '<circle cx="24" cy="18.5" r="8.2" fill="' + fundo + '"/><path d="M8.5 47 C9.5 35 16 29.5 24 29.5 C32 29.5 38.5 35 39.5 47 Z" fill="' + fundo + '"/>'));
    var tx = v(TEXTO_X);
    var nome = div("position:absolute;left:" + tx + "px;top:" + v(19) + "px;white-space:nowrap;line-height:1;opacity:0;font-weight:" + pDica +
      ";font-size:" + v(LETRA.nome) + "px;color:" + mistura(tinta, fundo, 0.55) + ";", campo);
    nome.innerHTML = '<b style="font-weight:' + pPal + ";color:" + tinta + '"></b><i style="font-style:normal;padding:0 ' + v(6) + 'px">·</i><span></span>';
    nome.querySelector("b").textContent = VOCE; nome.querySelector("span").textContent = AGORA;
    var dica = div("position:absolute;left:" + tx + "px;top:0;height:" + fh + "px;line-height:" + fh + "px;white-space:nowrap;opacity:0;font-weight:" + pDica +
      ";font-size:" + v(LETRA.dica) + "px;letter-spacing:-.01em;color:" + mistura(tinta, fundo, 0.45) + ";", campo);
    dica.textContent = DICA;
    var linha = div("position:absolute;left:" + tx + "px;top:0;height:" + fh + "px;line-height:" + fh + "px;white-space:pre;font-weight:" + pPal +
      ";font-size:" + v(LETRA.palavra) + "px;letter-spacing:.01em;", campo);
    var letras = Array.from(pal).map(function (c) { var sp = document.createElement("span"); sp.textContent = c; sp.style.display = "none"; linha.appendChild(sp); return sp; });
    var cursor = document.createElement("span");
    cursor.style.cssText = "display:inline-block;width:" + Math.max(2.5, v(3.5)) + "px;height:" + v(40) + "px;margin-left:" + v(3) + "px;vertical-align:" + (-v(7)) +
      "px;border-radius:1px;background:" + dest + ";opacity:0;";
    linha.appendChild(cursor);

    // o botão de enviar (apagado até a 1ª letra, aí acende na cor de destaque) e o coração no lugar dele depois do envio
    var bd = v(BOTAO.d), by = Math.round((fh - bd) / 2);
    var envCx = div("position:absolute;right:" + v(BOTAO.dir) + "px;top:" + by + "px;width:" + bd + "px;height:" + bd + "px;opacity:0;transform-origin:50% 50%;", campo);
    var env = div("position:absolute;inset:0;overflow:hidden;border-radius:50%;transform-origin:50% 50%;background:" + mistura(tinta, fundo, 0.14) + ";", envCx);
    var aceso = div("position:absolute;inset:0;opacity:0;background:" + dest + ";", env);
    var seta = div("position:absolute;inset:0;", env, svg(bd, 60, '<path d="M30 43 V18 M19.5 28.5 L30 18 L40.5 28.5" fill="none" stroke="' + icone +
      '" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round"/>'));
    var cd = v(CORACAO.d), cy = Math.round((fh - cd) / 2);
    var COR = "M24 41 C11 32 5 25 5 17.5 C5 11.5 9.5 7 15 7 C19 7 22 9.5 24 13 C26 9.5 29 7 33 7 C38.5 7 43 11.5 43 17.5 C43 25 37 32 24 41 Z";
    var corCx = div("position:absolute;right:" + v(CORACAO.dir) + "px;top:" + cy + "px;width:" + cd + "px;height:" + cd + "px;opacity:0;transform-origin:50% 50%;", campo);
    var anel = div("position:absolute;inset:0;opacity:0;transform-origin:50% 50%;", corCx, svg(cd, 48, '<circle cx="24" cy="24" r="21" fill="none" stroke="' + dest + '" stroke-width="2.5"/>'));
    var cor = div("position:absolute;inset:0;transform-origin:50% 50%;", corCx, svg(cd, 48, '<path d="' + COR + '" fill="none" stroke="' + tinta +
      '" stroke-width="3.4" stroke-linejoin="round"/>'));
    var cheio = div("position:absolute;inset:0;opacity:0;", cor, svg(cd, 48, '<path d="' + COR + '" fill="' + dest + '" stroke="' + dest + '" stroke-width="3.4" stroke-linejoin="round"/>'));

    // o recado cabe na caixa: medido quando aparece (a fonte já carregou); nunca pelo que o navegador mede
    var cv = document.createElement("canvas"), cx = cv.getContext("2d");
    tl.set(ajuste, {scale: function () {
      cx.font = pRec + " " + v(RECADO.letra) + "px " + fam;
      var m = Math.max.apply(null, linhasTxt.map(function (l) { return cx.measureText(l).width || l.length * LETRA_LARG * v(RECADO.letra); })) + 2 * v(RECADO.lado) + (palRec ? 2 * v(AFASTA) : 0);
      return Math.min(1, bw / m);
    }}, inicio);

    // a chegada: o recado pula no corte, o campo sobe embaixo dele e o que tem dentro assenta
    tl.fromTo(pilha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
    tl.fromTo(rec, {scale: 0.9}, {scale: 1, duration: 0.2 * k, ease: "back.out(1.7)", immediateRender: false}, inicio);
    var tc = inicio + CAMPO_SOBE * k;
    tl.fromTo(campoCx, {opacity: 0, y: v(24), scale: 0.97}, {opacity: 1, y: 0, scale: 1, duration: 0.26 * k, ease: "power3.out", immediateRender: false}, tc);
    tl.fromTo([foto, envCx], {opacity: 0}, {opacity: 1, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, tc + 0.08 * k);
    tl.fromTo(dica, {opacity: 0, x: v(12)}, {opacity: 1, x: 0, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, tc + 0.08 * k);

    // o cursor: pisca esperando, firme enquanto digita, pisca até o envio, some no envio
    var t0 = inicio + T.tipo0, tf = inicio + T.fimTipo, tp = inicio + T.posta;
    var bv = 1, bt = tc + 0.12 * k;
    for (; bt < t0 - 0.06; bt += PISCA, bv = 1 - bv) tl.fromTo(cursor, {opacity: 1 - bv}, {opacity: bv, duration: QD, ease: "none", immediateRender: false}, bt);
    tl.fromTo(cursor, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, t0);
    for (bt = tf + PISCA * 0.5, bv = 0; bt < tp - 0.06; bt += PISCA, bv = 1 - bv) tl.fromTo(cursor, {opacity: 1 - bv}, {opacity: bv, duration: QD, ease: "none", immediateRender: false}, bt);
    tl.fromTo(cursor, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, tp + 0.067 * k);

    // a palavra: some a dica, cada letra no seu tempo (o cursor anda junto), o botão acende, a marca abre no recado
    tl.set(dica, {opacity: 0}, t0);
    letras.forEach(function (sp, i) { tl.set(sp, {display: "inline"}, inicio + T.letras[i]); });
    tl.fromTo(aceso, {opacity: 0}, {opacity: 1, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, t0);
    if (marca) {
      tl.fromTo(marca, {clipPath: "inset(0% 100% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 0%)", duration: Math.max(QD, tf - t0 + T.passo), ease: "none",
        immediateRender: false}, t0);
      tl.fromTo(palRec, {scale: 1}, {scale: 1.08, duration: 0.08 * k, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, tf + T.passo);
    }

    // o envio: o botão afunda, a seta sai pra cima, o botão some e o coração aparece; o campo vira comentário postado
    tl.fromTo(env, {scale: 1}, {scale: 0.84, duration: 0.067 * k, ease: "power2.in", immediateRender: false}, tp);
    tl.fromTo(env, {scale: 0.84}, {scale: 1, duration: 0.2 * k, ease: "back.out(1.8)", immediateRender: false}, tp + 0.067 * k);
    tl.fromTo(seta, {y: 0}, {y: -v(46), duration: 0.18 * k, ease: "power3.in", immediateRender: false}, tp + 0.067 * k);
    tl.fromTo(envCx, {opacity: 1, scale: 1}, {opacity: 0, scale: 0.6, duration: 0.14 * k, ease: "power2.in", immediateRender: false}, tp + 0.17 * k);
    tl.fromTo(corCx, {opacity: 0, scale: 0.5}, {opacity: 1, scale: 1, duration: 0.24 * k, ease: "back.out(1.7)", immediateRender: false}, tp + 0.24 * k);
    var tq = tp + 0.134 * k;
    tl.fromTo(linha, {y: 0}, {y: v(DESCE_TEXTO), duration: 0.26 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(nome, {opacity: 0, y: -v(8)}, {opacity: 1, y: 0, duration: 0.24 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(campo, {clipPath: R0}, {clipPath: R1, duration: 0.26 * k, ease: "power3.out", immediateRender: false}, tq);
    tl.fromTo(campoCx, {y: 0}, {y: -v(6), duration: 0.1 * k, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, tq);

    // a curtida: o coração enche na cor de destaque, dá um pulo e solta um anel
    var tk = inicio + T.curte;
    tl.fromTo(cheio, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tk);
    tl.fromTo(cor, {scale: 1.4}, {scale: 1, duration: 0.3 * k, ease: "back.out(2)", immediateRender: false}, tk);
    tl.fromTo(anel, {opacity: 0.9, scale: 0.7}, {opacity: 0, scale: 1.8, duration: 0.36 * k, ease: "power2.out", immediateRender: false}, tk);

    // o fecho: o comentário sobe e entra no recado, que dá um pulinho com a pancada e some antes do corte
    var tF = inicio + T.fecha, dy = fy + fh / 2 - recH / 2;
    tl.fromTo(campoCx, {y: 0, scale: 1, opacity: 1}, {y: -dy, scale: 0.4, opacity: 0, duration: 0.24 * k, ease: "power3.in", immediateRender: false}, tF);
    tl.fromTo(rec, {scale: 1}, {scale: 1.045, duration: 0.08 * k, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, tF + 0.2 * k);
    tl.fromTo(rec, {opacity: 1, scale: 1}, {opacity: 0, scale: 0.86, duration: 0.14 * k, ease: "power2.in", immediateRender: false}, inicio + T.sai);
  };
})();
