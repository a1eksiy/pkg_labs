import json
import math
import random

from PySide6.QtCore import QObject, QThread, Signal, Slot, Qt
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QPlainTextEdit, QSplitter, QSpinBox, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget
)

from api_client import ApiClient, ApiError
from drawing_widget import DrawingWidget
from geometry import (
    format_polygon, format_segment, parse_polygon, random_convex_polygon,
    rectangle_points, segment_length, validate_convex_polygon
)


class CalculationWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, base_url, algorithm, segments, clipper):
        super().__init__()
        self.base_url = base_url
        self.algorithm = algorithm
        self.segments = segments
        self.clipper = clipper

    @Slot()
    def run(self):
        try:
            result = ApiClient(self.base_url).calculate(self.algorithm, self.segments, self.clipper)
            self.finished.emit(result)
        except ApiError as error:
            self.failed.emit(str(error))
        except Exception as error:
            self.failed.emit(f'Непредвиденная ошибка клиента: {error}')


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Лабораторная работа 5 — отсечение отрезков')
        self.resize(1420, 900)
        self.segments = []
        self.clipped_segments = []
        self.last_request = None
        self.last_response = None
        self.last_path = None
        self.thread = None
        self.worker = None
        self._build_ui()
        self._generate_polygon()
        self._update_drawing()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        connection = QHBoxLayout()
        connection.addWidget(QLabel('Адрес сервера:'))
        self.server_url = QLineEdit('http://127.0.0.1:8000')
        connection.addWidget(self.server_url, 1)
        self.connection_button = QPushButton('Проверить сервер')
        self.connection_button.clicked.connect(self._check_server)
        connection.addWidget(self.connection_button)
        root.addLayout(connection)

        algorithm_row = QHBoxLayout()
        algorithm_row.addWidget(QLabel('Алгоритм:'))
        self.algorithm = QComboBox()
        self.algorithm.addItem('Лианг–Барски — прямоугольный отсекатель', 'liang')
        self.algorithm.addItem('Кирус–Бек — выпуклый многоугольник', 'cyrus')
        self.algorithm.currentIndexChanged.connect(self._algorithm_changed)
        algorithm_row.addWidget(self.algorithm, 1)
        root.addLayout(algorithm_row)

        splitter = QSplitter()
        root.addWidget(splitter, 1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        splitter.addWidget(left)

        segment_group = QGroupBox('Отрезки')
        segment_layout = QVBoxLayout(segment_group)
        coordinate_layout = QHBoxLayout()
        self.segment_inputs = [self._coordinate_input() for _ in range(4)]
        defaults = (-80.0, -20.0, 80.0, 20.0)
        for label, field, value in zip(('x1', 'y1', 'x2', 'y2'), self.segment_inputs, defaults):
            field.setValue(value)
            column = QVBoxLayout()
            column.addWidget(QLabel(label))
            column.addWidget(field)
            coordinate_layout.addLayout(column)
        segment_layout.addLayout(coordinate_layout)

        controls = QHBoxLayout()
        add_button = QPushButton('Добавить')
        add_button.clicked.connect(self._add_segment)
        controls.addWidget(add_button)
        remove_button = QPushButton('Удалить выбранный')
        remove_button.clicked.connect(self._remove_segment)
        controls.addWidget(remove_button)
        segment_layout.addLayout(controls)

        random_row = QHBoxLayout()
        random_row.addWidget(QLabel('Количество:'))
        self.random_count = QSpinBox()
        self.random_count.setRange(1, 200)
        self.random_count.setValue(5)
        random_row.addWidget(self.random_count)
        random_button = QPushButton('Случайные отрезки')
        random_button.clicked.connect(self._generate_segments)
        random_row.addWidget(random_button)
        clear_button = QPushButton('Очистить')
        clear_button.clicked.connect(self._clear_segments)
        random_row.addWidget(clear_button)
        segment_layout.addLayout(random_row)

        self.segment_table = QTableWidget(0, 5)
        self.segment_table.setHorizontalHeaderLabels(['№', 'x1', 'y1', 'x2', 'y2'])
        self.segment_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.segment_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.segment_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.segment_table.itemChanged.connect(self._table_changed)
        segment_layout.addWidget(self.segment_table)
        left_layout.addWidget(segment_group, 3)

        self.clipper_stack = QStackedWidget()
        self.rectangle_group = self._make_rectangle_group()
        self.polygon_group = self._make_polygon_group()
        self.clipper_stack.addWidget(self.rectangle_group)
        self.clipper_stack.addWidget(self.polygon_group)
        left_layout.addWidget(self.clipper_stack, 2)

        self.calculate_button = QPushButton('Отправить на сервер и отсечь')
        self.calculate_button.clicked.connect(self._calculate)
        left_layout.addWidget(self.calculate_button)
        self.progress_label = QLabel('Ожидание')
        self.progress_label.setWordWrap(True)
        left_layout.addWidget(self.progress_label)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        splitter.addWidget(right)
        right_layout.addWidget(QLabel('Визуализация'))
        self.drawing = DrawingWidget()
        right_layout.addWidget(self.drawing, 3)

        right_layout.addWidget(QLabel('Результаты сервера'))
        self.result_table = QTableWidget(0, 4)
        self.result_table.setHorizontalHeaderLabels(['№', 'Исходный отрезок', 'Видимая часть', 'Статус'])
        self.result_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.result_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.result_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.result_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.result_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        right_layout.addWidget(self.result_table, 2)

        splitter.setSizes([520, 900])

    @staticmethod
    def _coordinate_input():
        field = QDoubleSpinBox()
        field.setRange(-1000000, 1000000)
        field.setDecimals(4)
        field.setSingleStep(1.0)
        field.setKeyboardTracking(False)
        return field

    def _make_rectangle_group(self):
        group = QGroupBox('Прямоугольный отсекатель')
        layout = QVBoxLayout(group)
        form = QFormLayout()
        self.rect_inputs = {}
        for name, value in (('x_min', -40), ('y_min', -30), ('x_max', 40), ('y_max', 30)):
            field = self._coordinate_input()
            field.setValue(value)
            field.valueChanged.connect(self._geometry_changed)
            self.rect_inputs[name] = field
            form.addRow(name, field)
        layout.addLayout(form)
        random_button = QPushButton('Случайный прямоугольник')
        random_button.clicked.connect(self._generate_rectangle)
        layout.addWidget(random_button)
        return group

    def _make_polygon_group(self):
        group = QGroupBox('Выпуклый многоугольник-отсекатель')
        layout = QVBoxLayout(group)
        layout.addWidget(QLabel('Вводите вершины по порядку обхода: одна пара x y на строку.'))
        self.polygon_text = QPlainTextEdit()
        self.polygon_text.setMaximumHeight(150)
        self.polygon_text.textChanged.connect(self._polygon_changed)
        layout.addWidget(self.polygon_text)
        buttons = QHBoxLayout()
        random_button = QPushButton('Случайный выпуклый полигон')
        random_button.clicked.connect(self._generate_polygon)
        buttons.addWidget(random_button)
        validate_button = QPushButton('Проверить выпуклость')
        validate_button.clicked.connect(self._validate_polygon)
        buttons.addWidget(validate_button)
        layout.addLayout(buttons)
        self.polygon_status = QLabel('')
        self.polygon_status.setWordWrap(True)
        layout.addWidget(self.polygon_status)
        return group

    def _algorithm_changed(self):
        self.clipper_stack.setCurrentIndex(0 if self.algorithm.currentData() == 'liang' else 1)
        self._clear_results()
        self._update_drawing()

    def _invalidate_results(self):
        self.clipped_segments = []
        self.last_request = None
        self.last_response = None
        self.last_path = None
        self.result_table.setRowCount(0)
        self._update_drawing()

    def _geometry_changed(self):
        self._invalidate_results()

    def _clear_results(self):
        self._invalidate_results()

    def _append_segment(self, segment):
        self.segments.append(tuple(float(value) for value in segment))
        self._render_segments()
        self._invalidate_results()

    def _add_segment(self):
        self._append_segment(tuple(field.value() for field in self.segment_inputs))

    def _render_segments(self):
        self.segment_table.blockSignals(True)
        self.segment_table.setRowCount(len(self.segments))
        for row, segment in enumerate(self.segments):
            number = QTableWidgetItem(str(row + 1))
            number.setFlags(number.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.segment_table.setItem(row, 0, number)
            for column, value in enumerate(segment, start=1):
                self.segment_table.setItem(row, column, QTableWidgetItem(f'{value:.8g}'))
        self.segment_table.blockSignals(False)

    def _table_changed(self, item):
        row = item.row()
        if row >= len(self.segments) or item.column() == 0:
            return
        values = []
        try:
            for column in range(1, 5):
                cell = self.segment_table.item(row, column)
                value = float(cell.text())
                if not math.isfinite(value):
                    raise ValueError
                values.append(value)
        except (ValueError, AttributeError):
            QMessageBox.warning(self, 'Некорректные координаты', 'В ячейках отрезка должны находиться конечные числа.')
            self._render_segments()
            return
        self.segments[row] = tuple(values)
        self._invalidate_results()

    def _remove_segment(self):
        row = self.segment_table.currentRow()
        if row < 0:
            return
        del self.segments[row]
        self._render_segments()
        self._invalidate_results()

    def _clear_segments(self):
        self.segments.clear()
        self._render_segments()
        self._invalidate_results()

    def _generate_segments(self):
        for _ in range(self.random_count.value()):
            self.segments.append(tuple(random.uniform(-100, 100) for _ in range(4)))
        self._render_segments()
        self._invalidate_results()

    def _generate_rectangle(self):
        x_min = random.uniform(-55, -10)
        y_min = random.uniform(-55, -10)
        width = random.uniform(25, 85)
        height = random.uniform(25, 85)
        self.rect_inputs['x_min'].setValue(x_min)
        self.rect_inputs['y_min'].setValue(y_min)
        self.rect_inputs['x_max'].setValue(x_min + width)
        self.rect_inputs['y_max'].setValue(y_min + height)

    def _generate_polygon(self):
        count = random.randint(3, 8)
        center = (random.uniform(-12, 12), random.uniform(-12, 12))
        points = random_convex_polygon(count, center, random.uniform(25, 55))
        self.polygon_text.setPlainText(format_polygon(points))
        self.polygon_status.setText(f'Сгенерирован выпуклый многоугольник: {count} вершин')
        self._update_drawing()

    def _polygon_changed(self):
        self._invalidate_results()
        try:
            points = parse_polygon(self.polygon_text.toPlainText())
            validate_convex_polygon(points)
            self.polygon_status.setText(f'Выпуклый многоугольник: {len(points)} вершин')
        except ValueError as error:
            self.polygon_status.setText(f'Проверка: {error}. При отправке серверу будет показана его ошибка валидации.')

    def _validate_polygon(self):
        try:
            points = parse_polygon(self.polygon_text.toPlainText())
            validate_convex_polygon(points)
            self.polygon_status.setText(f'Корректный выпуклый многоугольник: {len(points)} вершин')
        except ValueError as error:
            self.polygon_status.setText(f'Некорректный многоугольник: {error}')
            QMessageBox.warning(self, 'Проверка многоугольника', str(error))

    def _current_clipper(self):
        if self.algorithm.currentData() == 'liang':
            values = {name: field.value() for name, field in self.rect_inputs.items()}
            rectangle_points(values['x_min'], values['y_min'], values['x_max'], values['y_max'])
            return values
        return parse_polygon(self.polygon_text.toPlainText())

    def _drawing_clipper(self):
        if self.algorithm.currentData() == 'liang':
            try:
                return rectangle_points(*(self.rect_inputs[name].value() for name in ('x_min', 'y_min', 'x_max', 'y_max')))
            except ValueError:
                return []
        try:
            return parse_polygon(self.polygon_text.toPlainText())
        except ValueError:
            return []

    def _update_drawing(self):
        self.drawing.set_geometry(self.segments, self._drawing_clipper(), self.clipped_segments)

    def _check_server(self):
        self.connection_button.setEnabled(False)
        self.connection_button.setText('Проверка...')
        try:
            status = ApiClient(self.server_url.text().strip()).check_server()
            routes = '\n'.join(status['routes'])
            QMessageBox.information(self, 'Сервер доступен', f'Сервер отвечает. Доступны маршруты:\n{routes}')
        except Exception as error:
            QMessageBox.critical(self, 'Ошибка подключения', str(error))
        finally:
            self.connection_button.setEnabled(True)
            self.connection_button.setText('Проверить сервер')

    def _calculate(self):
        if not self.segments:
            QMessageBox.warning(self, 'Нет отрезков', 'Добавьте хотя бы один отрезок.')
            return
        try:
            clipper = self._current_clipper()
        except ValueError as error:
            QMessageBox.warning(self, 'Некорректный отсекатель', str(error))
            return
        if self.thread is not None:
            return
        self.result_table.setRowCount(0)
        self.clipped_segments = []
        self.last_request = None
        self.last_response = None
        self.last_path = None
        self._update_drawing()
        self.calculate_button.setEnabled(False)
        self.connection_button.setEnabled(False)
        self.progress_label.setText('Отправка запроса на сервер...')

        self.thread = QThread(self)
        self.worker = CalculationWorker(
            self.server_url.text().strip(),
            self.algorithm.currentData(),
            list(self.segments),
            clipper
        )
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self._thread_cleanup)
        self.thread.start()

    @Slot(object)
    def _on_finished(self, result):
        self.last_path = result['path']
        self.last_request = result['request']
        self.last_response = result['response']
        self.clipped_segments = result['clipped']
        self._show_results()
        visible = sum(item is not None for item in self.clipped_segments)
        self.progress_label.setText(
            f'Готово: обработано {len(self.segments)} отрезков, '
            f'пересекают отсекатель {visible}.'
        )
        self._update_drawing()

    def _show_results(self):
        self.result_table.setRowCount(len(self.segments))
        for row, (source, clipped) in enumerate(zip(self.segments, self.clipped_segments)):
            status = 'Видимая часть' if clipped is not None else 'Не пересекает'
            values = (
                str(row + 1),
                format_segment(source),
                format_segment(clipped),
                status
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.result_table.setItem(row, column, item)

    @Slot(str)
    def _on_failed(self, message):
        self.progress_label.setText('Запрос завершился ошибкой.')
        QMessageBox.critical(self, 'Ошибка сервера', message)

    @Slot()
    def _thread_cleanup(self):
        self.calculate_button.setEnabled(True)
        self.connection_button.setEnabled(True)
        if self.worker is not None:
            self.worker.deleteLater()
        self.worker = None
        self.thread = None

    def closeEvent(self, event):
        if self.thread is not None and self.thread.isRunning():
            self.thread.quit()
            self.thread.wait(2000)
        event.accept()

