# Room 1 统一画风小样

[同机位审图](preview.html)支持整室站立、行走、局部近看与走廊。勾选「以原始像素 1:1 并排」后，每张游戏截图占 1280 × 720 像素。较窄屏幕可以横向滚动，也可以点击单张查看。

## 在 Godot 里切换

打开 `scenes/dev/room1_style_unify_sample_v1.tscn`，按 **F6** 运行当前场景。**U** 在原版和小样间切换，WASD 移动，Shift 小跑。审图以工程的 GL Compatibility 和 1280 × 720 窗口为准。

进入小样后按 **V** 循环比较 A 连续光、B 五阶和 C 七阶。站立原图和同步行走动图见[纹素分阶光对照页](../room1_light_steps_v1/preview.html)。

- 镜头里门旁两块墙板合用一张 176 × 187 原生贴图，覆盖 3.2 × 3.4 m。脚下地坪为 176 × 176，覆盖 3.2 × 3.2 m。舱外壳和顶盖只换 P15 的三个贴图绑定。
- 主角沿用同一套站立与行走精灵。原版保留按八分之一量化的方向光，小样使用世界高度上的连续光照，在冷灰绿环境光乘色中混入 10%。墙灯、舱屏、脚底接触影和房间现有烘焙光仍参与效果。
- 原版普通走速 2.0 m/s，小样 1.1 m/s，两侧小跑均为 2.5 m/s。走廊剖切外背景在小样中为 `#06090A`。

## 贴图来源

四张底图全部裁自本项目已冻结的墙 r24、地 r26 和 P15 的 r28 表面。PixelLab Pro 收到双墙板、地坪、舱盖、合版舱壳各一张。四次各标价 10 generations，账户实测从 400/2000 到 440/2000。生成阶段未使用外部作品图。

[实际提示词与到账记录](pixellab.json) · [上传底图](input/) · [四张原始下载](raw/) · [Aseprite 分层母版](editable/) · [最终贴图](final/) · [色数、明度与单像素统计](texture_metrics.csv)

## 审图读数

[实测表](MEASUREMENTS.md)列出原生密度、两个方向的实机像素间距、各面的色数与亮度。站立时主角一格约占 1.91 × 1.88 屏幕像素，门旁后墙约 2.00 × 2.02。墙和地坪在内存中以最近邻回填到冻结的 80 px/m 图集，所以单格占一个或两个旧图集像素，表内给的是原生格子的平均投影间距。P15 的三个 UV 面直接使用最终原生图。

实际发送两次 U 之后，[站立画面逐像素复原](evidence/keyboard_toggle.json)。走路可查看[真实行走的 12 帧](evidence/gait_cycle/walk_contact_sheet_3x.png)，或在 F6 试玩时沿地坪细槽观察支撑脚。

## 实机复现

在项目根目录运行以下命令。先用 Godot 编辑器打开工程一次以完成资产导入。

```powershell
godot --path . --rendering-method gl_compatibility --resolution 1280x720 res://scenes/dev/capture_room1_style_unify_sample_v1.tscn
godot --headless --path . --script res://docs/art/experiments/room1_style_unify_sample_v1/check_hero_motion.gd
python docs/art/experiments/room1_style_unify_sample_v1/check_frames.py
python docs/art/experiments/room1_style_unify_sample_v1/measure_sample.py
```

两组画面使用相同人物站位、镜头和动作帧。室内游戏机位用于裁决整体风格，近看机位仅供检查材质和受光。地坪的世界尺度固定，在透视镜头里，沿纵深方向看到的像素会比横向更窄。
