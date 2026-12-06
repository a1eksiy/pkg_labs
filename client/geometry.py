import math


def parse_polygon(text):
    points = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        values = line.replace(',', ' ').replace(';', ' ').split()
        if len(values) != 2:
            raise ValueError(f'Строка {line_number}: необходимо указать две координаты x и y')
        try:
            point = (float(values[0]), float(values[1]))
        except ValueError as error:
            raise ValueError(f'Строка {line_number}: координаты должны быть числами') from error
        if not all(math.isfinite(value) for value in point):
            raise ValueError(f'Строка {line_number}: координаты должны быть конечными числами')
        points.append(point)
    return points


def validate_convex_polygon(points, eps=1e-9):
    if len(points) < 3:
        raise ValueError('Многоугольник должен содержать не менее трёх вершин')
    for index, point in enumerate(points):
        for other in points[index + 1:]:
            if math.hypot(point[0] - other[0], point[1] - other[1]) <= eps:
                raise ValueError('Вершины многоугольника не должны совпадать')
    area = 0.0
    signs = []
    for index, point in enumerate(points):
        next_point = points[(index + 1) % len(points)]
        after = points[(index + 2) % len(points)]
        area += point[0] * next_point[1] - next_point[0] * point[1]
        cross = (
            (next_point[0] - point[0]) * (after[1] - next_point[1])
            - (next_point[1] - point[1]) * (after[0] - next_point[0])
        )
        if abs(cross) > eps:
            signs.append(1 if cross > 0 else -1)
    if abs(area) <= eps:
        raise ValueError('Площадь многоугольника должна быть ненулевой')
    if not signs or min(signs) != max(signs):
        raise ValueError('Вершины должны задавать выпуклый многоугольник в порядке обхода')
    direction = 1 if area > 0 else -1
    for index, point in enumerate(points):
        next_point = points[(index + 1) % len(points)]
        for other in points:
            cross = (
                (next_point[0] - point[0]) * (other[1] - point[1])
                - (next_point[1] - point[1]) * (other[0] - point[0])
            )
            if direction * cross < -eps:
                raise ValueError('Вершины должны задавать выпуклый многоугольник в порядке обхода')
    return True


def random_convex_polygon(count=5, center=(0.0, 0.0), radius=60.0):
    count = max(3, min(12, int(count)))
    start_angle = math.radians(15.0)
    points = []
    for index in range(count):
        angle = start_angle + 2.0 * math.pi * index / count
        x_radius = radius * random_factor(0.8, 1.0)
        y_radius = radius * random_factor(0.8, 1.0)
        points.append((center[0] + x_radius * math.cos(angle), center[1] + y_radius * math.sin(angle)))
    try:
        validate_convex_polygon(points)
        return points
    except ValueError:
        return [
            (center[0] + radius * math.cos(start_angle + 2.0 * math.pi * index / count),
             center[1] + radius * math.sin(start_angle + 2.0 * math.pi * index / count))
            for index in range(count)
        ]


def random_factor(low, high):
    import random
    return random.uniform(low, high)


def format_polygon(points):
    return '\n'.join(f'{x:.6g} {y:.6g}' for x, y in points)


def rectangle_points(xmin, ymin, xmax, ymax):
    if not all(math.isfinite(value) for value in (xmin, ymin, xmax, ymax)):
        raise ValueError('Координаты прямоугольника должны быть конечными числами')
    if xmin >= xmax or ymin >= ymax:
        raise ValueError('Должно выполняться xmin < xmax и ymin < ymax')
    return [(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)]


def segment_length(segment):
    return math.hypot(segment[2] - segment[0], segment[3] - segment[1])


def format_segment(segment):
    if segment is None:
        return '—'
    return f'({segment[0]:.6g}; {segment[1]:.6g}) — ({segment[2]:.6g}; {segment[3]:.6g})'
