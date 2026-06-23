from PySide6.QtWidgets import QWidget, QLineEdit, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QComboBox, \
    QFrame, QInputDialog
from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
from PySide6.QtCore import Qt


class PenAudioSynthWindow(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.audio = audio_engine
        self.setWindowTitle("Studio Space Synth Dashboard")
        self.resize(800, 520)  # Slightly widened window layout for sidebar ratio

        self._pressure_pct = 0.0
        self._live_x = 0.0
        self._live_y = 0.0

        # --- PRESET INSTRUMENT DATA MAP ---
        self.presets = {
            "Cosmic Sine (Smooth)": "np.sin(t)",
            "Retro Chiptune (Square)": "np.sign(np.sin(t))",
            "Neon Sawtune (Aggressive)": "np.arctan(np.tan(t / 2))",
            "Alien FM (Modulated)": "np.sin(t + np.sin(t * 1.5) * 4)",
            "Deep Cyber Drone": "np.sin(t) * np.cos(t * 0.5)"
        }

        # Master Global Horizontal Layout split: [ Sidebar Menu Panel | Live Playing Canvas ]
        self.master_layout = QHBoxLayout(self)
        self.master_layout.setContentsMargins(0, 0, 0, 0)
        self.master_layout.setSpacing(0)

        # ============================================================================
        # SIDEBAR CONFIGURATION FRAME
        # ============================================================================
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("SidebarFrame")
        self.sidebar.setFixedWidth(240)
        self.sidebar.setStyleSheet("""
            QFrame#SidebarFrame { background-color: #1a1c24; border-right: 2px solid #232630; }
            QLabel { color: #8e93ac; font-family: Consolas; font-size: 11px; font-weight: bold; }
        """)

        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(15, 20, 15, 20)
        self.sidebar_layout.setAlignment(Qt.AlignTop)

        # 1. DROP-DOWN PRESET SELECTOR Menu
        self.dropdown_label = QLabel("INSTRUMENT PRESET CONFIG:")
        self.sidebar_layout.addWidget(self.dropdown_label)

        self.instrument_menu = QComboBox(self)
        self.instrument_menu.addItems(list(self.presets.keys()))
        self.instrument_menu.addItem("➕ Add Custom Formula...")
        self.instrument_menu.setStyleSheet("""
            QComboBox { background-color: #232630; color: #e6e6f5; border: 2px solid #282c37; 
                        border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 12px; }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView { background-color: #232630; color: #e6e6f5; selection-background-color: #7856ff; }
        """)
        self.instrument_menu.currentIndexChanged.connect(self.handle_instrument_switch)
        self.sidebar_layout.addWidget(self.instrument_menu)

        # 2. HIDDEN BY DEFAULT: CUSTOM EQUATION INPUT BOX
        self.formula_label = QLabel("CUSTOM MATH EQUATION FORMULA:")
        self.formula_label.hide()
        self.sidebar_layout.addWidget(self.formula_label)

        self.input_field = QLineEdit(self)
        self.input_field.setText("np.sin(t)")
        self.input_field.setStyleSheet("""
            QLineEdit { background-color: #12141a; color: #7856ff; border: 2px solid #282c37; 
                        border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 12px; }
            QLineEdit:focus { border: 2px solid #7856ff; }
        """)
        self.input_field.textChanged.connect(self.audio.set_formula)
        self.input_field.hide()  # Hidden initially until "Add Custom" is activated
        self.sidebar_layout.addWidget(self.input_field)

        # Add vertical padding gap spacer
        self.sidebar_layout.addSpacing(20)

        # 3. HARMONIC VOICE COUNTER BUTTON CLUSTER
        self.osc_label = QLabel("CHORD HARMONICS CORES:")
        self.sidebar_layout.addWidget(self.osc_label)

        self.button_layout = QVBoxLayout()
        self.button_layout.setSpacing(6)
        self.buttons = []
        btn_style = """
            QPushButton { background-color: #232630; color: #a0a5c0; border: 2px solid #282c37; 
                          border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 11px; font-weight: bold; text-align: left; padding-left: 10px; }
            QPushButton:hover { background-color: #2a2e3d; }
            QPushButton:checked { background-color: #7856ff; color: white; border: 2px solid #967bb6; }
        """
        for i in range(1, 5):
            lbl = f" Solo Wave Only (1 Note)" if i == 1 else f" Layered Chord Cluster ({i} Notes)"
            btn = QPushButton(f" {i} Core — {lbl}", self)
            btn.setCheckable(True)
            btn.setStyleSheet(btn_style)
            if i == 4: btn.setChecked(True)
            btn.clicked.connect(lambda checked, count=i: self.change_osc_mode(count))
            self.button_layout.addWidget(btn)
            self.buttons.append(btn)
        self.sidebar_layout.addLayout(self.button_layout)

        self.sidebar_layout.addSpacing(20)

        # 4. VOLUMETRIC DATA DISPLAY VISIBILITY CONTROLLER
        self.text_toggle = QCheckBox("Show Numeric % Readout", self)
        self.text_toggle.setChecked(True)
        self.text_toggle.setStyleSheet("""
            QCheckBox { color: #a0a5c0; font-family: Consolas; font-size: 11px; }
            QCheckBox::indicator { width: 14px; height: 14px; background-color: #232630; border: 2px solid #282c37; border-radius: 4px; }
            QCheckBox::indicator:checked { background-color: #7856ff; border: 2px solid #967bb6; }
        """)
        self.text_toggle.stateChanged.connect(lambda: self.update())
        self.sidebar_layout.addWidget(self.text_toggle)

        self.master_layout.addWidget(self.sidebar)

        # ============================================================================
        # STYLUS CANVAS INTERFACE PANEL
        # ============================================================================
        self.canvas = QWidget(self)
        self.canvas.setAttribute(Qt.WA_AcceptTouchEvents, False)
        # Re-route the painting tasks and hardware interactions down to this frame block
        self.canvas.paintEvent = self.canvas_paint
        self.canvas.tabletEvent = self.canvas_tablet

        self.master_layout.addWidget(self.canvas)

    # --- INTERFACE COMMAND METHODS ---

    def change_osc_mode(self, active_count):
        for idx, btn in enumerate(self.buttons):
            btn.setChecked((idx + 1) == active_count)
        self.audio.set_osc_count(active_count)
        self.canvas.update()

    def handle_instrument_switch(self, index):
        """Monitors dropdown switches, swapping sound signatures and updating text panels."""
        current_text = self.instrument_menu.currentText()

        if current_text == "➕ Add Custom Formula...":
            # 1. Ask the custom user for a unique identification label name
            preset_name, ok = QInputDialog.getText(self, "New Preset Signature", "Enter Instrument Custom Title Name:")
            if ok and preset_name.strip():
                # Open up the raw structural parameters string fields manually
                self.formula_label.show()
                self.input_field.show()
                self.input_field.setText("np.sin(t)")

                # Insert the custom instrument slot cleanly into our selection index map layout
                self.presets[preset_name] = "np.sin(t)"
                self.instrument_menu.insertItem(self.instrument_menu.count() - 1, preset_name)
                self.instrument_menu.setCurrentText(preset_name)
            else:
                # Reset dropdown if user cancelled
                self.instrument_menu.setCurrentIndex(0)
        else:
            # Hide custom entry components if running a pre-saved instrument layout node
            self.formula_label.hide()
            self.input_field.hide()

            # Fetch the associated math equation map values smoothly and flash across memory layers
            selected_formula = self.presets[current_text]
            self.audio.set_formula(selected_formula)

        self.canvas.update()

    # --- CANVAS CAPTURE DISPATCH CHANNELS ---

    def canvas_tablet(self, event: QTabletEvent):
        raw_pressure = event.pressure()
        mapped_volume = raw_pressure / 0.8
        clamped_volume = max(0.0, min(mapped_volume, 1.0))
        self.audio.set_volume(clamped_volume)
        self._pressure_pct = round(clamped_volume * 100, 1)

        # Track relative strictly within the playable canvas frame spacing dimension limits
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

        self.canvas.update()
        event.accept()

    def canvas_paint(self, _event):
        p = QPainter(self.canvas)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = self.canvas.width(), self.canvas.height()
        p.fillRect(0, 0, w, h, QColor(12, 14, 18))  # Ultra dark performance backdrop

        # Crosshair alignment laser paths tracking active canvas targets
        p.setPen(QColor(120, 86, 255, 60))
        p.drawLine(int(self._live_x), 0, int(self._live_x), h)
        p.drawLine(0, int(self._live_y), w, int(self._live_y))

        p.setBrush(QColor(255, 72, 120))
        p.setPen(Qt.NoPen)
        p.drawEllipse(int(self._live_x) - 4, int(self._live_y) - 4, 8, 8)

        # --- DYNAMIC VOLUMETRIC INDICATOR BAR ---
        bar_x, bar_y = 30, h - 55
        bar_w, bar_h = w - 60, 16

        p.setBrush(QColor(30, 33, 43))
        p.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 5, 5)

        fill_w = int(bar_w * self.audio.volume)
        if fill_w > 0:
            fill_color = QColor(255, 72, 120) if self.audio.volume > 0.8 else QColor(120, 86, 255)
            p.setBrush(fill_color)
            p.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 5, 5)

        # --- TELEMETRY READOUT METRICS ---
        p.setFont(QFont("Consolas", 12, QFont.Bold))
        p.setPen(QColor(210, 215, 235))

        active_preset_name = self.instrument_menu.currentText()
        p.drawText(bar_x, bar_y - 10, f"Preset: {active_preset_name} | {round(self.audio.frequency, 1)} Hz")

        if self.text_toggle.isChecked():
            p.drawText(bar_x, bar_y - 10, bar_w, 20, Qt.AlignRight, f"Vol: {self._pressure_pct}%")

        p.setFont(QFont("Consolas", 9))
        p.setPen(QColor(85, 90, 115))
        p.drawText(0, h - 20, w, 15, Qt.AlignHCenter,
                   "Move tablet stylus inside performance window canvas block to play instrument")