import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { Botao } from '../components/Botao';
import { Tela } from '../components/Tela';
import { api, ErroApi, type Perfil } from '../lib/api';
import { registrarNotificacoes } from '../lib/notificacoes';
import { recomecar } from '../lib/navegacao';
import { useSessao } from '../lib/sessao';
import { cor, fonte } from '../lib/tema';

const CANAIS: { valor: Perfil['canal']; titulo: string; texto: string }[] = [
  { valor: 'whatsapp', titulo: 'WhatsApp', texto: 'Lembretes e bom dia chegam no WhatsApp.' },
  { valor: 'app', titulo: 'Só no app', texto: 'Notificação no celular. O WhatsApp fica quieto.' },
  { valor: 'ambos', titulo: 'Os dois', texto: 'Notificação no app e mensagem no WhatsApp.' },
];

function confirmar(titulo: string, texto: string): Promise<boolean> {
  if (Platform.OS === 'web') return Promise.resolve(window.confirm(`${titulo}\n\n${texto}`));
  return new Promise((ok) =>
    Alert.alert(titulo, texto, [
      { text: 'Cancelar', style: 'cancel', onPress: () => ok(false) },
      { text: 'Apagar', style: 'destructive', onPress: () => ok(true) },
    ]),
  );
}

export default function Ajustes() {
  const { token, perfil, setPerfil, sair } = useSessao();
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  if (!token || !perfil) return null;

  async function trocarCanal(canal: Perfil['canal']) {
    if (!token) return;
    setErro(null);
    setAviso(null);
    try {
      setPerfil(await api.atualizarEu(token, { canal }));
      if (canal !== 'whatsapp') {
        const ok = await registrarNotificacoes(token);
        if (!ok) setAviso('Notificação só funciona no app instalado no celular, com permissão ligada.');
      }
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para salvar.');
    }
  }

  async function apagar() {
    if (!token) return;
    const sim = await confirmar('Apagar minha conta', 'Some tudo: tarefas, pontos e histórico. Não dá para desfazer.');
    if (!sim) return;
    try {
      await api.apagarConta(token);
      await sair();
      recomecar('/entrar');
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não deu para apagar.');
    }
  }

  return (
    <Tela>
      <Pressable onPress={() => router.back()} accessibilityRole="button" style={{ paddingVertical: 8 }}>
        <Text style={s.voltar}>← Voltar</Text>
      </Pressable>
      <Text style={s.titulo}>Ajustes</Text>

      <Text style={s.subtitulo}>Onde você quer os lembretes?</Text>
      <View style={{ gap: 10 }}>
        {CANAIS.map((c) => (
          <Pressable
            key={c.valor}
            onPress={() => trocarCanal(c.valor)}
            style={[s.opcao, perfil.canal === c.valor && s.opcaoMarcada]}
            accessibilityRole="radio"
            accessibilityState={{ selected: perfil.canal === c.valor }}
          >
            <Text style={s.opcaoTitulo}>{c.titulo}</Text>
            <Text style={s.opcaoTexto}>{c.texto}</Text>
          </Pressable>
        ))}
      </View>
      {aviso ? <Text style={s.aviso}>{aviso}</Text> : null}
      {erro ? <Text style={s.erro}>{erro}</Text> : null}

      <Text style={s.subtitulo}>Conta</Text>
      <Botao
        titulo="Sair deste aparelho"
        variante="secundario"
        onPress={async () => {
          await sair();
          recomecar('/entrar');
        }}
      />
      <Botao titulo="Apagar minha conta e meus dados" variante="fantasma" onPress={apagar} />
      <Text style={s.dica}>
        Precisa de ajuda agora? CVV 188 (ligação grátis, 24h). Emergência: SAMU 192.
      </Text>
    </Tela>
  );
}

const s = StyleSheet.create({
  voltar: { color: cor.gelo, fontFamily: fonte.textoForte, fontSize: 16 },
  titulo: { color: cor.branco, fontFamily: fonte.titulo, fontSize: 32 },
  subtitulo: { color: cor.gelo, fontFamily: fonte.tituloMedio, fontSize: 20, marginTop: 12 },
  opcao: { borderWidth: 1.5, borderColor: cor.linha, borderRadius: 14, padding: 16, gap: 4 },
  opcaoMarcada: { borderColor: cor.rosa, backgroundColor: cor.tintaClara },
  opcaoTitulo: { color: cor.branco, fontFamily: fonte.textoForte, fontSize: 17 },
  opcaoTexto: { color: cor.suave, fontFamily: fonte.texto, fontSize: 14 },
  aviso: { color: cor.gelo, fontFamily: fonte.texto, fontSize: 14 },
  erro: { color: '#ff8fb6', fontFamily: fonte.textoForte, fontSize: 15 },
  dica: { color: cor.suave, fontFamily: fonte.texto, fontSize: 14, lineHeight: 20, marginTop: 12 },
});
