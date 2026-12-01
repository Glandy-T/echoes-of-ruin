# P12 调查特写构图与文字小样

从整张画面的像素块面重新做构图。现行 P12 特写只提供设备结构，保留嵌入屏、冷灰青舱体和装甲收边。小样用简化的倒角、整块暗色屏面和少量结构层次表现原设备。

- 用内置生图工具画无字的构图概念。生成原图位于 `input/concept_panel.png`，尺寸按 320×210 最近邻取样。
- 用与正式对话同一套 DotGothic16 排出 `P12`、`グラン`、`緊急覚醒完了`。舱号和状态使用 16 px，名字使用 32 px。关闭抗锯齿和次像素定位，字色分两档。
- [审图页](preview.html)含 320×210 原图并排，以及 Room 1 第二句 P12 调查对白的 640×420 特写。Godot 审图脚本只在该进程的活动对白替换贴图。正式运行资源仍按当前版本读取。
- 小样待审。PixelLab 消耗 0。

## 概念生成提示词

> Draw a brand-new 2D retro pixel-art investigation close-up for this same Room 1 cryopod status panel. The image reference is ONLY a guide for the hardware (an inset wide status display set in a cool blue-grey rectangular cryopod chassis), completely redraw the composition and simplify it to hand-placed pixel clusters. Landscape 320:210 proportions. Top-down by just a few degrees, front of monitor almost parallel to the image. The solid cold-grey lid shoulder and a few sharply stepped bevels frame the display, tightly cropped, with a little dark negative space at the top corners. Make the wide screen itself a single uninterrupted nearly flat DARK muted teal rectangle in the center, left edge near 8% of the art width, right edge near 92%, top at 24%, bottom at 80%. Leave this rectangle EMPTY for game typography, absolutely no text, letters, mock glyphs, grids, UI boxes or random decorative rectangles. Single restrained indicator at the bottom right of the bezel if needed. The cryopod is a quiet old industrial facility, color grouping similar to a crisp limited palette 2D pixel illustration, broad flat 2–3 shade armour shapes, one-pixel stepped edge highlights, no gradients, reflections, bloom, photographs, noise, or rendered 3D realism. Keep overall darkness clean and readable. No extra objects, no logos, no warning stripes, no decoration. This is a readable scene-specific pixel-art illustration, with natural pixel scale throughout.
