# 骨架呼吸输入与复现

`breath_input.pxo` 内第 1 帧是外观参照，目标帧 2–5 是 rest → settle → settle_hold → recover。中间两帧将双肩和两侧垂臂下沉 1 px，头、颈、髋、膝和脚踝固定，18 个关节全部保持原横坐标。可运行本目录的 `prepare_breath_skeleton.py` 从游戏项目源图和骨架重建输入并逐关节读回检查；坐标见 `poses.json`。

在 Pixelorama 的 Animate with Skeleton v3 使用 From my skeletons，勾选 2–5 帧。镜头 Sidescroller (eye level)，South-west，去背景，复制头部参照。实际提示词及额度见[本轮记录](../README.md)。生成工程为 [B1.pxo](../raw/B1.pxo)。
