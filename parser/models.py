from dataclasses import dataclass, field

Color = tuple[int, int, int, int]

@dataclass
class Style:
    fill: Color | None = (0, 0, 0, 255)
    stroke: Color | None = None
    stroke_width: float = 1.0
    opacity: float = 1.0
    fill_opacity: float = 1.0
    stroke_opacity: float = 1.0
    stroke_linecap: str = "butt"
    stroke_linejoin: str = "miter"
    stroke_miterlimit: float = 4.0

@dataclass(kw_only=True)
class Shape:
    style: Style = field(default_factory=Style)
    transform: str = ""

@dataclass
class Rectangle(Shape):
    x: float = 0
    y: float = 0
    width: float = 0
    height: float = 0

@dataclass
class Circle(Shape):
    cx: float = 0
    cy: float = 0
    r: float = 0

@dataclass
class Ellipse(Shape):
    cx: float = 0
    cy: float = 0
    rx: float = 0
    ry: float = 0

@dataclass
class Line(Shape):
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0

@dataclass
class Polyline(Shape):
    points: list[tuple[float, float]] = field(
        default_factory=list
    )

@dataclass
class Polygon(Shape):
    points: list[tuple[float, float]] = field(
        default_factory=list
    )

@dataclass
class Group(Shape):
    children: list[Shape] = field(default_factory=list)

@dataclass
class Scene:
    width: int
    height: int
    view_box: tuple[float, float, float, float] | None = None
    shapes: list[Shape] = field(default_factory=list)
    preserve_aspect_ratio: str = "xMidYMid meet"
    root_transform: str = ""

@dataclass(frozen=True)
class PathCommand:
    command: str
    args: tuple[float, ...]

@dataclass
class Path(Shape):
    commands: list[PathCommand] = field(
        default_factory=list
    )
    