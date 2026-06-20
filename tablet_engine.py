from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("3D Spatial Stereo PenSynth")
        self.resize(520, 340)

        self._pressure_pct = 0.0
        self._live_x = 0.0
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
        current_y = event.y()
        self._live_y = current_y
        normalized_y = max(0.0, min(current_y / self.height(), 1.0))
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        target_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))
        self.audio.set_frequency(target_frequency)

        # 3. HANDLE X-AXIS POSITION (STEREO PANNING)
        current_x = event.x()
        self._live_x = current_x
        # Normalize X between 0.0 (left edge) and 1.0 (right edge)
        normalized_x = max(0.0, min(current_x / self.width(), 1.0))

        # Map 0.0 -> 1.0 range over to a panning scale of -1.0 -> 1.0
        target_pan = (normalized_x * 2.0) - 1.0
        self.audio.set_panning(target_pan)

        self.update()
        event.accept()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(15, 18, 24))
        w, h = self.width(), self.height()

        # Visual Reticle: Draw crossing laser lines indicating where the pen tip is resting
        p.setPen(QColor(120, 86, 255, 100))  # Translucent Violet
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)  # Vertical X track
        p.drawLine(0, int(self._live_y), w, int(self._live_y))  # Horizontal Y track

        # Draw a physical crosshair center point
        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # Text Readouts
        p.setFont(QFont("Consolas", 18, QFont.Bold))
        p.setPen(QColor(230, 230, 245))
        p.drawText(40, 40, w, 30, Qt.AlignLeft, f"Pitch: {round(self.audio.frequency, 1)} Hz")
        p.drawText(40, 70, w, 30, Qt.AlignLeft, f"Volume: {self._pressure_pct}%")

        # Create a clean string layout for Left/Center/Right pan status
        pan_text = "Center" if abs(
            self.audio.panning) < 0.1 else f"{int(self.audio.panning * 100)}% Right" if self.audio.panning > 0 else f"{int(abs(self.audio.panning) * 100)}% Left"
        p.drawText(40, 100, w, 30, Qt.AlignLeft, f"Panning: {pan_text}")

        p.setFont(QFont("Consolas", 10))
        p.setPen(QColor(100, 105, 130))
        p.drawText(0, h - 30, w, 20, Qt.AlignHCenter,
                   "X = Panning (Left/Right) | Y = Pitch (Up/Down) | Pressure = Volume")