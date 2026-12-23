/* Direito Fácil IA — chat com IA jurídica
   IA: Cloudflare Worker chat-ia (modo "livre", Gemini com reserva)
   Base de conteúdo: índice de artigos do site advocaciamelofranco.com.br */
(function () {
  var URL_WORKER = 'https://chat-ia.advocaciamelofranco.workers.dev';
  var URL_INDICE = 'https://advocaciamelofranco.com.br/assets/busca.json';
  var SITE = 'https://advocaciamelofranco.com.br';
  var WA = '5508005510109';
  var CONVERSAO_ADS = 'AW-715325398/EM_1CND57eIcENb_i9UC';

  /* ---------- rastreamento do WhatsApp ---------- */
  function registrarWhatsApp(origem) {
    try { gtag('event', 'clique_whatsapp', { origem: origem, pagina: location.pathname }); } catch (e) {}
    try { gtag('event', 'conversion', { send_to: CONVERSAO_ADS }); } catch (e) {}
    try { fbq('track', 'Contact'); } catch (e) {}
  }
  document.querySelectorAll('.js-wa').forEach(function (a) {
    a.addEventListener('click', function () { registrarWhatsApp('direito_facil_ia'); });
  });

  var raiz = document.querySelector('.js-chat');
  if (!raiz) return;
  var msgs = raiz.querySelector('.chat-msgs');
  var form = raiz.querySelector('.chat-form');
  var campo = raiz.querySelector('.chat-campo');
  var botao = raiz.querySelector('.chat-enviar');
  var sugestoes = raiz.querySelector('.chat-sugestoes');
  var btnNova = document.querySelector('.janela-nova');
  var boasVindas = msgs.innerHTML;
  var janela = raiz.closest('.janela');

  /* ---------- busca nos artigos do site ---------- */
  var STOP = ('a o e de da do das dos em no na nos nas um uma uns umas para pra por com sem que qual quais quando como ' +
    'onde se ao aos as os ou mas mais muito meu minha meus minhas seu sua seus suas eu ele ela eles elas voce isso ' +
    'esse essa este esta ter tem tenho posso pode podem foi ser sou estou esta estao ja nao sim sobre ate apos entre ' +
    'quero preciso gostaria saber direito direitos').split(' ');
  var SINONIMOS = {
    demitido: 'demissao rescisao', demitida: 'demissao rescisao', mandado: 'demissao', preso: 'prisao flagrante',
    presa: 'prisao flagrante', cadeia: 'prisao pena', serasa: 'spc nome negativado', nome: 'serasa spc',
    inss: 'beneficio previdencia', aposentadoria: 'aposentado inss', pensao: 'alimenticia alimentos',
    divorcio: 'separacao', golpe: 'fraude pix', pix: 'golpe', voo: 'aereo companhia', loja: 'consumidor compra',
    salario: 'pagamento', ferias: 'recesso', gravida: 'gestante', bafometro: 'lei seca', loas: 'bpc'
  };
  function norm(t) {
    return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }
  function raizPalavra(p) { return p.length > 5 ? p.slice(0, p.length - 2) : p; }
  function termos(consulta) {
    var base = norm(consulta).split(' ').filter(function (p) { return p.length > 2 && STOP.indexOf(p) < 0; });
    var extra = [];
    base.forEach(function (p) { if (SINONIMOS[p]) extra = extra.concat(SINONIMOS[p].split(' ')); });
    var todos = base.concat(extra), vistos = {};
    return todos.map(raizPalavra).filter(function (p) { if (vistos[p]) return false; vistos[p] = 1; return true; })
      .map(function (p, i) { return { r: p, peso: i < base.length ? 1 : 0.4 }; });
  }
  function contar(texto, r) {
    var n = 0, i = texto.indexOf(r);
    while (i >= 0 && n < 8) {
      if (i === 0 || texto.charAt(i - 1) === ' ') n++;
      i = texto.indexOf(r, i + r.length);
    }
    return n;
  }
  var indice = [];
  var carregando = fetch(URL_INDICE).then(function (r) { return r.json(); }).then(function (dados) {
    indice = dados.filter(function (d) { return d.k === 'Resposta' || d.k === 'Artigo'; }).map(function (d) {
      return { d: d, t: ' ' + norm(d.t), ds: ' ' + norm(d.d), a: ' ' + norm(d.a), x: ' ' + norm(d.x) };
    });
  }).catch(function () { indice = []; });

  function buscar(consulta) {
    var ts = termos(consulta);
    if (!ts.length || !indice.length) return [];
    return indice.map(function (it) {
      var s = 0, achou = 0;
      ts.forEach(function (q) {
        var p = 6 * contar(it.t, q.r) + 3 * contar(it.ds, q.r) + 2 * contar(it.a, q.r) + Math.min(contar(it.x, q.r), 5);
        if (p > 0 && q.peso === 1) achou++;
        s += p * q.peso;
      });
      s *= 1 + achou / ts.length;
      return { it: it.d, s: s };
    }).filter(function (r) { return r.s > 6; })
      .sort(function (a, b) { return b.s - a.s; })
      .filter(function (r, i, arr) { return r.s >= arr[0].s * 0.35; })
      .slice(0, 3);
  }

  /* ---------- interface ---------- */
  function el(tag, cls, texto) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texto != null) e.textContent = texto;
    return e;
  }
  function formatar(texto) {
    var esc = texto.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return esc.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/^\s*[\*\-]\s+/gm, '• ')
      .replace(/(^|[^\w*])\*(?!\s)([^*\n]+?)\*(?!\w)/g, '$1<em>$2</em>')
      .replace(/^#{1,4}\s*/gm, '');
  }
  function rolar(e) {
    try { msgs.scrollTo({ top: e ? e.offsetTop - 12 : msgs.scrollHeight, behavior: 'smooth' }); } catch (x) { msgs.scrollTop = msgs.scrollHeight; }
  }
  function linkWa(pergunta) {
    var t = 'Olá! Vim pelo Direito Fácil IA. Minha dúvida: "' + pergunta.slice(0, 200) + '". Gostaria de uma análise do meu caso.';
    return 'https://wa.me/' + WA + '?text=' + encodeURIComponent(t);
  }
  function ajustarAltura() {
    campo.style.height = 'auto';
    campo.style.height = Math.min(campo.scrollHeight, 160) + 'px';
  }

  var historico = [];
  var enviando = false;

  function perguntar(texto) {
    texto = (texto || '').trim();
    if (texto.length < 3 || enviando) return;
    enviando = true;
    botao.disabled = true;
    sugestoes.hidden = true;
    if (janela) janela.classList.add('ativo');
    if (btnNova) btnNova.hidden = false;
    campo.value = '';
    ajustarAltura();

    var eu = el('div', 'msg msg-eu', texto);
    msgs.appendChild(eu);
    var ia = el('div', 'msg msg-ia msg-carregando');
    ia.innerHTML = '<span class="pontos" aria-label="Pensando"><span></span><span></span><span></span></span>';
    msgs.appendChild(ia);
    rolar(eu);
    historico.push({ role: 'user', content: texto });

    carregando.then(function () {
      var res = buscar(texto);
      var fontes = res.map(function (r) { return { t: r.it.t, x: r.it.x || r.it.d }; });
      return fetch(URL_WORKER, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ modo: 'livre', mensagens: historico.slice(-8), fontes: fontes })
      }).then(function (r) { return r.json(); }).then(function (d) {
        var resposta = (d && d.resposta) || 'Não consegui responder agora. Tente de novo em instantes ou fale com o advogado pelo WhatsApp.';
        ia.classList.remove('msg-carregando');
        ia.classList.add('msg-resp');
        ia.innerHTML = formatar(resposta);
        historico.push({ role: 'assistant', content: resposta });

        if (res.length) {
          var box = el('div', 'fontes');
          box.appendChild(el('p', null, 'Leia mais:'));
          res.forEach(function (r) {
            var a = el('a', null, r.it.t);
            var u = r.it.u || '';
            if (u.indexOf('/blog/') === 0) u = '/artigos/' + u.slice(6);
            else if (u.indexOf('/respostas/') !== 0) u = SITE + u;
            a.href = u;
            a.target = '_blank';
            a.rel = 'noopener';
            box.appendChild(a);
          });
          msgs.appendChild(box);
        }
        var acoes = el('div', 'msg-acoes');
        var zap = el('a', null, 'Falar com o advogado sobre isso');
        zap.href = linkWa(texto);
        zap.target = '_blank';
        zap.rel = 'noopener';
        zap.addEventListener('click', function () { registrarWhatsApp('direito_facil_ia_chat'); });
        acoes.appendChild(zap);
        msgs.appendChild(acoes);
        rolar(ia);
      });
    }).catch(function () {
      ia.classList.remove('msg-carregando');
      ia.textContent = 'Tive um problema de conexão. Tente de novo em instantes.';
      historico.pop();
    }).then(function () {
      enviando = false;
      botao.disabled = false;
      campo.placeholder = 'Faça outra pergunta ou peça mais detalhes…';
      try { gtag('event', 'pergunta_ia', { total: historico.length }); } catch (e) {}
    });
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); perguntar(campo.value); });
  campo.addEventListener('input', ajustarAltura);
  campo.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); perguntar(campo.value); }
  });
  raiz.querySelectorAll('.sugestao').forEach(function (b) {
    b.addEventListener('click', function () { perguntar(b.textContent); });
  });
  document.querySelectorAll('.area').forEach(function (b) {
    b.addEventListener('click', function () {
      document.getElementById('chat').scrollIntoView({ behavior: 'smooth', block: 'start' });
      setTimeout(function () { perguntar(b.getAttribute('data-pergunta')); }, 450);
    });
  });
  if (btnNova) btnNova.addEventListener('click', function () {
    if (enviando) return;
    historico = [];
    msgs.innerHTML = boasVindas;
    sugestoes.hidden = false;
    btnNova.hidden = true;
    campo.placeholder = 'Escreva sua dúvida jurídica…';
    campo.focus();
  });

  var q = new URLSearchParams(location.search).get('q');
  if (q) perguntar(q);
})();
