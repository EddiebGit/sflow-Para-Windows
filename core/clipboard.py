import time
import ctypes
import ctypes.wintypes as wintypes

# Win32 constants
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
KEYEVENTF_KEYUP = 0x0002
VK_CONTROL = 0x11
VK_V = 0x56

# Win32 functions with proper type declarations
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# GlobalAlloc: HGLOBAL GlobalAlloc(UINT uFlags, SIZE_T dwBytes)
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = ctypes.c_void_p

# GlobalLock: LPVOID GlobalLock(HGLOBAL hMem)
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p

# GlobalUnlock: BOOL GlobalUnlock(HGLOBAL hMem)
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.GlobalUnlock.restype = wintypes.BOOL

# SetClipboardData: HANDLE SetClipboardData(UINT uFormat, HANDLE hMem)
user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p

# OpenClipboard: BOOL OpenClipboard(HWND hWndNewOwner)
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL

# EmptyClipboard: BOOL EmptyClipboard()
user32.EmptyClipboard.argtypes = []
user32.EmptyClipboard.restype = wintypes.BOOL

# CloseClipboard: BOOL CloseClipboard()
user32.CloseClipboard.argtypes = []
user32.CloseClipboard.restype = wintypes.BOOL

# GetWindowThreadProcessId: DWORD GetWindowThreadProcessId(HWND, LPDWORD)
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD

# AttachThreadInput: BOOL AttachThreadInput(DWORD, DWORD, BOOL)
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL

# GetCurrentThreadId: DWORD GetCurrentThreadId()
kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype = wintypes.DWORD

_saved_hwnd: int | None = None
_saved_hwnd_thread: int | None = None


def save_frontmost_app():
    """Save the currently focused window handle and its thread before recording starts."""
    global _saved_hwnd, _saved_hwnd_thread
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return
        thread_id = user32.GetWindowThreadProcessId(hwnd, None)
        my_thread = kernel32.GetCurrentThreadId()

        # Attach to the foreground thread so GetFocus() returns the actual
        # focused child control (important for Electron/VS Code apps)
        attached = False
        if thread_id and thread_id != my_thread:
            attached = user32.AttachThreadInput(my_thread, thread_id, True)
        try:
            focused = user32.GetFocus()
            _saved_hwnd = focused if focused else hwnd
            _saved_hwnd_thread = thread_id
        finally:
            if attached:
                user32.AttachThreadInput(my_thread, thread_id, False)
    except Exception:
        pass


def _copy_to_clipboard(text: str):
    """Copy text to the Windows clipboard using Win32 API."""
    # Encode as UTF-16LE with null terminator
    data = text.encode("utf-16-le") + b"\x00\x00"
    
    if not user32.OpenClipboard(None):
        raise OSError("Cannot open clipboard")
    try:
        user32.EmptyClipboard()
        h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not h_mem:
            raise OSError("GlobalAlloc failed")
        p_mem = kernel32.GlobalLock(h_mem)
        if not p_mem:
            raise OSError("GlobalLock failed")
        ctypes.memmove(p_mem, data, len(data))
        kernel32.GlobalUnlock(h_mem)
        user32.SetClipboardData(CF_UNICODETEXT, h_mem)
    finally:
        user32.CloseClipboard()


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]

class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]

class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]

class _INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [
            ("mi", _MOUSEINPUT),
            ("ki", _KEYBDINPUT),
            ("hi", _HARDWAREINPUT),
        ]
    _fields_ = [
        ("type", wintypes.DWORD),
        ("_input", _U),
    ]

_INPUT_KEYBOARD = 1
_KEYEVENTF_UNICODE = 0x0004
_SZ_INPUT = ctypes.sizeof(_INPUT)


def _make_vk_input(vk, flags=0) -> _INPUT:
    inp = _INPUT()
    inp.type = _INPUT_KEYBOARD
    inp._input.ki.wVk = vk
    inp._input.ki.dwFlags = flags
    return inp


def _simulate_ctrl_v():
    """Simulate Ctrl+V using SendInput (works for standard Win32 apps)."""
    inputs = (_INPUT * 4)(
        _make_vk_input(VK_CONTROL),
        _make_vk_input(VK_V),
        _make_vk_input(VK_V, KEYEVENTF_KEYUP),
        _make_vk_input(VK_CONTROL, KEYEVENTF_KEYUP),
    )
    user32.SendInput(4, ctypes.byref(inputs), _SZ_INPUT)


def _simulate_unicode_text(text: str):
    """Type text character-by-character using KEYEVENTF_UNICODE.

    Works for Electron/Chrome apps where Ctrl+V may not reach the focused
    text input due to Chrome's internal focus management.
    """
    events = []
    for ch in text:
        scan = ord(ch)
        down = _INPUT()
        down.type = _INPUT_KEYBOARD
        down._input.ki.wVk = 0
        down._input.ki.wScan = scan
        down._input.ki.dwFlags = _KEYEVENTF_UNICODE
        events.append(down)

        up = _INPUT()
        up.type = _INPUT_KEYBOARD
        up._input.ki.wVk = 0
        up._input.ki.wScan = scan
        up._input.ki.dwFlags = _KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
        events.append(up)

    arr = (_INPUT * len(events))(*events)
    user32.SendInput(len(events), ctypes.byref(arr), _SZ_INPUT)


def _force_foreground(hwnd: int, target_thread: int):
    """Bring hwnd to foreground using AttachThreadInput trick.

    Windows restricts SetForegroundWindow to processes that already own the
    foreground. By attaching our input queue to the target window's thread,
    we bypass this restriction.
    """
    my_thread = kernel32.GetCurrentThreadId()
    attached = False
    if target_thread and target_thread != my_thread:
        attached = user32.AttachThreadInput(my_thread, target_thread, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)  # ensure the specific child control gets focus
    finally:
        if attached:
            user32.AttachThreadInput(my_thread, target_thread, False)


_ELECTRON_CLASSES = {"Chrome_WidgetWin_1", "Chrome_RenderWidgetHostHWND"}


def _get_window_class(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def paste_text(text: str):
    """Copy text to clipboard and paste into the previously active window."""
    global _saved_hwnd, _saved_hwnd_thread

    if not _saved_hwnd:
        return

    win_class = _get_window_class(_saved_hwnd)
    is_electron = win_class in _ELECTRON_CLASSES

    # Always copy to clipboard (fallback for manual paste)
    _copy_to_clipboard(text)

    # Restore focus
    try:
        _force_foreground(_saved_hwnd, _saved_hwnd_thread or 0)
        time.sleep(0.25)
    except Exception:
        pass

    if is_electron:
        # Electron/Chrome apps: type text directly via Unicode events,
        # bypassing Chrome's internal focus management
        print("[paste] using unicode input")
        _simulate_unicode_text(text)
    else:
        # Standard Win32 apps: Ctrl+V is reliable
        print("[paste] using Ctrl+V")
        _simulate_ctrl_v()

    _saved_hwnd = None
    _saved_hwnd_thread = None
