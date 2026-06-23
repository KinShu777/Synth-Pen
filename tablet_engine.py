# tablet_engine.py
from PySide6.QtWidgets import QWidget, QHBoxLayout
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import Qt
from sidebar_widget import ControlSidebar
from canvas_widget import PerformanceCanvas


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Studio Space Synth Workspace Panel")
        self.resize(880, 620)  # Slightly taller to comfortably clear the new piano display keys
        self.setFocusPolicy(Qt.StrongFocus)

        self.master_layout = QHBoxLayout(self)
        self.master_layout.setContentsMargins(0, 0, 0, 0)
        self.master_layout.setSpacing(0)

        self.sidebar = ControlSidebar(audio_engine=self.audio, main_window=self)
        self.canvas = PerformanceCanvas(audio_engine=self.audio, main_window=self)

        self.master_layout.addWidget(self.sidebar)
        self.master_layout.addWidget(self.canvas)

        self.current_octave = 4

        # Absolute layout mapping of semitone step positions
        self.NOTE_SEMITONE_MAP = {
            Qt.Key_S: 0,  # C
            Qt.Key_E: 1,  # C#
            Qt.Key_D: 2,  # D
            Qt.Key_R: 3,  # D#
            Qt.Key_F: 4,  # E
            Qt.Key_G: 5,  # F
            Qt.Key_Y: 6,  # F#
            Qt.Key_H: 7,  # G
            Qt.Key_U: 8,  # G#
            Qt.Key_J: 9,  # A
            Qt.Key_I: 10,  # A#
            Qt.Key_K: 11,  # B
            Qt.Key_L: 12  # C High
        }

        # TRACK MULTIPLE ACTIVE KEYS SIMULTANEOUSLY
        self.active_keys = set()

    def keyPressEvent(self, event: QKeyEvent):
        if event.isAutoRepeat():
            return

        key = event.key()

        if key == Qt.Key_A:
            self.current_octave = max(1, self.current_octave - 1)
            self.canvas.update()
            return
        elif key == Qt.Key_Semicolon:
            self.current_octave = min(7, self.current_octave + 1)
            self.canvas.update()
            return

        if key in self.NOTE_SEMITONE_MAP:
            self.active_keys.add(key)
            self.update_keyboard_audio_engine()
            return

        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.isAutoRepeat():
            return

        key = event.key()

        if key in self.active_keys:
            self.active_keys.remove(key)
            self.update_keyboard_audio_engine()
            return

        super().keyReleaseEvent(event)

    def update_keyboard_audio_engine(self):
        """Translates current stack of held keys into frequencies and voice routing configurations."""
        if not self.active_keys:
            self.audio.kb_gate = False
            self.canvas.update()
            return

        # Sort currently held notes by their relative pitch values
        sorted_keys = sorted(list(self.active_keys), key=lambda k: self.NOTE_SEMITONE_MAP[k])

        # Extract base root note frequencies (lowest note currently pressed)
        root_key = sorted_keys[0]
        root_semitone = self.NOTE_SEMITONE_MAP[root_key]
        octave_multiplier = 2 ** (self.current_octave - 4)
        root_freq = 261.63 * octave_multiplier * (2 ** (root_semitone / 12.0))

        # Build dynamic interval multipliers list relative to the root note pitch
        dynamic_multipliers = [1.0, 1.0, 1.0, 1.0]
        for idx, key in enumerate(sorted_keys[:4]):  # Support up to 4 keys layered together
            semitone_diff = self.NOTE_SEMITONE_MAP[key] - root_semitone
            dynamic_multipliers[idx] = 2 ** (semitone_diff / 12.0)

        # Feed values directly into the active playback channel
        self.audio.kb_frequency = root_freq
        self.audio.kb_chord_multipliers = dynamic_multipliers
        self.audio.kb_osc_count = len(sorted_keys)
        self.audio.kb_gate = True

        self.canvas.update()