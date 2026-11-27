import os
import sys
from dotenv import load_dotenv

# Check if application is running as a standalone bundle (PyInstaller)
is_frozen = getattr(sys, 'frozen', False)

if is_frozen:
    # Directory where the compiled .exe is running
    exe_dir = os.path.dirname(sys.executable)
    # Temporary directory where PyInstaller extracts resources
    bundle_dir = sys._MEIPASS
else:
    exe_dir = os.path.dirname(os.path.abspath(__file__))
    bundle_dir = exe_dir

load_dotenv(os.path.join(exe_dir, ".env"))

# Groq API
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "whisper-large-v3-turbo"
# Language hint sent to Whisper. Locks detection so it won't silently switch
# to English/Icelandic/etc. on noisy or short audio.
# Use ISO-639-1 codes: "es" = Spanish, "en" = English, "" = auto-detect.
TRANSCRIPTION_LANGUAGE = os.getenv("TRANSCRIPTION_LANGUAGE", "es")

# Audio
SAMPLE_RATE = 16000
CHANNELS = 1
AUDIO_DTYPE = "int16"
BLOCK_SIZE = 1024

# UI
PILL_WIDTH_IDLE = 34
PILL_WIDTH_RECORDING = 100
PILL_WIDTH_STATUS = 52
PILL_HEIGHT = 34
PILL_OPACITY = 0.90
PILL_CORNER_RADIUS = 17
PILL_MARGIN_BOTTOM = 14
LOGO_SIZE = 22

# Logo path (bundled resource)
LOGO_PATH = os.path.join(bundle_dir, "logo_small.png")

# Audio Visualizer
NUM_BARS = 20
VIZ_FPS = 60
BAR_DECAY = 0.85
BAR_GAIN = 8.0

# Hotkey
DOUBLE_TAP_INTERVAL = 0.4  # seconds for double-tap detection

# Database (lives next to the executable or code)
DB_PATH = os.path.join(exe_dir, "transcriptions.db")

