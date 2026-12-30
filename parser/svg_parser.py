import math
import re
import warnings
import xml.etree.ElementTree as ET
from .path_parser import parse_path_data

from dataclasses import replace

from .models import (
    Scene,
    Shape,
    Style,
    Rectangle,
    Circle,
    Ellipse,
    Line,
    Polyline,
    Polygon,
    Group,
    Path
)
from .units import parse_length
from .colors import parse_color


class SVGParser:
    def __init__(self):
        self.width = 0
        self.height = 0

    @staticmethod
    def get_tag(element):
        return element.tag.split("}")[-1]

    def parse(self, filename: str) -> Scene:
        tree = ET.parse(filename)
        root = tree.getroot()

        if self.get_tag(root) != "svg":
            raise ValueError("Root element must be svg")

        view_box = self.parse_view_box(root.get("viewBox"))

        default_width = view_box[2] if view_box else 300
        default_height = view_box[3] if view_box else 150

        width = math.ceil(
            parse_length(root.get("width"), default_width)
        )

        height = math.ceil(
            parse_length(root.get("height"), default_height)
        )

        if width <= 0 or height <= 0:
            raise ValueError("Invalid SVG dimensions")

        self.width = view_box[2] if view_box else width
        self.height = view_box[3] if view_box else height

        scene = Scene(
            width=width,
            height=height,
            view_box=view_box,
            preserve_aspect_ratio=root.get(
                "preserveAspectRatio",
                "xMidYMid meet"
            ),
            root_transform=root.get("transform", "")
        )

        root_style = self.parse_style(root, Style())

        root_group = Group(style=root_style)

        for element in root:
            shape = self.parse_element(element, root_style)

            if shape is not None:
                root_group.children.append(shape)

        scene.shapes.append(root_group)

        return scene

    @staticmethod
    def parse_view_box(value):
        if value is None:
            return None

        numbers = [
            float(number)
            for number in re.split(r"[\s,]+", value.strip())
        ]

        if len(numbers) != 4:
            raise ValueError("viewBox requires four numbers")

        if not all(math.isfinite(n) for n in numbers):
            raise ValueError("Non-finite viewBox value")

        if numbers[2] <= 0 or numbers[3] <= 0:
            raise ValueError("Invalid viewBox dimensions")

        return tuple(numbers)

    @staticmethod
    def parse_points(value: str) -> list[tuple[float, float]]:
        value = value.strip()

        if not value:
            return []

        numbers = [
            float(number)
            for number in re.split(r"[\s,]+", value)
        ]

        if len(numbers) % 2 != 0:
            raise ValueError(
                "Points must contain pairs of coordinates"
            )

        if not all(math.isfinite(n) for n in numbers):
            raise ValueError("Invalid point coordinates")

        return [
            (numbers[i], numbers[i + 1])
            for i in range(0, len(numbers), 2)
        ]


    def parse_style(self, element, inherited):
        style = replace(inherited)

        # Opacity applies to an element or group as a whole.
        # It is not inherited like fill or stroke.
        style.opacity = 1.0

        properties = dict(element.attrib)

        # Inline CSS overrides presentation attributes.
        inline_style = element.get("style", "")

        for declaration in inline_style.split(";"):
            if ":" in declaration:
                key, value = declaration.split(":", 1)
                properties[key.strip()] = value.strip()

        if "fill" in properties:
            if properties["fill"] != "inherit":
                style.fill = parse_color(properties["fill"])

        if "stroke" in properties:
            if properties["stroke"] != "inherit":
                style.stroke = parse_color(properties["stroke"])

        if "stroke-width" in properties:
            if properties["stroke-width"] != "inherit":
                style.stroke_width = parse_length(
                    properties["stroke-width"],
                    reference=self.diagonal_reference()
                )

        if style.stroke_width < 0:
            raise ValueError("Negative stroke width")

        if "stroke-linecap" in properties:
            value = properties["stroke-linecap"].strip().lower()

            if value != "inherit":
                if value not in ("butt", "round", "square"):
                    raise ValueError(
                        f"Invalid stroke-linecap: {value}"
                    )

                style.stroke_linecap = value

        if "stroke-linejoin" in properties:
            value = properties["stroke-linejoin"].strip().lower()

            if value != "inherit":
                if value not in ("miter", "round", "bevel"):
                    raise ValueError(
                        f"Invalid stroke-linejoin: {value}"
                    )

                style.stroke_linejoin = value

        if "stroke-miterlimit" in properties:
            value = properties["stroke-miterlimit"].strip()

            if value != "inherit":
                limit = float(value)

                if not math.isfinite(limit) or limit < 1:
                    raise ValueError(
                        "Stroke miter limit must be at least 1"
                    )

                style.stroke_miterlimit = limit

        for attribute in (
            "opacity",
            "fill-opacity",
            "stroke-opacity"
        ):
            if attribute in properties:
                value = properties[attribute]

                if value == "inherit":
                    setattr(
                        style,
                        attribute.replace("-", "_"),
                        getattr(
                            inherited,
                            attribute.replace("-", "_")
                        )
                    )
                    continue

                if value.endswith("%"):
                    opacity = float(value[:-1]) / 100
                else:
                    opacity = float(value)

                opacity = max(0.0, min(1.0, opacity))

                setattr(
                    style,
                    attribute.replace("-", "_"),
                    opacity
                )

        return style

    def diagonal_reference(self):
        return math.hypot(self.width, self.height) / math.sqrt(2)

    def parse_element(
        self,
        element,
        inherited_style: Style
    ) -> Shape | None:

        tag = self.get_tag(element)

        if tag in ("defs", "title", "desc", "metadata"):
            return None

        if tag not in ("g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"):
            warnings.warn(f"Unsupported SVG element: {tag}")
            return None

        style = self.parse_style(element, inherited_style)
        transform = element.get("transform", "")

        common = {
            "style": style,
            "transform": transform,
        }

        def horizontal(name):
            return parse_length(
                element.get(name),
                reference=self.width
            )

        def vertical(name):
            return parse_length(
                element.get(name),
                reference=self.height
            )

        if tag == "rect":
            shape = Rectangle(
                x=horizontal("x"),
                y=vertical("y"),
                width=horizontal("width"),
                height=vertical("height"),
                **common
            )

            if shape.width < 0 or shape.height < 0:
                raise ValueError("Invalid rectangle dimensions")

            return shape

        if tag == "circle":
            shape = Circle(
                cx=horizontal("cx"),
                cy=vertical("cy"),
                r=parse_length(
                    element.get("r"),
                    reference=self.diagonal_reference()
                ),
                **common
            )

            if shape.r < 0:
                raise ValueError("Negative circle radius")

            return shape

        if tag == "ellipse":
            shape = Ellipse(
                cx=horizontal("cx"),
                cy=vertical("cy"),
                rx=horizontal("rx"),
                ry=vertical("ry"),
                **common
            )

            if shape.rx < 0 or shape.ry < 0:
                raise ValueError("Invalid ellipse radius")

            return shape

        if tag == "g":
            group = Group(**common)

            for child in element:
                shape = self.parse_element(child, style)

                if shape is not None:
                    group.children.append(shape)

            return group

        if tag == "line":
            return Line(
                x1=horizontal("x1"),
                y1=vertical("y1"),
                x2=horizontal("x2"),
                y2=vertical("y2"),
                **common
            )

        if tag == "polyline":
            return Polyline(
                points=self.parse_points(
                    element.get("points", "")
                ),
                **common
            )

        if tag == "polygon":
            return Polygon(
                points=self.parse_points(
                    element.get("points", "")
                ),
                **common
            )

        if tag == "path":
            return Path(
                commands=parse_path_data(
                    element.get("d", "")
                ),
                **common
            )

        return None
