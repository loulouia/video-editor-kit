/* Página de roteiro (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   quadro vira uma página de roteiro de cinema com a fala dela: no corte a página sobe do pé da tela e cobre a tela inteira.
   No alto da página, num círculo (como a foto da personagem presa no roteiro), ela continua falando ao vivo, com o rosto
   sempre no meio do círculo; embaixo, do jeito de um roteiro: o nome da cena em maiúsculas, o nome dela como personagem
   no meio, a indicação embaixo e a fala do quadro na coluna estreita do meio. As palavras que ela ainda vai dizer ficam
   claras; cada uma escurece e ganha um traço de marca-texto na hora em que ela fala. Perto do corte "CORTA PARA:" é
   datilografado no canto da direita e a página desce, 1 quadro antes do corte.
   (2026-12-06, pedido dela: "colocar o rosto de quem está falando dentro de um círculo no topo do vídeo, não assim no
   meio e cortado como ficou": a página cobre tudo, como no roteiro de verdade, e ela vai pro círculo.)
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original": embaixo da página, nos
   instantes em que ela sobe e desce), a sala sem ela ("sala") e ela recortada ("voce"): as duas juntas, no círculo, são o
   vídeo dela de novo, só que livre pra andar com o rosto. p._palavras (a fala com os tempos: o marca-texto anda nela),
   p._legenda (a letra da legenda, se a fonte faltar), p._rosto (o rosto ao longo do quadro: o círculo segue ele) e
   p._contorno (o topo do cabelo dela, medido no mesmo recorte: o mapa do rosto erra o topo da cabeça).
   A legenda de verdade some no quadro (catálogo -> "tapa_legenda"): a página leva a fala.
   Sons: a página subindo (no corte), a máquina de escrever do "CORTA PARA:" e a página descendo (nesta pasta; o motor põe
   no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: nome (o personagem), cena (o nome da cena), rubrica (a indicação embaixo do nome), fonte (o motor manda _familia,
   _peso e _faixa), papel, tinta (a cor das letras), destaque (o marca-texto), sons.
   As linhas da fala quebram sozinhas na largura da coluna (nada medido pelo navegador). Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LETRA = 50;               // px: o tamanho da letra da página (encolhe até LETRA_MIN pra fala caber)
  var LETRA_MIN = 34;
  var ENTRELINHA = 1.26;        // a altura de uma linha, em letras
  var MEDIA = 0.53;             // a largura média de uma letra (em letras), só pra estimar quantas linhas a fala ocupa
  var MAIUSCULA = 0.7;          // a largura média de uma letra maiúscula (em letras): o nome da cena longo diminui pra caber
  var MARGEM = 112;             // px: a margem da esquerda (o nome da cena começa aqui)
  var COLUNA = {x: 210, w: 660};    // px: a coluna da fala (o nome, a indicação e o círculo ficam no meio dela)
  var PESO = {cena: 700, nome: 700, fala: 430, rubrica: 400};
                                // a grossura de cada parte (dentro do que a fonte tem; fonte de uma grossura só usa a dela)
  var AINDA = 0.34;             // a transparência das palavras que ela ainda não falou
  var MARCA = {forte: 0.62, escuro: 0.28};
                                // quanto do destaque vai no marca-texto (destaque claro / destaque escuro: a letra lê em cima)
  var TOPO = 0.12, FUNDO = 0.8; // fração da tela: as áreas seguras do Instagram em cima e embaixo (a página escreve entre elas)
  var FOLGA = 36;               // px de folga dentro das áreas seguras (em cima e embaixo)
  var CIRCULO = 360;            // px: o diâmetro do círculo com ela (encolhe até CIRCULO_MIN se a fala for longa)
  var CIRCULO_MIN = 280;
  var ARO = [7, 2.5];           // px: o aro cor de papel em volta do círculo e a linha fina da cor das letras por fora dele
  var ROSTO = 0.54;             // fração do círculo: a largura da cabeça dela lá dentro (aparecem o cabelo e o pescoço)
  var ROSTO_Y = 0.03;           // a cabeça (do topo do cabelo ao queixo) um pouco abaixo do meio do círculo, em fração do círculo
  var SUAVE = 2;                // amostras do rosto (a cada 2 quadros) de cada lado na média: o círculo anda sem tremer
  var VAO = 64;                 // px entre o círculo e o nome da cena
  var SOBRA = 0.38;             // da sobra de altura na página, quanto vai em cima (o resto embaixo): o círculo fica no alto
  var FUROS = [0.2, 0.5, 0.8];  // fração da altura: os 3 furos do roteiro, na beirada da esquerda
  var SOBE = 0.34;              // s: a página sobe (cobre a tela)
  var DERIVA = 18;              // px que a página sobe devagar durante o quadro (como quem lê junto)
  var CORTA = [0.62, 0.3];      // s antes do corte: o "CORTA PARA:" começa a ser datilografado; e quanto leva
  var DESCE = 0.24;             // s: a página desce (termina 1 quadro antes do corte)
  var CURTO = 1.8;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30;

  // os tempos fixos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.15, Math.min(1, duracao / CURTO)), fim = Math.max(4 * QD, duracao - QD);
    var desce = Math.max(2 * QD, fim - DESCE * k), corta = Math.max(SOBE * k, desce - CORTA[0] * k);
    return {k: k, fim: fim, sobe: SOBE * k, desce: desce, corta: corta, digita: Math.max(QD, Math.min(CORTA[1] * k, desce - corta - 0.05 * k))};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["pagina-roteiro"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return [[inicio, "sobe.wav"], [inicio + T.corta, "tecla.wav"], [inicio + T.desce, "desce.wav"]];
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function lum(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function limpa(t, d) { var s = String(t == null ? "" : t).replace(/\s+/g, " ").trim(); return s || d; }

window.EFEITOS["pagina-roteiro"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  orig.style.cssText = CHEIA + "object-fit:cover;";

  // as cores e a letra
  var LG = p._legenda || {};
  var papel = hex(p.papel, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), dest = hex(p.destaque, "#141414");
  var marca = "color-mix(in srgb, " + dest + " " + Math.round(100 * (lum(dest) > 0.3 ? MARCA.forte : MARCA.escuro)) + "%, " + papel + ")";
  var fam = '"' + (p._familia || LG.familia || "sans-serif") + '", sans-serif';
  var faixa = String(p._faixa || "").split(" ").map(Number);
  function peso(w) { return faixa.length === 2 && faixa[1] > faixa[0] ? Math.max(faixa[0], Math.min(faixa[1], w)) : (p._peso || w); }
  var nome = limpa(p.nome, "VOCÊ").toUpperCase(), cena = limpa(p.cena, "INT. ESTÚDIO - DIA").toUpperCase();
  var rubrica = limpa(p.rubrica, "");
  if (rubrica && !/^\(.*\)$/.test(rubrica)) rubrica = "(" + rubrica.replace(/^\(|\)$/g, "") + ")";

  // a fala do quadro (o que ela diz antes da página descer)
  var falas = (p._palavras || []).filter(function (w) { return w && String(w[0]).trim() && w[1] < T.desce - 0.05; })
                                 .map(function (w) { return [String(w[0]).trim(), Math.max(0, +w[1] || 0)]; });

  // o tamanho: o círculo e o texto (cena, nome, indicação, fala, "CORTA PARA:") cabem entre as áreas seguras; a fala longa
  // encolhe a letra e o círculo, e só perde as primeiras palavras se nem o menor couber
  var topo = TOPO * H + FOLGA + DERIVA, max = FUNDO * H - FOLGA;
  function medidas(fs, d, nf) {
    var lh = fs * ENTRELINHA;
    var chars = falas.slice(falas.length - nf).reduce(function (a, w) { return a + w[0].length + 1; }, 0);
    var nl = Math.max(1, Math.ceil(chars * MEDIA * fs / COLUNA.w * 1.08));
    var alto = d + VAO + (1 + 0.7 + 1 + (rubrica ? 1 : 0) + nl + 0.7 + 1) * lh;
    return {fs: fs, lh: lh, d: d, alto: alto, cabe: topo + alto <= max};
  }
  var nf = falas.length, M = medidas(LETRA, CIRCULO, nf);
  while (!M.cabe && (M.fs > LETRA_MIN || M.d > CIRCULO_MIN)) M = medidas(Math.max(LETRA_MIN, M.fs - 2), Math.max(CIRCULO_MIN, M.d - 12), nf);
  while (!M.cabe && nf > 3) { nf--; M = medidas(M.fs, M.d, nf); }
  falas = falas.slice(falas.length - nf);
  var fs = M.fs, lh = M.lh, D = M.d;
  var y0 = topo + Math.max(0, (max - topo - M.alto) * SOBRA);

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  var LINHA = "font-family:" + fam + ";font-size:" + fs.toFixed(1) + "px;line-height:" + lh.toFixed(1) + "px;color:" + tinta + ";";

  // ---- a página (sobe do pé da tela e cobre tudo): a luz no papel e os 3 furos do roteiro
  var pagina = div(el, "position:absolute;left:0;top:-40px;width:" + W + "px;height:" + (H + 80 + DERIVA) + "px;background:" + papel +
                       ";box-shadow:0 -14px 44px rgba(0,0,0,.28);transform:translateY(" + (H + 60) + "px)");
  var folha = div(pagina, "position:absolute;left:0;top:40px;width:" + W + "px;height:" + H + "px");
  div(folha, CHEIA + "background:radial-gradient(ellipse 80% 70% at 50% 42%, transparent 60%, color-mix(in srgb, " + tinta + " 7%, transparent) 100%)");
  FUROS.forEach(function (f) {
    div(folha, "position:absolute;left:30px;top:" + (f * H - 17) + "px;width:34px;height:34px;border-radius:50%;background:color-mix(in srgb, " + tinta +
               " 20%, " + papel + ");box-shadow:inset 0 3px 6px color-mix(in srgb, " + tinta + " 35%, transparent)");
  });

  // ---- o círculo no alto da página: a sala e ela por cima (o vídeo dela de novo), andando junto com o rosto
  var meio = COLUNA.x + COLUNA.w / 2, cx0 = meio - D / 2;
  var circ = div(folha, "position:absolute;left:" + cx0.toFixed(1) + "px;top:" + y0.toFixed(1) + "px;width:" + D + "px;height:" + D + "px;border-radius:50%;" +
                        "overflow:hidden;background:color-mix(in srgb, " + tinta + " 14%, " + papel + ");box-shadow:0 0 0 " + ARO[0] + "px " + papel +
                        ", 0 0 0 " + (ARO[0] + ARO[1]) + "px color-mix(in srgb, " + tinta + " 30%, " + papel + "), 0 18px 40px rgba(0,0,0,.22), 0 4px 10px rgba(0,0,0,.12)");
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var cena3 = div(circ, CHEIA + "transform-origin:0 0");
  [sala, voce].forEach(function (v) { if (v) { v.style.cssText = CHEIA + "object-fit:cover;"; cena3.appendChild(v); } });
  if (!voce) { cena3.style.opacity = 0; }
  // o tamanho fica parado (o do rosto no meio do quadro: o círculo não pulsa); o lugar segue o rosto, numa média curta
  // pra não tremer, e nunca deixa aparecer a beirada do vídeo dentro do círculo
  var rmed = rs.length ? rs.map(function (x) { return x[3]; }).sort(function (a, b) { return a - b; })[Math.floor(rs.length / 2)] : 0.17;
  var s = Math.max(D / W, D / H, ROSTO * D / (2 * rmed * W));
  // a cabeça em cada amostra: o meio na largura e no queixo pelo mapa do rosto; o topo pelo contorno do recorte (o mapa erra
  // o topo), na largura do rosto e no instante mais perto
  var CT = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; });
  var cabs = rs.map(function (x) {
    var topo = x[2] - x[4];
    if (CT.length) {
      var c = CT[0];
      CT.forEach(function (q) { if (Math.abs(q[0] - x[0]) < Math.abs(c[0] - x[0])) c = q; });
      var nb = c[1].length, j0 = Math.max(0, Math.floor((x[1] - x[3]) * nb)), j1 = Math.min(nb - 1, Math.ceil((x[1] + x[3]) * nb));
      var m = Math.min.apply(null, c[1].slice(j0, j1 + 1));
      if (m < x[2]) topo = m;
    }
    return [x[1] * W, ((topo + x[2] + x[4]) / 2) * H];
  });
  function lugar(i) {
    var a = Math.max(0, i - SUAVE), b = Math.min(rs.length - 1, i + SUAVE), sx = 0, sy = 0;
    for (var j = a; j <= b; j++) { sx += cabs[j][0]; sy += cabs[j][1]; }
    var cx = sx / (b - a + 1), cy = sy / (b - a + 1);
    var tx = Math.min(0, Math.max(D - W * s, D / 2 - cx * s)), ty = Math.min(0, Math.max(D - H * s, D / 2 + ROSTO_Y * D - cy * s));
    return "translate(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px) scale(" + s.toFixed(4) + ")";
  }
  if (rs.length) {
    var antes = "";
    for (var i = 0; i < rs.length; i++) {
      var t = Math.max(0, rs[i][0]);
      if (t >= T.fim) break;
      var v = lugar(i);
      if (v !== antes) { if (!antes) cena3.style.transform = v; else tl.set(cena3, {transform: v}, at(t)); antes = v; }
    }
  } else cena3.style.transform = "translate(" + (D / 2 - 0.5 * W * s).toFixed(1) + "px," + (D / 2 - 0.36 * H * s).toFixed(1) + "px) scale(" + s.toFixed(4) + ")";

  // ---- o texto da página, embaixo do círculo
  function linha(pai, txt, css) { var d = div(pai, "position:absolute;white-space:pre;" + LINHA + css); d.textContent = txt; return d; }
  var y = y0 + D + VAO;
  linha(folha, cena, "left:" + MARGEM + "px;top:" + y.toFixed(1) + "px;font-weight:" + peso(PESO.cena) + ";letter-spacing:.02em;font-size:" +
                     Math.min(fs, (W - 2 * MARGEM) / (Array.from(cena).length * MAIUSCULA)).toFixed(1) + "px");
  y += 1.7 * lh;
  linha(folha, nome, "left:0;width:" + (2 * meio) + "px;text-align:center;top:" + y.toFixed(1) + "px;font-weight:" + peso(PESO.nome) + ";letter-spacing:.04em");
  y += lh;
  if (rubrica) { linha(folha, rubrica, "left:0;width:" + (2 * meio) + "px;text-align:center;top:" + y.toFixed(1) + "px;font-weight:" + peso(PESO.rubrica) + ";opacity:.8"); y += lh; }
  // a fala: a coluna quebra as linhas sozinha; cada palavra com o seu traço de marca-texto por baixo
  var bloco = div(folha, "position:absolute;left:" + COLUNA.x + "px;top:" + y.toFixed(1) + "px;width:" + COLUNA.w + "px;" + LINHA +
                         "font-weight:" + peso(PESO.fala) + ";overflow-wrap:break-word");
  var ws = falas.map(function (w, i) {
    var sp = doc.createElement("span");
    sp.style.cssText = "position:relative;display:inline-block";
    var m = doc.createElement("i");
    m.style.cssText = "position:absolute;left:-0.12em;right:-0.12em;top:0.1em;bottom:0.02em;border-radius:0.12em;background:" + marca +
                      ";transform-origin:0 50%;transform:scaleX(0)";
    var tt = doc.createElement("span");
    tt.style.cssText = "position:relative;opacity:" + AINDA;
    tt.textContent = w[0];
    sp.appendChild(m); sp.appendChild(tt);
    bloco.appendChild(sp);
    if (i < falas.length - 1) bloco.appendChild(doc.createTextNode(" "));
    return {m: m, t: tt, s: w[1]};
  });
  // "CORTA PARA:" embaixo da fala, encostado na direita da coluna (na mesma coluna: desce junto se a fala quebrar em mais
  // linhas), datilografado letra por letra
  var corta = div(bloco, "position:static;display:block;margin-top:" + (0.7 * lh).toFixed(1) + "px;text-align:right;white-space:pre;font-weight:" +
                         peso(PESO.cena) + ";letter-spacing:.02em");
  var letras = Array.from("CORTA PARA:").map(function (c) { var sp = doc.createElement("span"); sp.textContent = c; sp.style.opacity = 0; corta.appendChild(sp); return sp; });

  // ---- o movimento. A página sobe no corte e sobe devagar enquanto ela fala
  tl.fromTo(pagina, {y: H + 60}, {y: 0, duration: T.sobe, ease: "expo.out", immediateRender: false}, at(0));
  if (T.desce - T.sobe > 0.1) tl.fromTo(folha, {y: 0}, {y: -DERIVA, duration: T.desce - T.sobe, ease: "none", immediateRender: false}, at(T.sobe));
  // o marca-texto: cada palavra escurece e ganha o traço na hora em que ela fala (o traço dura até a próxima palavra)
  var ini = 0.6 * T.sobe;
  ws.forEach(function (w, i) {
    var t0 = Math.max(ini, w.s), prox = i + 1 < ws.length ? Math.max(ini, ws[i + 1].s) : t0 + 0.24;
    var d = Math.min(0.24, Math.max(0.08, (prox - t0) * 0.8)) * Math.max(0.5, k);
    tl.fromTo(w.t, {opacity: AINDA}, {opacity: 1, duration: Math.min(0.08, d), ease: "none", immediateRender: false}, at(t0));
    tl.fromTo(w.m, {scaleX: 0}, {scaleX: 1, duration: d, ease: "power2.out", immediateRender: false}, at(t0));
  });
  // "CORTA PARA:" é datilografado, e a página desce
  letras.forEach(function (sp, i) {
    tl.fromTo(sp, {opacity: 0}, {opacity: 1, duration: QD / 2, ease: "none", immediateRender: false}, at(T.corta + i * T.digita / letras.length));
  });
  tl.to(pagina, {y: H + 60, duration: T.fim - T.desce, ease: "power2.in"}, at(T.desce));
};
})();
