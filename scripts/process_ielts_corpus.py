#!/usr/bin/env python3
"""Clean and cluster the local multi-file IELTS corpus for visual listening cards.

The raw corpus is intentionally never printed by this script.  Only compact JSON
candidates (no audio URLs, phonetics, mnemonic stories, or backtick answer keys)
are written under output/ielts_cleaned/.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [ROOT / "textbooks/ielts", ROOT / "docs/IELTS"]
DEFAULT_OUTPUT = ROOT / "output/ielts_cleaned"

SCENE_FILES = {
    "accommodation": "01_p1_accommodation_rent.json",
    "booking": "02_p1_booking_services.json",
    "maps": "03_p2_maps_facilities.json",
    "campus": "04_p3_campus_research.json",
    "nature": "05_p4_nature_ecology.json",
    "culture": "06_p4_culture_design.json",
}

SCENE_LABELS = {
    "accommodation": "Part 1 租房、酒店、家具设施、押金与合同",
    "booking": "Part 1 交通出行、活动预订、折扣、保险与公共服务",
    "maps": "Part 2 地图方位、展馆/公园/校园布局与导览设施",
    "campus": "Part 3 学术研讨、实验器材、调研方式与课程项目",
    "nature": "Part 4 动植物、栖息地、气候环境与生态农业",
    "culture": "Part 4 建筑结构、考古文物、美术展览与工业设计",
}

# High-confidence visual or spatially concrete words.  These also admit function-like
# location words (adjacent/opposite) that a Chinese "visual object" filter would miss.
SCENE_SEEDS = {
    "accommodation": """
        accommodation apartment flat house home landlord landlady tenant rent rental deposit lease
        contract furnished unfurnished furniture bedroom bathroom kitchen lounge living-room
        dining-room garage garden balcony basement attic cellar chimney roof staircase stairs
        shower bath toilet sink cupboard wardrobe shelf sofa chair table bed blanket pillow curtain
        carpet refrigerator fridge cooker oven microwave dishwasher washing-machine heater
        electricity gas water bills meter address move-in vacancy vacant available spare room
        hotel hostel guest receptionist reservation book booking double single twin room
        towel linen key lock damage repair plumber builder decorator neighbour neighborhood
    """.split(),
    "booking": """
        transport travel flight plane airport airline helicopter train railway station platform
        underground tube subway coach bus taxi cab ferry boat ship harbour port cruise sail
        journey trip tour excursion ticket fare passenger luggage suitcase backpack passport visa
        insurance booking reservation refund cancellation delay departure arrival timetable schedule
        discount voucher coupon price cost fee charge £ pound cheque cash credit-card online
        website email phone message appointment clinic dentist doctor pharmacy hospital library
        museum gallery exhibition concert festival event party meal restaurant cafe menu vegetarian
        picnic barbecue ticket office information centre car-park parking bicycle bike helmet
        membership club gym swim sports centre guide souvenir gift shop market supermarket
    """.split(),
    "maps": """
        map plan layout entrance exit reception foyer lobby corridor hallway path pathway road
        street route walkway trail bridge river canal lake pond stream garden lawn park square
        gate door window steps stair staircase lift elevator ramp slope corner crossing crossroad
        junction intersection roundabout block wing building room office studio laboratory cafe
        shop bookstore gift-shop gallery museum theatre cinema auditorium exhibition centre
        visitor centre information desk toilet bathroom car-park parking bicycle racks
        adjacent opposite beside behind between next-to near nearby beyond through across along
        straight ahead left right north south east west central middle front rear main
    """.split(),
    "campus": """
        campus university college faculty department lecture lecturer seminar tutorial workshop
        tutor professor student roommate course module class lesson deadline assignment essay
        dissertation thesis paper report presentation project research study survey questionnaire
        interview experiment laboratory lab equipment apparatus instrument microscope computer
        laptop screen printer database data sample statistics analysis result finding hypothesis
        methodology reference bibliography library librarian book journal article textbook notes
        feedback mark grade score scholarship tuition fees grant budget application form
        group discussion partner team member opinion viewpoint argument evidence conclusion
        draft proofreading review revision photographer camera recorder notebook
    """.split(),
    "nature": """
        nature environment ecology ecosystem habitat wildlife species animal mammal bird fish
        insect reptile amphibian predator prey herbivore carnivore rodent primate whale dolphin
        shark turtle crab coral bee butterfly moth owl eagle hawk penguin lizard snake
        plant tree shrub grass flower leaf leaves stem root seed pollen forest woodland jungle
        wetland marsh swamp meadow prairie grassland desert island mountain river ocean sea
        climate weather temperature rainfall drought flood storm wind soil rock mineral
        agriculture farming farmer crop harvest irrigation livestock cattle sheep horse
        conservation endangered extinct extinction biodiversity reserve sanctuary pollution
        recycle waste carbon dioxide oxygen water energy solar
        adapt adaptation migrate migration breed reproduce offspring nest burrow camouflage
        dormant bloom blossom germinate sprout photosynthesis vegetation
    """.split(),
    "culture": """
        art artist artwork painting drawing portrait landscape sculpture statue bust pottery
        ceramic porcelain vase artifact relic antique archaeology archaeological excavation
        museum gallery exhibition exhibit canvas brush colour color pattern design designer
        architecture architect building structure construction monument castle palace temple
        church cathedral chapel abbey mosque pyramid tower dome arch column roof wall
        bridge theatre concert music musician instrument violin piano guitar drum trumpet
        melody rhythm orchestra symphony choir costume textile fabric cloth fashion clothing
        furniture decoration decorative ornament mosaic fresco mural photograph photography
        literature novel poet poetry author writer myth legend culture cultural heritage
        ancient historical traditional industrial material metal glass stone wood
    """.split(),
}

SCENE_MARKERS = {
    "accommodation": "租 房 宿舍 公寓 酒店 旅馆 家具 卧室 浴室 厨房 客厅 花园 车库 阳台 地下室 阁楼 楼梯 淋浴 水槽 橱柜 衣柜 沙发 床 毯 枕 窗帘 地毯 冰箱 炉 洗衣机 押金 合同 房东 租户 住宿 房间 钥匙 损坏 修理",
    "booking": "交通 航班 飞机 机场 火车 车站 地铁 公交 长途 汽车 出租车 船 港口 旅行 票 行李 护照 签证 保险 预订 折扣 退款 出发 到达 时刻 费用 英镑 支票 现金 餐厅 菜单 素食 节日 音乐会 活动 展览 停车场 自行车 纪念品 商店 超市 预约",
    "maps": "地图 平面 布局 入口 出口 接待 前台 大厅 走廊 通道 小路 道路 桥 河 湖 池塘 花园 草坪 公园 大门 台阶 楼梯 电梯 坡道 拐角 十字路口 环形 路口 街区 侧翼 房间 办公室 工作室 厕所 停车场 相邻 对面 在旁边 在后面 在之间 穿过 沿着 笔直 左边 右边 北 南 东 西 中央 前面 后面",
    "campus": "校园 大学 学院 系 讲座 研讨 辅导 导师 教授 学生 课程 作业 论文 报告 展示 项目 研究 调查 问卷 访谈 实验 实验室 设备 仪器 显微镜 电脑 打印机 数据 样本 统计 假设 方法 参考文献 图书馆 图书管理员 期刊 文章 笔记 反馈 成绩 奖学金 学费 申请表 小组 证据 结论 草稿",
    "nature": "自然 生态 栖息地 野生动物 物种 动物 哺乳动物 鸟 鱼 昆虫 爬行动物 捕食者 猎物 食草 食肉 鲸 海豚 鲨鱼 龟 蟹 珊瑚 蜜蜂 蝴蝶 蛾 鹰 猫头鹰 企鹅 蜥蜴 蛇 植物 树 灌木 草 花 叶 茎 根 种子 花粉 森林 丛林 湿地 沼泽 草甸 草原 沙漠 岛 山 河流 海洋 气候 天气 温度 降雨 干旱 洪水 风暴 土壤 岩石 矿物 农业 农民 农作物 收成 灌溉 牲畜 牛 羊 马 保护 濒危 灭绝 生物多样性 保护区 污染 回收 碳 氧 能源 迁徙 繁殖 巢 洞穴 伪装 休眠 开花 发芽 光合作用 植被",
    "culture": "艺术 艺术家 画 绘画 肖像 风景 雕塑 雕像 半身像 陶器 瓷器 花瓶 文物 遗物 古董 考古 发掘 博物馆 画廊 展览 展品 画布 画笔 图案 设计 建筑师 建筑 结构 纪念碑 城堡 宫殿 寺庙 教堂 大教堂 金字塔 塔 穹顶 拱门 圆柱 桥 剧院 音乐会 音乐家 乐器 小提琴 钢琴 吉他 鼓 旋律 节奏 管弦 唱诗班 戏服 纺织品 布料 时尚 服装 家具 装饰 马赛克 壁画 照片 摄影 文学 小说 诗 作者 神话 文化 遗产 古代 历史 传统 工业 材料 金属 玻璃 石头 木头",
}

ABSTRACT_EXACT = {
    "autonomy", "arbitrary", "accordingly", "ambiguity", "ideology", "bureaucracy",
    "empiricism", "eclecticism", "pluralism", "rancorous", "unsubstantiated",
    "nevertheless", "nonetheless", "therefore", "moreover", "furthermore", "hence",
    "whereas", "thereby", "hereby", "thus", "henceforth", "whereby",
}

FUNCTION_WORDS = {
    "and", "or", "but", "so", "yet", "for", "nor", "the", "a", "an", "as", "at",
    "in", "on", "of", "to", "by", "up", "if", "it", "its", "he", "she", "we",
    "they", "you", "i", "me", "my", "our", "your", "their", "this", "that",
    "these", "those", "is", "am", "are", "was", "were", "be", "been", "being",
    "do", "does", "did", "done", "have", "has", "had", "having", "will", "would",
    "can", "could", "may", "might", "must", "shall", "should", "all", "any",
    "some", "no", "not", "also", "again", "very", "too", "much", "many", "more",
    "most", "such", "than", "then", "there", "here", "when", "where", "why", "how",
    "who", "whom", "whose", "which", "what", "while", "although", "though",
    "because", "since", "unless", "until", "upon", "into", "onto", "from", "with",
    "within", "without", "about", "above", "below", "under", "over", "after",
    "before", "during", "between", "among", "against", "through", "across",
    "apple", "afternoon", "morning", "evening", "hello", "goodbye", "yes", "okay",
}

SENSITIVE_RE = re.compile(
    r"(?i)\b(?:"
    r"rape|rapes|raped|raping|rapist|abuse|abused|abuser|abusive|abusing|"
    r"abortion|abortions|abortifacient|assassinate|assassinated|assassination|"
    r"assassin|assault|assaulted|assaulting|addict|addicts|addicted|addiction|"
    r"addictive|alcohol|alcoholic|alcoholism|terrorism|terrorist|nude|nudity|"
    r"lust|lustful|porn|porno|pornographic|prostitute|prostitution|"
    r"heroin|cocaine|cannabis|marijuana|opium|methamphetamine|hemp|"
    r"ecstasy|overdose|suicide|genocide|torture|pedophile|paedophile"
    r")\b"
)

# Explicit common US -> UK spellings; only applied to corpus headwords/references.
UK_SPELLINGS = {
    "apologize": "apologise", "apologized": "apologised", "apologizes": "apologises",
    "apologizing": "apologising", "analyze": "analyse", "analyzed": "analysed",
    "analyzes": "analyses", "analyzing": "analysing", "organize": "organise",
    "organized": "organised", "organizes": "organises", "organizing": "organising",
    "recognize": "recognise", "recognized": "recognised", "recognizes": "recognises",
    "recognizing": "recognising", "summarize": "summarise", "summarized": "summarised",
    "summarizes": "summarises", "summarizing": "summarising",
    "behavior": "behaviour", "behaviors": "behaviours", "color": "colour",
    "colors": "colours", "colored": "coloured", "favor": "favour",
    "favors": "favours", "favorite": "favourite", "favorites": "favourites",
    "harbor": "harbour", "harbors": "harbours", "labor": "labour",
    "neighbor": "neighbour", "neighbors": "neighbours", "honor": "honour",
    "honors": "honours", "rumor": "rumour", "rumors": "rumours",
    "center": "centre", "centers": "centres", "theater": "theatre",
    "theaters": "theatres", "fiber": "fibre", "fibers": "fibres",
    "aluminum": "aluminium", "airplane": "aeroplane", "airplanes": "aeroplanes",
    "catalog": "catalogue", "catalogs": "catalogues", "defense": "defence",
    "offense": "offence", "license": "licence",
}

OCR_FIXES = {
    "ffgure": "figure", "ffnancial": "financial", "teh": "the", "adn": "and",
    "recieve": "receive", "seperate": "separate", "accomodation": "accommodation",
    "enviroment": "environment", "goverment": "government",
}

DIRTY_TRANSLATION_MARKERS = ("非标准用法", "拼接错误", "抓取错误", "乱码", "undefined", "null")
TAG_RE = re.compile(r"\[(?:辨析|串记)\](.*?)(?=\[(?:谐音|扩展|联想|词根词缀|合成|派生|辨析|串记)\]|$)", re.S)
ENGLISH_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z-]{2,}")
IGNORE_CONFUSABLES = FUNCTION_WORDS | {
    "adj", "adv", "n", "v", "vt", "vi", "pron", "prep", "conj", "abbr", "phrase",
    "pl", "sing", "etc", "english", "meaning", "word", "words", "one", "two",
}


def normalize_space(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def british_word(word: str) -> str:
    value = normalize_space(word)
    key = value.lower()
    if key in UK_SPELLINGS:
        return UK_SPELLINGS[key]
    if value.istitle() and key not in {"part", "test"}:
        return key
    return value


def clean_translation(value: Any) -> str:
    text = normalize_space(value)
    text = re.sub(r"\s*[；;]\s*", "；", text)
    return text[:500]


def extract_clues(mnemonic: Any, headword: str) -> list[str]:
    text = str(mnemonic or "")
    clues: list[str] = []
    for match in TAG_RE.finditer(text):
        for token in ENGLISH_TOKEN_RE.findall(match.group(1)):
            candidate = token.lower().strip("-")
            if candidate in IGNORE_CONFUSABLES or candidate == headword.lower():
                continue
            if candidate.endswith(("ness", "tion", "sion", "ment", "ity", "ance", "ence")):
                # Derivations are still useful only when explicitly short; keep the list compact.
                if len(candidate) > 18:
                    continue
            if candidate not in clues:
                clues.append(candidate)
    return clues[:8]


def hearing_part(location: Any) -> int | None:
    text = str(location or "")
    if re.search(r"passage|reading|阅读", text, re.I):
        return None
    match = re.search(r"\bPart\s*([1-4])\b", text, re.I)
    return int(match.group(1)) if match else None


def clean_sentence(value: Any) -> str:
    text = normalize_space(value)
    for wrong, right in OCR_FIXES.items():
        text = re.sub(rf"\b{wrong}\b", right, text, flags=re.I)
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    return text


def choose_example_sentences(records: Iterable[dict[str, Any]]) -> list[str]:
    candidates: list[tuple[int, str]] = []
    seen: set[str] = set()
    for record in records:
        sentence = clean_sentence(record.get("sentence"))
        if not sentence or "`" in sentence or sentence in seen:
            continue
        words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", sentence)
        if not 6 <= len(words) <= 42 or len(sentence) > 240:
            continue
        if re.search(r"passage|reading", str(record.get("location", "")), re.I):
            continue
        # Prefer self-contained, reasonably visual short utterances, not long monologues.
        score = abs(len(words) - 18) + (8 if "..." in sentence or "…" in sentence else 0)
        seen.add(sentence)
        candidates.append((score, sentence))
    candidates.sort(key=lambda item: item[0])
    return [sentence for _, sentence in candidates[:2]]


def scene_for(word: str, translation: str, part_counts: Counter) -> tuple[str | None, dict[str, int]]:
    key = word.lower().replace(" ", "-")
    text = translation.lower()
    scores: dict[str, int] = {}
    for scene, seeds in SCENE_SEEDS.items():
        score = 0
        if key in seeds or key.replace("-", "") in {x.replace("-", "") for x in seeds}:
            score += 8
        for marker in SCENE_MARKERS[scene].split():
            if marker in text:
                score += 2 if len(marker) >= 2 else 1
        scores[scene] = score
    # Part evidence only breaks semantic ties; it does not classify an unrelated word.
    if scores.get("maps", 0) > 0 and part_counts.get(2):
        scores["maps"] += min(2, part_counts[2])
    if part_counts.get(1):
        if scores.get("accommodation", 0) > 0:
            scores["accommodation"] += 1
        if scores.get("booking", 0) > 0:
            scores["booking"] += 1
    if scores.get("campus", 0) > 0 and part_counts.get(3):
        scores["campus"] += 1
    if scores.get("nature", 0) > 0 and part_counts.get(4):
        scores["nature"] += 1
    if scores.get("culture", 0) > 0 and part_counts.get(4):
        scores["culture"] += 1
    best = max(scores, key=scores.get)
    return (best if scores[best] >= 2 else None), scores


def load_words(input_dir: Path) -> tuple[dict[int, dict[str, Any]], dict[str, int]]:
    stats = Counter()
    words: dict[int, dict[str, Any]] = {}
    for path in sorted(input_dir.glob("words-*.json")):
        with path.open("r", encoding="utf-8") as handle:
            rows = json.load(handle)
        stats["raw_words"] += len(rows)
        for row in rows:
            if int(row.get("groupId") or 99) > 2:
                stats["filtered_group"] += 1
                continue
            word = british_word(str(row.get("word") or ""))
            key = word.lower()
            if len(key) <= 2 or key in FUNCTION_WORDS or not re.fullmatch(r"[a-z][a-z-]*", key):
                stats["filtered_function"] += 1
                continue
            translation = clean_translation(row.get("translation"))
            if not translation or any(marker in translation for marker in DIRTY_TRANSLATION_MARKERS):
                stats["filtered_dirty"] += 1
                continue
            if key in ABSTRACT_EXACT:
                stats["filtered_abstract"] += 1
                continue
            if SENSITIVE_RE.search(f"{word} {translation} {row.get('mnemonic') or ''}"):
                stats["filtered_sensitive"] += 1
                continue
            item = dict(row)
            item["word"] = word
            item["translation"] = translation
            item["_clues"] = extract_clues(row.get("mnemonic"), word)
            words[int(row["id"])] = item
    return words, stats


def process(input_dir: Path, output_dir: Path) -> None:
    words, stats = load_words(input_dir)
    hearing_by_id: dict[int, list[dict[str, Any]]] = defaultdict(list)
    answers_by_id: dict[int, list[dict[str, Any]]] = defaultdict(list)
    sentence_files = sorted(input_dir.glob("sentences-*.json"))
    for path in sentence_files:
        with path.open("r", encoding="utf-8") as handle:
            rows = json.load(handle)
        stats["raw_sentences"] += len(rows)
        for row in rows:
            word_id = row.get("wordId")
            if word_id not in words:
                continue
            part = hearing_part(row.get("location"))
            if part is None:
                continue
            stats["hearing_links"] += 1
            hearing_by_id[int(word_id)].append(row)
            if "`" in str(row.get("sentence") or ""):
                answers_by_id[int(word_id)].append(row)

    merged: dict[str, dict[str, Any]] = {}
    for word_id, row in words.items():
        records = hearing_by_id.get(word_id, [])
        if not records:
            stats["filtered_no_hearing"] += 1
            continue
        word = row["word"]
        key = word.lower()
        part_counts = Counter(str(hearing_part(r.get("location"))) for r in records)
        answer_records = answers_by_id.get(word_id, [])
        answer_parts = Counter(str(hearing_part(r.get("location"))) for r in answer_records)
        scene, scores = scene_for(word, row["translation"], Counter({int(k): v for k, v in part_counts.items()}))
        if scene is None:
            stats["filtered_non_visual"] += 1
            continue
        stats[f"scene_{scene}"] += 1
        item = {
            "word": word,
            "translation": row["translation"],
            "occurrences": int(row.get("occurrences") or 0),
            "group_id": int(row.get("groupId") or 0),
            "is_answer_key": bool(answer_records),
            "part_counts": dict(sorted(part_counts.items())),
            "answer_part_counts": dict(sorted(answer_parts.items())),
            "synonyms_or_confusables": row["_clues"],
            "example_sentences_internal_only": choose_example_sentences(records),
            "scene_scores": scores,
            "_ids": [word_id],
        }
        if key not in merged:
            merged[key] = item
        else:
            target = merged[key]
            target["occurrences"] += item["occurrences"]
            target["is_answer_key"] |= item["is_answer_key"]
            target["part_counts"] = dict(Counter(target["part_counts"]) + Counter(item["part_counts"]))
            target["answer_part_counts"] = dict(Counter(target["answer_part_counts"]) + Counter(item["answer_part_counts"]))
            target["synonyms_or_confusables"] = list(dict.fromkeys(
                target["synonyms_or_confusables"] + item["synonyms_or_confusables"]
            ))[:8]
            target["example_sentences_internal_only"] = choose_example_sentences(
                [{"sentence": s, "location": "Part 1"} for s in target["example_sentences_internal_only"]]
                + [{"sentence": s, "location": "Part 1"} for s in item["example_sentences_internal_only"]]
            )
            target["_ids"].extend(item["_ids"])
            stats["uk_us_merged"] += 1

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in merged.values():
        word = item["word"]
        scene, _ = scene_for(word, item["translation"], Counter({int(k): v for k, v in item["part_counts"].items()}))
        if scene:
            buckets[scene].append(item)

    output_dir.mkdir(parents=True, exist_ok=True)
    for scene, filename in SCENE_FILES.items():
        rows = buckets[scene]
        rows.sort(key=lambda x: (not x["is_answer_key"], -x["occurrences"], x["word"]))
        payload = {
            "scene": scene,
            "label": SCENE_LABELS[scene],
            "count": len(rows),
            "answer_key_count": sum(bool(x["is_answer_key"]) for x in rows),
            "items": rows,
        }
        (output_dir / filename).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"{filename}: {len(rows)} 条（答案词 {payload['answer_key_count']}）")

    stats["eligible_words_before_scene"] = len(hearing_by_id)
    stats["clustered_words_after_uk_us_merge"] = len(merged)
    stats["answer_words"] = sum(x["is_answer_key"] for x in merged.values())
    stats["sentence_files"] = len(sentence_files)
    report = {
        "input_dir": str(input_dir),
        "filters": "groupId<=2; hearing Part 1-4 only; Passage/reading excluded",
        "stats": dict(sorted(stats.items())),
        "note": "Example sentences are internal reference only and must not be copied into generated scripts.",
    }
    (output_dir / "cleaning_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("统计：", json.dumps(dict(sorted(stats.items())), ensure_ascii=False))
    print(f"输出目录：{output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="包含 words-*.json / sentences-*.json 的目录")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.input:
        input_dir = args.input.expanduser().resolve()
    else:
        input_dir = next((p for p in DEFAULT_INPUTS if (p / "stats.json").exists()), DEFAULT_INPUTS[0])
    if not input_dir.is_dir():
        raise SystemExit(f"未找到雅思语料目录：{input_dir}；可用 --input 指定")
    process(input_dir, args.output_dir.resolve())


if __name__ == "__main__":
    main()
