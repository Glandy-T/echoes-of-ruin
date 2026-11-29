"""Authoritative continuous emergency-light profile for Direction D v2.

The profile is sampled at 0.25 m or less for both Blender's cove emitters and
the runtime's actor-light lookup.  It deliberately contains no binary lamp
states: the same low-frequency periodic function runs through all four room
corners, with only broad residual-power emphasis above P12 and the main door.
"""
from __future__ import annotations

import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
OUT = HERE / "lamp_segments.json"
BASE_STRENGTH = 20.0
MIN_POWER = 0.35
MAX_POWER = 1.0
STEP_M = 0.25

# Godot plan coordinates.  The clockwise loop begins at rear-left and walks
# rear (+x), right (+z), front (-x), then left (-z), returning to this point.
X0, X1 = 0.205, 20.795
Z_REAR, Z_FRONT = -9.295, -0.205
LONG = X1 - X0
SHORT = Z_FRONT - Z_REAR
PERIMETER = 2.0 * (LONG + SHORT)
P12_S = 3.525 - X0
DOOR_S = 10.5 - X0


def wrap_delta(value: float, centre: float) -> float:
    """Signed shortest loop delta, continuous across s=0/perimeter."""
    return (value - centre + PERIMETER / 2.0) % PERIMETER - PERIMETER / 2.0


def residual_scale(s: float) -> float:
    """The canonical v2 low-frequency residual-emergency curve."""
    global_term = (
        0.52
        + 0.085 * math.cos(2.0 * math.pi * (s / PERIMETER - 0.18))
        + 0.055 * math.cos(4.0 * math.pi * (s / PERIMETER + 0.07))
    )
    p12_bump = 0.28 * math.exp(-((wrap_delta(s, P12_S) / 1.45) ** 2))
    door_bump = 0.24 * math.exp(-((wrap_delta(s, DOOR_S) / 1.70) ** 2))
    return max(MIN_POWER, min(MAX_POWER, global_term + p12_bump + door_bump))


def wall_at(s: float) -> tuple[str, float, float, float]:
    """Return wall, local distance, Godot x, Godot z for one loop coordinate."""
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
    segments: list[dict] = []
    start = 0.0
    index = 0
    while start < PERIMETER - 1e-9:
        # Split exactly at a corner; values remain C0 by construction.
        wall, _, _, _ = wall_at(start + 1e-9)
        remaining = {"rear": LONG, "right": LONG + SHORT,
                     "front": 2.0 * LONG + SHORT, "left": PERIMETER}[wall] - start
        length = min(STEP_M, remaining)
        centre_s = start + length * 0.5
        wall, local, x, z = wall_at(centre_s)
        scale = residual_scale(centre_s)
        segments.append({
            "id": f"{wall}_{index:03d}", "index": index,
            "wall": wall, "loop_from_m": round(start, 6),
            "loop_to_m": round(start + length, 6), "loop_center_m": round(centre_s, 6),
            "local_center_m": round(local, 6), "length": round(length, 6),
            "center": [round(x, 6), 3.05, round(z, 6)],
            "scale": round(scale, 8), "power": round(BASE_STRENGTH * scale, 8),
        })
        start += length
        index += 1
    return segments


def build_stations() -> list[dict]:
    """Boundary samples for Blender's linearly interpolated vertex emission."""
    stations: list[dict] = []
    s = 0.0
    while s < PERIMETER - 1e-9:
        wall, local, x, z = wall_at(s)
        stations.append({"wall": wall, "loop_m": round(s, 6),
                         "local_m": round(local, 6), "center": [round(x, 6), 3.05, round(z, 6)],
                         "scale": round(residual_scale(s), 8)})
        wall_end = {"rear": LONG, "right": LONG + SHORT,
                    "front": 2.0 * LONG + SHORT, "left": PERIMETER}[wall]
        s = min(s + STEP_M, wall_end)
    # Repeat the start coordinate at L. This closes the perimeter explicitly.
    wall, local, x, z = wall_at(0.0)
    stations.append({"wall": wall, "loop_m": round(PERIMETER, 6),
                     "local_m": round(local, 6), "center": [round(x, 6), 3.05, round(z, 6)],
                     "scale": round(residual_scale(PERIMETER), 8)})
    return stations


def main() -> None:
    segments = build_segments()
    stations = build_stations()
    payload = {
        "schema": "room1-direction-d-v2-continuous-low-frequency-profile-v1",
        "coordinate_space": "Godot world metres; y=3.05 in the 22.5cm recessed diffuser channel.",
        "orientation": "s=0 is rear-left (x=.205,z=-9.295); clockwise rear +x, right +z, front -x, left -z.",
        "base_emission_strength": BASE_STRENGTH,
        "minimum_scale": MIN_POWER, "maximum_scale": MAX_POWER,
        "sample_step_m": STEP_M, "perimeter_m": PERIMETER,
        "anchors": {"P12": {"world": [3.525, -9.295], "loop_m": P12_S},
                    "door": {"world": [10.5, -9.295], "loop_m": DOOR_S}},
        "formula": "clamp(.52+.085*cos(2pi*(s/L-.18))+.055*cos(4pi*(s/L+.07))+.28*exp(-(wrap(s-3.32)/1.45)^2)+.24*exp(-(wrap(s-10.295)/1.70)^2),.35,1)",
        "segments": segments,
        "stations": stations,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(segments)} pieces; {min(row['scale'] for row in segments):.3f}..{max(row['scale'] for row in segments):.3f})")


if __name__ == "__main__":
    main()
