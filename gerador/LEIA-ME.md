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
4. gera `avaliacoes/index.html` (página de avaliações com JSON-LD `LocalBusiness`
   + `aggregateRating`/`review`) e `llms.txt`, a partir de
   `gerador/avaliacoes-google.json`;
5. gera `instalacao-fechadura-digital-franca/index.html` (página de serviço com
   JSON-LD `Service`, `LocalBusiness`, `FAQPage` e `BreadcrumbList`) e o link
   para ela no rodapé de todas as páginas e no catálogo;
6. gera `checkout/index.html` (checkout da loja Meta: lê `products=ID:quantidade` e
   `coupon` da URL, resolve os IDs do catálogo e encaminha o pedido ao WhatsApp
   (16) 98183-4327; usa o JSON de produtos embutido e os arquivos estáticos
   `checkout.js` e `checkout.css` da raiz, sem pagamento online);
7. gera as páginas legais para o app da Meta: `politica-de-privacidade/index.html`,
   `termos-de-uso/index.html` e `exclusao-de-dados/index.html`, e coloca os três
   links no rodapé de todas as páginas geradas;
8. gera `sitemap.xml` (home, catálogo, instalação, avaliações, as três páginas
   legais + 37 produtos) e `robots.txt`.

## Atualizar as avaliações do Google

Edite **`gerador/avaliacoes-google.json`** e rode o gerador. Campos:

- `nota` e `total`: os números reais do perfil do Google (nota em formato `5.0`);
- `atualizado_em`: data em que os números foram conferidos (`AAAA-MM-DD`), que vira
  "Última atualização" na página e no `llms.txt`;
- `avaliacoes`: somente avaliações reais (autor, nota, texto). **Não invente**
  avaliação, nome ou texto; se não houver texto real, deixe a lista vazia — o
  schema mantém só o `aggregateRating` e a página não mostra cards;
- `url_avaliar`: link do botão "Avaliar a Now Service no Google".

O `reviewCount` do schema usa `total`; o bloco `review` só inclui as avaliações
com texto real registradas no JSON. Se a data real da avaliação for conhecida,
informe `"data": "AAAA-MM-DD"` no item da avaliação — `datePublished` só aparece
quando esse campo existe (não invente a data).

Marca nova entra sozinha no filtro de marcas; tipo novo precisa ser mapeado em
`GRUPOS`/`grupo_tipo` no script.

## O que o gerador NÃO altera

- `index.html` e `app.js` da home (links "Produtos"/"Avaliações" e os três links
  legais no rodapé, banner de fechaduras, link em "Fechaduras digitais" e a seção
  de prova social com a avaliação real são editados à mão).
- `catalogo.css`, `catalogo.js`, favicon e `CNAME`.
- `checkout.js`, `checkout.css` e os ícones/fontes já existentes.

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
