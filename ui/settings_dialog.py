"""Settings dialog for configuring SFlow hotkeys."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QFrame, QStackedWidget, QWidget,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

import core.hotkey_config as hotkey_config

_STYLE = """
QDialog {
    background-color: #111114;
    color: #e8e8f0;
    border-radius: 14px;
}

QLabel {
    color: #c8c8d8;
    font-size: 13px;
}

QLabel#title {
    color: #ffffff;
    font-size: 16px;
    font-weight: 700;
}

QLabel#section {
    color: #7878a0;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}

QLabel#desc {
    color: #6868a0;
    font-size: 11px;
}

QComboBox {
    background-color: #1e1e2a;
    color: #e0e0f0;
    border: 1px solid #2e2e44;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
    min-height: 20px;
}

QComboBox:hover {
    border: 1px solid #5050aa;
    background-color: #23233a;
}

QComboBox:focus {
    border: 1px solid #6060cc;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #7070b0;
    margin-right: 6px;
}

QComboBox QAbstractItemView {
    background-color: #1a1a26;
    color: #e0e0f0;
    border: 1px solid #3a3a5a;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #3232aa;
    outline: none;
}

QPushButton#save_btn {
    background-color: #4444cc;
    color: #ffffff;
    border: none;
    border-radius: 9px;
    padding: 10px 24px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton#save_btn:hover {
    background-color: #5555dd;
}

QPushButton#save_btn:pressed {
    background-color: #3333bb;
}

QPushButton#cancel_btn {
    background-color: #1e1e2e;
    color: #8888b0;
    border: 1px solid #2a2a40;
    border-radius: 9px;
    padding: 10px 24px;
    font-size: 13px;
}

QPushButton#cancel_btn:hover {
    background-color: #25253a;
    color: #aaaacc;
}

QFrame#divider {
    background-color: #1e1e30;
    max-height: 1px;
}
"""

_MODE_LABELS = [
    ("Doble-tap",      "double_tap"),
    ("Mantener teclas", "hold"),
]

_KEYS = list(hotkey_config.AVAILABLE_KEYS.items())  # [(id, label), ...]


def _key_items():
    """Return list of (display_label, key_id) for ComboBox population."""
    return [(label, kid) for kid, label in _KEYS]


class SettingsDialog(QDialog):
    """Modal dialog to configure hotkeys. Emits `settings_saved` after persisting."""

    settings_saved = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SFlow — Configurar Hotkeys")
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(380)
        self.setStyleSheet(_STYLE)

        self._config = hotkey_config.load()
        self._drag_pos = None

        self._build_ui()
        self._load_into_ui()

    # ── UI construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame(self)
        card.setObjectName("card")
        card.setStyleSheet("""
            QFrame#card {
                background-color: #111114;
                border-radius: 14px;
                border: 1px solid #222230;
            }
        """)
        outer.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(18)

        # ── Title
        title = QLabel("⌨  Hotkeys")
        title.setObjectName("title")
        lay.addWidget(title)

        subtitle = QLabel("Elige cómo quieres activar la grabación.")
        subtitle.setObjectName("desc")
        lay.addWidget(subtitle)

        divider = QFrame()
        divider.setObjectName("divider")
        lay.addWidget(divider)

        # ── Mode selector
        mode_label = QLabel("MODO")
        mode_label.setObjectName("section")
        lay.addWidget(mode_label)

        self._mode_combo = QComboBox()
        for label, _ in _MODE_LABELS:
            self._mode_combo.addItem(label)
        lay.addWidget(self._mode_combo)

        # ── Stacked panels (one per mode)
        self._stack = QStackedWidget()
        lay.addWidget(self._stack)

        self._stack.addWidget(self._build_double_tap_panel())
        self._stack.addWidget(self._build_hold_panel())

        self._mode_combo.currentIndexChanged.connect(self._stack.setCurrentIndex)

        divider2 = QFrame()
        divider2.setObjectName("divider")
        lay.addWidget(divider2)

        # ── Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel = QPushButton("Cancelar")
        cancel.setObjectName("cancel_btn")
        cancel.clicked.connect(self.reject)

        save = QPushButton("Guardar")
        save.setObjectName("save_btn")
        save.setDefault(True)
        save.clicked.connect(self._save)

        btn_row.addWidget(cancel)
        btn_row.addStretch()
        btn_row.addWidget(save)
        lay.addLayout(btn_row)

    def _build_double_tap_panel(self) -> QWidget:
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lbl = QLabel("Tecla para doble-tap")
        lay.addWidget(lbl)

        self._dt_key_combo = QComboBox()
        for display, kid in _key_items():
            self._dt_key_combo.addItem(display, kid)
        lay.addWidget(self._dt_key_combo)

        hint = QLabel("Golpea la tecla dos veces para iniciar · una vez para detener.")
        hint.setObjectName("desc")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        return panel

    def _build_hold_panel(self) -> QWidget:
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lbl = QLabel("Teclas a mantener presionadas")
        lay.addWidget(lbl)

        row = QHBoxLayout()
        row.setSpacing(10)

        self._h_key1_combo = QComboBox()
        self._h_key2_combo = QComboBox()
        for display, kid in _key_items():
            self._h_key1_combo.addItem(display, kid)
            self._h_key2_combo.addItem(display, kid)

        plus = QLabel("+")
        plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
        plus.setStyleSheet("color: #5555aa; font-size: 18px; font-weight: bold;")

        row.addWidget(self._h_key1_combo)
        row.addWidget(plus)
        row.addWidget(self._h_key2_combo)
        lay.addLayout(row)

        hint = QLabel("Mantén ambas teclas para grabar · suéltalas para detener.")
        hint.setObjectName("desc")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        return panel

    # ── Data binding ─────────────────────────────────────────────────────────

    def _load_into_ui(self):
        cfg = self._config

        # Mode
        mode_ids = [m for _, m in _MODE_LABELS]
        idx = mode_ids.index(cfg["mode"]) if cfg["mode"] in mode_ids else 0
        self._mode_combo.setCurrentIndex(idx)
        self._stack.setCurrentIndex(idx)

        # Double-tap key
        self._set_combo_by_data(self._dt_key_combo, cfg["double_tap_key"])

        # Hold keys
        self._set_combo_by_data(self._h_key1_combo, cfg["hold_key1"])
        self._set_combo_by_data(self._h_key2_combo, cfg["hold_key2"])

    @staticmethod
    def _set_combo_by_data(combo: QComboBox, data_value: str):
        for i in range(combo.count()):
            if combo.itemData(i) == data_value:
                combo.setCurrentIndex(i)
                return

    # ── Save ─────────────────────────────────────────────────────────────────

    def _save(self):
        mode_idx = self._mode_combo.currentIndex()
        mode = _MODE_LABELS[mode_idx][1]

        config = {
            "mode":           mode,
            "double_tap_key": self._dt_key_combo.currentData(),
            "hold_key1":      self._h_key1_combo.currentData(),
            "hold_key2":      self._h_key2_combo.currentData(),
        }

        hotkey_config.save(config)
        self.settings_saved.emit(config)
        self.accept()

    # ── Drag to move ─────────────────────────────────────────────────────────

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
