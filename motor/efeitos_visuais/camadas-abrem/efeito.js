/* Camadas que se abrem (Amanda, 2026-12-05; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui).
   O vídeo dela gira em 3D como numa grua (giro, inclinação e recuo com mola, a câmera deitando na curva) e se abre em
   folhas soltas, como um vídeo desmontado: a SALA (a sala sem ela), o TEXTO (as palavras grandes, cada uma subindo na
   hora em que ela fala), VOCÊ (ela, viva, falando), a LEGENDA (as palavras do quadro acendendo na hora) e o SOM (a voz
   dela em barras, com a agulha andando). Segura aberto, girando devagar, e fecha de volta plano no vídeo dela antes do
   corte, sem emenda.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), três vídeos do quadro: a sala sem ela (classe
   "sala"), ela recortada (classe "voce") e o próprio vídeo dela (classe "original", pros quadros planos); e os dados:
   p._palavras ([[palavra, começo, fim]]), p._onda ({de, ate, barras}), p._legenda ({familia, peso, cor, caixa, px,
   centro}) e p._rosto ([[t, cx, cy, rx, ry]]), em s contados do começo do quadro. A legenda de verdade some no quadro
   (catálogo -> "tapa_legenda"): é a folha LEGENDA que mostra as palavras. Sons: o giro, os tiques das folhas, a dobra e
   o fecho (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, com os tempos da mesma conta do movimento).
   params: texto (as palavras grandes), fonte, cor (as barras do som), fundo (o vazio atrás das folhas), sons. Só tweens
   na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var POSE = {giro: -36, inclina: -9, recua: 1500, x: 6, y: -120, orbita: 5};
                                // a câmera aberta: graus de giro e de inclinação, px de recuo e de lado; a órbita lenta
                                // (graus) enquanto segura aberto
  var Z = {sala: -660, texto: -390, voce: 0, legenda: 280, som: 440};
                                // px: a distância de cada folha quando está aberta (atrás: negativo; na frente: positivo)
  var ROTULO = {sala: "SALA", texto: "TEXTO", voce: "VOCÊ", legenda: "LEGENDA", som: "SOM"};
  var ABA = {sala: 4, texto: 4, voce: 250, legenda: 56, som: 4};
                                // px: onde fica a aba de cada folha (escalonadas como abas de pasta, nunca uma sobre a outra)
  var TEMPOS = {gira: 0.10, sai_fundo: 0.26, sai_frente: 0.24, fecha_max: 0.82, fecha_parte: 0.29};
                                // s: quando o giro começa; quanto depois as folhas de trás saem e, depois delas, as da
                                // frente; o fecho dura uma parte do quadro (até fecha_max) e assenta 1 quadro antes do corte
  var REF = 2.83;               // s: o quadro em que os tempos acima valem (mais curto: tudo encolhe e as molas apertam)
  var TEXTO_MAX = 300;          // px: o maior tamanho das palavras grandes
  var TEXTO_CAIXA = [0.43, 0.04, 0.535];
                                // a caixa das palavras grandes: começo na largura (do lado oposto ao rosto), topo e largura,
                                // em fração da tela (a folha só aparece aberta, longe da tela do Instagram)
  var TEXTO_CABECA = 0.02;      // as palavras grandes terminam acima da cabeça dela, com essa folga (fração da tela);
                                // diminuem pra caber, até TEXTO_MIN
  var TEXTO_MIN = 80;           // px: o menor tamanho das palavras grandes (menos que isso, elas passam atrás da cabeça)
  var LEGENDA_LETRAS = 18;      // letras por linha na folha da legenda
  var LEGENDA_TAM = 1.3;        // o tamanho da legenda na folha, em vezes o tamanho do estilo
  var APAGADA = 0.38;           // a palavra da legenda antes de ser falada
  var ESCURECE = 0.26;          // quanto a sala escurece enquanto está aberta
  var TROCA = 0.12;             // s: a passagem do vídeo dela pras folhas (no começo do giro) e de volta (antes do corte)
  var LINHA_FINA = 3;           // px: as linhas em volta das folhas
  var W = 1080, H = 1920, QD = 1 / 30;
  var FOLHAS = ["sala", "texto", "voce", "legenda", "som"];

  // os tempos: a mesma conta pro movimento e pros sons (só pela duração do quadro, então a prévia e o vídeo batem)
  function tempos(inicio, duracao) {
    var D = duracao, k = Math.min(1, D / REF);
    var pousa = Math.max(QD, Math.round((D - QD) * 30) / 30), fecha = pousa - Math.min(TEMPOS.fecha_max, TEMPOS.fecha_parte * D);
    var gira = Math.min(TEMPOS.gira * k, fecha * 0.2);
    var fundo = Math.max(gira + 0.05, Math.min(gira + TEMPOS.sai_fundo * k, fecha - 0.3 * k));
    var frente = Math.max(fundo + 0.05, Math.min(fundo + TEMPOS.sai_frente * k, fecha - 0.2 * k));
    var F = pousa - fecha;
    return {i: inicio, D: D, k: k, gira: gira, fundo: fundo, frente: frente, deriva: gira + 0.25 * D, empurra: fecha - 0.25 * F,
            fecha: fecha, sai: fecha + 0.29 * F, pousa: pousa, F: F,
            K: Math.min(1.4, Math.max(1, Math.pow(REF / D, 0.25))), DS: Math.min(1, Math.max(0.55, k))};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["camadas-abrem"] = function (p, inicio, duracao) {
    var T = tempos(inicio, duracao), i = inicio;
    return [[i + T.gira, "abre.wav"], [i + T.fundo + 0.31 * T.k, "tique.wav"], [i + T.frente + 0.3 * T.k, "tique.wav"],
            [i + T.fecha + 0.2 * T.F, "dobra.wav"], [i + T.pousa - 0.05, "fecha.wav"]];
  };

  // as molas (o movimento tem peso: sai do repouso e assenta)
  function mola(t, t0, w, z) {
    if (t <= t0) return 0;
    var d = t - t0, wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * d) * (Math.cos(wd * d) + (z * w / wd) * Math.sin(wd * d));
  }
  function pousa(t, t0, t1) {          // 0 -> 1 exatamente em t1, assentando devagar
    if (t <= t0) return 0;
    if (t >= t1) return 1;
    var u = (t - t0) / (t1 - t0);
    return 1 - Math.pow(1 - u * u, 3);
  }
  function suave(t, a, b) { var u = Math.max(0, Math.min(1, (t - a) / (b - a))); return u * u * (3 - 2 * u); }

  function camera(T, t) {
    var volta = 1 - pousa(t, T.fecha, T.pousa);
    function giro(s) { return (POSE.giro * mola(s, T.gira, 9.5 * T.K, 0.74) + POSE.orbita * suave(s, T.deriva, T.fecha)) * (1 - pousa(s, T.fecha, T.pousa)); }
    var recua = POSE.recua * mola(t, T.gira, 10 * T.K, 0.86) - 150 * suave(t, T.deriva, T.fecha) - 120 * suave(t, T.empurra, T.empurra + 0.5 * T.DS);
    var lado = mola(t, T.gira, 8 * T.K, 0.85), e = 1 / 120;
    return {giro: giro(t), inclina: POSE.inclina * mola(t, T.gira, 7.5 * T.K, 0.8) * volta, z: -recua * volta,
            x: POSE.x * lado * volta, y: POSE.y * lado * volta,
            deita: t >= T.pousa - 1e-6 ? 0 : 0.012 * (giro(t + e) - giro(t - e)) / (2 * e)};   // a câmera deita na curva
  }
  function solta(T) {       // as de trás saem pelo fundo e as da frente pela frente: nenhuma folha atravessa outra
    return {sala: T.fundo, texto: T.fundo + 0.06 * T.DS, som: T.frente, legenda: T.frente + 0.06 * T.DS};
  }
  function folhaZ(T, t, k) {
    if (k === "voce") return 0;
    var atraso = {som: 0, legenda: 0.037, texto: 0.024, sala: 0.12}[k];
    var fecha = 1 - pousa(t, T.fecha + T.F * atraso, T.pousa);
    return Z[k] * mola(t, solta(T)[k], 13 * T.K * T.K, 0.62) * (1 + 0.05 * suave(t, T.empurra - 0.1 * T.DS, T.fecha)) * fecha;
  }

  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$]/g, ""); }
  function rostos(p) { return (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[4] > 0; }); }
  function rostoX(p, t) {
    var r = rostos(p);
    if (!r.length) return 0.5;
    return r.reduce(function (a, x) { return Math.abs(x[0] - t) < Math.abs(a[0] - t) ? x : a; })[1];
  }
  function cabeca(p) {      // o ponto mais alto da cabeça no quadro (fração da tela); sem rosto, nada limita
    var r = rostos(p);
    return r.length ? Math.min.apply(null, r.map(function (x) { return x[2] - x[4]; })) : 1;
  }

  window.EFEITOS["camadas-abrem"] = function (el, p, inicio, duracao, tl) {
    var sala = el.querySelector(".sala"), voce = el.querySelector(".voce"), orig = el.querySelector(".original");
    if (!sala || !voce) return;
    var T = tempos(inicio, duracao), i0 = inicio, doc = el.ownerDocument;
    var L = p._legenda || {}, luz = L.cor || "#FFFFFF", cor = p.cor || luz, vazio = p.fundo || "#141414";
    var famL = L.familia ? '"' + L.familia + '", sans-serif' : "sans-serif";
    function q(t) { return i0 + t; }
    function div(pai, css, cls, txt) {
      var d = doc.createElement("div");
      if (cls) d.className = cls;
      d.style.cssText = css;
      if (txt != null) d.textContent = txt;
      pai.appendChild(d);
      return d;
    }
    var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
    var X3 = CHEIA + "transform-style:preserve-3d;transform-origin:540px 960px;";

    // o palco: o vazio, a lente, a grua (recuo > inclinação > giro) e as folhas
    div(el, CHEIA + "background:" + vazio);
    var palco = div(el, CHEIA + "perspective:2400px;perspective-origin:540px 960px;");
    var grua = div(palco, X3), incl = div(grua, X3), giro = div(incl, X3);
    var arestas = [[0, 0], [W, 0], [0, H], [W, H]].map(function (c) {      // as linhas que ligam os cantos das folhas
      return div(giro, "position:absolute;left:" + c[0] + "px;top:" + c[1] + "px;width:1000px;height:2.4px;background:" + luz + ";transform-origin:0 50%;");
    });
    var F = {};
    FOLHAS.forEach(function (k) {
      F[k] = div(giro, CHEIA + "transform-origin:540px 960px;");
      if (k === "voce" && orig) F.original = div(giro, CHEIA + "transform-origin:540px 960px;");   // o vídeo dela, junto dela
    });
    [[sala, F.sala], [voce, F.voce], [orig, F.original]].forEach(function (x) {
      if (!x[0] || !x[1]) return;
      x[0].style.cssText = CHEIA + "object-fit:cover;";
      x[1].appendChild(x[0]);
    });
    var escuro = div(F.sala, CHEIA + "background:" + vazio + ";");

    // as linhas em volta de cada folha e a aba com o nome
    var fio = {}, aba = {};
    FOLHAS.forEach(function (k) {
      var lf = LINHA_FINA, c = "position:absolute;background:" + luz + ";";
      fio[k] = {
        t: div(F[k], c + "left:0;top:0;width:" + W + "px;height:" + lf + "px;transform-origin:0 50%;"),
        b: div(F[k], c + "left:0;top:" + (H - lf) + "px;width:" + W + "px;height:" + lf + "px;transform-origin:0 50%;"),
        l: div(F[k], c + "left:0;top:0;width:" + lf + "px;height:" + H + "px;transform-origin:50% 0;"),
        r: div(F[k], c + "left:" + (W - lf) + "px;top:0;width:" + lf + "px;height:" + H + "px;transform-origin:50% 0;")
      };
      aba[k] = div(F[k], "position:absolute;top:-66px;left:" + ABA[k] + "px;font:" + (L.peso || 700) + " 46px/1 " + famL +
                   ";letter-spacing:.12em;color:" + luz + ";white-space:nowrap;", null, ROTULO[k]);
    });

    // TEXTO: as palavras grandes, do lado oposto ao rosto, cada uma numa máscara
    var pal = String(p.texto || "").split(/\s+/).filter(Boolean).slice(0, 3);
    var falas = (p._palavras || []).filter(function (z) { return z[1] <= T.pousa; });     // as palavras ditas antes do corte
    var lado = rostoX(p, T.gira) <= 0.52 ? TEXTO_CAIXA[0] : 1 - TEXTO_CAIXA[0] - TEXTO_CAIXA[2];
    var larg = TEXTO_CAIXA[2] * W, maior = Math.max.apply(null, pal.map(function (w) { return w.length; }).concat([1]));
    var cabe = (cabeca(p) - TEXTO_CABECA - TEXTO_CAIXA[1]) * H / (0.9 * Math.max(1, pal.length) + 0.2);   // acima da cabeça
    var tam = Math.round(Math.min(TEXTO_MAX, (larg - 10) / (0.6 * maior), Math.max(TEXTO_MIN, cabe))), alt = Math.round(tam * 0.9);
    var caixaT = div(F.texto, "position:absolute;left:" + Math.round(lado * W) + "px;top:" + Math.round(TEXTO_CAIXA[1] * H) + "px;width:" + Math.round(larg) + "px;");
    var depois = 0;
    pal.forEach(function (w, i) {
      var m = div(caixaT, "overflow:hidden;height:" + (alt + Math.round(0.2 * tam)) + "px;margin-bottom:-" + Math.round(0.2 * tam) + "px;");
      var x = div(m, "font-family:" + (p._familia ? '"' + p._familia + '"' : famL) + ";font-weight:" + (p._peso || 800) + ";font-size:" + tam +
                  "px;line-height:" + alt + "px;letter-spacing:-.02em;color:" + luz + ";white-space:nowrap;", null, w);
      // sobe na hora em que ela fala a palavra (a mesma palavra na fala, em ordem); senão, uma depois da outra
      var f = falas.filter(function (z) { return z[1] >= depois - 0.001 && sem(z[0]) === sem(w); })[0];
      var t = Math.max(T.gira, Math.min(f ? f[1] : T.gira + i * 0.24 * T.k, T.fecha - 0.25 * T.DS));
      depois = (f ? f[1] : t) + 0.01;
      tl.fromTo(x, {yPercent: 130}, {yPercent: 0, duration: 0.2 * T.DS, ease: "power3.out", immediateRender: true}, q(t - 0.01));
      tl.to(x, {yPercent: -130, duration: 0.2 * T.DS, ease: "power3.in"}, q(T.sai - 0.05 * T.DS + 0.03 * T.DS * i));
    });

    // LEGENDA: as palavras do quadro em linhas, no lugar e na letra da legenda de verdade, acendendo quando ela fala
    var linhas = [], atual = [];
    falas.forEach(function (w) {
      var txt = L.caixa === "maiusculas" ? w[0].toUpperCase() : L.caixa === "minusculas" ? w[0].toLowerCase() : w[0];
      var n = atual.reduce(function (a, x) { return a + x[0].length + 1; }, 0);
      if (atual.length && n + txt.length > LEGENDA_LETRAS) { linhas.push(atual); atual = []; }
      atual.push([txt, w[1]]);
    });
    if (atual.length) linhas.push(atual);
    var lpx = Math.round((L.px || 56) * LEGENDA_TAM), cy = Math.round((L.centro || 0.67) * H);
    linhas.forEach(function (ln, i) {
      var caixa = div(F.legenda, "position:absolute;left:60px;width:" + (W - 120) + "px;top:" + (cy - lpx * 0.6) + "px;text-align:center;font:" +
                      (L.peso || 800) + " " + lpx + "px/1.2 " + famL + ";color:" + luz + ";white-space:nowrap;text-shadow:0 2px 12px rgba(0,0,0,.35);");
      ln.forEach(function (w, j) {
        if (j) caixa.appendChild(doc.createTextNode(" "));
        var s = doc.createElement("span"); s.textContent = w[0]; caixa.appendChild(s);
        tl.fromTo(s, {opacity: i === 0 && j === 0 && w[1] <= 0.02 ? 1 : APAGADA}, {opacity: 1, duration: QD, ease: "none", immediateRender: true},
                  q(Math.max(0, w[1] - QD)));
      });
      var a = i === 0 ? 0 : ln[0][1], b = i + 1 < linhas.length ? linhas[i + 1][0][1] : T.pousa + QD;
      tl.fromTo(caixa, {opacity: i === 0 ? 1 : 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: true}, q(Math.max(0, a - QD)));
      if (i + 1 < linhas.length) tl.to(caixa, {opacity: 0, duration: QD, ease: "none"}, q(b - QD));
    });

    // SOM: a voz em barras (a cor escolhida), as já tocadas na cor da legenda, e a agulha andando
    var O = p._onda || {de: -0.8, ate: duracao + 0.8, barras: []}, N = O.barras.length || 1, passo = 1000 / N;
    var som0 = solta(T).som - 0.02;
    O.barras.forEach(function (v, b) {
      var h = Math.max(6, 210 * v), css = "position:absolute;left:" + (40 + b * passo).toFixed(1) + "px;top:" + (1600 - h / 2).toFixed(0) +
          "px;width:" + (passo * 0.56).toFixed(2) + "px;height:" + h.toFixed(0) + "px;border-radius:3px;transform-origin:50% 50%;background:";
      var tb = O.de + (O.ate - O.de) * (b + 0.5) / N;     // a voz dessa barra (a onda vai até 0,8 s depois do corte)
      var barra = div(F.som, css + cor + ";"), tocada = div(barra, "position:absolute;inset:0;border-radius:3px;background:" + luz + ";opacity:" + (tb <= 0 ? 1 : 0));
      tl.fromTo(barra, {scaleY: 0}, {scaleY: 1, duration: 0.22 * T.DS, ease: "power3.out", immediateRender: true}, q(som0 + b * 0.0035 * T.DS));
      if (tb > 0 && tb <= T.pousa) tl.fromTo(tocada, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: true}, q(Math.max(0, tb - QD)));
      tl.to(barra, {scaleY: 0, duration: 0.16 * T.DS, ease: "power3.in"}, q(T.sai - 0.03 + b * 0.001 * T.DS));
    });
    var agulha = div(F.som, "position:absolute;left:0;top:1458px;width:4px;height:284px;background:" + luz + ";");
    function agX(t) { return 40 + 1000 * (t - O.de) / (O.ate - O.de); }
    tl.fromTo(agulha, {opacity: 0, x: agX(som0)}, {opacity: 1, duration: QD, ease: "none", immediateRender: true}, q(som0 + 0.1 * T.DS));
    tl.fromTo(agulha, {x: agX(som0)}, {x: agX(T.pousa), duration: T.pousa - som0, ease: "none", immediateRender: false}, q(som0));
    tl.to(agulha, {opacity: 0, duration: 0.1 * T.DS, ease: "none"}, q(T.sai + 0.05 * T.DS));

    // as linhas finas correm em volta de cada folha quando ela sai, a aba aparece; tudo some antes de fechar
    var BRILHO = {sala: 0.62, texto: 0.7, voce: 0.86, legenda: 0.92, som: 0.96};     // as de trás um pouco mais apagadas
    FOLHAS.forEach(function (k) {
      var at = k === "voce" ? T.fundo + 0.06 * T.DS : solta(T)[k], d = 0.15 * T.DS, f = fio[k];
      tl.fromTo([f.t, f.b], {scaleX: 0, opacity: BRILHO[k]}, {scaleX: 0, opacity: BRILHO[k], duration: QD, immediateRender: true}, q(0));
      tl.fromTo([f.l, f.r], {scaleY: 0, opacity: BRILHO[k]}, {scaleY: 0, opacity: BRILHO[k], duration: QD, immediateRender: true}, q(0));
      tl.to(f.t, {scaleX: 1, duration: d, ease: "power1.in"}, q(at));
      tl.to(f.l, {scaleY: 1, duration: d, ease: "power1.in"}, q(at));
      tl.to(f.r, {scaleY: 1, duration: d, ease: "power2.out"}, q(at + d));
      tl.to(f.b, {scaleX: 1, duration: d, ease: "power2.out"}, q(at + d));
      tl.to([f.t, f.b, f.l, f.r], {opacity: 0, duration: 0.16 * T.DS, ease: "none"}, q(T.pousa - 0.585 * T.F));
      tl.fromTo(aba[k], {opacity: 0}, {opacity: 1, duration: 0.1 * T.DS, ease: "none", immediateRender: true}, q(at + 0.16 * T.DS));
      tl.to(aba[k], {opacity: 0, duration: 0.1 * T.DS, ease: "none"}, q(T.fecha + 0.1 * T.F));
    });
    tl.fromTo(arestas, {opacity: 0, rotationY: -90}, {opacity: 0.24, rotationY: -90, duration: 0.24 * T.DS, ease: "none", immediateRender: true}, q(T.frente + 0.1 * T.DS));
    tl.to(arestas, {opacity: 0, duration: 0.14 * T.DS, ease: "none"}, q(T.fecha + 0.17 * T.F));
    tl.fromTo(escuro, {opacity: 0}, {opacity: ESCURECE, duration: 0.5 * T.DS, ease: "power2.inOut", immediateRender: true}, q(T.fundo));
    tl.to(escuro, {opacity: 0, duration: Math.min(0.45 * T.DS, T.pousa - T.sai), ease: "power2.inOut"}, q(T.sai));

    // o vídeo dela por cima enquanto tudo está plano: sai no começo do giro e volta antes do corte (sem emenda)
    if (orig) {
      tl.fromTo(orig, {opacity: 1}, {opacity: 0, duration: TROCA, ease: "none", immediateRender: true}, q(T.gira + 0.02));
      tl.to(orig, {opacity: 1, duration: TROCA, ease: "none"}, q(T.pousa - TROCA - QD));
    }

    // a grua e as folhas, quadro a quadro, pelas molas
    for (var n = 0; n <= Math.round(T.pousa * 30); n++) {
      var t = n / 30, c = camera(T, t), ts = q(t);
      tl.set(grua, {x: c.x, y: c.y, z: c.z, rotation: c.deita}, ts);
      tl.set(incl, {rotationX: c.inclina}, ts);
      tl.set(giro, {rotationY: c.giro}, ts);
      FOLHAS.forEach(function (k) { if (k !== "voce") tl.set(F[k], {z: folhaZ(T, t, k)}, ts); });
      var zt = folhaZ(T, t, "sala"), zf = folhaZ(T, t, "som");
      tl.set(arestas, {z: zt, scaleX: Math.max(0.0001, (zf - zt) / 1000)}, ts);
    }
  };
})();
