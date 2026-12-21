import type { ReactNode } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { cor } from '../lib/tema';

// Fundo, margens e rolagem iguais em todas as telas.
export function Tela({ children, rolar = true, rodape }: { children: ReactNode; rolar?: boolean; rodape?: ReactNode }) {
  const conteudo = <View style={s.miolo}>{children}</View>;
  return (
    <SafeAreaView style={s.fundo} edges={['top', 'left', 'right', 'bottom']}>
      <KeyboardAvoidingView style={s.fundo} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        {rolar ? (
          <ScrollView contentContainerStyle={s.rolagem} keyboardShouldPersistTaps="handled">
            {conteudo}
          </ScrollView>
        ) : (
          conteudo
        )}
        {rodape ? <View style={s.rodape}>{rodape}</View> : null}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  fundo: { flex: 1, backgroundColor: cor.tinta },
  rolagem: { flexGrow: 1 },
  miolo: { flex: 1, width: '100%', maxWidth: 560, alignSelf: 'center', paddingHorizontal: 20, paddingVertical: 16, gap: 16 },
  rodape: { width: '100%', maxWidth: 560, alignSelf: 'center', paddingHorizontal: 20, paddingBottom: 12, paddingTop: 8 },
});
