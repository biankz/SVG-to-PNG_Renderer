from parser.models import Color

class Canvas:
    def __init__(
        self,
        width: int,
        height: int,
        background: Color = (0, 0, 0, 0)
    ):
        if width <= 0 or height <= 0:
            raise ValueError("Invalid canvas dimensions")

        self.width = width
        self.height = height

        self.pixels = bytearray(bytes(background) * (width * height))

    def in_bounds(self, x: int, y: int) -> bool:
        return (
            0 <= x < self.width
            and 0 <= y < self.height
        )

    def get_index(self, x: int, y: int) -> int:
        return (y * self.width + x) * 4

    def get_pixel(self, x: int, y: int) -> Color:
        if not self.in_bounds(x, y):
            raise IndexError("Pixel outside canvas")

        index = self.get_index(x, y)

        return tuple(self.pixels[index:index + 4])

    def set_pixel(self, x: int, y: int, color: Color):
        if not self.in_bounds(x, y):
            return

        index = self.get_index(x, y)

        self.pixels[index:index + 4] = bytes(color)

    def clear(self, color: Color = (0, 0, 0, 0)):
        self.pixels[:] = bytes(color) * (
            self.width * self.height
        )