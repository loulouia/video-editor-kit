/* Relógio do dia (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). O quadro
   vira o mostrador de um relógio com a cabeça dela no meio: um ponteiro fino na cor do vídeo sai de trás da cabeça e anda
   hora por hora, com um tique cada; tudo o que ele já passou vira uma folha impressa entre ela e a parede (anéis, tracinhos
   dos minutos, os números e a palavra de cada hora), com a sombra dela caindo na folha e um ponteiro de minutos girando
   rápido embaixo. A parte da sala que ainda aparece vai escurecendo (o dia acabando) e a última fatia mostra a palavra que
   ficou sem tempo, até o relógio fechar com um tranco. Segura cheio, o ponteiro volta girando e desenrola tudo, e o vídeo
   dela volta um quadro antes do corte. Ela fica na frente o tempo todo (nada cobre o rosto).
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), a sala sem ela ("sala"), ela recortada ("voce") e o
   próprio vídeo dela ("original", no começo e no fim: sem emenda); e p._rosto (o centro e o tamanho do rosto, quadro a
   quadro: o relógio anda com a cabeça) e p._cabeca (o topo da cabeça, medido no recorte). Sons: sai, tique (um por hora),
   fecha e volta (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo
   batem).
   params: texto (a palavra de cada hora), rotulo (a palavra que ficou sem tempo; vazio = sem), fonte (o motor manda
   _familia e _peso), papel (a folha), tinta (o desenho da folha), cor (o ponteiro das horas), sons.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var RAIOS = {hora0: 232, texto: 338, linha: 388, num: 436, tique0: 472, tique1: 497};
                                // px no tamanho 1: onde começam as linhas das horas, a palavra, o anel fino, os números e os tracinhos
  var LETRA = {num: 88, palavra: 58, rotulo: 66};  // px no tamanho 1: os números, a palavra de cada hora e a palavra que sobrou
  var ROSTO_REF = 400;          // px: o rosto (do topo da cabeça ao queixo) que dá o tamanho 1
  var CENTRO = 0.1;             // o meio do relógio: essa fração do rosto acima do meio do rosto (fica escondido na cabeça)
  var LADO = 30;                // px: a margem dos lados (os números e a palavra que sobrou não passam)
  var TOPO_ROTULO = 0.07;       // fração da tela: a palavra que sobrou nunca sobe disso (fica no meio, longe dos botões do Instagram)
  var TOPO_NUM = 0.04;          // fração da tela: o número de cima nunca passa disso (o relógio é fundo, pode entrar um pouco na faixa do Instagram)
  var SEGUE = 1;                // quanto o relógio anda com a cabeça dela (1 = junto; 0 = parado no meio do quadro)
  var BAIXO = [0.8, 300];       // a folha some embaixo: começa essa vez o rosto abaixo do queixo e some em tantos px (o colo e a poltrona ficam no vídeo)
  var NOITE = 0.42;             // o brilho da sala que ainda aparece no fim do dia (1 = não escurece)
  var SOMBRA = "drop-shadow(Apx Bpx 20px rgba(0,0,0,O1)) drop-shadow(12px 8px 7px rgba(0,0,0,O2))";
  var SOMBRA_XY = [52, 30], SOMBRA_O = [0.34, 0.22];   // a sombra dela na folha: o deslocamento (px) e a força das duas sombras
  var LETRA_MEDIA = 0.56;       // em: a largura média de uma letra (pra palavra caber na fatia da hora dela)
  var ANG_ROTULO = 345;         // graus: onde a palavra que sobrou fica, na última fatia (de 330 a 360)
  var MAO = 0.1;                // s: o ponteiro sai de trás da cabeça
  var PRIMEIRA = 0.12;          // s depois disso: a 1ª hora
  var TICK = 0.13;              // s: cada hora assenta (com um pulinho)
  var ROTULO = 0.22;            // s: a última fatia segura a palavra que sobrou antes de fechar
  var SEGURA = 0.3;             // s: o relógio cheio parado
  var VOLTA = 0.28;             // s: o ponteiro volta girando e a folha desenrola
  var VOLTAS = 4;               // voltas do ponteiro dos minutos no dia (2 de volta no fim)
  var REF = 2.6;                // s: quadro mais curto que isso encolhe todos os tempos junto
  var RAIO = 3200, PAD = 260;   // px: o alcance das fatias (fora da tela) e a folga da folha além da tela
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.min(1, duracao / REF), fim = duracao - QD;
    var u1 = fim - QD, u0 = u1 - VOLTA * k, fecha = u0 - SEGURA * k, h11 = fecha - ROTULO * k;
    var mao = MAO * k, h1 = mao + PRIMEIRA * k, horas = [];
    for (var i = 0; i < 11; i++) horas.push(h1 + (h11 - h1) * i / 10);
    return {k: k, fim: fim, u0: u0, u1: u1, fecha: fecha, mao: mao, horas: horas, td: Math.min(TICK * k, 0.85 * (h11 - h1) / 10)};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["relogio-dia"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.mao, "sai.wav"]];
    T.horas.forEach(function (t) { s.push([inicio + t, "tique.wav"]); });
    return s.concat([[inicio + T.fecha, "fecha.wav"], [inicio + T.u0, "volta.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function meio(a) { a = a.slice().sort(function (x, y) { return x - y; }); return a[Math.floor(a.length / 2)]; }

window.EFEITOS["relogio-dia"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, sala = el.querySelector(".sala"), voce = el.querySelector(".voce"), orig = el.querySelector(".original");
  if (!sala || !voce) return;
  var T = tempos(duracao), at = function (t) { return inicio + t; }, kk = T.k;
  var papel = hex(p.papel, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), cor = hex(p.cor, "#FFFFFF");
  var fam = p._familia ? "'" + p._familia + "', sans-serif" : "sans-serif", peso = p._peso || 700;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";

  // onde fica: o meio do relógio no meio da cabeça dela (a mediana do quadro; depois anda com ela)
  // (só o rosto de dentro do quadro: o relógio nunca anda depois do corte)
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0 && x[0] <= at(T.fim); });
  var cx = rs.length ? meio(rs.map(function (x) { return x[1]; })) * W : W / 2;
  var cy = rs.length ? meio(rs.map(function (x) { return x[2]; })) * H : 0.34 * H;
  var ry = rs.length ? meio(rs.map(function (x) { return x[4]; })) * H : 0.1 * H;
  var cab = p._cabeca > 0 ? p._cabeca * H : cy - ry;
  var hx = cx, hy = cy - CENTRO * 2 * ry, subida = Math.max(0, hy - cab), queixo = cy + ry;
  // o tamanho: pelo rosto, sem passar dos lados nem da área segura de cima; a palavra das horas nunca atrás da cabeça
  var kMax = Math.min((Math.min(hx, W - hx) - LADO) / RAIOS.tique1, (hy - TOPO_NUM * H) / (RAIOS.num + 0.5 * LETRA.num));
  var kMin = (subida + 20) / RAIOS.texto;
  var k = Math.max(0.45, Math.min(2 * ry / ROSTO_REF, kMax));
  k = Math.max(k, Math.min(kMin, 1.3));
  var R = {}; for (var n in RAIOS) R[n] = RAIOS[n] * k;

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var q in a) e.setAttribute(q, a[q]); pai.appendChild(e); return e; }
  function pt(g, r) { var a = g * Math.PI / 180; return [hx + r * Math.sin(a), hy - r * Math.cos(a)]; }
  function poly(phi) {     // a folha: do meio-dia até phi graus (as pontas ficam fora da tela)
    var s = [(PAD + hx).toFixed(1) + "px " + (PAD + hy).toFixed(1) + "px"];
    for (var h = 0; h <= 12; h++) { var q = pt(Math.min(30 * h, phi), RAIO); s.push((PAD + q[0]).toFixed(1) + "px " + (PAD + q[1]).toFixed(1) + "px"); }
    return "polygon(" + s.join(", ") + ")";
  }

  // a pilha: a sala (escurece), o relógio (anda com a cabeça), ela por cima; o vídeo dela no começo e no fim
  var cena = div(el, CHEIA + "transform-origin:50% 50%");
  sala.style.cssText = CHEIA + "object-fit:cover;";
  cena.appendChild(sala);
  var rel = div(cena, CHEIA);
  voce.style.cssText = CHEIA + "object-fit:cover;";
  cena.appendChild(voce);
  if (orig) { orig.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(orig); }
  var r0 = rs.length ? rs[0] : null;
  if (r0) rel.style.transform = "translate(" + ((r0[1] * W - cx) * SEGUE).toFixed(1) + "px," + ((r0[2] * H - cy) * SEGUE).toFixed(1) + "px)";

  // na sala, embaixo da folha: a palavra que sobrou (lendo pra fora, a partir de cima da cabeça) e a sombrinha da beirada do meio-dia
  var LONGE = 2600, rot = null, txt = String(p.rotulo || "").trim();
  if (txt) {
    var a = ANG_ROTULO * Math.PI / 180, dx = Math.sin(a), dy = -Math.cos(a), rIni = subida + 0.06 * ROSTO_REF * k;
    var alc = Math.min(dy < 0 ? (hy - TOPO_ROTULO * H) / -dy : 1e9, dx < 0 ? (hx - LADO) / -dx : dx > 0 ? (W - LADO - hx) / dx : 1e9);
    var fs = Math.min(LETRA.rotulo * k, (alc - rIni - 16) / (Array.from(txt).length * LETRA_MEDIA));
    if (fs >= 20) {
      var rw = div(rel, "position:absolute;left:" + hx.toFixed(1) + "px;top:" + hy.toFixed(1) + "px;width:0;height:0;transform-origin:0 0;transform:rotate(" + (ANG_ROTULO - 90) + "deg)");
      rot = div(rw, "position:absolute;left:" + rIni.toFixed(1) + "px;top:" + (-0.62 * fs).toFixed(1) + "px;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso +
                    ";font-size:" + fs.toFixed(1) + "px;line-height:" + (1.24 * fs).toFixed(1) + "px;letter-spacing:0.01em;color:" + papel +
                    ";filter:drop-shadow(0 2px 5px rgba(0,0,0,.55));opacity:0");
      rot.textContent = txt;
    }
  }
  var beira12 = div(rel, "position:absolute;left:" + (hx - 18).toFixed(1) + "px;top:" + (hy - LONGE).toFixed(1) + "px;width:18px;height:" + LONGE +
                         "px;background:linear-gradient(to left, rgba(0,0,0,.4), rgba(0,0,0,0));opacity:0");

  // a folha: papel, anéis, tracinhos, linhas das horas, números e a palavra de cada hora (fica pronta; as fatias abrem ela)
  var FW = W + 2 * PAD, FH = H + 2 * PAD;
  var folha = div(rel, "position:absolute;left:" + (-PAD) + "px;top:" + (-PAD) + "px;width:" + FW + "px;height:" + FH + "px;clip-path:" + poly(0));
  var sv = no(folha, "svg", {width: FW, height: FH, viewBox: "0 0 " + FW + " " + FH});
  sv.style.cssText = "position:absolute;left:0;top:0";
  var id = "rd" + Math.round(inicio * 1000), defs = no(sv, "defs", {});
  var f0 = Math.max(queixo + BAIXO[0] * 2 * ry, hy + R.tique1 + 40);
  var gr = no(defs, "linearGradient", {id: id + "g", x1: 0, y1: f0, x2: 0, y2: f0 + BAIXO[1], gradientUnits: "userSpaceOnUse"});
  no(gr, "stop", {offset: 0, "stop-color": papel, "stop-opacity": 1});
  no(gr, "stop", {offset: 1, "stop-color": papel, "stop-opacity": 0});
  var g = no(sv, "g", {transform: "translate(" + PAD + " " + PAD + ")"});
  no(g, "rect", {x: -PAD, y: -PAD, width: FW, height: FH, fill: "url(#" + id + "g)"});
  no(g, "circle", {cx: hx, cy: hy, r: R.tique1, fill: "none", stroke: tinta, "stroke-width": (2 * k).toFixed(2)});
  no(g, "circle", {cx: hx, cy: hy, r: R.linha, fill: "none", stroke: tinta, "stroke-width": (1.4 * k).toFixed(2)});
  for (var m = 0; m < 60; m++) {
    var cheio = m % 5 === 0, q0 = pt(m * 6, R.tique1 - (cheio ? R.tique1 - R.tique0 : 12 * k)), q1 = pt(m * 6, R.tique1);
    no(g, "line", {x1: q0[0].toFixed(1), y1: q0[1].toFixed(1), x2: q1[0].toFixed(1), y2: q1[1].toFixed(1), stroke: tinta,
                   "stroke-width": ((cheio ? 3 : 1.4) * k).toFixed(2)});
  }
  for (var h = 0; h < 12; h++) {
    var l0 = pt(h * 30, R.hora0), l1 = pt(h * 30, R.linha), nm = pt(h * 30, R.num);
    no(g, "line", {x1: l0[0].toFixed(1), y1: l0[1].toFixed(1), x2: l1[0].toFixed(1), y2: l1[1].toFixed(1), stroke: tinta, "stroke-opacity": 0.32, "stroke-width": 1.4});
    var tn = no(g, "text", {x: nm[0].toFixed(1), y: nm[1].toFixed(1), "text-anchor": "middle", "dominant-baseline": "central", fill: tinta,
                            "font-family": fam, "font-weight": peso, "font-size": (LETRA.num * k).toFixed(1)});
    tn.textContent = h ? String(h) : "12";
  }
  var pal = String(p.texto || "").trim();
  if (pal) {
    var fw = Math.min(LETRA.palavra * k, 0.8 * R.texto * Math.PI / 6 / (Array.from(pal).length * LETRA_MEDIA));
    for (h = 0; h < 12; h++) {
      var c = h * 30 + 15, baixo = c > 90 && c < 270, rr = R.texto + (baixo ? 0.7 * fw : 0);
      var pa = pt(baixo ? c + 40 : c - 40, rr), pb = pt(baixo ? c - 40 : c + 40, rr);
      no(defs, "path", {id: id + "a" + h, d: "M" + pa[0].toFixed(1) + " " + pa[1].toFixed(1) + " A" + rr.toFixed(1) + " " + rr.toFixed(1) + " 0 0 " + (baixo ? 0 : 1) +
                                              " " + pb[0].toFixed(1) + " " + pb[1].toFixed(1)});
      var tw = no(g, "text", {fill: tinta, "font-family": fam, "font-weight": 500, "font-size": fw.toFixed(1), "letter-spacing": "0.02em"});
      var tp = no(tw, "textPath", {href: "#" + id + "a" + h, startOffset: "50%", "text-anchor": "middle"});
      tp.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#" + id + "a" + h);
      tp.textContent = pal;
    }
  }
  // o ponteiro dos minutos: tinta na folha, girando rápido, com um rastro (só aparece onde a folha já está)
  var MW = Math.max(2, 2.6 * k);
  var minW = div(folha, "position:absolute;left:" + (PAD + hx).toFixed(1) + "px;top:" + (PAD + hy).toFixed(1) + "px;width:0;height:0;transform-origin:0 0");
  var rastro = div(minW, "position:absolute;left:0;top:0;width:0;height:0;opacity:0");
  function linha(pai, ang, op) {
    var w = div(pai, "position:absolute;left:0;top:0;width:0;height:0;transform-origin:0 0;transform:rotate(" + ang + "deg)");
    div(w, "position:absolute;left:" + (-MW / 2).toFixed(2) + "px;top:" + (-LONGE) + "px;width:" + MW.toFixed(2) + "px;height:" + LONGE + "px;background:" + tinta + ";opacity:" + op);
  }
  linha(minW, 0, 0.92); linha(rastro, -6, 0.3);

  // o ponteiro das horas: um fio na cor do vídeo, saindo de trás da cabeça até a borda da tela, com a sombrinha na sala à frente dele
  var HW = Math.max(3, 3.6 * k);
  var mao = div(rel, "position:absolute;left:" + hx.toFixed(1) + "px;top:" + hy.toFixed(1) + "px;width:0;height:0;transform-origin:0 0");
  var fio = div(mao, "position:absolute;left:" + (-HW / 2).toFixed(2) + "px;top:" + (-LONGE) + "px;width:" + HW.toFixed(2) + "px;height:" + LONGE +
                     "px;background:" + cor + ";transform-origin:50% 100%;transform:scaleY(0)");
  var beira = div(mao, "position:absolute;left:" + (HW / 2).toFixed(2) + "px;top:" + (-LONGE) + "px;width:18px;height:" + LONGE +
                       "px;background:linear-gradient(to right, rgba(0,0,0,.4), rgba(0,0,0,0));opacity:0");

  // o relógio anda com a cabeça dela (o mapa do rosto, a cada 2 quadros)
  for (var i = 1; i < rs.length; i++)
    tl.to(rel, {x: (rs[i][1] * W - cx) * SEGUE, y: (rs[i][2] * H - cy) * SEGUE, duration: Math.max(QD, rs[i][0] - rs[i - 1][0]), ease: "none"}, rs[i - 1][0]);

  // o movimento. O vídeo dela sai quando o ponteiro começa a sair (atrás da cabeça: nada muda na tela)
  if (orig) tl.fromTo(orig, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(Math.max(0, T.mao - QD)));
  tl.fromTo(fio, {scaleY: 0}, {scaleY: 1, duration: 5 * QD * kk + QD, ease: "power2.out", immediateRender: false}, at(T.mao));
  tl.fromTo([beira, beira12], {opacity: 0}, {opacity: 1, duration: 0.1 * kk + QD, ease: "none", immediateRender: false}, at(T.horas[0]));
  tl.fromTo(minW, {rotation: 0}, {rotation: VOLTAS * 360, duration: T.fecha - T.mao - 0.03 * kk, ease: "none", immediateRender: false}, at(T.mao + 0.03 * kk));
  tl.fromTo(rastro, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.mao + 0.03 * kk));
  tl.to(rastro, {opacity: 0, duration: QD, ease: "none"}, at(T.fecha));
  if (rot) {
    tl.fromTo(rot, {opacity: 0}, {opacity: 0.72, duration: 0.1 * kk + QD, ease: "none", immediateRender: false}, at(T.mao + 0.12 * kk));
    tl.to(rot, {opacity: 1, duration: 0.12 * kk + QD, ease: "none"}, at(T.horas[10] - 0.06 * kk));
  }
  // a sombra dela cai na folha à medida que a folha passa por trás dela
  function sombra(o) {
    return SOMBRA.replace("A", (SOMBRA_XY[0] * k).toFixed(1)).replace("B", (SOMBRA_XY[1] * k).toFixed(1))
                 .replace("O1", (SOMBRA_O[0] * o).toFixed(3)).replace("O2", (SOMBRA_O[1] * o).toFixed(3));
  }
  tl.fromTo(voce, {filter: sombra(0)}, {filter: sombra(1), duration: T.horas[3] - T.horas[0], ease: "power1.inOut", immediateRender: false}, at(T.horas[0]));
  // as horas: o fio e a beirada da folha andam juntos, com o mesmo pulinho
  for (h = 0; h < 11; h++) {
    tl.fromTo(mao, {rotation: 30 * h}, {rotation: 30 * (h + 1), duration: T.td, ease: "back.out(2)", immediateRender: false}, at(T.horas[h]));
    tl.fromTo(folha, {clipPath: poly(30 * h)}, {clipPath: poly(30 * (h + 1)), duration: T.td, ease: "back.out(2)", immediateRender: false}, at(T.horas[h]));
  }
  // o dia acabando: a sala que ainda aparece escurece nas últimas horas
  tl.fromTo(sala, {filter: "brightness(1)"}, {filter: "brightness(" + NOITE + ")", duration: T.horas[10] + T.td - T.horas[8], ease: "power1.inOut", immediateRender: false},
            at(T.horas[8]));
  // fecha: a última fatia cobre a palavra que sobrou, com um tranco na imagem
  var tf = Math.min(1.4 * T.td, 0.9 * (T.u0 - T.fecha));
  tl.fromTo(mao, {rotation: 330}, {rotation: 360, duration: tf, ease: "back.out(1.1)", immediateRender: false}, at(T.fecha));
  tl.fromTo(folha, {clipPath: poly(330)}, {clipPath: poly(360), duration: tf, ease: "back.out(1.1)", immediateRender: false}, at(T.fecha));
  tl.to([beira, beira12].concat(rot ? [rot] : []), {opacity: 0, duration: QD, ease: "none"}, at(T.fecha + tf));
  tl.fromTo(cena, {y: 0, scale: 1}, {y: 5 * k, scale: 1.004, duration: QD, ease: "none", immediateRender: false}, at(T.fecha + 0.5 * tf));
  tl.to(cena, {y: -2 * k, scale: 1.0015, duration: QD, ease: "none"}, at(T.fecha + 0.5 * tf + QD));
  tl.to(cena, {y: 0, scale: 1, duration: QD, ease: "none"}, at(T.fecha + 0.5 * tf + 2 * QD));
  // volta: o ponteiro gira pra trás acelerando e a folha desenrola atrás dele, fatia por fatia; a noite e a sombra saem
  var vd = T.u1 - T.u0;
  tl.fromTo(mao, {rotation: 360}, {rotation: 0, duration: vd, ease: "power1.in", immediateRender: false}, at(T.u0));
  for (h = 0; h < 12; h++) {
    var ta = Math.sqrt(h / 12) * vd, tb = Math.sqrt((h + 1) / 12) * vd;
    tl.fromTo(folha, {clipPath: poly(360 - 30 * h)}, {clipPath: poly(330 - 30 * h), duration: tb - ta, ease: "none", immediateRender: false}, at(T.u0 + ta));
  }
  tl.fromTo(minW, {rotation: VOLTAS * 360}, {rotation: VOLTAS * 360 - 720, duration: vd, ease: "power1.in", immediateRender: false}, at(T.u0));
  tl.to(sala, {filter: "brightness(1)", duration: vd, ease: "power1.in"}, at(T.u0));
  tl.to(voce, {filter: sombra(0), duration: vd, ease: "power1.in"}, at(T.u0));
  tl.to(fio, {opacity: 0, duration: QD, ease: "none"}, at(T.u1));
  if (orig) tl.fromTo(orig, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.u1));
};
})();
