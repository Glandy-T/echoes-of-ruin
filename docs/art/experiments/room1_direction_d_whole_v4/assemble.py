"""Assemble side-by-side plates and validate captures from the isolated F6 scene."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "evidence"
LUMA = np.array((0.2126, 0.7152, 0.0722))
CAMERAS = ("center", "p12", "p17", "pass")
FRONT_PODS = [f"P{i:02}" for i in range(5, 11)]
PLATE_PODS = ["P12", "P16", "P18"]


def rgb(path):
    with Image.open(OUT / (path + ".png")) as source:
        return source.convert("RGB")


def pair(path, images):
    out = Image.new("RGB", (2560, 720))
    for i, im in enumerate(images):
        assert im.size == (1280, 720)
        out.paste(im, (i * 1280, 0))
    out.save(OUT / (path + ".png"))


def details_grid(name, ids):
    cell = (428, 240)
    out = Image.new("RGB", (cell[0] * len(ids), (cell[1] + 26) * 2), "#152124")
    draw = ImageDraw.Draw(out)
    for col, pod in enumerate(ids):
        for row, version in enumerate(("v3", "v4")):
            x, y = col * cell[0], row * (cell[1] + 26)
            draw.text((x + 6, y + 6), f"{pod}  {version}", fill="white")
            frame = rgb(f"details/{pod}_{version}").resize(cell, Image.Resampling.NEAREST)
            out.paste(frame, (x, y + 26))
    out.save(OUT / (name + ".png"))


def motion_preview(source, target, count, duration):
    frames = [rgb(f"{source}/{i:03}") for i in range(count)]
    for im in frames:
        assert im.size == (640, 360)
    sheet = Image.new("RGB", (960, 720))
    for i, key in enumerate(np.linspace(0, count-1, 24, dtype=int)):
        sheet.paste(frames[key].resize((160, 180), Image.Resampling.NEAREST), (160*(i % 6), 180*(i // 6)))
    palette = sheet.quantize(colors=256, dither=Image.Dither.NONE)
    cache = {}
    indexed = []
    for im in frames:
        key = im.tobytes()
        if key not in cache:
            index = im.quantize(palette=palette, dither=Image.Dither.NONE)
            cache[key] = index.resize((1280, 720), Image.Resampling.NEAREST)
        indexed.append(cache[key])
    output = OUT / f"{target}.gif"
    indexed[0].save(output, save_all=True, append_images=indexed[1:], duration=duration, loop=0, optimize=False)
    with Image.open(output) as result:
        assert result.size == (1280,720)
        total = 0
        for i in range(result.n_frames):
            result.seek(i)
            total += result.info["duration"]
        assert total == count * duration


    lossless_motion(frames, OUT / f"{target}_lossless.png", duration)


def lossless_motion(frames, output, duration):
    # Retain full RGB gradients and coalesce identical consecutive samples.
    samples = []
    holds = []
    previous = None
    for frame in frames:
        assert frame.size == (640, 360)
        key = frame.tobytes()
        if key == previous:
            holds[-1] += duration
        else:
            samples.append(frame.resize((1280, 720), Image.Resampling.NEAREST))
            holds.append(duration)
        previous = key
    samples[0].save(output, save_all=True, append_images=samples[1:], duration=holds,
                    loop=0, disposal=0, blend=0)
    with Image.open(output) as result:
        assert result.n_frames == len(samples)
        for index, (expected, hold) in enumerate(zip(samples, holds)):
            result.seek(index)
            assert result.convert("RGB").tobytes() == expected.tobytes(), (output,index)
            assert result.info["duration"] == hold, (output,index)


def fine_preview():
    grades = ("soft", "fine", "seven")
    shots = [rgb(f"grades/{name}") for name in grades]
    assert shots[1].tobytes() == rgb("grades/fine_restored").tobytes()
    plate = Image.new("RGB", (3840,720))
    detail = Image.new("RGB", (1440,244))
    stats = {}
    for col, (name, image) in enumerate(zip(grades, shots)):
        assert image.size == (1280,720)
        plate.paste(image,(1280*col,0))
        wall = image.crop((64,54,544,298))
        detail.paste(wall,(480*col,0))
        native = np.asarray(image)[::2,::2]
        assert np.array_equal(native,np.asarray(image)[1::2,1::2])
        sample = native[32:140,125:180]
        stats[name] = {"wall_colors": len(np.unique(sample.reshape(-1,3),axis=0)),
                       "mean_wall_luma": round(float((sample @ LUMA).mean()),3)}
    assert shots[0].crop((50,22,1200,31)).tobytes() == shots[1].crop((50,22,1200,31)).tobytes()
    for subject in ((628,336,648,390), (631,287,643,294)):
        assert shots[0].crop(subject).tobytes() == shots[1].crop(subject).tobytes()
    assert abs(stats["fine"]["mean_wall_luma"] - stats["soft"]["mean_wall_luma"]) < 2.0
    plate.save(OUT / "grades/compare.png")
    detail.save(OUT / "grades/wall_detail.png")
    frames = [rgb(f"grades/walk/{i:03}") for i in range(24)]
    lossless_motion(frames, OUT / "grades/walk_lossless.png", 100)
    result = {"native_viewport":[640,360],"V_cycle":list(grades),"fine_U_restore":True,
              "wall":stats,"walk_duration_ms":2400}
    (OUT / "grades/verification.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result, indent=2))


def occlusions():
    panels = Image.new("RGB", (960, 460), "#152124")
    draw = ImageDraw.Draw(panels)
    report = {}
    for i, pod in enumerate(FRONT_PODS):
        frames = [np.asarray(rgb(f"occlusion/{pod}_{s}")) for s in ("both", "pod", "actor", "empty")]
        both, base, actor, empty = frames
        sole_actor = np.any(actor != empty, axis=2)
        with_pod = np.any(both != base, axis=2)
        blocked = sole_actor & ~with_pod
        assert sole_actor.any() and blocked.any() and (sole_actor & with_pod).any(), pod
        report[pod] = {"visible_actor_alone": int(sole_actor.sum()), "occluded_actor_px": int(blocked.sum())}
        x, y = (i % 3) * 320, (i // 3) * 230
        draw.text((x + 5, y + 5), f"{pod}  v4", fill="white")
        img = Image.fromarray(both)
        img = img.crop((395, 170, 885, 530)).resize((320, 208), Image.Resampling.NEAREST)
        panels.paste(img, (x, y + 22))
    panels.save(OUT / "front_occlusions.png")
    return report


def blue_pixels(id, grade):
    frame = np.asarray(rgb(f"details/{id}_{grade}"), dtype=np.int16)[::2, ::2]
    r,g,b = frame.transpose(2,0,1)
    # The artifact is conspicuously saturated primary blue, unlike the cool
    # steel, cyan tubes and blue-grey floor, all of which carry green energy.
    return int(((b >= 30) & (b > g * 1.6 + 5) & (b > r * 1.7 + 8)).sum())


def main():
    take = json.loads((OUT / "capture.json").read_text(encoding="utf8"))
    report = {"lamp_station_count":take["lamp_station_count"]}
    assert report["lamp_station_count"] > 0
    assert all(v for k,v in take["checks"].items() if k.endswith("_switch") or isinstance(v,bool)), take["checks"]
    assert 2.5 < take["checks"]["walk_distance"] < 2.7
    report["camera_luma"] = {}
    for view in CAMERAS:
        frames = [rgb(f"{view}_{m}") for m in ("frozen","v3","v4")]
        pair(f"{view}_pair", frames[1:])
        report["camera_luma"][view] = {
            mode: round(float(np.dot(ImageStat.Stat(image).mean,LUMA)),3)
            for mode,image in zip(("frozen","v3","v4"),frames)
        }
        v4 = np.asarray(frames[-1])
        assert np.array_equal(v4[::2,::2],v4[1::2,::2])
        assert np.array_equal(v4[:,::2],v4[:,1::2])
    shades = {}
    for version in ("v3", "v4"):
        centre = np.asarray(rgb(f"center_{version}")) @ LUMA
        shades[version] = {
            "darkest_decile": round(float(np.percentile(centre, 10)), 3),
            "floor_median": round(float(np.median(centre[420:680,430:580])), 3),
            "diffuser_core_mean": round(float(centre[20:34,350:900].mean()), 3),
        }
    assert shades["v4"]["darkest_decile"] < shades["v3"]["darkest_decile"] * 0.80
    assert shades["v4"]["diffuser_core_mean"] > shades["v3"]["diffuser_core_mean"]
    report["center_brightness"] = shades
    pair("seven_soft", [rgb("center_seven"),rgb("center_v4")])
    pair("details/inner_pair", [rgb("details/P12_interior_v3"),rgb("details/P12_interior_v4")])
    details_grid("plate_pods", PLATE_PODS)
    details_grid("front_pods_1", FRONT_PODS[:3])
    details_grid("front_pods_2", FRONT_PODS[3:])
    report["front_occlusions"] = occlusions()
    report["blue_native_pixels"] = {
        id: {version: blue_pixels(id, version) for version in ("v3","v4","seven")}
        for id in FRONT_PODS
    }
    assert all(counts["v4"] == counts["seven"] == 0 for counts in report["blue_native_pixels"].values())
    motion_preview("walk", "walk", 24, 100)
    motion_preview("idle", "idle", 270, 50)
    (OUT / "verification.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fine-preview", action="store_true")
    if parser.parse_args().fine_preview:
        fine_preview()
    else:
        main()
