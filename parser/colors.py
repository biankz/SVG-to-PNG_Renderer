from .models import Color

NAMED_COLORS = {
    "black": (0, 0, 0, 255),
    "white": (255, 255, 255, 255),
    "red": (255, 0, 0, 255),
    "green": (0, 128, 0, 255),
    "blue": (0, 0, 255, 255),
    "yellow": (255, 255, 0, 255),
    "orange": (255, 165, 0, 255),
    "purple": (128, 0, 128, 255),
    "gray": (128, 128, 128, 255),
    "grey": (128, 128, 128, 255),
    "cyan": (0, 255, 255, 255),
    "magenta": (255, 0, 255, 255),
    "transparent": (0, 0, 0, 0),
}

def parse_color(value: str) -> Color | None:
    value = value.strip().lower()

    if value == "none":
        return None

    if value in NAMED_COLORS:
        return NAMED_COLORS[value]

    if value.startswith("#"):
        hex_value = value[1:]

        if len(hex_value) in (3, 4):
            hex_value = "".join(
                char * 2 for char in hex_value
            )

        if len(hex_value) == 6:
            hex_value += "ff"

        if len(hex_value) != 8:
            raise ValueError(f"Invalid color: {value}")

        return tuple(
            int(hex_value[i:i + 2], 16)
            for i in range(0, 8, 2)
        )

    if value.startswith(("rgb(", "rgba(")):
        parts = value[value.index("(") + 1:-1].split(",")

        expected = 4 if value.startswith("rgba(") else 3

        if len(parts) != expected or not value.endswith(")"):
            raise ValueError(f"Invalid color: {value}")

        channels = []

        for part in parts[:3]:
            part = part.strip()

            if part.endswith("%"):
                number = float(part[:-1]) * 255 / 100
            else:
                number = float(part)

            channels.append(
                round(max(0, min(255, number)))
            )

        alpha = 255

        if len(parts) == 4:
            part = parts[3].strip()

            if part.endswith("%"):
                opacity = float(part[:-1]) / 100
            else:
                opacity = float(part)

            alpha = round(max(0, min(1, opacity)) * 255)

        return (*channels, alpha)

    raise ValueError(f"Unsupported color: {value}")
