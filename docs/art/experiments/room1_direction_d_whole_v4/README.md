# Room 1 · 方向 D v4

[实机审图](preview.html) · [烘焙与复现](bake/README.md) · [舱体修正](art/README_pod_fixes.md)

2026-11-30 已转入正式 F5，默认细分阶与 640×360 最近邻视口。[正式实机画面](evidence/formal/room.png) · [主门开启](evidence/formal/door_open.png) · [4F 走廊](evidence/formal/corridor.png)。本目录保留最终 Blender 母版、材质源文件和原审图。原 F6 审查、完整重烘链与中间帧留在 [转正前快照](https://github.com/Glandy-T/echoes-of-ruin/tree/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_direction_d_whole_v4)。

原审查快照中，打开 `scenes/dev/room1_direction_d_whole_v4.tscn` 后按 F6。U 切换冻结版／方向 D v4，V 循环柔光 → 细分阶 → 七阶，B 切 640×360／原生 1280×720。Q 环顾，E 抚臂。PixelLab 消耗 0。

沿用 37 px/m 颜色图和连续 22.5 cm 灯槽。墙、地坪、舱体和门的显示空间黑位补偿由约 (20,29,33) 压至 (4,8,10)。连续灯带采用两处宽缓浅衰减，亮度锚点在 P12 和主门一带。灯罩核心和边沿使用同一灯带亮度图，向下只扩几颗纹素的冷白邻域光。柔光作为默认，七阶供对照。主角受光单独依据分段曲线计算，接入已认可的 B 呼吸、环顾和抚臂，以及角色地面投影。

编号牌 P12、P16、P18 使用共同浅灰底。P12 开盖内衬经无抖动降色。舱体静态光图在 UV2 内原位取样，消除跨图岛的边缘色点。墙地的 37 px/m 贴图保持最近邻。

## 复查

`scenes/dev/capture_room1_direction_d_whole_v4.tscn` 用 Godot 4.6.2 Compatibility、1280×720、60 Hz 固定模拟帧率拍摄。运行 `assemble.py` 生成并排图、近景板和两个 GIF。v3/v4 用同一相机与 B 静息帧，冻结版使用它的原生显示分辨率。素材近景用技术镜头，行走走 144 个物理帧，每 6 帧录一张，GIF 按 10 fps 播放 2.4 秒。待机 GIF 从 640×360 视口捕获 `Q/E` 触发与同场景的 B 呼吸。内部帧均用最近邻放大到 1280×720。

[画面读回](evidence/verification.json) · [捕获记录](evidence/capture.json) · [EXR 与 UV2 复核](bake/bake_check.json)

最终居中画面显示亮度的第 10 百分位，v3 为 36.24，v4 为 22.39。灯罩核心同一区域均值从 131.31 到 166.95。检测 P05–P10 的 339 颗高饱和蓝点在两档对照中均降到 0；六处遮挡实际成立。固定镜头分离角色后，角色移动约 0.58 m 前后静态场景完全一致。

## 细分阶审查

原柔光曝光下，墙体、地面和门使用接近显示亮度 5、3.5、4 步长的细分阶，照度在表面 37 px/m 网格取样。近黑处平滑过渡。居中机位左墙同一区域，平均显示亮度柔光 66.13、细分阶 66.32、七阶 64.61，分别读出 86、11、6 种颜色。按 U 往返细分阶像素一致。三档对比和行走回放均源自 Godot 的 640×360 实拍；行走无损导出逐帧比对通过。

捕获场景加用户参数 --v4-fine-preview，运行 assemble.py --fine-preview 复现。 [三档实拍](evidence/grades/compare.png)
