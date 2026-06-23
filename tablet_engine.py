from PySide6.QtWidgets import QWidget, QLineEdit, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QComboBox, \
    QFrame, QInputDialog, QSlider
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt
from presets import DEFAULT_PRESETS  # Import the isolated preset vault file


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Studio Space Synth Dashboard")
        self.resize(850, 540)

        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0

        # Load presets directly from external file context
        self.presets = dict(DEFAULT_PRESETS)

        self.master_layout = QHBoxLayout(self)
        self.master_layout.setContentsMargins(0, 0, 0, 0)
        self.master_layout.setSpacing(0)

        # ============================================================================
        # SIDEBAR PANEL
        # ============================================================================
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("SidebarFrame")
        self.sidebar.setFixedWidth(250)
        self.sidebar.setStyleSheet("""
            QFrame#SidebarFrame { background-color: #1a1c24; border-right: 2px solid #232630; }
            QLabel { color: #8e93ac; font-family: Consolas; font-size: 11px; font-weight: bold; }
        """)

        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(15, 20, 15, 20)
        self.sidebar_layout.setAlignment(Qt.AlignTop)

        # 1. DROP-DOWN PRESET SELECTOR
        self.sidebar_layout.addWidget(QLabel("INSTRUMENT PRESET CONFIG:"))
        self.instrument_menu = QComboBox(self)
        self.instrument_menu.addItems(list(self.presets.keys()))
        self.instrument_menu.addItem("➕ Add Custom Formula...")
        self.instrument_menu.setStyleSheet("""
            QComboBox { background-color: #232630; color: #e6e6f5; border: 2px solid #282c37; border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 11px; }
            QComboBox::drop-down { border: none; }
        """)
        self.instrument_menu.currentIndexChanged.connect(self.handle_instrument_switch)
        self.sidebar_layout.addWidget(self.instrument_menu)

        # 2. CUSTOM EQUATION EDITOR BOX (HIDDEN BY DEFAULT)
        self.formula_label = QLabel("CUSTOM MATH FORMULA:")
        self.formula_label.hide()
        self.sidebar_layout.addWidget(self.formula_label)

        self.input_field = QLineEdit(self)
        self.input_field.setText("np.sin(p)")
        self.input_field.setStyleSheet("""
            QLineEdit { background-color: #12141a; color: #7856ff; border: 2px solid #282c37; border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 11px; }
        """)
        self.input_field.textChanged.connect(self.audio.set_formula)
        self.input_field.hide()
        self.sidebar_layout.addWidget(self.input_field)

        self.sidebar_layout.addSpacing(15)

        # 3. CHORD CORES CONTROLLER BUTTONS
        self.sidebar_layout.addWidget(QLabel("CHORD HARMONICS CORES:"))
        self.button_layout = QVBoxLayout()
        self.button_layout.setSpacing(4)
        self.buttons = []
        btn_style = """
            QPushButton { background-color: #232630; color: #a0a5c0; border: 2px solid #282c37; border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 10px; font-weight: bold; text-align: left; padding-left: 8px; }
            QPushButton:checked { background-color: #7856ff; color: white; border: 2px solid #967bb6; }
        """
        for i in range(1, 5):
            lbl = " Solo Note" if i == 1 else f" {i}-Note Harmonic Chord"
            btn = QPushButton(f" C-{i} {lbl}", self)
            btn.setCheckable(True)
            btn.setStyleSheet(btn_style)
            if i == 4: btn.setChecked(True)
            btn.clicked.connect(lambda checked, count=i: self.change_osc_mode(count))
            self.button_layout.addWidget(btn)
            self.buttons.append(btn)
        self.sidebar_layout.addLayout(self.button_layout)

        self.sidebar_layout.addSpacing(15)

        # 4. SHOW NUMERIC CHECKBOX TOGGLE
        self.text_toggle = QCheckBox("Show Numeric % Readout", self)
        self.text_toggle.setChecked(True)
        self.text_toggle.setStyleSheet("""
            QCheckBox { color: #a0a5c0; font-family: Consolas; font-size: 11px; }
            QCheckBox::indicator { width: 14px; height: 14px; background-color: #232630; border: 2px solid #282c37; border-radius: 4px; }
            QCheckBox::indicator:checked { background-color: #7856ff; }
        """)
        self.text_toggle.stateChanged.connect(lambda: self.update_canvas())
        self.sidebar_layout.addWidget(self.text_toggle)

        self.sidebar_layout.addSpacing(20)

        # 5. NEW: MASTER AUDIO VOLUME SLIDER MODULE
        self.sidebar_layout.addWidget(QLabel("MASTER GAIN LEVEL SLIDER:"))
        self.gain_slider = QSlider(Qt.Horizontal, self)
        self.gain_slider.setRange(0, 100)
        self.gain_slider.setValue(80)  # Default 80% volume floor mapping
        self.gain_slider.setStyleSheet("""
            QSlider::groove:horizontal { border: 1px solid #282c37; height: 6px; background: #232630; border-radius: 3px; }
            QSlider::handle:horizontal { background: #7856ff; width: 14px; margin: -4px 0; border-radius: 7px; }
        """)
        self.gain_slider.valueChanged.connect(lambda val: self.audio.set_master_gain(val / 100.0))
        self.sidebar_layout.addWidget(self.gain_slider)

        # 6. NEW: COMPACT VERTICAL REAL-TIME PRESSURE DISPLAY METER CONTAINER
        self.sidebar_layout.addSpacing(20)
        self.sidebar_layout.addWidget(QLabel("LIVE PEN PRESSURE MONITOR:"))

        # Embedded custom drawing widget acting directly as a mini vertical level meter panel
        self.v_bar = QWidget(self)
        self.v_bar.setFixedHeight(80)
        self.v_bar.paintEvent = self.paint_vertical_volume_bar
        self.sidebar_layout.addWidget(self.v_bar)

        self.master_layout.addWidget(self.sidebar)

        # ============================================================================
        # MAIN PERFORMANCE CANVAS INTERFACE PANEL
        # ============================================================================
        self.canvas = QWidget(self)
        self.canvas.setAttribute(Qt.WA_AcceptTouchEvents, False)
        self.canvas.paintEvent = self.canvas_paint
        self.canvas.tabletEvent = self.canvas_tablet
        self.master_layout.addWidget(self.canvas)

    # --- ACTION MANAGEMENT CONTROLS ---

    def update_canvas(self):
        self.canvas.update()
        self.v_bar.update()

    def change_osc_mode(self, active_count):
        for idx, btn in enumerate(self.buttons):
            btn.setChecked((idx + 1) == active_count)
        self.audio.set_osc_count(active_count)
        self.update_canvas()

    def handle_instrument_switch(self, index):
        current_text = self.instrument_menu.currentText()
        if current_text == "➕ Add Custom Formula...":
            preset_name, ok = QInputDialog.getText(self, "New Instrument Signature",
                                                   "Enter Instrument Custom Title Name:")
            if ok and preset_name.strip():
                self.formula_label.show()
                self.input_field.show()
                self.input_field.setText("np.sin(p)")
                self.presets[preset_name] = "np.sin(p)"
                self.instrument_menu.insertItem(self.instrument_menu.count() - 1, preset_name)
                self.instrument_menu.setCurrentText(preset_name)
            else:
                self.instrument_menu.setCurrentIndex(0)
        else:
            self.formula_label.hide()
            self.input_field.hide()
            self.audio.set_formula(self.presets[current_text])
        self.update_canvas()

    # --- SIDEBAR INTERFACE CUSTOM DRAWING METHODS ---

    def paint_vertical_volume_bar(self, event):
        """Draws a vertical level monitor indicator stack inside the sidebar framework context."""
        p = QPainter(self.v_bar)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.v_bar.width(), self.v_bar.height()

        # Draw background container backing track box
        p.setBrush(QColor(30, 33, 43))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, w, h, 6, 6)

        # Calculate vertical fill orientation rising upwards from bottom floor boundaries
        fill_h = int(h * self.audio.volume)
        if fill_h > 0:
            color = QColor(255, 72, 120) if self.audio.volume > 0.8 else QColor(120, 86, 255)
            p.setBrush(color)
            p.drawRoundedRect(0, h - fill_h, w, fill_h, 6, 6)

        # If checked visibility is active, display the numerical value centered over our panel level bar tracking
        if self.text_toggle.isChecked():
            p.setFont(QFont("Consolas", 11, QFont.Bold))
            p.setPen(QColor(240, 240, 255))
            p.drawText(0, 0, w, h, Qt.AlignCenter, f"{int(self._pressure_pct)}%")

    # --- CANVAS CAPTURE DISPATCH CHANNELS ---

    def canvas_tablet(self, event: QTabletEvent):
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        current_y = event.y()
        self._live_y = current_y
        normalized_y = max(0.0, min(current_y / self.canvas.height(), 1.0))
        MIN_FREQ, MAX_FREQ = 220.0, 880.0
        target_frequency = MAX_FREQ - (normalized_y * (MAX_FREQ - MIN_FREQ))
        self.audio.set_frequency(target_frequency)

        current_x = event.x()
        self._live_x = current_x
        normalized_x = max(0.0, min(current_x / self.canvas.width(), 1.0))
        target_pan = (normalized_x * 2.0) - 1.0
        self.audio.set_panning(target_pan)

        self.update_canvas()
        event.accept()

    def canvas_paint(self, _event):
        p = QPainter(self.canvas)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.canvas.width(), self.canvas.height()
        p.fillRect(0, 0, w, h, QColor(12, 14, 18))

        # Crosshair alignment laser paths tracking active canvas targets
        p.setPen(QColor(120, 86, 255, 60))
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # Continuous status overlay metrics cleanly rendered out on performance canvas corner tabs
        p.setFont(QFont("Consolas", 12, QFont.Bold))
        p.setPen(QColor(180, 185, 210))
        active_preset = self.instrument_menu.currentText()
        p.drawText(25, 35, f"ACTIVE SOUND TEMPLATE PROFILE: {active_preset}")
        p.drawText(25, 55, f"LIVE GENERATIVE CHORD SPECTRUM: {round(self.audio.frequency, 1)} Hz")