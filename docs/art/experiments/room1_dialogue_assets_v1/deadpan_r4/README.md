# 格兰 · 冷淡头像右眼对齐

以项目里平静头像的画面右眼为模板，直接取上眼睑和眼珠的 20 格像素。冷淡的上眼睑原位比平静高一格，因此模板整体上移 1 px。另用邻近肤色补平原本多出的一格内眼角。

- 对照 r3，21 格 RGB 变化都在画面右眼，透明度差异 0 格。独立 Aseprite 图层保存眼型。PixelLab 消耗 0。
- [144×144 实机并排](evidence/portraits_game_size.png)从左到右是平静模板、冷淡 r3、对齐后的冷淡 r4。三张使用同一句门前对白。
- [r3 完整画面](evidence/game_previous.png) · [r4 完整画面](evidence/game_r4.png)。
- [审图脚本](../deadpan_r2/capture.gd)可用 `-- --aligned-eye-review` 复拍。r4 待审，四张确认后统一导入。
