from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Continuous Y-Pitch PenSynth")
        self.resize(520, 340)

        # Tracking variables for UI display
        self._pressure_pct = 0.0
        self._live_y = 0.0

        self.setAttribute(Qt.WA_AcceptTouchEvents, False)

    def tabletEvent(self, event: QTabletEvent):
        # 1. HANDLE PRESSURE (VOLUME)
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        # 2. HANDLE Y-AXIS POSITION (PITCH)
        # event.y() gives pixels from 0 (top) to self.height() (bottom)
        current_y = event.y()
        self._live_y = current_y
        window_height = self.height()

        # Normalize Y between 0.0 (top) and 1.0 (bottom)
        normalized_y = max(0.0, min(current_y / window_height, 1.0))

        # Map to an audible frequency scale (Inverting so top is high pitch, bottom is low)
        MIN_FREQ = 220.0  # Low A note
        MAX_FREQ = 880.0  # High A note (two octaves up)

        # Linear mapping formula
        target_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))

        # Push the live frequency directly to the audio engine!
        self.audio.set_frequency(target_frequency)

        self.update()  # Request a visual repaint
        event.accept()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(15, 18, 24))
        w, h = self.width(), self.height()

        # UI Bar Track
        p.setBrush(QColor(40, 44, 55))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(40, h // 2 - 18, w - 80, 36, 8, 8)

        # Dynamic Volume Bar Fill
        fill_w = int((w - 80) * (self.audio.volume))
        if fill_w > 0:
            p.setBrush(QColor(120, 86, 255))
            p.drawRoundedRect(40, h // 2 - 18, fill_w, 36, 8, 8)

        # Draw a subtle horizontal line tracking the exact height of the pen tip
        p.setPen(QColor(255, 72, 120, 150))  # Translucent pink
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        # Main Data Readouts
        p.setFont(QFont("Consolas", 22, QFont.Bold))
        p.setPen(QColor(230, 230, 245))
        p.drawText(0, 40, w, 40, Qt.AlignHCenter, f"Pitch: {round(self.audio.frequency, 1)} Hz")
        p.drawText(0, 80, w, 40, Qt.AlignHCenter, f"Volume: {self._pressure_pct}%")

        p.setFont(QFont("Consolas", 10))
        p.setPen(QColor(100, 105, 130))
        p.drawText(0, h - 30, w, 20, Qt.AlignHCenter, "Move Pen UP/DOWN to slide pitch | Press to play")