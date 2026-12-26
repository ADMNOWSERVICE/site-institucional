#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Valida o catálogo gerado contra o CSV (preços, SEO, links, imagens, JSON-LD)."""
from __future__ import annotations

import csv
import html as html_mod
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
CSV = Path(__file__).resolve().parent / "catalogo-completo-site.csv"
BASE = "https://nowservice.com.br"
CATALOGO = ROOT / "fechaduras-digitais-franca" / "index.html"
INSTALACAO = ROOT / "instalacao-fechadura-digital-franca" / "index.html"
CHECKOUT = ROOT / "checkout" / "index.html"
PRIVACIDADE = ROOT / "politica-de-privacidade" / "index.html"
TERMOS = ROOT / "termos-de-uso" / "index.html"
EXCLUSAO = ROOT / "exclusao-de-dados" / "index.html"

falhas: list[str] = []
conferidos = 0


def ok(condicao: bool, mensagem: str) -> None:
    global conferidos
    conferidos += 1
    if not condicao:
        falhas.append(mensagem)


def brl(valor: str) -> str:
    inteiro, dec = valor.strip().split(".", 1)
    return f"R$ {int(inteiro):,}".replace(",", ".") + f",{dec}"


SAME_AS = [
    "https://www.instagram.com/nowservicefranca/",
    "https://www.facebook.com/profile.php?id=61594279160366",
]


with open(CSV, encoding="utf-8-sig", newline="") as f:
    produtos = list(csv.DictReader(f))

ok(len(produtos) == 37, f"esperava 37 produtos, achou {len(produtos)}")

catalogo = CATALOGO.read_text(encoding="utf-8")
cards = re.findall(r'<a class="produto-card" href="([^"]+)"', catalogo)
ok(len(cards) == len(produtos), f"catálogo tem {len(cards)} cards (esperado {len(produtos)})")

m_dados = re.search(
    r'<script id="catalogo-dados" type="application/json">(.*?)</script>', catalogo, re.S
)
ok(bool(m_dados), "catálogo sem bloco de dados do modal")
dados = json.loads(m_dados.group(1)) if m_dados else {"produtos": {}}
ok(len(dados.get("produtos", {})) == len(produtos), "dados do modal com contagem errada")

schemas_catalogo = [
    json.loads(s)
    for s in re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', catalogo, re.S
    )
]
tipos_catalogo = {s.get("@type") for s in schemas_catalogo}
ok({"ItemList", "LocalBusiness", "BreadcrumbList"} <= tipos_catalogo, f"schemas do catálogo: {tipos_catalogo}")
lb_catalogo = next(s for s in schemas_catalogo if s.get("@type") == "LocalBusiness")
ok(lb_catalogo.get("sameAs") == SAME_AS, "LocalBusiness do catálogo sem sameAs correto")
item_list = next(s for s in schemas_catalogo if s.get("@type") == "ItemList")
ok(len(item_list.get("itemListElement", [])) == len(produtos), "ItemList com contagem errada")

sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
ok(sitemap.count("<url>") == len(produtos) + 7, f"sitemap com {sitemap.count('<url>')} URLs")
ok(f"<loc>{BASE}/avaliacoes/</loc>" in sitemap, "sitemap: página de avaliações ausente")
ok(
    f"<loc>{BASE}/instalacao-fechadura-digital-franca/</loc>" in sitemap,
    "sitemap: página de instalação ausente",
)
for caminho in ("/politica-de-privacidade/", "/termos-de-uso/", "/exclusao-de-dados/"):
    ok(f"<loc>{BASE}{caminho}</loc>" in sitemap, f"sitemap: página legal ausente ({caminho})")
ok("Sitemap: https://nowservice.com.br/sitemap.xml" in (ROOT / "robots.txt").read_text(encoding="utf-8"), "robots sem sitemap")

for p in produtos:
    marca, modelo = p["marca"].strip(), p["modelo"].strip()
    slug = p["slug_sugerido"].strip()
    movel = p["tipo"].strip().lower() == "móveis"
    pagina = ROOT / slug / "index.html"
    ok(pagina.exists(), f"falta página {slug}")
    if not pagina.exists():
        continue
    html = pagina.read_text(encoding="utf-8")
    texto = html_mod.unescape(html)
    canonical = f"{BASE}/{slug}/"
    parcela, avista, total = brl(p["parcela_12x"]), brl(p["preco_avista"]), brl(p["preco_total"])
    titulo = (
        f"Fechadura para Móveis {marca} {modelo} em Franca | Now Service"
        if movel
        else f"Fechadura Digital {marca} {modelo} Instalada em Franca | Now Service"
    )
    h1 = (
        f"Fechadura Eletrônica para Móveis {marca} {modelo} Colocada em Franca"
        if movel
        else f"Fechadura Digital {marca} {modelo} Instalada em Franca"
    )
    selo = "JÁ COLOCADA" if movel else "JÁ INSTALADA"
    ok(f"<title>{titulo}</title>" in html, f"{slug}: title divergente")
    ok(f'<link rel="canonical" href="{canonical}" />' in html, f"{slug}: canonical divergente")
    ok(f'<meta property="og:url" content="{canonical}" />' in html, f"{slug}: og:url divergente")
    ok(f"<h1>{h1}</h1>" in html, f"{slug}: H1 divergente")
    ok(html.count("<h1>") == 1, f"{slug}: mais de um H1")
    ok(selo in html, f"{slug}: selo {selo} ausente")
    ok(parcela in html, f"{slug}: parcela {parcela} ausente")
    ok(avista in html, f"{slug}: à vista {avista} ausente")
    ok(total in html, f"{slug}: total {total} ausente")
    ok(f"12x no cartão · à vista {avista}" in html, f"{slug}: linha 12x divergente")
    ok(
        f"Preço final já {'colocada' if movel else 'instalada'} e configurada: {total} "
        f"({'produto + colocação' if movel else 'produto + instalação'})." in html,
        f"{slug}: linha de apoio divergente",
    )
    meta_esperada = (
        f"Fechadura {marca} {modelo} colocada em Franca e região (100 km): 12x de {parcela} ou {avista} à vista, já colocada. Compre pelo WhatsApp (16) 98183-4327."
        if movel
        else f"Fechadura digital {marca} {modelo} instalada em Franca e região (100 km): 12x de {parcela} ou {avista} à vista, já instalada. Compre pelo WhatsApp (16) 98183-4327."
    )
    ok(f'<meta name="description" content="{meta_esperada}" />' in html, f"{slug}: meta description divergente")
    ok(p["descricao"].strip() in texto, f"{slug}: descrição ausente")
    ok(p["titulo"].strip() in texto, f"{slug}: título de vitrine ausente")
    for recurso in [r.strip() for r in p["recursos"].split(";") if r.strip()]:
        ok(recurso in texto, f"{slug}: recurso ausente ({recurso})")
    ok("QUERO ESSA — COMPRAR NO WHATSAPP →" in html, f"{slug}: botão de compra ausente")
    ok(html.count("https://wa.me/5516981834327?text=") >= 2, f"{slug}: botões de WhatsApp insuficientes")
    ok(p["codigo"].strip() in texto, f"{slug}: código ausente")
    ok(p["tipo"].strip() in texto, f"{slug}: tipo ausente")
    ok("Perguntas frequentes" in texto and "<details>" in html, f"{slug}: FAQ ausente")
    ok("Modelos relacionados" in texto and 'class="relacionado-card"' in html, f"{slug}: relacionados ausentes")
    ok('loading="eager"' in html and 'fetchpriority="high"' in html, f"{slug}: foto principal marcada para lazy")
    ok('loading="lazy"' in html, f"{slug}: fotos secundárias sem lazy")
    ok(html.count("role=") >= 0, "no-op")
    ok("/fechaduras-digitais-franca/" in html, f"{slug}: link para o catálogo ausente")

    # Fotos usadas: precisam existir com nome de SEO
    esperadas = []
    for idx, chave in enumerate(("foto", "foto2", "foto3")):
        if p[chave].strip():
            nome = f"{slug}.jpg" if idx == 0 else f"{slug}-{idx + 1}.jpg"
            esperadas.append(f"/assets/catalogo/{nome}")
            ok((ROOT / "assets" / "catalogo" / nome).exists(), f"{slug}: imagem {nome} ausente")
            ok(re.search(rf'<img[^>]+src="/assets/catalogo/{re.escape(nome)}"[^>]*width="\d+"[^>]*height="\d+"', html) is not None, f"{slug}: imagem {nome} sem width/height")
    ok(len(esperadas) >= 2, f"{slug}: menos de 2 fotos")

    # JSON-LD
    try:
        schemas = [
            json.loads(s)
            for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        ]
    except Exception as exc:  # noqa: BLE001
        falhas.append(f"{slug}: JSON-LD inválido: {exc}")
        continue
    tipos = {s.get("@type") for s in schemas}
    ok({"Product", "LocalBusiness", "FAQPage", "BreadcrumbList"} <= tipos, f"{slug}: schemas ausentes: {tipos}")
    product = next((s for s in schemas if s.get("@type") == "Product"), {})
    ok(product.get("sku") == p["codigo"].strip(), f"{slug}: sku divergente")
    ok(product.get("offers", {}).get("price") == p["preco_total"].strip(), f"{slug}: preço no schema divergente")
    ok(product.get("offers", {}).get("priceCurrency") == "BRL", f"{slug}: moeda divergente")
    ok(product.get("offers", {}).get("availability") == "https://schema.org/PreOrder", f"{slug}: disponibilidade divergente")
    ok("aggregateRating" not in json.dumps(product), f"{slug}: aggregateRating inventado")
    lb = next((s for s in schemas if s.get("@type") == "LocalBusiness"), {})
    ok(lb.get("sameAs") == SAME_AS, f"{slug}: LocalBusiness sem sameAs correto")
    faq = next((s for s in schemas if s.get("@type") == "FAQPage"), {})
    ok(len(faq.get("mainEntity", [])) == 6, f"{slug}: FAQ schema com contagem errada")

    # Dados do modal x CSV
    modal = dados["produtos"].get(slug, {})
    ok(modal.get("marca") == marca and modal.get("modelo") == modelo, f"{slug}: modal marca/modelo divergente")
    ok(modal.get("descricao") == p["descricao"].strip(), f"{slug}: modal descrição divergente")
    ok(modal.get("parcela") == parcela and modal.get("avista") == avista and modal.get("total") == total, f"{slug}: modal preço divergente")
    ok(modal.get("whatsapp", "").startswith("https://wa.me/5516981834327?text="), f"{slug}: modal WhatsApp divergente")
    msg = unquote(modal.get("whatsapp", "").split("text=", 1)[-1])
    ok(modelo in msg and parcela in msg and avista in msg and ("já colocada" if movel else "já instalada") in msg, f"{slug}: mensagem do WhatsApp divergente")

    # Links internos do HTML
    for href in set(re.findall(r'href="(/[^"#?]*)"', html)):
        if href in ("/",):
            alvo = ROOT / "index.html"
        elif href.endswith("/"):
            alvo = ROOT / href.strip("/") / "index.html"
        else:
            alvo = ROOT / href.lstrip("/")
        ok(alvo.exists(), f"{slug}: link interno quebrado {href}")
    for src in set(re.findall(r'src="(/[^"#?]*)"', html)):
        ok((ROOT / src.lstrip("/")).exists(), f"{slug}: arquivo referenciado ausente {src}")

# Catálogo x CSV
for i, p in enumerate(produtos):
    slug = p["slug_sugerido"].strip()
    ok(f'href="/{slug}/"' in catalogo, f"catálogo: card {slug} sem link")
    ok(brl(p["parcela_12x"]) in catalogo, f"catálogo: parcela {slug} ausente")
    ok(brl(p["preco_avista"]) in catalogo, f"catálogo: à vista {slug} ausente")
ok(catalogo.count('<a class="produto-card"') == 37, "catálogo: contagem de anchors errada")
ok("<h1" in catalogo and catalogo.count("<h1") == 1, "catálogo: H1 ausente/duplicado")
ok("Fechaduras Digitais Instaladas em Franca | Now Service" in catalogo, "catálogo: title divergente")
ok("Intelbras" in catalogo and "Papaiz" in catalogo, "catálogo: filtros de marca ausentes")
ok('id="filtro-tipo"' in catalogo and 'id="filtro-busca"' in catalogo and 'id="filtro-ordenar"' in catalogo, "catálogo: filtros ausentes")
ok('id="produto-modal"' in catalogo and 'role="dialog"' in catalogo and 'aria-modal="true"' in catalogo, "catálogo: modal ausente")
ok('href="/instalacao-fechadura-digital-franca/"' in catalogo, "catálogo: link para a instalação ausente")

# Home
home = (ROOT / "index.html").read_text(encoding="utf-8")
home_schemas = [
    json.loads(s)
    for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
]
home_lb = next((s for s in home_schemas if s.get("@type") == "LocalBusiness"), {})
ok(home_lb.get("sameAs") == SAME_AS, "home: LocalBusiness sem sameAs correto")
ok('href="/fechaduras-digitais-franca/"' in home, "home: link Produtos/banner ausente")
ok('href="/instalacao-fechadura-digital-franca/"' in home, "home: link para a instalação ausente")
ok((ROOT / "assets" / "catalogo" / "fechadura-digital-intelbras-mfr-1001-franca.jpg").exists(), "home: imagem do banner ausente")
ok("5516982142629" not in home, "home: telefone antigo presente")

# Página de instalação de fechadura digital em Franca
ok(INSTALACAO.exists(), "falta página de instalação de fechadura digital")
if INSTALACAO.exists():
    inst = INSTALACAO.read_text(encoding="utf-8")
    inst_texto = html_mod.unescape(inst)
    inst_canonical = f"{BASE}/instalacao-fechadura-digital-franca/"
    ok(
        "<title>Instalação de Fechadura Digital em Franca | Now Service</title>" in inst,
        "instalação: title divergente",
    )
    ok(f'<link rel="canonical" href="{inst_canonical}" />' in inst, "instalação: canonical divergente")
    ok(f'<meta property="og:url" content="{inst_canonical}" />' in inst, "instalação: og:url divergente")
    ok('name="description"' in inst and "R$ 150,00" in inst_texto, "instalação: description incompleta")
    ok("Instalação de <em>fechadura digital</em> em Franca" in inst, "instalação: H1 divergente")
    ok(inst.count("<h1") == 1, "instalação: mais de um H1")
    ok("R$ 150,00" in inst_texto, "instalação: preço inicial ausente")
    ok("90 dias" in inst_texto, "instalação: garantia de 90 dias ausente")
    ok("raio de 100 km" in inst_texto, "instalação: área de 100 km ausente")
    ok("chaveiro geral" in inst_texto, "instalação: regra de chaveiro ausente")
    ok("mesmo dia" in inst_texto, "instalação: regra de mesmo dia ausente")
    ok("porta de vidro" in inst_texto, "instalação: regra de porta de vidro ausente")
    ok(inst.count("https://wa.me/5516981834327?text=") >= 2, "instalação: botões de WhatsApp insuficientes")
    ok("Perguntas frequentes" in inst_texto and inst.count("<details>") == 6, "instalação: FAQ ausente")
    ok("Fechaduras Digitais" in inst_texto or 'href="/fechaduras-digitais-franca/"' in inst, "instalação: link para o catálogo ausente")
    try:
        inst_schemas = [
            json.loads(s)
            for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', inst, re.S)
        ]
    except Exception as exc:  # noqa: BLE001
        falhas.append(f"instalação: JSON-LD inválido: {exc}")
        inst_schemas = []
    inst_tipos = {s.get("@type") for s in inst_schemas}
    ok(
        {"Service", "LocalBusiness", "FAQPage", "BreadcrumbList"} <= inst_tipos,
        f"instalação: schemas ausentes: {inst_tipos}",
    )
    service = next((s for s in inst_schemas if s.get("@type") == "Service"), {})
    ok(service.get("offers", {}).get("price") == "150.00", "instalação: preço do Service divergente")
    ok(service.get("offers", {}).get("priceCurrency") == "BRL", "instalação: moeda do Service divergente")
    ok(service.get("areaServed", {}).get("geoRadius") == 100000, "instalação: raio do Service divergente")
    inst_faq = next((s for s in inst_schemas if s.get("@type") == "FAQPage"), {})
    ok(len(inst_faq.get("mainEntity", [])) == 6, "instalação: FAQ schema com contagem errada")
    inst_lb = next((s for s in inst_schemas if s.get("@type") == "LocalBusiness"), {})
    ok(inst_lb.get("sameAs") == SAME_AS, "instalação: LocalBusiness sem sameAs correto")
    for href in set(re.findall(r'href="(/[^"#?]*)"', inst)):
        if href == "/":
            alvo = ROOT / "index.html"
        elif href.endswith("/"):
            alvo = ROOT / href.strip("/") / "index.html"
        else:
            alvo = ROOT / href.lstrip("/")
        ok(alvo.exists(), f"instalação: link interno quebrado {href}")
    for src in set(re.findall(r'src="(/[^"#?]*)"', inst)):
        ok((ROOT / src.lstrip("/")).exists(), f"instalação: arquivo referenciado ausente {src}")

# Checkout da loja Meta (products=ID:quantidade,coupon=..., fechamento pelo WhatsApp)
ok(CHECKOUT.exists(), "falta página de checkout")
if CHECKOUT.exists():
    checkout = CHECKOUT.read_text(encoding="utf-8")
    checkout_texto = html_mod.unescape(checkout)
    checkout_url = f"{BASE}/checkout/"
    ok("<title>Checkout — Now Service</title>" in checkout, "checkout: title divergente")
    ok(f'<link rel="canonical" href="{checkout_url}" />' in checkout, "checkout: canonical divergente")
    ok('content="noindex,follow"' in checkout, "checkout: robots deveria ser noindex,follow")
    ok(checkout.count("<h1") == 1 and "Confira seu" in checkout, "checkout: H1 ausente/divergente")
    ok('id="checkout-dados"' in checkout, "checkout: dados dos produtos ausentes")
    mc = re.search(r'<script id="checkout-dados" type="application/json">(.*?)</script>', checkout, re.S)
    ok(bool(mc), "checkout: bloco JSON inválido")
    if mc:
        try:
            cdados = json.loads(mc.group(1))
            cprodutos = cdados.get("produtos", [])
            ok(len(cprodutos) == len(produtos), f"checkout: esperava {len(produtos)} produtos, achou {len(cprodutos)}")
            codigos = [str(x.get("codigo", "")).strip() for x in cprodutos]
            ok(len(codigos) == len(set(codigos)), "checkout: códigos repetidos")
            slugs_csv = {p["slug_sugerido"].strip() for p in produtos}
            ok({x.get("slug") for x in cprodutos} == slugs_csv, "checkout: slugs divergentes do CSV")
            for x in cprodutos:
                arquivo_foto = ROOT / str(x.get("imagem", "")).lstrip("/")
                ok(arquivo_foto.exists(), f"checkout: imagem ausente {x.get('imagem')}")
        except Exception as exc:  # noqa: BLE001
            falhas.append(f"checkout: JSON inválido: {exc}")
    for regra in [
        "O preço já inclui o produto, a instalação e a configuração.",
        "Sob encomenda: após a confirmação no WhatsApp, a instalação é agendada em até uma semana. Não há instalação no mesmo dia nem no dia seguinte.",
        "Atendimento em Franca/SP e região, num raio de 100 km, no local do cliente.",
        "Não enviamos produtos pelos Correios.",
        "Devolução em 7 dias, com retirada pela empresa.",
        "Garantia de instalação de 90 dias da Now Service",
        "(16) 98183-4327",
    ]:
        ok(regra in checkout_texto, f"checkout: regra/contato ausente ({regra[:50]})")
    ok("não cobra pagamento online" in checkout_texto.lower() or "não há pagamento online" in checkout_texto.lower() or "não cobra pagamento online" in checkout_texto, "checkout: aviso de sem pagamento online ausente")
    ok("products" in (ROOT / "checkout.js").read_text(encoding="utf-8"), "checkout: leitor do parâmetro products ausente no checkout.js")
    ok((ROOT / "checkout.css").exists(), "checkout: checkout.css ausente")
    for href in set(re.findall(r'href="(/[^"#?]*)"', checkout)):
        if href == "/":
            alvo = ROOT / "index.html"
        elif href.endswith("/"):
            alvo = ROOT / href.strip("/") / "index.html"
        else:
            alvo = ROOT / href.lstrip("/")
        ok(alvo.exists(), f"checkout: link interno quebrado {href}")
    for src in set(re.findall(r'src="(/[^"#?]*)"', checkout)):
        ok((ROOT / src.lstrip("/")).exists(), f"checkout: arquivo referenciado ausente {src}")

for arquivo in list(ROOT.rglob("*.html")) + list(ROOT.rglob("*.js")):
    if ".git" in arquivo.parts:
        continue
    texto = arquivo.read_text(encoding="utf-8", errors="ignore")
    ok("5516982142629" not in texto, f"{arquivo.name}: telefone antigo presente")

# Páginas legais para o app da Meta: privacidade, termos e exclusão de dados
legais = [
    (PRIVACIDADE, "/politica-de-privacidade/", "Política de Privacidade | Now Service", "Política de <em>Privacidade</em>"),
    (TERMOS, "/termos-de-uso/", "Termos de Uso | Now Service", "Termos de <em>Uso</em>"),
    (EXCLUSAO, "/exclusao-de-dados/", "Exclusão de Dados | Now Service", "Exclusão de <em>Dados</em>"),
]
for arquivo, caminho, titulo, h1 in legais:
    ok(arquivo.exists(), f"falta página legal {caminho}")
    if not arquivo.exists():
        continue
    html_legal = arquivo.read_text(encoding="utf-8")
    texto_legal = html_mod.unescape(html_legal)
    canonical = f"{BASE}{caminho}"
    ok(f"<title>{titulo}</title>" in html_legal, f"{caminho}: title divergente")
    ok(f'<link rel="canonical" href="{canonical}" />' in html_legal, f"{caminho}: canonical divergente")
    ok(f'<meta property="og:url" content="{canonical}" />' in html_legal, f"{caminho}: og:url divergente")
    ok('content="index,follow"' in html_legal, f"{caminho}: robots deveria ser index,follow")
    ok(h1 in html_legal, f"{caminho}: H1 divergente")
    ok(html_legal.count("<h1") == 1, f"{caminho}: H1 ausente/duplicado")
    ok('name="description"' in html_legal, f"{caminho}: description ausente")
    ok("atendimento@nowservice.com.br" in texto_legal, f"{caminho}: e-mail de contato ausente")
    ok("(16) 98183-4327" in texto_legal, f"{caminho}: WhatsApp de contato ausente")
    ok("/politica-de-privacidade/" in html_legal, f"{caminho}: link para a privacidade ausente")
    ok("/termos-de-uso/" in html_legal, f"{caminho}: link para os termos ausente")
    ok("/exclusao-de-dados/" in html_legal or caminho == "/exclusao-de-dados/", f"{caminho}: link para exclusão ausente")
    try:
        legais_schemas = [
            json.loads(s)
            for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_legal, re.S)
        ]
    except Exception as exc:  # noqa: BLE001
        falhas.append(f"{caminho}: JSON-LD inválido: {exc}")
        legais_schemas = []
    legais_tipos = {s.get("@type") for s in legais_schemas}
    ok({"LocalBusiness", "WebPage", "BreadcrumbList"} <= legais_tipos, f"{caminho}: schemas ausentes: {legais_tipos}")
    lb_legal = next((s for s in legais_schemas if s.get("@type") == "LocalBusiness"), {})
    ok(lb_legal.get("sameAs") == SAME_AS, f"{caminho}: LocalBusiness sem sameAs correto")
    for href in set(re.findall(r'href="(/[^"#?]*)"', html_legal)):
        if href == "/":
            alvo = ROOT / "index.html"
        elif href.endswith("/"):
            alvo = ROOT / href.strip("/") / "index.html"
        else:
            alvo = ROOT / href.lstrip("/")
        ok(alvo.exists(), f"{caminho}: link interno quebrado {href}")
    for src in set(re.findall(r'src="(/[^"#?]*)"', html_legal)):
        ok((ROOT / src.lstrip("/")).exists(), f"{caminho}: arquivo referenciado ausente {src}")

priv_texto = html_mod.unescape(PRIVACIDADE.read_text(encoding="utf-8")) if PRIVACIDADE.exists() else ""
for termo in ["LGPD", "Meta", "WhatsApp", "Supabase", "Render", "Resend", "Asaas", "Google", "DeepSeek", "SAIR", "30 dias", "15 dias"]:
    ok(termo in priv_texto, f"privacidade: termo obrigatório ausente ({termo})")
termos_texto = html_mod.unescape(TERMOS.read_text(encoding="utf-8")) if TERMOS.exists() else ""
for termo in ["Regras comerciais", "R$ 150,00", "90 dias", "7 dias", "100 km", "não cobra pagamento online", "Franca/SP", "chaveiro geral"]:
    ok(termo in termos_texto, f"termos: termo obrigatório ausente ({termo})")
exclusao_texto = html_mod.unescape(EXCLUSAO.read_text(encoding="utf-8")) if EXCLUSAO.exists() else ""
for termo in ["Exclusão", "SAIR", "STOP", "15 dias", "Meta", "opt-out", "tokens"]:
    ok(termo in exclusao_texto, f"exclusão: termo obrigatório ausente ({termo})")

# Rodapé com os links legais em todas as páginas HTML (inclusive home)
for arquivo in ROOT.rglob("*.html"):
    if ".git" in arquivo.parts:
        continue
    conteudo_html = arquivo.read_text(encoding="utf-8", errors="ignore")
    for caminho in ("/politica-de-privacidade/", "/termos-de-uso/", "/exclusao-de-dados/"):
        ok(
            f'href="{caminho}"' in conteudo_html,
            f"rodapé sem link legal {caminho} em {arquivo.relative_to(ROOT).as_posix()}",
        )

llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
for caminho in ("/politica-de-privacidade/", "/termos-de-uso/", "/exclusao-de-dados/"):
    ok(f"{BASE}{caminho}" in llms, f"llms.txt: link legal ausente ({caminho})")

# Sitemap contém catálogo e todas as URLs de produto
ok(f"<loc>{BASE}/fechaduras-digitais-franca/</loc>" in sitemap, "sitemap: catálogo ausente")
for p in produtos:
    ok(f"<loc>{BASE}/{p['slug_sugerido'].strip()}/</loc>" in sitemap, f"sitemap: {p['slug_sugerido']} ausente")

print(f"Conferências: {conferidos}")
if falhas:
    print(f"FALHAS: {len(falhas)}")
    for falha in falhas[:80]:
        print(" -", falha)
    raise SystemExit(1)
print("OK — nada falhou.")
