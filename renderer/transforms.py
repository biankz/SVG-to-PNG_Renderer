import math
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Matrix:
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    def apply(self, x: float, y: float):
        return (
            self.a * x + self.c * y + self.e,
            self.b * x + self.d * y + self.f
        )

    def __matmul__(self, other: "Matrix") -> "Matrix":
        return Matrix(
            a=self.a * other.a + self.c * other.b,
            b=self.b * other.a + self.d * other.b,
            c=self.a * other.c + self.c * other.d,
            d=self.b * other.c + self.d * other.d,
            e=self.a * other.e + self.c * other.f + self.e,
            f=self.b * other.e + self.d * other.f + self.f
        )

    def determinant(self) -> float:
        return self.a * self.d - self.b * self.c

    def inverse(self) -> "Matrix":
        det = self.determinant()

        if det == 0:
            raise ValueError("Matrix is not invertible")

        return Matrix(
            a=self.d / det,
            b=-self.b / det,
            c=-self.c / det,
            d=self.a / det,
            e=(self.c * self.f - self.d * self.e) / det,
            f=(self.b * self.e - self.a * self.f) / det
        )

    @staticmethod
    def translation(tx: float, ty: float = 0) -> "Matrix":
        return Matrix(e=tx, f=ty)

    @staticmethod
    def scaling(
        sx: float,
        sy: float | None = None
    ) -> "Matrix":

        if sy is None:
            sy = sx

        return Matrix(a=sx, d=sy)

    @staticmethod
    def rotation(angle: float) -> "Matrix":
        radians = math.radians(angle)

        cos_angle = math.cos(radians)
        sin_angle = math.sin(radians)

        return Matrix(
            a=cos_angle,
            b=sin_angle,
            c=-sin_angle,
            d=cos_angle
        )

    @staticmethod
    def skew_x(angle: float) -> "Matrix":
        return Matrix(
            c=math.tan(math.radians(angle))
        )

    @staticmethod
    def skew_y(angle: float) -> "Matrix":
        return Matrix(
            b=math.tan(math.radians(angle))
        )

TRANSFORM_PATTERN = re.compile(
    r"([a-zA-Z]+)\s*\(([^()]*)\)"
)

NUMBER_PATTERN = (
    r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?"
)

def parse_transform_arguments(value: str) -> list[float]:
    value = value.strip()

    if not value:
        return []

    pattern = (
        NUMBER_PATTERN
        + r"(?:(?:\s*,\s*|\s+)"
        + NUMBER_PATTERN
        + r")*"
    )

    if not re.fullmatch(pattern, value):
        raise ValueError(
            f"Invalid transform arguments: {value}"
        )

    numbers = [
        float(number)
        for number in re.findall(NUMBER_PATTERN, value)
    ]

    if not all(math.isfinite(n) for n in numbers):
        raise ValueError("Non-finite transform argument")

    return numbers

def create_transform(
    name: str,
    args: list[float]
) -> Matrix:

    if name == "translate":
        if len(args) == 1:
            return Matrix.translation(args[0])

        if len(args) == 2:
            return Matrix.translation(args[0], args[1])

    elif name == "scale":
        if len(args) == 1:
            return Matrix.scaling(args[0])

        if len(args) == 2:
            return Matrix.scaling(args[0], args[1])

    elif name == "rotate":
        if len(args) == 1:
            return Matrix.rotation(args[0])

        if len(args) == 3:
            angle, cx, cy = args

            return (
                Matrix.translation(cx, cy)
                @ Matrix.rotation(angle)
                @ Matrix.translation(-cx, -cy)
            )

    elif name == "skewX":
        if len(args) == 1:
            return Matrix.skew_x(args[0])

    elif name == "skewY":
        if len(args) == 1:
            return Matrix.skew_y(args[0])

    elif name == "matrix":
        if len(args) == 6:
            return Matrix(*args)

    else:
        raise ValueError(
            f"Unsupported transformation: {name}"
        )

    raise ValueError(
        f"Invalid arguments for transformation: {name}"
    )

def parse_transform(value: str | None) -> Matrix:
    result = Matrix()

    if value is None:
        return result

    value = value.strip()

    if not value or value == "none":
        return result

    position = 0

    for match in TRANSFORM_PATTERN.finditer(value):

        separator = value[position:match.start()]

        if position == 0:
            valid_separator = not separator.strip()
        else:
            valid_separator = re.fullmatch(
                r"\s*,?\s*",
                separator
            ) is not None

        if not valid_separator:
            raise ValueError(
                f"Invalid transform syntax: {value}"
            )

        name = match.group(1)

        args = parse_transform_arguments(
            match.group(2)
        )

        matrix = create_transform(name, args)

        result = result @ matrix

        position = match.end()

    if position == 0 or value[position:].strip():
        raise ValueError(
            f"Invalid transform syntax: {value}"
        )

    return result

def viewbox_matrix(
    width: int,
    height: int,
    view_box: tuple[float, float, float, float] | None,
    preserve_aspect_ratio: str = "xMidYMid meet"
) -> Matrix:

    if view_box is None:
        return Matrix()

    min_x, min_y, vb_width, vb_height = view_box

    if vb_width <= 0 or vb_height <= 0:
        raise ValueError("Invalid viewBox dimensions")

    sx = width / vb_width
    sy = height / vb_height

    parts = preserve_aspect_ratio.strip().split()

    if not parts:
        raise ValueError("Invalid preserveAspectRatio")

    alignment = parts[0]
    mode = parts[1] if len(parts) == 2 else "meet"

    if len(parts) > 2 or mode not in ("meet", "slice"):
        raise ValueError("Invalid preserveAspectRatio")

    if alignment == "none":
        return (
            Matrix.scaling(sx, sy)
            @ Matrix.translation(-min_x, -min_y)
        )

    valid_alignments = {
        "xMinYMin",
        "xMidYMin",
        "xMaxYMin",
        "xMinYMid",
        "xMidYMid",
        "xMaxYMid",
        "xMinYMax",
        "xMidYMax",
        "xMaxYMax"
    }

    if alignment not in valid_alignments:
        raise ValueError(
            f"Invalid alignment: {alignment}"
        )

    if mode == "meet":
        scale = min(sx, sy)
    else:
        scale = max(sx, sy)

    scaled_width = vb_width * scale
    scaled_height = vb_height * scale

    remaining_x = width - scaled_width
    remaining_y = height - scaled_height

    x_alignment = alignment[:4]
    y_alignment = alignment[4:]

    x_factors = {
        "xMin": 0.0,
        "xMid": 0.5,
        "xMax": 1.0
    }

    y_factors = {
        "YMin": 0.0,
        "YMid": 0.5,
        "YMax": 1.0
    }

    offset_x = remaining_x * x_factors[x_alignment]
    offset_y = remaining_y * y_factors[y_alignment]

    return (
        Matrix.translation(offset_x, offset_y)
        @ Matrix.scaling(scale)
        @ Matrix.translation(-min_x, -min_y)
    )
