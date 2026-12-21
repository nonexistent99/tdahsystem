import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api, ErroApi, type Perfil, type Plano } from './api';
import { gravar, ler } from './armazenamento';

const CHAVE = 'prumo.token';

type Sessao = {
  carregando: boolean;
  token: string | null;
  perfil: Perfil | null;
  plano: Plano | null;
  entrar: (token: string, perfil: Perfil) => Promise<void>;
  sair: () => Promise<void>;
  atualizar: () => Promise<void>;
  setPerfil: (p: Perfil) => void;
  setPlano: (p: Plano) => void;
};

const Contexto = createContext<Sessao | null>(null);

export function ProvedorSessao({ children }: { children: ReactNode }) {
  const [carregando, setCarregando] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [perfil, setPerfil] = useState<Perfil | null>(null);
  const [plano, setPlano] = useState<Plano | null>(null);

  const sair = useCallback(async () => {
    if (token) api.sair(token).catch(() => {});
    await gravar(CHAVE, null);
    setToken(null);
    setPerfil(null);
    setPlano(null);
  }, [token]);

  const carregarDados = useCallback(async (t: string) => {
    try {
      const [p, pl] = await Promise.all([api.eu(t), api.plano(t)]);
      setPerfil(p);
      setPlano(pl);
    } catch (e) {
      if (e instanceof ErroApi && e.status === 401) {
        await gravar(CHAVE, null);
        setToken(null);
      }
    }
  }, []);

  useEffect(() => {
    (async () => {
      const salvo = await ler(CHAVE);
      if (salvo) {
        setToken(salvo);
        await carregarDados(salvo);
      }
      setCarregando(false);
    })();
  }, [carregarDados]);

  const valor = useMemo<Sessao>(
    () => ({
      carregando,
      token,
      perfil,
      plano,
      entrar: async (t, p) => {
        await gravar(CHAVE, t);
        setToken(t);
        setPerfil(p);
        if (p.cadastro_completo) setPlano(await api.plano(t));
      },
      sair,
      atualizar: async () => {
        if (token) await carregarDados(token);
      },
      setPerfil,
      setPlano,
    }),
    [carregando, token, perfil, plano, sair, carregarDados],
  );

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export function useSessao(): Sessao {
  const s = useContext(Contexto);
  if (!s) throw new Error('useSessao fora do ProvedorSessao');
  return s;
}
