import math
from parser.models import (
    Rectangle,
    Circle,
    Ellipse,
    Line,
    Polyline,
    Polygon,
    Shape,
    Style
)
from .transforms import Matrix

Point = tuple[float, float]

def transform_points(
    points: list[Point],
    matrix: Matrix
) -> list[Point]:

    return [
        matrix.apply(x, y)
        for x, y in points
    ]

def ellipse_points(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    scale: float = 1.0
) -> list[Point]:

    max_radius = max(rx, ry) * scale

    segments = max(
        16,
        math.ceil(
            math.pi * math.sqrt(max_radius / 0.2)
        )
    )

    points = []

    for i in range(segments):
        angle = 2 * math.pi * i / segments

        points.append((
            cx + rx * math.cos(angle),
            cy + ry * math.sin(angle)
        ))

    return points

def shape_outline(shape: Shape, scale: float = 1.0):
    if isinstance(shape, Rectangle):

        if shape.width <= 0 or shape.height <= 0:
            return [], True

        return [
            (shape.x, shape.y),
            (shape.x + shape.width, shape.y),
            (shape.x + shape.width, shape.y + shape.height),
            (shape.x, shape.y + shape.height)
        ], True

    if isinstance(shape, Circle):

        if shape.r <= 0:
            return [], True

        return ellipse_points(
            shape.cx,
            shape.cy,
            shape.r,
            shape.r,
            scale
        ), True

    if isinstance(shape, Ellipse):

        if shape.rx <= 0 or shape.ry <= 0:
            return [], True

        return ellipse_points(
            shape.cx,
            shape.cy,
            shape.rx,
            shape.ry,
            scale
        ), True

    if isinstance(shape, Line):
        return [
            (shape.x1, shape.y1),
            (shape.x2, shape.y2)
        ], False

    if isinstance(shape, Polyline):
        return shape.points, False

    if isinstance(shape, Polygon):
        return shape.points, True

    raise ValueError(
        f"Unsupported geometry: {type(shape).__name__}"
    )

def segment_outline(
    start: Point,
    end: Point,
    half: float,
    start_cap: str,
    end_cap: str
) -> list[Point]:

    x1, y1 = start
    x2, y2 = end

    dx = x2 - x1
    dy = y2 - y1

    length = math.hypot(dx, dy)

    if length == 0:
        return []

    ux = dx / length
    uy = dy / length

    nx = -uy * half
    ny = ux * half

    if start_cap == "square":
        x1 -= ux * half
        y1 -= uy * half

    if end_cap == "square":
        x2 += ux * half
        y2 += uy * half

    return [
        (x1 + nx, y1 + ny),
        (x2 + nx, y2 + ny),
        (x2 - nx, y2 - ny),
        (x1 - nx, y1 - ny)
    ]

def join_outline(
    previous: Point,
    vertex: Point,
    following: Point,
    style: Style,
    scale: float = 1.0
) -> list[Point]:

    half = style.stroke_width / 2

    ax, ay = previous
    bx, by = vertex
    cx, cy = following

    dx1 = bx - ax
    dy1 = by - ay

    dx2 = cx - bx
    dy2 = cy - by

    length1 = math.hypot(dx1, dy1)
    length2 = math.hypot(dx2, dy2)

    if length1 == 0 or length2 == 0:
        return []

    ux1 = dx1 / length1
    uy1 = dy1 / length1

    ux2 = dx2 / length2
    uy2 = dy2 / length2

    if style.stroke_linejoin == "round":
        return ellipse_points(
            bx, by, half, half, scale
        )

    cross = ux1 * uy2 - uy1 * ux2

    if abs(cross) < 1e-10:
        return []

    side = -1 if cross > 0 else 1

    p1 = (
        bx - side * uy1 * half,
        by + side * ux1 * half
    )

    p2 = (
        bx - side * uy2 * half,
        by + side * ux2 * half
    )

    if style.stroke_linejoin == "bevel":
        return [vertex, p1, p2]

    offset_x = p2[0] - p1[0]
    offset_y = p2[1] - p1[1]

    t = (
        offset_x * uy2 - offset_y * ux2
    ) / cross

    miter = (
        p1[0] + t * ux1,
        p1[1] + t * uy1
    )

    miter_length = math.hypot(
        miter[0] - bx,
        miter[1] - by
    )

    if miter_length > style.stroke_miterlimit * half:
        return [vertex, p1, p2]

    return [vertex, p1, miter, p2]

def stroke_regions(
    points: list[Point],
    style: Style,
    closed: bool = False,
    scale: float = 1.0
):
    if style.stroke is None or style.stroke_width <= 0:
        return

    half = style.stroke_width / 2

    clean_points = []

    for point in points:
        if not clean_points or point != clean_points[-1]:
            clean_points.append(point)

    if closed and len(clean_points) > 1:
        if clean_points[0] == clean_points[-1]:
            clean_points.pop()

    count = len(clean_points)

    if count == 0:
        return

    if count == 1:
        if closed:
            return

        x, y = clean_points[0]

        if style.stroke_linecap == "round":
            yield ellipse_points(
                x, y, half, half, scale
            )

        elif style.stroke_linecap == "square":
            yield [
                (x - half, y - half),
                (x + half, y - half),
                (x + half, y + half),
                (x - half, y + half)
            ]

        return

    segments = list(
        zip(clean_points, clean_points[1:])
    )

    if closed:
        segments.append(
            (clean_points[-1], clean_points[0])
        )

    # Segment geometry
    for i, (start, end) in enumerate(segments):

        start_cap = "butt"
        end_cap = "butt"

        if not closed:
            if i == 0:
                start_cap = style.stroke_linecap

            if i == len(segments) - 1:
                end_cap = style.stroke_linecap

        outline = segment_outline(
            start,
            end,
            half,
            start_cap,
            end_cap
        )

        if outline:
            yield outline

    # Round caps
    if not closed and style.stroke_linecap == "round":

        for x, y in (clean_points[0], clean_points[-1]):
            yield ellipse_points(
                x, y, half, half, scale
            )

    # Join geometry
    if count >= 3:

        if closed:
            indices = range(count)
        else:
            indices = range(1, count - 1)

        for i in indices:

            outline = join_outline(
                clean_points[(i - 1) % count],
                clean_points[i],
                clean_points[(i + 1) % count],
                style,
                scale
            )

            if outline:
                yield outline
