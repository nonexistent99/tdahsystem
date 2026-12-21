import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

// No celular o login fica no cofre do aparelho (SecureStore). Na versão web, no navegador.
export async function ler(chave: string): Promise<string | null> {
  if (Platform.OS === 'web') {
    try {
      return globalThis.localStorage?.getItem(chave) ?? null;
    } catch {
      return null;
    }
  }
  return SecureStore.getItemAsync(chave);
}

export async function gravar(chave: string, valor: string | null): Promise<void> {
  if (Platform.OS === 'web') {
    try {
      if (valor === null) globalThis.localStorage?.removeItem(chave);
      else globalThis.localStorage?.setItem(chave, valor);
    } catch {
      // sem armazenamento: a pessoa só precisa entrar de novo
    }
    return;
  }
  if (valor === null) await SecureStore.deleteItemAsync(chave);
  else await SecureStore.setItemAsync(chave, valor);
}
