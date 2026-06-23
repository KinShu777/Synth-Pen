# formula_graph_widget.py
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QPainterPath
from PySide6.QtCore import Qt
import numpy as np


class FormulaGraphWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(80)
        self.formula_str = "np.sin(p)"

    def update_formula(self, formula_str):
        """Triggers a single redraw only when the equation string updates."""
        self.formula_str = formula_str if formula_str.strip() else "np.sin(p)"
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Dark graph grid background
        p.fillRect(0, 0, w, h, QColor(18, 20, 26))
        p.setPen(QColor(35, 38, 48))
        p.drawLine(0, h // 2, w, h // 2)  # Zero line reference

        # Build evaluation sample points across one complete cycle period
        samples = 120
        p_array = np.linspace(0, 2 * np.pi, samples)
        p_mod_array = p_array * 1.5

        context = {'p': p_array, 'p_mod': p_mod_array, 'f': 440.0, 'np': np}
        try:
            # Evaluate the wave values
            y_values = eval(self.formula_str, {"__builtins__": None}, context)

            # Ensure output is a safe numpy array layout shape
            if isinstance(y_values, (int, float)):
                y_values = np.full(samples, y_values)

            # Normalize shape values down cleanly to fit inside our widget height limits
            y_values = np.clip(y_values, -2.0, 2.0)

            path = QPainterPath()
            center_y = h / 2
            x_step = w / (samples - 1)

            # Map starting baseline array point
            start_y = center_y - (y_values[0] * (h * 0.35))
            path.moveTo(0, start_y)

            for i in range(1, samples):
                x = i * x_step
                y = center_y - (y_values[i] * (h * 0.35))
                path.lineTo(x, y)

            p.setPen(QColor(120, 86, 255, 200))  # Violet formula vector wave
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

        except Exception:
            # If math syntax is incomplete while typing, draw a subtle warning state line
            p.setPen(QColor(255, 72, 120, 100))
            p.drawLine(0, h // 2, w, h // 2)