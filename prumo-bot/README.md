# Prumo: bot de WhatsApp de foco e alta performance

A pessoa manda um áudio no WhatsApp com tudo o que está na cabeça. O bot transcreve, monta o plano do dia com **no máximo 3 prioridades**, chama a pessoa na hora de cada uma (botões **Fiz / Começando / Adiar 1h**) e dá pontos, níveis, estrelas e sequência.

"Prumo" é um nome provisório. Para trocar, mude `BOT_NOME` no `.env`.

## O que já funciona

- **Cadastro:** consentimento (LGPD) → nome → fé opcional (evangélica, católica ou nenhuma).
- **Despejo por áudio ou texto:** o áudio é transcrito no próprio servidor (Whisper) e apagado na hora. O Claude monta o plano com hoje (até 3, com horário), semana e "guardado pra depois".
- **Lembretes no horário** com botões. "Adiar 1h" reagenda, e de noite manda a tarefa para a semana.
- **Gamificação:**
  - Pontos por tarefa (10, 20 ou 30), e começar já vale +5.
  - Níveis com barra de progresso.
  - Estrela do dia quando todas as prioridades são feitas (+20).
  - Sequência que **perdoa 1 dia por semana**.
- **Bom dia** às 07:30 e **check-in** às 21:00 ("quais você fez? responde 1 3").
- **Comandos:** `menu`, `hoje`, `semana`, `pontos`, `parar`, `voltar`, `apagar meus dados`.
- **Protocolo de crise:** se a mensagem tiver sinal de risco à vida, o bot para o modo coach e indica CVV 188, SAMU 192 e 190. Isso é feito por palavras-chave e também pela IA.
- **Segurança:** confere a assinatura ou o segredo de todo webhook e ignora mensagens repetidas.
- **Funciona com WAHA** (o seu servidor) ou com a API oficial da Meta. Troca no `.env`.
- **App próprio** (pasta `prumo-app`) que usa a mesma conta, os mesmos pontos e as mesmas tarefas.

## Muita gente ao mesmo tempo

Cada pessoa tem uma fila própria: as mensagens dela são tratadas em ordem, uma de cada vez, e pessoas diferentes rodam em paralelo (16 ao mesmo tempo). O app e o WhatsApp usam a mesma trava por pessoa, então apertar "Fiz" nos dois lugares ao mesmo tempo não dá ponto em dobro.

O teste `tests/test_carga.py` simula 200 pessoas mandando 1.200 mensagens juntas e confere que ninguém recebe nada de outra pessoa e que os pontos batem. Ele passa em cerca de 4 segundos. Na vida real, o gargalo é a IA e a transcrição, não o servidor.

## App (iPhone e Android)

O app fica na pasta `prumo-app` e usa este mesmo servidor, em `/app/v1`. A pessoa entra com o número do WhatsApp e um código de 6 números que chega pelo WhatsApp. Quem já usa o bot vê os mesmos pontos e tarefas no app, e o que é feito num lado aparece no outro. Em Ajustes ela escolhe onde quer os lembretes: WhatsApp, só no app (notificação) ou os dois.

| Rota | Faz |
|---|---|
| `POST /app/v1/codigo` | manda o código pelo WhatsApp (1 por minuto, 5 por hora) |
| `POST /app/v1/entrar` | troca o código por um token (5 tentativas; código vale 10 min) |
| `GET/PUT/DELETE /app/v1/eu` | perfil, nome, fé, canal dos lembretes, apagar a conta |
| `GET /app/v1/plano` | hoje, semana e depois |
| `POST /app/v1/despejo` e `/despejo/audio` | despejo por texto ou áudio |
| `POST /app/v1/tarefas/{id}/fiz`, `/comecei`, `/adiar` | os mesmos botões do WhatsApp |
| `POST /app/v1/push` | guarda o token de notificação do celular |

## Testar no terminal (sem WhatsApp)

```bash
pip install -r requirements.txt     # também precisa do ffmpeg instalado
python -m prumo.simulador --sem-ia   # sem IA: o plano só corta frases, serve para testar o fluxo
export ANTHROPIC_API_KEY=...         # com a chave, o simulador usa o Claude de verdade
python -m prumo.simulador
```

Dentro do simulador:
- `/1`, `/2` e `/3` apertam os botões.
- `/audio arquivo.ogg` manda um áudio.
- `/hora 14:00` avança o relógio para disparar os lembretes.

Testes automáticos: `python -m pytest -q`.

## Colocar no ar

### 1. IA (gpt-oss)

O plano é montado pelo **gpt-oss**, por qualquer serviço que fale no formato da API da OpenAI. No `.env`:

- `IA_PROVEDOR=gptoss`
- `IA_URL`: o endereço da API do serviço (por exemplo `https://api.groq.com/openai/v1` ou `https://openrouter.ai/api/v1`)
- `IA_CHAVE`: o token do serviço
- `IA_MODELO`: o nome do modelo nesse serviço (`openai/gpt-oss-120b` no Groq e no OpenRouter; `gpt-oss:20b` no Ollama)

O bot pede a resposta em JSON, confere o formato e, se vier errado, pede de novo uma vez. Se o serviço não aceitar o formato com esquema, ele usa o JSON simples sozinho.

Para voltar ao Claude: `IA_PROVEDOR=claude` e `ANTHROPIC_API_KEY`.

### 2. WhatsApp pelo WAHA (o caminho escolhido)

O bot fala com o WhatsApp pelo seu servidor WAHA, sem app na Meta. Com o WAHA não há janela de 24h nem modelos pagos, mas também não há botões: o bot manda as opções numeradas ("responde 1, 2 ou 3") e entende o número que a pessoa digita.

1. Use **um número só para o Prumo**. O WAHA é uma conexão não oficial e o WhatsApp pode bloquear números que mandam muita mensagem; não arrisque o número principal da empresa.
2. No `.env`: `WHATSAPP_PROVEDOR=waha`, `WAHA_URL`, `WAHA_USUARIO` e `WAHA_SENHA` (ou `WAHA_API_KEY`), `WAHA_SESSAO=prumo` e um texto longo e aleatório em `WAHA_WEBHOOK_SEGREDO`.
3. Com o servidor do bot no ar, crie a sessão e o webhook de uma vez:

   ```bash
   python -m prumo.waha_sessao https://SEU-DOMINIO/waha/webhook
   ```

   Esse comando só cria ou atualiza a sessão `prumo`; as outras sessões do WAHA não são tocadas.
4. No painel do WAHA, abra a sessão `prumo` e leia o QR code com o celular do número novo.

O webhook só aceita chamadas com o cabeçalho `x-prumo-segredo` igual ao `WAHA_WEBHOOK_SEGREDO`.

### 3. (Opcional) API oficial da Meta

Se um dia quiser trocar para a API oficial (sem risco de bloqueio, com botões de verdade), use `WHATSAPP_PROVEDOR=meta` e preencha `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET` e `WHATSAPP_VERIFY_TOKEN`. O webhook fica em `https://SEU-DOMINIO/webhook`. A Meta só deixa mandar mensagem livre até 24h depois da última mensagem da pessoa; fora disso o bot usa dois modelos aprovados, `lembrete_tarefa` (Hora de: {{1}} / Primeiro passo: {{2}}, botões Fiz, Começando, Adiar 1h) e `bom_dia_despejo` (Bom dia, {{1}}! ...), ambos em Português (BR), categoria Utilidade.

### 4. Servidor

O passo a passo para subir na VPS está no `README.md` da pasta de cima (um só Docker com o bot, a API e a versão web do app). Rode **um processo só**: os lembretes e o SQLite não podem estar duplicados. Teste com `GET /saude`.

## Onde mexer

| Quero mudar | Arquivo |
|---|---|
| Os textos que o bot manda | `prumo/textos.py` |
| Como a IA monta o plano (regras, tom) | `SISTEMA` em `prumo/planejador.py` |
| Pontos, níveis, estrela, folga | `prumo/gamificacao.py` |
| Palavras de crise | `prumo/crise.py` |
| Horário do bom dia e do check-in | `HORA_BOM_DIA` e `HORA_CHECKIN` no `.env` |

## Ainda não feito (próximos passos)

- Cobrança da assinatura (Pix Automático) e o limite do plano grátis.
- Publicar o app nas lojas (veja o README do `prumo-app`).
- Desafios de hábitos (banho gelado, acordar cedo, rituais) valendo pontos extras.
- Revisão por um profissional de saúde das regras do planejador e das palavras de crise.
- Política de privacidade publicada, com link na mensagem de boas-vindas.
