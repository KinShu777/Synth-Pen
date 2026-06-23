# tablet_engine.py
from PySide6.QtWidgets import QWidget, QHBoxLayout
from sidebar_widget import ControlSidebar
from canvas_widget import PerformanceCanvas

class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Studio Space Synth Workspace Panel")
        self.resize(880, 540) 

        # Establish global horizonal layout bridge
        self.master_layout = QHBoxLayout(self)
        self.master_layout.setContentsMargins(0, 0, 0, 0)
        self.master_layout.setSpacing(0)

        # Initialize our two specialized modular layout widgets
        self.sidebar = ControlSidebar(audio_engine=self.audio, main_window=self)
        self.canvas = PerformanceCanvas(audio_engine=self.audio, main_window=self)

        # Add them side-by-side cleanly into the layout viewport framework
        self.master_layout.addWidget(self.sidebar)
        self.master_layout.addWidget(self.canvas)