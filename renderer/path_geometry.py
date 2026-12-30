from dataclasses import dataclass

from parser.models import Path
from .geometry import Point

@dataclass
class Subpath:
    points: list[Point]
    closed: bool = False

def path_to_subpaths(path: Path) -> list[Subpath]:
    subpaths = []

    current_x = 0.0
    current_y = 0.0

    active = None

    for instruction in path.commands:

        command = instruction.command
        args = instruction.args

        relative = command.islower()
        operation = command.upper()

        # Move to
        if operation == "M":

            x, y = args

            if relative:
                x += current_x
                y += current_y

            current_x = x
            current_y = y

            active = Subpath(
                points=[(current_x, current_y)]
            )

            subpaths.append(active)

            continue

        # Close path
        if operation == "Z":

            if active is not None:
                active.closed = True

                current_x, current_y = active.points[0]

                active = None

            continue

        # Continue drawing after a closed subpath
        if active is None:

            active = Subpath(
                points=[(current_x, current_y)]
            )

            subpaths.append(active)

        # Line to
        if operation == "L":

            x, y = args

            if relative:
                x += current_x
                y += current_y

            current_x = x
            current_y = y

        # Horizontal line
        elif operation == "H":

            x = args[0]

            if relative:
                x += current_x

            current_x = x

        # Vertical line
        elif operation == "V":

            y = args[0]

            if relative:
                y += current_y

            current_y = y

        else:
            raise ValueError(
                f"Unsupported path command: {command}"
            )

        active.points.append(
            (current_x, current_y)
        )

    return subpaths
