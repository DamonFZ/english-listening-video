# TOEFL 艺术、音乐、建筑与人文物件听力场景库

## 1. 场景元数据

| 项目 | 规范 |
|---|---|
| 适用学段 | `toefl`（视觉艺术、音乐、建筑、博物馆与历史物件讲座） |
| 目标视频总时长 | 约 **15 秒**，允许 **13～17 秒**（含开场提示音与 0.5 秒静音） |
| 目标正文词数 | **42～55 词**；整段一次合成，自然呈现展览评论与讲座纠偏语气 |
| 选词范围 | 下列词头来自 `toefl_vocabulary.json`；`original / display / ancient` 等已核验词可作同义解释，参考易混词不单独算词头 |

## 2. 核心可视化高频词表

| 单词 | 精准释义（本场景优先义项） | 同义替换 / 易混词 |
|---|---|---|
| adorn | 装饰、装扮 | 同义 decorate, beautify；易混 adore |
| antique | 古董；古老的 | 与 replica / modern 对比 |
| arch | 拱门、拱形结构 | 与 column、dome 区分 |
| architect | 建筑师 | 可用人物职业与图纸表现，图中不写文字 |
| artifact | 人工制品、手工艺品 | 博物馆文物场景 |
| balcony | 阳台；楼厅 | — |
| brush | 画笔；刷子；轻刷 | — |
| bust | 半身雕像、胸像 | 与完整 statue 区分 |
| canvas | 画布；油画 | — |
| cathedral | 大教堂 | 与 chapel 区分规模 |
| ceramic | 陶瓷器；陶器的 | — |
| chapel | 小教堂、祈祷室 | — |
| choir | 唱诗班、合唱队 | 易混 choral |
| column | 圆柱、支柱 | 同义 pillar |
| concert | 音乐会 | 同义 musicale |
| costume | 戏装、服装 | 同义 dress |
| craft | 手工艺、工艺 | 同义 art |
| crown | 王冠 | — |
| decorate | 装饰、布置 | 同义 adorn, ornament |
| decorative | 装饰性的 | 与 unadorned 对比 |
| dome | 圆屋顶、穹顶 | — |
| edifice | 宏伟建筑物、大厦 | — |
| exhibit | 展览品；陈列、展览 | 同义 display, show |
| fabric | 布料、织品 | 同义 cloth, textile |
| fountain | 喷泉 | — |
| fragile | 易碎的、脆弱的 | 同义 brittle, delicate, frail |
| frame | 画框、框架 | — |
| fresco | 湿壁画 | 同义 mural |
| gallery | 画廊、美术馆 | — |
| Gothic | 哥特式建筑风格的 | 用尖拱、高窗等特征表现 |
| instrument | 乐器；仪器 | 本库优先乐器义 |
| jewelry | 首饰、珠宝 | 同义 ornament, gem |
| landscape | 风景画；地貌 | 与 portrait 对比 |
| mask | 面具、面罩 | — |
| masterpiece | 杰作 | — |
| medal | 奖牌、奖章 | 同义 medallion；易混 metal（补充常见干扰：金属，非词库词头） |
| melody | 旋律、曲调 | — |
| mural | 壁画 | 同义 fresco |
| musician | 音乐家、乐师 | — |
| ornament | 装饰品；装饰 | 同义 decoration, adornment |
| original | 原作、原件；原版的 | 与 replica 对比 |
| porcelain | 瓷器 | 同义 china |
| portrait | 肖像、画像 | 同义 picture, depiction |
| pottery | 陶器；制陶工艺 | 易混 lottery（仅作参考干扰） |
| pyramid | 金字塔 | — |
| relic | 遗物、遗迹 | — |
| replica | 复制品 | 与 original 对比 |
| rhythm | 节奏、韵律 | 用演奏动作与乐器表现，不画音符文字 |
| scroll | 卷轴、画卷 | — |
| sculpture | 雕塑、雕像 | 同义 carving, engraving |
| statue | 雕像 | 同义 sculpture；易混 status, statute |
| studio | 画室、雕塑工作室、录音室 | — |
| symphony | 交响乐；交响曲 | — |
| temple | 寺庙、教堂 | 同义 church |
| textile | 纺织品 | 同义 fabric |
| trumpet | 小号、喇叭 | — |
| unadorned | 未装饰的、朴实的 | 同义 plain, unembellished |

## 3. 高频同义替换与易混陷阱清单

1. `replica`（复制品）↔ `original`（原作）：展厅主位上的现代复制品 vs 库房中的真迹。
2. `portrait`（肖像画）↔ `landscape`（风景画）：人物面部与山水场景不能混淆。
3. `fresco` ↔ `mural`：均指壁画；干扰项可放带框 `canvas`，区别是作品直接位于墙面。
4. `column` ↔ `pillar`：圆柱 / 支柱；干扰项为 `arch` 或 `dome`，靠建筑结构排除。
5. `adorn` / `decorate` / `ornament` ↔ 加装饰；`unadorned` / `plain` ↔ 无装饰的朴素表面。
6. `statue`（雕像）↔ 易混 `status`（地位）、`statute`（法令）；只考听觉语境，不把抽象词做成图。
7. `medal`（奖牌）↔ 易混 `metal`（金属，参考词）：奖牌是物件，金属是材质；不要把奖杯或金属块误选成奖牌。
8. `pottery`（陶器）↔ 易混 `lottery`（彩票，参考词）：根据展厅与器物语境排除。
9. `fabric` ↔ `textile` / `cloth`：指布料或纺织品，不是建筑的整体结构。
10. `antique`（古董）↔ `modern replica`（现代复制品）：外观新旧不是唯一依据，需听“原件 / 复制”的明确说明。

## 4. A/B 对比图听力选题池

- [ ] **套路 4｜同义替换 / 特征错位**｜核心词：`gallery`, `original`, `replica`｜图 A：展厅中带画框的现代复制品；图 B：恒温保护柜中的古老原作｜录音说明真迹太 `fragile`，主展厅悬挂的是 `replica`；先排除 `original`，锁定复制品。
- [ ] **套路 2｜音近 / 形近词听觉陷阱**｜核心词：`medal`, `sculpture`, `statue`｜图 A：展柜中的圆形奖牌；图 B：人物全身石雕像｜录音先出现近似 `metal` 的读音，随后明确说这是授予音乐家的 `medal`，不是雕像；排除石像，选奖牌。
- [ ] **套路 4｜同义替换 / 画种错位**｜核心词：`portrait`, `landscape`, `canvas`｜图 A：画布上的人物肖像；图 B：画布上的山谷河流风景｜讲座用 `depiction of a person` 解释 `portrait`，排除 `landscape`；选人物肖像。
- [ ] **套路 5｜学科科普误区排除**｜核心词：`fresco`, `mural`, `canvas`｜图 A：直接绘制在教堂墙面上的壁画；图 B：挂在墙上的独立带框油画｜教授纠正“所有墙上的画都叫 fresco”，强调湿壁画直接附着于墙面；排除带框油画，选墙面壁画。
- [ ] **套路 1｜状态反转**｜核心词：`decorate`, `ornament`, `unadorned`｜图 A：布满花纹、雕饰与挂饰的厅堂；图 B：墙面和柱体朴素无装饰的同一厅堂｜先描述原本计划 `ornament`，后来修复师恢复其 `unadorned` 外观；排除华丽图，选朴素图。
- [ ] **套路 3｜展览计划变更**｜核心词：`exhibit`, `antique`, `pottery`｜图 A：博物馆陶器展柜与陶罐；图 B：美术馆肖像画展｜原计划展出 `antique` 陶器，因运输延迟改为肖像 `exhibit`；先排除陶器，选肖像展。
- [ ] **套路 4｜建筑结构同义替换**｜核心词：`column`, `arch`, `dome`｜图 A：支撑屋顶的一排圆柱；图 B：弧形拱门或圆形穹顶｜录音用 `pillar` 替换 `column`，要求选择起支撑作用的圆柱，而不是 `arch`；排除拱门，选圆柱。
- [ ] **套路 2｜音近 / 形近词听觉陷阱**｜核心词：`statue`, `studio`｜图 A：`studio` 里正在雕刻的人物石像；图 B：博物馆里的青铜奖牌或器皿｜录音在 `studio` 中讨论一尊 `statue`；`status` 仅作参考易混词，不构成可画的“地位”图，排除器物后选人物雕像。
- [ ] **套路 5｜音乐讲座误区排除**｜核心词：`instrument`, `trumpet`, `choir`｜图 A：演奏者吹奏小号；图 B：一排合唱队员在指挥下演唱｜教授先澄清“铜管 `instrument` 都靠琴弓发声”的错误说法，再以 `trumpet` 为例；排除合唱，选小号。
- [ ] **套路 1｜状态反转**｜核心词：`fabric`, `costume`, `textile`｜图 A：舞台上装饰华丽的戏服；图 B：折叠摆放的素色布料样本｜先讲 `costume` 上的 `fabric`，随后镜头转到用于研究的普通 `textile` 样本；排除完整戏服，选布料。
