import { StyleSheet, Text, View } from 'react-native';
import { cor, fonte } from '../lib/tema';
import { Avatar, type Humor } from './Avatar';

// O Prumo falando: avatar com um balão de conversa ao lado.
export function Fala({ humor, texto, tamanho = 96, titulo }: { humor: Humor; texto: string; tamanho?: number; titulo?: string }) {
  return (
    <View style={s.linha}>
      <Avatar humor={humor} tamanho={tamanho} />
      <View style={s.balao} accessibilityLiveRegion="polite">
        <View style={s.bico} />
        {titulo ? <Text style={s.titulo}>{titulo}</Text> : null}
        <Text style={s.texto}>{texto}</Text>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  linha: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  balao: { flex: 1, backgroundColor: cor.gelo, borderRadius: 18, borderBottomLeftRadius: 6, padding: 14, gap: 4 },
  bico: {
    position: 'absolute',
    left: -7,
    bottom: 10,
    width: 16,
    height: 16,
    backgroundColor: cor.gelo,
    transform: [{ rotate: '45deg' }],
    borderRadius: 3,
  },
  titulo: { color: cor.tinta, fontFamily: fonte.titulo, fontSize: 19 },
  texto: { color: '#24414d', fontFamily: fonte.texto, fontSize: 15, lineHeight: 21 },
});
