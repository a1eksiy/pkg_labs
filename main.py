import sys
from time import perf_counter

from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget
)

from benchmark import run_benchmark
from raster_algorithms import step_line, dda_line, bresenham_line, bresenham_circle
from raster_canvas import RasterCanvas


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная работа 4 — базовые растровые алгоритмы")
        self.resize(1180, 790)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        panel = QVBoxLayout()
        panel.setSpacing(10)
        main_layout.addLayout(panel, 0)

        parameters = QGroupBox("Параметры построения")
        form = QFormLayout(parameters)
        self.algorithm = QComboBox()
        self.algorithm.addItems([
            "Пошаговый алгоритм",
            "Алгоритм ЦДА",
            "Алгоритм Брезенхема",
            "Брезенхем (окружность)"
        ])
        form.addRow("Алгоритм:", self.algorithm)

        self.x0 = self.make_spin(-100, 100, -8)
        self.y0 = self.make_spin(-100, 100, -4)
        self.x1 = self.make_spin(-100, 100, 9)
        self.y1 = self.make_spin(-100, 100, 7)
        self.radius = self.make_spin(1, 100, 7)
        form.addRow("X₀ / центр X:", self.x0)
        form.addRow("Y₀ / центр Y:", self.y0)
        form.addRow("X₁:", self.x1)
        form.addRow("Y₁:", self.y1)
        form.addRow("Радиус:", self.radius)
        panel.addWidget(parameters)

        self.draw_button = QPushButton("Построить")
        self.clear_button = QPushButton("Очистить поле")
        panel.addWidget(self.draw_button)
        panel.addWidget(self.clear_button)

        scale_box = QGroupBox("Масштаб координатной сетки")
        scale_layout = QVBoxLayout(scale_box)
        self.scale = QComboBox()
        self.scale.addItems(["14", "18", "22", "26", "30", "36", "42"])
        self.scale.setCurrentText("26")
        scale_layout.addWidget(QLabel("Размер одной клетки, пикселей:"))
        scale_layout.addWidget(self.scale)
        panel.addWidget(scale_box)

        result_box = QGroupBox("Результат")
        result_layout = QVBoxLayout(result_box)
        self.result_label = QLabel("Время вычисления: —")
        self.result_label.setWordWrap(True)
        self.algorithm_description = QLabel("")
        self.algorithm_description.setWordWrap(True)
        result_layout.addWidget(self.result_label)
        result_layout.addWidget(self.algorithm_description)
        panel.addWidget(result_box)

        benchmark_box = QGroupBox("Стресс-тест и сравнение времени")
        benchmark_layout = QVBoxLayout(benchmark_box)

        benchmark_form = QFormLayout()

        self.line_count = self.make_spin(1, 1_000_000, 300)
        self.circle_count = self.make_spin(1, 1_000_000, 150)

        benchmark_form.addRow("Количество линий:", self.line_count)
        benchmark_form.addRow("Количество окружностей:", self.circle_count)

        benchmark_layout.addLayout(benchmark_form)

        self.benchmark_button = QPushButton("Запустить измерение")
        self.benchmark_label = QLabel("")
        self.benchmark_label.setWordWrap(True)

        benchmark_layout.addWidget(self.benchmark_button)
        benchmark_layout.addWidget(self.benchmark_label)

        panel.addWidget(benchmark_box)

        panel.addStretch(1)

        self.canvas = RasterCanvas()
        main_layout.addWidget(self.canvas, 1)

        self.algorithm.currentIndexChanged.connect(self.update_mode)
        self.draw_button.clicked.connect(self.draw)
        self.clear_button.clicked.connect(self.clear)
        self.scale.currentTextChanged.connect(self.change_scale)
        self.benchmark_button.clicked.connect(self.measure_algorithms)

        self.line_count.valueChanged.connect(self.update_benchmark_description)
        self.circle_count.valueChanged.connect(self.update_benchmark_description)

        self.update_benchmark_description()

        self.update_mode()
        self.draw()

    @staticmethod
    def make_spin(minimum, maximum, value):
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(value)
        return spin

    def update_mode(self):
        circle_mode = self.algorithm.currentIndex() == 3
        self.x1.setEnabled(not circle_mode)
        self.y1.setEnabled(not circle_mode)
        self.radius.setEnabled(circle_mode)

        descriptions = [
            "Пошаговый: на каждом шаге вычисляется координата по уравнению прямой и округляется до ближайшей целой.",
            "ЦДА: координаты изменяются на постоянные дробные приращения, после каждого шага выполняется округление.",
            "Брезенхем: положение следующего пикселя выбирается по целочисленной ошибке без вычисления дробного наклона.",
            "Окружность Брезенхема: решение о переходе к следующему пикселю принимается по целочисленной функции ошибки; используются восемь симметричных точек."
        ]
        self.algorithm_description.setText(descriptions[self.algorithm.currentIndex()])

    def draw(self):
        x0 = self.x0.value()
        y0 = self.y0.value()
        x1 = self.x1.value()
        y1 = self.y1.value()
        index = self.algorithm.currentIndex()

        start = perf_counter()
        if index == 0:
            pixels = step_line(x0, y0, x1, y1)
        elif index == 1:
            pixels = dda_line(x0, y0, x1, y1)
        elif index == 2:
            pixels = bresenham_line(x0, y0, x1, y1)
        else:
            pixels = bresenham_circle(x0, y0, self.radius.value())
        elapsed = (perf_counter() - start) * 1_000_000

        self.canvas.set_pixels(pixels)
        self.result_label.setText(
            f"Количество пикселей: {len(pixels)}\n"
            f"Время работы алгоритма: {elapsed:.2f} мкс\n"
            "Отрисовка интерфейса в это измерение не входит."
        )

    def clear(self):
        self.canvas.set_pixels(set())
        self.result_label.setText("Поле очищено.")

    def change_scale(self, value):
        self.canvas.set_cell_size(int(value))

    def update_benchmark_description(self):
        line_count = f"{self.line_count.value():,}".replace(",", " ")
        circle_count = f"{self.circle_count.value():,}".replace(",", " ")

        self.benchmark_label.setText(
            f"Будет обработано: {line_count} линий и {circle_count} окружностей."
        )
    

    def measure_algorithms(self):
        self.benchmark_button.setEnabled(False)
        QApplication.processEvents()
        try:
            line_count = self.line_count.value()
            circle_count = self.circle_count.value()

            results = run_benchmark(line_count, circle_count)


            lines = [
                f"Среднее время на одну линию ({results['line_count']} линий):",
                f"Пошаговый: {results['Пошаговый']:.2f} мкс",
                f"ЦДА: {results['ЦДА']:.2f} мкс",
                f"Брезенхем: {results['Брезенхем']:.2f} мкс",
                f"Среднее время на окружность ({results['circle_count']} окружностей):",
                f"Брезенхем: {results['Брезенхем (окружность)']:.2f} мкс"
            ]
            self.benchmark_label.setText("\n".join(lines))
        except Exception as error:
            QMessageBox.critical(self, "Ошибка измерения", str(error))
        finally:
            self.benchmark_button.setEnabled(True)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
