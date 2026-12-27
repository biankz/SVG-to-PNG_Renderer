import math
from parser.models import Rectangle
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
