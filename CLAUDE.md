# CLAUDE.md — SFlow Development Instructions (Windows)

## What is SFlow?

SFlow is a Windows voice-to-text desktop tool that replaces Wispr Flow ($15/month). It captures audio via global hotkeys, transcribes using Groq Whisper API (~$0.02/hour), and auto-pastes text wherever the cursor is. It includes a floating pill UI overlay, real-time audio visualization, SQLite history, and a web dashboard.

## Quick Start

```powershell
# 1. Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Set up environment
copy .env.example .env
# Edit .env and add your GROQ_API_KEY (get one at https://console.groq.com/keys)

# 4. Add your logo
# Place logo.png (full size) and logo_small.png (96x96 or similar) in the project root
# These are used in the pill UI overlay

# 5. Run
python main.py
```

## Project Structure

```
sflow/
├── main.py                 # Entry point — orchestrates all modules
├── config.py               # All configuration constants (UI, audio, paths)
├── ui/
│   ├── pill_widget.py      # Floating pill overlay (Win32 via ctypes for no-focus-steal)
│   └── audio_visualizer.py # Real-time audio bars
├── core/
│   ├── recorder.py         # sounddevice audio capture
│   ├── transcriber.py      # Groq Whisper API client
│   ├── hotkey.py           # Global hotkeys (Ctrl+Alt hold + double-tap Ctrl)
│   └── clipboard.py        # Focus save/restore + native paste via Win32 API (ctypes)
├── db/
│   └── database.py         # SQLite CRUD
├── web/
│   └── server.py           # Flask dashboard at localhost:5000
├── logo.png                # Brand logo (full size)
├── logo_small.png          # Brand logo (for pill, ~96x96)
├── requirements.txt
├── .env                    # GROQ_API_KEY (never committed)
└── .env.example
```

## Architecture & Data Flow

```
Hotkey Press (pynput thread)
  → [QueuedConnection] → save_frontmost_app() + recorder.start()
  → pill.set_state(RECORDING)
  → sounddevice callback → queue.Queue → QTimer → audio_visualizer paints bars

Hotkey Release (pynput thread)
  → [QueuedConnection] → recorder.stop()
  → pill.set_state(PROCESSING)
  → background Thread: transcriber.transcribe(wav_buffer)
    → Groq Whisper API returns text
    → [QueuedConnection] → paste_text() + db.insert() + pill.set_state(DONE)
```

## Critical Implementation Details

### 1. Qt Signal Threading (MUST use QueuedConnection)
pynput emits signals from its own thread. Both QObjects live in the main thread, so Qt's `AutoConnection` incorrectly chooses `DirectConnection`. But since `emit()` comes from pynput's thread, UI modifications happen on the wrong thread — undefined behavior. **Always use explicit `Qt.ConnectionType.QueuedConnection`.**

### 2. Windows Floating Window (Win32 via ctypes)
Qt's `WindowDoesNotAcceptFocus` flag works reasonably well on Windows. We reinforce it with native Win32 extended styles via `ctypes`:
```python
import ctypes

GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080

hwnd = int(widget.winId())
user32 = ctypes.windll.user32

ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
ex_style |= WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW
user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
```
This ensures the pill floats above all windows without stealing focus or appearing in the taskbar.

### 3. Auto-Paste (Win32 Clipboard + SendInput)
Uses `ctypes` to interact with Windows clipboard and simulate Ctrl+V:
- `GetForegroundWindow()` to save the active window before recording
- Win32 Clipboard API (`OpenClipboard`, `SetClipboardData`) for copying text
- `SetForegroundWindow()` to restore focus to the saved window
- `SendInput()` to simulate Ctrl+V keystroke

### 4. Audio Pipeline (thread-safe)
sounddevice callback runs in audio thread — NEVER touch Qt widgets from it. Use `queue.Queue` as bridge:
- Callback → puts audio chunks in queue
- QTimer on main thread → polls queue → updates visualizer

### 5. Short Recording Filter
Recordings under 0.3 seconds are accidental taps — skip transcription and return to idle.

## Customization

### Hotkeys
Edit `core/hotkey.py`:
- **Hold mode**: Currently Ctrl+Alt. Change `is_ctrl`/`is_alt` checks.
- **Hands-free mode**: Currently double-tap Ctrl within 400ms. Change `DOUBLE_TAP_INTERVAL` in config.py.

### UI Dimensions
Edit `config.py`:
- `PILL_WIDTH_IDLE` (34) — width when just showing logo
- `PILL_WIDTH_RECORDING` (120) — width during recording with bars
- `PILL_WIDTH_STATUS` (52) — width for checkmark/spinner/error
- `PILL_HEIGHT` (34) — height of pill
- `PILL_MARGIN_BOTTOM` (14) — distance from bottom of screen

### Audio
Edit `config.py`:
- `SAMPLE_RATE` (16000) — 16kHz is optimal for speech
- `NUM_BARS` (8) — number of visualizer bars
- `BAR_GAIN` (6.0) — sensitivity of bars
- `BAR_DECAY` (0.80) — how quickly bars fall

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Pill doesn't appear | Check if another process is blocking the screen overlay |
| Pill appears but steals focus | Verify Win32 `WS_EX_NOACTIVATE` is being set (check console for warnings) |
| Audio not captured | Check Windows microphone permissions in Settings → Privacy → Microphone |
| Paste doesn't work | Some apps block `SendInput`; try running as Administrator |
| Ctrl+C doesn't kill the process | This is handled by `signal.signal(signal.SIGINT, signal.SIG_DFL)` in main.py |
| Short taps trigger transcription | Adjust the 0.3s threshold in `main.py` `_on_hotkey_released` |
| Web dashboard not loading | Check if port 5000 is free: `netstat -an | findstr :5000` |
