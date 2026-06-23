# sidebar_widget.py
import json
import os
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QLineEdit, QPushButton, QCheckBox, \
    QSlider, QWidget, QInputDialog
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtCore import Qt

PRESETS_FILE = "presets.json"

# Core factory defaults to fall back on if disk file is empty
FACTORY_PRESETS = {
    "Cosmic Sine (Smooth)": "np.sin(p)",
    "Retro Chiptune (Square)": "np.sign(np.sin(p))",
    "Neon Sawtune (Aggressive)": "np.arctan(np.tan(p / 2))",
    "Alien FM (Modulated)": "np.sin(p + np.sin(p_mod) * 4)",
    "Deep Cyber Drone": "np.sin(p) * np.cos(p_mod * 0.25)"
}


class ControlSidebar(QFrame):
    def __init__(self, audio_engine, main_window):
        super().__init__()
        self.audio = audio_engine
        self.main_window = main_window
        self.setObjectName("SidebarFrame")
        self.setFixedWidth(260)
        self.setStyleSheet("""
            QFrame#SidebarFrame { background-color: #1a1c24; border-right: 2px solid #232630; }
            QLabel { color: #8e93ac; font-family: Consolas; font-size: 11px; font-weight: bold; }
        """)

        # Load presets with automatic factory recovery fallback
        self.presets = self.load_presets()

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 20, 15, 20)
        self.layout.setAlignment(Qt.AlignTop)

        # 1. PRESET SELECTION DROP-DOWN
        self.layout.addWidget(QLabel("INSTRUMENT PRESET SELECTION:"))
        self.instrument_menu = QComboBox(self)
        self.instrument_menu.addItems(list(self.presets.keys()))
        self.instrument_menu.addItem("➕ Add Custom Formula...")
        self.instrument_menu.setStyleSheet(
            "QComboBox { background-color: #232630; color: #e6e6f5; border: 2px solid #282c37; padding: 5px; font-family: Consolas; font-size: 11px; }")
        self.instrument_menu.currentIndexChanged.connect(self.handle_preset_change)
        self.layout.addWidget(self.instrument_menu)

        # CUSTOM FORMULA INPUT FIELD SETUP
        self.formula_label = QLabel("CUSTOM MATH FORMULA:")
        self.formula_label.hide()
        self.layout.addWidget(self.formula_label)
        self.input_field = QLineEdit(self)
        self.input_field.setStyleSheet(
            "QLineEdit { background-color: #12141a; color: #7856ff; padding: 5px; font-family: Consolas; font-size: 11px; border: 1px solid #282c37; }")
        self.input_field.textChanged.connect(self.audio.set_formula)
        self.input_field.hide()
        self.layout.addWidget(self.input_field)

        self.layout.addSpacing(10)

        # 2. SCALE QUANTIZATION DROP-DOWN
        self.layout.addWidget(QLabel("MUSICAL KEY SCALE LOCK:"))
        self.scale_menu = QComboBox(self)
        import scale_utils
        self.scale_menu.addItems(list(scale_utils.SCALES.keys()))
        self.scale_menu.setStyleSheet(
            "QComboBox { background-color: #232630; color: #e6e6f5; border: 2px solid #282c37; padding: 5px; font-family: Consolas; font-size: 11px; }")
        # CRITICAL: Triggers a full canvas grid refresh when user selects a different scale lock
        self.scale_menu.currentIndexChanged.connect(lambda: self.main_window.canvas.update())
        self.layout.addWidget(self.scale_menu)

        self.layout.addSpacing(10)

        # 3. HARMONIC VOICE CORES CONTROLLER BUTTONS
        self.layout.addWidget(QLabel("CHORD HARMONIC CORES:"))
        self.buttons = []
        btn_style = "QPushButton { background-color: #232630; color: #a0a5c0; border: 1px solid #282c37; border-radius: 4px; padding: 5px; font-family: Consolas; font-size: 10px; text-align: left; padding-left: 8px; } QPushButton:checked { background-color: #7856ff; color: white; }"
        for i in range(1, 5):
            btn = QPushButton(f" C-{i} Voice Chord Stacking" if i > 1 else f" C-1 Solo Note Core Tracking", self)
            btn.setCheckable(True)
            btn.setStyleSheet(btn_style)
            if i == 4: btn.setChecked(True)
            btn.clicked.connect(lambda checked, count=i: self.change_osc_mode(count))
            self.layout.addWidget(btn)
            self.buttons.append(btn)

        self.layout.addSpacing(10)

        # 4. SHOW NUMERIC OPTION CHECKBOX
        self.text_toggle = QCheckBox("Show Numeric % Readout", self)
        self.text_toggle.setChecked(True)
        self.text_toggle.setStyleSheet("QCheckBox { color: #a0a5c0; font-family: Consolas; font-size: 11px; }")
        self.text_toggle.stateChanged.connect(lambda: self.main_window.canvas.update())
        self.layout.addWidget(self.text_toggle)

        self.layout.addSpacing(10)

        # 5. MASTER VOLUME GAIN SLIDER CONTROL
        self.layout.addWidget(QLabel("MASTER GAIN LEVEL SLIDER:"))
        self.gain_slider = QSlider(Qt.Horizontal, self)
        self.gain_slider.setRange(0, 100)
        self.gain_slider.setValue(80)
        self.gain_slider.setStyleSheet(
            "QSlider::groove:horizontal { border: 1px solid #282c37; height: 5px; background: #232630; } QSlider::handle:horizontal { background: #7856ff; width: 12px; margin: -4px 0; border-radius: 6px; }")
        self.gain_slider.valueChanged.connect(lambda val: self.audio.set_master_gain(val / 100.0))
        self.layout.addWidget(self.gain_slider)

        # 6. VERTICAL PEN PRESSURE LEVEL MONITOR MODULE
        self.layout.addSpacing(10)
        self.layout.addWidget(QLabel("LIVE PEN PRESSURE MONITOR:"))
        self.v_bar = QWidget(self)
        self.v_bar.setFixedHeight(60)
        self.v_bar.paintEvent = self.paint_vertical_volume_bar
        self.layout.addWidget(self.v_bar)

    def load_presets(self):
        """Loads presets from file, generating factory backups cleanly if empty."""
        if os.path.exists(PRESETS_FILE):
            try:
                with open(PRESETS_FILE, "r") as f:
                    data = json.load(f)
                    if data:  # If file exists but is empty dict, fallback
                        return data
            except Exception:
                pass

        # If file is empty or broken, save factory setups immediately to repair it
        with open(PRESETS_FILE, "w") as f:
            json.dump(FACTORY_PRESETS, f, indent=4)
        return dict(FACTORY_PRESETS)

    def save_presets_to_disk(self):
        with open(PRESETS_FILE, "w") as f:
            json.dump(self.presets, f, indent=4)

    def change_osc_mode(self, active_count):
        for idx, btn in enumerate(self.buttons):
            btn.setChecked((idx + 1) == active_count)
        self.audio.set_osc_count(active_count)
        self.main_window.canvas.update()

    def handle_preset_change(self, index):
        current_text = self.instrument_menu.currentText()
        if current_text == "➕ Add Custom Formula...":
            name, ok = QInputDialog.getText(self, "New Instrument", "Enter Custom Instrument Label Title:")
            if ok and name.strip():
                self.formula_label.show()
                self.input_field.show()
                self.input_field.setText("np.sin(p)")
                self.presets[name] = "np.sin(p)"
                self.save_presets_to_disk()
                self.instrument_menu.insertItem(self.instrument_menu.count() - 1, name)
                self.instrument_menu.setCurrentText(name)
            else:
                self.instrument_menu.setCurrentIndex(0)
        else:
            self.formula_label.hide()
            self.input_field.hide()
            self.audio.set_formula(self.presets[current_text])
        self.main_window.canvas.update()

    def paint_vertical_volume_bar(self, event):
        p = QPainter(self.v_bar)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.v_bar.width(), self.v_bar.height()
        p.fillRect(0, 0, w, h, QColor(30, 33, 43))

        fill_h = int(h * self.audio.volume)
        if fill_h > 0:
            color = QColor(255, 72, 120) if self.audio.volume > 0.8 else QColor(120, 86, 255)
            p.fillRect(0, h - fill_h, w, fill_h, color)

        if self.text_toggle.isChecked():
            p.setFont(QFont("Consolas", 10, QFont.Bold))
            p.setPen(QColor(240, 240, 255))
            p.drawText(0, 0, w, h, Qt.AlignCenter, f"{int(self.main_window.canvas._pressure_pct)}%")