#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Valida a página de avaliações, o llms.txt, o schema e os links no site."""
from __future__ import annotations

import datetime as dt
import html as html_mod
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DADOS = json.loads((Path(__file__).resolve().parent / "avaliacoes-google.json").read_text(encoding="utf-8"))
BASE = "https://nowservice.com.br"
GOOGLE_REVIEW_URL = DADOS.get("url_avaliar", "https://g.page/r/CUXtdNY3xGmYEBM/review")

falhas: list[str] = []
conferidos = 0


def ok(condicao: bool, mensagem: str) -> None:
    global conferidos
    conferidos += 1
    if not condicao:
        falhas.append(mensagem)


nota = str(DADOS["nota"])
nota_br = nota.replace(".", ",")
total = str(DADOS["total"])
total_label = f"{total} {'avaliação' if total == '1' else 'avaliações'}"
data_br = dt.datetime.strptime(DADOS["atualizado_em"], "%Y-%m-%d").strftime("%d/%m/%Y")

pagina_path = ROOT / "avaliacoes" / "index.html"
ok(pagina_path.exists(), "falta avaliacoes/index.html")
pagina = pagina_path.read_text(encoding="utf-8") if pagina_path.exists() else ""
texto = html_mod.unescape(pagina)

titulo = "Avaliações da Now Service em Franca/SP | Fechaduras digitais"
descricao = (
    "Veja as avaliações de clientes da Now Service em Franca/SP: instalação de fechaduras "
    "digitais Intelbras e Papaiz, automação residencial e manutenção elétrica. "
    f"Nota {nota_br} no Google."
)
ok(f"<title>{titulo}</title>" in pagina, "title divergente")
ok(f'<meta name="description" content="{descricao}" />' in pagina, "meta description divergente")
ok(f'<link rel="canonical" href="{BASE}/avaliacoes/" />' in pagina, "canonical divergente")
ok(f'<meta property="og:url" content="{BASE}/avaliacoes/" />' in pagina, "og:url divergente")
ok(
    re.search(r"<h1[^>]*>Avaliações de clientes em Franca e região</h1>", pagina) is not None,
    "H1 divergente",
)
ok(pagina.count("<h1") == 1, "mais de um H1")
ok("Última atualização: " + data_br in texto, "data de atualização ausente/divergente")
ok(f"{nota_br}" in texto and total_label in texto, "resumo de nota/contagem ausente")
ok("Fonte: perfil da Now Service no Google" in texto, "fonte Google ausente")
ok("Avaliar a Now Service no Google" in texto, "texto do botão do Google ausente")
ok(f'href="{GOOGLE_REVIEW_URL}"' in pagina, "link do botão do Google divergente")
ok("https://wa.me/5516981834327?text=" in pagina, "link de WhatsApp ausente")
ok("(16) 98183-4327" in texto, "telefone visível ausente")
ok("Franca/SP e região" in texto and "100 km" in texto, "cidade/raio ausentes")
for servico in [
    "fechaduras digitais",
    "R$ 150,00",
    "manutenção",
    "automação residencial",
    "manutenção elétrica",
]:
    ok(servico.lower() in texto.lower(), f"serviço/condição ausente no texto: {servico}")

for avaliacao in DADOS.get("avaliacoes", []):
    ok(str(avaliacao["autor"]) in texto, f"autor ausente no HTML: {avaliacao['autor']}")
    ok(str(avaliacao["texto"]) in texto, f"texto ausente no HTML: {avaliacao['texto']}")
    ok(f"{avaliacao['nota']} de 5 estrelas" in texto or "★★★★★" in texto, "estrelas ausentes")

ok("NOME REAL" not in texto and "TEXTO REAL" not in texto, "placeholder do prompt vazou para a página")

schemas = [
    json.loads(s)
    for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S)
]
ok(len(schemas) >= 1, "página sem JSON-LD")
lb = next((s for s in schemas if s.get("@type") == "LocalBusiness"), {})
ok(bool(lb), "JSON-LD sem LocalBusiness")
ok(lb.get("@id") == f"{BASE}/#empresa", "LocalBusiness @id divergente")
ok(lb.get("name") == "Now Service", "LocalBusiness name divergente")
ok(lb.get("url") == f"{BASE}/", "LocalBusiness url divergente")
ok(lb.get("telephone") == "+55-16-98183-4327", "LocalBusiness telephone divergente")
ok(
    lb.get("sameAs")
    == [
        "https://www.instagram.com/nowservicefranca/",
        "https://www.facebook.com/profile.php?id=61594279160366",
    ],
    "LocalBusiness sameAs ausente/divergente",
)
ar = lb.get("aggregateRating", {})
ok(ar.get("@type") == "AggregateRating", "aggregateRating ausente")
ok(str(ar.get("ratingValue")) == nota, "ratingValue divergente do JSON")
ok(str(ar.get("reviewCount")) == total, "reviewCount divergente do JSON")
ok(str(ar.get("bestRating")) == "5" and str(ar.get("worstRating")) == "1", "best/worst divergentes")
reviews = lb.get("review", [])
ok(len(reviews) == len(DADOS.get("avaliacoes", [])), "quantidade de reviews no schema divergente")
for schema_review, avaliacao in zip(reviews, DADOS.get("avaliacoes", [])):
    ok(schema_review.get("@type") == "Review", "review sem @type Review")
    ok(schema_review.get("author", {}).get("name") == avaliacao["autor"], "autor do schema divergente")
    ok(schema_review.get("reviewBody") == avaliacao["texto"], "texto do schema divergente")
    ok(str(schema_review.get("reviewRating", {}).get("ratingValue")) == str(avaliacao["nota"]), "nota do review divergente")
    ok(str(schema_review.get("reviewRating", {}).get("bestRating")) == "5", "bestRating do review divergente")
    if "datePublished" in schema_review:
        ok(re.match(r"^\d{4}-\d{2}-\d{2}$", str(schema_review["datePublished"])) is not None, "datePublished inválido")
    ok("NOME REAL" not in json.dumps(schema_review), "placeholder no schema")
if not DADOS.get("avaliacoes"):
    ok("review" not in lb, "schema com review sem avaliação real")

llms_path = ROOT / "llms.txt"
ok(llms_path.exists(), "falta llms.txt")
llms = llms_path.read_text(encoding="utf-8") if llms_path.exists() else ""
for termo in [
    "Now Service",
    "Franca/SP",
    "100 km",
    "Fechaduras digitais já instaladas",
    "R$ 150,00",
    "Manutenção",
    "Automação residencial",
    "Manutenção elétrica",
    "(16) 98183-4327",
    f"{BASE}/fechaduras-digitais-franca/",
    f"{BASE}/avaliacoes/",
    f"{nota_br} de 5",
    total_label,
    "Google",
    data_br,
]:
    ok(termo.lower() in llms.lower(), f"llms.txt sem: {termo}")
for avaliacao in DADOS.get("avaliacoes", []):
    ok(avaliacao["texto"] in llms, "llms.txt sem o texto da avaliação real")
    ok(avaliacao["autor"] in llms, "llms.txt sem o autor da avaliação real")

sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
ok(f"<loc>{BASE}/avaliacoes/</loc>" in sitemap, "sitemap sem a página de avaliações")
ok(sitemap.count("<url>") == 40, f"sitemap com {sitemap.count('<url>')} URLs (esperado 40)")

home = (ROOT / "index.html").read_text(encoding="utf-8")
home_texto = html_mod.unescape(home)
ok('href="/avaliacoes/"' in home, "home sem link para /avaliacoes/")
ok('id="avaliacoes"' in home, "home sem seção de prova social")
ok(f'href="{GOOGLE_REVIEW_URL}"' in home, "home sem link para avaliar no Google")
ok("5,0" in home and total_label in home_texto, "home sem nota/contagem")
for avaliacao in DADOS.get("avaliacoes", []):
    ok(avaliacao["texto"] in home_texto and avaliacao["autor"] in home_texto, "home sem a avaliação real")

catalogo = (ROOT / "fechaduras-digitais-franca" / "index.html").read_text(encoding="utf-8")
ok('href="/avaliacoes/"' in catalogo, "catálogo sem link para avaliações")
ok(">Avaliações<" in catalogo, "menu do catálogo sem item Avaliações")
produto = (ROOT / "fechadura-digital-intelbras-fr-101-v-prata-franca" / "index.html").read_text(encoding="utf-8")
ok('href="/avaliacoes/"' in produto, "página de produto sem link para avaliações")

# Redes sociais, atendimento e avaliação no rodapé (e redes no topo) de TODAS as páginas.
INSTAGRAM = "https://www.instagram.com/nowservicefranca/"
FACEBOOK = "https://www.facebook.com/profile.php?id=61594279160366"
TEXTO_AVALIACAO = "Já comprou com a gente? Avalie a Now Service no Google"
for arquivo in sorted(ROOT.rglob("index.html")):
    if ".git" in arquivo.parts:
        continue
    conteudo_pagina = html_mod.unescape(arquivo.read_text(encoding="utf-8"))
    nome_pagina = arquivo.relative_to(ROOT).as_posix()
    ok(f'href="{INSTAGRAM}"' in conteudo_pagina and 'target="_blank"' in conteudo_pagina, f"{nome_pagina}: sem link do Instagram")
    ok(f'href="{FACEBOOK}"' in conteudo_pagina and 'target="_blank"' in conteudo_pagina, f"{nome_pagina}: sem link do Facebook")
    ok('class="header-redes"' in conteudo_pagina, f"{nome_pagina}: sem redes no topo")
    ok('class="footer-atendimento"' in conteudo_pagina, f"{nome_pagina}: sem bloco de atendimento no rodapé")
    ok("Atendimento em Franca/SP e região" in conteudo_pagina, f"{nome_pagina}: sem cidade/região no atendimento")
    ok("Raio de 100 km" in conteudo_pagina, f"{nome_pagina}: sem raio de 100 km")
    ok("atendimento no local do cliente" in conteudo_pagina, f"{nome_pagina}: sem 'atendimento no local do cliente'")
    ok(TEXTO_AVALIACAO in conteudo_pagina, f"{nome_pagina}: sem o botão de avaliação no Google")
    ok(f'href="{GOOGLE_REVIEW_URL}" target="_blank" rel="noopener"' in conteudo_pagina, f"{nome_pagina}: link do botão de avaliação divergente")
    ok('class="footer-avaliar"' in conteudo_pagina, f"{nome_pagina}: botão de avaliação fora do rodapé")

for arquivo in list(ROOT.rglob("*.html")) + list(ROOT.rglob("*.js")) + list(ROOT.rglob("*.txt")):
    if ".git" in arquivo.parts:
        continue
    conteudo = arquivo.read_text(encoding="utf-8", errors="ignore")
    ok("5516982142629" not in conteudo, f"{arquivo.name}: telefone antigo presente")

print(f"Conferências: {conferidos}")
if falhas:
    print(f"FALHAS: {len(falhas)}")
    for falha in falhas[:60]:
        print(" -", falha)
    raise SystemExit(1)
print("OK — nada falhou.")
