import random
from time import perf_counter

from raster_algorithms import step_line, dda_line, bresenham_line, bresenham_circle


def run_benchmark(line_count=300, circle_count=150):
    generator = random.Random(42)
    lines = []
    for _ in range(line_count):
        x0 = generator.randint(-100, 100)
        y0 = generator.randint(-100, 100)
        x1 = generator.randint(-100, 100)
        y1 = generator.randint(-100, 100)
        lines.append((x0, y0, x1, y1))

    circles = []
    for _ in range(circle_count):
        center_x = generator.randint(-40, 40)
        center_y = generator.randint(-40, 40)
        radius = generator.randint(5, 100)
        circles.append((center_x, center_y, radius))

    line_algorithms = {
        "Пошаговый": step_line,
        "ЦДА": dda_line,
        "Брезенхем": bresenham_line
    }
    results = {}

    for name, algorithm in line_algorithms.items():
        start = perf_counter()
        for line in lines:
            algorithm(*line)
        elapsed = perf_counter() - start
        results[name] = elapsed * 1_000_000 / line_count

    start = perf_counter()
    for circle in circles:
        bresenham_circle(*circle)
    elapsed = perf_counter() - start
    results["Брезенхем (окружность)"] = elapsed * 1_000_000 / circle_count

    results["line_count"] = line_count
    results["circle_count"] = circle_count
    return results
