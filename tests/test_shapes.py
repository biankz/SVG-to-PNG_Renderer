import unittest

from parser.models import (
    Rectangle,
    Circle,
    Ellipse,
    Style,
    Group,
    Scene
)

from renderer.canvas import Canvas
from renderer.shapes import (
    draw_rectangle,
    draw_circle,
    draw_ellipse,
    render_scene
)


class TestShapes(unittest.TestCase):

    def setUp(self):
        self.canvas = Canvas(100, 100)
        self.red = (255, 0, 0, 255)
        self.blue = (0, 0, 255, 255)
        self.transparent = (0, 0, 0, 0)

    def test_rectangle_fill(self):
        rect = Rectangle(
            x=10,
            y=10,
            width=30,
            height=20,
            style=Style(fill=self.red)
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(5, 5),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(40, 20),
            self.transparent
        )

    def test_circle_fill(self):
        circle = Circle(
            cx=50,
            cy=50,
            r=20,
            style=Style(fill=self.red)
        )

        draw_circle(self.canvas, circle)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(0, 0),
            self.transparent
        )

        self.assertEqual(
            self.canvas.get_pixel(30, 30),
            self.transparent
        )

    def test_ellipse_fill(self):
        ellipse = Ellipse(
            cx=50,
            cy=50,
            rx=30,
            ry=15,
            style=Style(fill=self.red)
        )

        draw_ellipse(self.canvas, ellipse)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(75, 50),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(50, 75),
            self.transparent
        )

    def test_rectangle_without_fill(self):
        rect = Rectangle(
            x=10,
            y=10,
            width=30,
            height=30,
            style=Style(fill=None)
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            self.transparent
        )

    def test_zero_radius(self):
        circle = Circle(
            cx=50,
            cy=50,
            r=0,
            style=Style(fill=self.red)
        )

        draw_circle(self.canvas, circle)

        self.assertEqual(
            self.canvas.get_pixel(50, 50),
            self.transparent
        )

    def test_shape_opacity(self):
        rect = Rectangle(
            x=10,
            y=10,
            width=30,
            height=30,
            style=Style(
                fill=self.red,
                opacity=0.5
            )
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(20, 20),
            (255, 0, 0, 128)
        )

    def test_rectangle_outside_canvas(self):
        rect = Rectangle(
            x=-10,
            y=-10,
            width=30,
            height=30,
            style=Style(fill=self.red)
        )

        draw_rectangle(self.canvas, rect)

        self.assertEqual(
            self.canvas.get_pixel(0, 0),
            self.red
        )

        self.assertEqual(
            self.canvas.get_pixel(25, 25),
            self.transparent
        )

    def test_render_scene(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Rectangle(
                    x=0,
                    y=0,
                    width=30,
                    height=30,
                    style=Style(fill=self.red)
                ),
                Circle(
                    cx=70,
                    cy=70,
                    r=15,
                    style=Style(fill=self.blue)
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(canvas.get_pixel(10, 10), self.red)
        self.assertEqual(canvas.get_pixel(70, 70), self.blue)
        self.assertEqual(canvas.get_pixel(40, 40), self.transparent)

    def test_nested_groups(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Group(children=[
                    Group(children=[
                        Rectangle(
                            x=10,
                            y=10,
                            width=30,
                            height=30,
                            style=Style(fill=self.red)
                        )
                    ])
                ])
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(canvas.get_pixel(20, 20), self.red)

    def test_drawing_order(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Rectangle(
                    width=50,
                    height=50,
                    style=Style(fill=self.red)
                ),
                Rectangle(
                    width=50,
                    height=50,
                    style=Style(fill=self.blue)
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(canvas.get_pixel(20, 20), self.blue)

    def test_group_opacity(self):
        scene = Scene(
            width=100,
            height=100,
            shapes=[
                Group(
                    style=Style(opacity=0.5),
                    children=[
                        Rectangle(
                            width=50,
                            height=50,
                            style=Style(fill=self.red)
                        ),
                        Rectangle(
                            width=50,
                            height=50,
                            style=Style(fill=self.blue)
                        )
                    ]
                )
            ]
        )

        canvas = render_scene(scene)

        self.assertEqual(
            canvas.get_pixel(20, 20),
            (0, 0, 255, 128)
        )


if __name__ == "__main__":
    unittest.main()
