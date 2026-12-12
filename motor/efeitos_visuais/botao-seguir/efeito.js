/* Botão seguir (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   fecho do vídeo: um cartão de perfil sobe logo acima da legenda, embaixo do queixo dela, com a foto, o @ dela e o
   botão Seguir na cor do vídeo. Um toque cai no Seguir: o botão afunda, o "Seguir" sai por cima, o "Seguindo" entra por
   baixo e o certinho se desenha; depois, se ela escreveu, a linha embaixo do @ entra e o @ sobe pra dar lugar. Perto do
   corte o cartão desce e some, um quadro antes do corte.
   Na foto do perfil vai a foto que ela carregou na fileira (campo foto); sem foto, é ela mesma, falando ao vivo (o
   recorte dela do próprio quadro, com o rosto no meio, quadro a quadro), nunca um bonequinho. O cartão fica entre o queixo e a legenda de verdade (que continua
   no quadro); sem espaço ali, embaixo da legenda; e encolhe pra caber, nunca no rosto. Com o lugar "Acima da cabeça"
   (campo lugar), o cartão fica entre a área segura de cima e o topo da cabeça dela.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original"), ela recortada ("voce"),
   p._legenda (onde a legenda fica) e p._rosto (o queixo e a foto). Sons: chega, toque,
   seguindo e linha (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então o toque cai
   num tempo fixo do começo).
   params: texto (o @ dela), linha (o texto embaixo do @; vazio = nenhum), lugar ("Embaixo do queixo", o de fábrica,
   ou "Acima da cabeça"), foto (o endereço da foto do perfil; "" = ela
   ao vivo), fonte (o motor manda _familia e _peso), fundo
   (o cartão; a letra clara ou escura sai sozinha pela cor), destaque (o botão Seguir e o fundo da foto; de fábrica o
   destaque do vídeo), sons. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var CARTAO = {larg: 770, alt: 132, raio: 66};   // px: o cartão no tamanho cheio (encolhe pra caber)
  var FOTO = 92, MARGEM = 20;    // px: a foto do perfil e a margem de dentro
  var ROSTO_NA_FOTO = 0.74;      // fração da foto: a largura do rosto dela lá dentro
  var BOTAO = {larg: 250, alt: 78, letra: 32, margem: 24};   // px: o botão Seguir, a letra dele e a margem da direita
  var LETRA_ARROBA = 40, LETRA_LINHA = 30;   // px: o @ e o texto embaixo dele
  var LINHA_FORCA = 66;          // %: a força da cor do texto embaixo do @ (o resto é o cartão; 100 = a letra do @)
  var SOBE_ARROBA = 19;          // px: o quanto o @ sobe quando a linha entra
  var ROTULOS = ["Seguir", "Seguindo"];      // o botão antes e depois do toque
  var MEIO_X = 497;              // px: o centro do cartão (o meio da área segura dos lados: de 91 a 904)
  var LEG_MEIA = 1.25;           // a meia-altura da legenda, em tamanhos de letra (até duas linhas)
  var VAO = 20;                  // px entre o cartão e a legenda (e entre o cartão e o queixo)
  var BASE = 0.892;              // fração da tela: a área segura de baixo
  var TOPO_SEGURO = 0.12;        // fração da tela: a área segura de cima (o cartão "Acima da cabeça" nunca sobe dela)
  var MENOR = 0.7;               // o cartão encolhe até isso pra caber entre o queixo e a legenda
  var CHEGA = 0.1;               // s depois do começo do quadro: o cartão começa a subir
  var SOBE = 0.32;               // s: a subida do cartão
  var TOQUE = 0.95;              // s depois do começo do quadro: o toque no Seguir
  var LINHA = 0.5;               // s depois do toque: a linha embaixo do @ entra
  var SAI = 0.24;                // s antes do corte: o cartão começa a descer (some um quadro antes do corte)
  var CURTO = 2.2;               // s: quadro mais curto que isso encolhe todos os tempos junto
  var RITMO = 2;                 // o efeito inteiro mais devagar (Amanda, 2026-12-07: "aumentar em 2x a duração desse efeito de
                                 // seguir, está muito rápido"): todo tempo acima vezes isso, até caber no quadro
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = RITMO * Math.min(1, duracao / (CURTO * RITMO)), fim = duracao - QD;
    return {k: k, chega: CHEGA * k, toque: TOQUE * k, linha: (TOQUE + LINHA) * k, sai: fim - SAI * k, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["botao-seguir"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.chega + 0.12 * T.k, "chega.wav"], [inicio + T.toque, "toque.wav"],
                                  [inicio + T.toque + 0.1 * T.k, "seguindo.wav"]];
    if (String((p || {}).linha || "").trim()) s.push([inicio + T.linha, "linha.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function clara(c) { return luz(c) > 0.35; }   // a cor é clara? (pra letra sair escura nela)
  var PERTO = 0.25;              // diferença de luz abaixo disso: o botão sumiria no cartão e vai na cor da letra

window.EFEITOS["botao-seguir"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  if (sala) sala.style.opacity = 0;
  orig.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";

  // as cores: o cartão e o botão (de fábrica o destaque do vídeo); botão com a luz do cartão (os dois brancos, ou ela
  // trocou o cartão depois) vai na cor da letra; a letra dentro de cada um sai preta ou branca pela luz dele
  var L = p._legenda || {};
  var fundo = hex(p.fundo, "#FFFFFF"), dest = hex(p.destaque, "#141414");
  var tinta = clara(fundo) ? "#141414" : "#FFFFFF";
  if (Math.abs(luz(dest) - luz(fundo)) < PERTO) dest = tinta;
  var sobreDest = clara(dest) ? "#141414" : "#FFFFFF";
  var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 700;
  function mix(a, pct) { return "color-mix(in srgb, " + a + " " + pct + "%, transparent)"; }
  var arroba = String(p.texto || "@seu.perfil").trim() || "@seu.perfil", linha = String(p.linha || "").trim();

  // onde fica: logo acima da legenda; sem espaço entre o queixo (o mais baixo do quadro) e ela, embaixo da legenda;
  // sem espaço lá também, encolhe entre o queixo e a legenda
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : 0.5 * H;
  var px = L.px || 56, lc = (L.centro || 0.67) * H, legTopo = lc - LEG_MEIA * px, legBase = lc + LEG_MEIA * px;
  var esc = 1, topo = legTopo - VAO - CARTAO.alt;
  if (topo < queixo + VAO) {
    if (legBase + VAO + CARTAO.alt <= BASE * H) topo = legBase + VAO;
    else {
      esc = Math.max(MENOR, Math.min(1, (legTopo - queixo - 2 * VAO) / CARTAO.alt));
      topo = legTopo - VAO - CARTAO.alt * esc;
    }
  }
  // "Acima da cabeça" (Amanda, 2026-12-11: "mover o efeito para o topo, acima da cabeça"): o cartão fica entre a área
  // segura de cima e o topo da cabeça dela (o mais alto do quadro), encolhendo pra caber; sem espaço nem encolhido, fica
  // no lugar de fábrica, embaixo do queixo
  if (p.lugar === "Acima da cabeça") {
    var topos = rs.map(function (x) { return (x[2] - x[4]) * H; });
    if (p._cabeca > 0) topos.push(p._cabeca * H);
    var cabeca = topos.length ? Math.min.apply(null, topos) : 0.3 * H, livre = cabeca - VAO - TOPO_SEGURO * H;
    if (livre >= CARTAO.alt * MENOR) {
      esc = Math.min(1, livre / CARTAO.alt);
      topo = cabeca - VAO - CARTAO.alt * esc;
    }
  }
  var x0 = MEIO_X - CARTAO.larg / 2;

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function svg(pai, w, h, css) { var s = doc.createElementNS(NS, "svg"); s.setAttribute("width", w); s.setAttribute("height", h); s.setAttribute("viewBox", "0 0 " + w + " " + h); s.style.cssText = css || ""; pai.appendChild(s); return s; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var n in a) e.setAttribute(n, a[n]); pai.appendChild(e); return e; }

  // o cartão: a caixa que sobe (com o encolher), e o cartão em si
  var caixa = div(el, "position:absolute;left:" + x0 + "px;top:" + topo.toFixed(1) + "px;width:" + CARTAO.larg + "px;height:" + CARTAO.alt +
                      "px;transform-origin:50% 0%;transform:scale(" + esc.toFixed(3) + ")");
  var cartao = div(caixa, "position:absolute;left:0;top:0;width:100%;height:100%;opacity:0;transform-origin:50% 50%;border-radius:" + CARTAO.raio +
                          "px;background:" + fundo + ";box-shadow:0 14px 34px rgba(0,0,0,.24), 0 2px 6px rgba(0,0,0,.14), inset 0 0 0 1.5px " + mix(tinta, 10));

  // a foto: a que ela carregou; sem foto, ela mesma falando (o recorte dela do quadro, com o rosto no meio), no destaque
  var fy = (CARTAO.alt - FOTO) / 2;
  var foto = div(cartao, "position:absolute;left:" + fy + "px;top:" + fy + "px;width:" + FOTO + "px;height:" + FOTO + "px;border-radius:50%;overflow:hidden;" +
                         "background:" + dest + ";box-shadow:inset 0 0 0 1.5px " + mix(tinta, 12));
  if (p.foto) {
    var img = doc.createElement("img");
    img.src = p.foto;
    img.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover";
    foto.appendChild(img);
    if (voce) voce.style.opacity = 0;
  } else if (voce && rs.length) {
    voce.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;transform-origin:0 0";
    foto.appendChild(voce);
    var antes = "";
    for (var f = 0; f * QD < duracao; f += 2) {            // a foto segue o rosto dela (o mapa do rosto, a cada 2 quadros)
      var t = f * QD, r = rs[0];
      for (var n = 0; n < rs.length && rs[n][0] <= t; n++) r = rs[n];
      var s = ROSTO_NA_FOTO * FOTO / (2 * r[3] * W), tx = FOTO / 2 - r[1] * W * s, ty = FOTO / 2 - (r[2] + 0.08 * r[4]) * H * s;
      var v = "translate(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px) scale(" + s.toFixed(4) + ")";
      if (v !== antes) { if (f === 0) voce.style.transform = v; else tl.set(voce, {transform: v}, at(t)); antes = v; }
    }
  } else if (voce) voce.style.opacity = 0;

  // o @ e a linha embaixo dele
  var txX = fy + FOTO + 22, btX = CARTAO.larg - BOTAO.margem - BOTAO.larg, cabe = btX - 18 - txX;
  var quem = div(cartao, "position:absolute;left:" + txX + "px;top:0;width:" + cabe + "px;height:" + CARTAO.alt + "px");
  var ar = div(quem, "position:absolute;left:0;top:" + (CARTAO.alt / 2 - 24) + "px;height:48px;white-space:nowrap;font-family:" + fam + ";font-weight:" +
                     Math.max(700, peso) + ";font-size:" + LETRA_ARROBA + "px;line-height:48px;letter-spacing:-.02em;color:" + tinta + ";transform-origin:0% 50%");
  ar.textContent = arroba;
  var li = null;
  if (linha) {
    li = div(quem, "position:absolute;left:0;top:" + (CARTAO.alt / 2 + 4) + "px;height:36px;white-space:nowrap;font-family:" + fam + ";font-weight:500;" +
                   "font-size:" + LETRA_LINHA + "px;line-height:36px;letter-spacing:-.01em;color:" + mix(tinta, LINHA_FORCA) + ";opacity:0;transform-origin:0% 50%");
    li.textContent = linha;
  }

  // o botão: o "Seguir" cheio no destaque por cima; por baixo, o "Seguindo" com o contorno e o certinho
  var bt = div(cartao, "position:absolute;left:" + btX + "px;top:" + (CARTAO.alt - BOTAO.alt) / 2 + "px;width:" + BOTAO.larg + "px;height:" + BOTAO.alt +
                       "px;overflow:hidden;border-radius:" + BOTAO.alt / 2 + "px;background:" + fundo + ";box-shadow:inset 0 0 0 2.5px " + mix(tinta, 70) +
                       ";transform-origin:50% 50%");
  var rot = "position:absolute;left:0;top:0;width:100%;height:100%;display:flex;align-items:center;justify-content:center;gap:8px;white-space:nowrap;" +
            "font-family:" + fam + ";font-weight:" + Math.max(700, peso) + ";font-size:" + BOTAO.letra + "px;line-height:1;letter-spacing:-.015em;";
  var b1 = div(bt, rot + "color:" + tinta + ";opacity:0");
  var ck = svg(b1, 30, 30, "display:block;flex:none");
  var chk = no(ck, "path", {d: "M6 15.5 L12.5 22 L24.5 9", fill: "none", stroke: dest, "stroke-width": 3.8, "stroke-linecap": "round",
                            "stroke-linejoin": "round", pathLength: 1, "stroke-dasharray": 1, "stroke-dashoffset": 1});
  b1.appendChild(doc.createTextNode(ROTULOS[1]));
  var b0 = div(bt, rot + "background:" + dest + ";color:" + sobreDest);
  b0.appendChild(doc.createTextNode(ROTULOS[0]));
  // o dedo: um toque no Seguir
  var dedo = div(cartao, "position:absolute;left:" + (btX + BOTAO.larg / 2 - 46) + "px;top:" + (CARTAO.alt / 2 - 46) + "px;width:92px;height:92px;" +
                         "border-radius:50%;background:" + mix(tinta, 22) + ";box-shadow:0 0 0 2px " + mix(tinta, 55) + ";opacity:0");

  // o @ cabe antes do botão: medido quando o cartão aparece (a fonte já carregou)
  var cv = doc.createElement("canvas"), cx = cv.getContext("2d");
  function encaixe(txt, px, w) { cx.font = w + " " + px + "px " + fam; var m = cx.measureText(txt).width || px * 0.55 * txt.length; return Math.min(1, cabe / m); }
  tl.set(ar, {scale: function () { return encaixe(arroba, LETRA_ARROBA, Math.max(700, peso)); }}, at(Math.max(0, T.chega - QD)));
  if (li) tl.set(li, {scale: function () { return encaixe(linha, LETRA_LINHA, 500); }}, at(Math.max(0, T.chega - QD)));

  // a chegada: o cartão sobe de trás da legenda e pousa
  tl.fromTo(cartao, {opacity: 0}, {opacity: 1, duration: 0.1 * k, ease: "none", immediateRender: false}, at(T.chega));
  tl.fromTo(cartao, {y: 46, scale: 0.96}, {y: 0, scale: 1, duration: SOBE * k, ease: "power3.out", immediateRender: false}, at(T.chega));

  // o toque: o dedo chega e aperta, o botão afunda, o "Seguir" sai por cima, o "Seguindo" entra por baixo, o certinho se desenha
  var tq = at(T.toque);
  tl.fromTo(dedo, {opacity: 0, scale: 1.7}, {opacity: 1, scale: 1, duration: 0.1 * k, ease: "power2.out", immediateRender: false}, tq - 0.1 * k);
  tl.to(dedo, {scale: 0.84, duration: 0.05 * k, ease: "power2.out"}, tq);
  tl.to(dedo, {scale: 1.2, opacity: 0, duration: 0.12 * k, ease: "power2.out"}, tq + 0.07 * k);
  tl.to(bt, {scale: 0.88, duration: 0.067 * k, ease: "power2.in"}, tq);
  tl.to(bt, {scale: 1, duration: 0.26 * k, ease: "back.out(1.8)"}, tq + 0.067 * k);
  tl.to(b0, {yPercent: -100, opacity: 0, duration: 0.18 * k, ease: "power3.in"}, tq + 0.067 * k);
  tl.fromTo(b1, {yPercent: 100, opacity: 0}, {yPercent: 0, opacity: 1, duration: 0.22 * k, ease: "power3.out", immediateRender: false}, tq + 0.1 * k);
  tl.fromTo(chk, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: 0.22 * k, ease: "power2.out", immediateRender: false}, tq + 0.2 * k);

  // a linha embaixo do @: o @ sobe e ela entra
  if (li) {
    tl.to(ar, {y: -SOBE_ARROBA, duration: 0.24 * k, ease: "power3.out"}, at(T.linha - 0.02 * k));
    tl.fromTo(li, {opacity: 0, y: 12}, {opacity: 1, y: 0, duration: 0.24 * k, ease: "power3.out", immediateRender: false}, at(T.linha - 0.02 * k));
  }

  // a saída: o cartão desce pra trás da legenda e some, um quadro antes do corte
  tl.to(cartao, {y: 40, scale: 0.97, opacity: 0, duration: T.fim - T.sai, ease: "power2.in"}, at(T.sai));
};
})();
