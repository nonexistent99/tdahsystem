const q = new URLSearchParams(location.search);
const campo = document.getElementById('endereco');
const erro = document.getElementById('erro');
campo.value = q.get('atual') || '';
campo.focus();

async function salvar(endereco) {
  erro.textContent = '';
  const r = await window.prumoMac.salvarServidor(endereco);
  if (!r.ok) erro.textContent = r.erro;
}

document.getElementById('salvar').addEventListener('click', () => salvar(campo.value));
document.getElementById('padrao').addEventListener('click', () => salvar(q.get('padrao')));
campo.addEventListener('keydown', (e) => e.key === 'Enter' && salvar(campo.value));
