/* Anel de palavras (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). As
   palavras dela giram num anel em volta da cabeça, como o anel de Saturno: um círculo de verdade, inclinado, em
   perspectiva (as letras da frente maiores e mais fortes, as de trás menores e mais apagadas), que anda com a cabeça dela
   quadro a quadro. A metade de trás passa atrás dela, a da frente passa na frente, logo abaixo do queixo; a troca é nas
   duas pontas, onde nada encosta na cabeça, então nada cobre o rosto. As letras chegam girando em espiral, cada palavra
   acende na cor de destaque (com um pulinho e um brilho) na hora em que ela fala, e o giro é acertado pela fala: a
   palavra falada passa no meio da frente. Perto do corte o anel dá um chicote e cada letra entra atrás da cabeça dela,
   como uma trena recolhendo; tudo some um quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o próprio vídeo dela ("original", embaixo de tudo),
   ela recortada ("voce", que tapa a metade de trás) e os dados do quadro: p._palavras (a fala com os tempos), p._rosto
   (o centro e o tamanho do rosto, quadro a quadro) e p._cabeca (o topo da cabeça, medido no recorte). Sons: as letras
   chegando, o chicote e o anel fechando (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro,
   então a prévia e o vídeo batem).
   params: texto (as palavras do anel; vírgula = um pontinho entre elas), fonte (o motor manda _familia e _peso), cor (as
   letras), destaque (a palavra falada), sons. Só tl.set (um por quadro e por letra, só quando muda) e tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAIUSCULAS = true;        // o anel sai em maiúsculas
  var ROSTO_REF = 400;          // px: a largura de rosto (a do mapa do rosto, com o cabelo dos lados) em que os px abaixo valem
  var RAIO = 1.15;              // o raio do anel, em larguras do rosto (diminui junto com as letras pra caber na tela)
  var LETRA = 0.24;             // a letra na frente do anel, em larguras do rosto (diminui se as letras encostarem)
  var PERTO_LONGE = 1.5;        // a perspectiva: a letra da frente / a de trás
  var INCLINA = [22, 52];       // graus: o menor e o maior quanto se vê o anel de cima
  var LONGE = 0.2;              // a metade de trás passa isso da altura da cabeça abaixo do topo dela
  var QUEIXO = 0.07;            // a metade da frente passa isso (em larguras do rosto) abaixo do queixo
  var ESPALHA = 0.2;            // espalha as letras nas pontas (vistas de lado, um círculo inclinado as juntaria)
  var PONTA_MENOR = 0.2;        // e elas ficam isso menores nas pontas
  var ESPACO = 0.06;            // em: o espaço entre as letras
  var APAGADA = 0.6;            // a força da letra mais ao fundo (a da frente = 1)
  var MARGEM = 40;              // px: as pontas do anel nunca chegam mais perto da borda da tela que isso
  var TOPO = 0.12;              // fração da tela: a área segura do Instagram em cima (a metade de trás nunca sobe dela)
  var ENTRA = {depois: 0.1, dura: 0.5, escalona: 0.18, longe: 2.6, gira: 1.5};
                                // a espiral: começa isso (s) depois do corte, cada letra leva isso (s) pra assentar, a
                                // última começa isso (s) depois da primeira, vindo de tantos raios e tantos radianos atrás
  var GIRO = 3.2;               // s por volta quando a fala não acerta o giro (menos de duas palavras do anel faladas)
  var ATRASO = 0.12;            // s depois de ela começar a palavra, a palavra está no meio da frente
  var RECOLHE = {dura: 0.55, chicote: 4.4, puxa: 0.15};
                                // o fim: o anel começa a recolher isso (s) antes do corte, gira tantos radianos a mais no
                                // chicote, e cada letra leva isso (s) pra entrar atrás da cabeça
  var MESMA_COR = 0.25;         // letra e destaque mais perto que isso no claro = quase a mesma cor
  var APAGA_LETRA = 55;         // %: a força das letras apagadas nesse caso (a palavra falada acende por cima, inteira)
  var ACENDE = {pulo: 1.25, dura: 0.18, brilho: 18};   // a palavra acende: entra desse tamanho e assenta; o brilho (px)
  var SOMBRA = [10, 14, 0.4];   // px no rosto de referência: a sombra das letras da frente (pra baixo, desfoque) e a força
  var BORRA = [20, 0.05, 2.5];  // o rastro das letras rápidas: a partir de tantos px por quadro, px de desfoque por px, no máximo
  var CURTO = 2.2;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30, PI = Math.PI;

  // a largura de cada letra, em em (uma média das letras de título; a posição de cada letra no anel sai daqui)
  var LARG = {I: 0.3, J: 0.48, M: 0.84, W: 0.92, L: 0.55, F: 0.56, E: 0.58, T: 0.6, S: 0.6, Z: 0.6, O: 0.74, Q: 0.74, G: 0.71,
              " ": 0.3, "·": 0.34, "'": 0.24, "-": 0.4};
  function larg(ch) {
    var b = ch.normalize("NFD")[0].toUpperCase();
    return LARG[ch] || LARG[b] || (/[0-9]/.test(b) ? 0.6 : 0.66);
  }
  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$&]/g, ""); }
  // o texto do anel: vírgula vira um pontinho; termina com um, pra dar a volta
  function texto(p) {
    var s = String(p.texto || "").replace(/\s*[,;·•|]\s*/g, " · ").replace(/[^\p{L}\p{N} ·%$&'-]/gu, "").replace(/\s+/g, " ");
    s = s.replace(/^[\s·]+|[\s·]+$/g, "");
    if (MAIUSCULAS) s = s.toUpperCase();
    return s ? s + " · " : "";
  }
  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.3, Math.min(1, duracao / CURTO)), fim = duracao - QD;
    var entra = ENTRA.depois * k;
    return {k: k, entra: entra, recolhe: Math.max(entra + ENTRA.dura * k, fim - RECOLHE.dura * k), fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["anel-palavras"] = function (p, inicio, duracao) {
    if (!texto(p)) return [];
    var T = tempos(duracao);
    return [[inicio + T.entra, "entra.wav"], [inicio + T.recolhe + 0.45 * (T.fim - T.recolhe), "chicote.wav"],
            [inicio + T.fim - 0.07 * T.k, "fecha.wav"]];
  };

  // uma curva que passa pelos pontos sem voltar pra trás (o giro nunca dá ré)
  function curva(xs, ys) {
    var n = xs.length, d = [], m = [], i;
    for (i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]));
    m[0] = d[0]; m[n - 1] = d[n - 2];
    for (i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
    for (i = 0; i < n - 1; i++) {
      if (!d[i]) { m[i] = m[i + 1] = 0; continue; }
      var a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
      if (s > 9) { var q = 3 / Math.sqrt(s); m[i] = q * a * d[i]; m[i + 1] = q * b * d[i]; }
    }
    return function (x) {
      if (x <= xs[0]) return ys[0] + m[0] * (x - xs[0]);
      if (x >= xs[n - 1]) return ys[n - 1] + m[n - 1] * (x - xs[n - 1]);
      var j = 0; while (x > xs[j + 1]) j++;
      var h = xs[j + 1] - xs[j], u = (x - xs[j]) / h, u2 = u * u, u3 = u2 * u;
      return (2 * u3 - 3 * u2 + 1) * ys[j] + (u3 - 2 * u2 + u) * h * m[j] + (3 * u2 - 2 * u3) * ys[j + 1] + (u3 - u2) * h * m[j + 1];
    };
  }
  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) { var n = parseInt(c.slice(1), 16); return (0.2126 * (n >> 16 & 255) + 0.7152 * (n >> 8 & 255) + 0.0722 * (n & 255)) / 255; }

window.EFEITOS["anel-palavras"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (sala) sala.style.opacity = 0;
  if (!orig) return;
  var cheia = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  orig.style.cssText = cheia + "object-fit:cover;";
  el.insertBefore(orig, el.firstChild);                      // o vídeo dela embaixo de tudo: sem emenda nenhuma
  var TX = texto(p), T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  // sem palavras ou sem o rosto no quadro: o vídeo dela como está (sem saber onde está a cabeça, o anel poderia cruzar o rosto)
  if (!TX || !rs.length) { if (voce) voce.style.opacity = 0; return; }

  // a cabeça ao longo do quadro: o centro do rosto, alisado (a média de 0,12 s pra cada lado), em px
  var cab = rs.map(function (r, i) {
    var sx = 0, sy = 0, n = 0;
    rs.forEach(function (o) { if (Math.abs(o[0] - r[0]) <= 0.12) { sx += o[1]; sy += o[2]; n++; } });
    return [r[0] - inicio, sx / n * W, sy / n * H];
  });
  function cabeca(t) {
    var j = 0; while (j + 1 < cab.length && cab[j + 1][0] <= t) j++;
    var a = cab[j], b = cab[Math.min(j + 1, cab.length - 1)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
  }
  function mediana(v) { v = v.slice().sort(function (a, b) { return a - b; }); return v[v.length >> 1]; }
  var fw = mediana(rs.map(function (r) { return 2 * r[3] * W; })), ry = mediana(rs.map(function (r) { return r[4] * H; }));
  var cyM = mediana(cab.map(function (c) { return c[2]; })), K = fw / ROSTO_REF;
  var cxs = cab.map(function (c) { return c[1]; });

  // as letras: a posição de cada uma ao longo do texto (em), e as palavras
  var chars = Array.from(TX), pos = [], S = 0;
  chars.forEach(function (ch) { var a = larg(ch); pos.push(S + a / 2); S += a + ESPACO; });
  var letras = [];
  chars.forEach(function (ch, i) { if (ch !== " ") letras.push({i: i, ch: ch, sp: pos[i]}); });
  var N = letras.length;

  // o tamanho: o raio pelo rosto; a letra pelo rosto, mas sem encostar na vizinha na frente do anel (onde o espalhar
  // das pontas aperta as letras); as pontas dentro da tela
  var NF = PERTO_LONGE, pn = (NF + 1) / 2, pl = (NF + 1) / (2 * NF);
  var R = RAIO * fw, F = Math.min(LETRA * fw, R * pn * (1 - 2 * ESPALHA) * 2 * PI / S);
  var espaco = Math.min(Math.min.apply(null, cxs) - MARGEM, W - MARGEM - Math.max.apply(null, cxs));
  if (R + 0.35 * F > espaco) { var c = Math.max(0.3, espaco / (R + 0.35 * F)); R *= c; F *= c; }
  // a inclinação: a frente logo abaixo do queixo, a parte de trás atrás do alto da cabeça (medido no recorte)
  var queixo = ry, topo = p._cabeca > 0 ? p._cabeca * H - cyM : -ry;
  var vao = (queixo + QUEIXO * fw + 0.42 * F) - (topo + LONGE * (queixo - topo));
  var tilt = Math.asin(Math.max(0, Math.min(1, vao / (R * (pn + pl)))));
  tilt = Math.max(INCLINA[0] * PI / 180, Math.min(INCLINA[1] * PI / 180, tilt));
  var st = Math.sin(tilt), ct = Math.cos(tilt), f = R * ct * (NF + 1) / (NF - 1);
  var cyOff = queixo + QUEIXO * fw + 0.42 * F - R * st * pn;
  function warp(a) { return a + ESPALHA * Math.sin(2 * a); }
  function ponto(phi, rr) {                                 // um ponto do anel, em px a partir do centro dele
    var d = Math.sin(phi), q = f / (f - rr * ct * d);
    return {x: rr * Math.cos(phi) * q, y: rr * st * d * q, s: q / pn * (1 - PONTA_MENOR * Math.pow(Math.abs(Math.cos(phi)), 3)), d: d};
  }
  // nada no rosto: se uma letra da frente encostaria no rosto (o oval do mapa do rosto), o anel desce até não encostar
  for (var tent = 0; tent < 80; tent++) {
    var toca = false;
    for (var a = 0; a <= PI; a += 0.04) {
      var o = ponto(a, R), hw = 0.42 * F * o.s;
      var ex = Math.max(Math.abs(o.x) - hw, 0) / (0.8 * fw / 2), ey = Math.max(Math.abs(o.y + cyOff) - hw, 0) / ry;
      if (ex * ex + ey * ey < 1) { toca = true; break; }
    }
    if (!toca) break;
    cyOff += 4;
  }
  // a parte de trás nunca sobe da área segura
  var farTopo = cyM + cyOff - R * st * pl - 0.42 * F / NF;
  if (farTopo < TOPO * H) cyOff += TOPO * H - farTopo;

  // as palavras do anel que ela fala no quadro (em ordem), e quando cada uma acende; um pedaço (entre pontinhos) apaga
  // quando o próximo acende; o último fica aceso
  var palavras = [], cur = null;
  chars.forEach(function (ch, i) {
    if (ch === " " || ch === "·") { cur = null; return; }
    if (!cur) { cur = {a: i, b: i, item: TX.slice(0, i).split("·").length - 1}; palavras.push(cur); }
    cur.b = i;
  });
  var falas = p._palavras || [], j0 = 0, acesas = [];
  palavras.forEach(function (w) {
    var alvo = sem(TX.slice(w.a, w.b + 1));
    if (!alvo) return;
    for (var j = j0; j < falas.length; j++) {
      if (falas[j][1] >= T.recolhe + 0.15 * k) break;          // a que ela fala já no chicote ainda acende
      if (sem(falas[j][0]) === alvo) { w.t = Math.max(T.entra + 0.15 * k, falas[j][1]); acesas.push(w); j0 = j + 1; return; }
    }
  });
  acesas.forEach(function (w, n) {
    var prox = acesas.slice(n + 1).filter(function (o) { return o.item !== w.item; })[0];
    w.apaga = prox ? prox.t : null;
  });

  // o giro: cada pedaço passa no meio da frente quando ela fala a primeira palavra dele (com duas palavras ou mais
  // acesas em pedaços diferentes); senão, cada palavra; com menos de duas, um giro constante
  function chaves(lista) {
    var kt = [], kth = [];
    lista.forEach(function (w) {
      var t = w.t + ATRASO * k, th = PI / 2 + 2 * PI * (pos[w.a] + pos[w.b]) / 2 / S;
      if (kt.length && t - kt[kt.length - 1] < 0.25) return;           // muito juntas: fica a primeira
      while (kth.length && th <= kth[kth.length - 1]) th += 2 * PI;
      kt.push(t); kth.push(th);
    });
    return {kt: kt, kth: kth};
  }
  var porItem = [], vistos = {};
  acesas.forEach(function (w) {
    if (vistos[w.item]) return;
    vistos[w.item] = 1;
    var mesmos = acesas.filter(function (o) { return o.item === w.item; });
    porItem.push({t: w.t, a: w.a, b: mesmos[mesmos.length - 1].b});
  });
  var C = chaves(porItem.length >= 2 ? porItem : acesas), kt = C.kt, kth = C.kth, uma = 2 * PI / GIRO;
  if (kt.length < 2) {
    var t0 = kt.length ? kt[0] : 0, th0 = kth.length ? kth[0] : PI / 2 + 2 * PI * 0.25;
    kt = [t0 - 1, t0, t0 + 1]; kth = [th0 - uma, th0, th0 + uma];
  } else {
    var s0 = Math.max(uma, (kth[1] - kth[0]) / (kt[1] - kt[0])), s1 = Math.max(uma, (kth[kth.length - 1] - kth[kth.length - 2]) / (kt[kt.length - 1] - kt[kt.length - 2]));
    kt = [kt[0] - 1].concat(kt, [kt[kt.length - 1] + 1]); kth = [kth[0] - s0].concat(kth, [kth[kth.length - 1] + s1]);
  }
  var giro = curva(kt, kth), R0 = T.recolhe, R1 = T.fim;
  function theta(t) {
    var v = giro(t);
    if (t > R0) { var u = Math.min(1, (t - R0) / (R1 - R0)); v += RECOLHE.chicote * u * u * u; }   // o chicote: a última palavra ainda se lê um instante
    return v;
  }
  // o recolher: cada letra corre pela frente até sair dela e então entra atrás da cabeça; nunca dá outra volta, então
  // a frente esvazia de um lado só e nada cruza o rosto
  var puxa = RECOLHE.puxa * k;
  letras.forEach(function (L) {
    var t = R0 + 0.07 * k;
    while (t < R1 - puxa && Math.sin(warp(theta(t) - 2 * PI * L.sp / S)) >= 0.3) t += 1 / 240;
    L.tc = Math.min(t, R1 - puxa);
    L.phc = warp(theta(L.tc) - 2 * PI * L.sp / S);
  });

  function pose(gi, t) {                                     // x, y, tamanho, força e lado (frente ou trás) da letra gi
    var L = letras[gi], base = theta(t) - 2 * PI * L.sp / S;
    var tau = Math.max(0, Math.min(1, (t - (T.entra + gi / N * ENTRA.escalona * k)) / (ENTRA.dura * k))), e = 1 - Math.pow(1 - tau, 3);
    var rho = 1 + (ENTRA.longe - 1) * (1 - e), op = Math.min(1, tau / 0.12), phi = warp(base - ENTRA.gira * (1 - e));
    var puxada = t >= L.tc, aperta = t > R0 ? 1 - 0.07 * Math.min(1, (t - R0) / (R1 - R0)) : 1;
    if (puxada) {
      phi = L.phc;
      var cc = Math.min(1, (t - L.tc) / puxa);
      rho *= 1 - 0.86 * cc * cc;
      op *= 1 - cc;                                         // some enquanto entra atrás da cabeça (sem bolo de letras na ponta)
    }
    var o = ponto(phi, R * rho * aperta), h = cabeca(t);
    return {x: h[0] + o.x, y: h[1] + cyOff + o.y, s: o.s, op: op * (APAGADA + (1 - APAGADA) * (o.d + 1) / 2), frente: o.d >= 0 && !puxada};
  }

  // as letras: duas cópias de cada (a de trás, entre o vídeo e ela; a da frente, por cima dela), cada uma com a letra
  // na cor e a letra acesa por cima
  var cor = hex(p.cor, "#FFFFFF"), dest = hex(p.destaque, "#FFFFFF");
  // letra e palavra acesa quase da mesma cor (destaque branco com letras claras): as letras apagadas ficam meio
  // transparentes, pra palavra falada acender de verdade
  var base = Math.abs(luz(cor) - luz(dest)) < MESMA_COR ? "color-mix(in srgb, " + cor + " " + APAGA_LETRA + "%, transparent)" : cor;
  var fam = p._familia ? '"' + p._familia + '", sans-serif' : "sans-serif", peso = p._peso || 700;
  var tras = doc.createElement("div"); tras.style.cssText = cheia + "pointer-events:none"; el.appendChild(tras);
  if (voce) { voce.style.cssText = cheia + "object-fit:cover;"; el.appendChild(voce); }
  var frente = doc.createElement("div"); frente.style.cssText = cheia + "pointer-events:none"; el.appendChild(frente);
  var bw = 1.4 * F, bh = 1.3 * F;
  var sombra = "0 " + (SOMBRA[0] * K).toFixed(1) + "px " + (SOMBRA[1] * K).toFixed(1) + "px rgba(0,0,0," + SOMBRA[2] + ")";
  var brilho = "0 0 " + (ACENDE.brilho * K).toFixed(1) + "px color-mix(in srgb, " + dest + " 60%, transparent)";
  function letra(pai, ch, na_frente) {
    var d = doc.createElement("div");
    d.style.cssText = "position:absolute;left:0;top:0;width:" + bw.toFixed(1) + "px;height:" + bh.toFixed(1) + "px;opacity:0;will-change:transform";
    var css = "position:absolute;left:0;top:0;width:100%;height:100%;text-align:center;line-height:" + bh.toFixed(1) + "px;font-family:" + fam +
              ";font-weight:" + peso + ";font-size:" + F.toFixed(1) + "px;white-space:nowrap;";
    var b = doc.createElement("span"), l = doc.createElement("span");
    b.style.cssText = css + "display:block;color:" + base + ";text-shadow:" + (na_frente ? sombra : "none");
    l.style.cssText = css + "display:block;opacity:0;color:" + dest + ";text-shadow:" + (na_frente ? sombra + ", " : "") + brilho;
    b.textContent = l.textContent = ch;
    d.appendChild(b); d.appendChild(l); pai.appendChild(d);
    return {d: d, b: b, l: l};
  }
  letras.forEach(function (L) { L.el = [letra(tras, L.ch, false), letra(frente, L.ch, true)]; });

  // o movimento, quadro a quadro (só quando muda), com um rastro de desfoque nas letras rápidas
  var nq = Math.round(duracao * 30);
  letras.forEach(function (L, gi) {
    var antes = [null, null];
    for (var q = 0; q <= nq; q++) {
      var t = q / 30, P = pose(gi, t), A = pose(gi, t - QD / 4), B = pose(gi, t + QD / 4);
      var vel = 2 * Math.hypot(B.x - A.x, B.y - A.y), bl = Math.min(BORRA[2], Math.max(0, vel - BORRA[0]) * BORRA[1]) * K;
      [0, 1].forEach(function (lado) {
        var vis = P.op > 0.004 && (lado === 1) === P.frente;
        var v = vis ? {x: +(P.x - bw / 2).toFixed(1), y: +(P.y - bh / 2).toFixed(1), scale: +P.s.toFixed(3), opacity: +P.op.toFixed(3),
                       filter: "blur(" + (Math.round(bl * 2) / 2) + "px)"}
                    : {opacity: 0};
        var a = antes[lado];
        if (!a && !vis) return;                              // invisível desde o começo: nada a fazer
        if (a && !vis && a.opacity === 0) return;
        if (a && vis && a.x === v.x && a.y === v.y && a.scale === v.scale && a.opacity === v.opacity && a.filter === v.filter) return;
        tl.set(L.el[lado].d, v, at(t));
        antes[lado] = v;
      });
    }
  });
  // a palavra falada acende (um pulinho e um brilho na cor de destaque); apaga quando o próximo pedaço acende
  acesas.forEach(function (w) {
    letras.forEach(function (L) {
      if (L.i < w.a || L.i > w.b) return;
      L.el.forEach(function (c) {
        tl.fromTo(c.l, {opacity: 0, scale: ACENDE.pulo}, {opacity: 1, scale: 1, duration: ACENDE.dura * k, ease: "back.out(2)", immediateRender: false}, at(w.t));
        tl.fromTo(c.b, {opacity: 1}, {opacity: 0, duration: 0.08 * k, ease: "none", immediateRender: false}, at(w.t));
        if (w.apaga !== null) {
          tl.to(c.l, {opacity: 0, duration: 0.12 * k, ease: "power1.out"}, at(w.apaga));
          tl.to(c.b, {opacity: 1, duration: 0.12 * k, ease: "power1.out"}, at(w.apaga));
        }
      });
    });
  });
};
})();
