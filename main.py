import argparse
import sys
import xml.etree.ElementTree as ET

from parser.svg_parser import SVGParser
from renderer.shapes import render_scene

def main():
    argument_parser = argparse.ArgumentParser(
        description="Convert SVG images to PNG"
    )

    argument_parser.add_argument(
        "input",
        help="Path to the input SVG file"
    )

    argument_parser.add_argument(
        "output",
        help="Path to the output PNG file"
    )

    args = argument_parser.parse_args()

    try:
        svg_parser = SVGParser()
        scene = svg_parser.parse(args.input)

        canvas = render_scene(scene)

        canvas.save_png(args.output)

        print(f"Image saved to {args.output}")

    except (OSError, ValueError, ET.ParseError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
