import math
import re
from .models import PathCommand

NUMBER_PATTERN = (
    r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?"
)

TOKEN_PATTERN = re.compile(
    NUMBER_PATTERN + r"|[a-zA-Z]"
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
    "S": 4
}

def tokenize_path(
    value: str
) -> list[str | float]:

    tokens = []
    position = 0

    for match in TOKEN_PATTERN.finditer(value):

        separator = value[position:match.start()]
        token = match.group()

        if not re.fullmatch(
            r"\s*(?:,\s*)?",
            separator
        ):
            raise ValueError(
                f"Invalid path syntax near: {separator}"
            )

        if "," in separator:
            if (
                not tokens
                or isinstance(tokens[-1], str)
                or token.isalpha()
            ):
                raise ValueError(
                    "Invalid comma in path data"
                )

        if token.isalpha():
            tokens.append(token)

        else:
            number = float(token)

            if not math.isfinite(number):
                raise ValueError(
                    "Non-finite path coordinate"
                )

            tokens.append(number)

        position = match.end()

    if value[position:].strip():
        raise ValueError(
            "Invalid characters in path data"
        )

    return tokens

def parse_path_data(value: str) -> list[PathCommand]:

    tokens = tokenize_path(value)

    if not tokens:
        return []

    if tokens[0] not in ("M", "m"):
        raise ValueError(
            "Path must begin with a move command"
        )

    commands = []
    command = None
    i = 0

    while i < len(tokens):

        if isinstance(tokens[i], str):
            command = tokens[i]
            i += 1

            if command.upper() not in COMMAND_ARGUMENTS:
                raise ValueError(
                    f"Unsupported path command: {command}"
                )

            if command.upper() == "Z":
                commands.append(
                    PathCommand(command, ())
                )

                command = None
                continue

        elif command is None:
            raise ValueError(
                "Missing path command"
            )

        argument_count = COMMAND_ARGUMENTS[
            command.upper()
        ]

        args = tokens[i:i + argument_count]

        if (
            len(args) != argument_count
            or any(isinstance(arg, str) for arg in args)
        ):
            raise ValueError(
                f"Invalid arguments for command {command}"
            )

        commands.append(
            PathCommand(command, tuple(args))
        )

        i += argument_count

        if command == "M":
            command = "L"

        elif command == "m":
            command = "l"

    return commands
