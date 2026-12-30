import math
import unittest

from parser.models import Path, PathCommand, Style
from parser.path_parser import parse_path_data

from renderer.path_geometry import (
    flatten_quadratic,
    flatten_cubic,
    flatten_arc,
    path_to_subpaths
)

from renderer.canvas import Canvas
from renderer.shapes import draw_path
from renderer.transforms import parse_transform


class TestCurveParser(unittest.TestCase):

    def test_quadratic_commands(self):
        commands = parse_path_data(
            "M 10 10 Q 20 30 40 50 T 60 70"
        )

        self.assertEqual(commands[1],
            PathCommand("Q", (20, 30, 40, 50))
        )

        self.assertEqual(commands[2],
            PathCommand("T", (60, 70))
        )

    def test_cubic_commands(self):
        commands = parse_path_data(
            "M 0 0 C 10 20 30 40 50 60 S 70 80 90 100"
        )

        self.assertEqual(commands[1],
            PathCommand("C", (10, 20, 30, 40, 50, 60))
        )

        self.assertEqual(commands[2],
            PathCommand("S", (70, 80, 90, 100))
        )

    def test_compact_arc_flags(self):
        commands = parse_path_data(
            "M 0 0 A30 20 0 01100 50"
        )

        self.assertEqual(commands[1],
            PathCommand("A", (30, 20, 0, 0, 1, 100, 50))
        )

    def test_invalid_arc_flags(self):
        for data in (
            "M 0 0 A 30 20 0 2 1 50 50",
            "M 0 0 A 30 20 0 0 3 50 50"
        ):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    parse_path_data(data)

    def test_missing_curve_arguments(self):
        for data in (
            "M 0 0 Q 10 20 30",
            "M 0 0 C 10 20 30 40",
            "M 0 0 A 30 20 0 0 1 50"
        ):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    parse_path_data(data)


class TestCurveGeometry(unittest.TestCase):

    def get_points(self, data):
        path = Path(
            commands=parse_path_data(data)
        )

        return path_to_subpaths(path)[0].points

    def test_quadratic_midpoint(self):
        points = flatten_quadratic(
            (0, 0),
            (50, 100),
            (100, 0)
        )

        self.assertIn((50, 50), points)
        self.assertEqual(points[-1], (100, 0))

    def test_smooth_quadratic(self):
        smooth = self.get_points(
            "M 0 0 Q 50 100 100 0 T 200 0"
        )

        explicit = self.get_points(
            "M 0 0 Q 50 100 100 0 Q 150 -100 200 0"
        )

        self.assertEqual(smooth, explicit)

    def test_quadratic_control_reset(self):
        smooth = self.get_points(
            "M 0 0 Q 50 100 100 0 L 150 0 T 200 0"
        )

        explicit = self.get_points(
            "M 0 0 Q 50 100 100 0 L 150 0 Q 150 0 200 0"
        )

        self.assertEqual(smooth, explicit)

    def test_cubic_midpoint(self):
        points = flatten_cubic(
            (0, 0),
            (0, 100),
            (100, 100),
            (100, 0)
        )

        self.assertIn((50, 75), points)
        self.assertEqual(points[-1], (100, 0))

    def test_smooth_cubic(self):
        smooth = self.get_points(
            "M 0 0 C 20 50 80 50 100 0 "
            "S 180 -50 200 0"
        )

        explicit = self.get_points(
            "M 0 0 C 20 50 80 50 100 0 "
            "C 120 -50 180 -50 200 0"
        )

        self.assertEqual(smooth, explicit)

    def test_relative_curves(self):
        absolute = self.get_points(
            "M 10 10 Q 30 50 60 10 "
            "C 70 30 90 30 100 10"
        )

        relative = self.get_points(
            "M 10 10 q 20 40 50 0 "
            "c 10 20 30 20 40 0"
        )

        self.assertEqual(absolute, relative)

    def test_arc_sweep_direction(self):
        positive = flatten_arc(
            (20, 50), 30, 30, 0,
            False, True, (80, 50)
        )

        negative = flatten_arc(
            (20, 50), 30, 30, 0,
            False, False, (80, 50)
        )

        self.assertLess(
            min(y for x, y in positive),
            30
        )

        self.assertGreater(
            max(y for x, y in negative),
            70
        )

        self.assertEqual(positive[-1], (80, 50))
        self.assertEqual(negative[-1], (80, 50))

    def test_large_arc(self):
        start = (20, 50)
        end = (80, 50)

        small = flatten_arc(
            start, 50, 40, 0,
            False, True, end
        )

        large = flatten_arc(
            start, 50, 40, 0,
            True, True, end
        )

        def path_length(points):
            points = [start] + points

            return sum(
                math.dist(p1, p2)
                for p1, p2 in zip(
                    points, points[1:]
                )
            )

        self.assertGreater(
            path_length(large),
            path_length(small)
        )

    def test_degenerate_arcs(self):
        points = flatten_arc(
            (0, 0), 0, 20, 0,
            False, True, (50, 50)
        )

        self.assertEqual(points, [(50, 50)])

        points = flatten_arc(
            (10, 10), 20, 20, 0,
            False, True, (10, 10)
        )

        self.assertEqual(points, [])

    def test_rotated_arc(self):
        points = flatten_arc(
            (50, 20), 30, 10, 90,
            False, True, (50, 80)
        )

        for x, y in points:

            result = (
                ((x - 50) / 10) ** 2
                + ((y - 50) / 30) ** 2
            )

            self.assertAlmostEqual(
                result,
                1.0,
                places=7
            )


class TestCurveRendering(unittest.TestCase):

    RED = (255, 0, 0, 255)
    BLACK = (0, 0, 0, 255)
    TRANSPARENT = (0, 0, 0, 0)

    def setUp(self):
        self.canvas = Canvas(100, 100)

    def make_path(self, data, **style):
        return Path(
            commands=parse_path_data(data),
            style=Style(**style)
        )

    def test_quadratic_stroke(self):
        path = self.make_path(
            "M 10 60 Q 50 0 90 60",
            fill=None,
            stroke=self.BLACK,
            stroke_width=6
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(50, 30),
            self.BLACK
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 60),
            self.TRANSPARENT
        )

    def test_cubic_stroke(self):
        path = self.make_path(
            "M 10 70 C 10 10 90 10 90 70",
            fill=None,
            stroke=self.BLACK,
            stroke_width=6
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(50, 25),
            self.BLACK
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 70),
            self.TRANSPARENT
        )

    def test_filled_arc(self):
        path = self.make_path(
            "M 20 50 "
            "A 30 30 0 0 1 80 50 "
            "A 30 30 0 0 1 20 50 Z",
            fill=self.RED,
            stroke=None
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.RED
        )

        self.assertEqual(
            self.canvas.get_pixel(5, 5),
            self.TRANSPARENT
        )

    def test_transformed_arc(self):
        path = self.make_path(
            "M 10 30 "
            "A 20 20 0 0 1 50 30 "
            "A 20 20 0 0 1 10 30 Z",
            fill=self.RED,
            stroke=None
        )

        matrix = parse_transform(
            "translate(40, 30)"
        )

        draw_path(
            self.canvas,
            path,
            matrix
        )

        self.assertEqual(
            self.canvas.get_pixel(70, 60),
            self.RED
        )

        self.assertEqual(
            self.canvas.get_pixel(30, 30),
            self.TRANSPARENT
        )


if __name__ == "__main__":
    unittest.main()