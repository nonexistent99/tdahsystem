import { Platform } from 'react-native';

// Endereço do servidor do bot. Defina EXPO_PUBLIC_API_URL no .env do app.
// Na versão web servida pelo próprio servidor, o endereço é o mesmo da página.
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || (Platform.OS === 'web' ? '' : 'http://localhost:8000')).replace(/\/$/, '');

export type Tarefa = {
  id: number;
  titulo: string;
  area: 'mente' | 'corpo' | 'casa' | 'profissional';
  minutos: number;
  horario: string | null;
  primeiro_passo: string | null;
  pontos: number;
  status: 'pendente' | 'comecou' | 'feita';
  grupo: 'hoje' | 'semana' | 'depois';
};

export type Plano = { dia: string; dia_semana: string; hoje: Tarefa[]; semana: Tarefa[]; depois: Tarefa[] };

export type Perfil = {
  nome: string | null;
  fe: 'evangelica' | 'catolica' | 'nenhuma' | null;
  canal: 'whatsapp' | 'app' | 'ambos';
  cadastro_completo: boolean;
  pontos: number;
  nivel: number;
  nivel_inicio: number;
  nivel_fim: number;
  sequencia: number;
  melhor_sequencia: number;
  estrelas: number;
};

export type RespostaDespejo =
  | { situacao: 'crise'; mensagem: string }
  | { situacao: 'ok'; acolhimento: string; fechamento: string; plano: Plano; perfil: Perfil; transcricao?: string };

export class ErroApi extends Error {
  constructor(public status: number, mensagem: string) {
    super(mensagem);
  }
}

async function chamar<T>(caminho: string, opcoes: RequestInit & { token?: string | null } = {}): Promise<T> {
  const { token, headers, ...resto } = opcoes;
  let r: Response;
  try {
    r = await fetch(`${API_URL}/app/v1${caminho}`, {
      ...resto,
      headers: {
        ...(resto.body && !(resto.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...headers,
      },
    });
  } catch {
    throw new ErroApi(0, 'Sem conexão. Confere a internet e tenta de novo.');
  }
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) {
    const detalhe = typeof corpo?.detail === 'string' ? corpo.detail : 'Algo deu errado. Tenta de novo.';
    throw new ErroApi(r.status, detalhe);
  }
  return corpo as T;
}

const json = (dados: unknown) => JSON.stringify(dados);

export const api = {
  pedirCodigo: (telefone: string) => chamar<{ ok: true }>('/codigo', { method: 'POST', body: json({ telefone }) }),
  entrar: (telefone: string, codigo: string, aceito_termos: boolean) =>
    chamar<{ token: string; perfil: Perfil }>('/entrar', {
      method: 'POST',
      body: json({ telefone, codigo, aceito_termos }),
    }),
  sair: (token: string) => chamar('/sair', { method: 'POST', token }),
  eu: (token: string) => chamar<Perfil>('/eu', { token }),
  atualizarEu: (token: string, dados: Partial<Pick<Perfil, 'nome' | 'fe' | 'canal'>>) =>
    chamar<Perfil>('/eu', { method: 'PUT', body: json(dados), token }),
  apagarConta: (token: string) => chamar('/eu', { method: 'DELETE', token }),
  salvarPush: (token: string, pushToken: string) =>
    chamar('/push', { method: 'POST', body: json({ token: pushToken }), token }),
  plano: (token: string) => chamar<Plano>('/plano', { token }),
  despejoTexto: (token: string, texto: string) =>
    chamar<RespostaDespejo>('/despejo', { method: 'POST', body: json({ texto }), token }),
  despejoAudio: async (token: string, uri: string) => {
    const form = new FormData();
    if (Platform.OS === 'web') {
      const blob = await (await fetch(uri)).blob();
      form.append('audio', blob, 'despejo.webm');
    } else {
      // No celular o FormData aceita o arquivo pelo endereço local.
      form.append('audio', { uri, name: 'despejo.m4a', type: 'audio/m4a' } as unknown as Blob);
    }
    return chamar<RespostaDespejo & { transcricao: string }>('/despejo/audio', { method: 'POST', body: form, token });
  },
  fiz: (token: string, id: number) =>
    chamar<{ ja_feita: boolean; ganhou: number; estrela: boolean; subiu_nivel: boolean; perfil: Perfil; plano: Plano }>(
      `/tarefas/${id}/fiz`,
      { method: 'POST', token },
    ),
  comecei: (token: string, id: number) =>
    chamar<{ ganhou: number; perfil: Perfil; plano: Plano }>(`/tarefas/${id}/comecei`, { method: 'POST', token }),
  adiar: (token: string, id: number) =>
    chamar<{ nova_hora: string | null; foi_para_semana: boolean; plano: Plano }>(`/tarefas/${id}/adiar`, {
      method: 'POST',
      token,
    }),
};
