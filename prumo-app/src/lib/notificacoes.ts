import { Platform } from 'react-native';
import * as Device from 'expo-device';
import * as Notifications from 'expo-notifications';
import { AndroidImportance } from 'expo-notifications';
import Constants from 'expo-constants';
import { api } from './api';

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

/**
 * Pede permissão e manda o token de notificação para o servidor.
 * Só funciona num celular de verdade e depois de `eas init` (que cria o projectId).
 * Devolve true se ficou tudo certo.
 */
export async function registrarNotificacoes(token: string): Promise<boolean> {
  if (Platform.OS === 'web' || !Device.isDevice) return false;
  try {
    if (Platform.OS === 'android') {
      await Notifications.setNotificationChannelAsync('lembretes', {
        name: 'Lembretes das tarefas',
        importance: AndroidImportance.HIGH,
      });
    }
    const atual = await Notifications.getPermissionsAsync();
    const permissao = atual.granted ? atual : await Notifications.requestPermissionsAsync();
    if (!permissao.granted) return false;
    const projectId = Constants.expoConfig?.extra?.eas?.projectId ?? Constants.easConfig?.projectId;
    if (!projectId) return false;
    const { data } = await Notifications.getExpoPushTokenAsync({ projectId });
    await api.salvarPush(token, data);
    return true;
  } catch {
    return false;
  }
}
