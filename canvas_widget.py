# canvas_widget.py
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt
import scale_utils


class PerformanceCanvas(QWidget):
    def __init__(self, audio_engine, main_window):
        super().__init__()
        self.audio = audio_engine
        self.main_window = main_window  # Keeps a reference handle back to your master app configuration variables

        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0

    def tabletEvent(self, event: QTabletEvent):
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        # Calculate continuous, unquantized target frequency
        current_y = event.y()
        self._live_y = current_y
        normalized_y = max(0.0, min(current_y / self.height(), 1.0))
        MIN_FREQ, MAX_FREQ = 110.0, 880.0
        raw_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))

        # Pull the active scale choice selected in the sidebar panel dropdown menu and quantize!
        active_scale = self.main_window.sidebar.scale_menu.currentText()
        quantized_frequency = scale_utils.snap_frequency_to_scale(raw_frequency, active_scale)
        self.audio.set_frequency(quantized_frequency)

        current_x = event.x()
        self._live_x = current_x
        normalized_x = max(0.0, min(current_x / self.width(), 1.0))
        target_pan = (normalized_x * 2.0) - 1.0
        self.audio.set_panning(target_pan)

        self.update()
        self.main_window.sidebar.v_bar.update()  # Update the sidebar level meter dynamically
        event.accept()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(12, 14, 18))

        # Dynamic tracking reticle paths
        p.setPen(QColor(120, 86, 255, 60))
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # Performance overlay metrics text blocks
        p.setFont(QFont("Consolas", 12, QFont.Bold))
        p.setPen(QColor(180, 185, 210))
        active_preset = self.main_window.sidebar.instrument_menu.currentText()
        p.drawText(25, 35, f"PRESET PROFILE: {active_preset}")
        p.drawText(25, 55, f"CHORD SPECTRUM: {round(self.audio.frequency, 1)} Hz")