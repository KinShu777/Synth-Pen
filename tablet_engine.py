from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine  # Store reference to our modular audio engine
        self.setWindowTitle("Modular PenSynth V1.0")
        self.resize(520, 340)
        self._pressure_pct = 0.0

        self.setAttribute(Qt.WA_AcceptTouchEvents, False)

    def tabletEvent(self, event: QTabletEvent):
        raw_pressure = event.pressure()

        # Apply saturation rule (100% volume at 80% pressure force)
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))

        # PUSH data seamlessly into our audio module!
        self.audio.set_volume(clamped_volume)

        # Update UI visual states
        self._pressure_pct = round(clamped_volume * 100, 1)
        self.update()
        event.accept()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(15, 18, 24))
        w, h = self.width(), self.height()

        # Track UI Bar
        p.setBrush(QColor(40, 44, 55))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(40, h // 2 - 18, w - 80, 36, 8, 8)

        # Active Fill UI Bar
        fill_w = int((w - 80) * (self.audio.volume))
        if fill_w > 0:
            p.setBrush(QColor(255, 72, 120) if self.audio.volume > 0.8 else QColor(120, 86, 255))
            p.drawRoundedRect(40, h // 2 - 18, fill_w, 36, 8, 8)

        # Labels
        p.setFont(QFont("Consolas", 24, QFont.Bold))
        p.setPen(QColor(230, 230, 245))
        p.drawText(0, h // 2 - 60, w, 40, Qt.AlignHCenter, f"Synth Volume: {self._pressure_pct}%")