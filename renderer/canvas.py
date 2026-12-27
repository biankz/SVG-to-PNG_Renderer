from parser.models import Color
import struct
import zlib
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


    def blend_pixel(
        self,
        x: int,
        y: int,
        color: Color,
        opacity: float = 1.0
    ):
        if not self.in_bounds(x, y):
            return

        sr, sg, sb, sa = color
        dr, dg, db, da = self.get_pixel(x, y)

        sa = sa / 255 * max(0.0, min(1.0, opacity))
        da = da / 255

        out_alpha = sa + da * (1 - sa)

        if out_alpha == 0:
            return

        out_red = (sr * sa + dr * da * (1 - sa)) / out_alpha
        out_green = (sg * sa + dg * da * (1 - sa)) / out_alpha
        out_blue = (sb * sa + db * da * (1 - sa)) / out_alpha

        self.set_pixel(
            x,
            y,
            (
                round(out_red),
                round(out_green),
                round(out_blue),
                round(out_alpha * 255)
            )
        )

    @staticmethod
    def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        checksum = zlib.crc32(chunk_type + data)

        return (
            struct.pack(">I", len(data))
            + chunk_type
            + data
            + struct.pack(">I", checksum)
        )
   
    def save_png(self, filename: str):
        signature = b"\x89PNG\r\n\x1a\n"

        header = struct.pack(
            ">IIBBBBB",
            self.width,
            self.height,
            8, # Bit depth
            6, # Color type: RGBA
            0, # Compression method
            0, # Filter method
            0 # Interlace method
        )

        raw_data = bytearray()
        stride = self.width * 4

        for y in range(self.height):
            raw_data.append(0)

            start = y * stride
            end = start + stride

            raw_data.extend(self.pixels[start:end])

        compressed_data = zlib.compress(raw_data)

        with open(filename, "wb") as file:
            file.write(signature)
            file.write(self.png_chunk(b"IHDR", header))
            file.write(self.png_chunk(b"IDAT", compressed_data))
            file.write(self.png_chunk(b"IEND", b""))
