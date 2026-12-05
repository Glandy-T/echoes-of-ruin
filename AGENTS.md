# 项目交付偏好

## 默认上传 GitHub

用户于2026-10-07明确要求：**每次完成工作后顺便上传GitHub**。

- 本项目工作完成后默认提交并推送本次成果到 `Glandy-T/echoes-of-ruin`，无需再次询问是否上传；用户当前任务的最新明确要求优先。
- 上传前读取最新远端状态，保留其他已有工作；本地落后或存在其他未提交素材时，在独立上传副本中提交本次相关文件。
- 保留可编辑源文件、必要导出、生成脚本、来源与验证说明。排除缓存、临时日志、个人应用配置与旧备份。
- 推送成功后核对远端提交，在最终回复中给出提交链接和结果。受阻时明确报告未上传成功。

## 协作分工（用户于2026-12-05确认）

- 桌面三方（Claude、Codex、Antigravity）与远端聊天窗口（GPT 经 GitHub 更新设定文字和场景参考图；Gemini 只读，只提意见）的分工、复核和交接规则见 [docs/三方协作.md](docs/三方协作.md)。
- 要点：制作者只交"候选"，至少一名未参与本轮制作、也没写本轮简报的人复核通过，再由用户确认才算定稿；同一办法连续两轮无明显改善就停下来比较路线；桌面端开工先拉取、做完尽快推送；GPT 聊天窗口只改 `docs/` 下的设定和设计文字以及 `docs/art/scene_concepts/`。

## 本地文档审阅与视觉快照

- 默认通过 Antigravity 直接读取当前项目的本地文档，供 Gemini 审阅。仅在用户明确需要共享文档镜像时运行 `scripts/sync_docs.py`。
- 角色、动画、场景和 CAD 定稿图保存在项目内。仅在用户明确要求上传 Drive 时，将指定的定稿图放入 [03_Visual_Snapshots](https://drive.google.com/drive/folders/1aebnFeoCSsIh-vp48djVtblei45TVZMP)。按主题用固定文件名更新原文件，并保留 Drive 文件 ID，例如 `protagonist_turnaround_latest.png`、`protagonist_walk_latest.gif`、`room1_view_latest.png`、`cryo_floor_cad_latest.png`。过程废稿与未确认候选留在项目内。
- Gemini 原为只读审阅方；2026-12-05 起 GPT 聊天窗口可经 GitHub 更新设定文字和场景参考图（Gemini 聊天窗口仍只读），范围见 [docs/三方协作.md](docs/三方协作.md) 第 3、4 节。用户转述的审阅意见仍由本地工具对照原稿核查，并按用户确认的范围修改。

## 待定事项逐项确认（用户于2026-11-17要求）

- 开工前先读 [docs/art/PENDING_DECISIONS.md](docs/art/PENDING_DECISIONS.md)。队列里有未确认项时，先提醒用户确认当前项，一次只拿一项；当前项没定，不开新的候选制作。
- 新候选交付时就登记进该清单。用户要求先做别的，就把被搁置的项记进「暂缓记录」，不能让它悄悄积压。

## 空间与美术资料

Room 1 当前以 `docs/cad/cryo_room1/ROOM1_ENGINEERING_BRIEF.md` 和 `docs/CRYO_FACILITY_LAYOUT.md` 为主要空间依据；美术方向参阅 `docs/ART_DIRECTION.md`。版本化交付记录在 `docs/cad/cryo_room1/README.md`。

## 光照与UV交付补充（用户于2026-10-27要求全场景检查）

- 后续Room 1烘焙、UV和材料修改须执行 [docs/art/ROOM1_LIGHTMAP_QA.md](docs/art/ROOM1_LIGHTMAP_QA.md)。不能只修报错点，或仅凭UV／哈希检查通过就宣告画面完成。
- 交付前同时检查图集重叠／退化／越界、连续面共享边、扩边与留白、GLB／光照／映射版本匹配，以及raw和denoised实际效果。采样数不是跨场景通用的质量保证。
- 实际游戏镜头覆盖全室，并补查四角、墙脚、门洞、灯槽、地面和全部舱体。技术巡检需真正显示被剖切隐藏／仅投影的墙，画框外或被挡住的对象不算覆盖；技术相机不得保存进游戏镜头。
- 出现新增同类伪影需继续修复，保留修前／后同机位证据与版本化源工程。分开报告光照专题通过、其他已知美术缺陷和用户最终审查，不以局部变好替代整体验证。

## 像素贴图工作流硬约束（用户于2026-11-02更新）

- Pixel Canals 是低模 3D＋像素贴图的整体风格与精细度硬参考；借鉴技术表现，不复制其具体建筑或色彩。其页面有 NoAI 标记，不得把作品截图、模型或贴图提交给生成服务。
- 以Pixel Canals的实际像素颗粒、块面与完成度为准。PixelLab负责主体材质、做旧与差分；用户现已允许Aseprite局部美术精修（像素簇、突兀色块、局部痕迹、UV边界和编号），须保留独立图层与修改说明。不能无限抽卡，也不能用程序化污斑或粗多边形替代主体绘画。
- 当前执行基准见 [像素美术制作基准](docs/art/PIXEL_ART_PRODUCTION_STANDARD.md)：审图1280×720，建筑与物件主要表面以80原生创作像素／米为起点，Room 1沿用现有受控镜头（墙r24／地r26／舱r28／门r32／门灯B／小窗暗玻璃已于11/17冻结）；这些不是参考作者的公开参数。默认代表小样＋针对性收敛，认可后冻结，避免无目标返修。主角已于2026-11-24转轨为**游戏内2D像素精灵（Sprite3D）**，采用「3D R5定形／摆姿 → PixelLab重画／骨架动画 → Aseprite精修」，详见 [PROTAGONIST_REDESIGN_BRIEF.md](docs/art/PROTAGONIST_REDESIGN_BRIEF.md)。
- 保存 PixelLab 实际请求方式、提示词、原创输入、原始输出、额度记录、可编辑母版及 Godot 同镜头审图。工具不可用或结果不合格时保留旧版并说明，不得自行改换制作流程。
- 具体步骤见 [docs/art/PIXEL_TEXTURE_WORKFLOW.md](docs/art/PIXEL_TEXTURE_WORKFLOW.md)。
