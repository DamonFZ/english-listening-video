# 听力内容生产规则（查表出题，严禁超纲）

> 本规则适用于 `english-listening-video` 项目所有"根据人教版 X 年级 X 册 Unit X"、"根据人教版初中七～九年级 Unit X"、"根据人教版高中必修一 Unit X / 选修二 Unit X"、"根据 TOEFL 托福场景库"或"根据 IELTS 雅思场景库出一条听力视频"的任务。每次出题前**强制遵守**。

## 一、出题前第一步：必须查总索引 → 定位册次文档 → 读单元

1. 收到"根据人教版 __ 年级 __ 册（版本/年份）Unit __ 出一条听力视频"指令时，**第一步必须先打开总索引** [`docs/curriculum/README.md`](../docs/curriculum/README.md)：小学在「小学阶段·册次总览」中按年级册次 + 版本/年份定位（如 `docs/curriculum/pep_g3_up_2024.md`）；初中在「初中阶段·人教版 Go for it! 七～九年级」表中定位（如"七年级上册 Unit 7"→ `docs/curriculum/middle/pep_middle_g7_up.md`，"九年级 Unit 3"→ `docs/curriculum/middle/pep_middle_g9_full.md`）；高中在「高中阶段·人教版 2019 必修 + 选择性必修」表中定位（如"必修一 Unit 2"→ `docs/curriculum/senior/pep_senior_b1.md`，"选修二 Unit 3"→ `docs/curriculum/senior/pep_senior_xb2.md`）。随后打开文件读取对应单元。
2. 严禁跳过索引、凭记忆直接猜文件名；同一册次可能同时存在新课标版与老版（如四下既有 2026 春新课标版又有老版），必须按用户指定的版本选对文件。
3. 若索引中该册次状态为 **「待扫描处理」**（如四下 2026 春版为纯图片扫描件、无文字层），**立即停止出题并告知用户**，不得凭记忆或外部知识编造该册内容；需先跑 OCR / 人工录入后再入库。
4. 若该册次文档尚未建立且索引中也无记录，**先停止出题**，提示用户需要先跑 `scripts/extract_textbook.py` 提取并校对生成该册知识点文档并补入索引；不得临时编题。
5. 收到 TOEFL 托福场景出题指令时，同样先查总索引的「TOEFL 托福听力场景库」，按校园日常、自然生物、地球天文、艺术建筑或视觉反差打开对应文档，并从第 4 模块选择未完成选题。
6. 收到 IELTS 雅思场景出题指令时，先查总索引「IELTS 雅思听力 6 大场景库」，按 Part 1 租房 / 预订、Part 2 地图、Part 3 校园研究或 Part 4 自然 / 文化打开对应文档，并从第 4 模块选择未完成选题；`ielts_p2_maps_facilities.md` 必须使用俯视地图双卡模式。

## 二、严格限定词汇与句型范围（绝不超纲）

1. **词汇**：只能使用当前 Unit 的"核心词汇"，以及之前所有 Unit 已出现过的词汇；**严禁使用当前册次未出现的词**。
2. **句型**：只能使用当前 Unit 的"核心句型与常用表达"，以及之前 Unit 已学句型；**严禁引入未学语法**（如三上不得出现过去时、比较级、复数主语、现在进行时等，具体红线以对应单元"出题难度与语法红线"为准）。
3. **主人公**：小学人物名必须从文档"固定主人公名单"中选取，不得自创人名；初中可使用教材单元语境中的学生、家人、老师或普通说话人，若使用教材人名须与该册词表/单元语境一致；高中不设固定虚构主角，可使用单元语境中的普通说话人、职业身份或教材真实人物，不得编造与教材史实冲突的信息。
4. **听力词数与时长**：新出题按音频阶段控制：`primary_g3_4` **18～25 词**、`primary_g5_6` **24～30 词**、`middle` **28～34 词**、`senior` **32～40 词**，K12 视频总时长一般约 10 秒；TOEFL 正文 **42～55 词**，IELTS 正文 **40～52 词**，两者视频总时长均约 **15 秒（13～17 秒，含开场提示音与 0.5 秒停顿）**。实际以 TTS 合成后的音频时长为准；若具体单元另有更严格的词汇/语法红线，先保证不超纲，不得为凑词数扩写。
5. **分阶段文案与连读触发指引**：
   - **`primary_g3_4`（18～25 词）**：短句清晰、少嵌套；除教材明确教过的常用缩读（如 `I'm`、`It's`、`isn't`、`don't`）外，优先使用完整清晰表达，配合 `0.85` 语速与 `0.40s` 句间停顿，避免低年级听不清吞音。
   - **`primary_g5_6`（24～30 词）**：句式略丰富，自然使用课本缩读与常见短语（如 `look at`、`an apple`、`going to`），配合 `0.93` 语速与 `0.25s` 句间停顿呈现流畅朗读感。
   - **`middle`（28～34 词）**：贴近中考短对话/独白语流，自然融入转折与常见连读短语，配合 `1.00` 语速与 `0.12s` 句间停顿。
   - **`senior`（32～40 词）**：贴近高考听力节奏，多用自然缩读与连贯长短句搭配（如 `originally planned to... actually...`、`not at all`、`check in`），配合 `1.06` 语速整段合成（`sentence_pause_sec=0`）触发真实连读弱读；不得为了停顿而逐句拆开高中稿。

## 三、优先从选题池挑选，防止重复

1. 优先从当前 Unit 的"可出图 A/B 对比听力选题池"中挑选**未完成的 `[ ]` 选题**，再据此生成 A/B 对比图并合成视频。
2. 选题池中的画面构想是"图 A vs 图 B + 先否定干扰项、再点出正确项"的出题结构，直接复用其听力稿思路。
3. 若选题池已全部完成（全为 `[x]`），再自行设计新题，但必须先把新选题补回选题池（标记 `[ ]`）再生成。

## 四、生成后回写选题状态（防重复）

1. 视频成功生成并验证通过后，**必须顺手将对应文档（小学 `docs/curriculum/*.md`，初中 `docs/curriculum/middle/*.md`，高中 `docs/curriculum/senior/*.md`，TOEFL `docs/curriculum/toefl/*.md`，IELTS `docs/curriculum/ielts/*.md`）中该选题的 `[ ]` 更新为 `[x]`**。
2. 在 `[x]` 后注明生成日期（`YYYY-MM-DD`）和图片文件名（`input/<stem>.png`），例如：
   `- [x] 宠物辨认：图A小狗 vs 图B小猫（...）（2026-12-01 · pep_g4_u4_cat.png）`
3. 回写选题状态属于规则文件改动，**必须随本次任务一起 `git commit`**。

## 五、高中出片补充条款（必修 / 选择性必修）

1. **查表定位**：听到"人教版高中必修一 Unit 2""选修二 Unit 3"等指令，先查总索引高中表，再进入 `docs/curriculum/senior/pep_senior_b*.md` 或 `pep_senior_xb*.md`；必修一的 `WELCOME UNIT` 与正式单元同等对待。优先取该单元第一个未完成 `- [ ]` 选题，成片验证后打勾并注明日期、`input/<stem>.png`。
2. **词汇与语法范围**：只能使用本单元全量词表及之前单元已出现词汇；允许自然运用本单元及之前已学高中语法（如定语从句、被动语态、非谓语、名词性从句、现在完成进行时等），具体以该单元「高中出题难度与语法红线」为准，不得提前使用后续单元的新语法。
3. **听力稿与干扰**：整段 **32～40 词（约 10 秒，`senior` 档整段合成）**，贴近高考短对话/独白真实语境；优先设置时间、地点、价格、计划被推翻等信息更正，使用 `but / however / actually / instead / originally` 等转折，先否定干扰项再锁定正确项。
4. **图画风微调（版式规范不变）**：继续严格遵守纯白背景 `#FFFFFF`、左右两张独立圆角卡片、中间约占总宽 8%～10% 的纯白间距、无竖向分割线、左上角蓝底白边粗体圆形 A/B 标。仅将画面风格从低龄儿童绘本调整为**干净清爽的现代青春/写实扁平矢量插画（clean modern flat vector illustration for senior high school students）**，人物比例与场景贴近高中生真实生活，避免幼儿化、夸张卡通和多余文字。
5. **视频与回写**：视频画面、字幕禁令、横竖屏、TTS 与开场提示音仍按 `project_rules.md` 执行；高中产物命名沿用现有方向后缀规则，不另建渲染流程。

## 六、初中出片补充条款（人教版 Go for it! 七～九年级）

1. **查表定位**：先查总索引初中表，再按年级册次打开唯一对应文件：
   - 七上 `docs/curriculum/middle/pep_middle_g7_up.md`：Starter Units 1–3 合并入门表 + Unit 1–9；
   - 七下 `pep_middle_g7_down.md`：Unit 1–12；
   - 八上 `pep_middle_g8_up.md`：Unit 1–10；
   - 八下 `pep_middle_g8_down.md`：Unit 1–10；
   - 九年级全一册 `pep_middle_g9_full.md`：**Unit 1–14 完整 14 单元**，不得只查前几单元或误用到其他版本。
   优先取当前单元第一个未完成 `- [ ]` 选题；若全完成，先把新增选题补入池再生成。
2. **词汇、句型与年级边界**：只能使用当前单元及之前已学词条、短语和句型；具体时态、从句和被动语态边界以各单元「核心语法与出题红线」为准。不得因“中考可能考”而提前使用后续单元语法。九年级也不得把高中非谓语、复杂从句等后续内容当作已学结构。
3. **听力稿与时长**：正文 **28～34 词**，使用 `--level middle` 或 `g7_up / g7_down / g8_up / g8_down / g9 / g9_full / middle_g9_full` 等别名；配置保持 `speed_ratio=1.00`、`sentence_pause_sec=0.12s`、`target_duration_sec=10`，视频总时长约 **10 秒**。优先采用中考向短对话或独白，自然设置症状与建议、物主归属、时间地点、价格课表、计划自纠、方位和喜好转折等干扰；不得为凑词数重复原句或添加无效寒暄。
4. **版权原创红线**：`Tapescripts` 仅可用于内部归纳干扰项、说话人口吻和连读节奏。**严禁直接抄写、改写替换几个词后照搬或朗读教材听力原句**；必须围绕所选 A/B 画面重新设计人物、数字、场景与英文表达，也不得把教材答案句或词汇表原串直接作为听力稿。
5. **初中生图画风**：严格沿用纯白背景 `#FFFFFF`、左右两张独立圆角卡片、约占总宽 **8%～10%** 的纯白中缝、无竖向分割线、左上角蓝底白边粗体圆形 A/B 标。采用**清爽明亮的现代校园扁平矢量插画风（clean modern junior high school flat vector illustration）**，人物比例贴近初中生真实生活，场景清楚、色彩明快、适合手机小屏辨认；避免低龄幼儿绘本感、夸张卡通和多余文字。除必要价格、时间、房号或极简标牌外，不把英文单词、听力原文、答案或解析写进图。
6. **视频与回写**：视频画面、字幕禁令、横竖屏、TTS、开场提示音与命名仍按 `project_rules.md`。成片验证通过后，将对应选题 `- [ ]` 改为 `- [x]`，注明日期与 `input/<stem>.png`，并同步更新总索引剩余选题统计。
7. **扫描教材兜底**：五册均为纯扫描 PDF，已通过 OCR 建库。若后续发现某词拼写、释义或单元归属无法可靠辨认，必须回查词汇页图片或停止该词使用，**严禁凭记忆补造词表**。

---

## 七、TOEFL 托福听力出题与视觉专项规范

1. **查表与词汇范围**：先查总索引 TOEFL 分组，再打开对应场景文档。核心可画图主词必须来自该册第 2 模块，可自然嵌入同册 1～2 个关联词；参考易混词只用于听辨干扰。若需要新增词头，必须先回原始 `toefl_vocabulary.json` 核验并补入文档，不得凭记忆把 `crayon`、`metal` 等参考词写成独立词头。敏感词、名人名言噪点与无法用两张图表达的抽象术语不得进入稿子。
2. **严禁废话凑时长**：正文 **42～55 词**，视频总时长约 **15 秒（13～17 秒）**。开头 **2～3 秒内**必须直接切入场景或抛出第一个视觉线索，严禁 *"Hello everyone, today let's talk about..."*、*"In this video we will..."* 等无效寒暄，也不得重复同一句凑词数。
3. **“1 主词 + 1～2 同场景词”串词原则**：每条听力从对应 TOEFL 场景库锁定 **1 个核心可画图主词**，自然嵌入 **1～2 个同库关联词**，提升单条视频含金量。词汇必须服务于同一个 A/B 场景和排除逻辑，不能生硬罗列互不相干的单词。
4. **五大标准干扰项出题策略**：优先使用选题池已有设计，或在新增选题中明确标注以下套路之一，并交替使用，避免连续同一种模式：
   1. **反义 / 状态反转**：同一主体呈现两种对立状态，如 `lush` 茂盛 vs `shrivel` 枯萎、`vacant` 空置 vs `occupy` 占满。
   2. **音近 / 形近词听觉陷阱**：利用快语速易混词设坑，如 `kennel` 狗窝 vs `kernel` 果仁、`canyon` 峡谷 vs `crayon` 蜡笔、`crush` vs `crash`、`medal` vs `metal`；干扰词若仅是参考词，画面可画其具体含义，但不得冒充词库词头。
   3. **计划变更 / 条件反转（Campus Conversation）**：先说原计划（干扰图），再用转折词引出突发状况与最终方案，如堵车改坐 `subway`、因 `blizzard` 滞留 `terminal`。
   4. **同义替换 / 特征错位**：录音用较高级托福词或其同义解释替换画面直白概念，制造误解与真实特征反差，如 `replica` 复制品 vs `original` 真迹、`deciduous` 落叶树 vs `evergreen` 常青树。
   5. **学科科普误区排除（Lecture）**：以教授纠偏口吻先抛常见误区再给科学事实，如 `dormant` 休眠火山 vs 喷发活火山、`magma` 与 `lava` 的位置区别。
5. **听力节奏**：使用 `level=toefl`（或 `toefl_campus`、`toefl_lecture`、`toefl_vocab`、`ibt`），`speed_ratio=1.08`、`sentence_pause_sec=0.0`，整篇一次合成以保留自然连读弱读；不要逐句插入停顿，也不要为了模拟托福而额外提高到配置之外的语速。
6. **托福生图画风**：继续严格遵守纯白底 `#FFFFFF`、左右两张独立圆角卡片、中间约占总宽 **8%～10%** 的纯白间距、无竖向分割线、左上角蓝底白边粗体圆形 A/B 标，卡片内部铺满清晰彩色场景。画风采用**清爽利落的现代学术 / 编辑部扁平矢量插画（clean modern editorial flat vector illustration for university and TOEFL learners）**，人物比例、校园、博物馆和科普场景贴近成人学习者，避免幼儿化、夸张卡通及多余文字；价格标签等必要题干信息除外，不把英文单词、字幕或答案写进图。
7. **视频与回写**：画面、字幕禁令、横竖屏、提示音和输出命名仍按 `project_rules.md`。成片验证通过后，将对应 TOEFL 选题打勾并注明日期与 `input/<stem>.png`，同步更新总索引选题数（如全部完成）。
8. **汇报补充**：TOEFL 出片汇报除原有时长、分辨率、路径、TTS 等标准项外，必须多列一行 **“本条串烧核心托福词汇（英文 + 中文释义）”**，列出本条实际使用的 1 个主词与 1～2 个关联词，便于直接贴入视频简介或评论区。

## 八、IELTS 雅思听力出题与双画风视觉专项规范

1. **英式语境与原创要求**：优先使用英式拼写、用词和货币表达，如 `flat`、`cheque`、`harbour`、`ground floor`、`car park`、`£`。真题/机经例句只用于内部考点分析，听力稿必须围绕选题 **100% 原创改写**，严禁照搬或直接朗读原句、答案串。
2. **时长与串词原则**：正文 **40～52 词**，视频总时长约 **15 秒（13～17 秒）**；开头 **2～3 秒内**直接给场景、路线或价格线索，严禁 *"Hello everyone, today let's talk about..."* 等寒暄。每条锁定 **1 个核心主词（优先选第 2 模块的 `⭐` 答案词）**，自然串联 **1～2 个同场景词**，不得生硬报单词。
3. **听力节奏**：使用 `level=ielts` 或 `ielts_p1/ielts_p2/ielts_p3/ielts_p4/ielts_map/uk`，`speed_ratio=1.06`、`sentence_pause_sec=0.0`，整段一次合成；`voice_type=""` 暂沿用 `.env`，后续可单独配置标准英音音色 ID。不要为模仿口音而自行改语速或添加未配置音色。
4. **四大雅思专属干扰模板**：按选题池标注使用并交替选用：
   1. **自纠与计划修正（Part 1/3）**：先提旧方案或 A 选项，再用 `actually / in the end / turned out` 修正为 B；旧方案对应干扰图，最终方案对应正确图。
   2. **价格 / 条件附加陷阱（Part 1/2）**：区分原价与网上折扣、押金是否可退、是否免入场费或另收保险费；金额可用极简价签，其他文字不进图。
   3. **平面地图方位定位（Part 2 王牌）**：结合 `cross the bridge`、`on your right`、`adjacent to reception`、`second room along the corridor` 等路线与方位表达，借助入口、河流、小桥、前台、主路等共同地标排除干扰建筑。
   4. **大众误区纠偏（Part 4）**：以“人们常以为……，实际观测/研究表明……”组织内容，先呈现误区图，再用科学事实锁定另一张图。
5. **通用版式底线**：所有图片继续使用纯白 `#FFFFFF` 画布、左右两张独立圆角卡片、中间约占总宽 **8%～10%** 的纯白间距、无竖向分割线、左上角蓝底白边粗体圆形 A/B 标。视频内仍禁止字幕、翻译、解析、答案高亮和底部提示。
6. **常规场景模式（Part 1 / 3 / 4）**：采用清爽现代的英伦 / 学术编辑部扁平矢量插画风：`clean modern editorial flat vector illustration for IELTS learners`。人物、家具、交通、实验器材和自然文化物件应轮廓清楚、适合手机小屏辨认；除必要价格、房号或极简标牌外不出现多余文字，不把英文听力稿、答案或解析写进图。
7. **Part 2 俯视地图卡片模式（`ielts_p2_maps_facilities.md` 专用）**：两张卡片必须使用**完全相同的基准地图**，只改变红色定位图钉；优先复用选题中写明的入口、河流、小桥、前台、主路等 3～4 个地标。生图提示词使用以下结构，方括号内容按当题替换：

```text
Educational IELTS Listening Part 2 map comparison graphic, clean minimalist flat vector top-down 2D map / floor plan illustration with crisp lines and soft pastel colors, 16:9 aspect ratio, set on a pure solid white background (#FFFFFF).
Crucial Layout Requirement: Display two separate, independent square-ish rounded-corner map cards placed side by side, separated by a wide, clean pure white gap in the center (about 8-10% of the total image width). NO vertical dividing line between them. Each card's interior is a full-bleed pastel map background filling the entire rounded card.
At the top-left corner of the left card, place a bold solid blue circular badge with a white outline containing a bold white letter "A". At the top-left corner of the right card, place an identical badge containing "B".
Identical Base Map in Both Cards: Draw the exact same simplified top-down layout featuring [Main Entrance, River & Bridge, Reception, Garden]; use only minimal 1-2 word English labels for these landmarks.
Key Visual Difference: Place a prominent oversized bright red map pin in Left card (A) at [distractor location], and the exact same red map pin in Right card (B) at [correct location].
Clean, uncluttered, high contrast, instantly readable on a mobile screen, no extra sentences or legends.
```

8. **地图验收与回写**：出图后必须核对两图地标位置完全一致、红钉落点与选题 A/B 描述一致、左右行进方向不混淆；若模型改变了地图结构，应重生成或改用确定性地图绘制，不能将就。视频验证通过后回写 IELTS 选题、日期与 `input/<stem>.png`，同步总索引剩余题数。
9. **汇报补充**：IELTS 出片汇报除标准时长、分辨率、路径和 TTS 信息外，必须多列一行 **“本条核心雅思词汇（标出 `⭐ 答案词` + 中文释义）”**，列出实际使用的主词与关联词，例如 `⭐ deposit — 押金`。

## 九、违规兜底

- 若出题时无法在文档中查到所需词汇/句型的合法性，**默认判定为超纲，不得使用**，改用文档内已有的等价表达。
- 严禁为了"题目更丰富"而突破对应单元的语法红线。
