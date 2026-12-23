/*
 * Checkout da Now Service para a loja da Meta (Facebook/Instagram Shops).
 * Recebe o carrinho no parâmetro `products=ID:quantidade,ID:quantidade` (e `coupon` opcional),
 * monta o pedido com os preços do catálogo do site e encaminha ao WhatsApp da empresa.
 * Não há pagamento online neste site.
 */
(function (global) {
  'use strict';

  var WHATSAPP = '5516981834327';

  function paraCentavos(valor) {
    if (typeof valor === 'number') return Math.round(valor * 100);
    var texto = String(valor == null ? '' : valor).trim().replace(',', '.');
    var m = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(texto);
    if (!m) return 0;
    var reais = parseInt(m[2], 10);
    var centavos = parseInt(((m[3] || '') + '00').slice(0, 2), 10);
    return (m[1] === '-' ? -1 : 1) * (reais * 100 + centavos);
  }

  function formatarCentavos(valor) {
    var numero = Math.round(Number(valor) || 0);
    var sinal = numero < 0 ? '-' : '';
    var absoluto = Math.abs(numero);
    var reais = String(Math.floor(absoluto / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    var centavos = String(absoluto % 100).padStart(2, '0');
    return sinal + 'R$ ' + reais + ',' + centavos;
  }

  function normalizarTexto(valor) {
    return String(valor == null ? '' : valor)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, ' ')
      .trim();
  }

  function escaparHtml(valor) {
    return String(valor == null ? '' : valor)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function parseProducts(bruto) {
    var itens = [];
    var erros = [];
    var texto = String(bruto == null ? '' : bruto).trim();
    if (!texto) return { itens: itens, erros: erros };
    texto.split(',').forEach(function (parteBruta) {
      var parte = String(parteBruta || '').trim();
      if (!parte) return;
      var separador = parte.lastIndexOf(':');
      var id = separador === -1 ? parte : parte.slice(0, separador).trim();
      var qtdBruta = separador === -1 ? '1' : parte.slice(separador + 1).trim();
      if (!id) {
        erros.push('Item sem identificador no carrinho.');
        return;
      }
      var quantidade = Number(qtdBruta || '1');
      if (!Number.isInteger(quantidade) || quantidade < 1 || quantidade > 999) {
        erros.push('Quantidade inválida para o produto ' + id + '.');
        return;
      }
      itens.push({ id: id, quantidade: quantidade });
    });
    return { itens: itens, erros: erros };
  }

  function parseCoupon(bruto) {
    var texto = String(bruto == null ? '' : bruto).trim().replace(/[\u0000-\u001f\u007f]/g, '').slice(0, 60);
    return texto || null;
  }

  function montarIndice(produtos) {
    var indice = {};
    function adicionar(chaveBruta, posicao) {
      var chave = String(chaveBruta == null ? '' : chaveBruta).trim().toLowerCase();
      if (!chave) return;
      if (!indice[chave]) indice[chave] = [];
      if (indice[chave].indexOf(posicao) === -1) indice[chave].push(posicao);
      var normalizada = normalizarTexto(chaveBruta);
      if (normalizada) {
        if (!indice[normalizada]) indice[normalizada] = [];
        if (indice[normalizada].indexOf(posicao) === -1) indice[normalizada].push(posicao);
      }
    }
    (produtos || []).forEach(function (produto, posicao) {
      adicionar(produto.codigo, posicao);
      adicionar(produto.slug, posicao);
      adicionar(produto.marca + ' ' + produto.modelo, posicao);
      adicionar(produto.modelo, posicao);
    });
    return indice;
  }

  function resolverProduto(indice, idBruto) {
    var bruto = String(idBruto == null ? '' : idBruto).trim().toLowerCase();
    var normalizado = normalizarTexto(idBruto);
    var achados = indice[bruto] || indice[normalizado] || [];
    if (achados.length === 0) return { estado: 'desconhecido' };
    if (achados.length > 1) return { estado: 'ambiguo' };
    return { estado: 'ok', posicao: achados[0] };
  }

  function montarCarrinho(produtos, productsBruto, couponBruto) {
    var lista = Array.isArray(produtos) ? produtos : [];
    var indice = montarIndice(lista);
    var parse = parseProducts(productsBruto);
    var erros = parse.erros.slice();
    var desconhecidos = [];
    var porPosicao = {};

    parse.itens.forEach(function (item) {
      var achado = resolverProduto(indice, item.id);
      if (achado.estado === 'desconhecido') {
        desconhecidos.push(item.id);
        return;
      }
      if (achado.estado === 'ambiguo') {
        erros.push('O identificador "' + item.id + '" combina com mais de um produto do catálogo.');
        return;
      }
      var atual = porPosicao[achado.posicao];
      if (atual) atual.quantidade += item.quantidade;
      else porPosicao[achado.posicao] = { produto: lista[achado.posicao], quantidade: item.quantidade };
    });

    var itens = Object.keys(porPosicao).map(function (chave) {
      var entrada = porPosicao[chave];
      var produto = entrada.produto;
      var quantidade = entrada.quantidade;
      var unitarioCartao = paraCentavos(produto.preco_total);
      var unitarioAvista = paraCentavos(produto.preco_avista);
      return {
        produto: produto,
        quantidade: quantidade,
        unitarioCartao: unitarioCartao,
        unitarioAvista: unitarioAvista,
        subtotalCartao: unitarioCartao * quantidade,
        subtotalAvista: unitarioAvista * quantidade,
      };
    });
    itens.sort(function (a, b) { return Number(a.produto.ordem || 0) - Number(b.produto.ordem || 0); });

    var totalCartao = 0;
    var totalAvista = 0;
    var totalPecas = 0;
    itens.forEach(function (item) {
      totalCartao += item.subtotalCartao;
      totalAvista += item.subtotalAvista;
      totalPecas += item.quantidade;
    });

    return {
      itens: itens,
      erros: erros,
      desconhecidos: desconhecidos,
      cupom: parseCoupon(couponBruto),
      totalCartao: totalCartao,
      totalAvista: totalAvista,
      totalPecas: totalPecas,
      vazio: itens.length === 0 && desconhecidos.length === 0 && erros.length === 0,
      valido: itens.length > 0 && desconhecidos.length === 0 && erros.length === 0,
    };
  }

  function montarMensagemWhatsApp(carrinho, dadosCliente, origem) {
    var linhas = ['Olá! Quero fechar o pedido pelo checkout da Now Service.'];
    if (origem) linhas.push('Origem do carrinho: ' + String(origem).slice(0, 60));
    linhas.push('', 'Itens:');
    (carrinho.itens || []).forEach(function (item) {
      var p = item.produto;
      linhas.push(
        '- ' + item.quantidade + 'x ' + p.marca + ' ' + p.modelo + ' (cód. ' + p.codigo + ') — ' +
        '12x no cartão total ' + formatarCentavos(item.subtotalCartao) +
        ' / à vista ' + formatarCentavos(item.subtotalAvista)
      );
    });
    if (carrinho.cupom) linhas.push('Cupom informado: ' + carrinho.cupom + ' (a confirmar)');
    linhas.push(
      '',
      'Total no cartão (12x): ' + formatarCentavos(carrinho.totalCartao),
      'Total à vista: ' + formatarCentavos(carrinho.totalAvista)
    );
    var dados = dadosCliente || {};
    var campos = [
      ['Nome', dados.nome, 80],
      ['Telefone', dados.telefone, 30],
      ['Cidade/bairro', dados.cidade, 100],
      ['Observação', dados.observacao, 300],
    ];
    var preenchidos = campos.filter(function (c) { return String(c[1] == null ? '' : c[1]).trim(); });
    if (preenchidos.length) {
      linhas.push('');
      preenchidos.forEach(function (c) {
        linhas.push(c[0] + ': ' + String(c[1]).trim().slice(0, c[2]));
      });
    }
    linhas.push(
      '',
      'Regras: preço já inclui instalação e configuração; sob encomenda, agendamento em até uma semana (não há instalação no mesmo dia nem no dia seguinte); atendimento em Franca/SP e região, raio de 100 km; não enviamos pelos Correios; devolução em 7 dias com retirada pela empresa; garantia de instalação de 90 dias.'
    );
    return linhas.join('\n');
  }

  function montarUrlWhatsApp(mensagem) {
    return 'https://wa.me/' + WHATSAPP + '?text=' + encodeURIComponent(mensagem);
  }

  var Logica = {
    WHATSAPP: WHATSAPP,
    paraCentavos: paraCentavos,
    formatarCentavos: formatarCentavos,
    normalizarTexto: normalizarTexto,
    escaparHtml: escaparHtml,
    parseProducts: parseProducts,
    parseCoupon: parseCoupon,
    montarIndice: montarIndice,
    montarCarrinho: montarCarrinho,
    montarMensagemWhatsApp: montarMensagemWhatsApp,
    montarUrlWhatsApp: montarUrlWhatsApp,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = Logica;
  if (global) global.CheckoutNowService = Logica;
  if (typeof document === 'undefined') return;

  function iniciar() {
    var dadosEl = document.getElementById('checkout-dados');
    if (!dadosEl) return;
    var dados = { produtos: [] };
    try { dados = JSON.parse(dadosEl.textContent || '{}'); } catch (e) { dados = { produtos: [] }; }
    var produtos = Array.isArray(dados.produtos) ? dados.produtos : [];

    var params = new URLSearchParams(window.location.search);
    var carrinho = montarCarrinho(produtos, params.get('products'), params.get('coupon'));
    var origem = params.get('cart_origin') || '';

    var listaEl = document.getElementById('checkout-itens');
    var vazioEl = document.getElementById('checkout-vazio');
    var avisosEl = document.getElementById('checkout-avisos');
    var resumoEl = document.getElementById('checkout-resumo-conteudo');
    var botaoEl = document.getElementById('checkout-whatsapp');

    function lerCampos() {
      function valor(id) {
        var campo = document.getElementById(id);
        return campo ? campo.value : '';
      }
      return {
        nome: valor('checkout-nome'),
        telefone: valor('checkout-telefone'),
        cidade: valor('checkout-cidade'),
        observacao: valor('checkout-observacao'),
      };
    }

    function atualizarLink() {
      if (!botaoEl) return;
      if (!carrinho.valido) {
        botaoEl.removeAttribute('href');
        botaoEl.setAttribute('aria-disabled', 'true');
        botaoEl.classList.add('checkout-botao-desativado');
        return;
      }
      var mensagem = montarMensagemWhatsApp(carrinho, lerCampos(), origem);
      botaoEl.setAttribute('href', montarUrlWhatsApp(mensagem));
      botaoEl.removeAttribute('aria-disabled');
      botaoEl.classList.remove('checkout-botao-desativado');
    }

    function renderizarItens() {
      if (!listaEl) return;
      if (carrinho.itens.length === 0) {
        listaEl.innerHTML = '';
        if (vazioEl) vazioEl.hidden = false;
        return;
      }
      if (vazioEl) vazioEl.hidden = true;
      listaEl.innerHTML = carrinho.itens.map(function (item) {
        var p = item.produto;
        return '<article class="checkout-item">' +
          '<a class="checkout-item-foto" href="' + escaparHtml(p.url) + '">' +
            '<img src="' + escaparHtml(p.imagem) + '" alt="' + escaparHtml(p.marca + ' ' + p.modelo) + '" loading="lazy" width="120" height="120" />' +
          '</a>' +
          '<div class="checkout-item-info">' +
            '<p class="checkout-item-marca">' + escaparHtml(p.marca) + '</p>' +
            '<h3><a href="' + escaparHtml(p.url) + '">' + escaparHtml(p.modelo) + '</a></h3>' +
            '<p class="checkout-item-codigo">Código: ' + escaparHtml(p.codigo) + '</p>' +
            '<p class="checkout-item-preco">Quantidade: <strong>' + item.quantidade + '</strong> · 12x no cartão · à vista ' + formatarCentavos(item.unitarioAvista) + '</p>' +
            '<p class="checkout-item-total">Total do item: ' + formatarCentavos(item.subtotalCartao) + ' no cartão (12x) ou ' + formatarCentavos(item.subtotalAvista) + ' à vista</p>' +
          '</div>' +
          '<div class="checkout-item-qtd" aria-label="Quantidade">' + item.quantidade + 'x</div>' +
        '</article>';
      }).join('');
    }

    function renderizarResumo() {
      if (resumoEl) {
        if (carrinho.itens.length === 0) {
          resumoEl.innerHTML = '<p>Nenhum item reconhecido no carrinho.</p>';
        } else {
          resumoEl.innerHTML =
            '<p><span>Itens</span><strong>' + carrinho.totalPecas + '</strong></p>' +
            '<p><span>Total no cartão (12x)</span><strong>' + formatarCentavos(carrinho.totalCartao) + '</strong></p>' +
            '<p class="checkout-total-avista"><span>Total à vista</span><strong>' + formatarCentavos(carrinho.totalAvista) + '</strong></p>' +
            (carrinho.cupom
              ? '<p class="checkout-cupom"><span>Cupom informado</span><strong>' + escaparHtml(carrinho.cupom) + '</strong></p>' +
                '<p class="checkout-cupom-nota">O cupom será confirmado pela Now Service no WhatsApp; o total acima é o preço de tabela.</p>'
              : '');
        }
      }
      if (!avisosEl) return;
      var blocos = [];
      if (carrinho.vazio) {
        blocos.push('<p class="checkout-aviso checkout-aviso-info">Seu carrinho está vazio ou o link veio sem os produtos. Escolha um modelo no <a href="/fechaduras-digitais-franca/">catálogo</a> ou fale com a Now Service no <a href="https://wa.me/5516981834327" target="_blank" rel="noopener">WhatsApp</a>.</p>');
      }
      if (carrinho.desconhecidos.length > 0) {
        blocos.push('<p class="checkout-aviso checkout-aviso-erro">Não encontramos no catálogo do site: <strong>' +
          carrinho.desconhecidos.map(escaparHtml).join(', ') +
          '</strong>. Confira o link ou fale com a Now Service no <a href="https://wa.me/5516981834327" target="_blank" rel="noopener">WhatsApp</a>.</p>');
      }
      if (carrinho.erros.length > 0) {
        blocos.push('<p class="checkout-aviso checkout-aviso-erro">' + carrinho.erros.map(escaparHtml).join(' ') + '</p>');
      }
      avisosEl.innerHTML = blocos.join('');
    }

    function atualizarTudo() {
      carrinho = montarCarrinho(produtos, params.get('products'), params.get('coupon'));
      renderizarItens();
      renderizarResumo();
      atualizarLink();
    }

    ['checkout-nome', 'checkout-telefone', 'checkout-cidade', 'checkout-observacao'].forEach(function (id) {
      var campo = document.getElementById(id);
      if (campo) campo.addEventListener('input', atualizarLink);
    });
    var formulario = document.getElementById('checkout-dados-cliente');
    if (formulario) formulario.addEventListener('submit', function (evento) { evento.preventDefault(); });

    atualizarTudo();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})(typeof window !== 'undefined' ? window : this);
