"""Cria (ou atualiza) a sessão do bot no WAHA, já com o webhook apontando para o bot.

    python -m prumo.waha_sessao https://SEU-BOT/waha/webhook
    python -m prumo.waha_sessao --estado   # mostra o estado da sessão (SCAN_QR_CODE, WORKING...)
    python -m prumo.waha_sessao --qr       # mostra o texto do QR code (para desenhar no terminal)

Não mexe em nenhuma outra sessão do servidor. Depois de criar, abra o painel do WAHA,
clique na sessão e escaneie o QR code com o WhatsApp do número do bot.
"""
import sys

import httpx

from .config import Config


def _cliente(cfg: Config) -> httpx.Client:
    headers = {"X-Api-Key": cfg.waha_api_key} if cfg.waha_api_key else {}
    auth = (cfg.waha_usuario, cfg.waha_senha) if not cfg.waha_api_key else None
    return httpx.Client(base_url=cfg.waha_url, headers=headers, auth=auth, timeout=60)


def main():
    cfg = Config()
    if len(sys.argv) == 2 and sys.argv[1] == "--estado":
        r = _cliente(cfg).get(f"/api/sessions/{cfg.waha_sessao}")
        print(r.json().get("status", "?") if r.status_code == 200 else f"ERRO_{r.status_code}")
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--qr":
        r = _cliente(cfg).get(f"/api/{cfg.waha_sessao}/auth/qr", params={"format": "raw"})
        r.raise_for_status()
        dados = r.json()
        print(dados.get("value") or dados.get("data") or "")
        return
    if len(sys.argv) != 2 or not sys.argv[1].startswith("https://"):
        raise SystemExit("Uso: python -m prumo.waha_sessao https://SEU-BOT/waha/webhook")
    if not (cfg.waha_url and cfg.waha_segredo):
        raise SystemExit("Preencha WAHA_URL e WAHA_WEBHOOK_SEGREDO no .env")
    http = _cliente(cfg)
    config = {"webhooks": [{
        "url": sys.argv[1],
        "events": ["message"],
        "customHeaders": [{"name": "x-prumo-segredo", "value": cfg.waha_segredo}],
        "retries": {"policy": "constant", "delaySeconds": 2, "attempts": 4},
    }]}
    existe = http.get(f"/api/sessions/{cfg.waha_sessao}")
    if existe.status_code == 200:
        r = http.put(f"/api/sessions/{cfg.waha_sessao}", json={"config": config})
        acao = "atualizada"
    else:
        r = http.post("/api/sessions", json={"name": cfg.waha_sessao, "start": True, "config": config})
        acao = "criada"
    r.raise_for_status()
    print(f"Sessão '{cfg.waha_sessao}' {acao}. Agora escaneie o QR code dela no painel do WAHA.")


if __name__ == "__main__":
    main()
