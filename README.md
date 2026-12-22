# Prumo

Assistente de foco e alta performance: a pessoa despeja a cabeça (áudio ou texto) e recebe até 3 prioridades para o dia, com lembretes, pontos, níveis e sequência. Funciona no WhatsApp e num app próprio, com a mesma conta.

| Pasta | O que é |
|---|---|
| `prumo-bot/` | Servidor: bot do WhatsApp (WAHA ou Meta), IA, lembretes e a API do app |
| `prumo-app/` | App para iPhone, Android e navegador (Expo), com o avatar do Prumo |
| `prumo-mac/` | App de Mac (macOS 13 ou mais novo, incluindo o 15), para chip Apple e Intel |
| `deploy/` | Script de instalação na VPS e exemplo de configuração do Caddy |

Um só serviço entrega tudo no mesmo endereço: o webhook do WAHA, a API do app e a versão web do app.

## Subir na VPS (Hostinger)

Abra o terminal da VPS (no hPanel: **VPS > Gerenciar > Terminal do navegador**, funciona até pelo celular), entre como `root` e cole:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/nonexistent99/tdahsystem/main/deploy/instalar-tudo.sh)
```

O instalador:

1. Instala o que faltar (Docker, git).
2. Baixa o Prumo em `/opt/tdahsystem`.
3. Pergunta o endereço. Apertando Enter, usa um grátis do tipo `prumo.IP-DA-VPS.sslip.io`, que não precisa de DNS. Para usar um domínio seu, crie antes um registro A apontando para o IP da VPS.
4. Pergunta o token do Groq e a senha do WAHA, sem mostrar na tela, e testa os dois na hora.
5. Monta e sobe o Prumo (na primeira vez leva uns 10 minutos).
6. Publica com HTTPS: usa o Caddy que já existir na VPS (direto ou no Docker) ou sobe um só para o Prumo.
7. Cria a sessão `prumo` no WAHA e mostra o QR code no terminal para conectar o número.

Para atualizar depois, rode o mesmo comando. O banco fica no volume `prumo-dados` e não se perde.

Se as portas 80 e 443 estiverem fechadas no firewall da Hostinger (hPanel > VPS > Firewall), abra as duas.
