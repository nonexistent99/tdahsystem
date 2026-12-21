import { router, type Href } from 'expo-router';

// Limpa a pilha de telas e abre uma nova (depois de entrar ou sair, o "voltar" não deve levar ao login).
export function recomecar(destino: Href) {
  if (router.canDismiss()) router.dismissAll();
  router.replace(destino);
}
