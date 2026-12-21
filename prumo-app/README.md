# Prumo: app (iPhone, Android e web)

O mesmo Prumo do WhatsApp, num app. Usa a mesma conta, os mesmos pontos e as mesmas tarefas do bot: o que a pessoa faz num lado aparece no outro.

## O Prumo (avatar)

O personagem é desenhado em vetor (`src/components/Avatar.tsx`), então fica nítido em qualquer tela e não pesa no app. Ele pisca, respira e muda de expressão conforme o momento:

| Expressão | Quando aparece |
|---|---|
| `oi` (acenando) | primeira tela, cadastro, dia sem plano |
| `feliz` | tela de hoje, código, despejo parado |
| `ouvindo` | enquanto grava o áudio |
| `pensando` | enquanto a IA monta o plano |
| `comemorando` | plano pronto, tarefa feita, dia completo |
| `acolhendo` (mão no coração) | quando aparece sinal de crise |

Para mudar cores de pele, cabelo ou roupa, troque as constantes no topo do arquivo.

## Telas

- **Entrar:** número do WhatsApp e aceite dos termos (LGPD). O código de 6 números chega no WhatsApp.
- **Cadastro:** nome e fé opcional (evangélica, católica ou nenhuma).
- **Hoje:** nível com barra, sequência, estrelas e as até 3 prioridades com **Fiz / Começando / Adiar 1h**.
- **Despejar a cabeça:** grava áudio (ou escreve) e recebe o plano. Se houver sinal de crise, mostra o CVV 188 com botão para ligar.
- **Semana:** o que ficou para a semana e para depois.
- **Ajustes:** onde chegam os lembretes (WhatsApp, só no app, ou os dois), sair e apagar a conta.

## Rodar no computador

Precisa do servidor do bot rodando (pasta `prumo-bot`). No navegador, a versão publicada já vem junto com o servidor, no mesmo endereço.

```bash
npm install
echo "EXPO_PUBLIC_API_URL=https://SEU-DOMINIO-DO-BOT" > .env
npx expo start          # abre no celular com o app Expo Go, ou aperte "w" para abrir no navegador
```

Checagens antes de publicar: `npx tsc --noEmit` e `npx expo lint`.

## Publicar na App Store e no Google Play

1. Crie uma conta grátis em expo.dev e rode `npx eas-cli login` e depois `npx eas-cli init`. Isso cria o `projectId` que as notificações precisam.
2. Contas das lojas: **Apple Developer** (US$ 99 por ano) e **Google Play Console** (US$ 25, uma vez só).
3. Gere os instaladores na nuvem: `npx eas-cli build --platform all`.
4. Envie para as lojas: `npx eas-cli submit --platform ios` e `--platform android`.
5. As lojas pedem: **política de privacidade publicada** (link), ícone de 1024×1024, prints de tela e a descrição. A Apple também exige que dê para **apagar a conta dentro do app**, e isso já existe em Ajustes.

O identificador do app é `com.prumo.app` (em `app.json`). Troque antes da primeira publicação se quiser outro: depois não dá para mudar.

## Onde mexer

| Quero mudar | Arquivo |
|---|---|
| Cores e fontes | `src/lib/tema.ts` |
| Endereço do servidor | `EXPO_PUBLIC_API_URL` no `.env` |
| Telas | `src/app/*.tsx` |
| Avatar, balão de fala, cartão da tarefa, barra de nível | `src/components/` |
| Frases do Prumo na tela de hoje | `mensagemDoDia` em `src/app/hoje.tsx` |
| Textos de pontos e avisos | `src/app/hoje.tsx` |
