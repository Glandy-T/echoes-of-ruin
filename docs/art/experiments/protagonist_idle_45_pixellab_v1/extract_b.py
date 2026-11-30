"""Extract original colour cels from the Pixelorama result, excluding the skeleton."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "protagonist_walk_side_r3"))
from review import read_layer
from unpack import unpack
with ZipFile(ROOT / "raw/B1.pxo") as archive:
    project = json.loads(archive.read("data.json"))
    names = [layer["name"] for layer in project["layers"]]
    print(names)
    sheet = Image.new("RGBA", (640, 128))
    for n in range(1, 6):
        layer = "Layer 1" if n == 1 else "PixelLab - Generation"
        frame = read_layer(archive, project, n, names.index(layer) + 1)
        assert frame.getbbox()
        sheet.paste(frame, ((n - 1) * 128, 0))
    sheet.save(ROOT / "raw/B1.png")
unpack(ROOT / "raw/B1.png")
