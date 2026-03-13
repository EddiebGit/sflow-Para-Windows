<p align="center">
  <img src="logo.png" width="120" alt="SFlow Logo">
</p>

<h1 align="center">SFlow</h1>

<p align="center">
  <strong>Open-source voice-to-text for Windows. Wispr Flow alternative at 99% lower cost.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%2B-blue?style=flat-square" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.10%2B-green?style=flat-square" alt="Python">
  <img src="https://img.shields.io/badge/STT-Groq%20Whisper-orange?style=flat-square" alt="Groq Whisper">
  <img src="https://img.shields.io/badge/Cost-%240.02%2Fhr-brightgreen?style=flat-square" alt="Cost">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License">
</p>

---

## What is SFlow?

SFlow is a **system-wide voice-to-text tool** for Windows. Hold a hotkey, speak, release — your words appear wherever your cursor is. Any app, any text field, any language.

Built as a replacement for [Wispr Flow](https://wispr.com) ($15/month). SFlow uses [Groq's Whisper API](https://console.groq.com/docs/speech-to-text) at **~$0.02/hour** — that's roughly **$0.60/month** with heavy daily use.

### Features

- **System-wide dictation** — works in any app (VS Code, Chrome, Slack, Notepad, etc.)
- **Two recording modes** — hold Ctrl+Alt (push-to-talk) or double-tap Ctrl (hands-free)
- **Floating pill UI** — minimal overlay with real-time audio visualization bars
- **No focus stealing** — pill floats above everything without interrupting your work (Win32 API)
- **Auto-paste** — text appears exactly where your cursor was
- **Web dashboard** — browse, search, and copy transcription history at `localhost:5000`
- **SQLite history** — every transcription saved locally with timestamp and duration
- **Multilingual** — supports all languages Whisper supports (English, Spanish, French, etc.)

---

## Quick Start

### Prerequisites

- Windows 10+
- Python 3.10+
- [Groq API key](https://console.groq.com/keys) (free tier available)

### Install

```powershell
# Clone
git clone https://github.com/daniel-carreon/sflow.git
cd sflow

# Python environment
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

# Configuration
copy .env.example .env
# Edit .env and paste your GROQ_API_KEY
```

### Run

```powershell
.\venv\Scripts\activate
python main.py
```

### Optional: PowerShell alias

Add to your `$PROFILE`:
```powershell
function sflow { Set-Location C:\path\to\sflow; .\venv\Scripts\activate; python main.py }
```

---

## Usage

| Action | Shortcut |
|--------|----------|
| **Push-to-talk** | Hold `Ctrl+Alt`, speak, release |
| **Hands-free** | Double-tap `Ctrl` to start, tap `Ctrl` to stop |
| **View history** | Open `http://localhost:5000` |
| **Quit** | `Ctrl+C` in terminal |

### Pill States

| State | Visual |
|-------|--------|
| Idle | Small pill with logo |
| Recording | Expanded pill with animated audio bars |
| Processing | Spinning dots |
| Done | Green checkmark (auto-dismisses) |
| Error | Red X (auto-dismisses) |

---

## Windows Permissions

SFlow may need these permissions (Settings → Privacy & Security):

1. **Microphone** — for audio capture (requested automatically)

> No special accessibility or input monitoring permissions needed on Windows.

---

## Architecture

```
Hotkey (pynput) → Audio Capture (sounddevice) → Groq Whisper API → Auto-Paste (Win32 API)
                        ↓                                                    ↓
                  Audio Bars (QPainter)                              SQLite Database
                        ↓                                                    ↓
                  Floating Pill (PyQt6 + Win32)                      Web Dashboard (Flask)
```

Key technical decisions:
- **Win32 API (ctypes)** for native window that floats without stealing focus (`WS_EX_NOACTIVATE`)
- **Qt QueuedConnection** for thread-safe signals between pynput and UI
- **Win32 Clipboard + SendInput** for reliable paste (copy to clipboard + simulate Ctrl+V)
- **sounddevice + queue.Queue** for thread-safe audio visualization

---

## Build It Yourself with Claude

Want to build this from scratch? Copy [`PRP.md`](PRP.md) and paste it to [Claude](https://claude.ai) (or any AI assistant) with:

> "Build this project following the PRP phases. Execute all phases sequentially, validating each one before moving to the next."

The PRP contains the complete blueprint: architecture, gotchas, anti-patterns, and validation steps. It's designed so an AI agent can build the entire project in a single session.

See [`CLAUDE.md`](CLAUDE.md) for detailed development instructions and troubleshooting.

---

## Customization

All configuration lives in `config.py`:

```python
# Hotkey
DOUBLE_TAP_INTERVAL = 0.4  # seconds for double-tap detection

# UI
PILL_WIDTH_IDLE = 34        # pill width when idle (logo only)
PILL_WIDTH_RECORDING = 120  # pill width during recording
PILL_HEIGHT = 34            # pill height
PILL_MARGIN_BOTTOM = 14     # distance from bottom of screen

# Audio
SAMPLE_RATE = 16000         # 16kHz mono (optimal for speech)
NUM_BARS = 8                # number of visualizer bars
BAR_GAIN = 6.0              # bar sensitivity
BAR_DECAY = 0.80            # bar fall-off speed

# STT
GROQ_MODEL = "whisper-large-v3-turbo"  # fastest Groq model
```

---

## Cost Comparison

| | Wispr Flow | SFlow |
|---|---|---|
| Monthly cost | $15/month | ~$0.60/month* |
| Annual cost | $180/year | ~$7.20/year* |
| Data control | Third-party | Local |
| Customizable | No | Fully |
| Open source | No | Yes |

*\*Estimated for ~30 hours of transcription per month at $0.02/hour Groq pricing.*

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Pill doesn't appear | Check if another overlay app is conflicting |
| Pill steals focus | Should not happen with Win32 `WS_EX_NOACTIVATE` — check console for warnings |
| Audio not captured | Check Microphone permissions in Settings → Privacy → Microphone |
| Paste goes to wrong app | Try running as Administrator if `SetForegroundWindow` fails |
| Ctrl+C doesn't quit | Should work out of the box (SIGINT handler). Try closing the terminal |
| Dashboard not loading | Check port 5000: `netstat -an | findstr :5000` |

---

## License

MIT License. Do whatever you want with it.

---

<p align="center">
  Adapted for Windows from the original macOS version.<br>
  <sub>From <a href="https://github.com/daniel-carreon">daniel-carreon</a> — <strong>S</strong><strong>f</strong>low</sub>
</p>
