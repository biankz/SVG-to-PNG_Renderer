import math
import re
from .models import PathCommand

PATH_NUMBER = re.compile(
    r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?"
)

COMMAND_ARGUMENTS = {
    "M": 2,
    "L": 2,
    "H": 1,
    "V": 1,
    "Z": 0,
    "Q": 4,
    "T": 2,
    "C": 6,
    "S": 4,
    "A": 7,
}

def parse_path_data(value: str) -> list[PathCommand]:
    commands = []
    position = 0
    active = None

    length = len(value)

    def skip_spaces():
        nonlocal position

        while (
            position < length
            and value[position].isspace()
        ):
            position += 1

    while True:

        skip_spaces()

        if position >= length:
            break

        explicit = value[position].isalpha()

        if explicit:

            active = value[position]
            position += 1

            name = active.upper()

            if name not in COMMAND_ARGUMENTS:
                raise ValueError(
                    f"Unsupported path command: {active}"
                )

            if not commands and name != "M":
                raise ValueError(
                    "Path must begin with moveto"
                )

            if name == "Z":
                commands.append(
                    PathCommand(active, ())
                )

                active = None
                continue

        elif active is None:
            raise ValueError("Expected path command")

        name = active.upper()
        count = COMMAND_ARGUMENTS[name]

        args = []

        for index in range(count):

            skip_spaces()

            if (
                position < length
                and value[position] == ","
            ):

                if index == 0 and explicit:
                    raise ValueError(
                        "Unexpected comma"
                    )

                position += 1
                skip_spaces()

            if position >= length:
                raise ValueError(
                    f"Missing arguments for {active}"
                )

            if name == "A" and index in (3, 4):

                flag = value[position]

                if flag not in ("0", "1"):
                    raise ValueError(
                        "Arc flags must be 0 or 1"
                    )

                args.append(float(flag))
                position += 1

            else:

                match = PATH_NUMBER.match(
                    value,
                    position
                )

                if match is None:
                    raise ValueError(
                        f"Invalid argument for {active}"
                    )

                number = float(match.group())

                if not math.isfinite(number):
                    raise ValueError(
                        "Non-finite path argument"
                    )

                args.append(number)
                position = match.end()

        commands.append(
            PathCommand(active, tuple(args))
        )

        if active == "M":
            active = "L"

        elif active == "m":
            active = "l"

    return commands