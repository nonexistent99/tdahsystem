#!/usr/bin/env bash
# Instala o Prumo inteiro numa VPS (Ubuntu/Debian), do zero ou por cima de uma instalação antiga.
# Cole no terminal da VPS, como root:
#
#   bash <(curl -fsSL https://raw.githubusercontent.com/nonexistent99/tdahsystem/main/deploy/instalar-tudo.sh)
#
# Ele pergunta os tokens na tela (sem mostrar o que você digita), monta tudo, publica com HTTPS,
# liga no WAHA e mostra o QR code para conectar o número do Prumo.
set -euo pipefail
# Se algo falhar, diz onde parou (em vez de fechar calado).
trap 'printf "\n\033[1;31mO instalador parou na linha %s. Mande um print desta tela (sem token e senha).\033[0m\n" "$LINENO" >&2' ERR

REPO=https://github.com/nonexistent99/tdahsystem
PASTA=/opt/tdahsystem
TTY=/dev/tty

passo() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
aviso() { printf '\033[1;33m%s\033[0m\n' "$*"; }
erro() { printf '\033[1;31m%s\033[0m\n' "$*" >&2; exit 1; }
perguntar() { # texto, padrão
  local r
  read -r -p "$1${2:+ [$2]}: " r <"$TTY"
  printf '%s' "${r:-${2:-}}"
}
secreto() {
  local r
  read -r -s -p "$1: " r <"$TTY"
  echo >&2
  printf '%s' "$r"
}
sim() { # pergunta sim/não, padrão sim
  local r
  read -r -p "$1 [S/n]: " r <"$TTY"
  [[ ! "$r" =~ ^[nN] ]]
}
# Valor entre aspas simples no .env: o Docker lê literalmente (sem trocar $, # etc.)
linha_env() {
  [[ "$2" == *"'"* ]] && erro "O valor de $1 não pode ter aspas simples (')."
  printf "%s='%s'\n" "$1" "$2"
}
# curl com o segredo vindo da entrada padrão, para não aparecer na lista de processos
curl_com() { # opção (header ou user), valor, url
  local esc=${2//\\/\\\\}
  esc=${esc//\"/\\\"}
  curl -s -o /dev/null -w '%{http_code}' --max-time 20 -K - "$3" <<<"$1 = \"$esc\"" || true
}

[ "$(id -u)" = 0 ] || erro "Rode como root (ou com sudo)."
[ -r "$TTY" ] || erro "Rode num terminal (o instalador faz perguntas)."

# ---------------------------------------------------------------- 1. programas
passo "1/7 Conferindo programas"
export DEBIAN_FRONTEND=noninteractive
precisa=()
for p in git curl qrencode; do command -v "$p" >/dev/null || precisa+=("$p"); done
if [ ${#precisa[@]} -gt 0 ]; then
  apt-get update -qq && apt-get install -y -qq "${precisa[@]}" >/dev/null
fi
if ! command -v docker >/dev/null; then
  echo "Instalando o Docker..."
  curl -fsSL https://get.docker.com | sh >/dev/null
fi
docker compose version >/dev/null 2>&1 || erro "Falta o 'docker compose'. Atualize o Docker."
memoria=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
echo "Memória: ${memoria} MB"
[ "$memoria" -lt 1800 ] && aviso "Pouca memória. Vou usar o modelo de áudio menor (base)."

# ---------------------------------------------------------------- 2. código
passo "2/7 Baixando o Prumo"
if [ -d "$PASTA/.git" ]; then
  git -C "$PASTA" pull -q --ff-only
else
  git clone -q "$REPO" "$PASTA"
fi
cd "$PASTA"
echo "Versão: $(git log -1 --format='%h %s')"
# O link do GitHub às vezes entrega uma cópia antiga deste script por alguns minutos.
# Depois de baixar o projeto, roda sempre a cópia nova que veio com ele.
if [ -z "${PRUMO_REEXEC:-}" ] && ! cmp -s "$0" deploy/instalar-tudo.sh 2>/dev/null; then
  echo "Usando a versão mais nova do instalador."
  PRUMO_REEXEC=1 exec bash deploy/instalar-tudo.sh "$@"
fi

# ---------------------------------------------------------------- 3. endereço
passo "3/7 Endereço do Prumo"
IP=$(curl -fsS --max-time 10 https://api.ipify.org || curl -fsS --max-time 10 https://ifconfig.me || true)
[ -n "$IP" ] || erro "Não consegui descobrir o IP da VPS."
GRATIS="prumo.${IP//./-}.sslip.io"
echo "IP da VPS: $IP"
echo "Sem domínio próprio? Aperte Enter e use o endereço grátis $GRATIS"
DOMINIO=$(perguntar "Endereço" "$GRATIS")
DOMINIO=${DOMINIO#https://}
DOMINIO=${DOMINIO%%/*}
if [[ "$DOMINIO" != *.sslip.io ]]; then
  aponta=$(getent ahostsv4 "$DOMINIO" | awk 'NR==1 {print $1}' || true)
  if [ "$aponta" != "$IP" ]; then
    aviso "O DNS de $DOMINIO aponta para '${aponta:-nada}', não para $IP."
    aviso "Crie um registro A apontando para $IP, ou use o endereço grátis."
    sim "Continuar mesmo assim?" || exit 1
  fi
fi

# ---------------------------------------------------------------- 4. tokens
passo "4/7 Tokens e senhas"
ENV=prumo-bot/.env
if [ -f "$ENV" ] && sim "Já existe uma configuração. Manter os tokens que estão nela?"; then
  echo "Mantendo $ENV."
else
  echo "Nada do que você digitar aqui aparece na tela. Isso é normal."
  while :; do
    GROQ=$(secreto "Token do Groq (começa com gsk_)")
    codigo=$(curl_com header "Authorization: Bearer $GROQ" https://api.groq.com/openai/v1/models)
    [ "$codigo" = 200 ] && { echo "Groq: ok"; break; }
    aviso "O Groq recusou esse token (código $codigo). Tente de novo."
  done
  WAHA_URL=$(perguntar "Endereço do WAHA" "https://waha.vanguardsiste.tech")
  WAHA_URL=${WAHA_URL%/}
  while :; do
    WAHA_USUARIO=$(perguntar "Usuário do painel do WAHA" "admin")
    WAHA_SENHA=$(secreto "Senha do painel do WAHA")
    codigo=$(curl_com user "$WAHA_USUARIO:$WAHA_SENHA" "$WAHA_URL/api/sessions")
    [ "$codigo" = 200 ] && { echo "WAHA: ok"; break; }
    aviso "O WAHA não aceitou (código $codigo). Confira o usuário e a senha."
  done
  SEGREDO=$(od -An -tx1 -N32 /dev/urandom | tr -d ' \n')
  umask 077
  {
    echo "# Gerado pelo instalador em $(date '+%d/%m/%Y %H:%M')"
    linha_env WHATSAPP_PROVEDOR waha
    linha_env WAHA_URL "$WAHA_URL"
    linha_env WAHA_SESSAO prumo
    linha_env WAHA_USUARIO "$WAHA_USUARIO"
    linha_env WAHA_SENHA "$WAHA_SENHA"
    linha_env WAHA_WEBHOOK_SEGREDO "$SEGREDO"
    linha_env IA_PROVEDOR gptoss
    linha_env IA_URL https://api.groq.com/openai/v1
    linha_env IA_CHAVE "$GROQ"
    linha_env IA_MODELO openai/gpt-oss-120b
    linha_env WHISPER_MODEL "$([ "$memoria" -lt 1800 ] && echo base || echo small)"
    linha_env BOT_NOME Prumo
    linha_env FUSO America/Sao_Paulo
    linha_env HORA_BOM_DIA 07:30
    linha_env HORA_CHECKIN 21:00
  } >"$ENV"
  chmod 600 "$ENV"
  unset GROQ WAHA_SENHA SEGREDO
  echo "Configuração salva em $PASTA/$ENV (só o root lê)."
fi

# ---------------------------------------------------------------- 5. montar
passo "5/7 Baixando o Prumo pronto"
# A imagem é montada pelo GitHub; montar dentro de uma VPS pequena pode travar a máquina.
if ! docker compose pull prumo; then
  aviso "Não consegui baixar a imagem pronta (ghcr.io/nonexistent99/tdahsystem)."
  aviso "Confira no GitHub se ela já foi montada (aba Actions) e se o pacote está público."
  sim "Montar aqui mesmo na VPS? (demora e pesa na máquina)" || exit 1
  docker compose build prumo
fi
docker compose up -d prumo
echo -n "Esperando o servidor"
for _ in $(seq 1 90); do
  if curl -fs --max-time 3 http://127.0.0.1:8000/saude >/dev/null; then echo " ok"; break; fi
  echo -n "."
  sleep 2
done
curl -fs --max-time 3 http://127.0.0.1:8000/saude >/dev/null || {
  docker compose logs --tail 30 prumo
  erro "O servidor não subiu. Veja as mensagens acima."
}

# ---------------------------------------------------------------- 6. HTTPS
passo "6/7 Publicando com HTTPS em https://$DOMINIO"
bloco() { printf '\n%s {\n\treverse_proxy %s\n}\n' "$DOMINIO" "$1"; }
porta_ocupada() { [ -n "$(ss -ltnH "( sport = :$1 )" 2>/dev/null)" ]; }
caddy_docker=$(docker ps --format '{{.Names}} {{.Image}}' | awk '$2 ~ /caddy/ && $1 != "tdahsystem-caddy-1" {print $1; exit}')

if systemctl is-active --quiet caddy 2>/dev/null && [ -f /etc/caddy/Caddyfile ]; then
  echo "Usando o Caddy que já roda na VPS."
  ARQ=/etc/caddy/Caddyfile
  if ! grep -q "^$DOMINIO {" "$ARQ"; then
    cp "$ARQ" "$ARQ.antes-do-prumo"
    bloco 127.0.0.1:8000 >>"$ARQ"
    if ! caddy validate --config "$ARQ" --adapter caddyfile >/dev/null 2>&1; then
      cp "$ARQ.antes-do-prumo" "$ARQ"
      erro "O Caddyfile ficou inválido; voltei como estava."
    fi
  fi
  systemctl reload caddy
elif [ -n "$caddy_docker" ]; then
  echo "Usando o Caddy que já roda no Docker ($caddy_docker)."
  ARQ=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/etc/caddy/Caddyfile"}}{{.Source}}{{end}}{{end}}' "$caddy_docker")
  if [ -z "$ARQ" ]; then
    dir=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/etc/caddy"}}{{.Source}}{{end}}{{end}}' "$caddy_docker")
    [ -n "$dir" ] && ARQ="$dir/Caddyfile"
  fi
  [ -n "$ARQ" ] && [ -f "$ARQ" ] || erro "Não achei o Caddyfile do $caddy_docker. Adicione à mão: $(bloco prumo:8000)"
  rede=$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$caddy_docker" | awk '{print $1}')
  docker network connect --alias prumo "$rede" prumo 2>/dev/null || true
  if ! grep -q "^$DOMINIO {" "$ARQ"; then
    cp "$ARQ" "$ARQ.antes-do-prumo"
    bloco prumo:8000 >>"$ARQ"
    if ! docker exec "$caddy_docker" caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; then
      cat "$ARQ.antes-do-prumo" >"$ARQ"
      erro "O Caddyfile ficou inválido; voltei como estava."
    fi
  fi
  # Alguns Caddy rodam com a API de administração desligada; aí o reload não funciona
  # e é preciso reiniciar o container (os outros sites ficam fora por uns segundos).
  if ! docker exec "$caddy_docker" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; then
    echo "Esse Caddy não aceita recarregar. Reiniciando o $caddy_docker (uns segundos)."
    docker restart "$caddy_docker" >/dev/null
    sleep 5
    [ "$(docker inspect -f '{{.State.Running}}' "$caddy_docker")" = true ] || {
      cat "$ARQ.antes-do-prumo" >"$ARQ"; docker restart "$caddy_docker" >/dev/null
      erro "O $caddy_docker não voltou com o Prumo; voltei o Caddyfile como estava."
    }
  fi
elif ! porta_ocupada 80 && ! porta_ocupada 443; then
  echo "A VPS não tem Caddy. Subindo um só para o Prumo."
  bloco prumo:8000 >deploy/Caddyfile.gerado
  docker compose --profile caddy up -d caddy
else
  aviso "As portas 80/443 já são usadas por outro programa (Nginx, Traefik...)."
  aviso "Aponte $DOMINIO para http://127.0.0.1:8000 nele e rode este instalador de novo."
  exit 1
fi

echo -n "Esperando o certificado HTTPS"
for _ in $(seq 1 60); do
  if curl -fs --max-time 5 "https://$DOMINIO/saude" >/dev/null; then echo " ok"; break; fi
  echo -n "."
  sleep 3
done
curl -fs --max-time 5 "https://$DOMINIO/saude" >/dev/null || erro "https://$DOMINIO não respondeu. Confira o DNS e as portas 80/443 no firewall da Hostinger."

# ---------------------------------------------------------------- 7. WhatsApp
passo "7/7 Ligando no WhatsApp (WAHA)"
docker exec prumo python -m prumo.waha_sessao "https://$DOMINIO/waha/webhook"
estado() { docker exec prumo python -m prumo.waha_sessao --estado 2>/dev/null | tail -1 || true; }
for _ in $(seq 1 15); do
  e=$(estado)
  [ "$e" = WORKING ] && break
  [ "$e" = SCAN_QR_CODE ] && break
  sleep 2
done
if [ "$(estado)" = WORKING ]; then
  echo "O número do Prumo já está conectado."
else
  echo "Leia o QR code com o WhatsApp do número do Prumo:"
  echo "WhatsApp > Configurações > Aparelhos conectados > Conectar um aparelho"
  for _ in $(seq 1 6); do
    [ "$(estado)" = WORKING ] && break
    qr=$(docker exec prumo python -m prumo.waha_sessao --qr 2>/dev/null | tail -1 || true)
    if [ -n "$qr" ]; then
      qrencode -t ANSIUTF8 "$qr"
      echo "(o código muda a cada 20 segundos; se não der tempo, espere o próximo)"
    else
      echo "Abra o painel do WAHA, sessão 'prumo', e leia o QR de lá."
    fi
    sleep 20
  done
  [ "$(estado)" = WORKING ] && echo "Conectado!" || aviso "Ainda não conectou. Dá para ler o QR depois, no painel do WAHA (sessão 'prumo')."
fi

passo "Pronto!"
echo "App no navegador:  https://$DOMINIO"
echo "App de Mac:        menu Prumo > Endereço do servidor > https://$DOMINIO"
echo "WhatsApp:          mande 'oi' para o número do Prumo"
echo "Atualizar depois:  rode este mesmo comando de novo"
