import math
import warnings
from parser.models import Rectangle, Circle, Ellipse, Line, Group, Path, Polyline, Shape, Scene, Polygon, Color, Style
from .canvas import Canvas
from dataclasses import replace
from .transforms import Matrix, parse_transform, viewbox_matrix
from .geometry import (
    transform_points,
    shape_outline,
    stroke_regions
)
from .path_geometry import path_to_subpaths

def draw_rectangle_fill(canvas: Canvas, rect: Rectangle):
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

def draw_rectangle_stroke(canvas: Canvas, rect: Rectangle):
    style = rect.style

    if style.stroke is None or style.stroke_width <= 0:
        return

    if rect.width <= 0 or rect.height <= 0:
        return

    points = [
        (rect.x, rect.y),
        (rect.x + rect.width, rect.y),
        (rect.x + rect.width, rect.y + rect.height),
        (rect.x, rect.y + rect.height)
    ]

    pixels = stroke_path_pixels(
        canvas,
        points,
        style,
        closed=True
    )

    for x, y in pixels:
        canvas.blend_pixel(
            x,
            y,
            style.stroke,
            style.opacity * style.stroke_opacity
        )

def draw_circle_fill(canvas: Canvas, circle: Circle):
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

def draw_circle_stroke(canvas: Canvas, circle: Circle):
    style = circle.style

    if style.stroke is None or style.stroke_width <= 0:
        return

    if circle.r <= 0:
        return

    half = style.stroke_width / 2

    outer_radius = circle.r + half
    inner_radius = max(0, circle.r - half)

    outer_squared = outer_radius ** 2
    inner_squared = inner_radius ** 2

    left = max(0, math.floor(circle.cx - outer_radius))
    right = min(
        canvas.width,
        math.ceil(circle.cx + outer_radius)
    )

    top = max(0, math.floor(circle.cy - outer_radius))
    bottom = min(
        canvas.height,
        math.ceil(circle.cy + outer_radius)
    )

    for y in range(top, bottom):
        for x in range(left, right):

            dx = x + 0.5 - circle.cx
            dy = y + 0.5 - circle.cy

            distance_squared = dx ** 2 + dy ** 2

            if inner_squared <= distance_squared <= outer_squared:
                canvas.blend_pixel(
                    x,
                    y,
                    style.stroke,
                    style.opacity * style.stroke_opacity
                )

def draw_ellipse_fill(canvas: Canvas, ellipse: Ellipse):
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

def draw_ellipse_stroke(canvas: Canvas, ellipse: Ellipse):
    style = ellipse.style

    if style.stroke is None or style.stroke_width <= 0:
        return

    if ellipse.rx <= 0 or ellipse.ry <= 0:
        return

    half_width = style.stroke_width / 2

    max_radius = max(ellipse.rx, ellipse.ry)

    segments = max(
        16,
        math.ceil(
            math.pi * math.sqrt(max_radius / 0.2)
        )
    )

    points = []

    for i in range(segments):
        angle = 2 * math.pi * i / segments

        x = ellipse.cx + ellipse.rx * math.cos(angle)
        y = ellipse.cy + ellipse.ry * math.sin(angle)

        points.append((x, y))

    pixels = set()

    for i in range(len(points)):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % len(points)]

        pixels.update(
            round_segment_pixels(
                canvas,
                x1, y1,
                x2, y2,
                half_width
            )
        )

    for x, y in pixels:
        canvas.blend_pixel(
            x,
            y,
            style.stroke,
            style.opacity * style.stroke_opacity
        )

def round_segment_pixels(
    canvas: Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    half_width: float
):
    dx = x2 - x1
    dy = y2 - y1

    length_squared = dx ** 2 + dy ** 2

    left = max(
        0, math.floor(min(x1, x2) - half_width)
    )
    right = min(
        canvas.width,
        math.ceil(max(x1, x2) + half_width)
    )

    top = max(
        0, math.floor(min(y1, y2) - half_width)
    )
    bottom = min(
        canvas.height,
        math.ceil(max(y1, y2) + half_width)
    )

    for y in range(top, bottom):
        for x in range(left, right):

            px = x + 0.5
            py = y + 0.5

            if length_squared == 0:
                t = 0
            else:
                t = (
                    (px - x1) * dx
                    + (py - y1) * dy
                ) / length_squared

                t = max(0, min(1, t))

            closest_x = x1 + t * dx
            closest_y = y1 + t * dy

            distance_squared = (
                (px - closest_x) ** 2
                + (py - closest_y) ** 2
            )

            if distance_squared <= half_width ** 2:
                yield x, y

def draw_fill_and_stroke(
    canvas: Canvas,
    shape: Shape,
    fill_function,
    stroke_function
):
    style = shape.style

    if style.opacity <= 0:
        return

    has_fill = style.fill is not None

    has_stroke = (
        style.stroke is not None
        and style.stroke_width > 0
    )

    if has_fill and has_stroke and style.opacity < 1:
        layer = Canvas(canvas.width, canvas.height)

        opaque_shape = replace(
            shape,
            style=replace(style, opacity=1.0)
        )

        fill_function(layer, opaque_shape)
        stroke_function(layer, opaque_shape)

        for y in range(canvas.height):
            for x in range(canvas.width):
                canvas.blend_pixel(
                    x,
                    y,
                    layer.get_pixel(x, y),
                    style.opacity
                )

    else:
        if has_fill:
            fill_function(canvas, shape)

        if has_stroke:
            stroke_function(canvas, shape)

def draw_rectangle(canvas: Canvas, rect: Rectangle):
    draw_fill_and_stroke(
        canvas,
        rect,
        draw_rectangle_fill,
        draw_rectangle_stroke
    )

def draw_circle(canvas: Canvas, circle: Circle):
    draw_fill_and_stroke(
        canvas,
        circle,
        draw_circle_fill,
        draw_circle_stroke
    )

def draw_ellipse(canvas: Canvas, ellipse: Ellipse):
    draw_fill_and_stroke(
        canvas,
        ellipse,
        draw_ellipse_fill,
        draw_ellipse_stroke
    )

def line_pixels(
    canvas: Canvas,
    line: Line,
    start_cap: str | None = None,
    end_cap: str | None = None
):
    style = line.style

    if style.stroke is None or style.stroke_width <= 0:
        return

    if start_cap is None:
        start_cap = style.stroke_linecap

    if end_cap is None:
        end_cap = style.stroke_linecap

    half = style.stroke_width / 2

    dx = line.x2 - line.x1
    dy = line.y2 - line.y1

    length = math.hypot(dx, dy)

    if length == 0:
        if start_cap == "round" or end_cap == "round":
            yield from round_segment_pixels(
                canvas,
                line.x1, line.y1,
                line.x2, line.y2,
                half
            )

        elif start_cap == "square" or end_cap == "square":
            for y in range(
                max(0, math.ceil(line.y1 - half - 0.5)),
                min(canvas.height,
                    math.ceil(line.y1 + half - 0.5))
            ):
                for x in range(
                    max(0, math.ceil(line.x1 - half - 0.5)),
                    min(canvas.width,
                        math.ceil(line.x1 + half - 0.5))
                ):
                    yield x, y

        return

    ux = dx / length
    uy = dy / length

    padding = half * math.sqrt(2)

    left = max(
        0,
        math.floor(min(line.x1, line.x2) - padding)
    )

    right = min(
        canvas.width,
        math.ceil(max(line.x1, line.x2) + padding)
    )

    top = max(
        0,
        math.floor(min(line.y1, line.y2) - padding)
    )

    bottom = min(
        canvas.height,
        math.ceil(max(line.y1, line.y2) + padding)
    )

    for y in range(top, bottom):
        for x in range(left, right):

            px = x + 0.5 - line.x1
            py = y + 0.5 - line.y1

            along = px * ux + py * uy

            perpendicular = -px * uy + py * ux

            inside = False

            if 0 <= along <= length:
                inside = abs(perpendicular) <= half

            elif along < 0:
                if start_cap == "square":
                    inside = (
                        along >= -half
                        and abs(perpendicular) <= half
                    )

                elif start_cap == "round":
                    inside = (
                        along ** 2 + perpendicular ** 2
                        <= half ** 2
                    )

            else:
                extra = along - length

                if end_cap == "square":
                    inside = (
                        extra <= half
                        and abs(perpendicular) <= half
                    )

                elif end_cap == "round":
                    inside = (
                        extra ** 2 + perpendicular ** 2
                        <= half ** 2
                    )

            if inside:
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

def draw_polyline(canvas: Canvas, polyline: Polyline):
    draw_point_shape(canvas, polyline, closed=False)

def draw_polygon(canvas: Canvas, polygon: Polygon):
    draw_point_shape(canvas, polygon, closed=True)

def compound_polygon_pixels(
    canvas: Canvas,
    contours: list[list[tuple[float, float]]]
):
    contours = [
        points
        for points in contours
        if len(points) >= 3
    ]

    if not contours:
        return

    top = max(
        0,
        math.floor(
            min(y for points in contours for x, y in points)
        )
    )

    bottom = min(
        canvas.height,
        math.ceil(
            max(y for points in contours for x, y in points)
        )
    )

    edges = []

    for points in contours:

        for i in range(len(points)):

            x1, y1 = points[i]

            x2, y2 = points[
                (i + 1) % len(points)
            ]

            if y1 != y2:
                edges.append(
                    (x1, y1, x2, y2)
                )

    for y in range(top, bottom):

        scan_y = y + 0.5
        intersections = []

        for x1, y1, x2, y2 in edges:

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
                    yield x, y

            winding += direction
            previous_x = current_x

def polygon_pixels(
    canvas: Canvas,
    points: list[tuple[float, float]]
):
    yield from compound_polygon_pixels(
        canvas,
        [points]
    )

def fill_polygon(
    canvas: Canvas,
    points: list[tuple[float, float]],
    color: Color,
    opacity: float = 1.0
):
    for x, y in polygon_pixels(canvas, points):
        canvas.blend_pixel(x, y, color, opacity)

def draw_transformed_shape(
    canvas: Canvas,
    shape: Shape,
    matrix: Matrix
):
    style = shape.style

    if style.opacity <= 0:
        return

    if matrix.determinant() == 0:
        return

    scale = math.hypot(
        matrix.a,
        matrix.b,
        matrix.c,
        matrix.d
    )

    points, closed = shape_outline(shape, scale)

    if len(points) < 2:
        return

    has_fill = (
        style.fill is not None
        and not isinstance(shape, Line)
        and len(points) >= 3
    )

    has_stroke = (
        style.stroke is not None
        and style.stroke_width > 0
    )

    if has_fill and has_stroke and style.opacity < 1:
        target = Canvas(canvas.width, canvas.height)
        opacity = 1.0
    else:
        target = canvas
        opacity = style.opacity

    # Transform and render the fill
    if has_fill:

        transformed = transform_points(
            points,
            matrix
        )

        fill_polygon(
            target,
            transformed,
            style.fill,
            style.fill_opacity * opacity
        )

    # Transform and render the stroke
    if has_stroke:
        stroke_style = style

        if isinstance(shape, (Circle, Ellipse)):
            stroke_style = replace(
                style,
                stroke_linejoin="round"
            )

        pixels = set()

        for region in stroke_regions(
            points,
            stroke_style,
            closed,
            scale
        ):
            transformed = transform_points(
                region,
                matrix
            )

            pixels.update(
                polygon_pixels(target, transformed)
            )

        for x, y in pixels:
            target.blend_pixel(
                x,
                y,
                style.stroke,
                style.stroke_opacity * opacity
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

def draw_path(
    canvas: Canvas,
    path: Path,
    matrix: Matrix | None = None
):
    if matrix is None:
        matrix = Matrix()

    style = path.style

    if style.opacity <= 0:
        return

    if matrix.determinant() == 0:
        return

    scale = math.hypot(
        matrix.a,
        matrix.b,
        matrix.c,
        matrix.d
    )

    subpaths = [
        subpath
        for subpath in path_to_subpaths(
            path,
            tolerance=0.25 / max(1.0, scale)
        )
        if len(subpath.points) >= 2
    ]

    if not subpaths:
        return

    scale = math.hypot(
        matrix.a,
        matrix.b,
        matrix.c,
        matrix.d
    )

    has_fill = (
        style.fill is not None
        and any(
            len(subpath.points) >= 3
            for subpath in subpaths
        )
    )

    has_stroke = (
        style.stroke is not None
        and style.stroke_width > 0
    )

    if has_fill and has_stroke and style.opacity < 1:
        target = Canvas(canvas.width, canvas.height)
        opacity = 1.0
    else:
        target = canvas
        opacity = style.opacity

    # Render the combined path fill
    if has_fill:

        contours = [
            transform_points(
                subpath.points,
                matrix
            )
            for subpath in subpaths
        ]

        for x, y in compound_polygon_pixels(
            target,
            contours
        ):
            target.blend_pixel(
                x,
                y,
                style.fill,
                style.fill_opacity * opacity
            )

    # Render all path strokes
    if has_stroke:

        pixels = set()

        for subpath in subpaths:

            for region in stroke_regions(
                subpath.points,
                style,
                subpath.closed,
                scale
            ):

                transformed = transform_points(
                    region,
                    matrix
                )

                pixels.update(
                    polygon_pixels(
                        target,
                        transformed
                    )
                )

        for x, y in pixels:
            target.blend_pixel(
                x,
                y,
                style.stroke,
                style.stroke_opacity * opacity
            )

    # Apply overall path opacity
    if target is not canvas:

        for y in range(canvas.height):
            for x in range(canvas.width):

                canvas.blend_pixel(
                    x,
                    y,
                    target.get_pixel(x, y),
                    style.opacity
                )

def render_shape(
    canvas: Canvas,
    shape: Shape,
    parent_matrix: Matrix | None = None
):
    if parent_matrix is None:
        parent_matrix = Matrix()

    local_matrix = parse_transform(shape.transform)

    matrix = parent_matrix @ local_matrix

    if matrix.determinant() == 0:
        return

    if isinstance(shape, Group):

        if shape.style.opacity <= 0:
            return

        if shape.style.opacity == 1.0:

            for child in shape.children:
                render_shape(canvas, child, matrix)

        else:
            layer = Canvas(canvas.width, canvas.height)

            for child in shape.children:
                render_shape(layer, child, matrix)

            for y in range(canvas.height):
                for x in range(canvas.width):

                    canvas.blend_pixel(
                        x,
                        y,
                        layer.get_pixel(x, y),
                        shape.style.opacity
                    )

        return

    if isinstance(shape, Path):
        draw_path(canvas, shape, matrix)
        return

    if matrix != Matrix():
        draw_transformed_shape(
            canvas,
            shape,
            matrix
        )
        return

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

    else:
        warnings.warn(
            f"Unsupported shape: {type(shape).__name__}"
        )

def join_pixels(
    canvas: Canvas,
    previous: tuple[float, float],
    vertex: tuple[float, float],
    following: tuple[float, float],
    style: Style
):
    half = style.stroke_width / 2

    ax, ay = previous
    bx, by = vertex
    cx, cy = following

    dx1 = bx - ax
    dy1 = by - ay

    dx2 = cx - bx
    dy2 = cy - by

    length1 = math.hypot(dx1, dy1)
    length2 = math.hypot(dx2, dy2)

    if length1 == 0 or length2 == 0:
        return

    ux1 = dx1 / length1
    uy1 = dy1 / length1

    ux2 = dx2 / length2
    uy2 = dy2 / length2

    if style.stroke_linejoin == "round":
        yield from round_segment_pixels(
            canvas,
            bx, by,
            bx, by,
            half
        )
        return

    cross = ux1 * uy2 - uy1 * ux2

    if abs(cross) < 1e-10:
        return

    side = -1 if cross > 0 else 1

    p1 = (
        bx - side * uy1 * half,
        by + side * ux1 * half
    )

    p2 = (
        bx - side * uy2 * half,
        by + side * ux2 * half
    )

    if style.stroke_linejoin == "bevel":
        yield from polygon_pixels(
            canvas,
            [vertex, p1, p2]
        )
        return

    # Calculate the miter intersection
    offset_x = p2[0] - p1[0]
    offset_y = p2[1] - p1[1]

    t = (
        offset_x * uy2 - offset_y * ux2
    ) / cross

    miter = (
        p1[0] + t * ux1,
        p1[1] + t * uy1
    )

    miter_length = math.hypot(
        miter[0] - bx,
        miter[1] - by
    )

    if miter_length > style.stroke_miterlimit * half:
        yield from polygon_pixels(
            canvas,
            [vertex, p1, p2]
        )
    else:
        yield from polygon_pixels(
            canvas,
            [vertex, p1, miter, p2]
        )

def stroke_path_pixels(
    canvas: Canvas,
    points: list[tuple[float, float]],
    style: Style,
    closed: bool = False
):
    pixels = set()

    if style.stroke is None or style.stroke_width <= 0:
        return pixels

    stroke_points = []

    for point in points:
        if not stroke_points or point != stroke_points[-1]:
            stroke_points.append(point)

    if closed and len(stroke_points) > 1:
        if stroke_points[0] == stroke_points[-1]:
            stroke_points.pop()

    segments = list(
        zip(stroke_points, stroke_points[1:])
    )

    if closed and len(stroke_points) > 1:
        segments.append(
            (stroke_points[-1], stroke_points[0])
        )

    elif not closed and len(stroke_points) == 1:
        segments.append(
            (stroke_points[0], stroke_points[0])
        )

    # Rasterize individual segments
    for i, (start, end) in enumerate(segments):
        line = Line(
            x1=start[0],
            y1=start[1],
            x2=end[0],
            y2=end[1],
            style=style
        )

        start_cap = "butt"
        end_cap = "butt"

        if not closed:
            if i == 0:
                start_cap = style.stroke_linecap

            if i == len(segments) - 1:
                end_cap = style.stroke_linecap

        pixels.update(
            line_pixels(
                canvas,
                line,
                start_cap=start_cap,
                end_cap=end_cap
            )
        )

    # Rasterize joins
    count = len(stroke_points)

    if count >= 3:
        if closed:
            indices = range(count)
        else:
            indices = range(1, count - 1)

        for i in indices:
            previous = stroke_points[(i - 1) % count]
            vertex = stroke_points[i]
            following = stroke_points[(i + 1) % count]

            pixels.update(
                join_pixels(
                    canvas,
                    previous,
                    vertex,
                    following,
                    style
                )
            )

    return pixels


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

    # Draw the stroke, including caps and joins
    if style.stroke is not None and style.stroke_width > 0:

        pixels = stroke_path_pixels(
            target,
            points,
            style,
            closed=closed
        )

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

def render_scene(scene: Scene) -> Canvas:
    canvas = Canvas(scene.width, scene.height)

    viewport = viewbox_matrix(
        scene.width,
        scene.height,
        scene.view_box,
        scene.preserve_aspect_ratio
    )

    root_matrix = (
        parse_transform(scene.root_transform)
        @ viewport
    )

    for shape in scene.shapes:
        render_shape(
            canvas,
            shape,
            root_matrix
        )

    return canvas
