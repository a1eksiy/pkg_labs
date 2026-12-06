from .objects import Point, Pair, Segment, RegularPoligon, ConvexPolygon


def liang_barski(section: Segment, polygon: RegularPoligon) -> Segment:
    t_start = 0
    t_end = 1

    x_A = section.start.x
    x_B = section.end.x
    y_A = section.start.y
    y_B = section.end.y

    p = [(x_A - x_B), (x_B - x_A), (y_A - y_B), (y_B - y_A)]
    q = [
        (x_A - polygon.x_min),
        (polygon.x_max - x_A),
        (y_A - polygon.y_min),
        (polygon.y_max - y_A),
    ]

    for i in range(4):
        if p[i] == 0:
            if q[i] < 0:
                return Segment()
            else:
                continue

        elif p[i] > 0:
            t_end = min((q[i] / p[i]), t_end)
        else:  # p_i < 0
            t_start = max((q[i] / p[i]), t_start)

        if t_start > t_end:
            return Segment()

    result = Segment(
        start=Point((x_A + (x_B - x_A) * t_start), (y_A + (y_B - y_A) * t_start)),
        end=Point((x_A + (x_B - x_A) * t_end), (y_A + (y_B - y_A) * t_end)),
    )

    return result


def kirus_bek(section: Segment, polygon: ConvexPolygon) -> Segment:
    t_start = 0
    t_end = 1

    x_A = section.start.x
    x_B = section.end.x
    y_A = section.start.y
    y_B = section.end.y

    for current_side in polygon.sides:
        A_Ci = Segment(
            start=Point(section.start.x, section.start.y),
            end=Point(current_side.start.x, current_side.start.y),
        )

        p = section * current_side
        q = A_Ci * current_side

        if p == 0:
            if q < 0:
                return Segment()
            else:
                continue

        elif p > 0:
            t_end = min((q / p), t_end)
        else:  # p < 0
            t_start = max((q / p), t_start)

        if t_start > t_end:
            return Segment()

    result = Segment(
        start=Point((x_A + (x_B - x_A) * t_start), (y_A + (y_B - y_A) * t_start)),
        end=Point((x_A + (x_B - x_A) * t_end), (y_A + (y_B - y_A) * t_end)),
    )

    return result
