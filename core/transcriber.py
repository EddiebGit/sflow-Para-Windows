import io
import string
import unicodedata
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, TRANSCRIPTION_LANGUAGE

# ---------------------------------------------------------------------------
# Phrases Whisper hallucinates when audio is silent or near-silent.
# Applied after language is locked to Spanish so we also catch cross-language
# hallucinations (English phrases that slip through when audio is ambiguous).
# ---------------------------------------------------------------------------
_GARBAGE_SUBSTRINGS = [
    "amara.org", "amaraorg",
    "suscríbete", "suscribete", "dale like",
    "og hér", "þetta", "tchau",           # Icelandic / Portuguese noise tokens
]

_GARBAGE_EXACT = {
    # Spanish
    "gracias", "adios", "silencio", "no se escucha nada",
    "gracias por ver el video", "gracias por ver el vídeo",
    "gracias por su atencion", "gracias por su atención",
    "buenas noches", "buenas tardes", "buenos dias",
    # English (Whisper often falls back to English on ambiguous audio)
    "thank you", "thanks", "thank you for watching",
    "please subscribe", "like and subscribe",
    "you", "bye", "bye bye", "see you",
    # Icelandic / other noise tokens that slipped through before
    "og her",
}


class Transcriber:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY)

    def transcribe(self, wav_buffer: io.BytesIO) -> str:
        """Send WAV audio to Groq Whisper and return transcribed text."""
        wav_buffer.seek(0)
        data = wav_buffer.read()
        if len(data) < 100:
            return ""

        kwargs = dict(
            file=("recording.wav", data),
            model=GROQ_MODEL,
            response_format="text",
            temperature=0.0,
        )
        # Locking the language prevents Whisper from switching to English
        # (or Icelandic!) when it misreads noisy / short audio.
        if TRANSCRIPTION_LANGUAGE:
            kwargs["language"] = TRANSCRIPTION_LANGUAGE

        transcription = self.client.audio.transcriptions.create(**kwargs)
        text = transcription.strip() if isinstance(transcription, str) else str(transcription).strip()
        if not text:
            return ""

        # --- Hallucination filter ---
        lower = text.lower()

        # 1. Known garbage substrings
        for sub in _GARBAGE_SUBSTRINGS:
            if sub in lower:
                print(f"[hallucination] filtered substring: {text!r}")
                return ""

        # 2. Foreign-script detection: if >20% of letters are non-Latin,
        #    it is almost certainly a hallucination (Cyrillic, Japanese, etc.)
        letters = [c for c in text if c.isalpha()]
        if letters:
            foreign = sum(
                1 for c in letters
                if unicodedata.name(c, "").split()[0] not in ("LATIN", "MODIFIER")
                and ord(c) > 127
            )
            ratio = foreign / len(letters)
            if ratio > 0.20:          # was 0.40 — tighter to catch Icelandic Þ/ð
                print(f"[hallucination] filtered foreign script ({ratio:.0%}): {text!r}")
                return ""

        # 3. Exact phrases for silence/non-speech
        clean = lower.translate(str.maketrans("", "", string.punctuation)).strip()
        if clean in _GARBAGE_EXACT:
            print(f"[hallucination] filtered exact phrase: {text!r}")
            return ""

        return text
