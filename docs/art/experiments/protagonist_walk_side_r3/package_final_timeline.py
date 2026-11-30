"""Package approved PNG frames into a lossless, single-layer Aseprite timeline.

This only fills a missing editable master. Every cel is compressed directly
from the approved RGBA PNG, and the verifier proves every recovered cel byte
matches its input. It is deliberately not an art-editing step.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

from PIL import Image


EXPERIMENTS = Path(__file__).resolve().parents[1]
TEMPLATE = EXPERIMENTS / "protagonist_five_idle_eyes_r3" / "final_90.aseprite"


def chunk(kind: int, body: bytes) -> bytes:
    return struct.pack("<IH", len(body) + 6, kind) + body


def layer(name: str) -> bytes:
    encoded = name.encode("utf-8")
    # visible + editable; normal blend mode, 255 opacity
    return chunk(0x2004, struct.pack("<6HB3xH", 3, 0, 0, 0, 0, 0, 255, len(encoded)) + encoded)


def cel(index: int, pixels: bytes, width: int, height: int) -> bytes:
    return chunk(0x2005, struct.pack("<HhhBH7xHH", index, 0, 0, 255, 2, width, height) + zlib.compress(pixels, 9))


def tag(name: str, last_frame: int) -> bytes:
    encoded = name.encode("utf-8")
    # One forward-playing tag. The reserved fields follow the Aseprite v1.3
    # chunk layout and are intentionally zeroed.
    body = struct.pack("<H8x", 1)
    body += struct.pack("<HHBH4B8xH", 0, last_frame, 0, 0, 0, 0, 0, 0, len(encoded)) + encoded
    return chunk(0x2018, body)


def template_defaults(data: bytes) -> tuple[bytearray, list[bytes]]:
    header = bytearray(data[:128])
    magic, frame_count, width, height, depth = struct.unpack_from("<5H", header, 4)
    if (magic, frame_count, width, height, depth) != (0xA5E0, 1, 128, 128, 32):
        raise ValueError("unexpected Aseprite template format")
    defaults: list[bytes] = []
    position = 144
    while position < len(data):
        size, kind = struct.unpack_from("<IH", data, position)
        if kind in (0x2007, 0x2019):
            defaults.append(data[position : position + size])
        position += size
    return header, defaults


def duration(index: int, frames: int, total_ms: int) -> int:
    return round((index + 1) * total_ms / frames) - round(index * total_ms / frames)


def build(inputs: list[Path], output: Path, total_ms: int, tag_name: str) -> dict:
    header, defaults = template_defaults(TEMPLATE.read_bytes())
    rgba: list[bytes] = []
    for path in inputs:
        image = Image.open(path).convert("RGBA")
        if image.size != (128, 128):
            raise ValueError(f"expected 128x128: {path}")
        rgba.append(image.tobytes())
    frames = bytearray()
    for index, pixels in enumerate(rgba):
        parts: list[bytes] = []
        if index == 0:
            parts.extend(defaults)
            parts.append(layer("Approved final PNG"))
            parts.append(tag(tag_name, len(rgba) - 1))
        parts.append(cel(0, pixels, 128, 128))
        payload = b"".join(parts)
        frames += struct.pack("<IHHH2xI", 16 + len(payload), 0xF1FA, len(parts), duration(index, len(rgba), total_ms), len(parts))
        frames += payload
    struct.pack_into("<I", header, 0, 128 + len(frames))
    struct.pack_into("<H", header, 6, len(rgba))
    struct.pack_into("<H", header, 18, duration(0, len(rgba), total_ms))
    output.write_bytes(header + frames)
    verify = verify_file(output, inputs, total_ms)
    verify.update({
        "status": "PASS",
        "tag": tag_name,
        "single_editable_layer": "Approved final PNG",
        "input_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        "output": output.name,
    })
    return verify


def verify_file(path: Path, inputs: list[Path], total_ms: int) -> dict:
    data = path.read_bytes()
    _, magic, frame_count, width, height, depth = struct.unpack_from("<I5H", data, 0)
    if (magic, frame_count, width, height, depth) != (0xA5E0, len(inputs), 128, 128, 32):
        raise AssertionError("invalid Aseprite header")
    position = 128
    durations: list[int] = []
    cel_pixels: list[bytes] = []
    layer_count = 0
    tag_count = 0
    for frame_index in range(frame_count):
        size, frame_magic, count, frame_duration = struct.unpack_from("<IHHH", data, position)
        if frame_magic != 0xF1FA:
            raise AssertionError("invalid frame magic")
        end = position + size
        position += 16
        durations.append(frame_duration)
        for _ in range(count):
            chunk_size, kind = struct.unpack_from("<IH", data, position)
            if kind == 0x2004:
                layer_count += 1
            elif kind == 0x2018:
                tag_count += 1
            elif kind == 0x2005:
                cel_pixels.append(zlib.decompress(data[position + 26 : position + chunk_size]))
            position += chunk_size
        if position != end:
            raise AssertionError("frame chunk boundary mismatch")
    if position != len(data) or len(cel_pixels) != len(inputs):
        raise AssertionError("unexpected cel count")
    expected = [Image.open(source).convert("RGBA").tobytes() for source in inputs]
    if cel_pixels != expected:
        raise AssertionError("cel pixels differ from approved input")
    if sum(durations) != total_ms or layer_count != 1 or tag_count != 1:
        raise AssertionError("timeline metadata mismatch")
    return {
        "canvas": [128, 128],
        "frame_count": frame_count,
        "cycle_ms": sum(durations),
        "frame_durations_ms": durations,
        "pixel_equality": "RGBA byte-exact for every cel",
        "layer_count": layer_count,
        "tag_count": tag_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cycle-ms", required=True, type=int)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    result = build(args.inputs, args.output, args.cycle_ms, args.tag)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
