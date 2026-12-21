"""Banco SQLite. Guarda só o necessário: nada de áudio, e o texto do despejo não é salvo."""
import sqlite3
import threading
from contextlib import contextmanager

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    telefone TEXT PRIMARY KEY,
    nome TEXT,
    criado_em TEXT NOT NULL,
    etapa TEXT NOT NULL DEFAULT 'consentimento',  -- consentimento | nome | fe | ativo
    consentiu_em TEXT,
    fe TEXT,                                       -- evangelica | catolica | nenhuma | NULL
    pontos INTEGER NOT NULL DEFAULT 0,
    sequencia INTEGER NOT NULL DEFAULT 0,
    melhor_sequencia INTEGER NOT NULL DEFAULT 0,
    estrelas INTEGER NOT NULL DEFAULT 0,
    ultimo_dia_ativo TEXT,                         -- AAAA-MM-DD do último dia com tarefa feita
    folga_semana TEXT,                             -- semana ISO em que a folga já foi usada
    ultima_mensagem_em TEXT,                       -- ISO, para a janela de 24h do WhatsApp
    pausado INTEGER NOT NULL DEFAULT 0,
    ultimo_bom_dia TEXT,
    ultimo_checkin TEXT,
    opcoes TEXT,                                   -- ids das opções numeradas da última mensagem (WAHA)
    canal TEXT NOT NULL DEFAULT 'whatsapp',        -- onde lembrar: whatsapp | app | ambos
    push_token TEXT                                -- token de notificação do app (Expo)
);
CREATE TABLE IF NOT EXISTS tarefas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telefone TEXT NOT NULL REFERENCES usuarios(telefone) ON DELETE CASCADE,
    dia TEXT NOT NULL,                             -- AAAA-MM-DD (fuso local)
    grupo TEXT NOT NULL,                           -- hoje | semana | depois
    titulo TEXT NOT NULL,
    area TEXT NOT NULL DEFAULT 'casa',
    minutos INTEGER NOT NULL DEFAULT 15,
    horario TEXT,                                  -- HH:MM ou NULL
    primeiro_passo TEXT,
    pontos INTEGER NOT NULL DEFAULT 10,
    status TEXT NOT NULL DEFAULT 'pendente',       -- pendente | comecou | feita
    lembrado_em TEXT,
    criado_em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS tarefas_por_dia ON tarefas(telefone, dia, grupo);
CREATE TABLE IF NOT EXISTS codigos (              -- código de 6 dígitos para entrar no app
    telefone TEXT PRIMARY KEY,
    hash TEXT NOT NULL,
    expira_em TEXT NOT NULL,
    tentativas INTEGER NOT NULL DEFAULT 0,
    enviados_hora INTEGER NOT NULL DEFAULT 0,
    hora_inicio TEXT NOT NULL,
    ultimo_envio TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessoes (              -- login do app (guardamos só o hash do token)
    token_hash TEXT PRIMARY KEY,
    telefone TEXT NOT NULL REFERENCES usuarios(telefone) ON DELETE CASCADE,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS processadas (
    msg_id TEXT PRIMARY KEY,
    em TEXT NOT NULL
);
"""


class Banco:
    def __init__(self, caminho: str):
        self._con = sqlite3.connect(caminho, check_same_thread=False)
        self._con.row_factory = sqlite3.Row
        self._con.execute("PRAGMA foreign_keys = ON")
        self._con.execute("PRAGMA journal_mode = WAL")
        self._trava = threading.RLock()
        with self.tx() as c:
            c.executescript(ESQUEMA)
            # banco criado por uma versão anterior: acrescenta as colunas novas
            colunas = {r[1] for r in c.execute("PRAGMA table_info(usuarios)")}
            for nome, tipo in [("opcoes", "TEXT"), ("canal", "TEXT NOT NULL DEFAULT 'whatsapp'"),
                               ("push_token", "TEXT")]:
                if nome not in colunas:
                    c.execute(f"ALTER TABLE usuarios ADD COLUMN {nome} {tipo}")

    @contextmanager
    def tx(self):
        with self._trava:
            try:
                yield self._con
                self._con.commit()
            except Exception:
                self._con.rollback()
                raise

    # ---- mensagens já processadas (a Meta reenvia webhooks) ----
    def ja_processada(self, msg_id: str, agora_iso: str) -> bool:
        with self.tx() as c:
            try:
                c.execute("INSERT INTO processadas (msg_id, em) VALUES (?, ?)", (msg_id, agora_iso))
                return False
            except sqlite3.IntegrityError:
                return True

    # ---- usuários ----
    def usuario(self, telefone: str):
        with self.tx() as c:
            return c.execute("SELECT * FROM usuarios WHERE telefone = ?", (telefone,)).fetchone()

    def criar_usuario(self, telefone: str, agora_iso: str):
        with self.tx() as c:
            c.execute(
                "INSERT OR IGNORE INTO usuarios (telefone, criado_em) VALUES (?, ?)",
                (telefone, agora_iso),
            )
        return self.usuario(telefone)

    def atualizar_usuario(self, telefone: str, **campos):
        if not campos:
            return
        cols = ", ".join(f"{k} = ?" for k in campos)
        with self.tx() as c:
            c.execute(f"UPDATE usuarios SET {cols} WHERE telefone = ?", (*campos.values(), telefone))

    def apagar_usuario(self, telefone: str):
        with self.tx() as c:
            c.execute("DELETE FROM sessoes WHERE telefone = ?", (telefone,))
            c.execute("DELETE FROM codigos WHERE telefone = ?", (telefone,))
            c.execute("DELETE FROM tarefas WHERE telefone = ?", (telefone,))
            c.execute("DELETE FROM usuarios WHERE telefone = ?", (telefone,))

    def usuarios_ativos(self):
        with self.tx() as c:
            return c.execute(
                "SELECT * FROM usuarios WHERE etapa = 'ativo' AND pausado = 0"
            ).fetchall()

    # ---- tarefas ----
    def substituir_plano(self, telefone: str, dia: str, tarefas: list[dict], agora_iso: str) -> list[int]:
        """Troca todas as tarefas abertas pelo plano novo (o planejador recebeu todas elas).
        Tarefas feitas ficam, para o histórico de pontos."""
        with self.tx() as c:
            c.execute("DELETE FROM tarefas WHERE telefone = ? AND status != 'feita'", (telefone,))
            ids = []
            for t in tarefas:
                cur = c.execute(
                    """INSERT INTO tarefas (telefone, dia, grupo, titulo, area, minutos, horario,
                       primeiro_passo, pontos, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (telefone, dia, t["grupo"], t["titulo"], t.get("area", "casa"),
                     t.get("minutos", 15), t.get("horario") or None, t.get("primeiro_passo", ""),
                     t.get("pontos", 10), agora_iso),
                )
                ids.append(cur.lastrowid)
            return ids

    def tarefa(self, tarefa_id: int):
        with self.tx() as c:
            return c.execute("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()

    def tarefas(self, telefone: str, dia: str | None = None, grupo: str | None = None):
        sql, args = "SELECT * FROM tarefas WHERE telefone = ?", [telefone]
        if dia:
            sql += " AND dia = ?"
            args.append(dia)
        if grupo:
            sql += " AND grupo = ?"
            args.append(grupo)
        with self.tx() as c:
            return c.execute(sql + " ORDER BY COALESCE(horario, '99:99'), id", args).fetchall()

    def abertas(self, telefone: str):
        with self.tx() as c:
            return c.execute(
                "SELECT * FROM tarefas WHERE telefone = ? AND status != 'feita' ORDER BY dia, id",
                (telefone,),
            ).fetchall()

    def atualizar_tarefa(self, tarefa_id: int, **campos):
        cols = ", ".join(f"{k} = ?" for k in campos)
        with self.tx() as c:
            c.execute(f"UPDATE tarefas SET {cols} WHERE id = ?", (*campos.values(), tarefa_id))

    def lembretes_vencidos(self, dia: str, hora: str):
        with self.tx() as c:
            return c.execute(
                """SELECT t.* FROM tarefas t JOIN usuarios u ON u.telefone = t.telefone
                   WHERE t.dia = ? AND t.grupo = 'hoje' AND t.status = 'pendente'
                   AND t.horario IS NOT NULL AND t.horario <= ? AND t.lembrado_em IS NULL
                   AND u.pausado = 0 AND u.etapa = 'ativo'""",
                (dia, hora),
            ).fetchall()

    # ---- login do app ----
    def codigo(self, telefone: str):
        with self.tx() as c:
            return c.execute("SELECT * FROM codigos WHERE telefone = ?", (telefone,)).fetchone()

    def salvar_codigo(self, telefone: str, **campos):
        with self.tx() as c:
            existe = c.execute("SELECT 1 FROM codigos WHERE telefone = ?", (telefone,)).fetchone()
            if existe:
                cols = ", ".join(f"{k} = ?" for k in campos)
                c.execute(f"UPDATE codigos SET {cols} WHERE telefone = ?", (*campos.values(), telefone))
            else:
                cols, marcas = ", ".join(campos), ", ".join("?" for _ in campos)
                c.execute(f"INSERT INTO codigos (telefone, {cols}) VALUES (?, {marcas})",
                          (telefone, *campos.values()))

    def apagar_codigo(self, telefone: str):
        with self.tx() as c:
            c.execute("DELETE FROM codigos WHERE telefone = ?", (telefone,))

    def criar_sessao(self, token_hash: str, telefone: str, agora_iso: str):
        with self.tx() as c:
            c.execute("INSERT INTO sessoes (token_hash, telefone, criado_em) VALUES (?, ?, ?)",
                      (token_hash, telefone, agora_iso))

    def sessao(self, token_hash: str):
        with self.tx() as c:
            return c.execute("SELECT * FROM sessoes WHERE token_hash = ?", (token_hash,)).fetchone()

    def apagar_sessao(self, token_hash: str):
        with self.tx() as c:
            c.execute("DELETE FROM sessoes WHERE token_hash = ?", (token_hash,))
