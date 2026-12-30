import unittest

from parser.models import Path, PathCommand, Style
from parser.path_parser import parse_path_data
from renderer.path_geometry import path_to_subpaths
from renderer.shapes import draw_path
from renderer.canvas import Canvas
from renderer.transforms import parse_transform


class TestPathParser(unittest.TestCase):

    def test_absolute_commands(self):
        commands = parse_path_data("M 10 20 L 30 40 Z")

        self.assertEqual(commands, [
            PathCommand("M", (10.0, 20.0)),
            PathCommand("L", (30.0, 40.0)),
            PathCommand("Z", ())
        ])

    def test_relative_commands(self):
        commands = parse_path_data("m 10 20 l 5 -10 z")

        self.assertEqual(commands, [
            PathCommand("m", (10.0, 20.0)),
            PathCommand("l", (5.0, -10.0)),
            PathCommand("z", ())
        ])

    def test_implicit_line_commands(self):
        commands = parse_path_data("M 10 20 30 40 50 60")

        self.assertEqual(commands, [
            PathCommand("M", (10.0, 20.0)),
            PathCommand("L", (30.0, 40.0)),
            PathCommand("L", (50.0, 60.0))
        ])

    def test_repeated_commands(self):
        commands = parse_path_data("M 0 0 L 10 20 30 40")

        self.assertEqual(len(commands), 3)
        self.assertEqual(
            commands[-1],
            PathCommand("L", (30.0, 40.0))
        )

    def test_compact_path(self):
        commands = parse_path_data("M10-20L30.5,4e1z")

        self.assertEqual(commands, [
            PathCommand("M", (10.0, -20.0)),
            PathCommand("L", (30.5, 40.0)),
            PathCommand("z", ())
        ])

    def test_missing_moveto(self):
        with self.assertRaises(ValueError):
            parse_path_data("L 10 20")

    def test_missing_arguments(self):
        with self.assertRaises(ValueError):
            parse_path_data("M 10 20 L 30")

    def test_invalid_command(self):
        with self.assertRaises(ValueError):
            parse_path_data("M 0 0 R 10 20")

    def test_empty_path(self):
        self.assertEqual(parse_path_data(""), [])


class TestPathGeometry(unittest.TestCase):

    def make_path(self, data):
        return Path(commands=parse_path_data(data))

    def test_absolute_coordinates(self):
        path = self.make_path(
            "M 10 10 H 50 V 40 L 10 40 Z"
        )

        subpaths = path_to_subpaths(path)

        self.assertEqual(len(subpaths), 1)
        self.assertEqual(subpaths[0].points, [
            (10, 10),
            (50, 10),
            (50, 40),
            (10, 40)
        ])
        self.assertTrue(subpaths[0].closed)

    def test_relative_coordinates(self):
        path = self.make_path(
            "M 10 10 h 40 v 30 l -40 0 z"
        )

        subpaths = path_to_subpaths(path)

        self.assertEqual(subpaths[0].points, [
            (10, 10),
            (50, 10),
            (50, 40),
            (10, 40)
        ])

    def test_multiple_subpaths(self):
        path = self.make_path(
            "M 10 10 L 20 20 Z M 50 50 L 60 60"
        )

        subpaths = path_to_subpaths(path)

        self.assertEqual(len(subpaths), 2)
        self.assertTrue(subpaths[0].closed)
        self.assertFalse(subpaths[1].closed)

    def test_relative_moveto_after_close(self):
        path = self.make_path(
            "M 10 10 L 30 30 Z m 5 5 l 10 0"
        )

        subpaths = path_to_subpaths(path)

        self.assertEqual(subpaths[1].points, [
            (15, 15),
            (25, 15)
        ])

    def test_open_path(self):
        path = self.make_path(
            "M 10 10 L 20 20 L 30 10"
        )

        subpaths = path_to_subpaths(path)

        self.assertFalse(subpaths[0].closed)


class TestPathRendering(unittest.TestCase):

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

    def test_filled_path(self):
        path = self.make_path(
            "M 10 10 H 80 V 80 H 10 Z",
            fill=self.RED,
            stroke=None
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(40, 40),
            self.RED
        )

        self.assertEqual(
            self.canvas.get_pixel(5, 5),
            self.TRANSPARENT
        )

    def test_path_stroke(self):
        path = self.make_path(
            "M 10 20 H 80",
            fill=None,
            stroke=self.BLACK,
            stroke_width=6
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(40, 20),
            self.BLACK
        )

        self.assertEqual(
            self.canvas.get_pixel(40, 30),
            self.TRANSPARENT
        )

    def test_compound_path_hole(self):
        path = self.make_path(
            "M 10 10 H 90 V 90 H 10 Z "
            "M 30 30 V 70 H 70 V 30 Z",
            fill=self.RED,
            stroke=None
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            self.RED
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.TRANSPARENT
        )

    def test_compound_path_same_winding(self):
        path = self.make_path(
            "M 10 10 H 90 V 90 H 10 Z "
            "M 30 30 H 70 V 70 H 30 Z",
            fill=self.RED,
            stroke=None
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.RED
        )

    def test_open_path_fill(self):
        path = self.make_path(
            "M 10 10 H 80 V 80",
            fill=self.RED,
            stroke=None
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(60, 30),
            self.RED
        )

    def test_disconnected_subpaths(self):
        path = self.make_path(
            "M 10 20 H 30 M 70 20 H 90",
            fill=None,
            stroke=self.BLACK,
            stroke_width=6
        )

        draw_path(self.canvas, path)

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            self.BLACK
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 20),
            self.TRANSPARENT
        )

    def test_transformed_path(self):
        path = self.make_path(
            "M 10 10 H 30 V 30 H 10 Z",
            fill=self.RED,
            stroke=None
        )

        matrix = parse_transform("translate(40, 20)")

        draw_path(self.canvas, path, matrix)

        self.assertEqual(
            self.canvas.get_pixel(60, 40),
            self.RED
        )

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            self.TRANSPARENT
        )


if __name__ == "__main__":
    unittest.main()