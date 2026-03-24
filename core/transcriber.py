import io
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL


class Transcriber:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY)

    def transcribe(self, wav_buffer: io.BytesIO) -> str:
        """Send WAV audio to Groq Whisper and return transcribed text."""
        wav_buffer.seek(0)
        data = wav_buffer.read()
        if len(data) < 100:
            return ""
        transcription = self.client.audio.transcriptions.create(
            file=("recording.wav", data),
            model=GROQ_MODEL,
            response_format="text",
            temperature=0.0,
        )
        text = transcription.strip() if isinstance(transcription, str) else str(transcription).strip()
        if not text:
            return ""

        # --- Hallucination filter ---
        lower = text.lower()

        # 1. Known garbage substrings (common hallucinations for any audio)
        garbage_substrings = [
            "amara.org", "amaraorg",
            "suscríbete", "suscribete", "dale like",
        ]
        for sub in garbage_substrings:
            if sub in lower:
                print(f"[hallucination] filtered substring: {text!r}")
                return ""

        # 2. Foreign script detection: if >40% of letters are non-Latin/Spanish,
        #    it is almost certainly a hallucination (Cyrillic, Japanese, Arabic, etc.)
        import unicodedata
        letters = [c for c in text if c.isalpha()]
        if letters:
            # Latin+extended = categories Ll/Lu with names starting 'LATIN'
            foreign = sum(
                1 for c in letters
                if unicodedata.name(c, "").split()[0] not in ("LATIN", "MODIFIER")
                and ord(c) > 127
            )
            ratio = foreign / len(letters)
            if ratio > 0.4:
                print(f"[hallucination] filtered foreign script ({ratio:.0%}): {text!r}")
                return ""

        import string
        clean = lower.translate(str.maketrans("", "", string.punctuation)).strip()

        # 3. Exact phrases Whisper outputs for silence/non-speech
        garbage_exact = {
            # Spanish
            "gracias", "adios", "silencio", "no se escucha nada",
            "gracias por ver el video", "gracias por ver el vídeo",
            "gracias por su atencion", "gracias por su atención",
            # English
            "thank you", "thanks", "thank you for watching",
            "please subscribe", "like and subscribe",
        }
        if clean in garbage_exact:
            print(f"[hallucination] filtered exact phrase: {text!r}")
            return ""

        return text
