# Gerador do catálogo de fechaduras

O catálogo é **estático** (GitHub Pages): não há build no servidor. As páginas
geradas e as fotos otimizadas ficam versionadas no repositório, prontas para
publicar em `main`.

## Fonte única de dados

- `gerador/catalogo-completo-site.csv` — os 37 produtos (22 Intelbras + 15 Papaiz).
  Preços, parcelas e à vista são usados **exatamente** como estão no CSV.
- Fotos de origem: pasta irmã `../now-service-catalogo-fonte/` (fora deste
  repositório), com `catalogo-intelbras/fotos/` e `papaiz-2026/fotos/`. Pode ser
  passada outra pasta com `--fotos`.

## Como gerar de novo

```powershell
python gerador/gerar_catalogo.py
python gerador/validar_catalogo.py
```

Requer Python 3 e Pillow (`pip install pillow`). O gerador:

1. grava as fotos em `assets/catalogo/` com nome de SEO
   (`fechadura-digital-<marca>-<modelo>-franca.jpg`, `-2.jpg`, `-3.jpg`), em JPEG
   progressivo (máx. 1200 px, qualidade 82);
2. gera `fechaduras-digitais-franca/index.html` (grade com os 37 cards, filtros,
   modal com deep link e dados em JSON);
3. gera as 37 páginas `<slug_sugerido>/index.html` com HTML completo, JSON-LD
   (`Product`, `LocalBusiness`, `FAQPage`, `BreadcrumbList`), Open Graph e FAQ;
4. gera `sitemap.xml` (catálogo + 37 produtos) e `robots.txt`.

Marca nova entra sozinha no filtro de marcas; tipo novo precisa ser mapeado em
`GRUPOS`/`grupo_tipo` no script.

## O que o gerador NÃO altera

- `index.html` e `app.js` da home (link "Produtos" no menu/rodapé, banner de
  fechaduras e link em "Fechaduras digitais" são editados à mão).
- `catalogo.css`, `catalogo.js`, favicon e `CNAME`.

O banner da home usa `assets/catalogo/fechadura-digital-intelbras-mfr-1001-franca.jpg`,
gerado a partir do CSV.

## Decisões registradas

- **Domínio canônico:** `https://nowservice.com.br` (sem `www`), porque
  `https://www.nowservice.com.br` responde **301** para o apex. As URLs canônicas,
  Open Graph, JSON-LD e sitemap usam o apex.
- **Telefone:** todo o site usa **(16) 98183-4327**
  (`https://wa.me/5516981834327`), conforme a especificação do catálogo. O número
  antigo (16) 98214-2629 foi removido da home.
- **Disponibilidade no schema:** `https://schema.org/PreOrder` em todos os
  produtos, porque o atendimento é sob encomenda (uma semana após a confirmação).
- **Sem `sameAs`:** não havia links de Instagram/Facebook/Google no projeto;
  nada foi inventado.
- **Preço:** `parcela_12x`, `preco_avista` e `preco_total` nunca são recalculados;
  o schema usa o valor numérico exato de `preco_total`.

## Homologação e publicação

Antes de publicar, rode os dois comandos acima e teste no navegador (inclusive no
celular). A publicação é `git push origin main` no repositório
`ADMNOWSERVICE/site-institucional`; o GitHub Pages publica sozinho.
