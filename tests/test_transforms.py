import unittest
import tempfile

from pathlib import Path

from parser.models import (
    Rectangle,
    Circle,
    Group,
    Scene,
    Style
)

from parser.svg_parser import SVGParser

from renderer.transforms import (
    Matrix,
    parse_transform,
    viewbox_matrix
)

from renderer.shapes import render_scene


class TestMatrix(unittest.TestCase):

    def assertPointAlmostEqual(self, actual, expected):
        self.assertAlmostEqual(actual[0], expected[0])
        self.assertAlmostEqual(actual[1], expected[1])

    def test_identity(self):
        matrix = Matrix()

        self.assertEqual(
            matrix.apply(10, 20),
            (10, 20)
        )

    def test_translation_and_scaling(self):
        self.assertEqual(
            Matrix.translation(20, 30).apply(10, 10),
            (30, 40)
        )

        self.assertEqual(
            Matrix.scaling(2, 3).apply(10, 10),
            (20, 30)
        )

        self.assertEqual(
            Matrix.scaling(2).apply(10, 10),
            (20, 20)
        )

    def test_rotation_and_skew(self):
        self.assertPointAlmostEqual(
            Matrix.rotation(90).apply(10, 0),
            (0, 10)
        )

        self.assertPointAlmostEqual(
            Matrix.skew_x(45).apply(10, 10),
            (20, 10)
        )

        self.assertPointAlmostEqual(
            Matrix.skew_y(45).apply(10, 10),
            (10, 20)
        )

    def test_matrix_composition(self):
        translation = Matrix.translation(10, 0)
        scaling = Matrix.scaling(2)

        self.assertEqual(
            (translation @ scaling).apply(5, 5),
            (20, 10)
        )

        self.assertEqual(
            (scaling @ translation).apply(5, 5),
            (30, 10)
        )

    def test_inverse(self):
        matrix = (
            Matrix.translation(20, 30)
            @ Matrix.rotation(45)
            @ Matrix.scaling(2, 3)
        )

        transformed = matrix.apply(10, 15)

        original = matrix.inverse().apply(*transformed)

        self.assertPointAlmostEqual(
            original,
            (10, 15)
        )

    def test_singular_matrix(self):
        matrix = Matrix.scaling(0, 1)

        self.assertEqual(matrix.determinant(), 0)

        with self.assertRaises(ValueError):
            matrix.inverse()


class TestTransformParser(unittest.TestCase):

    def test_empty_transform(self):
        self.assertEqual(parse_transform(""), Matrix())
        self.assertEqual(parse_transform(None), Matrix())
        self.assertEqual(parse_transform("none"), Matrix())

    def test_combined_transform(self):
        matrix = parse_transform(
            "translate(50,20) scale(2)"
        )

        self.assertEqual(
            matrix.apply(10, 10),
            (70, 40)
        )

    def test_rotation_around_point(self):
        matrix = parse_transform(
            "rotate(90,50,50)"
        )

        x, y = matrix.apply(60, 50)

        self.assertAlmostEqual(x, 50)
        self.assertAlmostEqual(y, 60)

    def test_direct_matrix(self):
        matrix = parse_transform(
            "matrix(1,0,0,1,20,30)"
        )

        self.assertEqual(
            matrix.apply(10, 10),
            (30, 40)
        )

    def test_invalid_transforms(self):
        invalid = [
            "translate()",
            "translate(10,20,30)",
            "rotate(45,10)",
            "scale(1,2,3)",
            "matrix(1,2,3)",
            "unknown(10)",
            "translate(10,,20)",
            "rotate(45) invalid"
        ]

        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_transform(value)

class TestViewBox(unittest.TestCase):

    def test_no_viewbox(self):
        matrix = viewbox_matrix(
            300, 160, None
        )

        self.assertEqual(matrix, Matrix())

    def test_viewbox_modes(self):
        view_box = (10, 20, 100, 100)

        cases = [
            (
                "xMidYMid meet",
                (1.6, 1.6, 54, -32)
            ),
            (
                "xMidYMid slice",
                (3, 3, -30, -130)
            ),
            (
                "none",
                (3, 1.6, -30, -32)
            )
        ]

        for mode, expected in cases:
            with self.subTest(mode=mode):

                matrix = viewbox_matrix(
                    300, 160,
                    view_box,
                    mode
                )

                actual = (
                    matrix.a,
                    matrix.d,
                    matrix.e,
                    matrix.f
                )

                for result, value in zip(actual, expected):
                    self.assertAlmostEqual(result, value)

    def test_viewbox_alignment(self):
        cases = [
            ("xMinYMin meet", 0),
            ("xMidYMid meet", 50),
            ("xMaxYMax meet", 100)
        ]

        for alignment, expected_x in cases:

            with self.subTest(alignment=alignment):

                matrix = viewbox_matrix(
                    300, 200,
                    (0, 0, 100, 100),
                    alignment
                )

                x, y = matrix.apply(0, 0)

                self.assertAlmostEqual(x, expected_x)
                self.assertAlmostEqual(y, 0)

    def test_invalid_aspect_ratio(self):
        with self.assertRaises(ValueError):
            viewbox_matrix(
                300, 200,
                (0, 0, 100, 100),
                "invalid"
            )

class TestTransformedRendering(unittest.TestCase):

    def setUp(self):
        self.red = (255, 0, 0, 255)
        self.blue = (0, 0, 255, 255)
        self.transparent = (0, 0, 0, 0)

    def test_translated_rectangle(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Rectangle(
                    x=10, y=10,
                    width=20, height=15,
                    transform="translate(40,20)",
                    style=Style(fill=self.red)
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(55, 35),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(15, 15),
            self.transparent
        )

    def test_rotated_rectangle(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Rectangle(
                    x=10, y=10,
                    width=20, height=10,
                    transform="rotate(90,20,15)",
                    style=Style(fill=self.red)
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(20, 6),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(11, 15),
            self.transparent
        )

    def test_nonuniform_stroke_scaling(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Circle(
                    cx=20, cy=30, r=10,
                    transform="scale(2,1)",
                    style=Style(
                        fill=None,
                        stroke=self.red,
                        stroke_width=4
                    )
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(62, 30),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(40, 40),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(40, 30),
            self.transparent
        )

        self.assertEqual(
            canvas.get_pixel(40, 43),
            self.transparent
        )

    def test_nested_group_transforms(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Group(
                    transform="translate(30,25)",
                    children=[
                        Group(
                            transform="scale(2)",
                            children=[
                                Rectangle(
                                    x=10, y=10,
                                    width=20, height=10,
                                    style=Style(fill=self.red)
                                )
                            ]
                        )
                    ]
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(55, 50),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(15, 15),
            self.transparent
        )

        self.assertEqual(
            canvas.get_pixel(95, 50),
            self.transparent
        )

    def test_transformed_group_opacity(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Group(
                    transform="translate(20,20)",
                    style=Style(opacity=0.5),
                    children=[
                        Rectangle(
                            width=40,
                            height=40,
                            style=Style(fill=self.red)
                        ),
                        Rectangle(
                            x=20,
                            width=40,
                            height=40,
                            style=Style(fill=self.blue)
                        )
                    ]
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(25, 25),
            (255, 0, 0, 128)
        )

        self.assertEqual(
            canvas.get_pixel(45, 25),
            (0, 0, 255, 128)
        )

    def test_viewbox_rendering_modes(self):
        scene = Scene(
            width=300,
            height=160,
            view_box=(10, 20, 100, 100),
            shapes=[
                Rectangle(
                    x=10, y=20,
                    width=100, height=100,
                    style=Style(
                        fill=self.blue,
                        fill_opacity=0.2
                    )
                ),
                Circle(
                    cx=60, cy=70, r=30,
                    style=Style(fill=self.red)
                )
            ]
        )

        background = (0, 0, 255, 51)

        cases = [
            (
                "xMidYMid meet",
                (self.transparent, background, background)
            ),
            (
                "xMidYMid slice",
                (background, self.red, self.red)
            ),
            (
                "none",
                (background, self.red, background)
            )
        ]

        for mode, expected in cases:

            with self.subTest(mode=mode):

                scene.preserve_aspect_ratio = mode

                canvas = render_scene(scene)

                actual = (
                    canvas.get_pixel(20, 80),
                    canvas.get_pixel(80, 80),
                    canvas.get_pixel(150, 5)
                )

                self.assertEqual(actual, expected)

    def test_root_transform_order(self):
        scene = Scene(
            width=100,
            height=100,
            view_box=(0, 0, 50, 50),
            root_transform="translate(10,0)",
            shapes=[
                Rectangle(
                    width=10,
                    height=10,
                    style=Style(fill=self.red)
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(12, 5),
            self.red
        )

        self.assertEqual(
            canvas.get_pixel(5, 5),
            self.transparent
        )


class TestSVGViewportParser(unittest.TestCase):

    def test_parse_root_attributes(self):
        content = """
            <svg width="300"
                 height="160"
                 viewBox="10 20 100 100"
                 preserveAspectRatio="xMaxYMid slice"
                 transform="translate(5,10)">

                <rect width="100" height="100"/>

            </svg>
        """

        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "test.svg"

            filename.write_text(
                content,
                encoding="utf-8"
            )

            scene = SVGParser().parse(str(filename))

        self.assertEqual(scene.width, 300)
        self.assertEqual(scene.height, 160)

        self.assertEqual(
            scene.view_box,
            (10, 20, 100, 100)
        )

        self.assertEqual(
            scene.preserve_aspect_ratio,
            "xMaxYMid slice"
        )

        self.assertEqual(
            scene.root_transform,
            "translate(5,10)"
        )

        self.assertEqual(
            scene.shapes[0].transform,
            ""
        )


if __name__ == "__main__":
    unittest.main()
