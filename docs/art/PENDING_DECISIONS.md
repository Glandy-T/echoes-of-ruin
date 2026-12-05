# 待定事项清单｜2026-11-17

> 目的：把积压的审图集中到一处，**一次只确认一项**，确认完再开下一项。
> 「建议」是整理时给的默认选项，**不是已批准**；以「决定」栏记录为准。定下的项冻结，不再出新候选。

## 工作规则（2026-11-17 用户确认）

- **一项一项来**：按下面「确认队列」的顺序，每次只拿出一项给用户确认。当前项没定，不开新的候选制作。
- **新候选交付后先登记**：任何新出的待审候选，交付时就加进本清单，避免做完下一项后把上一项忘掉。
- 用户临时要求先做别的也可以，但要在这里把被搁置的项标成「暂缓」，不让它悄悄消失。

## 已定的方向

| 项目 | 决定 | 日期 |
|---|---|---|
| Demo 范围 | **至少做到主角走到休眠区的管理设施，并能把管理设施探索完。** 路线：Room 1 → 4F 走廊 → 楼梯下到 1F → 首层出口 → 园区室外 → 管理设施（单层，FreeCAD `docs/cad/admin_facility_v2/` 已通过技术校验并有 3D 体块，但按 [HANDOFF_20261007.md](../cad/admin_facility_v2/HANDOFF_20261007.md) 因条件 3 导视板视角尚未正式封盘 `NOT FROZEN`，需先裁决）。 | 11/17（11/29 校对 CAD 状态） |
| 主角路线 | **游戏内 2D 像素精灵（Sprite3D）**。R5 低模仅作离线定形与姿势参考；Room 1 F5 已启用定稿角色。 | 11/30 |
| 主角动画方向 | **走路和跑步分开**（按键跑步）。PixelLab 额度优先给主角，后面的游戏动画、开场动画和 PV 都靠同一条生产线；**不求保守，优先选更有机会出好效果的方案**。目标：走约 1.1 m/s、12 帧；跑约 2.5 m/s、8 帧（11/25 由 3.5 改）。90° 走、跑均已定档。生产线主试 Animate with skeleton，见简报附录 8。 | 11/25 |
| 主角简化档位 | **L2**：约 6 头身，躯干四肢为简单体块，手为连指手套＋拇指，脚为整块，每种材质亮暗两色。L1（分指／解剖起伏在游戏尺寸成噪点）与 L3（头大、发型像头盔、偏童话）未采用。 | 11/17 |
| 主角当前制作依据 | [重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)；五向静帧、90° 走 12 帧／跑 8 帧、45° 慢速呼吸 B、修眼无嘴的环顾／抚臂和连贯地面投影已转正。其余四向走跑与阶段二换装仍未定。 | 11/30 |
| **Room 1 正式画面** | **方向 D v4，细分阶，640×360 最近邻整数放大**。门灯 B、小窗暗玻璃与 4F 往返逻辑延续使用。[定稿审图](experiments/room1_direction_d_whole_v4/preview.html)。 | 11/30 |
| Room 1 门小窗 | **暗玻璃透光**：对准凹口 11×6 px，三级色阶 100/74/50%。 | 11/17 |
| Room 1 门灯 | **方案 B**：灯芯 0.45、泛光 0.50、弱光晕 1.1。 | 11/17 |
| Room 1 主门门面 | **r32**：M05-L 原生底材＋r30 痕迹，细颗粒 1.25 倍、痕迹 1.5 倍（中间值）。 | 11/17 |
| Room 1 主门材质 | **M05-L 粉末涂层钢板**，与楼内 FD/EN 门同一家族。r29 时的"矿物／陶瓷复合涂层"只是当时制作者的解读，不再沿用。 | 11/17 |
| 海报 | 黑白剪影＋光回声路线，[概念草案](GRADUATION_POSTER_CONCEPT.md)；不依赖游戏美术，不在本队列里。 | 11/17 |

## 确认队列（按顺序，一次一项）

- **当前 · 城市与序章工业区后续设计讨论（2026-12-05）**。阶段一文字审查已完成一轮，[审图结论及待议队列](CITY_INDUSTRIAL_REVIEW_20261205.md)。宏观布局与站序基本认可，陡峭边界/高差/真实剖面、休眠园区站前、PV 具体机位待核查；原 [离线沙盘](experiments/city_industrial_sandbox_v1/preview.html) 仍为 v1，原 [实算与三个布局取舍](experiments/city_industrial_sandbox_v1/README.md) 留存。作者目前在学校，先逐项讨论设计（建议应急巡检装置、职员线车辆/车站、能源区和家属院），不提前启动模型或 PixelLab 候选制作。原 Demo 范围不变。 同日后续作者认可方向及尚未锁定细节见 [休眠设施与序章设计补充记录](CRYO_AND_PROLOGUE_DESIGN_20261205.md)；两张门系概念的认可不等于正式资产验收。 PV 门外地形：Claude 审查和 Codex 简报已出（[PV_GATE_TERRAIN_PLAN](PV_GATE_TERRAIN_PLAN_20261205.md)），[地形候选与量测](experiments/city_industrial_sandbox_v1/README.md#pv-03-地形候选--2026-12-05)已交付自查，待 Antigravity 独立复核。当前只看 [R0′ 直线 / R1 宽湾 / R2 凹口](experiments/city_industrial_sandbox_v1/evidence/terrain_plan.png) 和 [35° 两翼](experiments/city_industrial_sandbox_v1/evidence/terrain_wings.png)，R0 仅作现状参照。作者选定平面后再比较高度。PV 第 3 段远望的镜头构成已获作者认可，见 [PV 构想第 3 段](../PV_CONCEPT.md#3-工厂区内缘大门第一次主要视觉高潮)；[PV 取景模式](experiments/city_industrial_sandbox_v1/README.md#取景模式--pv-第-3-段)已交付自查，待 Antigravity 主审。平台、镜头与分层背景仍未定稿，示范书签不代表作者选定。 最新地形与关口设计方向见 [PV 内缘关口、下行交通与盆地地形补充讨论](PV_GATE_TERRAIN_REVIEW_20261205.md)：先 Claude 审查并出简报，再 Codex 修订沙盘候选、Antigravity 独立复核；具体高差和机位尚未定稿。
- **下一项 · PV 与网页排期（2026-12-05 草案）**。[倒排计划](../PV与网页排期.md)：PV v1 赶 1 月初答辩，毕业展 2 月中旬。最急的是网页固定网址（海报二维码）；之后是 PV 镜头表 v0 和大门远望技术试验。网页已定稿。**大门远望：** 12/05 已交给 Codex 做灰模取景模式（[简报](GATE_VISTA_BLOCKOUT_BRIEF.md)），交付后由 Antigravity 主审，再请作者自己摆机位；不是候选构图。
- **暂缓 · Room 1 五张调查特写首版**。回来后从 P12 开始逐项修改。[特写与首版实机](experiments/room1_dialogue_assets_v1/preview.html)。
  - **P12 舱头构图小样待审**。r2 的厚屏框和放大文字已退回。r3 依照原舱头还原屏幕与装甲的关系，日文用同一字号分两排。[原尺寸和实机对照](experiments/room1_dialogue_assets_v1/p12_panel_r3/preview.html)。
  - **对话头像已通过并统一导入 F5**。平静沿用原版，困惑采用低头沉吟 r2，不安采用眉眼和嘴线微调 r4，冷淡采用右眼与平静对齐的 r4。[定稿及母版来源](experiments/room1_dialogue_assets_v1/README.md#对话头像定稿)。


容易定的放前面，先把积压清掉；镜头最难，放后面单独慢慢看。


**当前角色进展（2026-11-30）：** [45° 待机精修](experiments/protagonist_idle_45_refine_v1/preview.html) 和 90° 走跑已接入正式 F5，连贯的身体投影独立于静态房间光照。

**历史侧面第二意见（11/17）：**[旧侧面诊断](PROTAGONIST_SIDE_VIEW_REVIEW.md)仅留失败分析。S1～S3已被新版Brief覆盖；第3节L1／L2／L3比较已完成并选L2，当前不继续旧侧面方案。


| 顺序 | 项目 | 现状 | 建议 | 决定 |
|---|---|---|---|---|
| 角色已定档 | **阶段一简化档位 L1／L2／L3** | 同一短发、短袖及膝、赤脚造型，各交正侧面黑剪影、两色体块、厚宽实测及冻结Room1实际大小预览。[审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_simplification_l123/preview.html)／[测量](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_simplification_l123/README.md)。无PixelLab或Tripo调用。 | 用户选档或指出需组合调整的位置；不提前上成品色、做背面或3D。 | ✅ 11/17 用户确认：**L2**（约 6 头身、简单体块、连指手、整块脚）。下一步按简报第 4 节画阶段一正面定稿，并带上两处改进：衣身略呈 A 字、侧面后背有起伏；正面发顶加弧度和略乱发梢。 |
| 角色已定剪影 | **L2阶段一正面黑剪影** | 在已选L2基础上，衣身下摆27→31px（每侧+2px），发顶弧形与少量乱发梢；头身、手脚和站姿不变。[并排审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_l2_front_silhouette_v1/preview.html)／[可编辑源文件与实测](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_l2_front_silhouette_v1/README.md)。 | 先只确认黑剪影；认可后再做两色／上色。不做侧背面、3D；脸部阴影、身份标记和阶段二服装未加入。 | ✅ 11/17 用户认可本轮正面剪影，按此外形做两色体块；外轮廓锁定 |
| 角色已定两色 | **L2正面两色体块** | 沿用已认可剪影，只填亮暗两个中性研究色；轮廓变化0px，面部开口保持单色。[并排审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_l2_front_twotone_v1/preview.html)／[说明与可编辑源文件](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_l2_front_twotone_v1/README.md)。 | 先审体块，尚非成品配色；脸部阴影、标记、侧背面和3D不加入。 | ✅ 11/24 用户确认：形状简洁、体块清楚，可以往下走 |
| 角色已定概念 | **正面成品感觉：C（白稍暖）** | Codex 生图四个方向（[对比](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_front_concepts_1124/README.md)）：A 冷白＋眼部阴影（偏阴森）、B 洗旧米白（最好找）、C 中性白＋胸前小 P12、D 灰绿。用户选 C，衣服的白往暖调一点（很淡的暖白，不到 B 的米色），避免在冷色房间里融进去。 | — | ✅ 11/24 用户确认 |
| 角色已定档 | **原图站姿的正面暖白 A／B** | 用户已退回配准版，确认采用 PixelLab 原图。L2 只管比例与简化程度。年轻成年人脸部小样与原脸在同机位并排，默认原脸。[审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_front_c_raw_v2/README.md) | 看前两格挑衣色；后两格对照脸。 | ✅ 11/24 脸：用户确认保留原脸（稍成熟版放大后不如原版顺眼）。✅ 11/24 衣色：用户定 **B 再暖一点**。正面定稿＝[B_original.png](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_front_c_raw_v2/B_original.png)（B.aseprite 默认原脸图层），之后侧面、背面和 3D 贴图以它为准。 |
| 角色已定档 | **侧面（PixelLab）** | 以正面定稿 B 为准画侧面，侧厚约为正面宽的 0.55～0.65，衣服挂在身上。指令见[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)文末附录 3。 | 用户看侧面成品。 | ✅ 11/24 用户确认：[side.png](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_c_v1/side.png) 定稿。Codex 报的侧厚／正宽 0.94 是拿腋下躯干（17 px）比，口径不对；按 0.55～0.65 原本的口径（正面含袖的肩宽约 27 px）约 0.6，下摆 20／32≈0.63，衣长与正面相差 1 px 以内。⚠ 11/24 用户又指出侧面手腿比正面粗，实测属实：手臂正面 4～5 px、侧面 6～7 px；腿正面单腿 5～7 px、侧面 8～11 px（真人手臂、腿的前后厚度和左右宽度差不多）。需在 Aseprite 收窄后再定稿，见简报附录 3 修正。 |
| 角色已定档 | **侧面手腿收窄与眼睛（Aseprite）** | 只把侧面的手臂、腿收到和正面差不多粗。见[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)附录 3 修正。 | 用户看收窄前后对比。 | ❌ 11/24 [收窄版](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_limb_v2/README.md)退回：用户评价"直接变骷髅了"。原因在顾问给的数字：把侧面腿收到和正面单腿一样宽，忽略了侧面小腿肚、大腿后侧本来就比正面厚，而且两条腿有一点错开。⏳ [原侧面｜收窄版｜轻收版](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_limb_v3/README.md)已交。11/24 用户又指出侧面的脸、特别是眼睛和正面对不上：正面是暗色、半垂的平静眼，侧面是带青绿虹膜和高光的睁大眼。轻收版手腿已认可。⏳ [侧眼修正版与 Room 1 对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_eye_v4/README.md)已交。11/24 用户：颜色对上了，但正面读作"没睡醒"，侧面读作"有点无语"。⏳ [两种侧眼神情：头部与 Room 1 对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_eye_v5/README.md)待用户选择。 ✅ 11/24 用户决定：侧眼两个变体都成了眯眯眼，停止在 2D 上调。侧面定稿＝[eye_v4/side.png](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_side_eye_v4/side.png)（轻收手腿、深色眼）。表情"没睡醒的松弛感"留到 3D 脸部贴图阶段，以正面的眼睛为准再定。 |
| 角色已定档 | **背面（PixelLab）** | 以正面 B、侧面定稿为准画背面。指令见[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)附录 4。 | 用户看背面成品。 | ✅ 11/24 用户确认定稿：[back.png](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_back_v1/back.png)。顾问核对：与水平翻转的正面剪影只差边缘 1 px，暗面方向与正面一致。附带一处小修：手腿肤色比正面亮、偏橙，由 Codex 在 Aseprite 换成正面 B 的两档暗肤色（不动外形，不另审，回报像素数和并排图）。三视图（正面 B、侧面 eye_v4、背面）至此齐了。 |
| 角色暂缓 | **主角 3D 第一轮：灰模外形（Tripo）** | 用三视图生成灰模，只看外形；正交渲染和三视图叠比，结构检查，放进 Room 1。不做减面、分件、UV、绑骨。指令见[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)附录 5。 | 用户看灰模三视图叠比和 Room 1 画面；分件与否等看完再定。 | 暂缓，先审平涂输入。 |
| 角色已定档 | **建模用平涂三视图** | 以正面 B、右侧 eye_v4、背面定稿制作三色平涂。 | 核对同角度的轮廓、比例和站姿。 | ✅ 已确认，已用于 R2。 |
| 角色暂缓 | **主角平涂输入灰模 R2** | 三视图、斜视、结构和 Room 1 实机。 | 确认外形和局部整理方向。 | ⏳ [灰模对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_gray_tripo_r2/README.md)暂缓 Blender 修整，转测 Tripo 行走。 |
| 角色暂缓 | **Tripo 分件与行走试验** | 检查衣摆与腿、低模和步态。 | 看结构与动作实测。 | ⏳ [交付记录](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_tripo_walk_r3/README.md)已实测两次，小腿拉伸，暂停。 |
| 角色暂缓 | **建模参考结构暗面** | 同比例三视图逐角度对照。 | 确认发层、头颈、袖口与下摆的体积可读性。 | ⏳ [三组对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_model_planes_v2/README.md)暂缓；衣身和人体仍读在一起。 |
| 角色暂缓 | **主角生图建模三视图** | 用三张像素定稿生成，审袖口、衣摆与人体间隙。 | 确认是否可作模型参考。 | ⏳ [生成三视图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_model_turnaround_v3/README.md)已用于 R4 试模。 |
| 角色暂缓 | **V3 三视图分件灰模 R4** | 检查 V3 输入的发束与休眠服。 | 确认灰模造型。 | ⏳ [灰模对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_turnaround_tripo_r4/README.md)保留作高模对照。 |
| 角色暂缓 | **P2.0 智能网格 R5** | V3 三视图直出低模。 | 检查发型、袖口与裙摆。 | ⏳ [三版对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_smart_mesh_r5/README.md)已进入走路测试。 |
| 角色暂缓 | **R5 走路测试** | 智能网格类人绑骨。 | 复查脚、腿和裙摆。 | ⏳ [步态实测](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_smart_mesh_walk_r5/README.md)下摆飞起，原版保留作对照。 |
| 角色暂缓 | **R5 裙摆权重修正** | 原走路动作对照。 | 复查下摆。 | ⏳ [步态实测](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_walk_r5_hem_fix/README.md)已认可，作为 UV 工作底模。 |
| 角色暂缓 | **R5 智能 UV 与像素尺度** | 新 UV 已转入裙摆修正版。 | 确认原生像素尺度。 | ⏳ [实机测试格](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_r5_uv_trial/README.md)128 档已认可。 |
| 角色暂缓 | **R5 主角像素贴图小样** | 第一轮 128 图集。 | 检查角色实机可读性。 | ⏳ [材质审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_r5_pixel_skin_v1/README.md)脸部错位，留作对照。 |
| 角色暂缓 | **R5 脸部 UV 对位** | 正面与斜侧已复查。 | 确认脸与受光。 | ⏳ [材质审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_r5_face_v2/README.md)留作修前对照。 |
| 角色暂缓 | **R5 头部神态小样** | B 原脸、当前与新小样等高对照。 | 确认眼神和发色。 | ⏳ [材质审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_r5_head_sample_v3/README.md)动作确认，旧材质留作对照。 |
| 角色已定档 | **R5 区域平涂** | Aseprite 手点 B 脸，三视角和原光实机。 | 确认区域平涂。 | ✅ 11/24 [材质审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_r5_flat_v4/README.md)：去掉了接缝和脏条纹，作为贴图底子保留；但用户指出"平涂就没有像素风了"。原因主要是引擎的平滑明暗，其次是缺少像素颗粒。 |
| 角色已定档 | **R5 分阶光照（A）** | 区域平涂版换三阶硬边着色器（#E7DFCF／#BEB6A7／#80908C）。 | 用户看平涂｜A 并排。 | ❌ 11/24 用户："还是跟像素风格差的比较远"，触发止损。主角改用 2D 精灵；B（手点像素细节）不做。 |
| 上轮结论 | **3D 渲染成像素精灵：静帧试验** | [原生静帧](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_sprite_r5_native_r1/README.md)与 B 的画法仍有距离。 | 用户决定比较两条 PixelLab 路线。 | 已转入下一项。 |
| 角色已定档 | **45° 站立精灵** | R5 搭配 B 重画、B 独立转向各生成一次。 | 比较两条路线。 | ✅ 11/24 用户："这次好像还行"。定下路线：**3D 渲染管形状和姿势 → PixelLab 以 B 为参照重画 → Aseprite 修**。[对照](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_45_route_compare_r2/README.md)：重画版朝向、姿势对，画法接近 B；B 直接转向朝向不对、肩仍朝正面。 |
| 角色已定档 | **五个方向站立静帧** | 0°、45°、90°、135°、180° 五个方向，按同一路线各重画一次（另外三个方向镜像）。重点看五张是不是同一个人。指令见[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)附录 6。 | 用户看五方向并排和 Room 1。 | ✅ 五向通过。135°、180° 用 [r1](experiments/protagonist_five_idle_r1/README.md)，45°、90° 用 [眼睑 r3](experiments/protagonist_five_idle_eyes_r3/README.md)，0° 用 [大小眼修正 eyes_r1](experiments/protagonist_front_eyes_r1/README.md)。 |
| 角色已定档 | **主角表情** | 原定留到 3D 脸部贴图；11/24 主角改用精灵后，并入"五个方向站立静帧"一起做，以 B 正面的眼睛为准（简报附录 6 的一致性清单）。 | — | ✅ 站立帧眼神随五向定稿 |
| 角色已定档 | **正面大小眼** | 11/24 晚用户看过 45°、90° 眼睑修正，觉得还行，但正面有点大小眼（B 原图本身左右眼就不完全对称，0° 重画沿用了）。实测：画面左眼 3+2 px，右眼 2+1 px；眉线与眼距对称。 | 只改像素，不重新生成。 | ✅ 11/25 用户选 **A**：把右眼补成和左眼一样大，共改 3 px。0° 现行帧＝[eyes_r1/final_0.png](experiments/protagonist_front_eyes_r1/README.md)。B 原图未改；r1 的 `final_0.aseprite` 待补修正图层（学校电脑没有 Aseprite）。 |
| **角色历史项（暂缓）** | **45° 主待机 D · 两帧呼吸** | [1×／3× 循环、Room 1 实拍及逐像素核对](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_idle_45_breath_r4/README.md) | 吸满为 D 原图，呼出删 y=38；重建误差 0 像素，手、下摆、腿、脚均与 D 一致。 | ⏳ 11/25 用户：r4"又是上半身上下动了"。头肩整块上下挪就是 bobbing。改成头不动、胸先鼓、肩随后抬的三态循环（静止 → 胸鼓 → 吸满 → 胸鼓），只改下巴以下、腋下以上这一段。见简报附录 9 的"呼吸 r4 的反馈"，顾问小样在 [advisor_head_still](https://github.com/Glandy-T/echoes-of-ruin/tree/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_idle_45_breath_r3/advisor_head_still)。用户又说"像浪一样涌上去"。改为待选三种方案：A 只眨眼、B 只抬肩头加眨眼、C 上一版，见[对照网页](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_idle_45_breath_r3/advisor_blink/idle_options.html)。顾问倾向 A，等用户选。用户随后给了方向：胸腔扩张缩小、肩微动、双臂轻摆，头用眨眼和头发。顾问按此做了[胸腔小样](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_idle_45_breath_r3/advisor_ribcage/ribcage.html)：胸两侧各宽 1 px、手臂被撑开 1 px、肩抬、发梢晚一拍，并随机眨眼。用户觉得"离人类很远"。顾问诊断出根本原因：只有整像素跳变、一大片像素同时跳、明暗衣褶冻住、节拍太规律。用户决定改用**差分**：先让 PixelLab 骨架动画（固定头部）一次生成 4 帧，挑 3 张来回播放，时长随机浮动，叠眨眼。见简报附录 9 的"改用差分做法"。 [r5 三种子原件、热图与 Room 1 审图](experiments/protagonist_idle_45_breath_r5/README.md)已完成。吸满帧头部相对呼完分别变化 4／6／1 px，均未通过零差异验收。用户反馈胸口扩张过强；已用第三组两张半吸原件做[轻幅实拍对照](experiments/protagonist_idle_45_breath_r5/seed_1031516476/room_original_quiet.gif)，完整三态仍待定。 |
| 角色已定档 | **90° 两步小跑八帧** | [最终循环](experiments/protagonist_run_side_r1/run8_skeleton_rotated/arm_visibility/depth_only/README.md)（be802df） | 2.5 m/s，每步 60 px，12.63 fps；绕髋前倾 9°、头回转 4°的骨架由 PixelLab 一次生成，远臂远腿按 run8 色阶压暗，头顶起伏与髋同步。 | ✅ 11/25 用户："跑步现在这样应该可以"。走跑累计 43/200 generations。经验：前倾要用骨架旋转后重新生成，不要在加工稿上手改，见简报附录 8。 |
| 角色已定档 | **90° 两步走路十二帧** | [最终循环](experiments/protagonist_walk_side_r3/cycle12/arm_fix/pass_fix/walk_3x.gif) | 46／44 px，1.080 s，11.11 fps。 | ✅ 03、04、07、10 帧手臂修正后通过。走路共 9 generations。 |
| 角色前轮 | **走路帧** | 五向站立通过后的下一步：按同一路线（3D 渲染→PixelLab 以 B 为参照重画→Aseprite），先做一个方向的几帧，看帧与帧之间会不会闪。 | 11/25 简报已写：[重设计简报](PROTAGONIST_REDESIGN_BRIEF.md)附录 7。建议先做 90° 侧面，8 帧，每秒 10～12 帧（按游戏 2 m/s 算），先验证不闪再铺开，额度上限 100。 | 11/25 已完成 [90° 接缝三帧双参照验证](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_walk_side_r1/README.md)。侧面参照能改善 08→01 的头部一致性，固定头部并统一色板后 01→02 衣褶仍闪，已停。消耗 60/100，完整循环与其他方向未制作。顾问复查：闪烁一部分来自输入（误用带旧贴图的 walk.glb，简报已更正）；更根本的是逐帧 Edit Image 不认识"动画"。11/25 用户同意改试 PixelLab 动画工具：先 Animate with text（New）以 90° 站立帧为参考、8 帧，约 2 generations；不行再试 Animate with skeleton。见简报附录 7 修正。**11/25 r2 已交审**：[8 帧侧面循环与实机](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/protagonist_walk_side_r2/README.md)。文字动画 8 帧起步段未用，16 帧截得完整两步；步长 0.383/0.488 m，18.37 fps。衣色较稳，接缝仍有发梢跳动与约 4 原生像素脚漂。含 r1 共 66/100，待用户审图。顾问复查：外观稳了，怪感来自步态——小碎步配 2 m/s 只能推到 18 fps，两步不对称，抽帧间隔不均。11/25 用户决定走跑分开、额度优先主角、取更有上限的方案 → ⏳ 改为骨架动画生产线，先做 90° 走路 12 帧，再做 90° 跑步，本轮上限 200 generations，见简报附录 8。 |
| **1a** | **Room 1 门面：r32 粉末涂层（颗粒强度）** | 材质已定为 M05-L。r32 用 M05-L 原生底材，叠 r30 的暗痕迹、密封边和小窗，去掉门边亮圈；亮度按墙面校准，0 次新生成。颗粒强度改过两次：第一版太花 → 第一次修订偏淡 → 现在取两者中间值（细颗粒 1.25 倍、痕迹 1.5 倍）。[r32 审图](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_powder_r32/preview.html)／[说明](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_powder_r32/README.md) | 确认中间值即可。 | ✅ 11/17 用户确认：采用 r32 中间值（提交 9599ce8） |
| **1b** | **Room 1 门灯：方案 B** | r18 太亮、灯条太明显 → 方案 B：灯芯压暗、降饱和藏进槽里（0.45），门洞内壁和门槛加淡泛光（0.50），保留约 r18 一半的弱光晕（1.1）。只在通行时亮。[方案 B](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_light_recess_b1/preview.html)／[说明](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_light_recess_b1/README.md) | — | ✅ 11/17 用户确认：采用 B（提交 8465a17） |
| **1c** | **小窗发光没填满凹口** | 黄、红灯时亮色只占凹口上部，下面留一条暗边。[门灯审图 v1](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_light_review_v1/preview.html) | 尺寸核对：发光块是 v3 时的 0.115×0.045 m，偏在左上；r30/r32 的暗色凹口内部约 0.135×0.075 m（11×6 原生像素），中心低 1.8 cm。是没对齐，不是设计。用户选择"暗玻璃透光"：发光块对准并填满凹口，整窗带状态色，按原生像素格分三级色阶，中心亮、边缘暗。[说明与对比](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_status_glass_v1/README.md) | ✅ 11/17 用户确认：暗玻璃三级色阶（提交 d7c59b7） |
| 1d | **门框竖灯两端轻微斜折** | 游戏镜头里左右竖灯靠近上下两端时向内斜一小段，r17/r18/B 都有。 | 已查明：不是建模问题。游戏镜头略微俯视，竖灯在画面里从上到下向内偏了 2 个像素；灯芯本身只有约 1 像素宽，跨过像素边界的那几行会平分到两个像素、各剩一半亮度，看起来就像一小段斜线。左右对称，r17/r18/B 都一样。[逐行放大](https://github.com/Glandy-T/echoes-of-ruin/blob/f6e6f27bc9fb18a735168127563532a6c222c98b/docs/art/experiments/room1_door_light_review_v1/evidence/jamb_step_zoom.png) | 建议保持现状：1:1 游戏画面里只是 1 像素的偏移；硬修要么把灯加宽（和 B 的克制相反），要么改成逐行对齐像素（工作量大、收益小）。 | ✅ 11/17 用户确认：保持现状 |
| 已转正 | **Room 1 方向 D v4** | 640×360，37 px/m，细分阶，20 舱齐全，P12 开盖内衬与浅灰号牌就位。 | [实机审图](experiments/room1_direction_d_whole_v4/preview.html) | ✅ 11/30 用户验收，正式 F5 默认。 |
| 2 | **楼梯 ST-01＋扶手 C 旧化 v2** | C 的形体你已认可；v2 补了环境旧化（槽底、墙脚、平台角、踏面靠墙端），中央没有踩踏磨耗。楼梯底材沿用 11/5 的局部折中稿。[审图](https://github.com/Glandy-T/echoes-of-ruin/blob/main/docs/art/experiments/cryo_handrail_age_v2/preview.md) | 采用 v2，楼梯材质一起冻结。之后的安装验证（爬楼控制器、门扫掠）是技术活。 | ⏸ 暂缓（11/17 用户先处理主角侧面） |
| 3 | **楼梯分区门 FD-A／FD-B** | 路线经过楼梯间，**需要选**。A 对称双扇平整钢门；B 65/35 非对称双扇＋检修带。两款都实测了闭门阻挡和开门通行。[建筑候选说明](https://github.com/Glandy-T/echoes-of-ruin/blob/main/docs/art/experiments/cryo_building_review_v1/README.md) | 看缩略图凭直觉挑。 | ⚠ 12/05 GPT 讨论已认可新的 FD 方向（走廊侧机械推压件、无需认证；楼梯侧反向认证，认证装置在侧墙，门上不装面板），见 [休眠设施设计补充 §1](CRYO_AND_PROLOGUE_DESIGN_20261205.md)。旧 A/B 要先对照新方向，可能需要重做，待用户确认。 |
| 4 | **电梯入口 EL-A／EL-B** | 楼梯核心旁能看到，**需要选**。两款都是断电关闭，没有运行逻辑。 | 背景物，凭直觉挑即可。 | ⚠ 12/05 已认可新的 EL 方向（嵌入式中分滑门、无呼梯按钮、侧墙认证、门前投影 CAUTION 光条），旧 A/B 可能作废，待用户确认。 |
| 5 | **首层出口 EN-A／EN-B** | 路线要从这里出楼，**需要选**；但冻结 CAD 里首层出口的位置还没确认，两款目前只是资产。 | 先定出口位置，再选款式。可能要拆成两小步。 | ⚠ 12/05 已认可 EN 沿用同一门系、外侧认证在侧墙、向外机械开启；出口旁加园区总图（「現在地」红点）。旧 A/B 待对照。 |
| 6 | **4F 走廊镜头**（难） | v6：五种构图 A–E（A 原 8m/50°、B 前移 6m、C 缩视角 38.5°、D 适度组合 7m/44°、E 更近 4m）；前墙显现分「沿墙距离／门前区域」两种触发、「50%／100%」两种强度，实测 100% 会挡住人物。[F6 审查场景](../../scenes/dev/cryo_4f_camera_compare_v6.tscn) | 拆成三个小问题分开定：①构图（倾向 D）②触发（倾向门前区域）③强度（倾向 50%）。不一定要一次定完；可以先进游戏实际走一走再说。 | |
| 7 | **整栋外立面 FA-A／FA-B** | 走到室外时会看到，**需要选**。16F＋B4 外壳候选；正式布光、远景闪烁未验证。 | 等室外路线灰盒出来、知道从哪个角度看楼时再定。 | |

## 进行中（不是审图项，只做跟踪）

| 项目 | 状态 |
|---|---|
| 主角 2D 精灵与动画 | 正式 F5 使用五向已导入静帧、90° 走／跑素材和 45° 3.4 秒呼吸 B、随机眨眼、环顾与抚臂。0°／45°／135°／180° 的走跑序列尚未制作。 |

## 还没有候选的制作（Demo 范围扩大后新增）

这些目前没有任何美术候选，不是「待确认」，而是还没开工；列出来是为了看清 Demo 的总工作量。

1. **1F 楼层**：楼梯落地后到首层出口的一段（标准层 v3_trim 规格，且首层出口精确位置尚未锁定）。
2. **园区室外**：休眠楼出口到管理设施之间的路径（园区总平面需按冻结单栋 196.2 m 重算宽度）。
3. **管理设施**：65 m × 45 m 单层，十入口认证、汇流大厅、工作人员区、地图导视板等；CAD 与 3D 体块已通过技术校验但尚为 `NOT FROZEN`（条件 3 导视板视角待裁决），游戏内灰盒与美术都还没有。
4. **待审建筑接入**：Room 1 v4 与主角已转正，4F 走廊可往返。楼梯旧化 v2 仍用独立审图场景；4F 走廊镜头、楼梯分区门、电梯入口和首层出口按上表逐项确认。
5. **文档同步**：`README.md` 与主要设定/过时文档已于 2026-11-29 清理矛盾并标注历史状态；`THESIS.md` 第 5–6 章正文待 Demo 定稿后按同步清单补写。

## 暂缓记录

（用户要求先做别的而暂时放下的项写在这里，注明日期和原因。）

| 项目 | 暂缓原因 | 日期 |
|---|---|---|
| Room 1 调查特写 P12 r3 | 用户转向城市与工业区两级沙盘，P12 审图留待恢复。 | 12/02 |
| 单独的门旁后墙对照、45° 待机呼吸 r5 | 已转为整室方向 D 审图。[旧后墙单件图](experiments/room1_rear_wall_coarse_preview/pixellab_compare.png)留作历史对照，呼吸动作另审。 | 11/29 |
| 原建筑确认顺序（本角色对话） | 用户本轮先做新版主角简化档位比较；其他队列及其已确认结果保留。 | 11/17 |
| 楼梯 ST-01＋扶手 C 旧化 v2（第 2 项） | 拿出待确认时，用户要求先处理主角侧面立绘（侧面"像穿棉袄出门买菜"）；主角告一段落后回到这一项。 | 11/17 |
| 主角v4／v5旧外形与面料 | 长发、长袖、及小腿／略挺织物等旧规格及S1～S3已由新版重设计Brief覆盖，保留历史，不继续修图。阶段二换装／颜色等提案未因本轮剪影比较被批准。 | 11/17 |
