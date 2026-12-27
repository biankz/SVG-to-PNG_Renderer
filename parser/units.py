import re

UNIT_FACTORS = {
    "": 1.0,
    "px": 1.0,
    "in": 96.0,
    "cm": 96.0 / 2.54,
    "mm": 96.0 / 25.4,
    "pt": 96.0 / 72.0,
    "pc": 16.0,
}


def parse_length(
    value: str | None,
    default: float = 0.0,
    reference: float | None = None
) -> float:

    if value is None:
        return default

    match = re.fullmatch(
        r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)"
        r"(?:[eE][+-]?\d+)?)\s*([a-zA-Z%]*)",
        value.strip()
    )

    if not match:
        raise ValueError(f"Invalid SVG length: {value}")

    number = float(match.group(1))
    unit = match.group(2).lower()

    if unit == "%":
        if reference is None:
            raise ValueError(
                "Percentage requires a reference length"
            )

        return number / 100 * reference

    if unit not in UNIT_FACTORS:
        raise ValueError(f"Unsupported unit: {unit}")

    return number * UNIT_FACTORS[unit]
