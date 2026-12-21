import { Inter_400Regular, Inter_600SemiBold } from '@expo-google-fonts/inter';
import { SpaceGrotesk_500Medium, SpaceGrotesk_700Bold } from '@expo-google-fonts/space-grotesk';
import { useFonts } from 'expo-font';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { ActivityIndicator, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { ProvedorSessao } from '../lib/sessao';
import { cor } from '../lib/tema';

export default function Raiz() {
  const [prontas] = useFonts({ SpaceGrotesk_700Bold, SpaceGrotesk_500Medium, Inter_400Regular, Inter_600SemiBold });
  if (!prontas) {
    return (
      <View style={{ flex: 1, backgroundColor: cor.tinta, justifyContent: 'center' }}>
        <ActivityIndicator color={cor.rosa} />
      </View>
    );
  }
  return (
    <SafeAreaProvider>
      <ProvedorSessao>
        <StatusBar style="light" />
        <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: cor.tinta }, animation: 'fade' }} />
      </ProvedorSessao>
    </SafeAreaProvider>
  );
}
