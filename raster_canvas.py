import math

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QWidget


class RasterCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixels = set()
        self._cell_size = 24
        self.setMinimumSize(520, 520)
        self.setAutoFillBackground(True)

    def set_pixels(self, pixels):
        self._pixels = set(pixels)
        self.update()

    def set_cell_size(self, size):
        self._cell_size = max(10, int(size))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor(250, 251, 253))

        width = self.width()
        height = self.height()
        size = self._cell_size
        center_x = width // 2
        center_y = height // 2

        grid_pen = QPen(QColor(220, 225, 232), 1)
        painter.setPen(grid_pen)

        first_vertical = math.ceil((-center_x / size) - 0.5)
        last_vertical = math.floor(((width - center_x) / size) - 0.5)
        for index in range(first_vertical, last_vertical + 1):
            x = center_x + (index + 0.5) * size
            painter.drawLine(int(x), 0, int(x), height)

        first_horizontal = math.ceil((-center_y / size) - 0.5)
        last_horizontal = math.floor(((height - center_y) / size) - 0.5)
        for index in range(first_horizontal, last_horizontal + 1):
            y = center_y + (index + 0.5) * size
            painter.drawLine(0, int(y), width, int(y))

        axis_pen = QPen(QColor(70, 83, 101), 2)
        painter.setPen(axis_pen)
        painter.drawLine(0, center_y, width, center_y)
        painter.drawLine(center_x, 0, center_x, height)

        font = QFont("Arial", 8)
        painter.setFont(font)
        painter.setPen(QPen(QColor(92, 102, 116), 1))
        label_step = 1 if size >= 28 else 2
        for coordinate in range(-width // (2 * size), width // (2 * size) + 1):
            if coordinate % label_step != 0:
                continue
            x = center_x + coordinate * size
            if 0 <= x <= width:
                painter.drawText(QRectF(x - 15, height - 19, 30, 15), Qt.AlignmentFlag.AlignCenter, str(coordinate))

        for coordinate in range(-height // (2 * size), height // (2 * size) + 1):
            if coordinate == 0 or coordinate % label_step != 0:
                continue
            y = center_y - coordinate * size
            if 0 <= y <= height:
                painter.drawText(QRectF(2, y - 8, 30, 16), Qt.AlignmentFlag.AlignCenter, str(coordinate))

        painter.setPen(QPen(QColor(49, 62, 80), 1))
        painter.drawText(QRectF(width - 28, center_y - 24, 20, 18), Qt.AlignmentFlag.AlignCenter, "X")
        painter.drawText(QRectF(center_x + 8, 4, 20, 18), Qt.AlignmentFlag.AlignCenter, "Y")
        painter.drawText(QRectF(center_x + 5, center_y + 5, 20, 16), Qt.AlignmentFlag.AlignCenter, "0")

        pixel_color = QColor(35, 115, 205)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(pixel_color)
        inset = 1.5
        for x, y in self._pixels:
            screen_x = center_x + x * size - size / 2 + inset
            screen_y = center_y - y * size - size / 2 + inset
            painter.drawRect(QRectF(screen_x, screen_y, size - 2 * inset, size - 2 * inset))

        painter.end()
