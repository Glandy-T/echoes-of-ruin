# Room 1 调查与对话首版

依据 [12 月 1 日定稿](../../../ROOM1_SCRIPT.md)，在正式 F5 接入 32 条日语台词和对应页的表情、特写与放行规则。[审图页](preview.html)

- 审图原生头像为 72×72，游戏显示 144×144。首版四张头像共用一张 PixelLab 底稿，现行版来源见下方。
- 五张特写为 320×210，游戏显示 640×420。屏面沿室内真实模型法线取景，玻璃从舱盖取近景。以源图的原生网格裁片交给 Pixen，再归位到全画布。状态文字、玻璃压暗与反射在同一表面局部整理。
- `input/`、`raw/` 和 `master/` 分别保留项目参照、服务原始输出和 Aseprite 母版。实际提示词、裁切坐标、原图哈希和额度记录见 [生成账本](generation_ledger.json)。
- F5 从标题页进入，第一次播放四页开场。未来开场演出可设置 `skip_if_opening_cutscene` 和 `room1_opening_cutscene_playing`，结束后调用 `play_opening_monologue()`。侧边玻璃只播放简短观察，三类正面调查才能凑齐放行。
- 回归脚本 `scripts/tests/room1_v4_smoke.gd` 逐页读取实机台词、表情和特写，通过实际移动从通道走进舱侧，并覆盖两条首次开门分支、拦停和 4F 往返。

## 对话头像定稿

2026-12-01 四张头像统一接入正式 Room 1。运行时从 `assets/art/protagonist/portraits/` 加载。

[定稿实机 144×144 并排](evidence/final_portraits_144.png)裁自正式流程回归。固定 60 fps 的 Godot 图形回归及从独立目录运行的 Windows PCK 均通过，覆盖对白翻页、调查和主门／4F 往返。PCK 内四张头像像素与正式 PNG 一致，资源包内无 `docs/`。

| 表情 | 定稿和制作记录 |
| --- | --- |
| 平静 `neutral` | 首版原平静头像，[Aseprite 母版](master/neutral.aseprite) |
| 困惑 `confused` | [低头沉吟 r2](confused_r2/README.md) |
| 不安 `uneasy` | [眉形、眼睑和嘴线微调 r4](uneasy_r4/README.md) |
| 冷淡 `deadpan` | [右眼按平静模板对齐 r4](deadpan_r4/README.md) |
