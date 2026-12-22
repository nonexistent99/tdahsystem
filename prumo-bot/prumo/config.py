import os
from dataclasses import dataclass, field


def _env(nome: str, padrao: str = "") -> str:
    return os.environ.get(nome, padrao).strip()


@dataclass
class Config:
    provedor: str = field(default_factory=lambda: _env("WHATSAPP_PROVEDOR", "meta"))  # meta | waha
    waha_url: str = field(default_factory=lambda: _env("WAHA_URL").rstrip("/"))
    waha_sessao: str = field(default_factory=lambda: _env("WAHA_SESSAO", "prumo"))
    waha_usuario: str = field(default_factory=lambda: _env("WAHA_USUARIO"))
    waha_senha: str = field(default_factory=lambda: _env("WAHA_SENHA"))
    waha_api_key: str = field(default_factory=lambda: _env("WAHA_API_KEY"))
    waha_segredo: str = field(default_factory=lambda: _env("WAHA_WEBHOOK_SEGREDO"))
    wa_token: str = field(default_factory=lambda: _env("WHATSAPP_TOKEN"))
    wa_phone_id: str = field(default_factory=lambda: _env("WHATSAPP_PHONE_NUMBER_ID"))
    wa_verify_token: str = field(default_factory=lambda: _env("WHATSAPP_VERIFY_TOKEN"))
    wa_app_secret: str = field(default_factory=lambda: _env("WHATSAPP_APP_SECRET"))
    graph_version: str = field(default_factory=lambda: _env("GRAPH_API_VERSION", "v23.0"))
    template_lembrete: str = field(default_factory=lambda: _env("TEMPLATE_LEMBRETE", "lembrete_tarefa"))
    template_bom_dia: str = field(default_factory=lambda: _env("TEMPLATE_BOM_DIA", "bom_dia_despejo"))
    template_idioma: str = field(default_factory=lambda: _env("TEMPLATE_IDIOMA", "pt_BR"))
    ia_provedor: str = field(default_factory=lambda: _env("IA_PROVEDOR", "gptoss"))  # gptoss | claude
    ia_url: str = field(default_factory=lambda: _env("IA_URL"))
    ia_chave: str = field(default_factory=lambda: _env("IA_CHAVE"))
    ia_modelo: str = field(default_factory=lambda: _env("IA_MODELO", "openai/gpt-oss-120b"))
    claude_model: str = field(default_factory=lambda: _env("CLAUDE_MODEL", "claude-opus-5-5"))
    whisper_model: str = field(default_factory=lambda: _env("WHISPER_MODEL", "small"))
    bot_nome: str = field(default_factory=lambda: _env("BOT_NOME", "Prumo"))
    fuso: str = field(default_factory=lambda: _env("FUSO", "America/Sao_Paulo"))
    hora_bom_dia: str = field(default_factory=lambda: _env("HORA_BOM_DIA", "07:30"))
    hora_checkin: str = field(default_factory=lambda: _env("HORA_CHECKIN", "21:00"))
    db_path: str = field(default_factory=lambda: _env("DB_PATH", "prumo.db"))
    web_dir: str = field(default_factory=lambda: _env("WEB_DIR"))  # pasta com a versão web do app (opcional)
