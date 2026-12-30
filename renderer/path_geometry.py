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

        else:
            raise ValueError(
                f"Unsupported path command: {name}"
            )

        active.points.append(current)

    return subpaths