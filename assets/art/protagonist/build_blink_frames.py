"""Build the approved nine-pixel blink variant for each idle-B frame.

The blink reference is the accepted base pose with only its eyelid pixels
changed. Keeping this tiny derivation here makes the exported runtime fully
self-contained while retaining the original source frames beside it.
"""

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).parent
BASE = ROOT / "idle" / "base.png"
BLINK = ROOT / "idle" / "blink.png"
INPUT = ROOT / "idle" / "B"
OUTPUT = ROOT / "idle" / "B_blink"


def main() -> None:
    base = Image.open(BASE).convert("RGBA")
    blink = Image.open(BLINK).convert("RGBA")
    if base.size != (128, 128) or blink.size != base.size:
        raise ValueError("approved blink source must match the 128x128 base pose")
    delta = [
        (x, y, blink.getpixel((x, y)))
        for y in range(base.height)
        for x in range(base.width)
        if base.getpixel((x, y)) != blink.getpixel((x, y))
    ]
    if len(delta) != 9:
        raise ValueError(f"expected the approved nine-pixel blink delta, got {len(delta)}")
    OUTPUT.mkdir(exist_ok=True)
    for source in sorted(INPUT.glob("*.png")):
        image = Image.open(source).convert("RGBA")
        if image.size != base.size:
            raise ValueError(f"unexpected idle frame size: {source}")
        for x, y, colour in delta:
            image.putpixel((x, y), colour)
        image.save(OUTPUT / source.name)


if __name__ == "__main__":
    main()
