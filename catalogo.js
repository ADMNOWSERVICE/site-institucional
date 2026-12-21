/* =====================================================================
   Catálogo de fechaduras — menu, filtros, pop-up (modal) e galeria.
   Sem dependências. O HTML inicial já contém os cards e as páginas de
   produto; este script só melhora a navegação.
   ===================================================================== */
(() => {
  'use strict';

  const qs = (seletor, raiz = document) => raiz.querySelector(seletor);
  const qsa = (seletor, raiz = document) => Array.from(raiz.querySelectorAll(seletor));
  const escapar = (valor) =>
    String(valor).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* Menu mobile */
  const toggle = qs('.menu-toggle');
  const nav = qs('.navigation');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const aberto = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(aberto));
    });
    qsa('a', nav).forEach((link) =>
      link.addEventListener('click', () => {
        nav.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      })
    );
  }

  /* Botão flutuante do WhatsApp aparece depois de rolar a página */
  const flutuante = qs('.whatsapp-flutuante');
  if (flutuante) {
    const atualizarFlutuante = () => {
      flutuante.classList.toggle('visivel', window.scrollY > 300);
    };
    window.addEventListener('scroll', atualizarFlutuante, { passive: true });
    atualizarFlutuante();
  }

  /* Galeria da página individual do produto */
  const galeria = qs('.produto-galeria');
  if (galeria) {
    const principal = qs('#galeria-imagem', galeria);
    const thumbs = qsa('.galeria-thumb', galeria);
    thumbs.forEach((btn) => {
      btn.addEventListener('click', () => {
        if (!principal) return;
        principal.src = btn.dataset.src;
        principal.alt = btn.dataset.alt;
        principal.width = Number(btn.dataset.width);
        principal.height = Number(btn.dataset.height);
        thumbs.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
      });
    });
  }

  /* Catálogo: filtros, busca, ordenação e pop-up */
  const grade = qs('#catalogo-grade');
  const dadosEl = qs('#catalogo-dados');
  if (!grade || !dadosEl) return;

  let dados = { catalogo: '/fechaduras-digitais-franca/', produtos: {} };
  try {
    dados = JSON.parse(dadosEl.textContent);
  } catch (erro) {
    console.error('Falha ao ler os dados do catálogo.', erro);
  }

  const cards = qsa('.produto-card', grade);
  const estado = { marca: 'todas', tipo: 'todos', busca: '', ordem: 'padrao' };
  const contagem = qs('#catalogo-contagem');
  const vazio = qs('#catalogo-vazio');
  const selectTipo = qs('#filtro-tipo');
  const inputBusca = qs('#filtro-busca');
  const selectOrdem = qs('#filtro-ordenar');
  const chipsMarca = qsa('.chip[data-marca]');

  const normalizar = (texto) =>
    String(texto)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();

  function aplicarFiltros() {
    let visiveis = 0;
    cards.forEach((card) => {
      const okMarca = estado.marca === 'todas' || card.dataset.marca === estado.marca;
      const okTipo = estado.tipo === 'todos' || card.dataset.tipoGrupo === estado.tipo;
      const okBusca = !estado.busca || card.dataset.busca.includes(estado.busca);
      const mostrar = okMarca && okTipo && okBusca;
      card.hidden = !mostrar;
      if (mostrar) visiveis += 1;
    });

    if (estado.ordem === 'padrao') {
      cards
        .slice()
        .sort((a, b) => Number(a.dataset.ordem) - Number(b.dataset.ordem))
        .forEach((card) => grade.appendChild(card));
    } else {
      const sinal = estado.ordem === 'menor' ? 1 : -1;
      cards
        .slice()
        .sort((a, b) => {
          const diferenca = (parseFloat(a.dataset.preco) - parseFloat(b.dataset.preco)) * sinal;
          return diferenca !== 0 ? diferenca : Number(a.dataset.ordem) - Number(b.dataset.ordem);
        })
        .forEach((card) => grade.appendChild(card));
    }

    if (contagem) {
      contagem.textContent = `${visiveis} ${visiveis === 1 ? 'fechadura' : 'fechaduras'}`;
    }
    if (vazio) vazio.hidden = visiveis !== 0;
  }

  chipsMarca.forEach((chip) => {
    chip.addEventListener('click', () => {
      estado.marca = chip.dataset.marca;
      chipsMarca.forEach((b) => b.setAttribute('aria-pressed', String(b === chip)));
      aplicarFiltros();
    });
  });

  if (selectTipo) {
    selectTipo.addEventListener('change', () => {
      estado.tipo = selectTipo.value;
      aplicarFiltros();
    });
  }

  if (inputBusca) {
    inputBusca.addEventListener('input', () => {
      estado.busca = normalizar(inputBusca.value);
      aplicarFiltros();
    });
  }

  if (selectOrdem) {
    selectOrdem.addEventListener('change', () => {
      estado.ordem = selectOrdem.value;
      aplicarFiltros();
    });
  }

  const limpar = qs('#limpar-filtros');
  if (limpar) {
    limpar.addEventListener('click', () => {
      estado.marca = 'todas';
      estado.tipo = 'todos';
      estado.busca = '';
      estado.ordem = 'padrao';
      chipsMarca.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.marca === 'todas')));
      if (selectTipo) selectTipo.value = 'todos';
      if (inputBusca) inputBusca.value = '';
      if (selectOrdem) selectOrdem.value = 'padrao';
      aplicarFiltros();
    });
  }

  /* ------------------------- Pop-up do produto ----------------------- */
  const overlay = qs('#produto-modal');
  const modalConteudo = qs('#modal-conteudo');
  const modalCta = qs('#modal-cta');
  if (!overlay || !modalConteudo || !modalCta) return;

  const btnFechar = qs('.modal-fechar', overlay);
  const catalogoUrl = dados.catalogo || '/fechaduras-digitais-franca/';
  let modalAberto = false;
  let ultimoFoco = null;
  const fundo = qsa('body > header, body > main, body > footer, body > .whatsapp-flutuante');

  function definirFundoInerte(inerte) {
    fundo.forEach((el) => {
      if (inerte) el.setAttribute('inert', '');
      else el.removeAttribute('inert');
    });
  }

  function ativarGaleriaModal() {
    const principal = qs('#modal-galeria-principal', modalConteudo);
    const thumbs = qsa('.modal-thumb', modalConteudo);
    thumbs.forEach((btn) => {
      btn.addEventListener('click', () => {
        if (!principal) return;
        principal.src = btn.dataset.src;
        principal.alt = btn.dataset.alt;
        principal.width = Number(btn.dataset.width);
        principal.height = Number(btn.dataset.height);
        thumbs.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
      });
    });
  }

  function montarModal(slug) {
    const p = dados.produtos[slug];
    if (!p) return false;
    const imagens = p.imagens || [];
    const principal = imagens[0];
    if (!principal) return false;

    const thumbs =
      imagens.length > 1
        ? `<div class="modal-thumbs" role="group" aria-label="Fotos do produto">${imagens
            .map(
              (img, i) =>
                `<button type="button" class="modal-thumb" data-src="${escapar(img.src)}" data-alt="${escapar(
                  img.alt
                )}" data-width="${img.width}" data-height="${img.height}" aria-label="Ver foto ${i + 1} de ${
                  imagens.length
                }" aria-pressed="${i === 0 ? 'true' : 'false'}"><img src="${escapar(img.src)}" alt="${escapar(
                  img.alt
                )}" width="${img.width}" height="${img.height}" loading="lazy" decoding="async" /></button>`
            )
            .join('')}</div>`
        : '';

    modalConteudo.innerHTML = `
      <div class="modal-produto">
        <div class="modal-galeria">
          <figure class="modal-foto">
            <span class="selo-instalada">${escapar(p.selo)}</span>
            <img id="modal-galeria-principal" src="${escapar(principal.src)}" alt="${escapar(principal.alt)}" width="${
      principal.width
    }" height="${principal.height}" decoding="async" />
          </figure>
          ${thumbs}
        </div>
        <div class="modal-info">
          <p class="produto-marca">${escapar(p.movel ? 'Fechadura para móveis' : 'Fechadura digital')}</p>
          <h2 id="modal-titulo">${escapar(p.marca)} ${escapar(p.modelo)}</h2>
          <p class="produto-vitrine">${escapar(p.titulo)}</p>
          <p class="modal-descricao">${escapar(p.descricao)}</p>
          <h3>Recursos</h3>
          <ul class="lista-recursos">${(p.recursos || []).map((r) => `<li>${escapar(r)}</li>`).join('')}</ul>
          <dl class="produto-ficha-lista">
            <dt>Tipo de instalação</dt><dd>${escapar(p.tipo)}</dd>
            <dt>Código</dt><dd>${escapar(p.codigo)}</dd>
          </dl>
          <div class="preco-bloco">
            <strong class="preco-parcela">${escapar(p.parcela)}</strong>
            <span class="preco-detalhe">${escapar(p.linha12x)}</span>
            <p class="preco-apoio">${escapar(p.apoio)}</p>
          </div>
          <a class="button produto-comprar" href="${escapar(p.whatsapp)}" target="_blank" rel="noopener">QUERO ESSA — COMPRAR NO WHATSAPP →</a>
          <p class="produto-pagamento">Fechamento pelo WhatsApp, sem pagamento online. Sob encomenda: a instalação é agendada em até uma semana após a confirmação.</p>
          <a class="link-pagina-produto" href="${escapar(p.url)}">Abrir página do produto</a>
          <div class="modal-regras">
            <h3>Regras e condições</h3>
            <ul>${(p.regras || []).map((r) => `<li>${escapar(r)}</li>`).join('')}</ul>
            <p class="modal-extra">${escapar(p.extra)}</p>
          </div>
        </div>
      </div>`;

    modalCta.innerHTML = `
      <div class="modal-cta-preco">
        <strong>${escapar(p.parcela)}</strong>
        <span>${escapar(p.linha12x)}</span>
      </div>
      <a class="button modal-cta-botao" href="${escapar(p.whatsapp)}" target="_blank" rel="noopener">QUERO ESSA — COMPRAR NO WHATSAPP →</a>`;

    overlay.setAttribute('aria-label', `${p.marca} ${p.modelo}`);
    ativarGaleriaModal();
    return true;
  }

  function abrirModal(slug, opcoes = {}) {
    const p = dados.produtos[slug];
    if (!p) return;
    if (!modalAberto) ultimoFoco = opcoes.foco || document.activeElement;
    if (!montarModal(slug)) return;

    overlay.hidden = false;
    document.body.classList.add('modal-aberto');
    definirFundoInerte(true);
    modalAberto = true;
    modalConteudo.scrollTop = 0;

    if (opcoes.empilhar !== false && location.pathname !== p.url) {
      history.pushState({ produto: slug, modal: true }, '', p.url);
    }
    if (btnFechar) btnFechar.focus();
  }

  function fecharModal(opcoes = {}) {
    if (!modalAberto) return;
    modalAberto = false;
    overlay.hidden = true;
    document.body.classList.remove('modal-aberto');
    definirFundoInerte(false);
    modalConteudo.innerHTML = '';
    modalCta.innerHTML = '';
    overlay.removeAttribute('aria-label');

    const foco = ultimoFoco;
    ultimoFoco = null;
    if (foco && typeof foco.focus === 'function' && document.contains(foco)) foco.focus();

    if (opcoes.atualizarUrl !== false) {
      if (history.state && history.state.modal) {
        history.back();
      } else if (location.pathname !== catalogoUrl) {
        history.replaceState({}, '', catalogoUrl);
      }
    }
  }

  cards.forEach((card) => {
    card.addEventListener('click', (evento) => {
      if (evento.defaultPrevented || evento.button !== 0) return;
      if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
      const slug = card.dataset.slug;
      if (!slug || !dados.produtos[slug]) return;
      evento.preventDefault();
      abrirModal(slug, { foco: card });
    });
  });

  if (btnFechar) btnFechar.addEventListener('click', () => fecharModal());
  overlay.addEventListener('click', (evento) => {
    if (evento.target === overlay) fecharModal();
  });

  document.addEventListener('keydown', (evento) => {
    if (!modalAberto) return;
    if (evento.key === 'Escape') {
      evento.preventDefault();
      fecharModal();
      return;
    }
    if (evento.key !== 'Tab') return;
    const focaveis = qsa(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      overlay
    ).filter((el) => el.offsetParent !== null && !el.hasAttribute('hidden'));
    if (!focaveis.length) {
      evento.preventDefault();
      return;
    }
    const primeiro = focaveis[0];
    const ultimo = focaveis[focaveis.length - 1];
    if (evento.shiftKey && document.activeElement === primeiro) {
      evento.preventDefault();
      ultimo.focus();
    } else if (!evento.shiftKey && document.activeElement === ultimo) {
      evento.preventDefault();
      primeiro.focus();
    }
  });

  window.addEventListener('popstate', () => {
    const slug = location.pathname.replace(/^\/|\/$/g, '');
    if (dados.produtos[slug]) {
      abrirModal(slug, { empilhar: false });
    } else {
      fecharModal({ atualizarUrl: false });
    }
  });
})();
