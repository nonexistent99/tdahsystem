// Ponte mínima entre as páginas e o app. Não expõe arquivos nem o sistema.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('prumoMac', {
  tentar: () => ipcRenderer.send('prumo:tentar'),
  abrirServidor: () => ipcRenderer.send('prumo:abrir-servidor'),
  salvarServidor: (endereco) => ipcRenderer.invoke('prumo:salvar-servidor', endereco),
});
