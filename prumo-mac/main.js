// App do Prumo para Mac: uma janela que abre o Prumo do servidor, com microfone, menu em português
// e uma página de aviso quando o servidor não responde.
const { app, BrowserWindow, Menu, ipcMain, session, shell, systemPreferences } = require('electron');
const fs = require('fs');
const path = require('path');

const SERVIDOR_PADRAO = 'https://prumo.vanguardsiste.tech';
const PAGINAS = path.join(__dirname, 'paginas');

let janela = null;
let janelaServidor = null;

function arquivoConfig() {
  return path.join(app.getPath('userData'), 'config.json');
}

function enderecoValido(texto) {
  try {
    const u = new URL(texto);
    if (u.protocol === 'https:') return true;
    // http só para testar com o servidor rodando no próprio Mac
    return u.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(u.hostname);
  } catch {
    return false;
  }
}

function servidor() {
  try {
    const c = JSON.parse(fs.readFileSync(arquivoConfig(), 'utf8'));
    if (enderecoValido(c.servidor)) return c.servidor.replace(/\/+$/, '');
  } catch {}
  return SERVIDOR_PADRAO;
}

function origemDoServidor() {
  return new URL(servidor()).origin;
}

function mesmaOrigem(url) {
  try {
    return new URL(url).origin === origemDoServidor();
  } catch {
    return false;
  }
}

function abrirFora(url) {
  if (/^(https?|tel|mailto|facetime-audio):/i.test(url)) shell.openExternal(url);
}

function carregar() {
  if (janela) janela.loadURL(servidor());
}

function criarJanela() {
  janela = new BrowserWindow({
    width: 480,
    height: 900,
    minWidth: 380,
    minHeight: 620,
    title: 'Prumo',
    backgroundColor: '#06222e',
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
    },
  });
  janela.once('ready-to-show', () => janela.show());
  janela.on('closed', () => (janela = null));

  const wc = janela.webContents;
  // Links para fora do Prumo (e o "Ligar para o CVV") abrem no navegador ou no app de chamadas.
  wc.setWindowOpenHandler(({ url }) => {
    abrirFora(url);
    return { action: 'deny' };
  });
  wc.on('will-navigate', (evento, url) => {
    if (url.startsWith('file:') || mesmaOrigem(url)) return;
    evento.preventDefault();
    abrirFora(url);
  });
  wc.on('did-fail-load', (_e, codigo, _desc, url, principal) => {
    // -3 é navegação cancelada, não é erro de verdade.
    if (!principal || codigo === -3 || url.startsWith('file:')) return;
    janela.loadFile(path.join(PAGINAS, 'offline.html'), { query: { servidor: servidor() } });
  });

  carregar();
}

function abrirJanelaServidor() {
  if (janelaServidor) return janelaServidor.focus();
  janelaServidor = new BrowserWindow({
    width: 460,
    height: 260,
    resizable: false,
    minimizable: false,
    title: 'Endereço do servidor',
    backgroundColor: '#06222e',
    parent: janela ?? undefined,
    modal: !!janela,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true },
  });
  janelaServidor.on('closed', () => (janelaServidor = null));
  janelaServidor.loadFile(path.join(PAGINAS, 'servidor.html'), { query: { atual: servidor(), padrao: SERVIDOR_PADRAO } });
}

function deUmaPaginaLocal(evento) {
  return (evento.senderFrame?.url ?? '').startsWith('file:');
}

ipcMain.on('prumo:tentar', () => carregar());
ipcMain.on('prumo:abrir-servidor', () => abrirJanelaServidor());
ipcMain.handle('prumo:salvar-servidor', (evento, endereco) => {
  // Só as páginas do próprio app podem trocar o servidor; o site não pode.
  if (!deUmaPaginaLocal(evento)) return { ok: false, erro: 'Não permitido.' };
  const texto = String(endereco ?? '').trim();
  if (!enderecoValido(texto)) return { ok: false, erro: 'Use um endereço que comece com https://' };
  fs.mkdirSync(app.getPath('userData'), { recursive: true });
  fs.writeFileSync(arquivoConfig(), JSON.stringify({ servidor: texto.replace(/\/+$/, '') }));
  janelaServidor?.close();
  carregar();
  return { ok: true };
});

function montarMenu() {
  const modelo = [
    {
      label: 'Prumo',
      submenu: [
        { role: 'about', label: 'Sobre o Prumo' },
        { type: 'separator' },
        { label: 'Endereço do servidor…', click: abrirJanelaServidor },
        { type: 'separator' },
        { role: 'hide', label: 'Ocultar Prumo' },
        { role: 'hideOthers', label: 'Ocultar outros' },
        { role: 'unhide', label: 'Mostrar tudo' },
        { type: 'separator' },
        { role: 'quit', label: 'Sair do Prumo' },
      ],
    },
    {
      label: 'Editar',
      submenu: [
        { role: 'undo', label: 'Desfazer' },
        { role: 'redo', label: 'Refazer' },
        { type: 'separator' },
        { role: 'cut', label: 'Recortar' },
        { role: 'copy', label: 'Copiar' },
        { role: 'paste', label: 'Colar' },
        { role: 'selectAll', label: 'Selecionar tudo' },
      ],
    },
    {
      label: 'Visualizar',
      submenu: [
        {
          label: 'Recarregar',
          accelerator: 'CmdOrCtrl+R',
          click: () => {
            if (!janela) return;
            if (janela.webContents.getURL().startsWith('file:')) carregar();
            else janela.webContents.reload();
          },
        },
        { type: 'separator' },
        { role: 'resetZoom', label: 'Tamanho normal' },
        { role: 'zoomIn', label: 'Aumentar' },
        { role: 'zoomOut', label: 'Diminuir' },
        { type: 'separator' },
        { role: 'togglefullscreen', label: 'Tela cheia' },
      ],
    },
    {
      label: 'Janela',
      role: 'window',
      submenu: [
        { role: 'minimize', label: 'Minimizar' },
        { role: 'zoom', label: 'Zoom' },
        { role: 'close', label: 'Fechar' },
      ],
    },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(modelo));
}

function configurarPermissoes() {
  const s = session.defaultSession;
  // Microfone só para o Prumo (gravar o despejo). Todo o resto é negado.
  s.setPermissionRequestHandler(async (_wc, permissao, responder, detalhes) => {
    const audioSo = !detalhes.mediaTypes || detalhes.mediaTypes.every((t) => t === 'audio');
    if (permissao === 'media' && audioSo && mesmaOrigem(detalhes.requestingUrl)) {
      const ok = process.platform !== 'darwin' || (await systemPreferences.askForMediaAccess('microphone'));
      return responder(ok);
    }
    responder(false);
  });
  s.setPermissionCheckHandler((_wc, permissao, origem) => permissao === 'media' && mesmaOrigem(origem));
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (!janela) return;
    if (janela.isMinimized()) janela.restore();
    janela.focus();
  });

  app.whenReady().then(() => {
    app.setAboutPanelOptions({
      applicationName: 'Prumo',
      applicationVersion: app.getVersion(),
      copyright: 'Despeja a cabeça. Recebe 3 coisas para fazer hoje.',
    });
    montarMenu();
    configurarPermissoes();
    criarJanela();
    // No Mac, clicar no ícone do Dock com a janela fechada abre de novo.
    app.on('activate', () => {
      if (!janela) criarJanela();
    });
  });

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
  });
}
