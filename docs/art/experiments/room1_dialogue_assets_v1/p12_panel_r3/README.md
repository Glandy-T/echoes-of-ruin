# P12 调查特写 · 舱头构图

r2 的厚边框和放大姓名让屏幕像一台独立显示器。r3 对照 [P12 原舱体](../../room1_direction_d_whole_v4/evidence/details/P12_v4.png) 重排构图。上面是伸向后方的舱盖，下面是带编号的装甲鼻部，中间留一块窄边嵌入式状态屏。

- 生成概念用内置生图。输入是项目自身的 P12 实机镜头，作用是约束外形和颜色。原始概念保存于 `input/concept_panel.png`，PixelLab 消耗 0。
- 屏幕实用高度为约 46 原生像素，三个条目都用项目的 16 px DotGothic16。姓名与舱号同排，状态单独一行，靠明度和位置区分。
- [审图页](preview.html)包含 r2 与 r3 的 1× 对照、现行 F5 贴图画面和 r3 的同机位实机小样。复拍使用 [审图脚本](../p12_panel_r2/capture.gd) 与参数 `-- --pod-shaped`。
- r3 仅用于审图，正式资源仍从原路径读取。

## 概念生成提示词

> Create a fresh hand-drawn 2D pixel-art investigation illustration, landscape 320:210. Use the referenced original game render ONLY to preserve the exact cryopod design. Frame the integrated FOOT END of that same low, wide cryopod at close range, with the lid receding into the upper picture and the bulky sloped cold grey-green armour nose filling the lower picture. The lid and angular chassis should be recognizable first. At the JOIN between the lid and the nose is a SMALL flat recessed status screen that is inset into the slope, flush with the armoured moulding. This is a little part of the cryopod, NOT a freestanding monitor, not a TV or kiosk. Screen inset width about 55 to 60 percent of frame and height about 29 to 32 percent of frame, centered horizontally in the lower middle. Its dark blue-green face is almost rectangular and level, only a tiny bit trapezoidal due to the lid angle, and completely BLANK for three lines of separately typeset pixel text. Show a large readable section of the pod lid above the screen and of the plain stepped metal nose below it. Use very broad hard-edged low contrast pixel clusters, small pixel corners at 320x210 game size, quiet old industrial conditions, cold grey-green armor rather than bright cyan, charcoal blue-black recesses, only three discrete shading levels on the sloped lid. The pod's materials and color relationship should feel like the same dark room in the input image. Subdued shadow with a small dark strip at the image edge. No large separate frame around the screen, no luminous outlines, no gloss, no rendering gradients, no floating decoration, no logos or text. Keep the narrow hairline screen seam and solid-weight cryopod casing.
