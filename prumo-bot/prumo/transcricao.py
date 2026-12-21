"""Transcrição de áudio com Whisper rodando no próprio servidor (sem custo por minuto).

O áudio fica só na memória: não é gravado em disco nem no banco.
"""
import subprocess
import threading

import numpy as np


class Transcritor:
    def __init__(self, modelo: str = "small"):
        self.nome_modelo = modelo
        self._modelo = None
        self._trava = threading.Lock()

    def _carregar(self):
        if self._modelo is None:
            from faster_whisper import WhisperModel  # importa só quando precisa

            self._modelo = WhisperModel(self.nome_modelo, device="cpu", compute_type="int8")
        return self._modelo

    def transcrever(self, audio: bytes) -> str:
        # ffmpeg converte qualquer formato (ogg/opus do WhatsApp, m4a...) para 16 kHz mono.
        bruto = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"],
            input=audio, capture_output=True, check=True,
        ).stdout
        amostras = np.frombuffer(bruto, np.int16).astype(np.float32) / 32768
        with self._trava:  # um áudio por vez: o modelo não é seguro entre threads
            segmentos, _ = self._carregar().transcribe(
                amostras, language="pt", vad_filter=True, beam_size=5
            )
            return " ".join(s.text.strip() for s in segmentos).strip()
