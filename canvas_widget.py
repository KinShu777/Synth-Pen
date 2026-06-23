# canvas_widget.py
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt
import numpy as np
import scale_utils


class PerformanceCanvas(QWidget):
    def __init__(self, audio_engine, main_window):
        super().__init__()
        self.audio = audio_engine
        self.main_window = main_window

        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0

        # Note names for mapping display lines across octaves (Base A=440)
        self.note_names = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"]

    def tabletEvent(self, event: QTabletEvent):
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        current_y = event.y()
        self._live_y = current_y
        normalized_y = max(0.0, min(current_y / self.height(), 1.0))

        # Consistent bounds matching our visual grid generation parameters (3 octaves)
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        raw_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))

        active_scale = self.main_window.sidebar.scale_menu.currentText()
        quantized_frequency = scale_utils.snap_frequency_to_scale(raw_frequency, active_scale)
        self.audio.set_frequency(quantized_frequency)

        current_x = event.x()
        self._live_x = current_x
        normalized_x = max(0.0, min(current_x / self.width(), 1.0))
        target_pan = (normalized_x * 2.0) - 1.0
        self.audio.set_panning(target_pan)

        self.update()
        self.main_window.sidebar.v_bar.update()
        event.accept()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(12, 14, 18))

        # ============================================================================
        # DYNAMIC BACKGROUND SCALE GRID GENERATION
        # ============================================================================
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        active_scale_name = self.main_window.sidebar.scale_menu.currentText()
        scale_intervals = scale_utils.SCALES.get(active_scale_name)

        # Map out 3 full octaves from 220Hz (A3) to 880Hz (A5) -> 37 total semitones
        total_semitones = 36
        lane_height = h / total_semitones

        p.setFont(QFont("Consolas", 8, QFont.Bold))

        for semitone in range(total_semitones + 1):
            # Calculate geometric position of each musical frequency step
            freq = 220.0 * (2 ** (semitone / 12.0))
            norm_y = 1.0 - ((freq - MIN_FREQ) / (MAX_FREQ - MIN_FREQ))
            y_pos = int(norm_y * h)

            # Determine note index name relative to A reference root
            note_idx = semitone % 12
            note_name = self.note_names[note_idx]

            # Check if this particular note step fits inside the active scale dropdown selection
            is_in_scale = (scale_intervals is None) or (note_idx in scale_intervals)

            if is_in_scale:
                # Active/Unlocked Note: Draw glowing guide lanes and soft purple text labels
                p.setPen(QColor(120, 86, 255, 35))  # Low opacity violet grid divider line
                p.drawLine(0, y_pos, w, y_pos)

                # Highlight active zones slightly with an extra horizontal background strip shading
                p.fillRect(0, y_pos, w, int(lane_height * 0.4), QColor(120, 86, 255, 8))

                p.setPen(QColor(140, 145, 180, 120))
                p.drawText(10, y_pos - 4, f"{note_name}")
            else:
                # Locked Out/Bypassed Note: Draw very faint grey indicator lines without names
                p.setPen(QColor(40, 45, 55, 40))
                p.drawLine(0, y_pos, w, y_pos)

        # ============================================================================
        # CROSSHAIR AND HUD TRACKING CONTROLS
        # ============================================================================
        p.setPen(QColor(120, 86, 255, 70))
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        p.setFont(QFont("Consolas", 11, QFont.Bold))
        p.setPen(QColor(180, 185, 210))
        active_preset = self.main_window.sidebar.instrument_menu.currentText()
        p.drawText(25, 35, f"PRESET PROFILE: {active_preset}")
        p.drawText(25, 55, f"CHORD SPECTRUM: {round(self.audio.frequency, 1)} Hz")