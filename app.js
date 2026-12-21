const services = [
  { number: '01', icon: '⌂', title: 'Instalação de produtos inteligentes', description: 'Comprou pela internet e não sabe instalar? Nós instalamos e configuramos para você.', items: ['Fechaduras digitais', 'Câmeras e campainhas', 'Interruptores e tomadas', 'Alexa, Google Home e sensores'], href: 'https://wa.me/5516981834327?text=Ol%C3%A1%2C%20preciso%20de%20instala%C3%A7%C3%A3o%20de%20produtos%20inteligentes.', buttonText: 'Instalar produtos inteligentes', image: 'assets/instalacao-produtos-inteligentes-comprados-online-now-service.webp', imageAlt: 'Instalação de produtos inteligentes comprados pela internet, como fechadura digital, câmera Wi-Fi, lâmpada e tomada inteligente', imageTitle: 'Instalação de Produtos Inteligentes Comprados Online', position: 'center center' },
  { number: '02', icon: '▥', title: 'Portões e acesso', description: 'Automação, instalação e soluções para facilitar o acesso à sua casa.', items: ['Motores de portão', 'Controle pelo celular', 'Fechaduras e vídeo porteiros', 'Sensores e fotocélulas'], href: 'https://wa.me/5516981834327?text=Ol%C3%A1%2C%20preciso%20de%20um%20servi%C3%A7o%20para%20port%C3%B5es%20e%20acesso.', buttonText: 'Automatizar meu portão', image: 'assets/automacao-de-portao-abertura-pelo-celular-now-service.webp', imageAlt: 'Automação de portão com abertura e controle pelo celular, motor de portão e acesso inteligente', imageTitle: 'Automação de Portão e Acesso pelo Celular', position: 'center center' },
  { number: '03', icon: '◉', title: 'Segurança', description: 'Instalação de câmeras IP e soluções modernas de segurança.', items: ['Câmeras Wi-Fi e IP', 'Sensores de movimento', 'Visão noturna inteligente', 'Acesso pelo celular'], href: 'https://wa.me/5516981834327?text=Ol%C3%A1%2C%20preciso%20de%20um%20servi%C3%A7o%20de%20seguran%C3%A7a%20ou%20instala%C3%A7%C3%A3o%20de%20c%C3%A2mera.', buttonText: 'Instalar câmeras', image: 'assets/instalacao-camera-inteligente-wifi-ip-visao-remota-celular-now-service.webp', imageAlt: 'Instalação de câmeras inteligentes Wi-Fi e IP com acesso remoto pelo celular, visão da casa e inteligência artificial', imageTitle: 'Câmeras Inteligentes Wi-Fi e IP com Acesso pelo Celular', position: 'center center' },
  { number: '04', icon: 'ϟ', title: 'Carregadores veiculares', description: 'Instalação profissional de carregadores para veículos elétricos.', items: ['Instalação de Wallbox', 'Adequação elétrica', 'Proteções e disjuntores', 'Avaliação da instalação'], href: 'https://wa.me/5516981834327?text=Ol%C3%A1%2C%20preciso%20de%20um%20servi%C3%A7o%20sobre%20o%20carregador%20do%20meu%20carro.', buttonText: 'Instalar carregador', image: 'assets/instalacao-carregador-veicular-eletrico-wallbox-now-service.webp', imageAlt: 'Instalação de carregador para carro elétrico, Wallbox residencial e carregamento de veículo elétrico', imageTitle: 'Instalação de Carregador Veicular Elétrico e Wallbox', position: 'center center' }
];

document.querySelector('#service-grid').innerHTML = services.map((service) => `
  <article class="service-card">
    <div class="service-image"><img src="${service.image ?? 'assets/now-service-home-tech.png'}" style="object-position:${service.position}" alt="${service.imageAlt ?? `${service.title} pela Now Service`}" title="${service.imageTitle ?? service.title}" loading="lazy" /><span class="service-number">${service.number}</span><span class="service-icon">${service.icon}</span></div>
    <div class="service-content"><h3>${service.title}</h3><p>${service.description}</p><ul>${service.items.map((item) => `<li>${item === 'Fechaduras digitais' ? `<a href="/fechaduras-digitais-franca/">${item}</a>` : item}</li>`).join('')}</ul><a class="button button-small" href="${service.href}">${service.buttonText} <span>→</span></a></div>
  </article>`).join('');

const toggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('.navigation');
toggle.addEventListener('click', () => { const open = nav.classList.toggle('open'); toggle.setAttribute('aria-expanded', open); });
document.querySelectorAll('.navigation a').forEach((link) => link.addEventListener('click', () => nav.classList.remove('open')));

const whatsappFlutuante = document.querySelector('.whatsapp-flutuante');
if (whatsappFlutuante) {
  const atualizarFlutuante = () => whatsappFlutuante.classList.toggle('visivel', window.scrollY > 300);
  window.addEventListener('scroll', atualizarFlutuante, { passive: true });
  atualizarFlutuante();
}
