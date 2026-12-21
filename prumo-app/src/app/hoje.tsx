import { Redirect, router } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Avatar, type Humor } from '../components/Avatar';
import { BarraNivel } from '../components/BarraNivel';
import { CartaoTarefa } from '../components/CartaoTarefa';
import { Fala } from '../components/Fala';
import { api, ErroApi, type Tarefa } from '../lib/api';
import { registrarNotificacoes } from '../lib/notificacoes';
import { useSessao } from '../lib/sessao';
import { cor, fonte } from '../lib/tema';

export default function Hoje() {
  const { token, perfil, plano, setPerfil, setPlano, atualizar } = useSessao();
  const [ocupada, setOcupada] = useState<number | null>(null);
  const [recado, setRecado] = useState<{ texto: string; humor: Humor } | null>(null);
  const [atualizando, setAtualizando] = useState(false);

  useEffect(() => {
    if (token && perfil && perfil.canal !== 'whatsapp') registrarNotificacoes(token);
  }, [token, perfil?.canal]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!recado) return;
    const t = setTimeout(() => setRecado(null), 4000);
    return () => clearTimeout(t);
  }, [recado]);

  if (!token) return <Redirect href="/entrar" />;
  if (!perfil || !plano) return null;

  async function acao(t: Tarefa, tipo: 'fiz' | 'comecei' | 'adiar') {
    if (!token) return;
    setOcupada(t.id);
    try {
      if (tipo === 'fiz') {
        const r = await api.fiz(token, t.id);
        setPerfil(r.perfil);
        setPlano(r.plano);
        if (!r.ja_feita) {
          setRecado({
            humor: 'comemorando',
            texto: r.subiu_nivel
              ? `Nível subindo! Agora você está no nível ${r.perfil.nivel}.`
              : r.estrela
                ? `+${r.ganhou} pontos e uma estrela: fez as 3 de hoje.`
                : `+${r.ganhou} pontos. Feito é melhor que perfeito.`,
          });
        }
      } else if (tipo === 'comecei') {
        const r = await api.comecei(token, t.id);
        setPerfil(r.perfil);
        setPlano(r.plano);
        setRecado({ humor: 'feliz', texto: `+${r.ganhou} por começar. O mais difícil já foi.` });
      } else {
        const r = await api.adiar(token, t.id);
        setPlano(r.plano);
        setRecado({
          humor: 'feliz',
          texto: r.foi_para_semana ? 'Ficou tarde: mandei para a semana.' : `Sem culpa. Te lembro às ${r.nova_hora}.`,
        });
      }
    } catch (e) {
      setRecado({ humor: 'pensando', texto: e instanceof ErroApi ? e.message : 'Não deu certo. Tenta de novo.' });
    } finally {
      setOcupada(null);
    }
  }

  async function puxar() {
    setAtualizando(true);
    await atualizar();
    setAtualizando(false);
  }

  const feitas = plano.hoje.filter((t) => t.status === 'feita').length;
  const conversa = mensagemDoDia(perfil.nome ?? '', plano.hoje.length, feitas, new Date().getHours());

  return (
    <SafeAreaView style={s.fundo} edges={['top', 'left', 'right']}>
      <ScrollView
        contentContainerStyle={s.miolo}
        refreshControl={<RefreshControl refreshing={atualizando} onRefresh={puxar} tintColor={cor.rosa} />}
      >
        <View style={s.topo}>
          <Text style={[s.dia, { flex: 1 }]}>{plano.dia_semana}</Text>
          <Pressable onPress={() => router.push('/ajustes')} accessibilityRole="button" accessibilityLabel="Ajustes" style={s.icone}>
            <Text style={s.iconeTexto}>⚙</Text>
          </Pressable>
        </View>

        <Fala humor={conversa.humor} titulo={conversa.titulo} texto={conversa.texto} tamanho={104} />

        <BarraNivel perfil={perfil} />

        <View style={s.secao}>
          <Text style={s.secaoTitulo}>Hoje</Text>
          {plano.hoje.length ? <Text style={s.contagem}>{feitas} de {plano.hoje.length} feitas</Text> : null}
        </View>

        {plano.hoje.length === 0 ? (
          <View style={s.vazio}>
            <Text style={s.vazioTitulo}>Nada planejado ainda</Text>
            <Text style={s.vazioTexto}>Toque no botão aqui embaixo e fala do jeito que vier.</Text>
          </View>
        ) : (
          plano.hoje.map((t, i) => (
            <CartaoTarefa
              key={t.id}
              tarefa={t}
              numero={i + 1}
              ocupado={ocupada === t.id}
              onFiz={() => acao(t, 'fiz')}
              onComecei={() => acao(t, 'comecei')}
              onAdiar={() => acao(t, 'adiar')}
            />
          ))
        )}

        {plano.semana.length + plano.depois.length > 0 ? (
          <Pressable onPress={() => router.push('/semana')} style={s.link} accessibilityRole="button">
            <Text style={s.linkTexto}>
              Ver a semana ({plano.semana.length}) e depois ({plano.depois.length}) →
            </Text>
          </Pressable>
        ) : null}
      </ScrollView>

      {recado ? (
        <View style={s.recado} accessibilityLiveRegion="polite">
          <Avatar humor={recado.humor} tamanho={56} fundo />
          <Text style={s.recadoTexto}>{recado.texto}</Text>
        </View>
      ) : null}

      <SafeAreaView edges={['bottom']} style={s.rodape}>
        <Pressable
          onPress={() => router.push('/despejo')}
          style={({ pressed }) => [s.gravar, pressed && { opacity: 0.85 }]}
          accessibilityRole="button"
          accessibilityLabel="Despejar a cabeça"
        >
          <Text style={s.gravarTexto}>● Despejar a cabeça</Text>
        </Pressable>
      </SafeAreaView>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  fundo: { flex: 1, backgroundColor: cor.tinta },
  miolo: { width: '100%', maxWidth: 560, alignSelf: 'center', padding: 20, gap: 14, paddingBottom: 120 },
  topo: { flexDirection: 'row', alignItems: 'center' },
  dia: { color: cor.rosa, fontFamily: fonte.textoForte, fontSize: 14, textTransform: 'uppercase', letterSpacing: 1 },
  icone: { width: 48, height: 48, borderRadius: 24, backgroundColor: cor.tintaClara, alignItems: 'center', justifyContent: 'center' },
  iconeTexto: { color: cor.gelo, fontSize: 22 },
  secao: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginTop: 10 },
  secaoTitulo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 24 },
  contagem: { color: cor.suave, fontFamily: fonte.textoForte, fontSize: 15 },
  vazio: { backgroundColor: cor.tintaClara, borderRadius: 18, padding: 20, gap: 8 },
  vazioTitulo: { color: cor.branco, fontFamily: fonte.tituloMedio, fontSize: 20 },
  vazioTexto: { color: cor.suave, fontFamily: fonte.texto, fontSize: 15, lineHeight: 22 },
  link: { paddingVertical: 12 },
  linkTexto: { color: cor.rosa, fontFamily: fonte.textoForte, fontSize: 16 },
  recado: {
    position: 'absolute',
    left: 20,
    right: 20,
    bottom: 104,
    maxWidth: 520,
    alignSelf: 'center',
    backgroundColor: cor.verdeFeito,
    borderRadius: 14,
    padding: 10,
    paddingRight: 16,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    shadowColor: '#000',
    shadowOpacity: 0.35,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 6,
  },
  recadoTexto: { flex: 1, color: cor.tinta, fontFamily: fonte.textoForte, fontSize: 15, lineHeight: 20 },
  rodape: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    paddingHorizontal: 20,
    paddingTop: 10,
    backgroundColor: cor.tinta,
    borderTopColor: cor.linha,
    borderTopWidth: 1,
  },
  gravar: {
    width: '100%',
    maxWidth: 520,
    alignSelf: 'center',
    backgroundColor: cor.rosa,
    borderRadius: 18,
    minHeight: 60,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  gravarTexto: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 19 },
});

function mensagemDoDia(nome: string, total: number, feitas: number, hora: number): { humor: Humor; titulo: string; texto: string } {
  const saudacao = hora < 12 ? 'Bom dia' : hora < 18 ? 'Boa tarde' : 'Boa noite';
  const titulo = `${saudacao}, ${nome}!`;
  if (total === 0) return { humor: 'oi', titulo, texto: 'Me conta tudo que está na sua cabeça. Eu separo e te devolvo 3 coisas para hoje.' };
  if (feitas >= total) return { humor: 'comemorando', titulo: 'Dia ganho!', texto: `Você fez as ${total} de hoje. Agora descansa sem culpa.` };
  if (feitas === 0) return { humor: 'feliz', titulo, texto: 'Começa pela primeira. Não precisa fazer tudo: só o primeiro passo.' };
  const faltam = total - feitas;
  return { humor: 'feliz', titulo: 'Tá no ritmo!', texto: `Já foi ${feitas}. Falta${faltam > 1 ? 'm' : ''} ${faltam}. Uma de cada vez.` };
}
