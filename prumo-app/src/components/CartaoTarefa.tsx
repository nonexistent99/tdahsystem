import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { Tarefa } from '../lib/api';
import { areaNome, cor, fonte } from '../lib/tema';

type Props = {
  tarefa: Tarefa;
  numero: number;
  ocupado?: boolean;
  onFiz: () => void;
  onComecei: () => void;
  onAdiar: () => void;
};

export function CartaoTarefa({ tarefa: t, numero, ocupado, onFiz, onComecei, onAdiar }: Props) {
  const feita = t.status === 'feita';
  return (
    <View style={[s.cartao, feita && s.feita]}>
      <View style={s.topo}>
        <Text style={s.hora}>{t.horario ?? `Prioridade ${numero}`}</Text>
        <Text style={s.area}>
          {areaNome[t.area] ?? t.area} · {t.minutos} min · +{t.pontos}
        </Text>
      </View>
      <Text style={[s.titulo, feita && s.riscado]}>{t.titulo}</Text>
      {!feita && t.primeiro_passo ? <Text style={s.passo}>Primeiro passo: {t.primeiro_passo}</Text> : null}
      {feita ? (
        <Text style={s.ok}>Feita</Text>
      ) : (
        <View style={s.acoes}>
          <Acao titulo="Fiz" destaque onPress={onFiz} desativado={ocupado} />
          {t.status === 'pendente' ? <Acao titulo="Começando" onPress={onComecei} desativado={ocupado} /> : null}
          <Acao titulo="Adiar 1h" onPress={onAdiar} desativado={ocupado} />
        </View>
      )}
    </View>
  );
}

function Acao({ titulo, onPress, destaque, desativado }: { titulo: string; onPress: () => void; destaque?: boolean; desativado?: boolean }) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={desativado}
      style={({ pressed }) => [s.acao, destaque && s.acaoDestaque, (pressed || desativado) && { opacity: 0.6 }]}
    >
      <Text style={[s.acaoTexto, destaque && s.acaoTextoDestaque]}>{titulo}</Text>
    </Pressable>
  );
}

const s = StyleSheet.create({
  cartao: { backgroundColor: cor.gelo, borderRadius: 18, padding: 18, gap: 8 },
  feita: { backgroundColor: cor.tintaClara },
  topo: { flexDirection: 'row', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' },
  hora: { color: cor.rosaEscuro, fontFamily: fonte.titulo, fontSize: 16 },
  area: { color: '#4a6470', fontFamily: fonte.texto, fontSize: 13 },
  titulo: { color: cor.tinta, fontFamily: fonte.tituloMedio, fontSize: 20, lineHeight: 25 },
  riscado: { color: cor.suave, textDecorationLine: 'line-through' },
  passo: { color: '#294552', fontFamily: fonte.texto, fontSize: 15, lineHeight: 21 },
  ok: { color: cor.verdeFeito, fontFamily: fonte.textoForte, fontSize: 15 },
  acoes: { flexDirection: 'row', gap: 8, marginTop: 6, flexWrap: 'wrap' },
  acao: {
    minHeight: 44,
    paddingHorizontal: 16,
    borderRadius: 12,
    borderWidth: 1.5,
    borderColor: cor.tinta,
    justifyContent: 'center',
  },
  acaoDestaque: { backgroundColor: cor.rosa, borderColor: cor.rosa },
  acaoTexto: { color: cor.tinta, fontFamily: fonte.textoForte, fontSize: 15 },
  acaoTextoDestaque: { color: cor.branco },
});
