import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget


class DrawingWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(520, 430)
        self.segments = []
        self.clipper = []
        self.results = []

    def set_geometry(self, segments, clipper, results):
        self.segments = list(segments)
        self.clipper = list(clipper)
        self.results = list(results)
        self.update()

    @staticmethod
    def _nice_step(value):
        value = max(value, 1e-9)
        power = 10 ** math.floor(math.log10(value))
        normalized = value / power
        if normalized <= 1:
            factor = 1
        elif normalized <= 2:
            factor = 2
        elif normalized <= 5:
            factor = 5
        else:
            factor = 10
        return factor * power

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(250, 251, 253))

        all_points = [(0.0, 0.0)]
        for segment in self.segments:
            all_points.extend(((segment[0], segment[1]), (segment[2], segment[3])))
        for result in self.results:
            if result is not None:
                all_points.extend(((result[0], result[1]), (result[2], result[3])))
        all_points.extend(self.clipper)
        if len(all_points) == 1 and not self.segments and not self.clipper:
            painter.setPen(QPen(QColor(105, 112, 125)))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'Добавьте отрезки и задайте отсекатель')
            return

        min_x = min(point[0] for point in all_points)
        max_x = max(point[0] for point in all_points)
        min_y = min(point[1] for point in all_points)
        max_y = max(point[1] for point in all_points)
        span_x = max(max_x - min_x, 1.0)
        span_y = max(max_y - min_y, 1.0)
        margin_x = span_x * 0.12 + 1.0
        margin_y = span_y * 0.12 + 1.0
        min_x -= margin_x
        max_x += margin_x
        min_y -= margin_y
        max_y += margin_y

        plot = self.rect().adjusted(48, 24, -20, -48)
        scale = min(plot.width() / (max_x - min_x), plot.height() / (max_y - min_y))
        drawn_width = (max_x - min_x) * scale
        drawn_height = (max_y - min_y) * scale
        left = plot.left() + (plot.width() - drawn_width) / 2
        top = plot.top() + (plot.height() - drawn_height) / 2

        def transform(point):
            return QPointF(
                left + (point[0] - min_x) * scale,
                top + (max_y - point[1]) * scale
            )

        step = self._nice_step(max(max_x - min_x, max_y - min_y) / 9)
        first_x = math.floor(min_x / step)
        last_x = math.ceil(max_x / step)
        first_y = math.floor(min_y / step)
        last_y = math.ceil(max_y / step)
        painter.setFont(QFont('Arial', 8))
        painter.setPen(QPen(QColor(226, 230, 236), 1, Qt.PenStyle.DotLine))
        for index in range(first_x, last_x + 1):
            value = index * step
            x = transform((value, 0)).x()
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        for index in range(first_y, last_y + 1):
            value = index * step
            y = transform((0, value)).y()
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        origin = transform((0, 0))
        painter.setPen(QPen(QColor(85, 94, 108), 1.4))
        painter.drawLine(QPointF(plot.left(), origin.y()), QPointF(plot.right(), origin.y()))
        painter.drawLine(QPointF(origin.x(), plot.top()), QPointF(origin.x(), plot.bottom()))
        painter.setPen(QPen(QColor(80, 88, 102)))
        for index in range(first_x, last_x + 1):
            value = index * step
            x = transform((value, 0)).x()
            painter.drawLine(QPointF(x, origin.y() - 3), QPointF(x, origin.y() + 3))
            if abs(value) > 1e-10:
                painter.drawText(QPointF(x - 15, origin.y() + 15), f'{value:g}')
        for index in range(first_y, last_y + 1):
            value = index * step
            y = transform((0, value)).y()
            painter.drawLine(QPointF(origin.x() - 3, y), QPointF(origin.x() + 3, y))
            if abs(value) > 1e-10:
                painter.drawText(QPointF(origin.x() + 6, y + 4), f'{value:g}')
        painter.drawText(8, 16, 'Y ↑')
        painter.drawText(self.width() - 48, self.height() - 8, 'X →')

        if len(self.clipper) >= 3:
            polygon = QPolygonF([transform(point) for point in self.clipper])
            painter.setPen(QPen(QColor(43, 101, 190), 2.2))
            painter.setBrush(QBrush(QColor(75, 130, 220, 28)))
            painter.drawPolygon(polygon)
        elif self.clipper:
            painter.setPen(QPen(QColor(43, 101, 190), 2.2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for point in self.clipper:
                painter.drawEllipse(transform(point), 3, 3)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(203, 67, 63), 2.2))
        for segment in self.segments:
            start = transform((segment[0], segment[1]))
            end = transform((segment[2], segment[3]))
            if math.hypot(segment[2] - segment[0], segment[3] - segment[1]) <= 1e-10:
                painter.drawEllipse(start, 3.5, 3.5)
            else:
                painter.drawLine(start, end)

        painter.setPen(QPen(QColor(28, 139, 86), 3.2))
        for result in self.results:
            if result is None:
                continue
            start = transform((result[0], result[1]))
            end = transform((result[2], result[3]))
            if math.hypot(result[2] - result[0], result[3] - result[1]) <= 1e-10:
                painter.drawEllipse(start, 4, 4)
            else:
                painter.drawLine(start, end)

        painter.setPen(QPen(QColor(65, 73, 86)))
        painter.setFont(QFont('Arial', 9))
        painter.drawText(12, self.height() - 26, 'Синий — отсекатель    Красный — исходные отрезки    Зелёный — результат')
