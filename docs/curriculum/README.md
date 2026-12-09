# 英语听力知识点库 · 总索引（小学 + 初中 + 高中 + TOEFL + IELTS）

> 本目录是 `english-listening-video` 项目出听力视频的**唯一查表入口**。
> 每次收到「根据人教版 __ 年级 __ 册 Unit __ 出一条听力视频」或「根据人教版高中必修一 Unit 2 / 选修二 Unit 3 出一条听力视频」指令时，AI 必须先查本表定位册次文件，再读对应单元，挑选题池中第一个未完成 `- [ ]` 出题，生成后把该选题标记为 `[x]`（注明日期与图片文件名）。
> 出题超纲判定与回写规则详见 `.trae/rules/content_producer.md`。

---

## 一、小学阶段：册次总览（3～6 年级）

| 年级册次 | 版本 | 知识点文件 | 单元数 | 状态 |
|---|---|---|---|---|
| 三年级上册 | 2024 秋·新课标版 | [pep_g3_up_2024.md](./pep_g3_up_2024.md) | 6 | ✅ 已入库 |
| 三年级下册 | 2025 春·新课标版 | [pep_g3_down_2025.md](./pep_g3_down_2025.md) | 6 | ✅ 已入库 |
| 四年级上册 | 2025 秋·新课标版 | [pep_g4_up_2025.md](./pep_g4_up_2025.md) | 6 | ✅ 已入库 |
| 四年级下册 | 2026 春·新课标版 | — | — | ⚠️ **待扫描处理**（纯图片扫描件，无文字层） |
| 四年级下册 | 老版（2011 课标·2013 审定） | [pep_g4_down.md](./pep_g4_down.md) | 6 | ✅ 已入库 |
| 五年级上册 | 老版（2011 课标·2013 审定） | [pep_g5_up.md](./pep_g5_up.md) | 6 | ✅ 已入库 |
| 五年级下册 | 老版（2011 课标·2013 审定） | [pep_g5_down.md](./pep_g5_down.md) | 6 | ✅ 已入库 |
| 六年级上册 | 老版（2011 课标·2013 审定） | [pep_g6_up.md](./pep_g6_up.md) | 6 | ✅ 已入库 |
| 六年级下册 | 老版（2011 课标·2013 审定） | [pep_g6_down.md](./pep_g6_down.md) | 4 | ✅ 已入库 |

**说明**：
- 三上～四上为 2022 新课标改版（三年级起点）；四下老版～六下为 2011 课标老版 PEP。两套并存，按用户指定的册次/年份选择对应文件。
- 四下 2026 春版 PDF（123 MB）经检测**全部 93 页无文字层（纯图片扫描）**，无法自动提取，已标红待处理，**严禁凭记忆编造其内容**；需先跑 OCR 或人工录入后再入库。
- 六下为小学收官册，正式单元仅 4 个（U1 比较级、U2～U4 一般过去时），其后为总复习 Recycle。

---

## 二、初中阶段：人教版 Go for it! 七～九年级（2012 审定版）

> 初中文档位于 [`docs/curriculum/middle/`](./middle/)。用户说“人教版七年级上册 Unit 7 / 八年级下册 Unit 3 / 九年级 Unit 3”时，按下表定位；九年级全一册统一使用 `g9_full`。正文 **28～34 词**，使用 `middle` 档（`1.00x`，句间停顿 `0.12s`，目标约 **10 秒**），优先选择该单元第一个未完成 `- [ ]` 选题。

| 年级册次 | 版本 | 知识点文件 | 正式单元 | 词条/短语 | A/B 选题 | 状态 |
|---|---|---|---:|---:|---:|---|
| 七年级上册 | 2012 审定版 Go for it! | [pep_middle_g7_up.md](./middle/pep_middle_g7_up.md) | Starter 1–3（合并简表）+ U1–U9 | 434 | 36 | ✅ 已入库（全书扫描 OCR，词汇锚点校对） |
| 七年级下册 | 2012 审定版 Go for it! | [pep_middle_g7_down.md](./middle/pep_middle_g7_down.md) | U1–U12 | 536 | 48 | ✅ 已入库（全书扫描 OCR，词汇锚点校对） |
| 八年级上册 | 2012 审定版 Go for it! | [pep_middle_g8_up.md](./middle/pep_middle_g8_up.md) | U1–U10 | 470 | 40 | ✅ 已入库（全书扫描 OCR；补入 enjoyable / make the soccer team / build / Japan / go to the doctor / pie / mashed / pumpkin，并修正 agree 归属） |
| 八年级下册 | 2012 审定版 Go for it! | [pep_middle_g8_down.md](./middle/pep_middle_g8_down.md) | U1–U10 | 540 | 40 | ✅ 已入库（全书扫描 OCR，词汇锚点校对） |
| 九年级全一册 | 2012 审定版 Go for it! | [pep_middle_g9_full.md](./middle/pep_middle_g9_full.md) | **U1–U14（14 个完整单元）** | 672 | 56 | ✅ 已入库（全书扫描 OCR，逐单元核对无截断；补入 temple） |

**初中说明**：
- 五册共 **55 个正式 Unit**（9 + 12 + 10 + 10 + 14），另有七上 Starter Units 1–3 入门合并表；词条/短语合计 **2,652 条**，A/B 选题 **220 个**。计数按各册单元收录条目相加，包含短语、专名与教材人名，未做跨册去重。
- 五册 PDF 合计 **788 页**，均无原生文字层，属于纯扫描件；已使用 macOS Vision OCR 逐页识别并缓存。OCR 未出现整册失败，书末 *Words and Expressions in Each Unit* 均已定位。扫描件可能存在个别字符识别误差，正式出题前仍须对照单元词条确认拼写与释义；**任何无法辨认的词都不得凭记忆补造**。
- 每单元包含 Topic & Functions、全量词汇与短语、核心句型、语法红线、2～3 条中考向干扰与连读提示、4 个 A/B 选题。Tapescripts 只供内部教研，**严禁直接抄写或朗读教材原句**，后续题目必须重新创作。
- 提取脚本：`scripts/extract_textbook.py --stage middle`，支持按路径或 `Target Language` / `Tapescripts` 自动识别，过滤 Notes、Vocabulary Index、Name List 与广告页，并对低文字附录页给出红色警告。

---

## 三、高中阶段：人教版 2019 必修 + 选择性必修

> 高中文档位于 [`docs/curriculum/senior/`](./senior/)。用户说"必修一/必修二/必修三、选修一～选修四"时分别对应 b1～b3、xb1～xb4；"选修二 Unit 3"即**选择性必修第二册 Unit 3**。

| 册次 | 版本 | 知识点文件 | 单元数 | 状态 |
|---|---|---|---|---|
| 高中必修第一册（含 WELCOME UNIT） | 2019 人教版 | [pep_senior_b1.md](./senior/pep_senior_b1.md) | WELCOME + 5 | ✅ 已入库（扫描 OCR 校对） |
| 高中必修第二册 | 2019 人教版 | [pep_senior_b2.md](./senior/pep_senior_b2.md) | 5 | ✅ 已入库（扫描 OCR 校对） |
| 高中必修第三册 | 2019 人教版 | [pep_senior_b3.md](./senior/pep_senior_b3.md) | 5 | ✅ 已入库（扫描 OCR 校对） |
| 高中选择性必修第一册（选修一） | 2019 人教版 | [pep_senior_xb1.md](./senior/pep_senior_xb1.md) | 5 | ✅ 已入库 |
| 高中选择性必修第二册（选修二） | 2019 人教版 | [pep_senior_xb2.md](./senior/pep_senior_xb2.md) | 5 | ✅ 已入库（扫描 OCR 校对） |
| 高中选择性必修第三册（选修三） | 2019 人教版 | [pep_senior_xb3.md](./senior/pep_senior_xb3.md) | 5 | ✅ 已入库 |
| 高中选择性必修第四册（选修四） | 2019 人教版 | [pep_senior_xb4.md](./senior/pep_senior_xb4.md) | 5 | ✅ 已入库 |

**高中说明**：
- 7 册共 **36 个单元**（含必修一 WELCOME UNIT），每单元含完整分单元词汇表、语法/功能表达、32～40 词听力红线与 4～5 个 A/B 选题，共 **180 个待做选题**。
- 必修一～三、选修二原 PDF 为纯扫描件，已通过 macOS Vision OCR 并逐页校对；选修一、三、四有原生文字层。词表均取自 *Words and Expressions in Each Unit*，未混入按字母排序的 *Vocabulary* 总表。
- 高中听力稿统一 **32～40 词（约 9～12 秒）**，允许自然使用本单元及之前已学高中语法；优先设置 but / however / actually / instead 等转折与信息更正型干扰。各单元具体语法范围以对应文档「高中出题难度与语法红线」为准。

---

## 四、TOEFL 托福听力场景库

> TOEFL 文档位于 [`docs/curriculum/toefl/`](./toefl/)。每条正文 **42～55 词**，视频总时长约 **15 秒（13～17 秒，含提示音）**，使用 `toefl` 音频档；优先从对应场景文档第 4 模块选择第一个未完成 `- [ ]` 选题。第 2 模块为精选可视词头，第 3 模块为同义替换与易混陷阱。

| 场景分组 | 知识点文件 | 核心场景 | 精选词头数 | 待做选题 |
|---|---|---|---:|---:|
| 校园生活、住宿、交通与日常事务 | [toefl_campus_daily.md](./toefl/toefl_campus_daily.md) | 宿舍、图书馆、求职实习、交通、购物、预约 | 49 | 10 |
| 自然生态、动植物与生命科学 | [toefl_nature_biology.md](./toefl/toefl_nature_biology.md) | 动物行为、植物特征、生态关系、休眠与栖息地 | 74 | 10 |
| 地质地貌、天文气象与物理现象 | [toefl_earth_astronomy.md](./toefl/toefl_earth_astronomy.md) | 峡谷火山、沉积地貌、天气、天体与物理现象 | 59 | 9 |
| 艺术、音乐、建筑与人文物件 | [toefl_art_architecture.md](./toefl/toefl_art_architecture.md) | 展览、画作、雕塑、建筑、音乐、器物与装饰 | 57 | 10 |
| 视觉反差与音近 / 形近易混词对 | [toefl_visual_contrasts.md](./toefl/toefl_visual_contrasts.md) | 状态反转、原作复制、落叶常绿、听觉易混词 | 40 | 10 |

**TOEFL 说明**：
- 五册共 **49 个待做 A/B 选题**（累计设计 50 题，已完成 1 题），每题均标注五类干扰套路、2～3 个核心词、图 A/B 差异与反转排除逻辑；第五册汇总跨场景词对，因此与前四册存在有意重复。
- 词头均已对照原始 `toefl_vocabulary.json` 核验。`crayon`、`status` 等来自原词库“参考词”字段；`metal` 是按任务点名补充的常见易混词。它们均不计入独立词头数，也不得伪装成已收录词头。
- 清洗脚本：`scripts/process_toefl_vocab.py`；中间候选输出到已忽略的 `output/toefl_cleaned/`。原始词库位于 `textbooks/` 或用户下载目录，**严禁提交 Git**。

---

## 五、IELTS 雅思听力 6 大场景库

> IELTS 文档位于 [`docs/curriculum/ielts/`](./ielts/)。每条正文 **40～52 词**，视频总时长约 **15 秒（13～17 秒，含提示音）**，使用 `ielts` 英音档；优先从对应文档第 4 模块选择未完成 `- [ ]` 选题。`⭐` 表示本地语料中该词关联过反引号听力答案记录，不表示可以照搬真题原句。

| Part / 场景 | 知识点文件 | 核心场景 | 词表条目（⭐ 占比） | 待做选题 |
|---|---|---|---:|---:|
| P1 租房与住宿 | [ielts_p1_accommodation_rent.md](./ielts/ielts_p1_accommodation_rent.md) | 租房、酒店、家具设施、押金与合同 | 56（48%） | 10 |
| P1 预订与公共服务 | [ielts_p1_booking_services.md](./ielts/ielts_p1_booking_services.md) | 交通出行、活动预订、折扣、保险与服务 | 86（78%） | 10 |
| P2 地图与设施 | [ielts_p2_maps_facilities.md](./ielts/ielts_p2_maps_facilities.md) | 俯视地图、方位路线、展馆/公园/校园设施 | 72（58%） | 10 |
| P3 校园与研究 | [ielts_p3_campus_research.md](./ielts/ielts_p3_campus_research.md) | 学术研讨、实验器材、调研与课程项目 | 89（60%） | 10 |
| P4 自然与生态 | [ielts_p4_nature_ecology.md](./ielts/ielts_p4_nature_ecology.md) | 动植物、栖息地、气候环境与生态农业 | 110（48%） | 10 |
| P4 文化与设计 | [ielts_p4_culture_design.md](./ielts/ielts_p4_culture_design.md) | 建筑结构、考古文物、展览与工业设计 | 95（47%） | 10 |

**IELTS 说明**：
- 六册共 **508 个词表条目、287 个 ⭐ 答案词标记、60 个待做 A/B 选题**；跨场景词可能在不同册有意重复，不能将条目数相加理解为去重词汇量。
- 清洗脚本：`scripts/process_ielts_corpus.py`；中间候选输出到已忽略的 `output/ielts_cleaned/`。原始 `docs/IELTS/` 与 `textbooks/ielts/` 语料严禁提交 Git。
- **版权原创红线**：真题/机经例句、答案串与场景文本只用于词频、答案词和干扰逻辑分析；生成视频时严禁照搬或直接朗读原句，必须重新创作英文稿。
- Part 2 地图选题统一使用相同基准俯视地图，只改变红色定位图钉；地标英文标签仅限必要的 1～2 词。

---

## 六、各册出题难度与语法红线速查

| 年级 | 时态范围 | 单句词数 | 整段词数（约 10 秒朗读） |
|---|---|---|---|
| 三年级 | 极简一般现在时（三下起允许 has / Do 疑问） | 3～8 词 | 15～24 词 |
| 四年级 | 一般现在时 / There be / 基础方位介词与日常交际（四上 U4 出现现在进行时） | 5～10 词 | 20～28 词 |
| 五年级 | 限定至当前单元已学时态（五下 U3 引入 will 将来时，U5 引入现在进行时） | 5～10 词 | 25～35 词 |
| 六年级 | 限定至当前单元已学时态（六上 U3 引入 be going to 将来时；六下 U1 比较级、U2 起一般过去时） | 5～10 词 | 25～35 词 |
| 初中七～九年级 | 按当前册次、单元逐步放开：七上基础现在时；七下 U6 起现在进行时、U11 起一般过去时；八上比较级/最高级、be going to / will；八下过去进行时、现在完成时；九年级被动语态、情态推测、定语从句、过去完成时等，具体以单元红线为准 | 以完整短对话/独白为准 | **28～34 词（`middle`，约 10 秒）** |

> ⚠️ 严禁在当前单元提前使用**尚未学到**的时态/语法（如三上不得出现三单/复数主语/现在进行时，五上不得出现过去时，六下 U1 不得出现过去时等）。各册每单元的具体红线以对应文档「出题难度与语法红线」一节为准。

---

## 六、查表出题工作流

1. **定位册次**：用户给出「人教版 X 年级 X 册（版本/年份）Unit N」→ 在本表找到对应文件。
   - 若用户未指定版本/年份，默认取**已入库**的该册次（存在新老两版时优先问清，或按课本实际在用版本）。
2. **读单元**：打开对应 `pep_gX_yyy.md`，定位 `### Unit N`，读取其 5 个字段：单元主题、核心词汇、核心句型与常用表达、出题难度与语法红线、A/B 对比图听力选题池。
3. **挑选题**：从该单元选题池中选**第一个未完成的 `- [ ]`**（若全为 `[x]`，再自行补新题并先写回选题池）。
4. **生成视频**：按 `project_rules.md` 出 A/B 对比图 + 合成视频（10 秒左右听力，火山引擎 TTS）。
5. **回写状态**：把用到的选题 `- [ ]` 改为 `- [x]`，注明生成日期（`YYYY-MM-DD`）与图片文件名（`input/<stem>.png`），并随本次任务 `git commit`。

---

## 七、入库与提取说明

- 提取脚本：`scripts/extract_textbook.py`（已兼容新版 `Appendix 3/5` 编号与老版无编号结构，含双栏防串行、水印清理、纯扫描兜底、附录延续页兜底）。
- 生成的临时 raw 文件落在 `output/_extract/`（已 `.gitignore`，不入库）；正式知识点文档仅保留在本目录。
- 教材 PDF 位于 `raw_materials/textbooks/`（已 `.gitignore`，绝不纳入 Git）。
