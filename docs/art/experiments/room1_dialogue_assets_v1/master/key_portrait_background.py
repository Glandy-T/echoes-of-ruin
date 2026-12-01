"""Key only the border-connected neutral PixelLab backdrop to transparency."""
from collections import deque
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
raw = Image.open(ROOT.parent / "raw" / "portrait.png").convert("RGBA")
px = raw.load(); w,h = raw.size
seed = px[0,0][:3]
seen, queue = set(), deque()
for x in range(w): queue.extend(((x,0),(x,h-1)))
for y in range(h): queue.extend(((0,y),(w-1,y)))
while queue:
    x,y = queue.popleft()
    if (x,y) in seen or not (0 <= x < w and 0 <= y < h): continue
    seen.add((x,y)); r,g,b,a = px[x,y]
    # Only the uniform grey field connected to the outer border is keyed. The
    # character is never flood-filled even if it shares a nearby grey accent.
    if a == 0 or max(abs(r-seed[0]),abs(g-seed[1]),abs(b-seed[2])) > 3: continue
    px[x,y] = (r,g,b,0)
    queue.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
raw.save(ROOT / "portrait_keyed.png")
