# canvas_widget.py
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt
import scale_utils


class PerformanceCanvas(QWidget):
    def __init__(self, audio_engine, main_window):
        super().__init__()
        self.audio = audio_engine
        self.main_window = main_window
        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0
        self.note_names = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"]

        # Virtual piano geometry arrays
        self.white_keys_mappings = [
            (Qt.Key_S, "C"), (Qt.Key_D, "D"), (Qt.Key_F, "E"),
            (Qt.Key_G, "F"), (Qt.Key_H, "G"), (Qt.Key_J, "A"),
            (Qt.Key_K, "B"), (Qt.Key_L, "C")
        ]
        self.black_keys_mappings = [
            (Qt.Key_E, "C#", 0), (Qt.Key_R, "D#", 1),
            (Qt.Key_Y, "F#", 3), (Qt.Key_U, "G#", 4), (Qt.Key_I, "A#", 5)
        ]

    def tabletEvent(self, event: QTabletEvent):
        # Prevent pen coordinates from corrupting tracking metrics while hovering low over piano display keys
        canvas_playable_height = self.height() - 70

        if event.type() in [QTabletEvent.TabletPress, QTabletEvent.TabletMove]:
            raw_pressure = event.pressure()
            if raw_pressure > 0.01 and event.y() < canvas_playable_height:
                self.audio.pen_gate = True
                clamped_vol = max(0.0, min(raw_pressure / 0.8, 1.0))
                self.audio.pen_volume = clamped_vol
                self._pressure_pct = round(clamped_vol * 100, 1)
            else:
                self.audio.pen_gate = False
                self.audio.pen_volume = 0.0
                self._pressure_pct = 0.0
        else:
            self.audio.pen_gate = False
            self.audio.pen_volume = 0.0
            self._pressure_pct = 0.0

        current_y = max(0.0, min(event.y(), canvas_playable_height))
        self._live_y = current_y
        normalized_y = current_y / canvas_playable_height

        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        raw_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))

        active_scale = self.main_window.sidebar.scale_menu.currentText()
        quantized_frequency = scale_utils.snap_frequency_to_scale(raw_frequency, active_scale)
        self.audio.pen_frequency = quantized_frequency

        current_x = event.x()
        self._live_x = current_x
        self.audio.pen_panning = (max(0.0, min(current_x / self.width(), 1.0)) * 2.0) - 1.0

        self.update()
        self.main_window.sidebar.v_bar.update()
        event.accept()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Split drawing zone geometry limits
        piano_y_start = h - 70
        p.fillRect(0, 0, w, piano_y_start, QColor(12, 14, 18))

        # DRAW MUSICAL SCALE SPACE BOUNDARIES
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        active_scale_name = self.main_window.sidebar.scale_menu.currentText()
        scale_intervals = scale_utils.SCALES.get(active_scale_name)
        total_semitones = 36
        lane_height = piano_y_start / total_semitones

        for semitone in range(total_semitones + 1):
            freq = 220.0 * (2 ** (semitone / 12.0))
            norm_y = 1.0 - ((freq - MIN_FREQ) / (MAX_FREQ - MIN_FREQ))
            y_pos = int(norm_y * piano_y_start)
            note_idx = semitone % 12
            is_in_scale = (scale_intervals is None) or (note_idx in scale_intervals)

            if is_in_scale:
                p.setPen(QColor(120, 86, 255, 30))
                p.drawLine(0, y_pos, w, y_pos)
                p.fillRect(0, y_pos, w, int(lane_height * 0.4), QColor(120, 86, 255, 6))
                p.setPen(QColor(140, 145, 180, 100))
                p.drawText(12, y_pos - 4, f"{self.note_names[note_idx]}")

        # RETICLE TARGET LINES
        if self.audio.pen_gate:
            p.setPen(QColor(120, 86, 255, 70))
            p.drawLine(int(self._live_x), 0, int(self._live_x), piano_y_start)
            p.drawLine(0, int(self._live_y), w, int(self._live_y))
            p.setBrush(QColor(255, 72, 120))
            p.setPen(Qt.NoPen)
            p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # HEADS UP HUD LAYER
        p.setFont(QFont("Consolas", 10, QFont.Bold))
        p.setPen(QColor(150, 155, 180))
        p.drawText(25, 30, f"PEN FREQUENCY: {round(self.audio.pen_frequency, 1)} Hz")
        p.drawText(25, 48,
                   f"KEYBOARD ENGINE ACTIVE NOTES: {len(self.main_window.active_keys)} [OCTAVE C{self.main_window.current_octave}]")

        # ============================================================================
        # VISUAL VIRTUAL KEYBOARD PANEL LAYOUT OVERLAY
        # ============================================================================
        p.fillRect(0, piano_y_start, w, 70, QColor(22, 24, 33))
        p.setPen(QColor(38, 42, 58))
        p.drawLine(0, piano_y_start, w, piano_y_start)

        total_white_keys = len(self.white_keys_mappings)
        kw = w / total_white_keys  # Dynamic scale width of white piano keys

        # Render White Piano Keys
        for idx, (key_code, label) in enumerate(self.white_keys_mappings):
            kx = idx * kw
            is_active = key_code in self.main_window.active_keys

            # Active white keys glow violet, idle white keys look crisp dark slate grey
            p.fillRect(int(kx) + 1, piano_y_start + 2, int(kw) - 2, 66,
                       QColor(120, 86, 255, 200) if is_active else QColor(32, 35, 48))
            p.setPen(QColor(120, 125, 160, 200) if is_active else QColor(70, 75, 100))
            p.drawText(int(kx) + 12, h - 12, label)

        # Render Black Piano Keys
        bkw = kw * 0.6  # Black keys are slightly narrower than white keys
        bkh = 40  # Black keys extend part-way down
        for key_code, label, white_idx in self.black_keys_mappings:
            # Anchor black key position directly to straddle white key borders
            kx = (white_idx * kw) + (kw - (bkw / 2))
            is_active = key_code in self.main_window.active_keys

            p.fillRect(int(kx), piano_y_start + 2, int(bkw), bkh,
                       QColor(255, 72, 120, 220) if is_active else QColor(14, 16, 22))
            p.setPen(QColor(255, 255, 255) if is_active else QColor(80, 85, 105))
            p.setFont(QFont("Consolas", 8))
            p.drawText(int(kx) + 4, piano_y_start + 18, label)