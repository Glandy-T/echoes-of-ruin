# 45° PixelLab 待机试验

四个动作使用同一张 128×128 原稿。文字动画在 PixelLab 创作台生成，骨架动画在 PixelLab Pixelorama 的 Animate with Skeleton v3 中用自定义骨架生成。[Room 1 同机位审图](preview.html)。

## 生成账本

| 文件 | 工具 | 新生成帧 | 页面报价（generations） |
|---|---|---:|---:|
| raw/A1.png | Animate with text v3 | 4 | 1 |
| raw/look1.png | Animate with text v3 | 16 | 4 |
| raw/touch1.png | Animate with text v3 | 16 | 4 |
| raw/A2.png | Animate with text v3 | 4 | 1，切换帧数时曾显示 4 |
| raw/A3.png | Animate with text v3 | 4 | 1 |
| raw/B1.pxo | Animate with Skeleton v3 | 4 | 3 |

共完成六次任务。按帧数报价合计 14 generations，将 A2 按较高显示值计为 17；预算 40。收工时账户显示本周期已用 474 / 2,000。开工前计数缺失，实际扣额无法用余额差独立核对。PNG 长图首格为输入参照。B 的完整原始工程含骨架和生成图层，种子为 3731464161，方向 South-west，Sidescroller (eye level)，From my skeletons，目标为第 2–5 帧。

## 实际英文指令

- A1 — Calm quiet barefoot woman standing still, gentle natural breathing idle, relaxed arms hanging straight down, subtle soft cloth movement, fixed feet, stable face and hair, no chest inflation, no arm flaring. Return to the starting pose.
- A2 — Motionless resting posture. Barely perceptible slow breathing in the ivory gown folds. Keep both elbows and wrists against her sides in the original silhouette, shoulders level, head still, feet anchored. Same character and lighting throughout.
- A3 — Four-frame quiet breathing loop. Only the fabric under the neckline gently settles and releases. Keep the same head, sleeves, wrists and feet in every drawing. Arms resting against her sides. Still camera.
- Look — Feet planted, body still. Slowly turn the head to one side to look around the room, hold briefly, then slowly turn back to the starting pose. Arms hang relaxed.
- Touch — Feet planted. Feeling cold, slowly lift one hand across the body to gently rub the opposite upper arm, pause, then lower it back to the exact starting pose.
- B 描述 — barefoot woman in an ivory gown
- B 动作 — quiet breathing, arms relaxed, feet fixed

## 复查

打开独立 F6 场景 `scenes/dev/protagonist_idle_45_pixellab_v1.tscn`。按 1 / 2 切换呼吸，Q 环顾，E 抚臂。关卡使用 Room 1 v3 的 640×360 视口，最近邻放大到 1280×720。两组呼吸的眨眼来自已确认原图与闭眼图的九个差异像素。

`input/` 保存自定义骨架与逐关节坐标。生成的目标骨架横向位移全为 0，双肩与垂臂在中间两帧下沉 1 px，头与脚固定。`unpack.py` 切出原生整帧，`extract_b.py` 读取实际工程中的颜色层，排除骨架。`select_b.py` 原位保留 B 的衣身、肩袖和手臂动画，用原稿锁住脸和双脚。四帧循环相邻两帧各有 204、50、177、48 个像素变化。原始生成、选帧与最后的实机捕获分别留存。选帧时使用同位置遮罩，动画中的姿势与衣褶直接来自生成帧。

运行 `verify_selection.py` 核对帧尺寸、眨眼差分、偶发动作起止。Godot 运行该场景时传入用户参数 `--capture-pixellab-idle` 可重新捕获。随后运行 `assemble.py` 和 `verify_gifs.py` 合成并检查 GIF。

## 实机读回

9 秒呼吸对照及 15 秒完整演示来自同一 Godot 相机，原生视口为 640×360。A 一次呼吸 2.04 秒，B 为 2.24 秒。两次单独拍摄的眨眼时刻一致。在实际视口中，单独闭眼可读出 9 个变色像素。靠近门的固定机位可以看到环顾时鼻尖与侧脸方向改变，抚臂时手横过白袍、停在对侧上臂。四组的脚部均与定稿逐像素一致。更多数据见 [源图测量](selection_qa.json) 与 [实机读回](render_qa.json)。

GIF 解码后再与 Godot 原帧核对：呼吸 1× 并排中，所有发生运动的像素 RGB 误差均为 0；15 秒演示中的运动像素最大单通道误差为 4/255，所有运动像素仍可区分。[编码读回数据](gif_motion_qa.json)
