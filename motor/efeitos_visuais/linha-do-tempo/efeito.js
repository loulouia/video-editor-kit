/* Linha do tempo (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). A tela
   de edição do próprio quadro aparece atrás da cabeça dela: uma linha fina abre no painel (o nome, o tempo, as
   ferramentas, a régua dos segundos e três faixas: a legenda, o vídeo e a voz). A agulha anda no tempo real da fala: cada
   palavra cai na faixa da legenda na hora em que ela fala, escrita no bloco; a voz dela de verdade acende atrás da agulha;
   as miniaturas do vídeo são a silhueta dela em cada instante do quadro; o tempo conta quadro a quadro. Perto do corte as
   faixas fecham das pontas pro meio, o painel vira uma linha clara e some, um quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o próprio vídeo dela ("original", embaixo de tudo),
   ela recortada ("voce", por cima do painel: o painel passa atrás dela e nunca cobre o rosto) e os dados do quadro:
   p._palavras (a fala com os tempos), p._onda (a voz em barras), p._contorno (o contorno de cima dela, pras miniaturas)
   e p._legenda (a cor de destaque e a letra do vídeo). Sons: o painel abrindo, um tique a cada segundo que a agulha passa
   e o painel fechando (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o
   vídeo batem).
   params: texto (o nome no painel), fonte (o motor manda _familia e _peso), fundo (o painel, branco de fábrica; as letras,
   réguas, faixas e miniaturas saem escuras no painel claro e claras no escuro, sozinhas pela luz da cor), cor (os blocos da legenda e a voz; vazia = o destaque do vídeo), agulha (a agulha e o tempo), sons.
   Só tweens na `tl` (tl.set só quando o número do tempo muda, um por coluna e por quadro).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var PAINEL = {x: 60, w: 960, raio: 18};  // px: onde o painel fica na largura da tela, a largura e o canto
  var TOPO = 0.12;              // fração da tela: o painel começa na área segura do Instagram em cima
  var CAB = 58, REGUA = 36;     // px: a altura do cabeçalho (nome, tempo, ferramentas) e da régua dos segundos
  var FAIXA = {alt: 60, vao: 8, raio: 8};   // px: cada faixa (a legenda, o vídeo, a voz)
  var X0 = 96, FOLGA = 18;      // px dentro do painel: onde o tempo começa (depois das etiquetas) e a folga da direita
  var MINI = 30;                // px: a largura de cada miniatura do vídeo (a silhueta dela naquele instante)
  var BARRA = {larg: 3, passo: 5};   // px: as barras da voz
  var LETRA = 16;               // px: a letra das palavras nos blocos da legenda (palavra longa é cortada no fim do bloco)
  var BLOCO_MIN = 10;           // px: o menor bloco de palavra
  var TEMPO_LETRA = 26;         // px: a letra do tempo no cabeçalho
  var ABRE = 0.26;              // s: a linha que abre no painel
  var AGULHA = 0.12;            // s: quando a agulha aparece (antes disso o painel ainda está abrindo)
  var FECHA = 0.34;             // s antes do fim: as faixas fecham, o painel vira linha e some
  var CURTO = 2.0;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var PERTO = 0.25;             // diferença de luz abaixo disso: a cor sumiria no painel e vai na cor da letra
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.3, Math.min(1, duracao / CURTO)), fim = duracao - QD;
    var f0 = Math.max(ABRE * k + 0.1 * k, fim - FECHA * k);
    return {k: k, abre: ABRE * k, agulha: AGULHA * k, f0: f0, f: (fim - f0) / FECHA, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["linha-do-tempo"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + 0.02, "abre.wav"]];
    for (var n = 1; n < T.f0 - 0.08; n++) s.push([inicio + n, "tique.wav"]);   // a agulha passa cada segundo da régua
    s.push([inicio + T.f0 + 0.02, "fecha.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function clara(c) { return luz(c) > 0.35; }   // a cor é clara? (pra letra sair escura nela)

  window.EFEITOS["linha-do-tempo"] = function (el, p, inicio, duracao, tl) {
    var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
    if (sala) sala.style.opacity = 0;
    if (!orig) return;
    var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";
    orig.style.cssText = CHEIA;
    el.insertBefore(orig, el.firstChild);                      // o vídeo dela embaixo de tudo: sem emenda nenhuma
    var T = tempos(duracao), kk = T.k, at = function (t) { return inicio + t; };

    // as cores: o painel (a letra clara ou escura pela cor dele), os blocos e a voz, a agulha
    var L = p._legenda || {};
    var fundo = hex(p.fundo, "#FFFFFF"), cor = hex(p.cor, hex(L.destaque, "#FFFFFF")), ag = hex(p.agulha, "#141414");
    var claroP = clara(fundo), tinta = claroP ? "#1A1A1A" : "#F5F3EF";
    // o destaque igual ao painel (os dois brancos): os blocos, a voz e a agulha vão na cor da letra, sempre visíveis
    if (Math.abs(luz(cor) - luz(fundo)) < PERTO) cor = tinta;
    if (Math.abs(luz(ag) - luz(fundo)) < PERTO) ag = tinta;
    var sobreCor = clara(cor) ? "#1A1A1A" : "#F5F3EF";
    // as miniaturas: no painel claro, quadrinhos claros (um toque da cor) com a silhueta escura; no escuro, o contrário
    var miniFundo = claroP ? mix(cor, 14, "#FFFFFF") : mix(tinta, 84, cor), miniSil = claroP ? mix(cor, 62, "#1A1A1A") : fundo;
    var miniBase = claroP ? mix(cor, 30, "#FFFFFF") : mix(tinta, 76, cor);
    var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 600;
    function mix(a, pct, b) { return "color-mix(in srgb, " + a + " " + pct + "%, " + (b || "transparent") + ")"; }

    // as medidas (iguais em todo vídeo)
    var PH = CAB + REGUA + 3 * (FAIXA.alt + FAIXA.vao) + 4, CW = PAINEL.w - X0 - FOLGA, topo = Math.round(TOPO * H);
    function xt(t) { return X0 + Math.max(0, Math.min(1, t / duracao)) * CW; }
    function yf(i) { return CAB + REGUA + i * (FAIXA.alt + FAIXA.vao) + 2; }

    function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
    function svg(pai, w, h, css) { var s = doc.createElementNS(NS, "svg"); s.setAttribute("width", w); s.setAttribute("height", h); s.setAttribute("viewBox", "0 0 " + w + " " + h); s.style.cssText = css || ""; pai.appendChild(s); return s; }
    function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; }

    // o painel (abre de uma linha fina; o "claro" é a linha clara do fecho)
    var caixa = div(el, "position:absolute;left:" + PAINEL.x + "px;top:" + topo + "px;width:" + PAINEL.w + "px;height:" + PH + "px;opacity:0;" +
                        "transform-origin:50% 50%;filter:drop-shadow(0 20px 40px rgba(0,0,0,.34)) drop-shadow(0 3px 8px rgba(0,0,0,.2))");
    var painel = div(caixa, "position:absolute;left:0;top:0;width:100%;height:100%;border-radius:" + PAINEL.raio + "px;overflow:hidden;background:" + fundo +
                            ";box-shadow:inset 0 0 0 1.5px " + mix(tinta, 10));
    var claro = div(caixa, "position:absolute;left:0;top:0;width:100%;height:100%;border-radius:" + PAINEL.raio + "px;background:" + tinta + ";opacity:0");

    // o cabeçalho: o nome, o tempo (em colunas de algarismos que rolam), as ferramentas e o zoom
    var cab = div(painel, "position:absolute;left:0;top:0;width:100%;height:" + CAB + "px;border-bottom:1.5px solid " + mix(tinta, 12));
    var nome = div(cab, "position:absolute;left:24px;top:0;max-width:300px;overflow:hidden;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso +
                        ";font-size:23px;line-height:" + CAB + "px;letter-spacing:-.01em;color:" + tinta);
    nome.textContent = String(p.texto || "").trim() || "Linha do tempo";
    var LH = TEMPO_LETRA + 4, DW = Math.round(TEMPO_LETRA * 0.6), DP = Math.round(TEMPO_LETRA * 0.3);   // px: um algarismo e os dois-pontos
    var tc = div(cab, "position:absolute;left:" + Math.round(PAINEL.w / 2 - (8 * DW + 3 * DP) / 2) + "px;top:" + (CAB - LH) / 2 + "px;height:" + LH + "px;display:flex;font-family:" + fam +
                      ";font-weight:600;font-size:" + TEMPO_LETRA + "px;line-height:" + LH + "px;font-variant-numeric:tabular-nums;color:" + ag);
    function fixo(s) { var d = div(tc, "flex:none;width:" + (s === ":" ? DP : DW) + "px;text-align:center"); d.textContent = s; }
    function coluna(max) {      // uma coluna de algarismos 0..max empilhados; o tempo rola com translateY
      var c = div(tc, "flex:none;position:relative;width:" + DW + "px;height:" + LH + "px;overflow:hidden");
      var r = div(c, "position:absolute;left:0;top:0;width:100%;text-align:center");
      for (var n = 0; n <= max; n++) { var d = div(r, "height:" + LH + "px"); d.textContent = n; }
      return r;
    }
    "00:00:".split("").forEach(fixo);
    var cS = [coluna(5), coluna(9)];
    fixo(":");
    var cF = [coluna(2), coluna(9)];
    var fer = svg(cab, 112, 26, "position:absolute;left:" + (PAINEL.w - 300) + "px;top:" + (CAB - 26) / 2 + "px;opacity:.8");
    no(fer, "path", {d: "M3 2 L3 21 L8 16 L12 24 L15 22.5 L11 15 L18 15 Z", fill: tinta});                       // a setinha
    var g = no(fer, "g", {fill: "none", stroke: tinta, "stroke-width": 2.2, "stroke-linecap": "round"});         // a tesoura
    no(g, "circle", {cx: 46, cy: 19, r: 4}); no(g, "circle", {cx: 58, cy: 19, r: 4});
    no(g, "path", {d: "M48.5 16 L57 3 M55.5 16 L47 3"});
    var g2 = no(fer, "g", {fill: "none", stroke: tinta, "stroke-width": 2.2});                                     // o elo
    no(g2, "rect", {x: 80, y: 8, width: 15, height: 10, rx: 5}); no(g2, "rect", {x: 92, y: 8, width: 15, height: 10, rx: 5});
    var zl = div(cab, "position:absolute;left:" + (PAINEL.w - 160) + "px;top:" + (CAB / 2 - 1) + "px;width:136px;height:2px;border-radius:1px;background:" + mix(tinta, 25));
    var zk = div(zl, "position:absolute;left:12px;top:-6px;width:14px;height:14px;border-radius:7px;background:" + tinta);

    // a régua: um risquinho a cada 0,25 s, um maior com o segundo escrito a cada 1 s
    var regua = div(painel, "position:absolute;left:0;top:" + CAB + "px;width:100%;height:" + REGUA + "px");
    for (var q = 0; q * 0.25 <= duracao + 1e-6; q++) {
      var inteiro = q % 4 === 0, xq = xt(q * 0.25);
      div(regua, "position:absolute;left:" + (xq - 0.75).toFixed(1) + "px;bottom:0;width:1.5px;height:" + (inteiro ? 13 : 6) + "px;background:" + mix(tinta, inteiro ? 50 : 30));
      if (inteiro) {
        var lab = div(regua, "position:absolute;left:" + (xq + 4).toFixed(1) + "px;top:5px;font-family:" + fam + ";font-weight:500;font-size:13px;line-height:1;" +
                             "font-variant-numeric:tabular-nums;white-space:nowrap;color:" + mix(tinta, 50));
        lab.textContent = "0:" + (q / 4 < 10 ? "0" : "") + q / 4;
      }
    }

    // as faixas: a etiqueta (T1, V1, A1) e o fundo de cada uma
    var faixas = [], fundos = [], etiq = [];
    ["T1", "V1", "A1"].forEach(function (nomeF, i) {
      var f = div(painel, "position:absolute;left:0;top:" + yf(i) + "px;width:100%;height:" + FAIXA.alt + "px;transform-origin:50% 50%");
      var e = div(f, "position:absolute;left:10px;top:0;width:" + (X0 - 20) + "px;height:100%;border-radius:" + FAIXA.raio + "px;background:" + mix(tinta, 7, fundo));
      var s = div(e, "position:absolute;left:11px;top:0;font-family:" + fam + ";font-weight:600;font-size:16px;line-height:" + FAIXA.alt + "px;color:" + mix(tinta, 82));
      s.textContent = nomeF;
      div(e, "position:absolute;right:10px;top:" + (FAIXA.alt / 2 - 4) + "px;width:8px;height:8px;border-radius:4px;background:" + mix(cor, 75));
      var c = div(f, "position:absolute;left:" + X0 + "px;top:0;width:" + CW + "px;height:100%;border-radius:" + FAIXA.raio + "px;overflow:hidden;background:" + mix(tinta, 4, fundo));
      faixas.push(f); fundos.push(c); etiq.push(e);
    });

    // T1: um bloco por palavra, no tempo em que ela fala, com a palavra escrita (cortada no fim do bloco)
    var falas = (p._palavras || []).filter(function (w) { return w && String(w[0]).trim() && w[1] < T.f0 - 0.05; });
    var blocos = falas.map(function (w, i) {
      var x0 = xt(w[1]) - X0, x1 = xt(Math.max(w[2], w[1] + 0.01)) - X0;
      if (i + 1 < falas.length) x1 = Math.min(x1, xt(falas[i + 1][1]) - X0 - 3);
      var bw = Math.max(BLOCO_MIN, x1 - x0);
      var b = div(fundos[0], "position:absolute;left:" + x0.toFixed(1) + "px;top:9px;width:" + bw.toFixed(1) + "px;height:" + (FAIXA.alt - 18) + "px;border-radius:5px;" +
                             "overflow:hidden;background:" + cor + ";transform-origin:50% 50%;opacity:0");
      if (bw >= 22) {
        var s = div(b, "position:absolute;left:6px;top:0;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + LETRA + "px;line-height:" +
                       (FAIXA.alt - 18) + "px;color:" + sobreCor);
        s.textContent = String(w[0]).trim().replace(/[.,!?;:…]+$/, "");
      }
      return b;
    });

    // V1: o vídeo do quadro, com miniaturas que são a silhueta dela em cada instante (o contorno medido no recorte)
    var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; });
    var clip = div(fundos[1], "position:absolute;left:0;top:4px;width:" + CW + "px;height:" + (FAIXA.alt - 8) + "px;border-radius:6px;overflow:hidden;" +
                              "background:" + miniBase + ";transform-origin:0% 50%");
    var mh = FAIXA.alt - 8, nm = Math.ceil(CW / MINI), mini = svg(clip, nm * MINI, mh, "position:absolute;left:0;top:0");
    for (var m = 0; m < nm; m++) {
      var tm = (m + 0.5) * MINI / CW * duracao, c0 = null;
      CH.forEach(function (c) { if (!c0 || Math.abs(c[0] - tm) < Math.abs(c0[0] - tm)) c0 = c; });
      var xm = m * MINI;
      no(mini, "rect", {x: xm + 0.5, y: 0, width: MINI - 1, height: mh, fill: miniFundo});
      if (c0) {
        var v = c0[1], nb = v.length, d = "M" + xm + " " + mh;
        for (var j = 0; j < nb; j++) d += " L" + (xm + (j + 0.5) / nb * MINI).toFixed(1) + " " + (Math.min(1, v[j]) * mh).toFixed(1);
        no(mini, "path", {d: d + " L" + (xm + MINI) + " " + mh + " Z", fill: miniSil, opacity: 0.86});
      }
    }
    div(clip, "position:absolute;left:0;top:0;width:100%;height:100%;border-radius:6px;box-shadow:inset 0 0 0 1.5px " + cor);
    // o corte no fim do quadro: a marca na ponta do vídeo (na cor da letra do painel)
    var corte = svg(fundos[1], 16, 40, "position:absolute;left:" + (CW - 22) + "px;top:" + (FAIXA.alt - 40) / 2 + "px;transform-origin:50% 50%;opacity:0");
    no(corte, "rect", {x: 0, y: 0, width: 16, height: 40, rx: 3, fill: tinta});
    no(corte, "path", {d: "M12 6 L4 34", stroke: fundo, "stroke-width": 2.4, "stroke-linecap": "round"});

    // A1: a voz dela de verdade em barras; apagada à frente da agulha, acesa atrás dela
    var O = p._onda || {de: 0, ate: duracao, barras: []}, B = O.barras || [], NBr = Math.floor(CW / BARRA.passo), ah = FAIXA.alt - 8;
    function onda(acesa) {
      var s = svg(fundos[2], CW, ah, "position:absolute;left:0;top:4px");
      no(s, "rect", {x: 0, y: 0, width: CW, height: ah, rx: 6, fill: mix(cor, acesa ? 18 : 8), stroke: mix(cor, acesa ? 55 : 22), "stroke-width": 1.5});
      for (var i = 0; i < NBr; i++) {
        var t = (i + 0.5) / NBr * duracao, v = 0.3;
        if (B.length) v = B[Math.max(0, Math.min(B.length - 1, Math.floor((t - O.de) / (O.ate - O.de) * B.length)))];
        var hb = Math.max(2, Math.pow(v, 0.8) * (ah - 10));
        no(s, "rect", {x: (i * BARRA.passo + 1).toFixed(1), y: ((ah - hb) / 2).toFixed(1), width: BARRA.larg, height: hb.toFixed(1), rx: 1, fill: acesa ? cor : mix(cor, 38)});
      }
      return s;
    }
    var ondaApagada = onda(false), ondaAcesa = onda(true);

    // a agulha: a linha e a cabecinha, da régua até a última faixa
    var agulha = div(painel, "position:absolute;left:" + X0 + "px;top:" + CAB + "px;width:0;height:" + (PH - CAB - 2) + "px;opacity:0");
    // a linha com um filete da cor do painel dos dois lados: aparece mesmo passando por cima de um bloco da mesma cor
    div(agulha, "position:absolute;left:-1px;top:0;width:2px;height:100%;background:" + ag + ";box-shadow:0 0 0 1.5px " + fundo);
    div(agulha, "position:absolute;left:-10.5px;top:-1.5px;width:21px;height:25px;background:" + fundo + ";clip-path:polygon(0 0,100% 0,100% 62%,50% 100%,0 62%)");
    div(agulha, "position:absolute;left:-9px;top:0;width:18px;height:22px;background:" + ag + ";clip-path:polygon(0 0,100% 0,100% 62%,50% 100%,0 62%)");

    // ela por cima do painel: o painel passa atrás dela
    if (voce) { voce.style.cssText = CHEIA; el.appendChild(voce); }

    // o movimento. Abre: uma linha fina que vira o painel
    tl.fromTo(caixa, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(0));
    tl.fromTo(caixa, {scaleY: 0.008, scaleX: 0.9}, {scaleY: 1, scaleX: 1, duration: T.abre, ease: "expo.out", immediateRender: false}, at(0));
    tl.fromTo([nome, tc, fer, zl], {opacity: 0}, {opacity: 1, duration: 0.14 * kk, stagger: 0.02 * kk, ease: "power2.out", immediateRender: false}, at(0.03 * kk));
    tl.fromTo(regua, {clipPath: "inset(0% 100% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 0%)", duration: 0.3 * kk, ease: "power3.out", immediateRender: false}, at(0.03 * kk));
    tl.fromTo(etiq, {opacity: 0}, {opacity: 1, duration: 0.12 * kk, stagger: 0.02 * kk, ease: "power2.out", immediateRender: false}, at(0.04 * kk));
    tl.fromTo(fundos, {opacity: 0}, {opacity: 1, duration: 0.12 * kk, stagger: 0.02 * kk, ease: "power2.out", immediateRender: false}, at(0.04 * kk));
    // o vídeo entra de uma vez, a voz apagada corre junto, o corte pula na ponta, o zoom se abre
    tl.fromTo(clip, {scaleX: 0}, {scaleX: 1, duration: 0.22 * kk, ease: "power3.out", immediateRender: false}, at(0.08 * kk));
    tl.fromTo(ondaApagada, {clipPath: "inset(0% 100% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 0%)", duration: 0.26 * kk, ease: "power2.out", immediateRender: false}, at(0.12 * kk));
    tl.fromTo(corte, {opacity: 0, y: -10}, {opacity: 1, y: 0, duration: 0.14 * kk, ease: "back.out(2)", immediateRender: false}, at(0.26 * kk));
    tl.fromTo(zk, {x: 0}, {x: 92, duration: 0.3 * kk, ease: "power3.inOut", immediateRender: false}, at(0.1 * kk));

    // a agulha anda no tempo real: a posição dela é o segundo do quadro; a voz acende atrás dela
    var a0 = T.agulha, a1 = T.f0;
    tl.fromTo(agulha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(a0));
    tl.fromTo(agulha, {x: xt(a0) - X0}, {x: xt(a1) - X0, duration: a1 - a0, ease: "none", immediateRender: false}, at(a0));
    var pc = function (t) { return (100 - (xt(t) - X0) / CW * 100).toFixed(3) + "%"; };
    tl.fromTo(ondaAcesa, {clipPath: "inset(0% " + pc(a0) + " 0% 0%)"}, {clipPath: "inset(0% " + pc(a1) + " 0% 0%)", duration: a1 - a0, ease: "none", immediateRender: true}, at(a0));
    // cada palavra cai na faixa da legenda quando ela fala (as ditas antes da agulha entram com ela)
    blocos.forEach(function (b, i) {
      var t = Math.max(a0 + 0.02 * i, falas[i][1]);
      tl.fromTo(b, {opacity: 0, scaleY: 0}, {opacity: 1, scaleY: 1, duration: 0.14 * kk, ease: "back.out(2.2)", immediateRender: false}, at(t));
    });
    // o tempo conta quadro a quadro (cada coluna só muda quando o algarismo muda)
    var antes = [0, 0, 0, 0], cols = [cS[0], cS[1], cF[0], cF[1]];
    for (var fq = Math.round(a0 * 30); fq <= Math.round(a1 * 30); fq++) {
      var ss = Math.floor(fq / 30), ff = fq % 30, dig = [Math.floor(ss / 10) % 6, ss % 10, Math.floor(ff / 10), ff % 10];
      for (var ci = 0; ci < 4; ci++) if (dig[ci] !== antes[ci]) { tl.set(cols[ci], {y: -dig[ci] * LH}, at(fq / 30)); antes[ci] = dig[ci]; }
    }

    // o fecho: a agulha sai, as faixas fecham das pontas pro meio, o painel vira uma linha clara e some um quadro antes do corte
    var F0 = T.f0, f = T.f;
    tl.fromTo(agulha, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(F0));
    tl.fromTo([faixas[0], faixas[2]], {scaleY: 1}, {scaleY: 0, duration: 0.13 * f, ease: "power3.in", immediateRender: false}, at(F0));
    tl.fromTo(faixas[1], {scaleY: 1}, {scaleY: 0, duration: 0.13 * f, ease: "power3.in", immediateRender: false}, at(F0 + 0.03 * f));
    tl.fromTo([cab, regua], {opacity: 1}, {opacity: 0, duration: 0.1 * f, ease: "power2.in", immediateRender: false}, at(F0 + 0.04 * f));
    tl.fromTo(caixa, {scaleY: 1}, {scaleY: 0.008, duration: 0.16 * f, ease: "power3.in", immediateRender: false}, at(F0 + 0.06 * f));
    tl.fromTo(claro, {opacity: 0}, {opacity: 1, duration: 0.03 * f, ease: "none", immediateRender: false}, at(F0 + 0.2 * f));
    tl.fromTo(caixa, {scaleX: 1}, {scaleX: 0, duration: 0.1 * f, ease: "power3.in", immediateRender: false}, at(F0 + 0.22 * f));
    tl.fromTo(caixa, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(T.fim - QD));
  };
})();
