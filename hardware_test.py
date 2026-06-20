import sys
import argparse
import ctypes
import ctypes.wintypes as wt

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def pressure_to_pct(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp and linearly map value in [lo, hi] to [0.0, 100.0]."""
    clamped = max(lo, min(value, hi))
    return round((clamped - lo) / (hi - lo) * 100.0, 2) if hi != lo else 0.0


# ============================================================================
# STRATEGY 1 — PySide6 QTabletEvent
# ============================================================================

def run_qt():
    """
    Qt's tablet event system talks directly to the Wintab COM layer (or Windows
    Ink on newer drivers) and exposes sub-pixel pressure as a float in [0, 1].
    No driver-level bypass needed: Qt already skips the Windows Touch stack.
    """
    try:
        from PySide6.QtWidgets import QApplication, QWidget
        from PySide6.QtGui import QTabletEvent, QPainter, QColor, QFont
        from PySide6.QtCore import Qt, QPointF
    except ImportError:
        print("[qt] PySide6 not installed — skipping.")
        return False

    class PressureWidget(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Pen Pressure — Qt Tablet Events")
            self.resize(520, 340)
            self._pressure_pct: float = 0.0
            self._raw: float = 0.0
            self._contact: bool = False

            # Tell Qt we want raw tablet events, not mouse synthesis
            self.setAttribute(Qt.WA_AcceptTouchEvents, False)

        # --- tablet event handlers ---

        def tabletEvent(self, event: QTabletEvent):
            # event.pressure() returns float in [0.0, 1.0]
            self._raw = event.pressure()
            self._pressure_pct = pressure_to_pct(self._raw)
            self._contact = self._pressure_pct > 0.0
            self.update()           # trigger repaint
            event.accept()          # don't let Qt re-route to mouse events

        # --- render ---

        def paintEvent(self, _event):
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)

            # Background
            bg = QColor(12, 14, 18)
            p.fillRect(self.rect(), bg)

            w, h = self.width(), self.height()

            # Pressure bar track
            bar_x, bar_y = 40, h // 2 - 18
            bar_w, bar_h = w - 80, 36
            track_color = QColor(35, 38, 48)
            p.setBrush(track_color)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 8, 8)

            # Filled portion
            fill_w = int(bar_w * self._pressure_pct / 100.0)
            if fill_w > 0:
                if self._pressure_pct < 30:
                    fill_color = QColor(64, 196, 255)    # light → cyan
                elif self._pressure_pct < 70:
                    fill_color = QColor(120, 86, 255)    # mid   → violet
                else:
                    fill_color = QColor(255, 72, 120)    # heavy → magenta
                p.setBrush(fill_color)
                p.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 8, 8)

            # Labels
            font_big = QFont("Consolas", 22, QFont.Bold)
            font_small = QFont("Consolas", 11)

            p.setFont(font_big)
            p.setPen(QColor(220, 220, 235))
            label = f"{self._pressure_pct:6.2f}%"
            p.drawText(0, h // 2 - 58, w, 40, Qt.AlignHCenter | Qt.AlignVCenter, label)

            p.setFont(font_small)
            p.setPen(QColor(110, 115, 140))
            sub = f"raw driver value: {self._raw:.6f}   |   strategy: Qt QTabletEvent"
            p.drawText(0, h // 2 + 32, w, 28, Qt.AlignHCenter | Qt.AlignVCenter, sub)

            status = "● IN CONTACT" if self._contact else "○ hovering / lifted"
            p.setPen(QColor(80, 200, 100) if self._contact else QColor(90, 90, 110))
            p.drawText(0, h // 2 + 58, w, 24, Qt.AlignHCenter | Qt.AlignVCenter, status)

    app = QApplication(sys.argv)
    win = PressureWidget()
    win.show()
    print("[qt] Window open — press pen on tablet surface.")
    sys.exit(app.exec())

if __name__ == "__main__":
    run_qt()