# Room 1 v4 转正与清理记录

2026-11-30。PixelLab 消耗 0。

## 正式入口

- 从标题页「はじめる」进入 `scenes/areas/military_facility/cryo_room_4f_01_3d.tscn`。默认 640×360 渲染、2× 最近邻、MSAA 关闭，UI 在外层。
- `assets/art/room1_v4/` 有 83 张运行贴图和 25 张定稿 EXR。墙、地和门使用细分阶，舱体沿用 v4 的柔光。墙地、门、编号牌、P12 内衬和前排舱贴图取自已验收素材。
- `assets/art/protagonist/` 有 45° 呼吸 B、随机眨眼、环顾／抚臂、五向静帧和 90° 走 12 帧／跑 8 帧。走 1.1 m/s，Shift 小跑 2.5 m/s，停步回到 45° 待机。动态身体投影与建筑烘焙光独立。
- Godot 4.6.2 Compatibility 实机测了标题页、开场、待机、走跑、P12、暂停和主门进出 4F，清理前后均通过。PCK 实测使用同一条路线。递归扫描的 F5 路径中有 0 条 `res://docs/` 引用。

[正式实机画面](experiments/room1_direction_d_whole_v4/evidence/formal/room.png) · [P12 互动](experiments/room1_direction_d_whole_v4/evidence/formal/p12.png) · [4F 走廊](experiments/room1_direction_d_whole_v4/evidence/formal/corridor.png)

## 清理范围

以下体积取自本地，按 MiB 计，清理前在正式资源归位之后测量。Git 对象和 Godot 导入缓存未计入。

| 目录 | 清理前 | 清理后 |
| --- | ---: | ---: |
| `docs/art/experiments/` | 1,828.97 | 113.22 |
| `assets/` | 1,092.71 | 1,010.51 |
| `scenes/dev/` | 0.20 | 0.02 |
| `scripts/dev/` | 1.02 | 0.35 |
| `.delivery_uploads/` | 1,143.51 | 0 |

保留了三个建筑审查场景与递归依赖。旧 `scenes/dev`／`scripts/dev` 中仍被正式入口或建筑审查调用的部分，包括 4F 通行、P12、主门和原装配逻辑，继续由现有路径提供。保留了 CAD、设计文档、v4 的最终 Blender 文件和关键审图、45° 待机母版、走跑与五向定稿母版。走、跑和 0° 正面缺少对应最终工程，已从定稿 PNG 无损补建 Aseprite 母版并逐帧核对像素。

清除了已替代的 Room 1、3D 主角和待机阶段试验，移除了 v4 的重复 EXR 和中间帧，并清空忽略的上传缓存。清理前校验了将移除的已跟踪本地文件与 Git 版本一致。仅存在本机的 707 个旧文件经逐文件校验后归入 `build/room1-history-local-only-20261130.zip`。

历史 F6 审查、完整重烘链和中间文件见 [转正前 Git 快照](https://github.com/Glandy-T/echoes-of-ruin/tree/f6e6f27bc9fb18a735168127563532a6c222c98b)。复核工具为 `scripts/qa/scan_cleanup_dependencies.py`。正式入口回归脚本为 `scripts/tests/room1_v4_smoke.gd`。
