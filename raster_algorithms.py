import math


def _nearest(value):
    return math.floor(value + 0.5)


def step_line(x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    pixels = set()

    if abs(dx) >= abs(dy):
        if dx == 0:
            return {(x0, y0)}
        direction = 1 if dx > 0 else -1
        for i in range(abs(dx) + 1):
            x = x0 + i * direction
            y = y0 + dy * (x - x0) / dx
            pixels.add((x, _nearest(y)))
    else:
        direction = 1 if dy > 0 else -1
        for i in range(abs(dy) + 1):
            y = y0 + i * direction
            x = x0 + dx * (y - y0) / dy
            pixels.add((_nearest(x), y))

    return pixels


def dda_line(x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy))
    if steps == 0:
        return {(x0, y0)}

    x_step = dx / steps
    y_step = dy / steps
    x = float(x0)
    y = float(y0)
    pixels = set()

    for _ in range(steps + 1):
        pixels.add((_nearest(x), _nearest(y)))
        x += x_step
        y += y_step

    return pixels


def bresenham_line(x0, y0, x1, y1):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx - dy
    pixels = set()

    while True:
        pixels.add((x0, y0))
        if x0 == x1 and y0 == y1:
            break

        doubled_error = 2 * error
        if doubled_error > -dy:
            error -= dy
            x0 += sx
        if doubled_error < dx:
            error += dx
            y0 += sy

    return pixels


def bresenham_circle(center_x, center_y, radius):
    if radius < 0:
        raise ValueError("Радиус не может быть отрицательным")
    if radius == 0:
        return {(center_x, center_y)}

    x = 0
    y = radius
    decision = 3 - 2 * radius
    pixels = set()

    while x <= y:
        pixels.update({
            (center_x + x, center_y + y),
            (center_x - x, center_y + y),
            (center_x + x, center_y - y),
            (center_x - x, center_y - y),
            (center_x + y, center_y + x),
            (center_x - y, center_y + x),
            (center_x + y, center_y - x),
            (center_x - y, center_y - x)
        })

        if decision < 0:
            decision += 4 * x + 6
        else:
            decision += 4 * (x - y) + 10
            y -= 1
        x += 1

    return pixels
