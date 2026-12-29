import unittest
import tempfile

from pathlib import Path

from parser.models import Line, Polyline, Polygon
from parser.svg_parser import SVGParser


class TestStrokeParser(unittest.TestCase):

    def parse_svg(self, content):
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "test.svg"

            filename.write_text(
                content,
                encoding="utf-8"
            )

            return SVGParser().parse(str(filename))

    def test_parse_line(self):
        scene = self.parse_svg("""
            <svg width="200" height="100">
                <line x1="25%" y1="25%"
                      x2="150" y2="80"
                      stroke="red"
                      stroke-width="5"/>
            </svg>
        """)

        line = scene.shapes[0].children[0]

        self.assertIsInstance(line, Line)

        self.assertEqual(line.x1, 50)
        self.assertEqual(line.y1, 25)
        self.assertEqual(line.x2, 150)
        self.assertEqual(line.y2, 80)

        self.assertEqual(
            line.style.stroke,
            (255, 0, 0, 255)
        )

        self.assertEqual(line.style.stroke_width, 5)
        self.assertEqual(line.style.stroke_linecap, "butt")
        self.assertEqual(line.style.stroke_linejoin, "miter")
        self.assertEqual(line.style.stroke_miterlimit, 4)

    def test_parse_points(self):
        expected = [(10, 20), (30, 40)]

        for value in (
            "10,20 30,40",
            "10 20 30 40",
            "10,20,30,40"
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    SVGParser.parse_points(value),
                    expected
                )

        with self.assertRaises(ValueError):
            SVGParser.parse_points("10,20,30")

    def test_parse_polyline_and_polygon(self):
        scene = self.parse_svg("""
            <svg width="100" height="100">
                <polyline
                    points="10,10 50,50 80,20"
                    fill="none"
                    stroke="blue"/>

                <polygon
                    points="10,10 50,50 80,20"
                    fill="red"/>
            </svg>
        """)

        shapes = scene.shapes[0].children

        self.assertEqual(len(shapes), 2)

        self.assertIsInstance(shapes[0], Polyline)
        self.assertIsInstance(shapes[1], Polygon)

        expected = [
            (10, 10),
            (50, 50),
            (80, 20)
        ]

        self.assertEqual(shapes[0].points, expected)
        self.assertEqual(shapes[1].points, expected)

        self.assertIsNone(shapes[0].style.fill)

        self.assertEqual(
            shapes[1].style.fill,
            (255, 0, 0, 255)
        )

    def test_stroke_style_inheritance(self):
        scene = self.parse_svg("""
            <svg width="100" height="100">
                <g stroke="red"
                   stroke-width="8"
                   stroke-linecap="round"
                   stroke-linejoin="bevel"
                   stroke-miterlimit="2">

                    <polyline
                        points="10,10 50,50 80,20"/>

                </g>
            </svg>
        """)

        group = scene.shapes[0].children[0]
        polyline = group.children[0]

        self.assertEqual(
            polyline.style.stroke,
            (255, 0, 0, 255)
        )

        self.assertEqual(polyline.style.stroke_width, 8)
        self.assertEqual(polyline.style.stroke_linecap, "round")
        self.assertEqual(polyline.style.stroke_linejoin, "bevel")
        self.assertEqual(polyline.style.stroke_miterlimit, 2)

    def test_inline_style_override(self):
        scene = self.parse_svg("""
            <svg width="100" height="100">
                <polyline
                    points="10,10 50,50 80,20"
                    stroke-linecap="round"
                    stroke-linejoin="miter"
                    stroke-miterlimit="4"
                    style="
                        stroke-linecap: square;
                        stroke-linejoin: bevel;
                        stroke-miterlimit: 2
                    "/>
            </svg>
        """)

        polyline = scene.shapes[0].children[0]

        self.assertEqual(
            polyline.style.stroke_linecap,
            "square"
        )

        self.assertEqual(
            polyline.style.stroke_linejoin,
            "bevel"
        )

        self.assertEqual(
            polyline.style.stroke_miterlimit,
            2
        )

    def test_invalid_stroke_attributes(self):
        invalid_attributes = [
            'stroke-linecap="invalid"',
            'stroke-linejoin="invalid"',
            'stroke-miterlimit="0.5"',
            'stroke-miterlimit="nan"',
            'stroke-width="-5"'
        ]

        for attribute in invalid_attributes:
            with self.subTest(attribute=attribute):

                content = f"""
                    <svg width="100" height="100">
                        <line x1="10" y1="10"
                              x2="80" y2="80"
                              {attribute}/>
                    </svg>
                """

                with self.assertRaises(ValueError):
                    self.parse_svg(content)


if __name__ == "__main__":
    unittest.main()
