import unittest
import tempfile
from pathlib import Path

from renderer.canvas import Canvas


class TestCanvas(unittest.TestCase):

    def setUp(self):
        self.canvas = Canvas(100, 100)

    def test_canvas_dimensions(self):
        self.assertEqual(self.canvas.width, 100)
        self.assertEqual(self.canvas.height, 100)

    def test_buffer_size(self):
        self.assertEqual(len(self.canvas.pixels), 100 * 100 * 4)

    def test_default_background(self):
        self.assertEqual(
            self.canvas.get_pixel(0, 0),
            (0, 0, 0, 0)
        )

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            Canvas(0, 100)

        with self.assertRaises(ValueError):
            Canvas(100, -1)

    def test_set_and_get_pixel(self):
        self.canvas.set_pixel(10, 20, (255, 0, 0, 255))

        self.assertEqual(
            self.canvas.get_pixel(10, 20),
            (255, 0, 0, 255)
        )

    def test_out_of_bounds(self):
        self.assertFalse(self.canvas.in_bounds(-1, 0))
        self.assertFalse(self.canvas.in_bounds(100, 0))
        self.assertTrue(self.canvas.in_bounds(99, 99))

    def test_get_pixel_out_of_bounds(self):
        with self.assertRaises(IndexError):
            self.canvas.get_pixel(100, 100)

    def test_set_pixel_out_of_bounds(self):
        original = self.canvas.pixels[:]

        self.canvas.set_pixel(-1, 0, (255, 0, 0, 255))

        self.assertEqual(self.canvas.pixels, original)

    def test_clear(self):
        self.canvas.clear((255, 255, 255, 255))

        self.assertEqual(
            self.canvas.pixels,
            bytearray(bytes((255, 255, 255, 255)) * 10000)
        )

    def test_alpha_blending(self):
        self.canvas.set_pixel(10, 10, (0, 0, 255, 255))

        self.canvas.blend_pixel(
            10, 10, (255, 0, 0, 255), 0.5
        )

        self.assertEqual(
            self.canvas.get_pixel(10, 10),
            (128, 0, 128, 255)
        )

    def test_blending_transparent_background(self):
        self.canvas.blend_pixel(
            10, 10, (255, 0, 0, 255), 0.5
        )

        self.assertEqual(
            self.canvas.get_pixel(10, 10),
            (255, 0, 0, 128)
        )

    def test_zero_opacity(self):
        self.canvas.set_pixel(10, 10, (0, 0, 255, 255))

        self.canvas.blend_pixel(
            10, 10, (255, 0, 0, 255), 0.0
        )

        self.assertEqual(
            self.canvas.get_pixel(10, 10),
            (0, 0, 255, 255)
        )

    def test_png_export(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "test.png"

            self.canvas.save_png(filename)

            self.assertTrue(filename.exists())

            data = filename.read_bytes()

            self.assertEqual(
                data[:8],
                b"\x89PNG\r\n\x1a\n"
            )

            self.assertEqual(data[12:16], b"IHDR")
            self.assertEqual(data[-8:-4], b"IEND")


if __name__ == "__main__":
    unittest.main()
