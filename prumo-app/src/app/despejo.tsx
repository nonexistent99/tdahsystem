import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
  useAudioRecorderState,
} from 'expo-audio';
import { router } from 'expo-router';
import { useState } from 'react';
import { ActivityIndicator, Linking, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { Avatar } from '../components/Avatar';
import { Botao } from '../components/Botao';
import { Fala } from '../components/Fala';
import { Tela } from '../components/Tela';
import { api, ErroApi, type RespostaDespejo } from '../lib/api';
import { useSessao } from '../lib/sessao';
import { cor, fonte } from '../lib/tema';

type Estado = 'parado' | 'gravando' | 'pensando';

export default function Despejo() {
  const { token, setPerfil, setPlano } = useSessao();
  const gravador = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const status = useAudioRecorderState(gravador, 250);
  const [estado, setEstado] = useState<Estado>('parado');
  const [modoTexto, setModoTexto] = useState(false);
  const [texto, setTexto] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [crise, setCrise] = useState<string | null>(null);
  const [pronto, setPronto] = useState<{ acolhimento: string; fechamento: string } | null>(null);

  function resultado(r: RespostaDespejo) {
    if (r.situacao === 'crise') {
      setCrise(r.mensagem);
      return;
    }
    setPerfil(r.perfil);
    setPlano(r.plano);
    setPronto({ acolhimento: r.acolhimento, fechamento: r.fechamento });
  }

  async function comecarGravacao() {
    setErro(null);
    const permissao = await requestRecordingPermissionsAsync();
    if (!permissao.granted) {
      setErro('Preciso do microfone para gravar. Você também pode escrever.');
      setModoTexto(true);
      return;
    }
    await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
    await gravador.prepareToRecordAsync();
    gravador.record();
    setEstado('gravando');
  }

  async function pararEEnviar() {
    if (!token) return;
    await gravador.stop();
    await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
    const uri = gravador.uri;
    if (!uri) {
      setEstado('parado');
      setErro('O áudio não ficou salvo. Tenta de novo.');
      return;
    }
    setEstado('pensando');
    try {
      resultado(await api.despejoAudio(token, uri));
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui ouvir. Tenta de novo ou escreve.');
    } finally {
      setEstado('parado');
    }
  }

  async function enviarTexto() {
    if (!token) return;
    setErro(null);
    setEstado('pensando');
    try {
      resultado(await api.despejoTexto(token, texto.trim()));
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu certo. Tenta de novo.');
    } finally {
      setEstado('parado');
    }
  }

  if (crise) {
    return (
      <Tela
        rodape={
          <View style={{ gap: 10 }}>
            <Botao titulo="Ligar para o CVV (188)" onPress={() => Linking.openURL('tel:188')} />
            <Botao titulo="Voltar" variante="secundario" onPress={() => router.dismissTo('/hoje')} />
          </View>
        }
      >
        <View style={{ alignItems: 'center', marginTop: 12 }}>
          <Avatar humor="acolhendo" tamanho={150} />
        </View>
        <Text style={s.titulo}>Eu tô aqui com você</Text>
        <Text style={s.crise}>{crise.replace(/\*/g, '')}</Text>
      </Tela>
    );
  }

  if (pronto) {
    return (
      <Tela rodape={<Botao titulo="Ver meu dia" onPress={() => router.dismissTo('/hoje')} />}>
        <View style={{ alignItems: 'center', marginTop: 12 }}>
          <Avatar humor="comemorando" tamanho={170} />
        </View>
        <Text style={[s.titulo, { textAlign: 'center' }]}>Pronto, organizei</Text>
        <View style={s.balao}>
          <Text style={s.balaoTexto}>{pronto.acolhimento}</Text>
          {pronto.fechamento ? <Text style={s.balaoTexto}>{pronto.fechamento}</Text> : null}
        </View>
      </Tela>
    );
  }

  const segundos = Math.floor((status.durationMillis ?? 0) / 1000);
  const tempo = `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, '0')}`;

  return (
    <Tela
      rodape={
        modoTexto ? (
          <Botao
            titulo="Organizar"
            onPress={enviarTexto}
            carregando={estado === 'pensando'}
            desativado={texto.trim().length < 3}
          />
        ) : undefined
      }
    >
      <View style={s.barra}>
        <Pressable onPress={() => router.back()} accessibilityRole="button" style={s.voltar} disabled={estado !== 'parado'}>
          <Text style={s.voltarTexto}>← Voltar</Text>
        </Pressable>
        <Pressable onPress={() => setModoTexto(!modoTexto)} accessibilityRole="button" disabled={estado !== 'parado'}>
          <Text style={s.trocar}>{modoTexto ? 'Prefiro falar' : 'Prefiro escrever'}</Text>
        </Pressable>
      </View>

      <Fala
        humor={estado === 'gravando' ? 'ouvindo' : estado === 'pensando' ? 'pensando' : 'feliz'}
        tamanho={104}
        titulo={estado === 'gravando' ? 'Tô ouvindo…' : estado === 'pensando' ? 'Deixa comigo' : 'Despeja tudo'}
        texto={
          estado === 'gravando'
            ? 'Pode falar à vontade. Trabalho, casa, contas, o que vier.'
            : estado === 'pensando'
              ? 'Tô separando o que é para hoje, para a semana e para depois.'
              : 'Trabalho, casa, contas, aquela mensagem que você não respondeu. Não precisa ordem. Eu separo.'
        }
      />

      {estado === 'pensando' ? (
        <View style={s.pensando}>
          <ActivityIndicator color={cor.rosa} size="large" />
        </View>
      ) : modoTexto ? (
        <TextInput
          value={texto}
          onChangeText={setTexto}
          multiline
          placeholder="Ex.: preciso pagar a luz, ligar pro cliente, a casa tá uma bagunça e quero voltar a treinar…"
          placeholderTextColor={cor.suave}
          style={s.caixaTexto}
          maxLength={4000}
          accessibilityLabel="O que está na sua cabeça"
        />
      ) : (
        <View style={s.microfone}>
          <Pressable
            onPress={estado === 'gravando' ? pararEEnviar : comecarGravacao}
            style={({ pressed }) => [s.botaoGravar, estado === 'gravando' && s.gravando, pressed && { opacity: 0.85 }]}
            accessibilityRole="button"
            accessibilityLabel={estado === 'gravando' ? 'Parar e enviar' : 'Começar a gravar'}
          >
            <View style={estado === 'gravando' ? s.quadrado : s.bolinha} />
          </Pressable>
          <Text style={s.tempo}>{estado === 'gravando' ? tempo : 'Toque para gravar'}</Text>
          {estado === 'gravando' ? <Text style={s.texto}>Toque de novo quando terminar.</Text> : null}
        </View>
      )}

      {erro ? <Text style={s.erro}>{erro}</Text> : null}
    </Tela>
  );
}

const s = StyleSheet.create({
  barra: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  voltar: { paddingVertical: 8 },
  voltarTexto: { color: cor.gelo, fontFamily: fonte.textoForte, fontSize: 16 },
  trocar: { color: cor.rosa, fontFamily: fonte.textoForte, fontSize: 16 },
  titulo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 32, marginTop: 8 },
  texto: { color: cor.suave, fontFamily: fonte.texto, fontSize: 16, lineHeight: 24 },
  balao: { backgroundColor: cor.gelo, borderRadius: 18, padding: 16, gap: 10 },
  balaoTexto: { color: '#24414d', fontFamily: fonte.texto, fontSize: 16, lineHeight: 24 },
  crise: { color: cor.gelo, fontFamily: fonte.texto, fontSize: 17, lineHeight: 26 },
  microfone: { alignItems: 'center', gap: 14, marginTop: 40 },
  botaoGravar: {
    width: 148,
    height: 148,
    borderRadius: 74,
    backgroundColor: cor.rosa,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 8,
    borderColor: cor.tintaClara,
  },
  gravando: { borderColor: '#ff8fb6' },
  bolinha: { width: 44, height: 44, borderRadius: 22, backgroundColor: cor.branco },
  quadrado: { width: 40, height: 40, borderRadius: 8, backgroundColor: cor.branco },
  tempo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 26 },
  pensando: { alignItems: 'center', gap: 14, marginTop: 40 },
  caixaTexto: {
    backgroundColor: cor.tintaClara,
    borderColor: cor.linha,
    borderWidth: 1.5,
    borderRadius: 16,
    color: cor.branco,
    fontFamily: fonte.texto,
    fontSize: 17,
    lineHeight: 25,
    padding: 16,
    minHeight: 220,
    textAlignVertical: 'top',
  },
  erro: { color: '#ff8fb6', fontFamily: fonte.textoForte, fontSize: 15 },
});
