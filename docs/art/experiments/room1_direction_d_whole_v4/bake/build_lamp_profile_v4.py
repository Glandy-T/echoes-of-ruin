"""Continuous, shallow aged-output profile for Direction D v4.

This is one physically continuous 22.5cm recessed diffuser around Room 1.
It intentionally contains no zero-power segments, no periodic ripple and no
black divider frames.  P12 and the main door retain normal residual output;
only two wide, low-frequency dim basins remain elsewhere on the long rear run.
"""
from __future__ import annotations

import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
OUT = HERE / "lamp_segments.json"
BASE_STRENGTH = 18.0
MIN_POWER = 0.60
MAX_POWER = 0.95
STEP_M = 0.25
X0, X1 = 0.205, 20.795
Z_REAR, Z_FRONT = -9.295, -0.205
LONG = X1 - X0
SHORT = Z_FRONT - Z_REAR
PERIMETER = 2.0 * (LONG + SHORT)
P12_S = 3.525 - X0
DOOR_S = 10.5 - X0


def wrap_delta(value: float, centre: float) -> float:
    return (value - centre + PERIMETER / 2.0) % PERIMETER - PERIMETER / 2.0


def raised_cosine(value: float, centre: float, half_width: float) -> float:
    distance = abs(wrap_delta(value, centre))
    if distance >= half_width:
        return 0.0
    return 0.5 + 0.5 * math.cos(math.pi * distance / half_width)


def residual_scale(s: float) -> float:
    """Only two broad troughs; door/P12 brighten smoothly without hard jumps."""
    base = 0.80
    rear_dim_a = 0.13 * raised_cosine(s, 7.15, 3.45)
    rear_dim_b = 0.10 * raised_cosine(s, 16.85, 3.05)
    p12_normal = 0.15 * raised_cosine(s, P12_S, 2.10)
    door_normal = 0.14 * raised_cosine(s, DOOR_S, 2.35)
    return max(MIN_POWER, min(MAX_POWER, base - rear_dim_a - rear_dim_b + p12_normal + door_normal))


def wall_at(s: float) -> tuple[str, float, float, float]:
    if s < LONG:
        return "rear", s, X0 + s, Z_REAR
    if s < LONG + SHORT:
        local = s - LONG
        return "right", local, X1, Z_REAR + local
    if s < 2.0 * LONG + SHORT:
        local = s - LONG - SHORT
        return "front", local, X1 - local, Z_FRONT
    local = s - 2.0 * LONG - SHORT
    return "left", local, X0, Z_FRONT - local


def build_segments() -> list[dict]:
    rows: list[dict] = []
    start, index = 0.0, 0
    ends = {"rear": LONG, "right": LONG + SHORT, "front": 2.0 * LONG + SHORT, "left": PERIMETER}
    while start < PERIMETER - 1e-9:
        wall, _, _, _ = wall_at(start + 1e-9)
        length = min(STEP_M, ends[wall] - start)
        centre = start + length * 0.5
        wall, local, x, z = wall_at(centre)
        scale = residual_scale(centre)
        rows.append({"id": f"{wall}_{index:03d}", "index": index, "wall": wall,
                     "loop_from_m": round(start, 6), "loop_to_m": round(start + length, 6),
                     "loop_center_m": round(centre, 6), "local_center_m": round(local, 6),
                     "length": round(length, 6), "center": [round(x, 6), 3.05, round(z, 6)],
                     "scale": round(scale, 8), "power": round(BASE_STRENGTH * scale, 8)})
        start += length
        index += 1
    return rows


def build_stations() -> list[dict]:
    rows: list[dict] = []
    s = 0.0
    ends = {"rear": LONG, "right": LONG + SHORT, "front": 2.0 * LONG + SHORT, "left": PERIMETER}
    while s < PERIMETER - 1e-9:
        wall, local, x, z = wall_at(s)
        rows.append({"wall": wall, "loop_m": round(s, 6), "local_m": round(local, 6),
                     "center": [round(x, 6), 3.05, round(z, 6)], "scale": round(residual_scale(s), 8)})
        s = min(s + STEP_M, ends[wall])
    wall, local, x, z = wall_at(0.0)
    rows.append({"wall": wall, "loop_m": round(PERIMETER, 6), "local_m": round(local, 6),
                 "center": [round(x, 6), 3.05, round(z, 6)], "scale": round(residual_scale(PERIMETER), 8)})
    return rows


def main() -> None:
    segments, stations = build_segments(), build_stations()
    payload = {
        "schema": "room1-direction-d-v4-continuous-two-basin-profile-v1",
        "coordinate_space": "Godot world metres; y=3.05 in the 22.5cm recessed diffuser channel.",
        "orientation": "s=0 is rear-left (x=.205,z=-9.295); clockwise rear +x, right +z, front -x, left -z.",
        "base_emission_strength": BASE_STRENGTH, "minimum_scale": MIN_POWER, "maximum_scale": MAX_POWER,
        "sample_step_m": STEP_M, "perimeter_m": PERIMETER,
        "anchors": {"P12": {"world": [3.525, -9.295], "loop_m": P12_S}, "door": {"world": [10.5, -9.295], "loop_m": DOOR_S}},
        "formula": "clamp(.80-.13*raised_cosine(s,7.15,3.45)-.10*raised_cosine(s,16.85,3.05)+.15*raised_cosine(s,3.32,2.10)+.14*raised_cosine(s,10.295,2.35),.60,.95)",
        "design_contract": "continuous diffuser; two broad shallow dim basins only; no zero-output segments, no black frames, P12 and door normal-bright.",
        "segments": segments, "stations": stations,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(segments)} pieces; {min(r['scale'] for r in segments):.3f}..{max(r['scale'] for r in segments):.3f})")


if __name__ == "__main__":
    main()
