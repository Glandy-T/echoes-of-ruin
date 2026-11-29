"""Extract the project-owned PixelLab guides from the frozen Room 1 maps."""
import json
from pathlib import Path

from PIL import Image

EXPERIMENT = Path(__file__).resolve().parent
PROJECT = EXPERIMENT.parents[3]
ART = PROJECT / "assets/art"
INPUT = EXPERIMENT / "input"


def load(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def main():
    INPUT.mkdir(exist_ok=True)
    wall = load(ART / "room1_wall_detail_full_r24/wall_rear.png")
    floor = load(ART / "room1_floor_detail_full_r26/floor_with_leaks.png")
    variants = ART / "room1_pod_age_full_r28/layout_variants.json"
    pods = json.loads(variants.read_text(encoding="utf-8"))["pods"]
    maps = next(pod["maps"] for pod in pods if pod["id"] == "P15")
    targets = {
        "wall": (wall.crop((431, 0, 687, 272)), (176, 187)),
        "floor": (floor.crop((558, 236, 814, 492)), (176, 176)),
    }
    for role, size in [("lid", (66, 127)), ("shell_side", (127, 39)), ("shell_end", (66, 39))]:
        targets[role] = (load(PROJECT / maps[role].removeprefix("res://")), size)

    for role, (source, size) in targets.items():
        source.save(INPUT / f"{role}_original.png")
        source.resize(size, Image.Resampling.BOX).save(INPUT / f"{role}.png")

    shell = Image.new("RGB", (128, 80), (114, 118, 116))
    shell.paste(load(INPUT / "shell_side.png"), (0, 0))
    shell.paste(load(INPUT / "shell_end.png"), (0, 41))
    shell.save(INPUT / "shell.png")


if __name__ == "__main__":
    main()
