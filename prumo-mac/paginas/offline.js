document.getElementById('servidor').textContent = new URLSearchParams(location.search).get('servidor') || '';
document.getElementById('tentar').addEventListener('click', () => window.prumoMac.tentar());
document.getElementById('mudar').addEventListener('click', () => window.prumoMac.abrirServidor());
