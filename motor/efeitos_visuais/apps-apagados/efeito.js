/* Apps apagados (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). Pro
   "sem isso, sem aquilo, nada": um painel claro, como a tela do celular, pousa no espaço livre com uma fileira de até 4
   apps com o nome embaixo. Entra no modo de editar: "EDITANDO" e a conta ("4 apps") aparecem, cada app ganha o botão
   de apagar e treme no seu ritmo. Um a um, o botão leva o toque (acende na cor de apagar), o app some dentro dele, a
   conta desce e a fileira se fecha e fica no meio. No fim os que sobraram dão um pulinho e despencam pra fora do painel
   (somem na beirada dele, nunca passam pelo rosto), a conta vira 0, a palavra do fim sobe no lugar e o painel sai um
   quadro antes do corte.
   Os desenhos dos apps são feitos aqui (formas simples, nenhuma marca): o desenho sai do nome que ela escreve (notas,
   edição, ajustes, arquivos, pesquisar…); nome sem desenho vira a inicial grande. O lugar é a caixa que o editor dá
   (acima da cabeça; sem espaço ali, embaixo do queixo) e tudo diminui junto pra caber; com pouca altura, os nomes
   saem e o painel fica só com os apps.
   Sons: chega, apaga (um por app apagado), cai e palavra (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela
   duração do quadro, a mesma conta do desenho).
   params: texto (os apps, separados por vírgula), unidade (o que a conta conta), palavra (a do fim; vazia = sem
   palavra), fonte (o motor manda _familia, _peso e _faixa), cor (os apps), fundo (o painel), destaque (o apagar), sons.
   Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAX = 4;                  // quantos apps no máximo
  var VAGA = 200;               // px: a largura de cada app na fileira (no tamanho cheio)
  var APP = 168;                // px: o lado do app
  var RAIO = 38;                // px: o canto do app
  var BEIRA = 40;               // px: a margem dos lados do painel
  var PAINEL = {min: 640, alto: 330, raio: 44};      // px: a largura mínima, a altura e o canto do painel
  var TOPO = 76;                // px: onde a fileira começa no painel (em cima ficam "EDITANDO" e a conta)
  var ROTULO = {letra: 28, topo: 24};                // px: "EDITANDO" e a conta (tamanho e distância do topo)
  var NOME = {topo: 182, letra: 31, alt: 40};        // px: o nome embaixo do app (na fileira)
  var COMPACTO = {abaixo: 0.6, topo: 62, rotulo: 30, alto: 254};  // painel sem os nomes quando ele diminuiria mais que "abaixo"
  var BOTAO = 46;               // px: o botão de apagar (no canto de cima, à esquerda do app)
  var PALAVRA = 132;            // px: a palavra do fim no tamanho cheio (menor quando é comprida)
  var MENOR = 0.38;             // o efeito nunca diminui mais que isso
  var TREME = 2.4, PASSO = 0.1; // graus e s: o tremor do modo de editar (cada app no seu ritmo)
  var RITMO = [0, 0.033, 0.017, 0.05];               // s: o atraso do tremor de cada app
  var QUEDA_GIRO = [-22, 18, -14, 20], QUEDA_X = [-30, 40, -20, 30];  // graus e px: o giro e o desvio de cada um ao cair
  var EDITA = 0.3;              // s depois do corte: o modo de editar começa
  var APAGA = 0.7;              // s depois do corte: o 1º app é apagado
  var ENTRE = 0.45;             // s entre dois apps apagados
  var SEGURA = 0.4;             // s: depois do último apagado, os que sobraram ainda tremem
  var PULINHO = 0.08, QUEDA = 0.36, ESCADA = 0.04;  // s: o pulinho, a queda e o intervalo entre um app e outro caindo
  var SOBE = 0.3;               // s depois do começo da queda: a palavra sobe (com os apps quase fora)
  var SUBIDA = 0.26;            // s: a palavra subindo
  var FICA = 0.5;               // s: a palavra fica no mínimo isso na tela
  var SAI = 0.16;               // s: o painel sai (sumido 1 quadro antes do corte)
  var W = 1080, QD = 1 / 30;
  var ESCURO = "#141414", CLARO = "#FFFFFF";

  // os desenhos dos apps (numa caixa de 100, em formas cheias; {T} = a tinta, {A} = o detalhe, {F} = o fundo do app)
  var DESENHOS = {
    notas: '<rect x="24" y="16" width="52" height="68" rx="9" fill="{T}"/><path d="M35 36 H65 M35 50 H65 M35 64 H54" stroke="{F}" stroke-width="6" stroke-linecap="round"/>' +
           '<path d="M60 16 H67 a9 9 0 0 1 9 9 V32 Z" fill="{A}"/>',
    video: '<rect x="14" y="27" width="72" height="50" rx="12" fill="{T}"/><path d="M43 41 L61 52 L43 63 Z" fill="{F}"/><circle cx="76" cy="21" r="7" fill="{A}"/>',
    ajustes: '<rect x="18" y="22" width="64" height="24" rx="12" fill="{A}"/><circle cx="70" cy="34" r="8.5" fill="{F}"/>' +
             '<rect x="21" y="57" width="58" height="22" rx="11" fill="none" stroke="{T}" stroke-width="6"/><circle cx="33" cy="68" r="6.5" fill="{T}"/>',
    pasta: '<path d="M16 32 a7 7 0 0 1 7 -7 H41 L49 33 H77 a7 7 0 0 1 7 7 V72 a7 7 0 0 1 -7 7 H23 a7 7 0 0 1 -7 -7 Z" fill="{T}"/>' +
           '<rect x="16" y="42" width="68" height="6" fill="{A}"/>',
    ideia: '<path d="M50 14 C35 14 25 25 25 39 C25 48 30 54 35 59 C38 62 40 66 40 70 H60 C60 66 62 62 65 59 C70 54 75 48 75 39 C75 25 65 14 50 14 Z" fill="{T}"/>' +
           '<rect x="40" y="74" width="20" height="6" rx="3" fill="{A}"/><rect x="44" y="83" width="12" height="5" rx="2.5" fill="{A}"/>' +
           '<path d="M43 44 L50 52 L57 44" fill="none" stroke="{F}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
    lupa: '<circle cx="44" cy="44" r="21" fill="none" stroke="{T}" stroke-width="9"/><circle cx="44" cy="44" r="9" fill="{A}"/>' +
          '<path d="M60 60 L79 79" stroke="{T}" stroke-width="12" stroke-linecap="round"/>',
    lapis: '<g transform="rotate(40 50 50)"><rect x="41" y="12" width="18" height="56" rx="3" fill="{T}"/><rect x="41" y="12" width="18" height="11" rx="3" fill="{A}"/>' +
           '<path d="M41 68 H59 L50 86 Z" fill="{T}"/><path d="M46.5 79 H53.5 L50 86 Z" fill="{A}"/></g>',
    certo: '<rect x="18" y="18" width="64" height="64" rx="16" fill="{T}"/><path d="M33 51 L45 63 L68 37" fill="none" stroke="{F}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>',
    balao: '<path d="M18 27 a9 9 0 0 1 9 -9 H73 a9 9 0 0 1 9 9 V57 a9 9 0 0 1 -9 9 H45 L29 80 V66 H27 a9 9 0 0 1 -9 -9 Z" fill="{T}"/>' +
           '<circle cx="36" cy="42" r="5" fill="{F}"/><circle cx="50" cy="42" r="5" fill="{F}"/><circle cx="64" cy="42" r="5" fill="{A}"/>',
    agenda: '<rect x="17" y="20" width="66" height="62" rx="11" fill="{T}"/><path d="M17 31 a11 11 0 0 1 11 -11 H72 a11 11 0 0 1 11 11 V38 H17 Z" fill="{A}"/>' +
            '<circle cx="34" cy="53" r="5" fill="{F}"/><circle cx="50" cy="53" r="5" fill="{F}"/><circle cx="66" cy="53" r="5" fill="{F}"/>' +
            '<circle cx="34" cy="68" r="5" fill="{F}"/><circle cx="50" cy="68" r="5" fill="{F}"/>',
    dinheiro: '<circle cx="50" cy="50" r="33" fill="{T}"/><path d="M60 39 C56 33 41 33 41 42 C41 51 60 48 60 58 C60 67 43 67 39 61 M50 27 V73" fill="none" stroke="{F}" stroke-width="7" stroke-linecap="round"/>',
    brilho: '<path d="M44 16 C46 39 52 45 75 47 C52 49 46 55 44 78 C42 55 36 49 13 47 C36 45 42 39 44 16 Z" fill="{T}"/>' +
            '<path d="M76 12 C77 20 79 22 87 23 C79 24 77 26 76 34 C75 26 73 24 65 23 C73 22 75 20 76 12 Z" fill="{A}"/>'
  };
  // a palavra do nome que puxa cada desenho (o começo de uma palavra do nome, sem acento; a 1ª lista que bate vence)
  var PUXA = [
    ["notas", ["nota", "anot", "bloco", "rascunho"]],
    ["video", ["video", "edi", "reels", "grav", "corte", "filme", "youtube", "aula"]],
    ["ajustes", ["ajust", "config", "filtro", "preset", "cor", "cores"]],
    ["pasta", ["arquiv", "pasta", "document", "drive", "nuvem", "backup"]],
    ["ideia", ["pens", "ideia", "criativ", "brainstorm", "inspira"]],
    ["lupa", ["pesquis", "busca", "procur", "google", "referenc"]],
    ["lapis", ["escrev", "roteiro", "texto", "legenda", "copy", "post", "redac"]],
    ["certo", ["escolh", "decid", "decis", "tarefa", "lista", "meta", "rotina", "checklist", "organiz", "plan"]],
    ["balao", ["mensag", "chat", "direct", "whats", "email", "e-mail", "dm", "coment", "zap", "inbox"]],
    ["agenda", ["agenda", "calend", "prazo", "reuni", "data", "semana", "dia", "hora", "horario"]],
    ["dinheiro", ["dinheiro", "receita", "vend", "preco", "pag", "lucro", "financ", "r$", "grana", "custo", "boleto"]],
    ["brilho", ["ia", "ai", "gpt", "prompt", "robo", "automa", "inteligencia"]]
  ];

  function limpo(v, d) { return String(v == null ? d : v).replace(/\s+/g, " ").trim(); }
  function semAcento(s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function nomesDe(p) {
    return limpo(p.texto, "Notas, Edição, Ajustes, Arquivos").split(/[,;\n]+/).map(function (x) { return x.trim(); })
      .filter(Boolean).slice(0, MAX);
  }
  function desenhoDe(nome) {
    var ps = semAcento(nome).split(/[^a-z0-9$-]+/).filter(Boolean);
    for (var i = 0; i < PUXA.length; i++)
      for (var j = 0; j < PUXA[i][1].length; j++) {
        var k = PUXA[i][1][j], curta = k.length <= 3;   // palavra curta ("ia", "dm", "edi") só vale inteira ou no começo
        if (ps.some(function (w) { return curta ? (w === k || (k.length === 3 && w.indexOf(k) === 0)) : w.indexOf(k) === 0; })) return PUXA[i][0];
      }
    return "";
  }
  // quais apps levam o toque de apagar (os do meio; com 2, o da direita; com 1, ele) e quais sobram pra cair no fim
  function papeis(n) {
    var apaga = [], cai = [];
    for (var i = 0; i < n; i++) {
      var meio = n >= 3 ? (i > 0 && i < n - 1) : (n === 2 ? i === 1 : true);
      (meio ? apaga : cai).push(i);
    }
    return {apaga: apaga, cai: cai};
  }

  // os tempos: a mesma conta pro desenho e pros sons; quadro curto encolhe tudo junto (nunca corta no meio), quadro
  // longo espaça os apagados e a palavra fica mais tempo
  function tempos(n, comPalavra, duracao) {
    var R = papeis(n), nd = R.apaga.length, nc = R.cai.length;
    var tomb = PULINHO + QUEDA + ESCADA * Math.max(0, nc - 1);
    var fim = comPalavra ? (nc ? SOBE : 0.35) + SUBIDA + FICA + SAI : (nc ? tomb + 0.25 : 0.4) + SAI;
    var precisa = APAGA + (nd - 1) * ENTRE + (nc ? SEGURA : 0) + fim + QD;
    var k = Math.min(1, duracao / precisa), extra = Math.max(0, duracao - precisa);
    var a0 = APAGA + Math.min(0.6, 0.2 * extra), entre = ENTRE + (nd > 1 ? Math.min(0.35, 0.3 * extra / (nd - 1)) : 0);
    var segura = SEGURA + Math.min(0.6, 0.2 * extra);
    var apaga = R.apaga.map(function (_, r) { return (a0 + r * entre) * k; }), ultimo = apaga[nd - 1];
    var cai = nc ? ultimo + segura * k : null;
    if (nc && !comPalavra) cai = Math.max(cai, duracao - QD - (SAI + 0.25 + tomb) * k);
    return {k: k, R: R, edita: EDITA * k, apaga: apaga, cai: cai, sobe: nc ? cai + SOBE * k : ultimo + 0.35 * k,
            sai: duracao - QD - SAI * k};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["apps-apagados"] = function (p, inicio, duracao) {
    var N = nomesDe(p), pal = limpo(p.palavra, ""), s = [];
    if (!N.length) return s;
    var T = tempos(N.length, !!pal, duracao);
    s.push([inicio, "chega.wav"]);
    T.apaga.forEach(function (t) { s.push([inicio + t, "apaga.wav"]); });
    if (T.cai !== null) s.push([inicio + T.cai + PULINHO * T.k, "cai.wav"]);
    if (pal) s.push([inicio + T.sobe, "palavra.wav"]);
    return s;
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

  window.EFEITOS["apps-apagados"] = function (el, p, inicio, duracao, tl) {
    var N = nomesDe(p), n = N.length, pal = limpo(p.palavra, ""), unidade = limpo(p.unidade, "apps");
    if (!n) return;
    var T = tempos(n, !!pal, duracao), k = T.k, R = T.R;
    var cor = hex(p.cor, "#FFFFFF"), fundo = hex(p.fundo, "#FFFFFF"), apagar = hex(p.destaque, "#141414");
    // o botão apagado: escuro; cinza quando o apagar também é escuro (o toque sempre acende numa cor diferente)
    var base = luz(apagar) < 0.03 ? mistura(ESCURO, CLARO, 0.6) : ESCURO;
    var painelClaro = luz(fundo) > 0.4, tinta = painelClaro ? ESCURO : CLARO, apagada = mistura(tinta, fundo, 0.5);
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif";
    var varia = /\d+\s+\d+/.test(String(p._faixa || ""));
    var pG = varia ? 800 : (p._peso || 800), pN = varia ? 650 : (p._peso || 600);

    // o tamanho: tudo diminui junto pra caber na caixa (medida pelo lugar que o editor dá, % da tela de 1080×1920)
    var bw = parseFloat(el.style.width) / 100 * W || 900, bh = parseFloat(el.style.height) / 100 * 1920 || 330;
    var PW = Math.max(PAINEL.min, n * VAGA + 2 * BEIRA);
    var s = Math.min(1, bw / PW, bh / PAINEL.alto), curto = s < COMPACTO.abaixo;
    var topo = curto ? COMPACTO.topo : TOPO, PH = curto ? COMPACTO.alto : PAINEL.alto, rot = curto ? COMPACTO.rotulo : ROTULO.letra;
    if (curto) s = Math.min(1, bw / PW, bh / PH);
    s = Math.max(MENOR, s);
    function v(x) { return Math.round(x * s * 10) / 10; }
    var pw = v(PW), ph = v(PH), ap = v(APP);
    var x0 = Math.round((bw - pw) / 2 * 10) / 10, y0 = Math.max(0, Math.round((bh - ph) / 2 * 10) / 10);
    function lugar(r, m) { return (PW - m * VAGA) / 2 + r * VAGA; }   // a vaga r de uma fileira de m apps, no meio do painel

    function div(css, pai, html) { var d = document.createElement("div"); d.style.cssText = css; if (html) d.innerHTML = html; (pai || el).appendChild(d); return d; }

    // o painel: claro, de canto redondo; o que cai some na beirada dele (nunca desce até o rosto)
    var painel = div("position:absolute;left:" + x0 + "px;top:" + y0 + "px;width:" + pw + "px;height:" + ph + "px;overflow:hidden;opacity:0;" +
      "border-radius:" + v(PAINEL.raio) + "px;background:" + fundo + ";font-family:" + fam + ";transform-origin:" + pw / 2 + "px " + ph / 2 + "px;" +
      "box-shadow:0 " + v(18) + "px " + v(40) + "px rgba(0,0,0,.32), 0 2px 6px rgba(0,0,0,.16);");

    // em cima: "EDITANDO" à esquerda e a conta à direita (o número troca subindo, cada um no seu lugar)
    var rt = v(curto ? 18 : ROTULO.topo), rl = v(rot);
    var modo = div("position:absolute;left:" + v(BEIRA) + "px;top:" + rt + "px;height:" + Math.round(rl * 1.2) + "px;line-height:" + Math.round(rl * 1.2) +
      "px;white-space:nowrap;opacity:0;font-weight:" + pG + ";font-size:" + rl + "px;letter-spacing:.12em;color:" + apagar + ";", painel);
    modo.textContent = "EDITANDO";
    var conta = div("position:absolute;right:" + v(BEIRA) + "px;top:" + rt + "px;height:" + Math.round(rl * 1.2) + "px;line-height:" + Math.round(rl * 1.2) +
      "px;white-space:nowrap;opacity:0;font-weight:" + pN + ";font-size:" + rl + "px;letter-spacing:.04em;color:" + apagada + ";text-align:right;", painel,
      '<span style="position:relative;display:inline-block;width:.75em;height:1em;vertical-align:top;"></span> ');
    conta.appendChild(document.createTextNode(unidade));
    var casa = conta.firstChild, numeros = {};
    for (var c = n; c >= 0; c--) {
      var nd = div("position:absolute;left:0;top:0;width:100%;text-align:center;font-weight:" + pG + ";opacity:" + (c === n ? 1 : 0) + ";" +
        "color:" + (c === 0 ? apagar : tinta) + ";font-variant-numeric:tabular-nums;", casa);
      nd.textContent = String(c);
      numeros[c] = nd;
    }

    // cada app: a vaga (anda na fileira e cai), o tremor, o miolo (some dentro do botão), a placa com o desenho, o botão
    var apps = N.map(function (nome, i) {
      var estilo = i % 3, fundoApp, t, a, borda = "";
      if (estilo === 0) { fundoApp = ESCURO; t = CLARO; a = mistura(cor, CLARO, 0.7); }
      else if (estilo === 1) { fundoApp = cor; t = luz(cor) > 0.45 ? ESCURO : CLARO; a = mistura(t, cor, 0.55); }
      else { fundoApp = mistura(ESCURO, CLARO, 0.07); t = ESCURO; a = cor; borda = "inset 0 0 0 " + v(2) + "px rgba(0,0,0,.07), "; }
      var vaga = div("position:absolute;left:" + v(lugar(i, n)) + "px;top:" + v(topo) + "px;width:" + v(VAGA) + "px;height:" + v(curto ? APP + 20 : NOME.topo + NOME.alt) +
        "px;opacity:0;transform-origin:" + v(VAGA / 2) + "px " + v(APP / 2) + "px;", painel);
      var treme = div("position:absolute;left:" + v((VAGA - APP) / 2) + "px;top:0;width:" + ap + "px;height:" + ap + "px;transform-origin:" + ap / 2 + "px " + ap / 2 + "px;", vaga);
      var bc = BOTAO / 2 - 14;   // o centro do botão, a partir do canto do app
      var miolo = div("position:absolute;left:0;top:0;width:" + ap + "px;height:" + ap + "px;transform-origin:" + v(bc) + "px " + v(bc) + "px;", treme);
      var placa = div("position:absolute;left:0;top:0;width:" + ap + "px;height:" + ap + "px;overflow:hidden;border-radius:" + v(RAIO) + "px;" +
        "background:" + fundoApp + ";box-shadow:" + borda + "0 " + v(6) + "px " + v(14) + "px rgba(0,0,0,.22);", miolo);
      var d = desenhoDe(nome);
      if (d) {
        var g = v(APP * 0.64);
        div("position:absolute;left:" + v(APP * 0.18) + "px;top:" + v(APP * 0.18) + "px;width:" + g + "px;height:" + g + "px;", placa,
          '<svg xmlns="http://www.w3.org/2000/svg" width="' + g + '" height="' + g + '" viewBox="0 0 100 100" style="display:block;overflow:visible;">' +
          DESENHOS[d].replace(/\{T\}/g, t).replace(/\{A\}/g, a).replace(/\{F\}/g, fundoApp) + "</svg>");
      } else {
        var ini = (nome.match(/[0-9A-Za-zÀ-ÿ]/) || ["•"])[0].toUpperCase();
        div("position:absolute;left:0;top:0;width:100%;height:100%;text-align:center;line-height:" + ap + "px;font-weight:" + pG + ";font-size:" + v(APP * 0.5) +
          "px;letter-spacing:-.02em;color:" + t + ";", placa).textContent = ini;
      }
      var bt = v(BOTAO), bb = Math.max(1.5, v(3));
      var botao = div("position:absolute;left:" + v(-14) + "px;top:" + v(-14) + "px;width:" + bt + "px;height:" + bt + "px;transform:scale(0);" +
        "transform-origin:" + bt / 2 + "px " + bt / 2 + "px;", miolo);
      div("position:absolute;left:0;top:0;width:" + bt + "px;height:" + bt + "px;border-radius:50%;box-sizing:border-box;background:" + base +
        ";border:" + bb + "px solid " + fundo + ";", botao);
      var menos = function (pai, c) {   // o tracinho do botão, claro ou escuro pela luz do botão (lê com qualquer cor de apagar)
        div("position:absolute;left:" + v(BOTAO * 0.27) + "px;top:" + v(BOTAO / 2 - 2.5) + "px;width:" + v(BOTAO * 0.46) + "px;height:" + v(5) +
          "px;border-radius:" + v(3) + "px;background:" + c + ";", pai);
      };
      menos(botao, CLARO);
      var aceso = div("position:absolute;left:0;top:0;width:" + bt + "px;height:" + bt + "px;border-radius:50%;box-sizing:border-box;background:" + apagar +
        ";border:" + bb + "px solid " + fundo + ";opacity:0;", botao);
      menos(aceso, luz(apagar) > 0.4 ? ESCURO : CLARO);
      var rotulo = null;
      if (!curto) {
        var tam = Math.min(NOME.letra, (VAGA - 12) / (Math.max(1, nome.length) * 0.56));
        rotulo = div("position:absolute;left:0;top:" + v(NOME.topo) + "px;width:" + v(VAGA) + "px;height:" + v(NOME.alt) + "px;line-height:" + v(NOME.alt) +
          "px;text-align:center;white-space:nowrap;font-weight:" + pN + ";font-size:" + v(tam) + "px;letter-spacing:-.01em;color:" + tinta + ";", vaga);
        rotulo.textContent = nome;
      }
      return {vaga: vaga, treme: treme, miolo: miolo, botao: botao, aceso: aceso, nome: rotulo, x: 0};
    });

    // a palavra do fim: sobe de uma fresta na fileira vazia
    var fresta = null, frase = null, fh = 0;
    if (pal) {
      var meio = curto ? topo + APP / 2 : topo + (NOME.topo + NOME.alt) / 2 - 8;
      var fs = Math.min(v(PALAVRA), (pw - v(2 * BEIRA)) / (Math.max(3, pal.length) * 0.6), v(APP) * 0.82);
      fh = Math.round(fs * 1.25);
      fresta = div("position:absolute;left:0;top:" + Math.round(v(meio) - fh / 2) + "px;width:" + pw + "px;height:" + fh + "px;overflow:hidden;opacity:0;", painel);
      frase = div("position:absolute;left:0;top:0;width:" + pw + "px;height:" + fh + "px;line-height:" + fh + "px;text-align:center;white-space:nowrap;" +
        "font-weight:" + pG + ";font-size:" + Math.round(fs) + "px;letter-spacing:-.02em;color:" + tinta + ";transform-origin:" + pw / 2 + "px " + fh / 2 + "px;", fresta);
      frase.textContent = pal;
    }

    // a chegada: o painel pousa e os apps assentam da esquerda pra direita
    tl.fromTo(painel, {opacity: 0, y: -v(36), scale: 0.94}, {opacity: 1, y: 0, scale: 1, duration: 0.24 * k, ease: "power3.out", immediateRender: false}, inicio);
    apps.forEach(function (o, i) {
      tl.fromTo(o.vaga, {opacity: 0, scale: 0.7, y: v(18)}, {opacity: 1, scale: 1, y: 0, duration: 0.22 * k, ease: "back.out(1.6)", immediateRender: false},
        inicio + (0.04 + 0.03 * i) * k);
    });

    // o modo de editar: "EDITANDO" e a conta entram, os botões pulam e cada app treme no seu ritmo até ir embora
    var te = inicio + T.edita;
    [modo, conta].forEach(function (x) {
      tl.fromTo(x, {opacity: 0, y: -v(8)}, {opacity: 1, y: 0, duration: 0.16 * k, ease: "power3.out", immediateRender: false}, te);
    });
    apps.forEach(function (o, i) {
      tl.fromTo(o.botao, {scale: 0}, {scale: 1, duration: 0.2 * k, ease: "back.out(2.2)", immediateRender: false}, te + 0.03 * i * k);
    });
    var quando = {};   // o segundo (do quadro) em que cada app sai: apagado ou caindo
    R.apaga.forEach(function (i, r) { quando[i] = T.apaga[r] + 0.3 * k; });
    R.cai.forEach(function (i) { quando[i] = T.cai + 0.1 * k; });
    apps.forEach(function (o, i) {     // um tween que vai e volta (nunca um por batida)
      var t0 = T.edita + RITMO[i % 4], vezes = Math.floor((quando[i] - t0) / PASSO), r = (i % 2 ? 1 : -1) * TREME;
      if (vezes < 1) return;
      tl.fromTo(o.treme, {rotation: 0}, {rotation: r, duration: PASSO, ease: "sine.inOut", immediateRender: false}, inicio + t0);
      if (vezes > 1) tl.fromTo(o.treme, {rotation: r}, {rotation: -r, duration: PASSO, ease: "sine.inOut", repeat: vezes - 2, yoyo: true,
        immediateRender: false}, inicio + t0 + PASSO);
    });

    // a conta: o número de agora sobe e some, o novo sobe de baixo
    var atual = n;
    function conta_desce(para, t) {
      if (para === atual) return;
      tl.fromTo(numeros[atual], {opacity: 1, y: 0}, {opacity: 0, y: -v(10), duration: 0.12 * k, ease: "power2.in", immediateRender: false}, t);
      tl.fromTo(numeros[para], {opacity: 0, y: v(10)}, {opacity: 1, y: 0, duration: 0.14 * k, ease: "power3.out", immediateRender: false}, t + 0.04 * k);
      atual = para;
    }

    // apagar: o botão leva o toque e acende, o app some dentro dele, a conta desce e a fileira se fecha no meio
    var vivos = apps.map(function (_, i) { return i; });
    R.apaga.forEach(function (i, r) {
      var o = apps[i], t = inicio + T.apaga[r];
      tl.fromTo(o.aceso, {opacity: 0}, {opacity: 1, duration: 0.06 * k, ease: "none", immediateRender: false}, t);
      tl.fromTo(o.botao, {scale: 1}, {scale: 1.32, duration: 0.07 * k, ease: "power2.out", immediateRender: false}, t + 0.01 * k);
      tl.fromTo(o.botao, {scale: 1.32}, {scale: 1, duration: 0.08 * k, ease: "power2.in", immediateRender: false}, t + 0.08 * k);
      tl.fromTo(o.miolo, {scale: 1}, {scale: 0, duration: 0.2 * k, ease: "back.in(1.7)", immediateRender: false}, t + 0.09 * k);
      if (o.nome) tl.fromTo(o.nome, {opacity: 1, y: 0}, {opacity: 0, y: -v(6), duration: 0.12 * k, ease: "power2.in", immediateRender: false}, t + 0.11 * k);
      conta_desce(n - r - 1, t + 0.25 * k);
      vivos = vivos.filter(function (j) { return j !== i; });
      vivos.forEach(function (j, q) {
        var nx = lugar(q, vivos.length) - lugar(j, n);
        if (nx === apps[j].x) return;
        tl.fromTo(apps[j].vaga, {x: v(apps[j].x)}, {x: v(nx), duration: 0.22 * k, ease: "power3.inOut", immediateRender: false}, t + (0.14 + 0.02 * q) * k);
        apps[j].x = nx;
      });
    });

    // a queda: os que sobraram dão um pulinho e despencam, cada um com o seu giro; somem na beirada do painel
    if (T.cai !== null) {
      var nc = R.cai.length, desce = v(PH - topo + 60);
      R.cai.forEach(function (i, q) {
        var o = apps[i], t = inicio + T.cai + (q - (nc - 1) / 2) * ESCADA * k;
        tl.fromTo(o.vaga, {y: 0}, {y: -v(24), duration: PULINHO * k, ease: "power2.out", immediateRender: false}, t);
        tl.fromTo(o.vaga, {y: -v(24), x: v(o.x), rotation: 0}, {y: desce, x: v(o.x + QUEDA_X[q % 4]), rotation: QUEDA_GIRO[q % 4], duration: QUEDA * k,
          ease: "power2.in", immediateRender: false}, t + PULINHO * k);
        tl.fromTo(o.vaga, {opacity: 1}, {opacity: 0, duration: 0.1 * k, ease: "none", immediateRender: false}, t + (PULINHO + QUEDA - 0.1) * k);
      });
      conta_desce(0, inicio + T.cai + 0.14 * k);
    }

    // a palavra sobe na fileira vazia e cresce de leve
    if (frase) {
      var ts = inicio + T.sobe;
      tl.fromTo(fresta, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, ts);
      tl.fromTo(frase, {y: fh}, {y: 0, duration: SUBIDA * k, ease: "power3.out", immediateRender: false}, ts);
      tl.fromTo(frase, {scale: 1}, {scale: 1.04, duration: Math.max(QD, T.sai - T.sobe - SUBIDA * k), ease: "sine.out", immediateRender: false}, ts + SUBIDA * k);
    }

    // a saída: o painel sobe de leve e some, sumido 1 quadro antes do corte
    tl.fromTo(painel, {opacity: 1, y: 0, scale: 1}, {opacity: 0, y: -v(24), scale: 0.96, duration: SAI * k, ease: "power2.in", immediateRender: false}, inicio + T.sai);
  };
})();
