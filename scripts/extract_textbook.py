#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电子课本关键页提取脚本（人教版 PEP 小学英语）。

用法:
    python scripts/extract_textbook.py --pdf <PDF路径> --out <中间文本输出路径>

功能:
  1. 自动扫描全书，精准识别并提取关键页（避免把全书几十页杂乱图文全倾倒出来）:
       - 封面 / 版权 / 目录（Contents）/ 人物介绍页
       - Appendix 3  Words in each unit（单元词汇表）全部页面
       - Appendix 5  Useful expressions（常用表达法）全部页面
       - 各单元正文的 Let's talk / Let's learn / Start to read / Self-check 页面
  2. 双栏防串行：利用文本块坐标按 page_width/2 严格区分左右栏，
     先输出左栏（按 y 排序）再输出右栏，解决目录/词汇表/常用表达法等双栏串行。
  3. 水印清洗：过滤 人民教育出版社 / 民教育出版社 / 育出版社 等页眉页脚水印噪点，
     以及纯页码页脚。
  4. 纯扫描件兜底：若某页提取不到有效文字（纯图片 PDF），自动渲染为 PNG 存到
     输出同级的 _scanned_pages 目录并给出提示。

依赖: pymupdf (fitz)  ——  pip install pymupdf
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import pymupdf  # PyMuPDF
except ImportError:
    sys.stderr.write("缺少依赖：pymupdf。请先执行 pip install pymupdf\n")
    sys.exit(1)


# ---------------- 识别规则（可复用于三下～六下） ----------------
# 关键板块标签（用直引号 ’ 与弯引号 ' 都兼容；覆盖新版与老版 PEP）
SECTION_LABELS = [
    "Let's talk", "Let’s talk",
    "Let's learn", "Let’s learn",
    "Start to read",
    "Self-check",
    "Let's spell", "Let’s spell",
    "Read and write",
    "Story time",
    "Let's check", "Let’s check",
    "Let's do", "Let’s do",
]
# 水印 / 页眉页脚噪点（命中任一片段即丢弃整行）
WATERMARK_PATTERNS = [
    "人民教育出版社", "民教育出版社", "育出版社",
    "课程教材研究所", "英语课程教材研究开发中心",
    "YINGYU", "YIWU JIAOYU JIAOKESHU",
    "绿色印刷产品",
]
# 附录标识：兼容新版（有 "Appendix 3/5" 编号）与老版（无编号，直接是
# "Words in each unit" / "Useful expressions" 大标题或运行标题）。
APPENDIX_RE = re.compile(r"appendix\s*([35])\b", re.I)
WORDS_IN_UNIT_RE = re.compile(r"words\s+in\s+each\s+unit", re.I)
USEFUL_EXPR_RE = re.compile(r"useful\s+expressions", re.I)
# 封面/版权/目录/人物介绍 标识
CONTENTS_MARK = "contents"
COPYRIGHT_MARK = "义务教育教科书"
CHARACTER_NAMES = ["chen jie", "wu binbin", "mike black", "sarah miller",
                   "john baker", "miss white", "mr jones", "zoom", "zip"]
CHARACTER_CLUSTER = 4   # 同一页出现 >= 这么多主人公名 → 判定为人物介绍页
FRONT_MAX_PAGE = 8      # 封面/版权/前言都在书的前 8 页内，用于收紧避免误命中后记

# 纯页码页脚：整行只有 1~3 位数字（>=2 位，避免误删内容里的 "1" 等）
FOOTER_PAGE_NO = re.compile(r"^\s*\d{2,3}\s*$")


def _is_watermark_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    for pat in WATERMARK_PATTERNS:
        if pat in s:
            return True
    if FOOTER_PAGE_NO.match(s):
        return True
    return False


def _page_two_column_text(page) -> tuple[str, int]:
    """提取单页文本，按双栏坐标切分（左栏先、栏内按 y 排序），再清洗水印。

    返回 (cleaned_text, char_count_before_clean)。
    对单栏页同样安全：所有块都会落在左栏。
    """
    pw = page.rect.width
    mid = pw / 2.0
    blocks = page.get_text("blocks")  # (x0,y0,x1,y1,text,block_no,block_type)

    # 只保留文本块（block_type==0）；按 (栏, y) 排序，栏内再按 x 稳定
    items = []
    for x0, y0, x1, y1, text, _bno, btype in blocks:
        if btype != 0:
            continue
        center_x = (x0 + x1) / 2.0
        col = 0 if center_x < mid else 1
        items.append((col, round(y0, 1), round(x0, 1), text))
    items.sort(key=lambda t: (t[0], t[1], t[2]))

    raw_lines: list[str] = []
    for _col, _y, _x, text in items:
        for ln in text.splitlines():
            raw_lines.append(ln)

    raw_count = sum(len(l) for l in raw_lines)

    # 逐行清洗水印 / 页脚
    out: list[str] = []
    for ln in raw_lines:
        if _is_watermark_line(ln):
            continue
        out.append(ln.rstrip())

    return "\n".join(out).strip(), raw_count


def _classify_page(page, page_index: int) -> tuple[bool, list[str]]:
    """判断一页是否属于要提取的关键页，并返回命中的标签列表。

    page_index 从 0 开始（页码 = page_index + 1）。
    """
    text = page.get_text("text")
    low = text.lower()
    hits: list[str] = []

    # 附录词汇表 / 常用表达法：兼容新版（Appendix 3/5 编号）与老版（无编号，
    # 直接匹配 "Words in each unit" / "Useful expressions" 文本）。
    for m in APPENDIX_RE.finditer(low):
        if m.group(1) == "3":
            hits.append("Appendix 3 · Words in each unit")
        elif m.group(1) == "5":
            hits.append("Appendix 5 · Useful expressions")
    if WORDS_IN_UNIT_RE.search(low):
        hits.append("Words in each unit")
    if USEFUL_EXPR_RE.search(low):
        hits.append("Useful expressions")

    # 封面 / 版权 / 目录 / 人物介绍（收紧：避免把对话里的人名、后记误判）
    is_front = False
    if CONTENTS_MARK in low:
        is_front = True
    elif "后记" in text:
        is_front = False  # 明确是后记页，排除
    elif COPYRIGHT_MARK in text and page_index < FRONT_MAX_PAGE:
        is_front = True
    else:
        name_count = sum(1 for n in CHARACTER_NAMES if n in low)
        if name_count >= CHARACTER_CLUSTER and page_index < FRONT_MAX_PAGE:
            is_front = True
    if is_front:
        hits.append("Front matter (cover / copyright / contents / characters)")

    # 单元正文板块
    for label in SECTION_LABELS:
        if label.lower() in low:
            hits.append(label.replace("’", "'"))

    # 去重保序
    hits = list(dict.fromkeys(hits))
    return (len(hits) > 0), hits


def extract(pdf_path: Path, out_path: Path) -> int:
    if not pdf_path.exists():
        sys.stderr.write(f"PDF 不存在：{pdf_path}\n")
        return 2

    doc = pymupdf.open(pdf_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scanned_dir = out_path.parent / "_scanned_pages"
    scanned: list[Path] = []

    lines: list[str] = []
    lines.append(f"# 电子课本关键页提取 · {pdf_path.name}")
    lines.append(f"总页数：{doc.page_count}")
    lines.append("")

    kept = 0
    glossary_started = False
    mid = doc.page_count // 2  # 附录总在书的后半段
    for i in range(doc.page_count):
        page = doc[i]
        want, hits = _classify_page(page, i)
        # 附录延续页兜底：后半段首次命中真实词汇/表达法标记后，后续页强制
        # 抽取至书末，避免漏掉只有 "Appendix N" 页眉而无正文关键词的延续页。
        joined = " ".join(hits).lower()
        if not glossary_started and i >= mid and (
            "words in each unit" in joined or "useful expressions" in joined
        ):
            glossary_started = True
        if glossary_started and not want:
            want = True
            hits = ["Appendix (continued)"]
        if not want:
            continue
        kept += 1
        pno = i + 1
        text, raw_count = _page_two_column_text(page)

        # 纯扫描件兜底：清洗后几乎无文字 → 渲染为 PNG
        if len(text.strip()) < 30:
            scanned_dir.mkdir(parents=True, exist_ok=True)
            png = scanned_dir / f"page_{pno:03d}.png"
            pix = page.get_pixmap(dpi=200)
            pix.save(str(png))
            scanned.append(png)
            render_note = f"（该页提取文字不足，疑似纯扫描页，已渲染为 {png.name}）"
        else:
            render_note = ""

        lines.append("=" * 72)
        lines.append(f"## 第 {pno} 页  |  命中：{'; '.join(dict.fromkeys(hits))}  {render_note}")
        lines.append("=" * 72)
        lines.append(text)
        lines.append("")

    lines.append("")
    lines.append(f"--- 提取完成：命中关键页 {kept} / {doc.page_count} 页 ---")
    if scanned:
        lines.append(f"--- 纯扫描页已渲染 {len(scanned)} 张到 {scanned_dir} ---")
        for s in scanned:
            lines.append(f"    - {s.name}")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ 提取完成：{out_path}（命中 {kept}/{doc.page_count} 页）")
    if scanned:
        print(f"⚠ 纯扫描页 {len(scanned)} 张已渲染到：{scanned_dir}")
    return 0


# ======================================================================
# 高中模式（2019 人教版普通高中教科书）
# ======================================================================
# 与小学 PEP 的差异：
#   - 正文按 Unit 1~5（必修一另有 Welcome Unit）组织，每单元 12 页；
#   - 书末 Appendices: Notes → Grammar → Words and Expressions in Each Unit
#     → Vocabulary（总表，不抓）→ Irregular Verbs；
#   - 正文中段之后是整块 WORKBOOK（约 30 页），必须跳过；
#   - 部分 PDF 为纯图片扫描件，可用 macOS Vision 做本地 OCR 并缓存。

SENIOR_AD_RE = re.compile(
    r"小语预习|扫码关注|免费学习资源|扫码领取|关注公众号|二维码广告|"
    r"更多学习资源|微信公众号|扫码下载", re.I)
SENIOR_WORKBOOK_RE = re.compile(r"^\s*workbook\s*$", re.I | re.M)
SENIOR_APPENDICES_RE = re.compile(r"^\s*appendices?\s*$", re.I | re.M)
SENIOR_UNIT_RE = re.compile(
    r"\b(?:welcome\s*unit|unit|unlt|unt)\s*([1-5])?\b", re.I)
SENIOR_STRUCTURE_RE = re.compile(
    r"discover(?:ing)?\s+useful\s+structures?|useful\s+structures?|"
    r"grammar\s*(?:summary|appendix)?", re.I)
SENIOR_LISTEN_RE = re.compile(
    r"listening\s+and\s+(?:speaking|talking|discussion|writing)|"
    r"listening\s+and\s+talk|"
    r"\blisten\s+to\b[\s\S]{0,260}?\b(?:conversation|dialogue|talk|interview|"
    r"announcement|discussion|speech|report|news)\b", re.I)
SENIOR_SPEAKING_RE = re.compile(
    r"listening\s+and\s+(?:speaking|talking)|speaking\s+and\s+writing|"
    r"making\s+(?:conversations|predictions|reservations)|"
    r"giving\s+instructions|asking\s+for\s+(?:clarification|directions)", re.I)
SENIOR_WORDS_TITLE_RE = re.compile(r"words\s+and\s+expressions\s+in\s+each\s+unit", re.I)
SENIOR_VOCAB_RE = re.compile(r"^\s*vocabulary\s*$", re.I | re.M)
SENIOR_GRAMMAR_TITLE_RE = re.compile(r"^\s*grammar\b", re.I | re.M)
SENIOR_NOTES_TITLE_RE = re.compile(r"^\s*notes\s*$", re.I | re.M)

# 高中额外水印 / 页眉页脚
SENIOR_WATERMARK_PATTERNS = [
    "普通高中教科书", "人民教育出版社", "课程教材研究所",
    "英语课程教材研究开发中心", "绿色印刷产品",
]


def _senior_clean_lines(text: str) -> str:
    """逐行清理高中页的水印/纯页码；保留 Appendices / Unit 等结构标题。"""
    out: list[str] = []
    for raw in text.splitlines():
        s = raw.rstrip()
        stripped = s.strip()
        if not stripped:
            continue
        if any(pat in stripped for pat in SENIOR_WATERMARK_PATTERNS):
            continue
        if FOOTER_PAGE_NO.match(stripped):
            continue
        out.append(s)
    return "\n".join(out).strip()


def _effective_text_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text or ""))


class _SeniorTextProvider:
    """原生文本 + 按需 Vision OCR（逐页缓存）。"""

    def __init__(self, doc, pdf_path: Path, out_path: Path, ocr_mode: str, dpi: int,
                 column_mode: str = "legacy"):
        self.doc = doc
        self.pdf_path = pdf_path
        self.ocr_mode = ocr_mode
        self.dpi = dpi
        self.column_mode = column_mode
        self.cache_dir = out_path.parent / "_ocr" / pdf_path.stem
        self._mem: dict[int, str] = {}
        self.ocr_pages: set[int] = set()
        self.failed_ocr: list[int] = []
        self._binary: Path | None = None

    def native(self, i: int) -> str:
        return self.doc[i].get_text("text") or ""

    def native_center_columns(self, i: int) -> str:
        """初中双栏页：按文本块中心是否越过 page_width/2 分左右栏。"""
        page = self.doc[i]
        mid_x = page.rect.width / 2.0
        columns: dict[int, list[tuple[float, float, str]]] = {0: [], 1: []}
        for block in page.get_text("blocks") or []:
            if len(block) < 5:
                continue
            x0, y0, x1, _y1, value = block[:5]
            value = (value or "").strip()
            if not value:
                continue
            col = 0 if (x0 + x1) / 2.0 < mid_x else 1
            columns[col].append((y0, x0, value))
        out: list[str] = []
        for col in (0, 1):
            for _y, _x, value in sorted(columns[col], key=lambda b: (b[0], b[1])):
                out.append(value)
        return "\n".join(out)

    def get(self, i: int) -> str:
        if i in self._mem:
            return self._mem[i]
        native = self.native(i)
        text = (self.native_center_columns(i)
                if self.column_mode == "center" and _effective_text_len(native) >= 40
                else native)
        if _effective_text_len(text) < 40 and self.ocr_mode != "off":
            cached = self._read_cache(i)
            if cached is not None:
                text = cached
                self.ocr_pages.add(i)
        self._mem[i] = text
        return text

    def _cache_file(self, i: int) -> Path:
        return self.cache_dir / f"page_{i + 1:03d}.txt"

    def _read_cache(self, i: int) -> str | None:
        f = self._cache_file(i)
        if f.exists():
            return f.read_text(encoding="utf-8")
        return None

    def _ensure_binary(self) -> Path | None:
        if self._binary:
            return self._binary
        env_bin = os.environ.get("VISION_OCR_BIN")
        candidates = [Path(env_bin)] if env_bin else []
        candidates += [Path("/tmp/vision_pdf_ocr"),
                       Path(__file__).resolve().parent / "vision_ocr_helper"]
        for c in candidates:
            if c.exists() and os.access(c, os.X_OK):
                self._binary = c
                return c
        if sys.platform != "darwin":
            return None
        helper = Path(__file__).resolve().parent / "vision_ocr_helper.swift"
        target = Path("/tmp/vision_pdf_ocr")
        if helper.exists():
            try:
                print("  [OCR] 首次使用，编译 macOS Vision OCR 辅助工具 ...")
                subprocess.run(["swiftc", "-O", str(helper), "-o", str(target)],
                               check=True, capture_output=True, timeout=240)
                self._binary = target
                return target
            except Exception as exc:  # noqa: BLE001
                print(f"  [WARN] Vision OCR 编译失败：{exc}")
        return None

    def preload_ocr(self, lo: int, hi: int) -> None:
        """对 [lo, hi]（0-based，含端点）内无文字层的页批量 OCR 并缓存。"""
        if self.ocr_mode == "off" or lo > hi:
            return
        lo, hi = max(0, lo), min(self.doc.page_count - 1, hi)
        missing: list[int] = []
        for i in range(lo, hi + 1):
            if _effective_text_len(self.native(i)) >= 40:
                continue
            if self._read_cache(i) is not None:
                self.ocr_pages.add(i)
                self._mem.pop(i, None)
                continue
            missing.append(i)
        if not missing:
            return
        binary = self._ensure_binary()
        if binary is None:
            self.failed_ocr.extend(missing)
            return
        # 连续页分组，减少进程启动开销
        groups: list[tuple[int, int]] = []
        start = prev = missing[0]
        for i in missing[1:]:
            if i == prev + 1:
                prev = i
            else:
                groups.append((start, prev))
                start = prev = i
        groups.append((start, prev))

        for gstart, gend in groups:
            print(f"  [OCR] 识别 PDF 第 {gstart + 1}~{gend + 1} 页 ...")
            try:
                cmd = [str(binary), str(self.pdf_path), str(gstart + 1),
                       str(gend + 1), str(self.dpi)]
                if self.column_mode == "center":
                    cmd.append("center-columns")
                proc = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=900)
            except Exception as exc:  # noqa: BLE001
                print(f"  [WARN] OCR 调用失败（p{gstart + 1}~{gend + 1}）：{exc}")
                self.failed_ocr.extend(range(gstart, gend + 1))
                continue
            if proc.returncode != 0:
                print(f"  [WARN] OCR 返回非 0：{proc.stderr[-300:]}")
            chunks = re.split(r"<<<PAGE\s+(\d+)>>>", proc.stdout or "")
            # chunks: [pre, pno, text, pno, text, ...]
            got: set[int] = set()
            for j in range(1, len(chunks) - 1, 2):
                try:
                    pno = int(chunks[j]) - 1
                except ValueError:
                    continue
                txt = chunks[j + 1].strip()
                # 空白页也写空缓存，避免重复 OCR；只有完全没有页标记
                # （OCR 进程异常）才算失败。
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                self._cache_file(pno).write_text(txt, encoding="utf-8")
                self._mem.pop(pno, None)
                if txt:
                    self.ocr_pages.add(pno)
                got.add(pno)
            for i in range(gstart, gend + 1):
                if i not in got:
                    self.failed_ocr.append(i)

    def is_probably_scanned(self) -> bool:
        n = self.doc.page_count
        sample = sorted({4, 5, n // 4, n // 2, (3 * n) // 4, n - 8})
        lows = 0
        total = 0
        for i in sample:
            if 0 <= i < n:
                total += 1
                if _effective_text_len(self.native(i)) < 40:
                    lows += 1
        return total > 0 and lows / total >= 0.8


def _parse_printed_page_refs(front_text: str) -> dict[str, int]:
    """从目录页解析 Appendices / WORKBOOK 的印刷页码。

    扫描版 OCR 常把“标签列”和“页码列”分成两块，因此除了正则直配，
    还按 Appendices 后 p.N 的出现顺序映射：Notes, Grammar, Words, Vocabulary...
    """
    refs: dict[str, int] = {}
    flat = re.sub(r"[ \t]+", " ", front_text)

    def direct(label: str, key: str) -> None:
        m = re.search(label + r"[\s\S]{0,100}?p\.\s*(\d{1,3})", flat, re.I)
        if m:
            refs[key] = int(m.group(1))

    direct(r"grammar", "grammar")
    direct(r"words\s+and\s+expressions\s+in\s+each\s+unit", "words")
    direct(r"vocabulary", "vocabulary")
    direct(r"notes", "notes")

    app_idx = flat.lower().rfind("appendices")
    if app_idx >= 0:
        tail = flat[app_idx:]
        nums = [int(x) for x in re.findall(r"p\.\s*(\d{1,3})", tail, re.I)]
        # OCR 可能把 98 识别成 101。Appendices 各节页码严格递增，
        # 因此求最长递增子序列（允许相邻节相差 0~12 页），过滤误读值。
        seq: list[int] = []
        for n in nums:
            if not seq:
                seq.append(n)
            elif n > seq[-1] and n - seq[-1] <= 12:
                seq.append(n)
        if len(seq) >= 4:
            refs["notes"], refs["grammar"] = seq[0], seq[1]
            refs["words"], refs["vocabulary"] = seq[2], seq[3]

    # WORKBOOK 起始页：取最后一个 WORKBOOK 之后的 Unit 1 p.N
    wb_idx = flat.lower().rfind("workbook")
    if wb_idx >= 0:
        wb_tail = flat[wb_idx:wb_idx + 600]
        m = re.search(r"unit\s*1[\s\S]{0,40}?p\.\s*(\d{1,3})", wb_tail, re.I)
        if m:
            refs["workbook"] = int(m.group(1))
    return refs


def _detect_senior_offset(provider: _SeniorTextProvider, search_hi: int = 12) -> int:
    """找到印刷第 1 页对应的 PDF 0-based 下标（正文前通常有 6 页）。"""
    for i in range(4, min(search_hi, provider.doc.page_count)):
        t = provider.get(i)
        low = t.lower()
        if ("welcome unit" in low or re.search(r"\bunit\s*1\b", low)) and \
                "contents" not in low and "workbook" not in low:
            # 单元首页通常文字不多；排除单元中间页
            if _effective_text_len(t) < 900:
                return i
    return 6


def _detect_current_unit(text: str) -> str:
    m = re.search(r"\bwelcome\s*unit\b", text, re.I)
    if m:
        return "WELCOME UNIT"
    matches = re.findall(r"\b(?:unit|unlt|unt)\s*([1-5])\b", text, re.I)
    if matches:
        return f"UNIT {matches[0]}"
    return ""


def _senior_page_hits(text: str, in_workbook: bool, in_appendix_words: bool,
                      in_grammar: bool) -> list[str]:
    if SENIOR_AD_RE.search(text):
        return []
    hits: list[str] = []
    if in_workbook:
        return []
    if in_appendix_words:
        hits.append("Words and Expressions in Each Unit（分单元词汇表）")
        return hits
    if in_grammar:
        hits.append("Grammar（语法汇总）")
        return hits
    if SENIOR_STRUCTURE_RE.search(text):
        hits.append("Discovering Useful Structures / Grammar")
    if SENIOR_LISTEN_RE.search(text):
        hits.append("Listening and Speaking / Talking（听力与口语功能）")
    elif SENIOR_SPEAKING_RE.search(text):
        hits.append("Speaking（口语功能表达）")
    return hits


def extract_senior(pdf_path: Path, out_path: Path, ocr_mode: str = "auto",
                   dpi: int = 220) -> int:
    if not pdf_path.exists():
        sys.stderr.write(f"PDF 不存在：{pdf_path}\n")
        return 2

    doc = pymupdf.open(pdf_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    provider = _SeniorTextProvider(doc, pdf_path, out_path, ocr_mode, dpi)
    scanned = provider.is_probably_scanned()

    lines: list[str] = [
        f"# 高中英语关键页提取 · {pdf_path.name}",
        f"总页数：{doc.page_count}",
        f"识别模式：senior；整册疑似扫描件：{'是（Vision OCR）' if scanned else '否（原生文字层）'}",
        "",
    ]

    # 1) 前 8 页：封面 / 前言 / CONTENTS / 目录附录页码
    provider.preload_ocr(0, min(7, doc.page_count - 1))
    front_end = min(6, doc.page_count)  # PDF 1~6 页
    front_text = "\n".join(provider.get(i) for i in range(front_end))
    refs = _parse_printed_page_refs(front_text)
    offset = _detect_senior_offset(provider)
    lines.append(f"印刷页→PDF 页偏移：+{offset}（印刷 p.1 ≈ PDF p.{offset + 1}）")
    lines.append(f"目录解析到的印刷页码：{refs}")
    lines.append("")

    def pdf_i(printed: int) -> int:
        return offset + max(1, printed) - 1

    # 2) 计算需要 OCR / 扫描的范围（正文主线 + Grammar + 分单元词汇表）
    notes_p = refs.get("notes", 96)
    # 2019 高中教材主线固定：无 Welcome Unit 为 p.1~60（每单元 12 页），
    # 必修一含 Welcome Unit 为 p.1~70；WORKBOOK 从 p.61 / p.71 起。
    # 目录 OCR 可能把 WELCOME 与 UNIT 拆成两行，因此也信任解析到的 workbook 页码。
    has_welcome = bool(re.search(r"welcome[\s\S]{0,20}?unit", front_text, re.I))
    wb_p = refs.get("workbook") or (71 if has_welcome else 61)
    if wb_p < 30:  # OCR 把 61 识别成 6 等异常值时回退固定结构
        wb_p = 71 if has_welcome else 61
    main_end_p = wb_p - 1
    grammar_p = refs.get("grammar", notes_p + 7)
    words_p = refs.get("words", grammar_p + 4)
    vocab_p = refs.get("vocabulary", words_p + 7)

    body_lo, body_hi = pdf_i(1), pdf_i(main_end_p)

    # 附录边界以“页面真实标题”为准（目录 OCR 可能漏读/误读页码）。
    search_lo = pdf_i(max(notes_p, grammar_p - 8))
    search_hi = min(doc.page_count - 1, pdf_i(vocab_p) + 6)
    provider.preload_ocr(search_lo, search_hi)

    def _is_words_title(t: str) -> bool:
        low = t.lower()
        if not SENIOR_WORDS_TITLE_RE.search(low):
            return False
        return ("各单元生词" in t or "黑体" in t or "课标词" in t
                or re.search(r"(?i)welcome\s*unit|unit\s*1", t))

    def _is_vocab_title(t: str) -> bool:
        if not re.search(r"(?i)\bvocabulary\b", t):
            return False
        return ("词汇表" in t or "黑体" in t or
                bool(re.search(r"(?mi)^\s*vocabulary\s*$", t)))

    words_idx = next((i for i in range(search_lo, search_hi + 1)
                      if _is_words_title(provider.get(i))), None)
    if words_idx is None:
        words_idx = pdf_i(words_p)
    vocab_idx = next((i for i in range(words_idx + 1, search_hi + 1)
                      if _is_vocab_title(provider.get(i))), None)
    if vocab_idx is None:
        vocab_idx = pdf_i(vocab_p)
    grammar_idx = next((i for i in range(search_lo, words_idx)
                        if re.search(r"(?im)grammar\s*语法|^\s*grammar\s*$",
                                     provider.get(i))), None)
    if grammar_idx is None:
        grammar_idx = pdf_i(grammar_p)

    gram_lo, gram_hi = grammar_idx, words_idx - 1
    words_lo, words_hi = words_idx, vocab_idx - 1
    print(f"  附录定位（PDF 页）：Grammar p{grammar_idx + 1} 起，"
          f"分单元词汇 p{words_idx + 1} 起，Vocabulary 总表 p{vocab_idx + 1} 起")

    for lo, hi in ((body_lo, body_hi), (words_lo, words_hi)):
        provider.preload_ocr(lo, hi)
    provider.preload_ocr(gram_lo, gram_hi)

    # 3) 输出前言 / 目录
    kept = 0
    for i in range(front_end):
        text = _senior_clean_lines(provider.get(i))
        if not text or SENIOR_AD_RE.search(text):
            continue
        kept += 1
        lines += ["=" * 72, f"## PDF 第 {i + 1} 页 | 封面 / 前言 / CONTENTS",
                  "=" * 72, text, ""]

    # 4) 正文关键页（跳过 WORKBOOK 整块）
    current_unit = ""
    for i in range(body_lo, min(body_hi, doc.page_count - 1) + 1):
        text_raw = provider.get(i)
        if not text_raw.strip():
            continue
        u = _detect_current_unit(text_raw)
        if u:
            current_unit = u
        low = text_raw.lower()
        # 双保险：一旦进入 WORKBOOK 运行页，直接跳过；APPENDICES 不属于正文范围。
        in_workbook = bool(SENIOR_WORKBOOK_RE.search(text_raw)) or (
            "workbook" in low and i > body_lo + 20 and "contents" not in low)
        hits = _senior_page_hits(text_raw, in_workbook, False, False)
        if not hits:
            continue
        text = _senior_clean_lines(text_raw)
        if _effective_text_len(text) < 20:
            continue
        kept += 1
        lines += ["=" * 72,
                  f"## PDF 第 {i + 1} 页（约印刷 p.{i - offset + 1}） | "
                  f"{current_unit or '单元页'} | {'; '.join(hits)}",
                  "=" * 72, text, ""]

    # 5) Grammar 附录（整段）
    for i in range(max(0, gram_lo), min(gram_hi, doc.page_count - 1) + 1):
        text = _senior_clean_lines(provider.get(i))
        if not text:
            continue
        kept += 1
        lines += ["=" * 72,
                  f"## PDF 第 {i + 1} 页（约印刷 p.{i - offset + 1}） | Grammar 语法汇总",
                  "=" * 72, text, ""]

    # 6) Words and Expressions in Each Unit（直到 Vocabulary 总表之前）
    for i in range(max(0, words_lo), min(words_hi, doc.page_count - 1) + 1):
        text_raw = provider.get(i)
        if not text_raw.strip():
            continue
        u = _detect_current_unit(text_raw)
        if u:
            current_unit = u
        text = _senior_clean_lines(text_raw)
        if not text:
            continue
        kept += 1
        lines += ["=" * 72,
                  f"## PDF 第 {i + 1} 页（约印刷 p.{i - offset + 1}） | "
                  f"Words and Expressions in Each Unit | {u or current_unit}",
                  "=" * 72, text, ""]

    lines.append("")
    lines.append(f"--- 高中提取完成：输出关键页 {kept} / {doc.page_count} 页 ---")
    lines.append(f"--- 已跳过 WORKBOOK（约印刷 p.{wb_p}~{notes_p - 1}）与 Vocabulary 总表（p.{vocab_p} 起）---")
    if provider.ocr_pages:
        lines.append(f"--- Vision OCR 页：{len(provider.ocr_pages)} 页，缓存于 {provider.cache_dir} ---")
    if provider.failed_ocr:
        uniq = sorted(set(provider.failed_ocr))
        warn = "、".join(str(i + 1) for i in uniq[:30])
        lines.append(f"--- ⚠ 以下页面无有效文字层且 OCR 失败（PDF 页码）：{warn} ---")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ 高中提取完成：{out_path}（关键页 {kept}/{doc.page_count}；扫描册={scanned}）")
    print(f"  附录页码：{refs}；正文主线约印刷 p.1~{main_end_p}；词汇表 p.{words_p}~{vocab_p - 1}")
    if provider.ocr_pages:
        print(f"  OCR：{len(provider.ocr_pages)} 页（缓存 {provider.cache_dir}）")
    if provider.failed_ocr:
        print(f"\033[31m⚠ {len(set(provider.failed_ocr))} 页无文字层且 OCR 失败，"
              f"详见输出末尾；这些词条/页面严禁凭记忆补写。\033[0m")
    return 0


# ======================================================================
# 初中模式（人教版 2012 审定版 Go for it!）
# ======================================================================
# 五册 PDF 可能是纯扫描件，因此复用高中模式的 Vision OCR  provider/cache。
# 只输出教研需要的前言目录、Grammar Focus / Self Check、Tapescripts、
# Pronunciation、Grammar 附录和 Words and Expressions in Each Unit。
# Notes on the Text、Vocabulary Index、Name List 与二维码广告整块跳过。

MIDDLE_AD_RE = re.compile(
    r"小语预习|扫码关注|免费学习资源|扫码领取|关注公众号|二维码广告|"
    r"更多学习资源|微信公众号|扫码下载|教材配套资源|免费直接领取", re.I)
# 附录标题必须位于行首（允许扫描页眉常见的圆点/星号），避免把目录页、
# 正文中的 “pronunciation” 单词或词汇表词条误判为章节起点。
_HEAD = r"^\s*[•·.*\s]*"
MIDDLE_NOTES_RE = re.compile(_HEAD + r"notes\s+on\s+the\s+text\b", re.I | re.M)
MIDDLE_TAPES_RE = re.compile(_HEAD + r"tapescripts?\b", re.I | re.M)
MIDDLE_PRON_RE = re.compile(
    _HEAD + r"pronunciation(?:\s*[•·.*]*\s*$|\s*[•·.*]*\s*/?\s*"
    r"(?:starter\s+)?unit\s+[1-9])", re.I | re.M)
MIDDLE_WORDS_RE = re.compile(
    _HEAD + r"words\s+and\s+expressions\s+in\s+each\s+unit\b", re.I | re.M)
MIDDLE_VOCAB_INDEX_RE = re.compile(_HEAD + r"vocabulary\s+index\b", re.I | re.M)
MIDDLE_NAME_LIST_RE = re.compile(_HEAD + r"name\s+list\b", re.I | re.M)
MIDDLE_GRAMMAR_FOCUS_RE = re.compile(r"grammar\s+focus", re.I)
MIDDLE_SELF_CHECK_RE = re.compile(r"self\s*-?\s*check", re.I)
MIDDLE_LANGUAGE_GOALS_RE = re.compile(r"language\s+goals?", re.I)
MIDDLE_UNIT_RE = re.compile(
    r"\b(?:starter\s+unit|unit)\s*([1-9]|1[0-4])?\b", re.I)
MIDDLE_FRONT_PAGES = 12
MIDDLE_APPENDIX_SEARCH_MIN_PAGE = 20
MIDDLE_MIN_TEXT = 40


def _middle_clean_lines(text: str) -> str:
    """清理初中页页眉页脚、水印、广告句和纯页码，不改动正文顺序。"""
    out: list[str] = []
    for raw in text.splitlines():
        s = raw.rstrip()
        stripped = s.strip()
        if not stripped:
            continue
        if MIDDLE_AD_RE.search(stripped):
            continue
        if any(pat in stripped for pat in SENIOR_WATERMARK_PATTERNS):
            continue
        if FOOTER_PAGE_NO.match(stripped):
            continue
        # 跨页重复的附录页眉；不匹配 Grammar Focus / Unit 标题等正文结构。
        if re.fullmatch(
                r"[•·.*\s]*(?:notes\s+on\s+the\s+text|tapescripts?|pronunciation|"
                r"grammar|words\s+and\s+expressions\s+in\s+each\s+unit|"
                r"vocabulary\s+index|name\s+list|irregular\s+verbs)[•·.*\s]*",
                stripped, re.I):
            continue
        # 常见扫描页页眉：只含书名/单元名的短行保留 Unit 标题，其他剔除。
        if re.fullmatch(r"Go\s+for\s+it!?", stripped, re.I):
            continue
        out.append(s)
    return "\n".join(out).strip()


def _middle_unit(text: str) -> str:
    m = re.search(r"\bstarter\s+unit\s*([1-3])?\b", text, re.I)
    if m:
        return f"Starter Unit {m.group(1) or ''}".strip()
    m = re.search(r"\bunit\s*(1[0-4]|[1-9])\b", text, re.I)
    return f"Unit {m.group(1)}" if m else ""


def _first_title_page(texts: list[str], pattern: re.Pattern,
                      lo: int, hi: int) -> int | None:
    for i in range(max(0, lo), min(len(texts), hi + 1)):
        text = texts[i] or ""
        # 五册的封面、前言和跨页 Contents 均在前 20 页；目录会列出全部
        # 附录名称，因此前 20 页不能作为任何书末章节的起点。
        if i < MIDDLE_APPENDIX_SEARCH_MIN_PAGE:
            continue
        if pattern.search(text):
            return i
    return None


def _looks_like_first_vocab_page(text: str) -> bool:
    """识别没有稳定页眉的词汇表首页：Unit 1/Starter 1 + 密集音标。"""
    if not re.search(r"\b(?:starter\s+unit\s*1|unit\s*1)\b", text, re.I):
        return False
    return text.count("/") >= 8 and bool(re.search(r"\bp\.\s*\d+", text, re.I))


def extract_middle(pdf_path: Path, out_path: Path, ocr_mode: str = "auto",
                   dpi: int = 220) -> int:
    if not pdf_path.exists():
        sys.stderr.write(f"PDF 不存在：{pdf_path}\n")
        return 2

    doc = pymupdf.open(pdf_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    provider = _SeniorTextProvider(doc, pdf_path, out_path, ocr_mode, dpi,
                                   column_mode="center")
    scanned = provider.is_probably_scanned()

    # 初中教材的附录边界以真实标题为准。整册先 OCR 并逐页缓存，避免因目录
    # 页码识别错误而漏抓词汇表；最终输出时仍严格跳过 Notes/Index/Name List。
    provider.preload_ocr(0, doc.page_count - 1)
    texts = [provider.get(i) or "" for i in range(doc.page_count)]
    front_end = min(MIDDLE_FRONT_PAGES, doc.page_count)

    notes_i = _first_title_page(texts, MIDDLE_NOTES_RE, front_end, doc.page_count - 1)
    tapes_lo = notes_i if notes_i is not None else front_end
    tapes_i = _first_title_page(texts, MIDDLE_TAPES_RE, tapes_lo, doc.page_count - 1)
    pron_i = _first_title_page(texts, MIDDLE_PRON_RE,
                               tapes_i if tapes_i is not None else tapes_lo,
                               doc.page_count - 1)
    # 词汇表一定在 Tapescripts / Pronunciation 之后。从附录区间查找，
    # 避免 Contents 或正文单元标题中的同名提示造成误定位。
    words_lo = next((x for x in (pron_i, tapes_i, notes_i)
                     if x is not None), front_end)
    words_i = _first_title_page(texts, MIDDLE_WORDS_RE, words_lo, doc.page_count - 1)
    if words_i is None:
        # 八上等扫描件的词汇首页页眉可能未被 OCR 成完整标题。
        search_lo = max(words_lo, int(doc.page_count * 0.75))
        for i in range(search_lo, doc.page_count):
            if _looks_like_first_vocab_page(texts[i]):
                words_i = i
                break
    elif words_i > 0 and _looks_like_first_vocab_page(texts[words_i - 1]):
        words_i -= 1
    vocab_i = _first_title_page(texts, MIDDLE_VOCAB_INDEX_RE,
                               words_i if words_i is not None else words_lo,
                               doc.page_count - 1)
    names_i = _first_title_page(texts, MIDDLE_NAME_LIST_RE,
                               vocab_i if vocab_i is not None else words_lo,
                               doc.page_count - 1)

    # Grammar 附录位于 Pronunciation 与分单元词汇表之间；只在该区间匹配，
    # 避免把正文中的 Grammar Focus 当成书末 Grammar 总附录。
    grammar_i = None
    grammar_lo = next((x for x in (pron_i, tapes_i) if x is not None), front_end)
    grammar_hi = (words_i - 1) if words_i is not None else doc.page_count - 1
    for i in range(grammar_lo, grammar_hi + 1):
        if re.search(r"(?im)^\s*grammar\s*$", texts[i]):
            grammar_i = i
            break

    # 正文范围：front_end 到 Notes/Tapescripts 之前。
    body_hi = next((x - 1 for x in (notes_i, tapes_i) if x is not None),
                   (grammar_i or words_i or doc.page_count) - 1)
    body_hi = min(body_hi, doc.page_count - 1)

    lines: list[str] = [
        f"# 人教版 Go for it! 初中英语关键页提取 · {pdf_path.name}",
        f"总页数：{doc.page_count}",
        f"识别模式：middle；整册疑似扫描件：{'是' if scanned else '否'}",
        "说明：Tapescripts 仅供内部提炼干扰项与节奏，正式出题必须原创改写。",
        "",
        "章节定位（以下均为从 1 开始的 PDF 页码）："
        f"Notes={None if notes_i is None else notes_i + 1}, "
        f"Tapescripts={None if tapes_i is None else tapes_i + 1}, "
        f"Pronunciation={None if pron_i is None else pron_i + 1}, "
        f"Grammar={None if grammar_i is None else grammar_i + 1}, "
        f"Words={None if words_i is None else words_i + 1}, "
        f"Vocabulary Index={None if vocab_i is None else vocab_i + 1}, "
        f"Name List={None if names_i is None else names_i + 1}",
        "",
    ]

    kept = 0
    current_unit = ""
    low_text_pages: list[tuple[int, str]] = []

    def emit(i: int, section: str, text: str | None = None) -> None:
        nonlocal kept
        raw = texts[i] if text is None else text
        cleaned = _middle_clean_lines(raw)
        if MIDDLE_AD_RE.search(raw) and _effective_text_len(cleaned) < 120:
            return
        if _effective_text_len(cleaned) < 20:
            return
        kept += 1
        lines.extend([
            "=" * 72,
            f"## PDF 第 {i + 1} 页 | {current_unit or 'Front / Appendix'} | {section}",
            "=" * 72,
            cleaned,
            "",
        ])

    # 1) 封面、前言、Contents（广告插页跳过）
    for i in range(front_end):
        if MIDDLE_AD_RE.search(texts[i]) and "contents" not in texts[i].lower():
            continue
        emit(i, "封面 / 前言 / Contents")

    # 2) 各单元首页 Language Goals、Grammar Focus、Self Check
    for i in range(front_end, body_hi + 1):
        raw = texts[i]
        u = _middle_unit(raw)
        if u and (MIDDLE_LANGUAGE_GOALS_RE.search(raw) or
                  re.search(r"(?im)^\s*unit\s*(?:[1-9]|1[0-4])\s*$", raw)):
            current_unit = u
        hits: list[str] = []
        if MIDDLE_GRAMMAR_FOCUS_RE.search(raw):
            hits.append("Grammar Focus")
        if MIDDLE_SELF_CHECK_RE.search(raw):
            hits.append("Self Check")
        if MIDDLE_LANGUAGE_GOALS_RE.search(raw) and u:
            hits.append(f"Unit opening · {u} · Topics / Functions / Structures")
        if not hits:
            continue
        emit(i, " / ".join(hits))

    def emit_range(lo: int | None, hi: int | None, section: str,
                   stop: int | None = None) -> None:
        nonlocal current_unit
        if lo is None:
            return
        if hi is None:
            hi = (stop - 1) if stop is not None else doc.page_count - 1
        hi = min(hi, doc.page_count - 1)
        for i in range(lo, hi + 1):
            # 双保险：遇到下一大节标题即停止。
            if stop is not None and i >= stop:
                break
            u = _middle_unit(texts[i])
            if u:
                current_unit = u
            emit(i, section)
            if _effective_text_len(texts[i]) < MIDDLE_MIN_TEXT:
                low_text_pages.append((i + 1, section))

    # 3) Tapescripts（整段）与 Pronunciation（连读等语音要点）
    emit_range(tapes_i, (pron_i - 1) if pron_i is not None else None,
               "Tapescripts（内部教研用，禁止照搬原句）",
               stop=pron_i)
    emit_range(pron_i, (grammar_i - 1) if grammar_i is not None else
               ((words_i - 1) if words_i is not None else None),
               "Pronunciation / Liaison", stop=grammar_i or words_i)

    # 4) Grammar 附录（若存在）
    emit_range(grammar_i, (words_i - 1) if words_i is not None else None,
               "Grammar 附录", stop=words_i)

    # 5) Words and Expressions in Each Unit：严格到 Vocabulary Index 之前。
    #    每页复用 OCR helper 的左栏优先顺序；解析阶段再按 page_width/2 校验。
    words_hi = (vocab_i - 1) if vocab_i is not None else (
        (names_i - 1) if names_i is not None else doc.page_count - 1)
    if words_i is not None:
        for i in range(words_i, min(words_hi, doc.page_count - 1) + 1):
            if vocab_i is not None and i >= vocab_i:
                break
            raw = texts[i]
            u = _middle_unit(raw)
            if u:
                current_unit = u
            emit(i, "Words and Expressions in Each Unit（分单元词汇/短语）")
            if _effective_text_len(raw) < MIDDLE_MIN_TEXT:
                low_text_pages.append((i + 1, "Words and Expressions"))
    else:
        low_text_pages.append((-1, "Words and Expressions in Each Unit 标题未定位"))

    failed = sorted(set(provider.failed_ocr))
    warning_pages = sorted(set(p for p, _ in low_text_pages if p > 0))
    lines.extend(["", f"--- 初中提取完成：输出关键页 {kept} / {doc.page_count} 页 ---"])
    lines.append("--- 已跳过：二维码广告、Notes on the Text、Vocabulary Index、Name List ---")
    if provider.ocr_pages:
        lines.append(f"--- Vision OCR：{len(provider.ocr_pages)} 页，缓存于 {provider.cache_dir} ---")
    if words_i is None or vocab_i is None:
        lines.append("--- ⚠ 附录边界未完整定位：必须人工核查，严禁据记忆补写词表 ---")
    if failed or warning_pages:
        lines.append("--- \033[31m⚠ 以下页面无有效文字/OCR 失败，禁止凭记忆补写：\033[0m ---")
        for p in failed:
            lines.append(f"    - PDF 第 {p + 1} 页：OCR 失败")
        for p in warning_pages:
            lines.append(f"    - PDF 第 {p} 页：关键附录文字不足，需人工复核")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ 初中提取完成：{out_path}（关键页 {kept}/{doc.page_count}；扫描册={scanned}）")
    def _pdf_page(index: int | None) -> int | None:
        return None if index is None else index + 1

    print(f"  附录定位（PDF 页）：Notes={_pdf_page(notes_i)}, "
          f"Tapes={_pdf_page(tapes_i)}, Pron={_pdf_page(pron_i)}, "
          f"Grammar={_pdf_page(grammar_i)}, Words={_pdf_page(words_i)}, "
          f"VocabIndex={_pdf_page(vocab_i)}, NameList={_pdf_page(names_i)}")
    if provider.ocr_pages:
        print(f"  OCR：{len(provider.ocr_pages)} 页（缓存 {provider.cache_dir}）")
    if failed or warning_pages or words_i is None:
        print("\033[31m⚠ 检测到扫描页/关键附录提取异常："
              f"OCR失败 {len(set(failed))} 页，低文字关键页 {len(set(warning_pages))} 页，"
              f"words_title={'未定位' if words_i is None else '已定位'}。"
              "详见输出末尾；严禁凭记忆编造词表。\033[0m")
    return 0


def detect_stage(pdf_path: Path) -> str:
    """auto：路径/内容含初中标志 → middle；再识别高中，否则 primary。"""
    parts = {p.lower() for p in pdf_path.parts}
    path_text = str(pdf_path)
    if "middle" in parts or "初中" in path_text or "go for it" in path_text.lower():
        return "middle"
    if "senior" in parts or "高中" in path_text:
        return "senior"
    doc = None
    try:
        doc = pymupdf.open(pdf_path)
        sample = "\n".join((doc[i].get_text("text") or "")
                           for i in range(min(12, doc.page_count)))
        low = sample.lower()
        if ("target language" in low and "tapescripts" in low) or "go for it" in low:
            return "middle"
        if "普通高中" in sample or "WELCOME UNIT" in sample.upper():
            return "senior"

        # 纯扫描初中册的前几页没有原生文字层。仅在样本文字很少时补做前 12 页
        # 轻量 OCR；优先复用正式提取缓存，不触发整册识别。
        if _effective_text_len(sample) < 120 and sys.platform == "darwin":
            probe_out = Path("/tmp/elv_stage_detect/probe.md")
            provider = _SeniorTextProvider(doc, pdf_path, probe_out, "auto", 180)
            provider.preload_ocr(0, min(11, doc.page_count - 1))
            probe = "\n".join(provider.get(i) or ""
                              for i in range(min(12, doc.page_count)))
            probe_low = probe.lower()
            if (("target language" in probe_low and "tapescripts" in probe_low)
                    or "go for it" in probe_low
                    or ("words and expressions in each unit" in probe_low
                        and "vocabulary index" in probe_low)):
                return "middle"
            if "普通高中" in probe or "WELCOME UNIT" in probe.upper():
                return "senior"
        return "primary"
    except Exception:  # noqa: BLE001
        return "primary"
    finally:
        if doc is not None:
            doc.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="提取人教版电子课本关键页文本（小学/初中/高中，双栏防串行）")
    p.add_argument("--pdf", required=True, help="电子课本 PDF 路径")
    p.add_argument("--out", required=True, help="中间文本输出路径（.md 或 .txt）")
    p.add_argument("--stage", choices=["primary", "middle", "senior", "auto"], default="auto",
                   help="教材阶段：primary 小学 PEP / middle 初中 Go for it! / "
                        "senior 高中 2019 / auto 自动识别（默认）")
    p.add_argument("--ocr", choices=["auto", "off"], default="auto",
                   help="扫描页兜底：auto 调 macOS Vision OCR（默认）；off 仅渲染/标记扫描页")
    p.add_argument("--ocr-dpi", type=int, default=220, help="OCR 渲染 DPI（默认 220）")
    args = p.parse_args(argv)
    pdf = Path(args.pdf).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    stage = args.stage
    if stage == "auto":
        stage = detect_stage(pdf)
        print(f"[stage=auto] 识别为：{stage}")
    if stage == "senior":
        return extract_senior(pdf, out, ocr_mode=args.ocr, dpi=args.ocr_dpi)
    if stage == "middle":
        return extract_middle(pdf, out, ocr_mode=args.ocr, dpi=args.ocr_dpi)
    return extract(pdf, out)


if __name__ == "__main__":
    sys.exit(main())
