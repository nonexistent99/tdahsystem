# Um só serviço: bot do WhatsApp + API do app + versão web do app.

# 1) Monta a versão web do app
FROM node:22-slim AS app
WORKDIR /app
COPY prumo-app/package.json prumo-app/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY prumo-app/ ./
RUN npx expo export -p web --output-dir /web

# 2) Servidor
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY prumo-bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Baixa o modelo de transcrição na hora do build, para o primeiro áudio não demorar.
ARG WHISPER_MODEL=small
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8')"

COPY prumo-bot/prumo ./prumo
COPY --from=app /web ./web
ENV DB_PATH=/dados/prumo.db WEB_DIR=/app/web
VOLUME ["/dados"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD curl -fs http://localhost:8000/saude || exit 1
# Um processo só: o agendador de lembretes e o SQLite não podem rodar duplicados.
CMD ["uvicorn", "prumo.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
