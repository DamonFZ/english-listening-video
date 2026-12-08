#!/usr/bin/env python3
"""清洗 TOEFL 原始词库并按可视化场景做确定性初筛。

用法：
    python scripts/process_toefl_vocab.py \
        --input textbooks/toefl/toefl_vocabulary.json \
        --output-dir output/toefl_cleaned

默认会依次查找项目内 textbooks/toefl、raw_materials/textbooks/toefl，
以及 ~/Downloads/toefl_vocabulary.json。原始大 JSON 不进入 Git；输出仅保留
单词、中文释义、英文同义替换、易混词与场景等精简字段。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "output" / "toefl_cleaned"

SCENE_FILES = {
    "campus": "01_campus_daily.json",
    "nature": "02_nature_biology.json",
    "earth": "03_earth_astronomy.json",
    "art": "04_art_architecture.json",
    "visual": "05_visual_contrasts_confusables.json",
}

# 短视频合规：按词干匹配，避免把 grape 误判为 rape。
SENSITIVE_STEMS = {
    "sexual", "sexually", "porn", "prostitut", "brothel", "erotic", "lust",
    "molest", "incest", "pedophil", "rapist", "rape", "nude", "nudity",
    "orgasm", "condom", "semen", "sperm", "genital", "vagina", "penis",
    "heroin", "cocaine", "marijuana", "cannabis", "opium", "methamphetamine",
    "hemp", "ecstasy", "lsd", "drugdeal", "overdose",
    "terroris", "extremis", "genocid", "massacre", "slaughter", "gore",
    "behead", "mutilat", "torture", "assassin", "suicide",
    "nazi", "neo_nazi", "white_supremac",
}
SENSITIVE_RE = re.compile(
    r"(?<![a-z])(?:" + "|".join(re.escape(x) for x in sorted(SENSITIVE_STEMS, key=len, reverse=True)) + r")",
    re.I,
)

# 难以用无文字 A/B 图清楚表达的纯抽象/哲学/政治术语。
ABSTRACT_WORDS = {
    "pluralism", "empiricism", "unsubstantiated", "eclecticism", "rancorous",
    "bureaucracy", "ideology", "epistemology", "metaphysics", "ethics",
    "nihilism", "skepticism", "scepticism", "dogmatism", "pragmatism",
    "rationalism", "idealism", "materialism", "existentialism", "hedonism",
    "stoicism", "humanism", "structuralism", "postmodernism", "relativism",
    "absolutism", "authoritarianism", "totalitarianism", "nationalism",
    "colonialism", "imperialism", "capitalism", "socialism", "communism",
    "fascism", "anarchism", "theology", "dialectic", "rhetoric",
    "transcendental", "unsubstantiated", "substantiate", "putative",
    "essence", "quintessence", "notion", "concept", "conception", "idea",
}
ABSTRACT_MARKERS = (
    "哲学", "主义", "意识形态", "认识论", "形而上学", "伦理", "修辞",
    "抽象概念", "思想体系", "神学", "教条", "虚无", "辩证",
)
CONCRETE_MARKERS = (
    "物体", "物体的", "动", "植物", "动物", "人", "身体", "器官", "建筑",
    "山", "水", "河", "海", "岩石", "矿物", "天气", "云", "雨", "雪",
    "画", "雕塑", "乐器", "房间", "家具", "交通工具", "食物", "衣服",
    "工具", "容器", "设备", "机器", "星星", "行星", "细胞", "组织",
)

SYN_PAREN_RE = re.compile(r"[（(]\s*([A-Za-z][^（）()]{0,90}?)\s*[）)]")
QUOTE_ATTRIBUTION_RE = re.compile(
    r"\s*[—–-]{1,2}\s*(?:美国|英国|德国|法国|俄国|俄罗斯|罗马|古希腊|印度|意大利)"
)
REF_HEAD_RE = re.compile(
    r"^\s*([A-Za-z][A-Za-z '\-]*?)\s*(?:[（(]|$|;|；|,|，)"
)
BAD_SYNONYMS = {
    "n", "v", "vt", "vi", "a", "adj", "adv", "prep", "conj", "pron",
    "pl", "abbr", "esp", "especially", "also", "usually", "often",
    "same", "similar", "see", "compare", "opposite", "synonym",
}

SCENE_KEYWORDS = {
    "campus": (
        "校园", "学生", "教师", "教授", "导师", "课程", "课堂", "考试", "测验",
        "学习", "学期", "奖学金", "论文", "图书馆", "宿舍", "住宿", "房间",
        "家具", "公寓", "房租", "交通", "车辆", "汽车", "卡车", "火车",
        "铁路", "飞机", "机场", "车站", "地铁", "公交", "自行车", "旅行",
        "行李", "旅馆", "酒店", "餐厅", "食堂", "食物", "食品", "烹饪",
        "商店", "购物", "商品", "钱", "货币", "银行", "支付", "邮件",
        "信件", "电话", "电脑", "打印", "复印", "工作", "职业", "面试",
        "志愿者", "俱乐部", "运动", "健身", "医院", "诊所", "药店",
    ),
    "nature": (
        "动物", "植物", "树", "树木", "花", "草", "叶", "种子", "根",
        "鸟", "鱼", "昆虫", "哺乳动物", "爬行动物", "两栖动物", "生态",
        "生物", "细胞", "基因", "细菌", "病毒", "微生物", "人体", "器官",
        "心脏", "肺", "血液", "肌肉", "骨骼", "大脑", "生命", "生长",
        "繁殖", "栖息地", "森林", "草原", "沙漠", "湿地", "海洋生物",
        "农作物", "害虫", "食肉", "食草", "物种", "进化", "适应环境",
    ),
    "earth": (
        "地质", "岩石", "矿物", "矿石", "山", "山脉", "峡谷", "河流",
        "湖泊", "冰川", "火山", "地震", "土壤", "地层", "化石", "岛屿",
        "海岸", "天气", "气候", "风", "雨", "雪", "暴风雪", "雷", "闪电",
        "云", "雾", "霜", "温度", "物理", "力", "光", "电", "磁", "能量",
        "原子", "分子", "化学", "元素", "宇宙", "太空", "行星", "恒星",
        "星系", "彗星", "轨道", "宇航员", "海洋", "潮汐", "水流",
    ),
    "art": (
        "艺术", "绘画", "画", "油画", "水彩", "雕塑", "雕像", "音乐",
        "乐器", "旋律", "节奏", "建筑", "建筑物", "教堂", "博物馆",
        "文学", "诗", "戏剧", "舞蹈", "电影", "摄影", "照片", "文化",
        "文物", "古董", "手工", "陶器", "瓷器", "纺织", "图案", "装饰",
        "风格", "艺术家", "画家", "音乐家", "作家", "剧院", "画廊",
        "卷轴", "书法", "园林", "宫殿", "城堡", "纪念碑",
    ),
}

CONTRAST_HINTS = (
    "茂盛", "枯萎", "empty", "空的", "占用", "占据", "复制品", "真正的",
    "落叶", "常绿", "休眠", "活跃", "透明", "不透明", "脆弱", "坚固",
    "贫瘠", "肥沃", "干旱", "湿润", "巨大", "微小", "粗糙", "光滑",
    "昂贵", "便宜", "拥挤", "空旷", "新建", "古老", "锋利", "迟钝",
)

# 高置信度具象/校园/学科视觉词。只有原始词库确实存在该词时才会输出，
# 因此不会凭教研记忆向词库补造词条。
VISUAL_SEEDS = {
    "campus": {
        "apartment", "dormitory", "dorm", "lodging", "accommodation", "balcony",
        "closet", "cabinet", "drawer", "furniture", "desk", "lamp", "blanket",
        "pillow", "kitchen", "refrigerator", "stove", "sink", "basement",
        "campus", "library", "laboratory", "lab", "lecture", "seminar", "tutor",
        "professor", "instructor", "student", "freshman", "sophomore",
        "scholarship", "tuition", "assignment", "essay", "paper", "exam",
        "quiz", "course", "curriculum", "credits", "diploma", "degree",
        "cafeteria", "restaurant", "menu", "recipe", "grocery", "bakery",
        "sandwich", "salad", "soup", "steak", "dessert", "beverage", "coffee",
        "tea", "juice", "cereal", "bread", "cheese", "butter", "yogurt",
        "subway", "bus", "train", "railway", "airport", "airline", "terminal",
        "passenger", "luggage", "baggage", "suitcase", "ticket", "fare",
        "commute", "bicycle", "motorcycle", "automobile", "vehicle", "truck",
        "traffic", "intersection", "sidewalk", "crosswalk", "parking",
        "hotel", "motel", "reservation", "reception", "clinic", "hospital",
        "pharmacy", "doctor", "nurse", "dentist", "patient", "treatment",
        "appointment", "schedule", "deadline", "calendar", "notification",
        "email", "mailbox", "parcel", "package", "printer", "laptop",
        "computer", "keyboard", "screen", "cellphone", "calculator",
        "part-time", "internship", "interview", "resume", "salary", "budget",
        "allowance", "currency", "coin", "cash", "receipt", "discount",
        "bargain", "customer", "clerk", "cashier", "shop", "store", "mall",
        "vacant", "occupy", "occupied", "available", "substitute", "replace",
        "fragile", "crush", "crash", "medal", "kennel", "kernel",
    },
    "nature": {
        "animal", "mammal", "bird", "fish", "insect", "reptile", "amphibian",
        "predator", "prey", "herbivore", "carnivore", "omnivore", "rodent",
        "primate", "whale", "dolphin", "shark", "salmon", "trout", "frog",
        "turtle", "lizard", "snake", "eagle", "hawk", "owl", "sparrow",
        "penguin", "ostrich", "bee", "butterfly", "moth", "ant", "beetle",
        "spider", "worm", "snail", "crab", "lobster", "coral", "plankton",
        "plant", "tree", "shrub", "grass", "flower", "leaf", "leaves", "root",
        "stem", "seed", "pollen", "fruit", "nut", "bark", "branch", "trunk",
        "forest", "rainforest", "jungle", "meadow", "prairie", "wetland",
        "swamp", "marsh", "desert", "habitat", "ecosystem", "species",
        "wildlife", "creature", "organism", "bacteria", "bacterium", "virus",
        "cell", "tissue", "organ", "heart", "lung", "brain", "muscle", "bone",
        "blood", "vessel", "nerve", "skin", "feather", "fur", "scale", "wing",
        "beak", "claw", "tail", "horn", "antler", "pouch", "gill", "fin",
        "bloom", "blossom", "sprout", "germinate", "pollinate", "reproduce",
        "breed", "migrate", "hibernate", "dormant", "deciduous", "evergreen",
        "lush", "shrivel", "wither", "thrive", "flourish", "adapt", "camouflage",
        "hover", "soar", "nest", "burrow", "den", "hive", "cocoon",
        "photosynthesis", "chlorophyll", "nutrition", "digest", "metabolism",
    },
    "earth": {
        "geology", "rock", "stone", "mineral", "crystal", "gem", "diamond",
        "gold", "silver", "copper", "iron", "coal", "limestone", "sandstone",
        "granite", "soil", "sand", "clay", "silt", "sediment", "fossil",
        "mountain", "hill", "valley", "canyon", "cliff", "cave", "cavern",
        "volcano", "volcanic", "lava", "magma", "earthquake", "glacier",
        "iceberg", "avalanche", "landslide", "island", "peninsula", "bay",
        "beach", "coast", "shore", "ocean", "sea", "river", "lake", "stream",
        "waterfall", "riverbed", "delta", "wetland", "groundwater", "tide",
        "current", "wave", "tsunami", "weather", "climate", "temperature",
        "rain", "snow", "sleet", "hail", "blizzard", "storm", "thunderstorm",
        "lightning", "thunder", "wind", "breeze", "gale", "cloud", "fog",
        "mist", "frost", "ice", "aurora", "rainbow", "sunrise", "sunset",
        "atmosphere", "oxygen", "nitrogen", "carbon", "dioxide", "ozone",
        "greenhouse", "pollution", "smog", "acid", "atom", "molecule",
        "electron", "proton", "neutron", "gravity", "force", "friction",
        "magnet", "magnetic", "electricity", "battery", "circuit", "lens",
        "mirror", "prism", "spectrum", "radiation", "heat", "energy",
        "planet", "star", "sun", "moon", "comet", "asteroid", "meteor",
        "galaxy", "universe", "orbit", "satellite", "spacecraft", "rocket",
        "astronaut", "telescope", "observatory", "eclipse", "mars", "jupiter",
    },
    "art": {
        "art", "artist", "painting", "painter", "drawing", "sketch", "portrait",
        "landscape", "watercolor", "oil", "canvas", "brush", "palette",
        "sculpture", "sculptor", "statue", "bust", "carving", "pottery",
        "ceramic", "vase", "porcelain", "artifact", "antique", "relic",
        "museum", "gallery", "exhibition", "exhibit", "collection", "replica",
        "original", "masterpiece", "frame", "scroll", "calligraphy", "mural",
        "fresco", "mosaic", "stained", "glass", "architecture", "architect",
        "building", "cathedral", "church", "chapel", "temple", "mosque",
        "palace", "castle", "fortress", "monument", "memorial", "pyramid",
        "tower", "bridge", "arch", "dome", "column", "pillar", "staircase",
        "balcony", "courtyard", "garden", "fountain", "museum", "theater",
        "theatre", "opera", "concert", "music", "musician", "instrument",
        "violin", "cello", "piano", "guitar", "flute", "trumpet", "drum",
        "harp", "melody", "rhythm", "tempo", "harmony", "symphony", "choir",
        "song", "dance", "ballet", "choreography", "drama", "actor", "actress",
        "film", "movie", "photography", "photograph", "camera", "literature",
        "poem", "poet", "novel", "story", "myth", "legend", "decorate",
        "ornament", "pattern", "design", "craft", "textile", "fabric",
        "tapestry", "costume", "mask", "jewelry", "crown", "medal",
    },
}


def clean_text(value: str) -> tuple[str, int]:
    """清理名人名言、换行与多余空白；返回 (清洗文本, 清理标记数)。"""
    text = str(value or "").replace("\u3000", " ").replace("\xa0", " ")
    text = re.sub(r"\\[nrt]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    removed = 0
    match = QUOTE_ATTRIBUTION_RE.search(text)
    if match:
        removed += 1
        prefix = text[: match.start()].strip()
        # 保留名言之前的原始例句；若同一句中混入英文长引语，则截到首个中文句号。
        sentences = list(re.finditer(r"[。！？!?]", prefix))
        if sentences:
            first_end = sentences[0].end()
            if first_end >= 6:
                prefix = prefix[:first_end]
        text = prefix
    # 残缺乱码、孤立私用区字符与控制字符。
    text = "".join(ch for ch in text if ord(ch) >= 32 and not 0xE000 <= ord(ch) <= 0xF8FF)
    text = re.sub(r"\s*//\s*", " ", text)
    text = re.sub(r"\s+([。！？；，,.!?;])", r"\1", text)
    return text.strip(" ;；,"), removed


def clean_meaning(value: str) -> str:
    text, _ = clean_text(value)
    # “搭 play to the gallery”是词库把搭配并入了释义，正式词表不重复保留。
    text = re.sub(r"\s+搭\s+[A-Za-z].*$", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ;；,")


def extract_synonyms(meaning: str) -> list[str]:
    found: list[str] = []
    for match in SYN_PAREN_RE.finditer(meaning):
        raw = match.group(1).strip(" .;,")
        parts = re.split(r"\s*[,，;；/]\s*", raw)
        for part in parts:
            word = re.sub(r"^(?:esp\.?|especially|also)\s+", "", part.strip(), flags=re.I)
            word = word.strip(" .")
            if not word or word.lower() in BAD_SYNONYMS:
                continue
            # 排除词性、复数说明、过长解释句与含中文的内容。
            if len(word) > 32 or re.search(r"[\u4e00-\u9fff]", word):
                continue
            if re.match(r"^(?:pl\.?|sb\.?|sth\.?|usu\.?|often)\b", word, re.I):
                continue
            if len(word.split()) > 4:
                continue
            if word.lower() not in {x.lower() for x in found}:
                found.append(word)
    return found[:4]


def parse_reference_heads(reference: str) -> list[str]:
    heads: list[str] = []
    for chunk in re.split(r"[;；]", reference):
        match = REF_HEAD_RE.match(chunk)
        if not match:
            continue
        head = match.group(1).strip()
        if head and re.search(r"[A-Za-z]", head):
            heads.append(head)
    return heads


DERIVATIONAL_SUFFIXES = (
    "ity", "tion", "sion", "ment", "ness", "ance", "ence", "ancy", "ency",
    "ous", "ive", "al", "ic", "ical", "ly", "er", "or", "ist", "ism",
    "ize", "ise", "ate", "ed", "ing", "able", "ible", "ful", "less",
)

# 任务指定或跨词条核验的高置信度配对；原始 reference 为空时也补入。
# 这些词只进入易混字段，不代表双方都是独立词头（例如 metal/crayon）。
CANONICAL_CONFUSABLES = {
    "kennel": ["kernel"],
    "kernel": ["kennel"],
    "canyon": ["crayon"],
    "crayon": ["canyon"],
    "crush": ["crash"],
    "crash": ["crush"],
    "medal": ["metal"],
    "metal": ["medal"],
}


def is_confusable(word: str, other: str) -> bool:
    a, b = word.lower(), other.lower()
    if a == b or len(b) < 3:
        return False
    # 排除 obvious derivations：lush -> lushness, vacant -> vacancy,
    # fragile -> fragility, occupy -> occupation。
    prefix_len = 0
    for ca, cb in zip(a, b):
        if ca != cb:
            break
        prefix_len += 1
    if prefix_len >= 4 and (
        b.endswith(DERIVATIONAL_SUFFIXES) or a.endswith(DERIVATIONAL_SUFFIXES)
    ):
        return False
    if len(a) >= 4 and b.startswith(a) and len(b) - len(a) >= 2:
        return False
    if len(b) >= 4 and a.startswith(b) and len(a) - len(b) >= 2:
        return False
    ratio = SequenceMatcher(None, a, b).ratio()
    if min(len(a), len(b)) <= 5:
        return ratio >= 0.72
    return ratio >= 0.62 and abs(len(a) - len(b)) <= 4


def extract_confusables(word: str, reference: str) -> list[str]:
    return [ref for ref in parse_reference_heads(reference) if is_confusable(word, ref)][:4]


def is_sensitive(word: str, meaning: str, reference: str) -> bool:
    return bool(SENSITIVE_RE.search(f" {word} {meaning} {reference} "))


def is_abstract(word: str, meaning: str) -> bool:
    if word.lower() in ABSTRACT_WORDS:
        return True
    if word.lower().endswith(("ism", "ology")) and not any(
        marker in meaning for marker in ("生物", "地质", "生态", "心理", "技术")
    ):
        return True
    if any(marker in meaning for marker in ABSTRACT_MARKERS):
        return not any(marker in meaning for marker in CONCRETE_MARKERS)
    return False


VISUAL_MEANING_MARKERS = (
    "公寓", "宿舍", "房间", "房屋", "住处", "家具", "橱", "柜", "桌", "椅",
    "床", "毯", "枕", "厨房", "冰箱", "炉", "水槽", "地下室", "阳台",
    "校园", "图书馆", "实验室", "教室", "论文", "证书", "文凭", "奖学金",
    "车站", "航站楼", "机场", "地铁", "火车", "汽车", "车辆", "卡车",
    "自行车", "船", "飞机", "行李", "手提箱", "包裹", "邮件", "信封",
    "电脑", "键盘", "屏幕", "打印机", "电话", "日历", "收据", "钞票",
    "硬币", "商品", "商店", "购物", "餐厅", "食堂", "食物", "食品",
    "饮料", "面包", "黄油", "奶酪", "汤", "沙拉", "牛排", "水果", "蔬菜",
    "医院", "诊所", "药", "病人", "牙医", "医生", "护士",
    "动物", "哺乳动物", "鸟", "鹰", "猫头鹰", "企鹅", "鱼", "鲨鱼", "海豚",
    "鲸", "鲑", "昆虫", "蛾", "蜜蜂", "蝴蝶", "蟹", "龟", "蜥蜴", "蛇",
    "植物", "树", "灌木", "草", "花", "花粉", "种子", "根", "茎", "叶",
    "树皮", "树枝", "森林", "丛林", "草原", "草地", "沼泽", "湿地",
    "栖息地", "巢", "洞", "蜂箱", "珊瑚", "浮游生物", "细胞", "器官",
    "心脏", "肌肉", "骨", "血", "鳍", "喙", "角", "鳞", "羽毛",
    "岩石", "矿石", "矿物", "水晶", "宝石", "铜", "金", "银", "煤",
    "土壤", "黏土", "沙", "沉积物", "化石", "山", "峡谷", "悬崖", "洞",
    "火山", "熔岩", "岩浆", "地震", "冰川", "冰山", "雪崩", "山崩",
    "岛", "半岛", "海滩", "海岸", "河", "溪流", "湖", "瀑布", "三角洲",
    "潮汐", "波浪", "暴风雪", "冰雹", "闪电", "雷", "风", "微风", "云",
    "雾", "霜", "极光", "彩虹", "行星", "恒星", "彗星", "小行星", "流星",
    "星系", "宇宙", "卫星", "航天器", "火箭", "宇航员", "望远镜",
    "画", "油画", "画布", "画笔", "肖像", "风景画", "壁画", "雕塑", "雕像",
    "胸像", "陶器", "瓷器", "花瓶", "古董", "文物", "遗物", "卷轴",
    "博物馆", "画廊", "展览", "复制品", "原作", "杰作", "框架", "马赛克",
    "建筑", "教堂", "寺庙", "宫殿", "城堡", "纪念碑", "金字塔", "拱门",
    "穹顶", "圆柱", "楼梯", "喷泉", "花园", "剧院", "音乐会", "乐器",
    "小提琴", "钢琴", "吉他", "长笛", "小号", "鼓", "旋律", "节奏",
    "面具", "服装", "纺织品", "布料", "图案", "装饰", "王冠", "首饰", "奖章",
    "易碎", "枯萎", "茂盛", "落叶", "常绿", "休眠", "空的", "占用", "占据",
)


def is_visual_candidate(word: str, meaning: str) -> bool:
    key = word.lower()
    if any(key in seeds for seeds in VISUAL_SEEDS.values()):
        return True
    return any(marker in meaning for marker in VISUAL_MEANING_MARKERS)


def classify(word: str, meaning: str) -> tuple[str, dict[str, int]]:
    scores: dict[str, int] = {}
    text = meaning
    key = word.lower()
    for scene, keywords in SCENE_KEYWORDS.items():
        score = 0
        for kw in keywords:
            # 单字中文词（如“力”“画”“风”）误报率高，不用于自动归类。
            if len(kw) >= 2 and kw in text:
                score += 2
        if key in VISUAL_SEEDS.get(scene, set()):
            score += 10
        scores[scene] = score
    best = max(scores, key=scores.get)
    return (best if scores[best] > 0 else ""), scores


def load_words(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        for key in ("words", "data", "vocabulary", "list"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    if not isinstance(data, list):
        raise ValueError(f"无法识别词库结构：{path}")
    return [x for x in data if isinstance(x, dict) and str(x.get("单词", "")).strip()]


def find_default_input() -> Path:
    candidates = [
        ROOT / "textbooks" / "toefl" / "toefl_vocabulary.json",
        ROOT / "textbooks" / "toefl_vocabulary.json",
        ROOT / "raw_materials" / "textbooks" / "toefl" / "toefl_vocabulary.json",
        ROOT / "raw_materials" / "textbooks" / "toefl_vocabulary.json",
        Path.home() / "Downloads" / "toefl_vocabulary.json",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "未找到 toefl_vocabulary.json，请用 --input 指定；已查找 textbooks/、"
        "raw_materials/textbooks/ 与 ~/Downloads/"
    )


def process(words: Iterable[dict[str, Any]]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    stats = Counter(total=0, duplicate=0, sensitive=0, abstract=0, unclassified=0,
                    quote_cleaned=0, synonyms=0, confusables=0)
    seen: set[str] = set()
    scenes: dict[str, list[dict[str, Any]]] = {key: [] for key in SCENE_FILES}

    for raw in words:
        stats["total"] += 1
        word = re.sub(r"\s+", " ", str(raw.get("单词", "")).strip())
        key = word.lower()
        if key in seen:
            stats["duplicate"] += 1
            continue
        seen.add(key)

        raw_meaning = str(raw.get("单词中文意思", ""))
        raw_ref = str(raw.get("参考词", ""))
        raw_example_zh = str(raw.get("例句中文含义", ""))
        example_zh, q1 = clean_text(raw_example_zh)
        reference, q2 = clean_text(raw_ref)
        stats["quote_cleaned"] += int(q1 + q2 > 0)
        if is_sensitive(word, raw_meaning, raw_ref):
            stats["sensitive"] += 1
            continue
        meaning = clean_meaning(raw_meaning)
        if not meaning:
            stats["abstract"] += 1
            continue
        if is_abstract(key, meaning):
            stats["abstract"] += 1
            continue
        if not is_visual_candidate(key, meaning):
            stats["non_visual"] = stats.get("non_visual", 0) + 1
            continue

        synonyms = extract_synonyms(meaning)
        confusables = extract_confusables(word, reference)
        for canonical in CANONICAL_CONFUSABLES.get(key, []):
            if canonical not in {x.lower() for x in confusables}:
                confusables.append(canonical)
        confusables = confusables[:4]
        stats["synonyms"] += bool(synonyms)
        stats["confusables"] += bool(confusables)

        scene, scores = classify(word, meaning)
        if not scene:
            stats["unclassified"] += 1
            continue

        item = {
            "word": word,
            "meaning": meaning,
            "synonyms": synonyms,
            "confusables": confusables,
            "scene": scene,
            "scene_scores": scores,
        }
        # 例句只在确实需要追溯时保留首句；默认精简输出不包含例句和记忆法。
        _ = example_zh
        scenes[scene].append(item)

        is_contrast = bool(confusables) or any(hint in meaning for hint in CONTRAST_HINTS)
        if is_contrast:
            pair = dict(item)
            pair["contrast_type"] = "confusable" if confusables else "state_or_antonym"
            scenes["visual"].append(pair)

    for items in scenes.values():
        items.sort(key=lambda x: x["word"].lower())
    return scenes, dict(stats)


def write_outputs(scenes: dict[str, list[dict[str, Any]]], out_dir: Path, source: Path,
                  stats: dict[str, int]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for scene, filename in SCENE_FILES.items():
        payload = {
            "scene": scene,
            "count": len(scenes[scene]),
            "items": scenes[scene],
        }
        (out_dir / filename).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    report = {
        "source": str(source),
        "stats": stats,
        "scene_counts": {key: len(value) for key, value in scenes.items()},
        "note": "中间候选集仍需按‘无文字图片可表达’人工复核；第 5 类可与前四类重复。",
    }
    (out_dir / "cleaning_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=None, help="原始 TOEFL JSON 路径")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    source = args.input.expanduser().resolve() if args.input else find_default_input()
    if not source.exists():
        parser.error(f"输入文件不存在：{source}")
    words = load_words(source)
    scenes, stats = process(words)
    write_outputs(scenes, args.output_dir.resolve(), source, stats)
    print(f"输入：{source}（{len(words)} 条）")
    print("过滤统计：" + "，".join(f"{k}={v}" for k, v in stats.items()))
    for scene, filename in SCENE_FILES.items():
        print(f"  {filename}: {len(scenes[scene])} 条")
    print(f"输出目录：{args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
