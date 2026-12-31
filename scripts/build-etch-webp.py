#!/usr/bin/env python3
"""Build the ETCH-AI-SKETCH delivery derivative at quality 90; retain the PNG master."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/img/etch-ai-sketch-using-a-council-to-design-at-velocity.png"
OUTPUT = ROOT / "assets/img/webp/etch-ai-sketch-using-a-council-to-design-at-velocity.webp"
MAX_BYTES = 300_000


def main():
    with Image.open(SOURCE) as image:
        source = image.convert("RGBA")
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        source.save(OUTPUT, "WEBP", quality=90, method=6)
    with Image.open(OUTPUT) as image:
        assert image.size == source.size, "Derivative dimensions changed"
    assert OUTPUT.stat().st_size <= MAX_BYTES, "Derivative is over the size limit"
    print(f"{source.width}x{source.height}; "
          f"{SOURCE.stat().st_size} -> {OUTPUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
