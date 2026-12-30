from dataclasses import dataclass
from parser.models import Path
from .geometry import Point
import math

@dataclass
class Subpath:
    points: list[Point]
    closed: bool = False

def midpoint(p1: Point, p2: Point) -> Point:
    return (
        (p1[0] + p2[0]) / 2,
        (p1[1] + p2[1]) / 2
    )

def reflect_point(
    point: Point,
    center: Point
) -> Point:
    return (
        2 * center[0] - point[0],
        2 * center[1] - point[1]
    )

def flatten_quadratic(
    start: Point,
    control: Point,
    end: Point,
    tolerance: float = 0.25
) -> list[Point]:

    points = []

    def subdivide(p0, p1, p2, depth):
        middle = midpoint(p0, p2)

        distance = math.hypot(
            p1[0] - middle[0],
            p1[1] - middle[1]
        )

        if distance <= 2 * tolerance or depth >= 16:
            points.append(p2)
            return

        p01 = midpoint(p0, p1)
        p12 = midpoint(p1, p2)
        p012 = midpoint(p01, p12)

        subdivide(p0, p01, p012, depth + 1)
        subdivide(p012, p12, p2, depth + 1)

    subdivide(start, control, end, 0)

    return points

def flatten_cubic(
    start: Point,
    control1: Point,
    control2: Point,
    end: Point,
    tolerance: float = 0.25
) -> list[Point]:

    points = []

    def subdivide(p0, p1, p2, p3, depth):

        dx = p3[0] - p0[0]
        dy = p3[1] - p0[1]

        distance1 = math.hypot(
            p1[0] - (p0[0] + dx / 3),
            p1[1] - (p0[1] + dy / 3)
        )

        distance2 = math.hypot(
            p2[0] - (p0[0] + 2 * dx / 3),
            p2[1] - (p0[1] + 2 * dy / 3)
        )

        if (
            max(distance1, distance2) <= tolerance
            or depth >= 16
        ):
            points.append(p3)
            return

        p01 = midpoint(p0, p1)
        p12 = midpoint(p1, p2)
        p23 = midpoint(p2, p3)

        p012 = midpoint(p01, p12)
        p123 = midpoint(p12, p23)

        p0123 = midpoint(p012, p123)

        subdivide(
            p0, p01, p012, p0123,
            depth + 1
        )

        subdivide(
            p0123, p123, p23, p3,
            depth + 1
        )

    subdivide(
        start,
        control1,
        control2,
        end,
        0
    )

    return points

def flatten_arc(
    start: Point,
    rx: float,
    ry: float,
    rotation: float,
    large_arc: bool,
    sweep: bool,
    end: Point,
    tolerance: float = 0.25
) -> list[Point]:

    if start == end:
        return []

    rx = abs(rx)
    ry = abs(ry)

    if rx == 0 or ry == 0:
        return [end]

    x1, y1 = start
    x2, y2 = end

    phi = math.radians(rotation % 360)

    cos_phi = math.cos(phi)
    sin_phi = math.sin(phi)

    # Transform the endpoints.
    dx = (x1 - x2) / 2
    dy = (y1 - y2) / 2

    xp = cos_phi * dx + sin_phi * dy
    yp = -sin_phi * dx + cos_phi * dy

    # Correct radii if the ellipse is too small.
    radius_check = (
        (xp / rx) ** 2
        + (yp / ry) ** 2
    )

    if radius_check > 1:

        factor = math.sqrt(radius_check)

        rx *= factor
        ry *= factor

    # Calculate the transformed ellipse center.
    rx2 = rx * rx
    ry2 = ry * ry

    numerator = (
        rx2 * ry2
        - rx2 * yp * yp
        - ry2 * xp * xp
    )

    denominator = (
        rx2 * yp * yp
        + ry2 * xp * xp
    )

    if denominator == 0:
        return [end]

    coefficient = math.sqrt(
        max(0.0, numerator / denominator)
    )

    if large_arc == sweep:
        coefficient = -coefficient

    cxp = coefficient * rx * yp / ry
    cyp = -coefficient * ry * xp / rx

    # Transform the center back.
    cx = (
        cos_phi * cxp
        - sin_phi * cyp
        + (x1 + x2) / 2
    )

    cy = (
        sin_phi * cxp
        + cos_phi * cyp
        + (y1 + y2) / 2
    )

    # Calculate the starting and ending vectors.
    ux = (xp - cxp) / rx
    uy = (yp - cyp) / ry

    vx = (-xp - cxp) / rx
    vy = (-yp - cyp) / ry

    start_angle = math.atan2(uy, ux)

    delta_angle = math.atan2(
        ux * vy - uy * vx,
        ux * vx + uy * vy
    )

    if not sweep and delta_angle > 0:
        delta_angle -= 2 * math.pi

    elif sweep and delta_angle < 0:
        delta_angle += 2 * math.pi

    # Determine the number of segments.
    radius = max(rx, ry)

    max_step = 4 * math.asin(
        math.sqrt(
            min(1.0, tolerance / (2 * radius))
        )
    )

    max_step = min(max_step, math.pi / 2)

    segments = max(
        1,
        min(
            65536,
            math.ceil(
                abs(delta_angle) / max_step
            )
        )
    )

    points = []

    for i in range(1, segments):

        angle = (
            start_angle
            + delta_angle * i / segments
        )

        ex = rx * math.cos(angle)
        ey = ry * math.sin(angle)

        x = (
            cx
            + cos_phi * ex
            - sin_phi * ey
        )

        y = (
            cy
            + sin_phi * ex
            + cos_phi * ey
        )

        points.append((x, y))

    points.append(end)

    return points

def path_to_subpaths(
    path: Path,
    tolerance: float = 0.25
) -> list[Subpath]:

    subpaths = []

    current = (0.0, 0.0)
    active = None

    last_quadratic_control = None
    last_cubic_control = None

    for command in path.commands:

        name = command.command.upper()
        relative = command.command.islower()
        args = command.args

        x, y = current

        def resolve(px, py):
            if relative:
                return x + px, y + py

            return px, py

        if name not in ("Q", "T"):
            last_quadratic_control = None

        if name not in ("C", "S"):
            last_cubic_control = None

        if name == "M":

            current = resolve(args[0], args[1])

            active = Subpath(
                points=[current]
            )

            subpaths.append(active)

            continue

        if name == "Z":

            if active is not None:
                active.closed = True
                current = active.points[0]
                active = None

            continue

        if active is None:
            active = Subpath(
                points=[current]
            )

            subpaths.append(active)

        if name == "L":

            current = resolve(args[0], args[1])

        elif name == "H":

            current = (
                x + args[0] if relative else args[0],
                y
            )

        elif name == "V":

            current = (
                x,
                y + args[0] if relative else args[0]
            )

        elif name == "Q":

            control = resolve(
                args[0],
                args[1]
            )

            end = resolve(
                args[2],
                args[3]
            )

            active.points.extend(
                flatten_quadratic(
                    current,
                    control,
                    end,
                    tolerance
                )
            )

            current = end
            last_quadratic_control = control

            continue

        elif name == "T":

            if last_quadratic_control is None:
                control = current

            else:
                control = reflect_point(
                    last_quadratic_control,
                    current
                )

            end = resolve(args[0], args[1])

            active.points.extend(
                flatten_quadratic(
                    current,
                    control,
                    end,
                    tolerance
                )
            )

            current = end
            last_quadratic_control = control

            continue

        elif name == "C":

            control1 = resolve(args[0], args[1])
            control2 = resolve(args[2], args[3])
            end = resolve(args[4], args[5])

            active.points.extend(
                flatten_cubic(
                    current,
                    control1,
                    control2,
                    end,
                    tolerance
                )
            )

            current = end
            last_cubic_control = control2

            continue

        elif name == "S":

            if last_cubic_control is None:
                control1 = current

            else:
                control1 = reflect_point(
                    last_cubic_control,
                    current
                )

            control2 = resolve(args[0], args[1])
            end = resolve(args[2], args[3])

            active.points.extend(
                flatten_cubic(
                    current,
                    control1,
                    control2,
                    end,
                    tolerance
                )
            )

            current = end
            last_cubic_control = control2

            continue

        elif name == "A":

            rx = args[0]
            ry = args[1]
            rotation = args[2]

            large_arc = bool(args[3])
            sweep = bool(args[4])

            end = resolve(
                args[5],
                args[6]
            )

            active.points.extend(
                flatten_arc(
                    current,
                    rx,
                    ry,
                    rotation,
                    large_arc,
                    sweep,
                    end,
                    tolerance
                )
            )

            current = end

            continue

        else:
            raise ValueError(
                f"Unsupported path command: {name}"
            )

        active.points.append(current)

    return subpaths