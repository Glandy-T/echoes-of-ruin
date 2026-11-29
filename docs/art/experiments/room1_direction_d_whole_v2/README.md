# Room 1 · 方向 D 整室定向精修

[四机位审图与步行动图](preview.html) · [P12 开盖内面近照](evidence/qa/p12_inner.png) · [门前头部细节](evidence/head_compare.png)

在 Godot 打开 `scenes/dev/room1_direction_d_whole_v2.tscn`，按 F6 进入七阶版。U 键切换冻结版与 v2，V 键在 v2 七阶与同曝光柔光间切换。审图三联画由左到右为冻结版、提交 `65348f1` 的 v1、v2。游戏机位每格 1280 × 720。

## 灯与材质

整圈灯带沿墙长 59.36 m。Blender 使用四条带状出光面，在相邻顶点之间插值，四角的剩余功率连续。门和 P12 上方分别有较宽的亮区。角色按同一条曲线的小段积分估算入射光。灯罩、出光面和人物共用这套坐标。墙地和主门仍用 v1 的七阶静态着色。人物与双脚接触影单独计算，走路 1.1 m/s，小跑 2.5 m/s。

墙缝、踢脚、门底和通道的磨痕绘制在 55 px/m 原生网格上。修改 P12 的活动内衬、背板、窗框和密封条；其余舱沿用 v1 的编号及外装甲。人物暗部通过环境光下限与暗色层次调整，源精灵像素保持原稿。

[可编辑材质源](art/editable/) · [物理曲线](bake/build_lamp_profile.py) · [烘焙读回](bake/bake_check.json) · [额度账本](art/ledger.json)

## 复核

从独立拍摄场景 `scenes/dev/capture_room1_direction_d_whole_v2.tscn` 使用 Godot OpenGL Compatibility、1280×720、`--fixed-fps 60` 出图。运行 `assemble.py` 与 `verify_delivery.py` 核对三联画原帧、两态舱盖、发光图方向与连续性、静态接收面的逐像素一致性及动画时长。[审图实测](evidence/readback.json) · [四个机位整帧亮度](evidence/frame_luma.json)

## 实拍结果

持续出光后，用固定的 0.54 静态接收增益校准七阶与柔光。居中机位全帧平均亮度从 v1 的 37.49 到 v2 的 39.67／255；同机位头部轮廓内的亮度从 30.76 到 42.71／255。前者采用 RGB 的 Rec.709 权重，后者采用 Pillow 灰度和角色遮罩。门前分阶较宽缓，侧墙与墙角的光弧更明显。

墙面灯罩核心四面逐纹素读回 97–219／255，与物理曲线四舍五入到 8 位的逐点结果一致。四组冻结画面与 v1 留档逐像素相同；24 帧 2.4 秒行走中，人物受光由 0.431 降至 0.404。隐藏人物及双脚接触影后，行走机位和可见全部二十舱的俯视机位静态像素均一致。

[可编辑 Blender 工程](bake/room1_direction_d_whole_v2.blend) 与 [烘焙清单](bake/bake_manifest.json) 对应最终材质的文件哈希。1024 样本全量烘焙，无复用旧结果，含 25 组 raw／降噪 EXR。重新烘焙前请把现有 lighting 目录移至暂存处；脚本会拒绝在残留 EXR 上继续，以确保全量出图。
