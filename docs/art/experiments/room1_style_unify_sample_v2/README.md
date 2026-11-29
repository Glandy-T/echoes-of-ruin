# Room 1 统一画风收口对比 v2

本目录是独立 F6 小样。墙、地各一张 PixelLab 原图与对应 Aseprite 母版放在 `input/`、`raw/` 与 `editable/`；P15、主角融光、双脚接触影、普通步速与走廊深黑背景沿用 v1。

运行 `scenes/dev/room1_style_unify_sample_v2.tscn` 后，V 循环三个小样档位，U 往返冻结原版。档 1 只有连续静态烘焙光与接触影，档 2 对静态烘焙光作锁定纹素七阶处理，档 3 在同一静态格上只在分界加入稳定 Bayer 4×4 图样。三档都不把角色遮挡写进分阶或建筑受光。

`capture_room1_style_unify_sample_v2.tscn` 输出 1280 × 720 原图和三条完全同步的 2 秒行走序列。它还会暂时隐藏角色精灵、Bloom 精灵和双脚接触影，在两个人物位置各截一次建筑画面，逐字节相等才允许生成交付图。这项检查只证明角色没有进入建筑接收面的动态受光，不能替代用户对视觉观感的审查。

PixelLab 请求、实扣额度、原始下载与局部 Aseprite 更改写入 `pixellab.json`。正式 F5、冻结贴图和 EXR 光图均不写入。
## 材质与审图

[三档审图页](preview.html) · [整室原尺寸](evidence/room_123.png) · [最近邻 2× 局部](evidence/detail_123_2x.png) · [行走 GIF](evidence/walk_123.gif)

PixelLab 网页版 Edit Image Pro 各生成一次，页面标价各 10 generations，实际订阅用量从 440/2000 到 460/2000。输入是 v1 游戏贴图的原尺寸副本。墙为 176 × 187，地为 176 × 176。两张都用五个主表面色阶；墙的灯罩、板缝和踢脚带另保留独立色。精修只做色板归并、按冻结原稿对齐平均亮度，以及加深灯罩原有的三处分节。生成的像素边缘保留在原位。母版包含原始 PixelLab 图层与可关闭的修色图层，逐张展平与游戏用 PNG 像素相同。[明度实测](texture_metrics.json) · [实际提示词与额度](pixellab.json)

| 平均显示亮度 Y′（0～255） | 原冻结材质 | v2 |
| --- | ---: | ---: |
| 门旁双板 | 190.10 | 190.05 |
| 中通道地面 | 97.35 | 97.61 |

在 1280 × 720 原图的柔光档，地坪横向维护槽在 x=535、580、610 三处均落在 y=522–523 两行；第一行是深槽，下一行是略浅的内缘。门旁墙的检修缝横穿两块面板。看三种光时，可先看检修缝上方的整块陶瓷，再看远离脚底的小暗面：柔光已经能靠贴图自身读出块面；七阶将墙灯的照明范围画得更明确；Bayer 在七阶交界出现一小段点阵。三种光的作用范围都是门旁双板、中通道局部与 P15 外壳。

档 2、3 用图集的整数纹素索引反查 55 px/m 原图单元，再将其中心映射到 UV2。P15 直接从原贴图的 UV0 求中心。Bayer 周期为 4 × 4 个原生纹素；其阈值偏移最多约 0.084 档。试验只使用原有双脚接触影。隔离检查逐档固定镜头并隐藏人物和接触影，让人物真实走过两处取样位置。[实机记录](evidence/capture_record.json) · [运动与同机位测量](measurements.json)

在工程根目录复现截图与动图：

```powershell
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --fixed-fps 60 res://scenes/dev/capture_room1_style_unify_sample_v2.tscn
python docs/art/experiments/room1_style_unify_sample_v2/assemble.py .delivery_uploads/room1_style_unify_v2_frames --fps 12
```
