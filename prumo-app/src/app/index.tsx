import { Redirect } from 'expo-router';
import { ActivityIndicator, View } from 'react-native';
import { useSessao } from '../lib/sessao';
import { cor } from '../lib/tema';

// Porta de entrada: manda cada pessoa para a tela certa.
export default function Inicio() {
  const { carregando, token, perfil } = useSessao();
  if (carregando || (token && !perfil)) {
    return (
      <View style={{ flex: 1, backgroundColor: cor.tinta, justifyContent: 'center' }}>
        <ActivityIndicator color={cor.rosa} size="large" />
      </View>
    );
  }
  if (!token) return <Redirect href="/entrar" />;
  if (!perfil?.cadastro_completo) return <Redirect href="/cadastro" />;
  return <Redirect href="/hoje" />;
}
