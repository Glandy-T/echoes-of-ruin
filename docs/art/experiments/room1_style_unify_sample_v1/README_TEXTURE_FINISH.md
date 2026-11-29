# 像素分层与导出

四张 PixelLab 原图在 `raw/`。P15 长侧与端面共用一次生成，分别取合版的上行和左下行。为了在现有 UV 上做到约 55 px/m，顶盖与端面的横向从生成时的 66 像素转换为 64 像素。原始下载保留了完整的上传尺寸。

后处理在原生格上完成。灯带沿用生成图灯罩中心的像素行，延续至整个双板宽度；灯槽和分节对准板缝。对所有表面按八邻域清理孤立颜色，调节已有色阶的明度。P15 两处编号恢复为项目所用的 3 × 5 数字，底座下沿稍微提亮。

`editable/` 各有一份 Aseprite 母版。底层是对齐当前 UV 的 PixelLab 原图，第二层保存调色与像素簇修整。墙的灯槽、顶盖和端面的编号分别独立成层。每份母版实际用 Aseprite 展平回读，逐像素核对 RGBA 与最终游戏贴图一致。

从实验目录复现：

```powershell
python prepare.py
python finish_pixel_lab.py
python build_editables.py --aseprite aseprite
```

前两步分别重取项目内的底图、用已下载的原件重新导出。第三步使用 Aseprite 命令行保存和验证母版。各图的颜色、亮度和单像素率见 [texture_metrics.csv](texture_metrics.csv)。
