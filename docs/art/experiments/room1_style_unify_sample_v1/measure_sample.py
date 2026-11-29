"""Build the reviewer-facing measurement table from native pixels and Godot."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from check_frames import sprite_metrics

ROOT = Path(__file__).resolve().parent


def load_record(name):
    return json.loads((ROOT / "evidence" / name).read_text(encoding="utf-8"))


def tone(path):
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"))
    intensity = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return f"{intensity.mean():.1f} / {np.median(intensity):.1f}"


def main():
    projection = load_record("projection.json")
    motion = load_record("hero_motion_test.json")
    frames = load_record("frame_checks.json")
    lines = [
        "# Room 1 实测",
        "",
        "在 1280 × 720 的正常游戏机位，用 Godot Camera3D 投影每个原生像素的两个轴。"
        "墙、地取各自小样中心，人物取精灵中心，P15 每张图取面向相机且投影面积最大的三角面中心。"
        "侧壁与地板因透视压缩，横纵读数会不同。",
        "",
        "| 表面 | 原生 px/m（U × V） | 屏幕 px/原生像素（U × V） |",
        "|---|---:|---:|",
    ]
    labels = {"hero": "主角", "wall": "后墙", "floor": "地坪", "lid": "P15 顶盖",
              "shell_end": "P15 端面", "shell_side": "P15 长侧"}
    for key, label in labels.items():
        m = projection[key]
        lines.append(f"| {label} | {m['u_texels_per_m']:.2f} × {m['v_texels_per_m']:.2f} "
                     f"| {m['u_screen_px']:.2f} × {m['v_screen_px']:.2f} |")
    lines += [
        "", "## 原生贴图",
        "",
        "亮度按 sRGB 文件编码值算 Y′（0–255）。单像素定义为八邻域内没有同色邻居的非透明像素，"
        "分母为非透明像素数。各贴图独立计色；精灵眼睛等有意点出的细节也会被这个几何指标计入。",
        "",
        "| 表面 | 色数 原→新 | 单像素率 原→新 | 原均值 / 中位 | 新均值 / 中位 |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, label in labels.items():
        if key == "hero":
            continue
        original = ROOT / "input" / f"{key}_original.png"
        final = ROOT / "final" / f"{key}.png"
        a, b = sprite_metrics(original), sprite_metrics(final)
        lines.append(f"| {label} | {a['colors']} → {b['colors']} | {a['isolated_percent']:.2f}% → "
                     f"{b['isolated_percent']:.2f}% | {tone(original)} | {tone(final)} |")
    for key, data in frames["sprites"].items():
        if key.endswith("45/01.png") or key.endswith("frames/07.png"):
            pose = "站立" if "/45/" in key else "行走第 7 帧"
            lines.append(f"| 主角{pose} | {data['colors']} → {data['colors']} | "
                         f"{data['isolated_percent']:.2f}% → {data['isolated_percent']:.2f}% | — | — |")
    lines += ["", "## 走速与走廊", "",
              f"- 小样普通走速 1.1 m/s，12 帧 / 1.08 秒。目标整周期 1.188 m，"
              f"实测 {motion['measured_phase_travel_m']:.4f} m；Shift 小跑保持 2.5 m/s。",
              "- 帧相位覆盖 0–11。脚掌接触点会随原画从后跟移向前掌，周期位移与单帧脚掌位移分别记录。",
              "- 走廊图底部 158 行的颜色见 [帧像素核对](evidence/frame_checks.json)。",
              "- 四次 PixelLab 网页 Pro 重画，合计实扣 40 generations，"
              "详见[原始提示词和额度账本](pixellab.json)。", ""]
    (ROOT / "MEASUREMENTS.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
