#!/usr/bin/env python3
"""Copia os artigos do blog de advocaciamelofranco.com.br para /artigos/ do Direito Fácil IA.

Uso: python3 tools/sincronizar_artigos.py /caminho/para/clone/advocaciamelofranco

Cada página aponta o artigo original como canônico (rel=canonical), para o Google
não tratar as cópias como conteúdo duplicado concorrendo com o site do escritório.
"""
import sys, os, re, glob, html, json, shutil

ORIG = sys.argv[1] if len(sys.argv) > 1 else '../advocaciamelofranco'
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://advocaciamelofranco.com.br'
IA = 'https://ia.advocaciamelofranco.com.br'

idx = open(os.path.join(AQUI, 'index.html'), encoding='utf-8').read()
HEAD_TRACK = idx[idx.index('<!-- Google Analytics 4'):idx.index('<script type="application/ld+json">')]
TOPO = idx[idx.index('<header class="topo">'):idx.index('</header>') + 9]
TOPO = TOPO.replace('href="#', 'href="/#')
TOPO = TOPO.replace('href="/#artigos"', 'href="/artigos/"')
if 'href="/respostas/">Respostas' not in TOPO:
    TOPO = TOPO.replace('<a href="/artigos/">Artigos</a>', '<a href="/artigos/">Artigos</a>\n      <a href="/respostas/">Respostas</a>')
if 'href="/artigos/">Artigos' not in TOPO:
    TOPO = TOPO.replace('<a href="/#faq">FAQ</a>', '<a href="/#faq">FAQ</a>\n      <a href="/artigos/">Artigos</a>')
RODAPE = idx[idx.index('<footer class="rodape">'):idx.index('</footer>') + 9]
JS = re.search(r'<script src="/assets/app\.js[^"]*" defer></script>', idx).group(0)
_a = idx.index('<div class="janela" id="chat">')
_b = idx.index('</p>', idx.index('class="chat-nota"', _a)) + 4
_b = idx.index('</div>', _b) + 6
_b = idx.index('</div>', _b) + 6
JANELA = idx[_a:_b].replace('<div class="janela" id="chat">', '<div class="janela janela-compacta" id="chat">', 1)
BARRA = '<div class="barra-ia">\n      <p class="barra-ia-tit"><span aria-hidden="true">✦</span> Pergunte para a Direito Fácil IA</p>\n      ' + JANELA + '\n    </div>'
CSS = re.search(r'<link rel="stylesheet" href="/assets/style\.css[^"]*">', idx).group(0)

def txt(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', h))).strip()

def esc(s):
    return html.escape(s, quote=True)

def carregar(pasta):
    itens = []
    for p in sorted(glob.glob(os.path.join(ORIG, pasta, '*', 'index.html'))):
        slug = os.path.basename(os.path.dirname(p))
        t = open(p, encoding='utf-8').read()
        if '<article class="artigo">' not in t:
            continue
        titulo_seo = txt(re.search(r'<title>(.*?)</title>', t, re.S).group(1))
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', t).group(1))
        h1 = txt(re.search(r'<h1>(.*?)</h1>', t, re.S).group(1))
        nav = re.search(r'<nav class="eyebrow migalhas"[^>]*>(.*?)</nav>', t, re.S).group(1)
        cat = txt(nav.split('/')[-1])
        m = re.search(r'<time datetime="([^"]+)">([^<]+)</time>', t)
        data, datatxt = m.group(1), m.group(2)
        ml = re.search(r'·\s*(\d+ min de leitura)', t)
        leit = ml.group(1) if ml else ''
        corpo = t[t.index('<article class="artigo">') + len('<article class="artigo">'):t.index('</article>')]
        mp = re.search(r'<h2 class="resposta-pergunta">(.*?)</h2>', corpo, re.S)
        pergunta = txt(mp.group(1)) if mp else h1
        itens.append(dict(slug=slug, pasta=pasta, titulo_seo=titulo_seo, desc=desc, h1=h1, cat=cat, data=data,
                          datatxt=datatxt, leit=leit, corpo=corpo, pergunta=pergunta))
    return itens

artigos = carregar('blog')
respostas = carregar('respostas')
SLUGS_R = {r['slug'] for r in respostas}

def ajustar(corpo):
    corpo = re.sub(r'href="/blog/([^"/#?]+)/', r'href="/artigos/\1/', corpo)
    corpo = re.sub(r'href="/respostas/([^"/#?]+)/', lambda m: f'href="/respostas/{m.group(1)}/' if m.group(1) in SLUGS_R else m.group(0), corpo)
    corpo = re.sub(r'(href|src)="/(?!artigos/|respostas/)', r'\1="' + SITE + '/', corpo)
    corpo = corpo.replace('class="faq"', 'class="faq-lista"').replace('class="faq-item"', 'class="faq"')
    corpo = corpo.replace('Li no site', 'Li no Direito F%C3%A1cil IA').replace('Li%20o%20artigo', 'Li%20no%20Direito%20F%C3%A1cil%20IA%20o%20artigo')
    corpo = corpo.replace('Li%20no%20site', 'Li%20no%20Direito%20F%C3%A1cil%20IA')
    return corpo

for x in artigos + respostas:
    x['corpo'] = ajustar(x['corpo'])

artigos.sort(key=lambda a: a['data'], reverse=True)
respostas.sort(key=lambda a: (a['data'], a['pergunta']), reverse=True)

def pagina(titulo, desc, canonical, conteudo, extra_head=''):
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="pt_BR">
<meta name="theme-color" content="#0a0c11">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
{CSS}

{HEAD_TRACK}{extra_head}</head>
<body>

{TOPO}

<main>
{conteudo}
</main>

{RODAPE}

{JS}
</body>
</html>
'''

PERGUNTE = '''<div class="pergunte-ia">
        <div>
          <p class="pergunte-tit">Ficou com alguma dúvida?</p>
          <p>Pergunte com suas palavras para a Direito Fácil IA e receba uma resposta na hora, de graça e sem cadastro.</p>
        </div>
        <a class="btn btn-azul js-ir-chat" href="#chat">Perguntar para a IA <span aria-hidden="true">→</span></a>
      </div>'''

saida = os.path.join(AQUI, 'artigos')
if os.path.isdir(saida):
    shutil.rmtree(saida)
os.makedirs(saida)

for i, a in enumerate(artigos):
    outros = [o for o in artigos if o['cat'] == a['cat'] and o['slug'] != a['slug']][:3]
    if len(outros) < 3:
        outros += [o for o in artigos if o['slug'] != a['slug'] and o not in outros][:3 - len(outros)]
    leia = ''.join(f'<a class="art-card" href="/artigos/{o["slug"]}/"><span class="art-cat">{esc(o["cat"])}</span><strong>{esc(o["h1"])}</strong></a>' for o in outros)
    original = f'{SITE}/blog/{a["slug"]}/'
    meta = f'Por Breno Silveira de Melo Franco, advogado · Atualizado em <time datetime="{a["data"]}">{a["datatxt"]}</time>' + (f' · {a["leit"]}' if a['leit'] else '')
    conteudo = f'''<section class="art-hero">
  <div class="brilho" aria-hidden="true"></div>
  <div class="wrap estreito art-hero-in">
    <nav class="migalhas" aria-label="Você está em"><a href="/">Início</a> / <a href="/artigos/">Artigos</a> / {esc(a["cat"])}</nav>
    <h1 class="art-h1">{esc(a["h1"])}</h1>
    <p class="art-meta">{meta}</p>
    {BARRA}
  </div>
</section>
<section class="art-secao">
  <div class="wrap estreito">
    <article class="art-corpo">
{a["corpo"]}
      <p class="art-origem">Artigo publicado originalmente no site do escritório: <a href="{original}">{esc(a["h1"])}</a>.</p>
    </article>
    {PERGUNTE}
    <div class="art-mais">
      <p class="eyebrow">Leia também</p>
      <div class="art-grade">{leia}</div>
      <p><a href="/artigos/">Ver todos os artigos →</a></p>
    </div>
  </div>
</section>'''
    d = os.path.join(saida, a['slug'])
    os.makedirs(d)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina(a['titulo_seo'] + ' | Direito Fácil IA', a['desc'], original, conteudo))

# páginas de respostas
saida_r = os.path.join(AQUI, 'respostas')
if os.path.isdir(saida_r):
    shutil.rmtree(saida_r)
os.makedirs(saida_r)
for r in respostas:
    outras = [o for o in respostas if o['cat'] == r['cat'] and o['slug'] != r['slug']][:3]
    if len(outras) < 3:
        outras += [o for o in respostas if o['slug'] != r['slug'] and o not in outras][:3 - len(outras)]
    leia = ''.join(f'<a class="art-card" href="/respostas/{o["slug"]}/"><span class="art-cat">{esc(o["cat"])}</span><strong>{esc(o["pergunta"])}</strong></a>' for o in outras)
    original = f'{SITE}/respostas/{r["slug"]}/'
    meta = f'Por Breno Silveira de Melo Franco, advogado · Atualizado em <time datetime="{r["data"]}">{r["datatxt"]}</time>' + (f' · {r["leit"]}' if r['leit'] else '')
    conteudo = f'''<section class="art-hero">
  <div class="brilho" aria-hidden="true"></div>
  <div class="wrap estreito art-hero-in">
    <nav class="migalhas" aria-label="Você está em"><a href="/">Início</a> / <a href="/respostas/">Respostas jurídicas</a> / {esc(r["cat"])}</nav>
    <h1 class="art-h1">{esc(r["h1"])}</h1>
    <p class="art-meta">{meta}</p>
    {BARRA}
  </div>
</section>
<section class="art-secao">
  <div class="wrap estreito">
    <article class="art-corpo">
{r["corpo"]}
      <p class="art-origem">Resposta publicada originalmente no site do escritório: <a href="{original}">{esc(r["pergunta"])}</a>.</p>
    </article>
    {PERGUNTE}
    <div class="art-mais">
      <p class="eyebrow">Outras respostas</p>
      <div class="art-grade">{leia}</div>
      <p><a href="/respostas/">Ver todas as respostas →</a> · <a href="/artigos/">Ver os artigos completos →</a></p>
    </div>
  </div>
</section>'''
    d = os.path.join(saida_r, r['slug'])
    os.makedirs(d)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pagina(r['titulo_seo'] + ' | Direito Fácil IA', r['desc'], original, conteudo))

def indice(itens, base, titulo_h1, sub, titulo_seo, desc_seo, nome_ld, campo):
    cats = []
    for a in itens:
        if a['cat'] not in cats:
            cats.append(a['cat'])
    filtros = '<button type="button" class="filtro ativo" data-cat="">Todos</button>' + ''.join(f'<button type="button" class="filtro" data-cat="{esc(c)}">{esc(c)}</button>' for c in cats)
    cards = ''.join(f'''<a class="art-card art-card-grande" href="/{base}/{a["slug"]}/" data-cat="{esc(a["cat"])}"><span class="art-cat">{esc(a["cat"])}</span><strong>{esc(a[campo])}</strong><span class="art-resumo">{esc(a["desc"])}</span></a>''' for a in itens)
    ld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": nome_ld, "url": IA + f"/{base}/",
        "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": IA + f'/{base}/{a["slug"]}/', "name": a[campo]} for i, a in enumerate(itens)]}}, ensure_ascii=False)
    conteudo = f'''<section class="art-hero">
  <div class="brilho" aria-hidden="true"></div>
  <div class="wrap art-hero-in" style="text-align:center">
    <p class="selo"><span aria-hidden="true">✦</span> Conteúdo revisado por advogado</p>
    <h1 class="art-h1" style="margin:0 auto">{titulo_h1}</h1>
    <p class="hero-sub">{sub}</p>
    <div style="text-align:left;max-width:780px;margin:0 auto">{BARRA}</div>
  </div>
</section>
<section class="art-secao">
  <div class="wrap">
    <div class="filtros" role="group" aria-label="Filtrar por área">{filtros}</div>
    <div class="art-grade art-grade-lista">{cards}</div>
    {PERGUNTE}
  </div>
</section>
<script>
document.querySelectorAll('.filtro').forEach(function(b){{b.addEventListener('click',function(){{
  document.querySelectorAll('.filtro').forEach(function(x){{x.classList.toggle('ativo',x===b)}});
  var c=b.getAttribute('data-cat');
  document.querySelectorAll('.art-card-grande').forEach(function(card){{card.hidden=!!c&&card.getAttribute('data-cat')!==c}});
}})}});
</script>'''
    open(os.path.join(AQUI, base, 'index.html'), 'w', encoding='utf-8').write(
        pagina(titulo_seo, desc_seo, IA + f'/{base}/', conteudo, f'<script type="application/ld+json">{ld}</script>\n'))

indice(respostas, 'respostas', 'Respostas jurídicas diretas',
       f'{len(respostas)} perguntas que as pessoas mais fazem, respondidas de forma curta e objetiva pelo advogado Breno Silveira de Melo Franco. Para o seu caso, pergunte para a IA.',
       'Respostas jurídicas diretas às dúvidas mais comuns | Direito Fácil IA',
       f'{len(respostas)} respostas curtas e objetivas para as dúvidas jurídicas mais pesquisadas: trabalho, consumo, família, INSS e direito criminal.',
       'Respostas jurídicas — Direito Fácil IA', 'pergunta')

# índice /artigos/
cats = []
for a in artigos:
    if a['cat'] not in cats:
        cats.append(a['cat'])
filtros = '<button type="button" class="filtro ativo" data-cat="">Todos</button>' + ''.join(f'<button type="button" class="filtro" data-cat="{esc(c)}">{esc(c)}</button>' for c in cats)
cards = ''.join(f'''<a class="art-card art-card-grande" href="/artigos/{a["slug"]}/" data-cat="{esc(a["cat"])}"><span class="art-cat">{esc(a["cat"])} · {a["datatxt"]}</span><strong>{esc(a["h1"])}</strong><span class="art-resumo">{esc(a["desc"])}</span></a>''' for a in artigos)
lista_ld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Artigos jurídicos — Direito Fácil IA", "url": IA + "/artigos/",
    "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": IA + f'/artigos/{a["slug"]}/', "name": a['h1']} for i, a in enumerate(artigos)]}}, ensure_ascii=False)
conteudo = f'''<section class="art-hero">
  <div class="brilho" aria-hidden="true"></div>
  <div class="wrap art-hero-in" style="text-align:center">
    <p class="selo"><span aria-hidden="true">✦</span> Conteúdo revisado por advogado</p>
    <h1 class="art-h1" style="margin:0 auto">Artigos jurídicos em linguagem simples</h1>
    <p class="hero-sub">{len(artigos)} guias sobre trabalho, consumo, família, INSS e direito criminal, escritos pelo advogado Breno Silveira de Melo Franco. Leia o artigo ou faça sua pergunta para a IA.</p>
    <div style="text-align:left;max-width:780px;margin:0 auto">{BARRA}</div>
  </div>
</section>
<section class="art-secao">
  <div class="wrap">
    <div class="filtros" role="group" aria-label="Filtrar por área">{filtros}</div>
    <div class="art-grade art-grade-lista">{cards}</div>
    {PERGUNTE}
  </div>
</section>
<script>
document.querySelectorAll('.filtro').forEach(function(b){{b.addEventListener('click',function(){{
  document.querySelectorAll('.filtro').forEach(function(x){{x.classList.toggle('ativo',x===b)}});
  var c=b.getAttribute('data-cat');
  document.querySelectorAll('.art-card-grande').forEach(function(card){{card.hidden=!!c&&card.getAttribute('data-cat')!==c}});
}})}});
</script>'''
os.makedirs(os.path.join(saida), exist_ok=True)
open(os.path.join(saida, 'index.html'), 'w', encoding='utf-8').write(
    pagina('Artigos jurídicos em linguagem simples | Direito Fácil IA',
           f'{len(artigos)} artigos sobre direitos do trabalhador, do consumidor, família, INSS e direito criminal, escritos por advogado. Leia ou pergunte para a IA.',
           IA + '/artigos/', conteudo, f'<script type="application/ld+json">{lista_ld}</script>\n'))

# artigos recentes na página inicial
rec = ''.join(f'<a class="art-card" href="/artigos/{a["slug"]}/"><span class="art-cat">{esc(a["cat"])}</span><strong>{esc(a["h1"])}</strong></a>' for a in artigos[:6])
bloco = f'''<!-- ARTIGOS:INICIO -->
  <section class="secao secao-alt" id="artigos">
    <div class="wrap">
      <p class="eyebrow">Artigos</p>
      <h2>Leia os guias revisados pelo advogado</h2>
      <p class="sub">Conteúdo completo em linguagem simples. Use junto com a IA para entender o seu caso.</p>
      <div class="art-grade" style="margin-top:30px">{rec}</div>
      <p style="margin-top:22px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn btn-escuro" href="/artigos/">Ver todos os {len(artigos)} artigos <span aria-hidden="true">→</span></a><a class="btn btn-escuro" href="/respostas/">{len(respostas)} respostas diretas <span aria-hidden="true">→</span></a></p>
    </div>
  </section>
  <!-- ARTIGOS:FIM -->'''
if '<!-- ARTIGOS:INICIO -->' in idx:
    idx = re.sub(r'<!-- ARTIGOS:INICIO -->.*?<!-- ARTIGOS:FIM -->', bloco, idx, flags=re.S)
else:
    idx = idx.replace('  <section class="secao" id="seguranca">', bloco + '\n\n  <section class="secao" id="seguranca">', 1)
if '<a href="/artigos/">Artigos</a>' not in idx:
    idx = idx.replace('<a href="#faq">FAQ</a>', '<a href="#faq">FAQ</a>\n      <a href="/artigos/">Artigos</a>', 1)
if '<a href="/respostas/">Respostas</a>' not in idx:
    idx = idx.replace('<a href="/artigos/">Artigos</a>', '<a href="/artigos/">Artigos</a>\n      <a href="/respostas/">Respostas</a>', 1)
open(os.path.join(AQUI, 'index.html'), 'w', encoding='utf-8').write(idx)

sm = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{IA}/</loc><lastmod>{artigos[0]["data"]}</lastmod><priority>1.0</priority></url>
  <url><loc>{IA}/artigos/</loc><lastmod>{artigos[0]["data"]}</lastmod><priority>0.8</priority></url>
  <url><loc>{IA}/respostas/</loc><lastmod>{respostas[0]["data"]}</lastmod><priority>0.8</priority></url>
</urlset>
'''
open(os.path.join(AQUI, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
print(f'{len(artigos)} artigos em /artigos/ e {len(respostas)} respostas em /respostas/')
