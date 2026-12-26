#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador do catálogo de fechaduras do site institucional Now Service.

Lê o CSV (fonte única de dados) e as fotos, e escreve no site estático:

  - assets/catalogo/<slug>.jpg          fotos com nome de arquivo de SEO
  - fechaduras-digitais-franca/index.html   catálogo (grade + modal)
  - <slug>/index.html                   página individual de cada produto
  - sitemap.xml e robots.txt

Uso (na raiz do repositório do site):
  python gerador/gerar_catalogo.py
  python gerador/gerar_catalogo.py --fotos "C:/caminho/da/pasta"

Requer Pillow (pip install pillow).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import unicodedata
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://nowservice.com.br"
WHATSAPP = "5516981834327"
WHATS_NUM = "(16) 98183-4327"
CATALOGO_PATH = "/fechaduras-digitais-franca/"
CATALOGO_URL = f"{BASE_URL}{CATALOGO_PATH}"
AVALIACOES_PATH = "/avaliacoes/"
AVALIACOES_URL = f"{BASE_URL}{AVALIACOES_PATH}"
INSTALACAO_PATH = "/instalacao-fechadura-digital-franca/"
INSTALACAO_URL = f"{BASE_URL}{INSTALACAO_PATH}"
CHECKOUT_PATH = "/checkout/"
CHECKOUT_URL = f"{BASE_URL}{CHECKOUT_PATH}"
PRIVACIDADE_PATH = "/politica-de-privacidade/"
PRIVACIDADE_URL = f"{BASE_URL}{PRIVACIDADE_PATH}"
TERMOS_PATH = "/termos-de-uso/"
TERMOS_URL = f"{BASE_URL}{TERMOS_PATH}"
EXCLUSAO_PATH = "/exclusao-de-dados/"
EXCLUSAO_URL = f"{BASE_URL}{EXCLUSAO_PATH}"
LEGAL_ATUALIZADO = "26 de dezembro de 2026"
EMAIL_CONTATO = "atendimento@nowservice.com.br"
CSV_PADRAO = Path(__file__).resolve().parent / "catalogo-completo-site.csv"
FOTOS_PADRAO = ROOT.parent / "now-service-catalogo-fonte"

AVALIACOES_ARQUIVO = Path(__file__).resolve().parent / "avaliacoes-google.json"
with open(AVALIACOES_ARQUIVO, encoding="utf-8") as _arquivo_avaliacoes:
    DADOS_AVALIACOES = json.load(_arquivo_avaliacoes)

AVALIACOES_TITULO = "Avaliações da Now Service em Franca/SP | Fechaduras digitais"
AVALIACOES_NOTA = str(DADOS_AVALIACOES["nota"])
AVALIACOES_TOTAL = str(DADOS_AVALIACOES["total"])
AVALIACOES_FONTE = str(DADOS_AVALIACOES.get("fonte", "Google"))
AVALIACOES_REVIEWS = list(DADOS_AVALIACOES.get("avaliacoes", []))
AVALIACOES_ATUALIZADO = dt.datetime.strptime(DADOS_AVALIACOES["atualizado_em"], "%Y-%m-%d").strftime("%d/%m/%Y")
GOOGLE_REVIEW_URL = DADOS_AVALIACOES.get(
    "url_avaliar", "https://g.page/r/CUXtdNY3xGmYEBM/review"
)
AVALIACOES_DESCRICAO = (
    "Veja as avaliações de clientes da Now Service em Franca/SP: instalação de fechaduras "
    "digitais Intelbras e Papaiz, automação residencial e manutenção elétrica. "
    f"Nota {AVALIACOES_NOTA.replace('.', ',')} no Google."
)

INSTAGRAM_URL = "https://www.instagram.com/nowservicefranca/"
FACEBOOK_URL = "https://www.facebook.com/profile.php?id=61594279160366"
AVALIACAO_GOOGLE_TEXTO = "Já comprou com a gente? Avalie a Now Service no Google"

INSTALACAO_TITULO = "Instalação de Fechadura Digital em Franca | Now Service"
INSTALACAO_DESCRICAO = (
    "Instalação de fechadura digital em Franca/SP e região (raio de 100 km): instalamos a "
    "fechadura que você comprou a partir de R$ 150,00, com garantia de 90 dias. "
    "Fale no WhatsApp (16) 98183-4327."
)


GRUPOS = [
    ("sobrepor", "Sobrepor"),
    ("embutir", "Embutir"),
    ("porta-de-vidro", "Porta de vidro"),
    ("moveis", "Móveis"),
]

REGRAS = [
    "O preço já inclui produto + instalação + configuração (móveis: produto + colocação). "
    "Fechamento pelo WhatsApp, sem pagamento online.",
    "Sob encomenda: o cliente escolhe o modelo, a empresa encomenda e agenda a instalação em até "
    "uma semana após a confirmação. Não há instalação no mesmo dia nem no dia seguinte.",
    "Área: Franca/SP e região, num raio de 100 km. A empresa leva o produto e instala na casa do "
    "cliente; não envia produto pelos Correios.",
    "Horários: segunda a sexta, das 7h às 20h; sábado, das 7h às 13h; domingo e feriados não atende.",
    "Devolução em 7 dias (a empresa retira o produto). Garantia de instalação de 90 dias da Now "
    "Service; depois vale a garantia de fabricação do fabricante, acionada pelo cliente.",
]
EXTRA = (
    "Também instalamos fechadura que você já comprou (a partir de R$ 150,00) e fazemos manutenção "
    "(orçamento pelo WhatsApp)."
)

HEADER_MSG = "Olá, gostaria de solicitar um serviço da Now Service."
FLUTUANTE_MSG = "Olá, gostaria de falar com a Now Service."


def esc(valor) -> str:
    return html.escape(str(valor), quote=True)


def norm_txt(valor) -> str:
    texto = unicodedata.normalize("NFKD", str(valor))
    return "".join(c for c in texto if not unicodedata.combining(c)).lower().strip()


def brl(valor) -> str:
    """Formata o valor exato do CSV em pt-BR, sem recalcular nada."""
    bruto = str(valor).strip()
    if "." in bruto:
        inteiro, dec = bruto.split(".", 1)
        dec = (dec + "00")[:2]
    else:
        inteiro, dec = bruto, "00"
    return f"R$ {int(inteiro):,}".replace(",", ".") + f",{dec}"


def zap(mensagem: str) -> str:
    return f"https://wa.me/{WHATSAPP}?text={quote(mensagem, safe='')}"


def grupo_tipo(tipo: str) -> str:
    t = norm_txt(tipo)
    if "moveis" in t:
        return "moveis"
    if "vidro" in t:
        return "porta-de-vidro"
    if "sobrepor" in t:
        return "sobrepor"
    return "embutir"


def jsonld_script(obj) -> str:
    texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{texto}</script>'


def localbusiness() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "@id": f"{BASE_URL}/#localbusiness",
        "name": "Now Service",
        "description": (
            "Instalação profissional de fechaduras digitais, produtos inteligentes, câmeras Wi-Fi, "
            "automação de portão e carregadores veiculares em Franca e região."
        ),
        "url": f"{BASE_URL}/",
        "telephone": "+5516981834327",
        "sameAs": [
            INSTAGRAM_URL,
            FACEBOOK_URL,
        ],
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Franca",
            "addressRegion": "SP",
            "addressCountry": "BR",
        },
        "areaServed": {
            "@type": "GeoCircle",
            "geoMidpoint": {
                "@type": "GeoCoordinates",
                "latitude": -20.5386,
                "longitude": -47.4008,
            },
            "geoRadius": 100000,
        },
        "openingHoursSpecification": [
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "opens": "07:00",
                "closes": "20:00",
            },
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": "Saturday",
                "opens": "07:00",
                "closes": "13:00",
            },
        ],
    }


def head_html(titulo, descricao, canonical, og_tipo, og_imagem, og_imagem_alt, jsonlds) -> str:
    scripts = "\n    ".join(jsonld_script(obj) for obj in jsonlds)
    return f'''<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{esc(titulo)}</title>
    <meta name="description" content="{esc(descricao)}" />
    <meta name="robots" content="index,follow" />
    <meta name="theme-color" content="#050505" />
    <link rel="icon" href="/favicon.ico" sizes="any" />
    <link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png" />
    <link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180" />
    <link rel="manifest" href="/site.webmanifest" />
    <link rel="canonical" href="{esc(canonical)}" />
    <meta property="og:type" content="{esc(og_tipo)}" />
    <meta property="og:locale" content="pt_BR" />
    <meta property="og:site_name" content="Now Service" />
    <meta property="og:title" content="{esc(titulo)}" />
    <meta property="og:description" content="{esc(descricao)}" />
    <meta property="og:url" content="{esc(canonical)}" />
    <meta property="og:image" content="{esc(og_imagem)}" />
    <meta property="og:image:alt" content="{esc(og_imagem_alt)}" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{esc(titulo)}" />
    <meta name="twitter:description" content="{esc(descricao)}" />
    <meta name="twitter:image" content="{esc(og_imagem)}" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800;900&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="/styles.css" />
    <link rel="stylesheet" href="/brand.css" />
    <link rel="stylesheet" href="/catalogo.css" />
    {scripts}
  </head>'''


def nav_link(href, label, chave, ativo):
    classe = ' class="active"' if ativo == chave else ""
    aria = ' aria-current="page"' if ativo == chave else ""
    return f'<a{classe} href="{href}"{aria}>{label}</a>'


def redes_sociais_html() -> str:
    """Os dois ícones das redes sociais (preto e amarelo), usados no topo e no rodapé."""
    instagram = (
        '<a class="social-link" href="' + INSTAGRAM_URL + '" target="_blank" rel="noopener" '
        'aria-label="Instagram da Now Service (@nowservicefranca)">'
        '<svg viewBox="0 0 448 512" aria-hidden="true" focusable="false"><path fill="currentColor" '
        'd="M224.1 141c-63.6 0-114.9 51.3-114.9 114.9s51.3 114.9 114.9 114.9S339 319.5 339 255.9 '
        '287.7 141 224.1 141zm0 189.6c-41.1 0-74.7-33.5-74.7-74.7s33.5-74.7 74.7-74.7 74.7 33.5 74.7 '
        '74.7-33.6 74.7-74.7 74.7zm146.4-194.3c0 14.9-12 26.8-26.8 26.8-14.9 0-26.8-12-26.8-26.8s12-26.8 '
        '26.8-26.8 26.8 12 26.8 26.8zm76.1 27.2c-1.7-35.9-9.9-67.7-36.2-93.9-26.2-26.2-58-34.4-93.9-36.2'
        '-37-2.1-147.9-2.1-184.9 0-35.8 1.7-67.6 9.9-93.9 36.1s-34.4 58-36.2 93.9c-2.1 37-2.1 147.9 0 '
        '184.9 1.7 35.9 9.9 67.7 36.2 93.9s58 34.4 93.9 36.2c37 2.1 147.9 2.1 184.9 0 35.9-1.7 67.7-9.9 '
        '93.9-36.2 26.2-26.2 34.4-58 36.2-93.9 2.1-37 2.1-147.8 0-184.8zM398.8 388c-7.8 19.6-22.9 34.7-42.6 '
        '42.6-29.5 11.7-99.5 9-132.1 9s-102.7 2.6-132.1-9c-19.6-7.8-34.7-22.9-42.6-42.6-11.7-29.5-9-99.5-9'
        '-132.1s-2.6-102.7 9-132.1c7.8-19.6 22.9-34.7 42.6-42.6 29.5-11.7 99.5-9 132.1-9s102.7-2.6 132.1 9'
        'c19.6 7.8 34.7 22.9 42.6 42.6 11.7 29.5 9 99.5 9 132.1s2.7 102.7-9 132.1z"/></svg></a>'
    )
    facebook = (
        '<a class="social-link" href="' + FACEBOOK_URL + '" target="_blank" rel="noopener" '
        'aria-label="Facebook da Now Service">'
        '<svg viewBox="0 0 320 512" aria-hidden="true" focusable="false"><path fill="currentColor" '
        'd="M279.14 288l14.22-92.66h-88.91v-60.13c0-25.35 12.42-50.06 52.24-50.06h40.42V6.26S260.43 0 '
        '225.36 0c-73.22 0-121.08 44.38-121.08 124.72v70.62H22.89V288h81.39v224h100.17V288z"/></svg></a>'
    )
    return (
        '<div class="social-links" role="group" aria-label="Redes sociais da Now Service">'
        + instagram + facebook + '</div>'
    )


def header_html(ativo="produtos") -> str:
    return f'''<header class="site-header" id="inicio">
      <a class="brand" href="/" aria-label="Now Service - início"><img src="/assets/logo-now-service-oficial.png" alt="Now Service" width="178" height="60" /></a>
      <button class="menu-toggle" type="button" aria-label="Abrir menu" aria-expanded="false" aria-controls="menu-principal">☰</button>
      <nav class="navigation" id="menu-principal" aria-label="Navegação principal">
        {nav_link("/", "Início", "inicio", ativo)}
        {nav_link("/#servicos", "Soluções", "solucoes", ativo)}
        {nav_link(CATALOGO_PATH, "Produtos", "produtos", ativo)}
        {nav_link(AVALIACOES_PATH, "Avaliações", "avaliacoes", ativo)}
        {nav_link("/#como-funciona", "Como funciona", "como", ativo)}
        {nav_link("/#contato", "Contato", "contato", ativo)}
      </nav>
      <div class="header-redes">{redes_sociais_html()}</div>
      <a class="button button-header" href="{zap(HEADER_MSG)}">Solicitar serviço <span>↗</span></a>
    </header>'''


def footer_html() -> str:
    return f'''<footer class="footer">
      <a class="brand" href="/" aria-label="Now Service - início"><img src="/assets/logo-now-service-oficial.png" alt="Now Service" width="178" height="60" /></a>
      <p>Tecnologia instalada na sua casa.</p>
      <div class="footer-links">
        <a href="/#servicos">Soluções</a>
        <a href="{CATALOGO_PATH}">Produtos</a>
        <a href="{INSTALACAO_PATH}">Instalação</a>
        <a href="{AVALIACOES_PATH}">Avaliações</a>
        <a href="/#como-funciona">Como funciona</a>
        <a href="{zap(FLUTUANTE_MSG)}">WhatsApp</a>
        <a href="mailto:atendimento@nowservice.com.br">E-mail</a>
        <a href="{PRIVACIDADE_PATH}">Privacidade</a>
        <a href="{TERMOS_PATH}">Termos de uso</a>
        <a href="{EXCLUSAO_PATH}">Exclusão de dados</a>
      </div>
      <div class="footer-atendimento">
        <div class="footer-atendimento-texto">
          <p class="footer-atendimento-titulo">Atendimento em Franca/SP e região</p>
          <p>Raio de 100 km · atendimento no local do cliente.</p>
        </div>
        <a class="footer-avaliar" href="{GOOGLE_REVIEW_URL}" target="_blank" rel="noopener">{AVALIACAO_GOOGLE_TEXTO}</a>
        {redes_sociais_html()}
      </div>
      <small>Contato: <a href="mailto:atendimento@nowservice.com.br">atendimento@nowservice.com.br</a> · Região de atendimento: <strong>Franca/SP e região (raio de 100 km)</strong> · © 2026 Now Service. Todos os direitos reservados.</small>
    </footer>'''


def whatsapp_flutuante_html() -> str:
    return f'''<a class="whatsapp-flutuante" href="{zap(FLUTUANTE_MSG)}" target="_blank" rel="noopener" aria-label="Falar no WhatsApp com a Now Service">
      <svg viewBox="0 0 448 512" aria-hidden="true" focusable="false"><path fill="currentColor" d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg>
    </a>'''


def derivar(produto: dict, dims: dict) -> dict:
    marca = produto["marca"].strip()
    modelo = produto["modelo"].strip()
    slug = produto["slug_sugerido"].strip()
    tipo = produto["tipo"].strip()
    codigo = produto["codigo"].strip()
    grupo = grupo_tipo(tipo)
    movel = grupo == "moveis"
    verbo = "colocada" if movel else "instalada"

    produto_nome = (
        f"Fechadura Eletrônica para Móveis {marca} {modelo}"
        if movel
        else f"Fechadura Digital {marca} {modelo}"
    )
    h1 = (
        f"Fechadura Eletrônica para Móveis {marca} {modelo} Colocada em Franca"
        if movel
        else f"Fechadura Digital {marca} {modelo} Instalada em Franca"
    )
    title = (
        f"Fechadura para Móveis {marca} {modelo} em Franca | Now Service"
        if movel
        else f"Fechadura Digital {marca} {modelo} Instalada em Franca | Now Service"
    )
    parcela = brl(produto["parcela_12x"])
    avista = brl(produto["preco_avista"])
    total = brl(produto["preco_total"])

    if movel:
        meta = (
            f"Fechadura {marca} {modelo} colocada em Franca e região (100 km): 12x de {parcela} ou "
            f"{avista} à vista, já colocada. Compre pelo WhatsApp {WHATS_NUM}."
        )
    else:
        meta = (
            f"Fechadura digital {marca} {modelo} instalada em Franca e região (100 km): 12x de "
            f"{parcela} ou {avista} à vista, já instalada. Compre pelo WhatsApp {WHATS_NUM}."
        )

    alt_base = (
        f"Fechadura eletrônica para móveis {marca} {modelo} colocada em Franca pela Now Service"
        if movel
        else f"Fechadura digital {marca} {modelo} instalada em Franca pela Now Service"
    )
    sufixos = ["", " — vista frontal", " — instalada no móvel" if movel else " — instalada na porta"]

    imagens = []
    for idx, chave in enumerate(("foto", "foto2", "foto3")):
        rel = produto[chave].strip()
        if not rel:
            continue
        nome = f"{slug}.jpg" if idx == 0 else f"{slug}-{idx + 1}.jpg"
        largura, altura = dims[nome]
        imagens.append(
            {
                "src": f"/assets/catalogo/{nome}",
                "abs": f"{BASE_URL}/assets/catalogo/{nome}",
                "alt": alt_base + sufixos[idx],
                "width": largura,
                "height": altura,
            }
        )

    mensagem = (
        f"Olá! Vi no site a fechadura {marca} {modelo} (12x de {parcela} ou {avista} à vista, "
        f"já {verbo}) e quero comprar. Pode me passar os detalhes?"
    )

    return {
        "slug": slug,
        "marca": marca,
        "modelo": modelo,
        "tipo": tipo,
        "codigo": codigo,
        "grupo": grupo,
        "movel": movel,
        "verbo": verbo,
        "selo": "JÁ COLOCADA" if movel else "JÁ INSTALADA",
        "produto_nome": produto_nome,
        "h1": h1,
        "title": title,
        "meta": meta,
        "parcela": parcela,
        "avista": avista,
        "total": total,
        "linha12x": f"12x no cartão · à vista {avista}",
        "apoio": (
            f"Preço final já {verbo} e configurada: {total} "
            f"({'produto + colocação' if movel else 'produto + instalação'})."
        ),
        "whatsapp": zap(mensagem),
        "imagens": imagens,
        "recursos": [r.strip() for r in produto["recursos"].split(";") if r.strip()],
        "canonical": f"{BASE_URL}/{slug}/",
        "path": f"/{slug}/",
    }


def faqs_de(info: dict) -> list[tuple[str, str]]:
    marca, modelo = info["marca"], info["modelo"]
    if info["movel"]:
        q1 = f"O preço da {marca} {modelo} já inclui a colocação?"
        a1 = "Sim, é o preço final: produto + colocação, em Franca e região (raio de 100 km)."
    else:
        q1 = f"O preço da {marca} {modelo} já inclui a instalação?"
        a1 = "Sim, é o preço final: fechadura + instalação + configuração, em Franca e região (raio de 100 km)."
    return [
        (q1, a1),
        (
            "Vocês têm em estoque? Em quanto tempo instalam?",
            "Trabalhamos sob encomenda: após a confirmação no WhatsApp, a instalação é agendada em até uma semana.",
        ),
        (
            "Posso parcelar?",
            "Sim, em 12x no cartão pelo valor em destaque, ou à vista com 5% a menos.",
        ),
        (
            "Quais cidades vocês atendem?",
            "Franca/SP e região, num raio de 100 km. Em dúvida, confirma no WhatsApp.",
        ),
        (
            "E a garantia?",
            "Garantia de instalação de 90 dias da Now Service e, depois, a garantia de fabricação do "
            "fabricante. Devolução em 7 dias, com retirada pela empresa.",
        ),
        (
            "Já comprei minha fechadura na internet. Vocês instalam?",
            "Instalamos qualquer marca, a partir de R$ 150,00. Chama no WhatsApp com o modelo e uma foto da porta.",
        ),
    ]


def card_html(produto: dict, info: dict, ordem: int, heading: str = "h2") -> str:
    img = info["imagens"][0]
    busca = norm_txt(
        f"{produto['marca']} {produto['modelo']} {produto['codigo']} {produto['titulo']}"
    )
    return f'''<a class="produto-card" href="{esc(info['path'])}" data-slug="{esc(info['slug'])}" data-marca="{esc(info['marca'])}" data-tipo-grupo="{info['grupo']}" data-busca="{esc(busca)}" data-preco="{esc(produto['preco_total'].strip())}" data-ordem="{ordem}" aria-label="Ver detalhes: {esc(info['produto_nome'])}">
            <div class="produto-card-foto">
              <img src="{esc(img['src'])}" alt="{esc(img['alt'])}" width="{img['width']}" height="{img['height']}" loading="lazy" decoding="async" />
              <span class="selo-instalada">{esc(info['selo'])}</span>
            </div>
            <div class="produto-card-corpo">
              <p class="produto-marca">{esc(info['marca'])}</p>
              <{heading} class="produto-modelo">{esc(info['modelo'])}</{heading}>
              <p class="produto-vitrine">{esc(produto['titulo'].strip())}</p>
              <div class="produto-card-preco">
                <strong class="preco-parcela">{esc(info['parcela'])}</strong>
                <span class="preco-detalhe">{esc(info['linha12x'])}</span>
              </div>
              <span class="button produto-card-botao">Ver detalhes <span>→</span></span>
            </div>
          </a>'''


def catalogo_html(produtos: list[dict], infos: list[dict]) -> str:
    cards = "\n".join(
        card_html(p, infos[i], i + 1, heading="h2") for i, p in enumerate(produtos)
    )

    marcas = []
    for p in produtos:
        if p["marca"].strip() not in marcas:
            marcas.append(p["marca"].strip())
    chips = '<button type="button" class="chip" data-marca="todas" aria-pressed="true">Todas</button>' + "".join(
        f'<button type="button" class="chip" data-marca="{esc(m)}" aria-pressed="false">{esc(m)}</button>'
        for m in marcas
    )
    grupos_presentes = [g for g, _ in GRUPOS if any(i["grupo"] == g for i in infos)]
    opcoes_tipo = '<option value="todos">Todos os tipos</option>' + "".join(
        f'<option value="{g}">{label}</option>' for g, label in GRUPOS if g in grupos_presentes
    )

    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Fechaduras Digitais Instaladas em Franca",
        "url": CATALOGO_URL,
        "numberOfItems": len(produtos),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "url": infos[i]["canonical"],
                "name": infos[i]["produto_nome"],
            }
            for i in range(len(produtos))
        ],
    }
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Produtos", "item": CATALOGO_URL},
        ],
    }

    dados = {"catalogo": CATALOGO_PATH, "produtos": {}}
    for p, info in zip(produtos, infos):
        dados["produtos"][info["slug"]] = {
            "slug": info["slug"],
            "marca": info["marca"],
            "modelo": info["modelo"],
            "titulo": p["titulo"].strip(),
            "descricao": p["descricao"].strip(),
            "recursos": info["recursos"],
            "tipo": info["tipo"],
            "codigo": info["codigo"],
            "selo": info["selo"],
            "movel": info["movel"],
            "url": info["path"],
            "whatsapp": info["whatsapp"],
            "parcela": info["parcela"],
            "avista": info["avista"],
            "total": info["total"],
            "linha12x": info["linha12x"],
            "apoio": info["apoio"],
            "imagens": [
                {
                    "src": im["src"],
                    "alt": im["alt"],
                    "width": im["width"],
                    "height": im["height"],
                }
                for im in info["imagens"]
            ],
            "regras": REGRAS,
            "extra": EXTRA,
        }
    json_data = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    titulo = "Fechaduras Digitais Instaladas em Franca | Now Service"
    descricao = (
        "Fechaduras digitais Intelbras e Papaiz já instaladas em Franca e região, com instalação "
        f"inclusa: 12x no cartão ou à vista. Compre pelo WhatsApp {WHATS_NUM}."
    )
    og_img = infos[0]["imagens"][0]

    return f'''{head_html(titulo, descricao, CATALOGO_URL, "website", og_img["abs"], og_img["alt"], [localbusiness(), item_list, breadcrumb])}
  <body>
    {header_html("produtos")}

    <main class="catalogo-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li aria-current="page">Produtos</li>
        </ol>
      </nav>

      <section class="catalogo-hero" aria-labelledby="catalogo-titulo">
        <p class="eyebrow">Catálogo de fechaduras digitais</p>
        <h1 id="catalogo-titulo">Fechaduras Digitais <em>Instaladas em Franca</em></h1>
        <p class="catalogo-intro">Fechadura digital já instalada em Franca e região, num raio de 100 km. Trabalhamos sob encomenda: após a confirmação no WhatsApp, a instalação é agendada em até uma semana. O preço já inclui produto, instalação e configuração.</p>
      </section>

      <section class="catalogo-ferramentas" aria-label="Filtrar e ordenar produtos">
        <div class="filtro-grupo filtro-marcas">
          <span class="filtro-rotulo" id="rotulo-marca">Marca</span>
          <div class="chips" role="group" aria-labelledby="rotulo-marca">{chips}</div>
        </div>
        <div class="filtro-grupo">
          <label class="filtro-rotulo" for="filtro-tipo">Tipo</label>
          <select id="filtro-tipo">{opcoes_tipo}</select>
        </div>
        <div class="filtro-grupo">
          <label class="filtro-rotulo" for="filtro-busca">Buscar modelo</label>
          <input id="filtro-busca" type="search" placeholder="Ex.: FR 101 V" autocomplete="off" />
        </div>
        <div class="filtro-grupo">
          <label class="filtro-rotulo" for="filtro-ordenar">Ordenar por preço</label>
          <select id="filtro-ordenar">
            <option value="padrao">Relevância</option>
            <option value="menor">Menor preço</option>
            <option value="maior">Maior preço</option>
          </select>
        </div>
      </section>

      <p class="catalogo-contagem" id="catalogo-contagem" aria-live="polite">{len(produtos)} fechaduras</p>

      <div class="catalogo-grade" id="catalogo-grade">
{cards}
      </div>

      <p class="catalogo-vazio" id="catalogo-vazio" hidden>Nenhuma fechadura encontrada com esses filtros. <button type="button" class="link-botao" id="limpar-filtros">Limpar filtros</button></p>

      <section class="catalogo-info" aria-labelledby="titulo-condicoes">
        <h2 id="titulo-condicoes">Condições e regras</h2>
        <ul class="lista-regras">
          {"".join(f'<li>{esc(r)}</li>' for r in REGRAS)}
        </ul>
        <p class="catalogo-extra">{esc(EXTRA)}</p>
        <p class="catalogo-extra">Instalação de fechadura digital comprada pelo cliente: <a href="{INSTALACAO_PATH}">veja como funciona a instalação de fechadura digital em Franca</a> — a partir de R$ 150,00, com garantia de instalação de 90 dias.</p>
      </section>
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}

    <div class="modal-overlay" id="produto-modal" role="dialog" aria-modal="true" aria-labelledby="modal-titulo" hidden>
      <div class="modal-caixa">
        <button type="button" class="modal-fechar" aria-label="Fechar">×</button>
        <div class="modal-conteudo" id="modal-conteudo"></div>
        <div class="modal-cta" id="modal-cta"></div>
      </div>
    </div>

    <script id="catalogo-dados" type="application/json">{json_data}</script>
    <script src="/catalogo.js" defer></script>
  </body>
</html>
'''


def relacionados_de(produto: dict, produtos: list[dict], infos: list[dict]) -> list[int]:
    indice = {p["slug_sugerido"]: i for i, p in enumerate(produtos)}
    atual = indice[produto["slug_sugerido"]]
    preco = float(produto["preco_total"])
    indice_atual = atual

    def chave(i):
        q = produtos[i]
        mesma_marca = 0 if q["marca"] == produto["marca"] else 1
        return (mesma_marca, abs(float(q["preco_total"]) - preco))

    candidatos = [i for i in range(len(produtos)) if i != indice_atual]
    candidatos.sort(key=chave)
    return candidatos[:4]


def produto_html(
    produto: dict, info: dict, produtos: list[dict], infos: list[dict], relacionados: list[int]
) -> str:
    imagens = info["imagens"]
    faqs = faqs_de(info)
    galeria_principal = imagens[0]

    thumbs = ""
    if len(imagens) > 1:
        botoes = []
        for i, im in enumerate(imagens):
            botoes.append(
                f'<button type="button" class="galeria-thumb" data-src="{esc(im["src"])}" '
                f'data-alt="{esc(im["alt"])}" data-width="{im["width"]}" data-height="{im["height"]}" '
                f'aria-label="Ver foto {i + 1} de {len(imagens)}" aria-pressed="{"true" if i == 0 else "false"}">'
                f'<img src="{esc(im["src"])}" alt="{esc(im["alt"])}" width="{im["width"]}" height="{im["height"]}" '
                f'loading="lazy" decoding="async" /></button>'
            )
        thumbs = f'<div class="galeria-thumbs" role="group" aria-label="Fotos do produto">{"".join(botoes)}</div>'

    recursos = "".join(f"<li>{esc(r)}</li>" for r in info["recursos"])
    regras = "".join(f"<li>{esc(r)}</li>" for r in REGRAS)
    faq_html = "".join(
        f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faqs
    )

    relacionados_html = []
    for i in relacionados:
        q = produtos[i]
        qi = infos[i]
        img = qi["imagens"][0]
        relacionados_html.append(
            f'<a class="relacionado-card" href="{esc(qi["path"])}">'
            f'<img src="{esc(img["src"])}" alt="{esc(img["alt"])}" width="{img["width"]}" height="{img["height"]}" loading="lazy" decoding="async" />'
            f'<span class="produto-marca">{esc(qi["marca"])}</span>'
            f'<strong>{esc(qi["modelo"])}</strong>'
            f'<span class="relacionado-parcela">{esc(qi["parcela"])}</span>'
            f'<span class="relacionado-detalhe">12x no cartão · à vista {esc(qi["avista"])}</span>'
            f"</a>"
        )

    product_schema = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": info["produto_nome"],
        "brand": {"@type": "Brand", "name": info["marca"]},
        "sku": info["codigo"],
        "description": produto["descricao"].strip(),
        "image": [im["abs"] for im in imagens],
        "url": info["canonical"],
        "offers": {
            "@type": "Offer",
            "url": info["canonical"],
            "price": produto["preco_total"].strip(),
            "priceCurrency": "BRL",
            "availability": "https://schema.org/PreOrder",
            "itemCondition": "https://schema.org/NewCondition",
            "seller": {
                "@type": "Organization",
                "name": "Now Service",
                "url": f"{BASE_URL}/",
                "telephone": "+5516981834327",
            },
        },
    }
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Produtos", "item": CATALOGO_URL},
            {"@type": "ListItem", "position": 3, "name": f"{info['marca']} {info['modelo']}", "item": info["canonical"]},
        ],
    }

    return f'''{head_html(info["title"], info["meta"], info["canonical"], "product", galeria_principal["abs"], galeria_principal["alt"], [product_schema, localbusiness(), faq_schema, breadcrumb_schema])}
  <body>
    {header_html("produtos")}

    <main class="produto-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li><a href="{CATALOGO_PATH}">Produtos</a></li>
          <li aria-current="page">{esc(info["marca"])} {esc(info["modelo"])}</li>
        </ol>
      </nav>

      <header class="produto-cabecalho">
        <p class="produto-marca">{esc(info["marca"])}</p>
        <h1>{esc(info["h1"])}</h1>
        <p class="produto-vitrine">{esc(produto["titulo"].strip())}</p>
      </header>

      <div class="produto-topo">
        <div class="produto-galeria">
          <figure class="galeria-principal">
            <span class="selo-instalada">{esc(info["selo"])}</span>
            <img id="galeria-imagem" src="{esc(galeria_principal["src"])}" alt="{esc(galeria_principal["alt"])}" width="{galeria_principal["width"]}" height="{galeria_principal["height"]}" loading="eager" fetchpriority="high" decoding="async" />
          </figure>
          {thumbs}
        </div>

        <div class="produto-compra">
          <div class="produto-preco-destaque">
            <strong class="preco-parcela">{esc(info["parcela"])}</strong>
            <span class="preco-detalhe">{esc(info["linha12x"])}</span>
            <p class="preco-apoio">{esc(info["apoio"])}</p>
          </div>
          <a class="button produto-comprar" href="{esc(info["whatsapp"])}" target="_blank" rel="noopener">QUERO ESSA — COMPRAR NO WHATSAPP →</a>
          <p class="produto-pagamento">Fechamento pelo WhatsApp, sem pagamento online. Sob encomenda: a instalação é agendada em até uma semana após a confirmação.</p>
          <a class="link-produto" href="{CATALOGO_PATH}">← Ver todas as fechaduras digitais</a>
        </div>
      </div>

      <section class="produto-secao" aria-labelledby="titulo-descricao">
        <h2 id="titulo-descricao">Descrição</h2>
        <p>{esc(produto["descricao"].strip())}</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-recursos">
        <h2 id="titulo-recursos">Recursos</h2>
        <ul class="lista-recursos">{recursos}</ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-ficha">
        <h2 id="titulo-ficha">Ficha</h2>
        <dl class="produto-ficha-lista">
          <dt>Tipo de instalação</dt><dd>{esc(info["tipo"])}</dd>
          <dt>Código</dt><dd>{esc(info["codigo"])}</dd>
        </dl>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-regras">
        <h2 id="titulo-regras">Regras e condições</h2>
        <ul class="lista-regras">{regras}</ul>
        <p class="produto-extra">{esc(EXTRA)}</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-faq">
        <h2 id="titulo-faq">Perguntas frequentes</h2>
        <div class="faq-lista">{faq_html}</div>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-relacionados">
        <h2 id="titulo-relacionados">Modelos relacionados</h2>
        <div class="relacionados-grid">{"".join(relacionados_html)}</div>
      </section>

      <section class="produto-cta-final" aria-labelledby="titulo-cta-final">
        <h2 id="titulo-cta-final">Pronto para instalar?</h2>
        <p>Fale no WhatsApp com o modelo {esc(info["marca"])} {esc(info["modelo"])} e receba os detalhes.</p>
        <a class="button" href="{esc(info["whatsapp"])}" target="_blank" rel="noopener">QUERO ESSA — COMPRAR NO WHATSAPP →</a>
      </section>
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}
    <script src="/catalogo.js" defer></script>
  </body>
</html>
'''


def schema_avaliacoes() -> dict:
    schema = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "@id": f"{BASE_URL}/#empresa",
        "name": "Now Service",
        "url": f"{BASE_URL}/",
        "telephone": "+55-16-98183-4327",
        "sameAs": [
            INSTAGRAM_URL,
            FACEBOOK_URL,
        ],
        "aggregateRating": {
            "@type": "AggregateRating",
            "ratingValue": AVALIACOES_NOTA,
            "reviewCount": AVALIACOES_TOTAL,
            "bestRating": "5",
            "worstRating": "1",
        },
    }
    if AVALIACOES_REVIEWS:
        schema["review"] = []
        for avaliacao in AVALIACOES_REVIEWS:
            review = {
                "@type": "Review",
                "author": {"@type": "Person", "name": str(avaliacao["autor"])},
                "reviewRating": {
                    "@type": "Rating",
                    "ratingValue": str(avaliacao["nota"]),
                    "bestRating": "5",
                },
                "reviewBody": str(avaliacao["texto"]),
            }
            if avaliacao.get("data"):
                review["datePublished"] = str(avaliacao["data"])
            schema["review"].append(review)
    return schema


def avaliacoes_html() -> str:
    og_img = f"{BASE_URL}/assets/hero-now-service-casa-alto-padrao.jpg"
    nota_numero = int(round(float(AVALIACOES_NOTA)))
    estrelas = "★" * nota_numero + "☆" * max(0, 5 - nota_numero)
    nota_br = AVALIACOES_NOTA.replace(".", ",")
    total_label = f"{AVALIACOES_TOTAL} {'avaliação' if AVALIACOES_TOTAL == '1' else 'avaliações'}"
    cards = []
    for avaliacao in AVALIACOES_REVIEWS:
        nota = int(round(float(avaliacao["nota"])))
        estrelas_review = "★" * nota + "☆" * max(0, 5 - nota)
        cards.append(
            f'''<article class="avaliacao-card">
          <header class="avaliacao-topo">
            <div>
              <p class="avaliacao-autor"><strong>{esc(avaliacao["autor"])}</strong></p>
              <p class="avaliacao-fonte">Avaliação publicada no {esc(AVALIACOES_FONTE)}</p>
            </div>
            <span class="estrelas" role="img" aria-label="{nota} de 5 estrelas"><span aria-hidden="true">{estrelas_review}</span></span>
          </header>
          <blockquote><p>“{esc(avaliacao["texto"])}”</p></blockquote>
        </article>'''
        )
    if not cards:
        cards.append(
            '<p class="catalogo-vazio">As avaliações estão disponíveis no perfil da Now Service no Google.</p>'
        )
    cards_html = "\n        ".join(cards)
    return f'''{head_html(
        AVALIACOES_TITULO,
        AVALIACOES_DESCRICAO,
        AVALIACOES_URL,
        "website",
        og_img,
        "Veículo da Now Service em frente a uma residência de alto padrão",
        [schema_avaliacoes()],
    )}
  <body>
    {header_html("avaliacoes")}

    <main class="avaliacoes-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li aria-current="page">Avaliações</li>
        </ol>
      </nav>

      <section class="avaliacoes-hero" aria-labelledby="avaliacoes-titulo">
        <p class="eyebrow">Prova social</p>
        <h1 id="avaliacoes-titulo">Avaliações de clientes em Franca e região</h1>
        <p class="catalogo-intro">A Now Service atende Franca/SP e região num raio de 100 km com instalação de fechaduras digitais Intelbras e Papaiz, instalação de fechadura comprada pelo cliente, manutenção, automação residencial e manutenção elétrica. Abaixo estão as avaliações publicadas no perfil da empresa no Google.</p>
      </section>

      <section class="avaliacoes-resumo" aria-label="Resumo das avaliações">
        <div class="avaliacoes-nota">
          <strong>{nota_br}</strong>
          <span class="estrelas" role="img" aria-label="{nota_br} de 5 estrelas"><span aria-hidden="true">{estrelas}</span></span>
        </div>
        <div class="avaliacoes-fonte">
          <p><strong>{total_label} no {esc(AVALIACOES_FONTE)}</strong></p>
          <p>Fonte: perfil da Now Service no {esc(AVALIACOES_FONTE)} · Última atualização: {AVALIACOES_ATUALIZADO}</p>
        </div>
      </section>

      <section class="avaliacoes-lista" aria-labelledby="titulo-avaliacoes-clientes">
        <h2 id="titulo-avaliacoes-clientes">Avaliações reais de clientes</h2>
        {cards_html}
        <p class="avaliacoes-nota-rodape">As avaliações desta página são as publicadas no perfil da Now Service no Google. Nenhuma avaliação, nome ou texto é criado ou editado por nós.</p>

        <div class="avaliacoes-cta">
          <a class="button" href="{GOOGLE_REVIEW_URL}" target="_blank" rel="noopener">Avaliar a Now Service no Google</a>
          <a class="button" href="{zap(FLUTUANTE_MSG)}" target="_blank" rel="noopener">Falar no WhatsApp <span>→</span></a>
        </div>
      </section>

      <section class="avaliacoes-servicos" aria-labelledby="titulo-servicos-avaliacoes">
        <h2 id="titulo-servicos-avaliacoes">Serviços avaliados pelos clientes</h2>
        <p>A Now Service atende Franca/SP e região num raio de 100 km. Entre os serviços estão fechaduras digitais já instaladas (Intelbras e Papaiz), instalação da fechadura comprada pelo cliente a partir de R$ 150,00, manutenção, automação residencial e manutenção elétrica.</p>
        <p>Veja o catálogo completo em <a href="{CATALOGO_PATH}">Fechaduras Digitais Instaladas em Franca</a> ou fale com a equipe pelo WhatsApp (16) 98183-4327.</p>
      </section>

      <section class="avaliacoes-atendimento" aria-labelledby="titulo-atendimento-avaliacoes">
        <div>
          <p class="eyebrow">Atendimento</p>
          <h2 id="titulo-atendimento-avaliacoes">Franca/SP e região</h2>
          <p>Raio de 100 km · atendimento no local do cliente.</p>
        </div>
        <a class="button" href="{GOOGLE_REVIEW_URL}" target="_blank" rel="noopener">{AVALIACAO_GOOGLE_TEXTO}</a>
      </section>
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}
    <script src="/catalogo.js" defer></script>
  </body>
</html>
'''


def llms_txt() -> str:
    nota_br = AVALIACOES_NOTA.replace(".", ",")
    total_label = f"{AVALIACOES_TOTAL} {'avaliação' if AVALIACOES_TOTAL == '1' else 'avaliações'}"
    linhas_avaliacoes = "".join(
        f"- Avaliação real: “{avaliacao['texto']}” — {avaliacao['autor']}, "
        f"{avaliacao['nota']} estrelas no {AVALIACOES_FONTE}.\n"
        for avaliacao in AVALIACOES_REVIEWS
    )
    return f"""# Now Service

Empresa de instalação e manutenção em Franca/SP, Brasil.
Atendimento em Franca/SP e região num raio de 100 km.

## Serviços
- Fechaduras digitais já instaladas (Intelbras e Papaiz), com instalação e configuração inclusas
- Instalação de fechadura comprada pelo cliente, a partir de R$ 150,00
- Manutenção de fechaduras digitais
- Automação residencial
- Manutenção elétrica

## Contato
- Telefone/WhatsApp: (16) 98183-4327 — https://wa.me/5516981834327
- Site: {BASE_URL}/
- Instagram: {INSTAGRAM_URL}
- Facebook: {FACEBOOK_URL}

## Catálogo e avaliações
- Catálogo de fechaduras digitais: {CATALOGO_URL}
- Instalação de fechadura digital em Franca: {INSTALACAO_URL}
- Página de avaliações: {AVALIACOES_URL}
- Avaliar a Now Service no Google: {GOOGLE_REVIEW_URL}

## Páginas legais
- Política de Privacidade: {PRIVACIDADE_URL}
- Termos de Uso: {TERMOS_URL}
- Exclusão de Dados: {EXCLUSAO_URL}

## Avaliações
- Nota média no {AVALIACOES_FONTE}: {nota_br} de 5 ({total_label}), segundo o perfil da Now Service no {AVALIACOES_FONTE}.
{linhas_avaliacoes.rstrip()}
- Última atualização desta página e deste arquivo: {AVALIACOES_ATUALIZADO}.
"""


def faqs_instalacao() -> list[tuple[str, str]]:
    return [
        (
            "Quanto custa a instalação de fechadura digital em Franca?",
            "A instalação da fechadura digital que você já comprou começa em R$ 150,00. "
            "O valor final depende do modelo da fechadura e das condições da porta e é "
            "informado pelo WhatsApp depois da avaliação das fotos.",
        ),
        (
            "Comprei a fechadura pela internet. A Now Service instala?",
            "Sim. Se você comprou a fechadura digital em uma loja online, envie fotos da "
            "fechadura e da porta pelo WhatsApp (16) 98183-4327. Conferimos a possibilidade "
            "de instalação e combinamos o orçamento e o agendamento.",
        ),
        (
            "Se eu comprar a fechadura com a Now Service, pago a instalação à parte?",
            "Não. No catálogo da Now Service, o preço de cada fechadura digital já inclui o "
            "produto, a instalação e a configuração.",
        ),
        (
            "Qual é a garantia da instalação?",
            "A Now Service dá 90 dias de garantia de instalação. Depois desse prazo, vale a "
            "garantia de fabricação do fabricante, acionada pelo cliente.",
        ),
        (
            "A Now Service atende fora de Franca?",
            "Atendemos em Franca/SP e região, num raio de 100 km, no local do cliente.",
        ),
        (
            "Vocês instalam no mesmo dia? Atendem porta de vidro e chaveiro geral?",
            "Não há instalação no mesmo dia: o agendamento é combinado pelo WhatsApp conforme "
            "a disponibilidade. A instalação em porta de vidro é orçada à parte, sem preço "
            "fixo publicado. Não atendemos serviços de chaveiro geral.",
        ),
    ]


def instalacao_html() -> str:
    faqs = faqs_instalacao()
    faq_html = "".join(
        f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faqs
    )
    service_schema = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": "Instalação de fechadura digital em Franca e região",
        "serviceType": "Instalação de fechadura digital",
        "description": (
            "Instalação de fechadura digital em Franca/SP e região, num raio de 100 km, "
            "incluindo fechadura comprada pelo cliente a partir de R$ 150,00, com garantia "
            "de instalação de 90 dias."
        ),
        "provider": {
            "@type": "LocalBusiness",
            "@id": f"{BASE_URL}/#localbusiness",
            "name": "Now Service",
            "url": f"{BASE_URL}/",
            "telephone": "+5516981834327",
        },
        "areaServed": {
            "@type": "GeoCircle",
            "geoMidpoint": {
                "@type": "GeoCoordinates",
                "latitude": -20.5386,
                "longitude": -47.4008,
            },
            "geoRadius": 100000,
        },
        "offers": {
            "@type": "Offer",
            "url": INSTALACAO_URL,
            "priceCurrency": "BRL",
            "price": "150.00",
            "priceSpecification": {
                "@type": "PriceSpecification",
                "priceCurrency": "BRL",
                "minPrice": "150.00",
                "description": "A partir de R$ 150,00 para instalação de fechadura digital comprada pelo cliente",
            },
        },
    }
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{BASE_URL}/"},
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Instalação de fechadura digital",
                "item": INSTALACAO_URL,
            },
        ],
    }
    msg_orcamento = zap("Olá! Gostaria de um orçamento para instalação de fechadura digital.")
    msg_fotos = zap(
        "Olá! Comprei uma fechadura digital e gostaria de enviar fotos para avaliar a instalação."
    )
    og_img = f"{BASE_URL}/assets/hero-now-service-casa-alto-padrao.jpg"
    og_alt = "Veículo da Now Service em frente a uma residência de alto padrão"

    return f'''{head_html(INSTALACAO_TITULO, INSTALACAO_DESCRICAO, INSTALACAO_URL, "website", og_img, og_alt, [localbusiness(), service_schema, faq_schema, breadcrumb_schema])}
  <body>
    {header_html("produtos")}

    <main class="catalogo-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li aria-current="page">Instalação de fechadura digital</li>
        </ol>
      </nav>

      <section class="catalogo-hero" aria-labelledby="instalacao-titulo">
        <p class="eyebrow">Serviço de instalação</p>
        <h1 id="instalacao-titulo">Instalação de <em>fechadura digital</em> em Franca</h1>
        <p class="catalogo-intro">Instalamos a fechadura digital que você já comprou, em Franca/SP e região num raio de 100 km, com atendimento no local do cliente e garantia de instalação de 90 dias. Envie fotos pelo WhatsApp (16) 98183-4327 e receba o orçamento.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-preco">
        <h2 id="titulo-preco">Quanto custa instalar a fechadura</h2>
        <p>A instalação da fechadura digital que você já tem ou comprou em outra loja começa em R$ 150,00. O valor final depende do modelo da fechadura e das condições da porta, por isso envie fotos pelo WhatsApp para avaliarmos e passar o orçamento.</p>
        <p>Se você compra a fechadura com a Now Service, a instalação já está inclusa no preço: no <a href="{CATALOGO_PATH}">catálogo de fechaduras digitais</a>, cada modelo sai com produto, instalação e configuração inclusos.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-internet">
        <h2 id="titulo-internet">Comprou na internet? A Now Service instala</h2>
        <p>Comprou a fechadura digital em loja online e não sabe instalar? A Now Service instala e configura a fechadura no local, testa o funcionamento e orienta o uso. Envie fotos da fechadura e da porta pelo WhatsApp para conferirmos a possibilidade de instalação antes de agendar.</p>
        <p><a class="button" href="{esc(msg_fotos)}" target="_blank" rel="noopener">Enviar fotos pelo WhatsApp <span>→</span></a></p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-incluso">
        <h2 id="titulo-incluso">O que está incluso</h2>
        <ul class="lista-regras">
          <li>Instalação da fechadura digital comprada pelo cliente a partir de R$ 150,00.</li>
          <li>Fechadura comprada com a Now Service: instalação já inclusa no preço do produto.</li>
          <li>Configuração, testes de funcionamento e orientação de uso.</li>
          <li>Atendimento no local do cliente em Franca/SP e região, num raio de 100 km.</li>
          <li>Garantia de instalação de 90 dias da Now Service.</li>
        </ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-regras">
        <h2 id="titulo-regras">Regras e condições</h2>
        <ul class="lista-regras">
          <li>Instalação de fechadura digital comprada pelo cliente: a partir de R$ 150,00.</li>
          <li>Fechadura comprada com a Now Service já inclui a instalação no preço do catálogo.</li>
          <li>Área de atendimento: Franca/SP e região, num raio de 100 km, no local do cliente.</li>
          <li>Garantia de instalação de 90 dias da Now Service; depois do prazo vale a garantia de fabricação do fabricante, acionada pelo cliente.</li>
          <li>Horários: segunda a sexta, das 7h às 20h; sábado, das 7h às 13h; domingo e feriados não atende.</li>
          <li>Não há instalação no mesmo dia: o agendamento é combinado pelo WhatsApp conforme a disponibilidade.</li>
          <li>Porta de vidro: instalação orçada à parte, sem preço fixo publicado.</li>
          <li>Não atendemos serviços de chaveiro geral.</li>
        </ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-faq">
        <h2 id="titulo-faq">Perguntas frequentes</h2>
        <div class="faq-lista">{faq_html}</div>
      </section>

      <section class="produto-cta-final" aria-labelledby="titulo-cta-final">
        <h2 id="titulo-cta-final">Precisa instalar sua fechadura digital?</h2>
        <p>Envie fotos da fechadura e da porta pelo WhatsApp e receba o orçamento para Franca/SP e região.</p>
        <a class="button" href="{esc(msg_orcamento)}" target="_blank" rel="noopener">Falar no WhatsApp (16) 98183-4327 <span>→</span></a>
      </section>
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}
    <script src="/catalogo.js" defer></script>
  </body>
</html>
'''


def checkout_dados(produtos: list[dict]) -> dict:
    """Dados embutidos no checkout para o JS resolver o carrinho da Meta pelo ID do catálogo."""
    itens = []
    for ordem, p in enumerate(produtos, start=1):
        slug = p["slug_sugerido"].strip()
        itens.append(
            {
                "slug": slug,
                "marca": p["marca"].strip(),
                "modelo": p["modelo"].strip(),
                "codigo": p["codigo"].strip(),
                "tipo": p["tipo"].strip(),
                "titulo": p["titulo"].strip(),
                "preco_total": p["preco_total"].strip(),
                "preco_avista": p["preco_avista"].strip(),
                "parcela_12x": p["parcela_12x"].strip(),
                "imagem": f"/assets/catalogo/{slug}.jpg",
                "url": f"/{slug}/",
                "ordem": ordem,
            }
        )
    return {"produtos": itens}


def checkout_html(produtos: list[dict]) -> str:
    """Página de checkout para a loja da Meta (produtos, quantidades e cupom) com fechamento no WhatsApp."""
    dados_json = json.dumps(checkout_dados(produtos), ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )
    og_img = f"{BASE_URL}/assets/hero-now-service-casa-alto-padrao.jpg"
    og_alt = "Now Service - fechaduras digitais instaladas em Franca"
    head = head_html(
        "Checkout — Now Service",
        "Confira os itens do carrinho da loja e feche o pedido da Now Service pelo WhatsApp (16) 98183-4327. "
        "O preço já inclui instalação e configuração.",
        CHECKOUT_URL,
        "website",
        og_img,
        og_alt,
        [localbusiness()],
    )
    head = head.replace('content="index,follow"', 'content="noindex,follow"', 1)
    head = head.replace(
        "</head>",
        '    <link rel="stylesheet" href="/checkout.css" />\n  </head>',
        1,
    )
    return f'''{head}
  <body>
    {header_html("")}

    <main class="checkout-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li aria-current="page">Checkout</li>
        </ol>
      </nav>

      <section class="checkout-hero" aria-labelledby="checkout-titulo">
        <p class="eyebrow">Checkout Now Service</p>
        <h1 id="checkout-titulo">Confira seu <em>pedido</em></h1>
        <p class="checkout-intro">Os itens e as quantidades vieram da sua sacola. Confira abaixo e feche o pedido pelo WhatsApp (16) 98183-4327. O site não cobra pagamento online: o pagamento e o agendamento são combinados no atendimento.</p>
      </section>

      <div id="checkout-avisos" class="checkout-avisos" role="status" aria-live="polite"></div>

      <div class="checkout-grade">
        <section class="checkout-itens-area" aria-labelledby="titulo-itens">
          <h2 id="titulo-itens">Itens do pedido</h2>
          <div id="checkout-itens" class="checkout-itens"></div>
          <div id="checkout-vazio" class="checkout-vazio" hidden>
            <p>Seu carrinho está vazio ou o link veio sem os produtos.</p>
            <p>Escolha um modelo no <a href="{CATALOGO_PATH}">catálogo de fechaduras digitais</a> ou fale com a Now Service no <a href="{zap(FLUTUANTE_MSG)}" target="_blank" rel="noopener">WhatsApp (16) 98183-4327</a>.</p>
          </div>
        </section>

        <aside class="checkout-resumo" aria-labelledby="titulo-resumo">
          <h2 id="titulo-resumo">Resumo do pedido</h2>
          <div id="checkout-resumo-conteudo" class="checkout-resumo-conteudo"></div>

          <form id="checkout-dados-cliente" class="checkout-dados" autocomplete="on" novalidate>
            <h3>Seus dados (opcional)</h3>
            <label for="checkout-nome">Nome
              <input id="checkout-nome" name="nome" type="text" maxlength="80" placeholder="Seu nome" autocomplete="name" />
            </label>
            <label for="checkout-telefone">Telefone
              <input id="checkout-telefone" name="telefone" type="tel" maxlength="30" placeholder="(16) 9..." autocomplete="tel" inputmode="tel" />
            </label>
            <label for="checkout-cidade">Cidade / bairro
              <input id="checkout-cidade" name="cidade" type="text" maxlength="100" placeholder="Franca/SP" autocomplete="address-level2" />
            </label>
            <label for="checkout-observacao">Observação
              <textarea id="checkout-observacao" name="observacao" maxlength="300" placeholder="Ex.: tipo de porta, horário que prefere"></textarea>
            </label>
          </form>

          <a id="checkout-whatsapp" class="button checkout-botao" href="{zap("Olá! Quero fechar um pedido pelo checkout da Now Service.")}" target="_blank" rel="noopener" aria-disabled="true">Fechar pedido pelo WhatsApp <span>→</span></a>
          <p class="checkout-aviso-pagamento">O site não cobra pagamento online. Ao tocar no botão, o WhatsApp abre com o resumo do pedido e os itens preenchidos para você enviar à Now Service.</p>

          <div class="checkout-regras">
            <h3>Regras e condições</h3>
            <ul>
              <li>O preço já inclui o produto, a instalação e a configuração.</li>
              <li>Sob encomenda: após a confirmação no WhatsApp, a instalação é agendada em até uma semana. Não há instalação no mesmo dia nem no dia seguinte.</li>
              <li>Atendimento em Franca/SP e região, num raio de 100 km, no local do cliente.</li>
              <li>Não enviamos produtos pelos Correios.</li>
              <li>Devolução em 7 dias, com retirada pela empresa.</li>
              <li>Garantia de instalação de 90 dias da Now Service; depois do prazo vale a garantia de fabricação do fabricante, acionada pelo cliente.</li>
              <li>Pagamento e agendamento são combinados pelo WhatsApp (16) 98183-4327.</li>
            </ul>
          </div>
        </aside>
      </div>
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}
    <script id="checkout-dados" type="application/json">{dados_json}</script>
    <script src="/checkout.js" defer></script>
  </body>
</html>
'''


def pagina_legal_html(titulo, descricao, canonical, breadcrumb, eyebrow, h1, resumo, conteudo) -> str:
    """Monta uma página legal estática com o mesmo cabeçalho, rodapé e SEO do site."""
    og_img = f"{BASE_URL}/assets/hero-now-service-casa-alto-padrao.jpg"
    og_alt = "Veículo da Now Service em frente a uma residência de alto padrão"
    pagina_schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": titulo,
        "description": descricao,
        "url": canonical,
        "inLanguage": "pt-BR",
        "isPartOf": {"@type": "WebSite", "name": "Now Service", "url": f"{BASE_URL}/"},
        "publisher": {
            "@type": "LocalBusiness",
            "@id": f"{BASE_URL}/#localbusiness",
            "name": "Now Service",
            "url": f"{BASE_URL}/",
        },
    }
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": breadcrumb, "item": canonical},
        ],
    }
    return f'''{head_html(titulo, descricao, canonical, "website", og_img, og_alt, [localbusiness(), pagina_schema, breadcrumb_schema])}
  <body>
    {header_html("legal")}

    <main class="catalogo-pagina legal-pagina">
      <nav class="breadcrumb-wrap" aria-label="Trilha de navegação">
        <ol class="breadcrumb">
          <li><a href="/">Início</a></li>
          <li aria-current="page">{esc(breadcrumb)}</li>
        </ol>
      </nav>

      <section class="catalogo-hero" aria-labelledby="legal-titulo">
        <p class="eyebrow">{esc(eyebrow)}</p>
        <h1 id="legal-titulo">{h1}</h1>
        <p class="catalogo-intro">{resumo}</p>
      </section>

      {conteudo}
    </main>

    {footer_html()}
    {whatsapp_flutuante_html()}
  </body>
</html>
'''


def politica_privacidade_html() -> str:
    """Política de Privacidade do site, do sistema Now Service e do app da Meta."""
    titulo = "Política de Privacidade | Now Service"
    descricao = (
        "Política de Privacidade da Now Service: quais dados são tratados no site, no sistema "
        "e nas integrações com a Meta (WhatsApp oficial, Instagram e Facebook), finalidades, "
        "compartilhamento, retenção e direitos do titular (LGPD)."
    )
    msg_privacidade = zap("Olá! Gostaria de falar sobre privacidade e meus dados pessoais.")
    conteudo = f'''
      <section class="produto-secao" aria-labelledby="titulo-quem-somos">
        <h2 id="titulo-quem-somos">Quem somos e abrangência</h2>
        <p>A <strong>Now Service</strong> é uma empresa de instalação e manutenção em Franca/SP e região (raio de 100 km). Esta Política de Privacidade explica como tratamos dados pessoais no site <a href="{BASE_URL}/">nowservice.com.br</a>, no sistema de gestão e atendimento da empresa (painel, aplicativo do técnico, portal do cliente e chat) e nas integrações com a Meta (WhatsApp Business Platform / Cloud API, Instagram e Facebook).</p>
        <p>Nós não oferecemos login com Facebook ou Instagram no site e não coletamos dados de perfil de usuários por meio de Facebook Login. O app da Meta é utilizado pela Now Service para publicar conteúdo nas suas próprias contas e Página e para enviar mensagens pelo WhatsApp oficial da empresa (número final 4327).</p>
        <p class="legal-data">Última atualização: {LEGAL_ATUALIZADO}.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-dados">
        <h2 id="titulo-dados">Dados pessoais que tratamos</h2>
        <h3>Site institucional</h3>
        <p>O site é informativo e não exige cadastro. A página de checkout monta o resumo do pedido no próprio navegador; os dados preenchidos nos campos opcionais (nome, telefone, cidade/bairro e observação) só saem do seu dispositivo quando você abre o WhatsApp com a mensagem pronta e envia a mensagem à Now Service. Também podemos receber mensagens, fotos e dados que você nos envie pelo WhatsApp, e-mail, telefone ou redes sociais.</p>
        <h3>Sistema de gestão e atendimento</h3>
        <ul class="lista-regras">
          <li><strong>Cadastro e contatos:</strong> nome ou razão social, CPF/CNPJ ou outro documento informado, telefone, e-mail, endereço e pessoas de contato.</li>
          <li><strong>Locais e equipamentos:</strong> endereço de atendimento, características do imóvel, equipamentos, marcas, modelos e números de série.</li>
          <li><strong>Ordens de serviço e histórico:</strong> solicitações, agendamentos, fotos e vídeos, checklist, orçamentos, laudos, assinaturas de recebimento, garantias e histórico de atendimentos.</li>
          <li><strong>Financeiro:</strong> cobranças, contratos, notas fiscais, boletos e dados de pagamento necessários à emissão e ao controle financeiro.</li>
          <li><strong>Comunicações:</strong> mensagens de chat, e-mails enviados e recebidos pelo sistema e conversas de WhatsApp espelhadas no atendimento.</li>
          <li><strong>Usuários do sistema:</strong> nome, e-mail, telefone, perfil de acesso, registros de login e trilha de auditoria das ações.</li>
        </ul>
        <h3>Integrações com a Meta e WhatsApp oficial</h3>
        <ul class="lista-regras">
          <li><strong>Contas e Página:</strong> identificadores da conta comercial do Instagram e da Página do Facebook da Now Service, publicações realizadas, links e dados de retorno das publicações. Os tokens de acesso ficam guardados como segredo, com acesso restrito ao administrador.</li>
          <li><strong>WhatsApp oficial:</strong> número de telefone, nome de perfil do WhatsApp, conteúdo das mensagens recebidas, status de envio/entrega/leitura, identificadores da Meta e registros de consentimento (opt-in/opt-out).</li>
        </ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-finalidades">
        <h2 id="titulo-finalidades">Para que usamos e bases legais</h2>
        <ul class="lista-regras">
          <li><strong>Atendimento e execução de serviços:</strong> responder solicitações, elaborar orçamentos, agendar e executar ordens de serviço, prestar garantia e dar suporte (execução de contrato e procedimentos preliminares).</li>
          <li><strong>Obrigações legais e regulatórias:</strong> emitir notas fiscais, controlar cobranças e manter registros exigidos pela legislação aplicável (cumprimento de obrigação legal ou regulatória).</li>
          <li><strong>Segurança e melhoria:</strong> autenticar usuários, registrar auditoria, prevenir fraude e abuso e melhorar o sistema (legítimo interesse, com respeito aos seus direitos).</li>
          <li><strong>Comunicações de utilidade:</strong> lembretes de agendamento e avisos de vencimento/cobrança pelo WhatsApp oficial, e-mail ou aplicativo, respeitando o opt-out.</li>
          <li><strong>Marketing e avaliação:</strong> pedido de avaliação no Google e divulgação de produtos e serviços, quando houver consentimento (opt-in). O cliente pode cancelar a qualquer momento respondendo SAIR, PARAR ou STOP no WhatsApp ou pelos canais de contato abaixo.</li>
        </ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-compartilhamento">
        <h2 id="titulo-compartilhamento">Com quem compartilhamos</h2>
        <p>Não vendemos dados pessoais. Para operar o site e o sistema, compartilhamos apenas o necessário com operadores e parceiros:</p>
        <ul class="lista-regras">
          <li><strong>Meta</strong> (WhatsApp Business Platform / Cloud API e Graph API do Instagram e Facebook): envio de mensagens, recebimento de respostas e status e publicação de conteúdo nas contas da Now Service.</li>
          <li><strong>Supabase:</strong> banco de dados, autenticação e armazenamento de arquivos (fotos, laudos e evidências).</li>
          <li><strong>Render:</strong> hospedagem do backend e dos serviços do sistema.</li>
          <li><strong>Resend:</strong> envio de e-mails do sistema, como avisos e documentos ao cliente.</li>
          <li><strong>Asaas:</strong> cobranças, boletos e emissão de notas fiscais, quando aplicável.</li>
          <li><strong>Google:</strong> link de avaliação da empresa, além do carregamento das fontes tipográficas do site (Google Fonts).</li>
          <li><strong>DeepSeek:</strong> geração automática de textos de marketing a partir de informações dos serviços e produtos, quando essa função é usada.</li>
        </ul>
        <p>Também podemos fornecer dados para cumprir ordem judicial, determinação de autoridade pública ou exercer direitos de defesa em processo, nos limites da lei.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-cookies">
        <h2 id="titulo-cookies">Cookies, armazenamento local e terceiros</h2>
        <p>O site institucional não usa cookies próprios de rastreamento, pixel de redes sociais ou ferramentas de analytics. O carregamento das fontes tipográficas do Google faz uma requisição aos servidores do Google. Ao clicar em links do WhatsApp, Instagram, Facebook ou Google, você passa a usar serviços de terceiros sujeitos às políticas deles.</p>
        <p>A área autenticada do sistema mantém a sessão do usuário e pode usar armazenamento local do navegador para sessão e trabalho offline no aplicativo do técnico; esses dados ficam no dispositivo e são usados para autenticação e continuidade do trabalho.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-retencao">
        <h2 id="titulo-retencao">Retenção dos dados</h2>
        <p>Mantemos os dados durante a relação com o cliente e pelo prazo necessário ao atendimento, à garantia e ao cumprimento de obrigações legais, fiscais e regulatórias, bem como para defesa em processos. Registros de marketing e consentimentos são mantidos enquanto o consentimento estiver vigente ou enquanto necessário para comprovar o opt-out.</p>
        <p>As conversas de chat são encerradas por inatividade e arquivadas após 30 dias do encerramento, conforme a configuração do sistema. Depois dos prazos aplicáveis, eliminamos ou anonimizamos os dados que não precisamos mais guardar.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-direitos">
        <h2 id="titulo-direitos">Seus direitos (LGPD)</h2>
        <p>Nos termos da Lei nº 13.709/2018 (LGPD), você pode solicitar a confirmação da existência de tratamento, o acesso aos dados, a correção de dados incompletos ou desatualizados, a anonimização, o bloqueio ou a eliminação de dados desnecessários ou tratados em desconformidade, a portabilidade, a eliminação dos dados tratados com base em consentimento, a informação sobre compartilhamentos, a revogação do consentimento e você pode peticionar perante a Autoridade Nacional de Proteção de Dados (ANPD).</p>
        <ul class="lista-regras">
          <li>E-mail: <a href="mailto:{EMAIL_CONTATO}">{EMAIL_CONTATO}</a> (assunto: Privacidade / Dados Pessoais).</li>
          <li>WhatsApp: <a href="{esc(msg_privacidade)}" target="_blank" rel="noopener">(16) 98183-4327</a>.</li>
        </ul>
        <p>Podemos pedir uma confirmação de identidade para evitar o acesso ou a exclusão indevida de dados de outra pessoa. Respondemos em até 15 dias, prorrogáveis mediante justificativa, conforme o art. 19 da LGPD.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-seguranca">
        <h2 id="titulo-seguranca">Segurança</h2>
        <p>Usamos conexões criptografadas (HTTPS), perfis de acesso por usuário, controle de permissões no banco de dados, registro de auditoria e armazenamento de credenciais como segredos fora do código. Nenhum sistema é completamente livre de riscos; caso ocorra incidente relevante, adotamos as medidas de contenção, apuração e comunicação previstas na LGPD.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-internacional">
        <h2 id="titulo-internacional">Transferência internacional</h2>
        <p>Alguns provedores que contratamos podem processar dados em servidores fora do Brasil, inclusive nos Estados Unidos. Quando isso ocorre, buscamos contratar fornecedores que ofereçam garantias adequadas de proteção, nos termos da LGPD.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-menores">
        <h2 id="titulo-menores">Menores de idade</h2>
        <p>Os serviços da Now Service são direcionados a pessoas maiores de 18 anos. Não coletamos intencionalmente dados de crianças ou adolescentes; se identificarmos um cadastro nessa condição, adotaremos as providências para removê-lo ou obter a autorização legal necessária.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-contato-privacidade">
        <h2 id="titulo-contato-privacidade">Alterações e contato</h2>
        <p>Podemos atualizar esta política para refletir mudanças no site, no sistema ou na legislação; a data de atualização será sempre indicada no início desta página. Em caso de dúvida, fale com a Now Service pelo e-mail <a href="mailto:{EMAIL_CONTATO}">{EMAIL_CONTATO}</a> ou pelo WhatsApp (16) 98183-4327.</p>
        <p>Veja também os <a href="{TERMOS_PATH}">Termos de Uso</a> e as instruções de <a href="{EXCLUSAO_PATH}">Exclusão de Dados</a>.</p>
      </section>
    '''
    return pagina_legal_html(
        titulo,
        descricao,
        PRIVACIDADE_URL,
        "Política de Privacidade",
        "Institucional",
        "Política de <em>Privacidade</em>",
        "Como a Now Service trata e protege os dados pessoais de clientes, visitantes do site e contatos feitos pelos canais oficiais, incluindo as integrações com a Meta e o WhatsApp oficial.",
        conteudo,
    )


def termos_uso_html() -> str:
    """Termos de Uso do site e dos serviços da Now Service."""
    titulo = "Termos de Uso | Now Service"
    descricao = (
        "Termos de Uso do site nowservice.com.br e dos serviços da Now Service: regras do catálogo, "
        "instalação, garantia, devolução, uso do site e contato."
    )
    msg_termos = zap("Olá! Gostaria de falar com a Now Service.")
    conteudo = f'''
      <section class="produto-secao" aria-labelledby="titulo-aceitacao">
        <h2 id="titulo-aceitacao">Aceitação e objeto</h2>
        <p>Estes Termos de Uso regulam o acesso e o uso do site <a href="{BASE_URL}/">nowservice.com.br</a>, mantido pela Now Service, empresa sediada em Franca/SP, e a contratação dos serviços e produtos oferecidos por meio dele. Ao navegar ou solicitar atendimento, você declara ter lido e concordado com estes termos e com a <a href="{PRIVACIDADE_PATH}">Política de Privacidade</a>.</p>
        <p class="legal-data">Última atualização: {LEGAL_ATUALIZADO}.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-informacoes">
        <h2 id="titulo-informacoes">Informações do site e catálogo</h2>
        <p>O site apresenta informações sobre os serviços e um catálogo de fechaduras digitais, com preços, parcelas e condições. Fotos e imagens são ilustrativas. As informações não constituem oferta vinculante: preços, disponibilidade e prazos são confirmados no atendimento pelo WhatsApp (16) 98183-4327 antes de qualquer encomenda.</p>
        <p>Marcas e modelos de terceiros citados (como Intelbras e Papaiz) pertencem aos seus respectivos titulares e são mencionados apenas para identificar os produtos comercializados, instalados ou assistidos pela Now Service.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-regras-comerciais">
        <h2 id="titulo-regras-comerciais">Regras comerciais e condições de atendimento</h2>
        <ul class="lista-regras">
          <li>No catálogo, o preço já inclui o produto, a instalação e a configuração; para fechaduras de móveis, inclui o produto e a colocação.</li>
          <li>Os produtos são sob encomenda: após a confirmação do pedido, a instalação é agendada em até uma semana. Não há instalação no mesmo dia nem no dia seguinte.</li>
          <li>Atendimento em Franca/SP e região, num raio de 100 km, no local do cliente. Não enviamos produtos pelos Correios.</li>
          <li>Devolução em 7 dias, com retirada pela empresa, observados os direitos do consumidor.</li>
          <li>Garantia de instalação de 90 dias da Now Service. Depois desse prazo vale a garantia de fabricação do fabricante, acionada pelo cliente.</li>
          <li>Instalação de fechadura comprada pelo cliente a partir de R$ 150,00, com valor final definido após avaliação das fotos. Instalação em porta de vidro é orçada à parte, sem preço fixo publicado. Não atendemos serviços de chaveiro geral.</li>
          <li>Horários de atendimento: segunda a sexta, das 7h às 20h; sábado, das 7h às 13h; domingo e feriados não atendemos.</li>
        </ul>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-checkout">
        <h2 id="titulo-checkout">Checkout e pagamento</h2>
        <p>O site não cobra pagamento online. A página de checkout separa os itens e quantidades enviados pelo carrinho e monta uma mensagem com o resumo do pedido; ao tocar no botão, o WhatsApp abre com os dados preenchidos para você enviar à Now Service. O pagamento e o agendamento são combinados diretamente no atendimento, conforme as formas acordadas entre as partes.</p>
        <p>Os campos de nome, telefone, cidade/bairro e observação na página de checkout são opcionais e servem apenas para preencher a mensagem que você poderá enviar pelo WhatsApp.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-uso">
        <h2 id="titulo-uso">Uso permitido</h2>
        <p>Você se compromete a usar o site de forma lícita e de boa-fé. É proibido tentar burlar mecanismos de segurança, sobrecarregar o site, coletar dados automaticamente sem autorização, usar os canais para spam, fraude ou envio de conteúdo ilícito, ou se apresentar como representante da Now Service sem autorização.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-terceiros">
        <h2 id="titulo-terceiros">Links e serviços de terceiros</h2>
        <p>O site contém links para WhatsApp, Instagram, Facebook, Google e outros serviços de terceiros. Nós não controlamos esses serviços e não nos responsabilizamos pelas práticas, conteúdos ou políticas deles; o acesso ocorre sob a responsabilidade do usuário e sujeito aos termos de cada plataforma.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-propriedade">
        <h2 id="titulo-propriedade">Propriedade intelectual</h2>
        <p>Marca, logotipo, layout, textos, fotos próprias e demais conteúdos do site são de titularidade da Now Service ou de seus licenciantes. A reprodução, distribuição, modificação ou uso comercial sem autorização expressa é proibida, ressalvadas citações e cópias para uso pessoal e as hipóteses previstas em lei.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-privacidade-termos">
        <h2 id="titulo-privacidade-termos">Privacidade e dados pessoais</h2>
        <p>O tratamento de dados pessoais é descrito na <a href="{PRIVACIDADE_PATH}">Política de Privacidade</a>, e o procedimento para pedir exclusão está em <a href="{EXCLUSAO_PATH}">Exclusão de Dados</a>. Dúvidas sobre dados pessoais podem ser enviadas para <a href="mailto:{EMAIL_CONTATO}">{EMAIL_CONTATO}</a>.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-responsabilidade">
        <h2 id="titulo-responsabilidade">Disponibilidade, alterações e responsabilidade</h2>
        <p>Buscamos manter o site e as informações corretos e disponíveis, mas podem ocorrer interrupções temporárias, erros de digitação ou alterações de preços e catálogo. Nada nestes termos exclui ou limita direitos garantidos pela legislação de defesa do consumidor, nem responsabilidades por dolo ou culpa da Now Service.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-foro">
        <h2 id="titulo-foro">Legislação, foro e contato</h2>
        <p>Estes termos são regidos pelas leis brasileiras. Fica eleito o foro da comarca de Franca/SP para dirimir controvérsias, ressalvado o foro do domicílio do consumidor quando aplicável. Para falar conosco, use o e-mail <a href="mailto:{EMAIL_CONTATO}">{EMAIL_CONTATO}</a> ou o <a href="{esc(msg_termos)}" target="_blank" rel="noopener">WhatsApp (16) 98183-4327</a>.</p>
      </section>
    '''
    return pagina_legal_html(
        titulo,
        descricao,
        TERMOS_URL,
        "Termos de Uso",
        "Institucional",
        "Termos de <em>Uso</em>",
        "Condições para usar o site nowservice.com.br, consultar o catálogo e contratar os serviços de instalação e manutenção da Now Service.",
        conteudo,
    )


def exclusao_dados_html() -> str:
    """Instruções de exclusão de dados para titulares, clientes e usuários do app da Meta."""
    titulo = "Exclusão de Dados | Now Service"
    descricao = (
        "Como solicitar a exclusão de dados pessoais tratados pela Now Service no site, no sistema "
        "e no app da Meta (WhatsApp oficial, Instagram e Facebook), prazos e dados que precisam ser mantidos por lei."
    )
    msg_exclusao = zap("Olá! Gostaria de solicitar a exclusão dos meus dados pessoais.")
    conteudo = f'''
      <section class="produto-secao" aria-labelledby="titulo-escopo">
        <h2 id="titulo-escopo">Sobre o app da Meta e os dados envolvidos</h2>
        <p>A Now Service usa um app da Meta para duas finalidades: publicar conteúdo nas suas próprias contas do Instagram e na sua Página do Facebook (Graph API) e enviar mensagens e receber respostas pelo WhatsApp oficial da empresa (WhatsApp Business Platform / Cloud API). O site da Now Service não oferece login com Facebook ou Instagram e não coleta perfis por meio de Facebook Login.</p>
        <p>Os dados que podem estar relacionados a esse uso são: identificadores das contas da empresa e das publicações; identificadores e tokens de acesso do app (guardados como segredo, com acesso restrito); e, no WhatsApp oficial, número de telefone, nome de perfil, conteúdo das mensagens, status de entrega/leitura, identificadores da Meta e registro de opt-in/opt-out. Clientes da Now Service também têm dados cadastrais, de atendimento, fotos, laudos e financeiro no sistema da empresa.</p>
        <p class="legal-data">Última atualização: {LEGAL_ATUALIZADO}.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-como-pedir">
        <h2 id="titulo-como-pedir">Como solicitar a exclusão dos seus dados</h2>
        <p>Envie um pedido para um dos canais abaixo, informando seu nome e o telefone e/ou e-mail usado no atendimento para localizarmos o cadastro:</p>
        <ul class="lista-regras">
          <li>E-mail: <a href="mailto:{EMAIL_CONTATO}?subject=Exclus%C3%A3o%20de%20dados">{EMAIL_CONTATO}</a> — assunto “Exclusão de dados”.</li>
          <li>WhatsApp: <a href="{esc(msg_exclusao)}" target="_blank" rel="noopener">(16) 98183-4327</a> — envie a mensagem solicitando a exclusão.</li>
        </ul>
        <p>Para sua segurança, podemos pedir uma confirmação de identidade antes de excluir os dados, evitando que terceiros apaguem informações de outra pessoa. Confirmamos o recebimento e respondemos em até 15 dias, prorrogáveis mediante justificativa, conforme o art. 19 da LGPD.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-whatsapp">
        <h2 id="titulo-whatsapp">WhatsApp: parar mensagens e excluir o número</h2>
        <p>Para deixar de receber mensagens de marketing e avaliação, responda <strong>SAIR</strong>, <strong>PARAR</strong> ou <strong>STOP</strong> na conversa com o WhatsApp oficial da Now Service: o sistema registra o opt-out e bloqueia novos envios. Mensagens de utilidade (agendamento e cobrança) também respeitam o opt-out. Para excluir o número e o histórico de mensagens do nosso sistema, envie o pedido de exclusão por e-mail ou WhatsApp informando o número usado.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-meta">
        <h2 id="titulo-meta">Remover a autorização do app da Meta</h2>
        <p>Você pode remover o acesso do app nas configurações da sua conta do Facebook (Configurações e privacidade &gt; Configurações &gt; Apps e sites) ou do Instagram, quando o app aparecer como conectado à sua conta. Ao remover, a autorização é invalidada. O conteúdo já publicado no Instagram ou no Facebook está nas plataformas da Meta: para apagá-lo, exclua a publicação diretamente na plataforma ou envie o pedido para que a Now Service remova as publicações que estiverem sob sua gestão. Também podemos revogar e excluir os tokens de acesso guardados no nosso sistema.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-o-que-apagamos">
        <h2 id="titulo-o-que-apagamos">O que é excluído e o que pode ser mantido</h2>
        <p>Atendido o pedido, excluímos ou anonimizamos os dados pessoais que não tenham mais fundamento legal para guarda, incluindo dados de contato, mensagens de marketing, registros de consentimento que não precisem ser mantidos para comprovar o opt-out e tokens de integração. Dados vinculados a ordens de serviço, garantias, notas fiscais e cobranças podem ser mantidos pelo prazo exigido pela legislação fiscal e consumerista ou para exercício regular de direitos em processo judicial ou administrativo; nesse caso, limitamos o tratamento ao mínimo necessário e informamos o motivo.</p>
        <p>Dados de terceiros (por exemplo, de outra pessoa que não o titular) não são excluídos pelo pedido, e dados de plataformas da Meta seguem as políticas e ferramentas da própria Meta.</p>
      </section>

      <section class="produto-secao" aria-labelledby="titulo-confirmacao">
        <h2 id="titulo-confirmacao">Confirmação e contato</h2>
        <p>Ao concluir o procedimento, enviamos uma confirmação pelo canal informado no pedido (e-mail ou WhatsApp). Em caso de dúvida, fale com a Now Service pelo e-mail <a href="mailto:{EMAIL_CONTATO}">{EMAIL_CONTATO}</a> ou pelo WhatsApp (16) 98183-4327. Veja também a <a href="{PRIVACIDADE_PATH}">Política de Privacidade</a> e os <a href="{TERMOS_PATH}">Termos de Uso</a>.</p>
      </section>
    '''
    return pagina_legal_html(
        titulo,
        descricao,
        EXCLUSAO_URL,
        "Exclusão de Dados",
        "Institucional",
        "Exclusão de <em>Dados</em>",
        "Instruções para solicitar a exclusão de dados pessoais tratados pela Now Service, inclusive os relacionados ao app da Meta e ao WhatsApp oficial.",
        conteudo,
    )


def otimizar_foto(origem: Path, destino: Path) -> tuple[int, int]:
    with Image.open(origem) as original:
        im = ImageOps.exif_transpose(original)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgb = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            rgb.paste(rgba, mask=rgba.split()[-1])
            im = rgb
        else:
            im = im.convert("RGB")
        if im.width > 1200:
            nova_altura = round(im.height * 1200 / im.width)
            im = im.resize((1200, nova_altura), Image.LANCZOS)
        destino.parent.mkdir(parents=True, exist_ok=True)
        im.save(destino, "JPEG", quality=82, optimize=True, progressive=True)
        return im.width, im.height


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o catálogo estático de fechaduras.")
    parser.add_argument("--csv", default=str(CSV_PADRAO))
    parser.add_argument("--fotos", default=str(FOTOS_PADRAO))
    parser.add_argument("--site", default=str(ROOT))
    args = parser.parse_args()

    site = Path(args.site).resolve()
    pasta_fotos = Path(args.fotos).resolve()

    with open(args.csv, encoding="utf-8-sig", newline="") as arquivo:
        produtos = list(csv.DictReader(arquivo))

    if not produtos:
        raise SystemExit("CSV vazio.")

    slugs = [p["slug_sugerido"].strip() for p in produtos]
    if len(set(slugs)) != len(slugs):
        raise SystemExit("Há slug_sugerido repetido no CSV.")
    for p in produtos:
        for chave in ("marca", "modelo", "codigo", "tipo", "preco_total", "parcela_12x", "preco_avista", "foto", "titulo", "descricao", "recursos", "slug_sugerido"):
            if not str(p.get(chave, "")).strip():
                raise SystemExit(f"Campo vazio ({chave}) no produto {p.get('modelo')!r}")

    out_assets = site / "assets" / "catalogo"
    dims: dict[str, tuple[int, int]] = {}
    print("Fotos:")
    for p in produtos:
        slug = p["slug_sugerido"].strip()
        for idx, chave in enumerate(("foto", "foto2", "foto3")):
            rel = p[chave].strip()
            if not rel:
                continue
            origem = pasta_fotos / rel
            if not origem.exists():
                raise SystemExit(f"Foto ausente: {origem}")
            nome = f"{slug}.jpg" if idx == 0 else f"{slug}-{idx + 1}.jpg"
            dims[nome] = otimizar_foto(origem, out_assets / nome)
            print(f"  {nome} {dims[nome][0]}x{dims[nome][1]}")

    infos = [derivar(p, dims) for p in produtos]

    catalogo_path = site / CATALOGO_PATH.strip("/") / "index.html"
    catalogo_path.parent.mkdir(parents=True, exist_ok=True)
    catalogo_path.write_text(catalogo_html(produtos, infos), encoding="utf-8")
    print(f"Catálogo: {catalogo_path}")

    for i, (p, info) in enumerate(zip(produtos, infos)):
        relacionados = relacionados_de(p, produtos, infos)
        pagina = site / info["slug"] / "index.html"
        pagina.parent.mkdir(parents=True, exist_ok=True)
        pagina.write_text(produto_html(p, info, produtos, infos, relacionados), encoding="utf-8")
    print(f"Páginas de produto: {len(produtos)}")

    avaliacoes_path = site / AVALIACOES_PATH.strip("/") / "index.html"
    avaliacoes_path.parent.mkdir(parents=True, exist_ok=True)
    avaliacoes_path.write_text(avaliacoes_html(), encoding="utf-8")
    instalacao_path = site / INSTALACAO_PATH.strip("/") / "index.html"
    instalacao_path.parent.mkdir(parents=True, exist_ok=True)
    instalacao_path.write_text(instalacao_html(), encoding="utf-8")
    checkout_path = site / CHECKOUT_PATH.strip("/") / "index.html"
    checkout_path.parent.mkdir(parents=True, exist_ok=True)
    checkout_path.write_text(checkout_html(produtos), encoding="utf-8")
    privacidade_path = site / PRIVACIDADE_PATH.strip("/") / "index.html"
    privacidade_path.parent.mkdir(parents=True, exist_ok=True)
    privacidade_path.write_text(politica_privacidade_html(), encoding="utf-8")
    termos_path = site / TERMOS_PATH.strip("/") / "index.html"
    termos_path.parent.mkdir(parents=True, exist_ok=True)
    termos_path.write_text(termos_uso_html(), encoding="utf-8")
    exclusao_path = site / EXCLUSAO_PATH.strip("/") / "index.html"
    exclusao_path.parent.mkdir(parents=True, exist_ok=True)
    exclusao_path.write_text(exclusao_dados_html(), encoding="utf-8")
    (site / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    print(
        f"Avaliações: {avaliacoes_path}; instalação: {instalacao_path}; checkout: {checkout_path}; "
        f"privacidade: {privacidade_path}; termos: {termos_path}; exclusão: {exclusao_path}; llms.txt escrito."
    )

    hoje = dt.date.today().isoformat()
    urls = [
        (f"{BASE_URL}/", "1.0"),
        (CATALOGO_URL, "0.9"),
        (INSTALACAO_URL, "0.8"),
        (AVALIACOES_URL, "0.7"),
        (PRIVACIDADE_URL, "0.3"),
        (TERMOS_URL, "0.3"),
        (EXCLUSAO_URL, "0.3"),
    ]
    urls += [(f"{info['canonical']}", "0.8") for info in infos]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, prioridade in urls:
        sitemap.append(
            f"  <url><loc>{esc(loc)}</loc><lastmod>{hoje}</lastmod>"
            f"<changefreq>weekly</changefreq><priority>{prioridade}</priority></url>"
        )
    sitemap.append("</urlset>")
    (site / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    robots = f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n"
    (site / "robots.txt").write_text(robots, encoding="utf-8")
    print(f"Sitemap: {len(urls)} URLs; robots.txt escrito.")


if __name__ == "__main__":
    main()
