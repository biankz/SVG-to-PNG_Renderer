import math
import warnings
from parser.models import Rectangle, Group, Shape, Scene
from .canvas import Canvas

def draw_rectangle(canvas: Canvas, rect: Rectangle):
    if rect.width <= 0 or rect.height <= 0:
        return

    if rect.style.fill is None:
        return

    left = max(0, math.floor(rect.x))
    top = max(0, math.floor(rect.y))

    right = min(
        canvas.width,
        math.ceil(rect.x + rect.width)
    )

    bottom = min(
        canvas.height,
        math.ceil(rect.y + rect.height)
    )

    for y in range(top, bottom):
        for x in range(left, right):
            px = x + 0.5
            py = y + 0.5

            if (
                rect.x <= px < rect.x + rect.width
                and rect.y <= py < rect.y + rect.height
            ):
                canvas.blend_pixel(
                    x,
                    y,
                    rect.style.fill,
                    rect.style.opacity * rect.style.fill_opacity
                )

def render_shape(canvas: Canvas, shape: Shape):
    if isinstance(shape, Rectangle):
        draw_rectangle(canvas, shape)

    elif isinstance(shape, Group):

        if shape.style.opacity == 1.0:
            for child in shape.children:
                render_shape(canvas, child)

        else:
            layer = Canvas(canvas.width, canvas.height)

            for child in shape.children:
                render_shape(layer, child)

            for y in range(canvas.height):
                for x in range(canvas.width):
                    canvas.blend_pixel(
                        x,
                        y,
                        layer.get_pixel(x, y),
                        shape.style.opacity
                    )

    else:
        warnings.warn(
            f"Unsupported shape: {type(shape).__name__}"
        )
    
def render_scene(scene: Scene) -> Canvas:
    canvas = Canvas(scene.width, scene.height)

    for shape in scene.shapes:
        render_shape(canvas, shape)

    return canvas
