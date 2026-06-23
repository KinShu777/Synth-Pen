from PySide6.QtWidgets import QWidget, QLineEdit, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Multi-Oscillator Customizable PenSynth")
        self.resize(600, 460)

        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0

        # Master Vertical Layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setAlignment(Qt.AlignTop)

        # --- EQUATION FIELD ---
        self.label = QLabel("Enter Wave Equation:")
        self.label.setStyleSheet("color: #6e738c; font-family: Consolas; font-size: 12px; margin-top: 5px;")
        self.main_layout.addWidget(self.label)

        self.input_field = QLineEdit(self)
        self.input_field.setText("np.sin(t)")
        self.input_field.setStyleSheet("""
            QLineEdit { background-color: #232630; color: #e6e6f5; border: 2px solid #282c37; 
                        border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 14px; }
            QLineEdit:focus { border: 2px solid #7856ff; }
        """)
        self.input_field.textChanged.connect(self.audio.set_formula)
        self.main_layout.addWidget(self.input_field)

        # --- OSCILLATOR TOGGLE BUTTONS ---
        self.osc_label = QLabel("Active Oscillators:")
        self.osc_label.setStyleSheet("color: #6e738c; font-family: Consolas; font-size: 12px; margin-top: 10px;")
        self.main_layout.addWidget(self.osc_label)

        self.button_layout = QHBoxLayout()
        self.buttons = []

        # Style guide for our control buttons
        btn_style = """
            QPushButton { background-color: #232630; color: #a0a5c0; border: 2px solid #282c37; 
                          border-radius: 6px; padding: 8px; font-family: Consolas; font-weight: bold; }
            QPushButton:hover { background-color: #2a2e3d; }
            QPushButton:checked { background-color: #7856ff; color: white; border: 2px solid #967bb6; }
        """

        for i in range(1, 5):
            btn = QPushButton(f"{i} Note" if i == 1 else f"{i} Notes", self)
            btn.setCheckable(True)
            btn.setStyleSheet(btn_style)
            if i == 4:
                btn.setChecked(True)  # Start with full chord active

            btn.clicked.connect(lambda checked, count=i: self.change_osc_mode(count))
            self.button_layout.addWidget(btn)
            self.buttons.append(btn)

        self.main_layout.addLayout(self.button_layout)
        self.setAttribute(Qt.WA_AcceptTouchEvents, False)

    def change_osc_mode(self, active_count):
        """Unchecks other buttons, highlights the selected button, and updates the engine."""
        for idx, btn in enumerate(self.buttons):
            btn.setChecked((idx + 1) == active_count)
        self.audio.set_osc_count(active_count)
        self.update()

    def tabletEvent(self, event: QTabletEvent):
        # 1. VOLUME
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        # 2. PITCH
        current_y = event.y()
        self._live_y = current_y
        normalized_y = max(0.0, min(current_y / self.height(), 1.0))
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        target_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))
        self.audio.set_frequency(target_frequency)

        # 3. PANNING
        current_x = event.x()
        self._live_x = current_x
        normalized_x = max(0.0, min(current_x / self.width(), 1.0))
        target_pan = (normalized_x * 2.0) - 1.0
        self.audio.set_panning(target_pan)

        self.update()
        event.accept()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(15, 18, 24))
        w, h = self.width(), self.height()

        # Crossing laser paths tracking pen tip
        p.setPen(QColor(120, 86, 255, 100))
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # Readout text overlays
        p.setFont(QFont("Consolas", 15, QFont.Bold))
        p.setPen(QColor(230, 230, 245))
        p.drawText(40, h - 130, w, 25, Qt.AlignLeft, f"Pitch: {round(self.audio.frequency, 1)} Hz")
        p.drawText(40, h - 105, w, 25, Qt.AlignLeft, f"Volume: {self._pressure_pct}%")
        p.drawText(40, h - 80, w, 25, Qt.AlignLeft, f"Active Layer Stack: {self.audio.osc_count} Engine(s)")