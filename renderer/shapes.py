import math
import warnings
from parser.models import Rectangle, Circle, Ellipse, Line, Group, Polyline, Shape, Scene, Polygon, Color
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

def draw_circle(canvas: Canvas, circle: Circle):
    if circle.r <= 0:
        return

    if circle.style.fill is None:
        return

    left = max(0, math.floor(circle.cx - circle.r))
    top = max(0, math.floor(circle.cy - circle.r))

    right = min(
        canvas.width,
        math.ceil(circle.cx + circle.r)
    )

    bottom = min(
        canvas.height,
        math.ceil(circle.cy + circle.r)
    )

    radius_squared = circle.r ** 2

    for y in range(top, bottom):
        for x in range(left, right):

            dx = x + 0.5 - circle.cx
            dy = y + 0.5 - circle.cy

            if dx ** 2 + dy ** 2 <= radius_squared:
                canvas.blend_pixel(
                    x,
                    y,
                    circle.style.fill,
                    circle.style.opacity
                    * circle.style.fill_opacity
                )

def draw_ellipse(canvas: Canvas, ellipse: Ellipse):
    if ellipse.rx <= 0 or ellipse.ry <= 0:
        return

    if ellipse.style.fill is None:
        return

    left = max(0, math.floor(ellipse.cx - ellipse.rx))
    top = max(0, math.floor(ellipse.cy - ellipse.ry))

    right = min(
        canvas.width,
        math.ceil(ellipse.cx + ellipse.rx)
    )

    bottom = min(
        canvas.height,
        math.ceil(ellipse.cy + ellipse.ry)
    )

    rx_squared = ellipse.rx ** 2
    ry_squared = ellipse.ry ** 2

    for y in range(top, bottom):
        for x in range(left, right):

            dx = x + 0.5 - ellipse.cx
            dy = y + 0.5 - ellipse.cy

            if (
                dx ** 2 / rx_squared
                + dy ** 2 / ry_squared
                <= 1
            ):
                canvas.blend_pixel(
                    x,
                    y,
                    ellipse.style.fill,
                    ellipse.style.opacity
                    * ellipse.style.fill_opacity
                )


def line_pixels(canvas: Canvas, line: Line):
    if line.style.stroke is None:
        return

    if line.style.stroke_width <= 0:
        return

    half_width = line.style.stroke_width / 2

    dx = line.x2 - line.x1
    dy = line.y2 - line.y1

    length_squared = dx ** 2 + dy ** 2

    if length_squared == 0:
        return

    left = max(
        0,
        math.floor(min(line.x1, line.x2) - half_width)
    )

    top = max(
        0,
        math.floor(min(line.y1, line.y2) - half_width)
    )

    right = min(
        canvas.width,
        math.ceil(max(line.x1, line.x2) + half_width)
    )

    bottom = min(
        canvas.height,
        math.ceil(max(line.y1, line.y2) + half_width)
    )

    for y in range(top, bottom):
        for x in range(left, right):

            px = x + 0.5
            py = y + 0.5

            t = (
                (px - line.x1) * dx
                + (py - line.y1) * dy
            ) / length_squared

            if not 0 <= t <= 1:
                continue

            closest_x = line.x1 + t * dx
            closest_y = line.y1 + t * dy

            distance_squared = (
                (px - closest_x) ** 2
                + (py - closest_y) ** 2
            )

            if distance_squared <= half_width ** 2:
                if distance_squared <= half_width ** 2:
                    yield x, y

def draw_line(canvas: Canvas, line: Line):
    for x, y in line_pixels(canvas, line):
        canvas.blend_pixel(
            x,
            y,
            line.style.stroke,
            line.style.opacity
            * line.style.stroke_opacity
        )


def draw_point_shape(
    canvas: Canvas,
    shape: Polyline | Polygon,
    closed: bool
):
    points = shape.points
    style = shape.style

    if len(points) < 2 or style.opacity <= 0:
        return

    if style.opacity == 1.0:
        target = canvas
    else:
        target = Canvas(canvas.width, canvas.height)

    # Fill the interior
    if style.fill is not None:
        fill_polygon(
            target,
            points,
            style.fill,
            style.fill_opacity
        )

    # Draw the outline
    if style.stroke is not None and style.stroke_width > 0:
        segments = list(zip(points, points[1:]))

        if closed:
            segments.append((points[-1], points[0]))

        pixels = set()

        for start, end in segments:
            line = Line(
                x1=start[0],
                y1=start[1],
                x2=end[0],
                y2=end[1],
                style=style
            )

            pixels.update(line_pixels(target, line))

        for x, y in pixels:
            target.blend_pixel(
                x,
                y,
                style.stroke,
                style.stroke_opacity
            )

    # Apply overall shape opacity
    if target is not canvas:
        for y in range(canvas.height):
            for x in range(canvas.width):
                canvas.blend_pixel(
                    x,
                    y,
                    target.get_pixel(x, y),
                    style.opacity
                )


def draw_polyline(canvas: Canvas, polyline: Polyline):
    draw_point_shape(canvas, polyline, closed=False)


def draw_polygon(canvas: Canvas, polygon: Polygon):
    draw_point_shape(canvas, polygon, closed=True)

def fill_polygon(
    canvas: Canvas,
    points: list[tuple[float, float]],
    color: Color,
    opacity: float = 1.0
):
    if len(points) < 3:
        return

    top = max(
        0,
        math.floor(min(y for x, y in points))
    )

    bottom = min(
        canvas.height,
        math.ceil(max(y for x, y in points))
    )

    for y in range(top, bottom):
        scan_y = y + 0.5
        intersections = []

        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]

            if y1 == y2:
                continue

            if min(y1, y2) <= scan_y < max(y1, y2):

                intersection_x = x1 + (
                    (scan_y - y1) / (y2 - y1)
                ) * (x2 - x1)

                direction = 1 if y2 > y1 else -1

                intersections.append(
                    (intersection_x, direction)
                )

        intersections.sort()

        winding = 0
        previous_x = None

        for current_x, direction in intersections:

            if previous_x is not None and winding != 0:
                start = max(
                    0,
                    math.ceil(previous_x - 0.5)
                )

                end = min(
                    canvas.width,
                    math.ceil(current_x - 0.5)
                )

                for x in range(start, end):
                    canvas.blend_pixel(
                        x, y, color, opacity
                    )

            winding += direction
            previous_x = current_x

def render_shape(canvas: Canvas, shape: Shape):
    if isinstance(shape, Rectangle):
        draw_rectangle(canvas, shape)

    elif isinstance(shape, Circle):
        draw_circle(canvas, shape)

    elif isinstance(shape, Ellipse):
        draw_ellipse(canvas, shape)

    elif isinstance(shape, Line):
        draw_line(canvas, shape)

    elif isinstance(shape, Polyline):
        draw_polyline(canvas, shape)

    elif isinstance(shape, Polygon):
        draw_polygon(canvas, shape)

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
