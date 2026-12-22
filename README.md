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

Precisa de Docker na VPS e de pelo menos **2 GB de RAM** (a transcrição de áudio roda no próprio servidor).

1. **DNS:** crie um registro A `prumo` apontando para o IP da VPS (fica `prumo.vanguardsiste.tech`).
2. **Código na VPS:** `git clone` deste repositório (ou envie a pasta).
3. **Configuração:** `cp prumo-bot/.env.example prumo-bot/.env` e preencha:
   - IA: `IA_URL`, `IA_CHAVE` e `IA_MODELO` do serviço de gpt-oss (exemplos no próprio arquivo)
   - `WHATSAPP_PROVEDOR=waha`, `WAHA_URL`, `WAHA_USUARIO`, `WAHA_SENHA`, `WAHA_SESSAO=prumo`
   - `WAHA_WEBHOOK_SEGREDO`: um texto longo e aleatório (`openssl rand -hex 32` gera um).
4. **Caddy:** adicione o bloco de `deploy/Caddyfile.exemplo` no Caddyfile que já publica o WAHA e recarregue o Caddy.
5. **Subir:** `bash deploy/instalar.sh prumo.vanguardsiste.tech`. O script monta tudo, espera o servidor responder e cria a sessão `prumo` no WAHA com o webhook (as outras sessões não são tocadas).
6. **QR code:** no painel do WAHA, abra a sessão `prumo` e leia o QR com o celular do número do Prumo.

Pronto: `https://prumo.vanguardsiste.tech` abre o app no navegador, e o número do Prumo responde no WhatsApp.

Para atualizar depois: `git pull && docker compose up -d --build`. O banco fica no volume `prumo-dados` e não se perde.

Se o Caddy da VPS roda dentro do Docker (e não direto na máquina), troque `127.0.0.1:8000` no Caddyfile pelo nome do serviço e coloque os dois na mesma rede do Docker.
