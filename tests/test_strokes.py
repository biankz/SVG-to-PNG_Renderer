import unittest

from parser.models import (
    Rectangle,
    Circle,
    Ellipse,
    Line,
    Polyline,
    Polygon,
    Style
)

from renderer.canvas import Canvas

from renderer.shapes import (
    draw_rectangle,
    draw_circle,
    draw_ellipse,
    draw_line,
    draw_polyline,
    draw_polygon
)


class TestStrokes(unittest.TestCase):

    def setUp(self):
        self.canvas = Canvas(100, 100)
        self.red = (255, 0, 0, 255)
        self.blue = (0, 0, 255, 255)
        self.transparent = (0, 0, 0, 0)

    def test_line_without_stroke(self):
        line = Line(
            x1=20, y1=50,
            x2=80, y2=50,
            style=Style(stroke=None)
        )

        draw_line(self.canvas, line)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.transparent
        )

    def test_line_caps(self):
        for cap in ("butt", "round", "square"):
            with self.subTest(cap=cap):

                self.canvas.clear()

                line = Line(
                    x1=20, y1=50,
                    x2=80, y2=50,
                    style=Style(
                        stroke=self.red,
                        stroke_width=10,
                        stroke_linecap=cap
                    )
                )

                draw_line(self.canvas, line)

                self.assertEqual(
                    self.canvas.get_pixel(50, 50),
                    self.red
                )

                expected = (
                    self.transparent
                    if cap == "butt"
                    else self.red
                )

                self.assertEqual(
                    self.canvas.get_pixel(16, 49),
                    expected
                )

                expected_corner = (
                    self.red
                    if cap == "square"
                    else self.transparent
                )

                self.assertEqual(
                    self.canvas.get_pixel(16, 45),
                    expected_corner
                )

    def test_zero_length_line(self):
        for cap in ("butt", "round", "square"):
            with self.subTest(cap=cap):

                self.canvas.clear()

                line = Line(
                    x1=50, y1=50,
                    x2=50, y2=50,
                    style=Style(
                        stroke=self.red,
                        stroke_width=10,
                        stroke_linecap=cap
                    )
                )

                draw_line(self.canvas, line)

                expected = (
                    self.transparent
                    if cap == "butt"
                    else self.red
                )

                self.assertEqual(
                    self.canvas.get_pixel(50, 50),
                    expected
                )

    def test_polyline_open_stroke(self):
        polyline = Polyline(
            points=[(20, 70), (50, 20), (80, 70)],
            style=Style(
                fill=self.red,
                stroke=self.blue,
                stroke_width=6
            )
        )

        draw_polyline(self.canvas, polyline)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 70),
            self.transparent
        )

    def test_polygon_closed_stroke(self):
        polygon = Polygon(
            points=[(20, 70), (50, 20), (80, 70)],
            style=Style(
                fill=self.red,
                stroke=self.blue,
                stroke_width=6
            )
        )

        draw_polygon(self.canvas, polygon)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 70),
            self.blue
        )

    def test_concave_polygon(self):
        polygon = Polygon(
            points=[
                (10, 10),
                (80, 10),
                (80, 80),
                (50, 80),
                (50, 40),
                (30, 40),
                (30, 80),
                (10, 80)
            ],
            style=Style(fill=self.red)
        )

        draw_polygon(self.canvas, polygon)

        self.assertEqual(
            self.canvas.get_pixel(20, 60),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(40, 60),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(40, 20),
            self.red
        )

    def test_rectangle_stroke(self):
        rect = Rectangle(
            x=20, y=20,
            width=60, height=60,
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=10
            )
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(20, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(10, 50),
            self.transparent
        )

    def test_circle_stroke(self):
        circle = Circle(
            cx=50, cy=50, r=20,
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=8
            )
        )

        draw_circle(self.canvas, circle)

        self.assertEqual(
            self.canvas.get_pixel(70, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(80, 50),
            self.transparent
        )

    def test_ellipse_stroke(self):
        ellipse = Ellipse(
            cx=50, cy=50,
            rx=30, ry=15,
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=6
            )
        )

        draw_ellipse(self.canvas, ellipse)

        self.assertEqual(
            self.canvas.get_pixel(79, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 64),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.transparent
        )

    def test_fill_and_stroke_opacity(self):
        rect = Rectangle(
            x=20, y=20,
            width=60, height=60,
            style=Style(
                fill=self.red,
                stroke=self.blue,
                stroke_width=10,
                opacity=0.5
            )
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            (255, 0, 0, 128)
        )

        self.assertEqual(
            self.canvas.get_pixel(20, 50),
            (0, 0, 255, 128)
        )

    def test_stroke_joins(self):
        for join in ("miter", "round", "bevel"):
            with self.subTest(join=join):

                self.canvas.clear()

                polyline = Polyline(
                    points=[
                        (20, 50),
                        (50, 50),
                        (50, 80)
                    ],
                    style=Style(
                        fill=None,
                        stroke=self.red,
                        stroke_width=10,
                        stroke_linejoin=join
                    )
                )

                draw_polyline(self.canvas, polyline)

                self.assertEqual(
                    self.canvas.get_pixel(51, 48),
                    self.red
                )

                expected = (
                    self.red
                    if join == "miter"
                    else self.transparent
                )

                self.assertEqual(
                    self.canvas.get_pixel(54, 45),
                    expected
                )

                expected = (
                    self.transparent
                    if join == "bevel"
                    else self.red
                )

                self.assertEqual(
                    self.canvas.get_pixel(52, 46),
                    expected
                )

    def test_miter_limit(self):
        polyline = Polyline(
            points=[
                (20, 50),
                (50, 50),
                (50, 80)
            ],
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=10,
                stroke_linejoin="miter",
                stroke_miterlimit=1
            )
        )

        draw_polyline(self.canvas, polyline)

        self.assertEqual(
            self.canvas.get_pixel(54, 45),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(51, 48),
            self.red
        )

    def test_no_duplicate_stroke_blending(self):
        polyline = Polyline(
            points=[
                (20, 50),
                (50, 50),
                (50, 80)
            ],
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=10,
                stroke_opacity=0.5,
                stroke_linejoin="round"
            )
        )

        draw_polyline(self.canvas, polyline)

        self.assertEqual(
            self.canvas.get_pixel(49, 50),
            (255, 0, 0, 128)
        )

    def test_rectangle_round_join(self):
        rect = Rectangle(
            x=20, y=20,
            width=60, height=60,
            style=Style(
                fill=None,
                stroke=self.red,
                stroke_width=10,
                stroke_linejoin="round"
            )
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(15, 15),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(17, 17),
            self.red
        )


if __name__ == "__main__":
    unittest.main()
