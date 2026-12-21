import { ActivityIndicator, Pressable, StyleSheet, Text, type ViewStyle } from 'react-native';
import { cor, fonte } from '../lib/tema';

type Props = {
  titulo: string;
  onPress: () => void;
  variante?: 'principal' | 'secundario' | 'fantasma';
  carregando?: boolean;
  desativado?: boolean;
  estilo?: ViewStyle;
  rotulo?: string;
};

export function Botao({ titulo, onPress, variante = 'principal', carregando, desativado, estilo, rotulo }: Props) {
  const bloqueado = desativado || carregando;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={rotulo ?? titulo}
      accessibilityState={{ disabled: !!bloqueado, busy: !!carregando }}
      onPress={onPress}
      disabled={bloqueado}
      style={({ pressed }) => [s.base, s[variante], pressed && s.apertado, bloqueado && s.desativado, estilo]}
    >
      {carregando ? (
        <ActivityIndicator color={variante === 'principal' ? cor.branco : cor.rosa} />
      ) : (
        <Text style={[s.texto, variante !== 'principal' && s.textoSecundario]}>{titulo}</Text>
      )}
    </Pressable>
  );
}

const s = StyleSheet.create({
  base: { minHeight: 52, borderRadius: 14, paddingHorizontal: 20, alignItems: 'center', justifyContent: 'center' },
  principal: { backgroundColor: cor.rosa },
  secundario: { backgroundColor: 'transparent', borderWidth: 1.5, borderColor: cor.rosa },
  fantasma: { backgroundColor: 'transparent' },
  apertado: { opacity: 0.8, transform: [{ scale: 0.98 }] },
  desativado: { opacity: 0.45 },
  texto: { color: cor.branco, fontFamily: fonte.textoForte, fontSize: 17 },
  textoSecundario: { color: cor.rosa },
});
