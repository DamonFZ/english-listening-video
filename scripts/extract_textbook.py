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
import re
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


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="提取人教版电子课本关键页文本（双栏防串行）")
    p.add_argument("--pdf", required=True, help="电子课本 PDF 路径")
    p.add_argument("--out", required=True, help="中间文本输出路径（.md 或 .txt）")
    args = p.parse_args(argv)
    return extract(Path(args.pdf).expanduser().resolve(), Path(args.out).expanduser().resolve())


if __name__ == "__main__":
    sys.exit(main())
