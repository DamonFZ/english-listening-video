"""把横向 A/B 对比图的两张卡片裁成等大正方形后重新拼回 16:9 纯白画布。

竖屏模板按卡片图片的宽高比缩放，原图卡片比例不一致时，不同视频里的卡片大小会不同。
本脚本把每张卡片裁成正方形（从远离 A/B 徽标的一侧裁切，徽标默认在右下角），
再以相同像素尺寸拼回纯白画布，使所有竖屏视频里的卡片尺寸完全一致。

用法:
    python scripts/normalize_ab_cards.py input/a.png input/b.png --out-dir output/normalized
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.image_utils import split_ab_image_white_gap  # noqa: E402

CANVAS_W, CANVAS_H = 2560, 1440
GAP_RATIO = 0.10
WHITE_THRESHOLD = 248
CORNER_BOX = 320  # 移植圆角时取用的角部区域边长（需大于任何圆角半径）
FALLBACK_RADIUS = 56  # 圆角无法从原图识别时的兜底半径


def content_mask(im: Image.Image) -> Image.Image:
    """非白内容为 255、纯白为 0 的二值遮罩。"""
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg)
    r, g, b = diff.split()
    max_diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    tol = max(0, 255 - WHITE_THRESHOLD)
    return max_diff.point(lambda p: 255 if p > tol else 0)


def outside_corner(mask: Image.Image, seed: tuple[int, int]) -> Image.Image:
    """从角点出发对“卡片外部”的白色区域做漫水填充，返回外部区域为 255 的遮罩。

    只填充与角点相连的白色，卡片内部的白云等内容不会被误判为外部。
    """
    m = mask.copy()
    ImageDraw.floodfill(m, seed, 128, thresh=0)
    return m.point(lambda p: 255 if p == 128 else 0)


def corner_outside(mask: Image.Image, seed: tuple[int, int], box: tuple[int, int, int, int]) -> Image.Image:
    """返回某个角的“卡片外部”白色区域（已裁到角部实际大小，方向统一为左上角）。

    从角点出发对与角点相连的白色做漫水填充。卡片内部贴边的白云可能经边缘柔边
    连到外部，因此再按逐行宽度收敛到柔边宽度的位置截断，只保留真正的圆角部分。
    """
    k = box[2] - box[0]
    out = outside_corner(mask, seed).crop(box)
    widths = [(out.crop((0, y, k, y + 1)).getbbox() or (0, 0, 0, 0))[2] for y in range(k)]
    if widths[0] > FALLBACK_RADIUS * 2:
        # 第一行就比正常圆角宽得多：贴边画面整体接近纯白，无法可靠区分外部，改画固定圆角
        r = FALLBACK_RADIUS
        drawn = Image.new("L", (k, k), 0)
        ImageDraw.Draw(drawn).ellipse((0, 0, 2 * r - 2, 2 * r - 2), fill=255)
        drawn = ImageChops.invert(drawn).crop((0, 0, r, r))
        return drawn
    tail = sorted(widths[k // 2:])
    edge = tail[len(tail) // 2]  # 圆角结束后只剩边缘柔边，取其中位宽度
    limit = next((y for y in range(1, k) if env(widths, y) <= edge + 6), k)
    # 真正的圆角逐行变窄；某行突然变宽说明漫水填充漏进了贴边的近白画面，
    # 因此每一行只保留到此前最窄的宽度（包络），漏进来的部分被裁掉
    kept = Image.new("L", (k, limit + 2), 0)
    for y in range(limit + 2):
        kept.paste(out.crop((0, y, env(widths, y) + 3, y + 1)), (0, y))
    return kept


def env(widths: list[int], y: int) -> int:
    """第 0～y 行宽度的最小值。"""
    return min(widths[: y + 1])


def to_square(card: Image.Image) -> tuple[Image.Image, int, int]:
    """裁成正方形：高度多则裁上方，宽度多则裁左侧（A/B 徽标在右下角，不会被裁到）。

    被裁掉的一侧原本是圆角，裁后变成直角；这里把原图卡片自带的圆角形状
    移植到新的角上（而不是估算半径重画），保证上下圆角一致。
    返回 (正方形卡片, 顶部裁掉的像素, 左侧裁掉的像素)。
    """
    w, h = card.size
    cut_top, cut_left = 0, 0
    if h > w:
        cut_top = h - w
        square = card.crop((0, cut_top, w, h))
    elif w > h:
        cut_left = w - h
        square = card.crop((cut_left, 0, w, h))
    else:
        return card, 0, 0

    s = square.size[0]
    k = min(CORNER_BOX, w, h)
    mask = content_mask(card)
    tl = corner_outside(mask, (0, 0), (0, 0, k, k))
    if cut_top:
        # 新的左上、右上角 ← 原图左上、右上角的外部形状（右上角先镜像成左上角再计算）
        tr = ImageOps.mirror(corner_outside(ImageOps.mirror(mask), (0, 0), (0, 0, k, k)))
        patches = [(tl, (0, 0)), (tr, (s - tr.size[0], 0))]
    else:
        # 新的左上、左下角 ← 原图左上、左下角的外部形状（左下角先翻转成左上角再计算）
        bl = ImageOps.flip(corner_outside(ImageOps.flip(mask), (0, 0), (0, 0, k, k)))
        patches = [(tl, (0, 0)), (bl, (0, s - bl.size[1]))]
    white_area = Image.new("L", square.size, 0)
    for patch, pos in patches:
        white_area.paste(patch, pos)
    alpha = ImageChops.invert(white_area.filter(ImageFilter.GaussianBlur(1.2)))
    white = Image.new("RGB", square.size, (255, 255, 255))
    return Image.composite(square, white, alpha), cut_top, cut_left


def robust_bbox(mask: Image.Image, step: int = 8, min_ratio: float = 0.4) -> tuple[int, int, int, int] | None:
    """卡片内容的包围盒：按 step 像素分块，非白占比 >= min_ratio 的块才算内容。"""
    w, h = mask.size
    sw, sh = max(1, w // step), max(1, h // step)
    small = mask.resize((sw, sh), Image.BOX).point(lambda p: 255 if p >= 255 * min_ratio else 0)
    box = small.getbbox()
    if box is None:
        return None
    return (max(0, box[0] * step - 2), max(0, box[1] * step - 2),
            min(w, box[2] * step + 2), min(h, box[3] * step + 2))


def normalize(src: Path, dst: Path) -> None:
    tmp_dir = dst.parent / "_tmp_split"
    left, right = split_ab_image_white_gap(src, tmp_dir)
    cards = []
    for p in (left, right):
        im = Image.open(p).convert("RGB")
        # 缩小后再取包围盒：只有一列/一行里足够多（约 40%）的像素非白才算卡片内容，
        # 避免压缩噪点形成的零星“近白”像素把裁切范围撑大
        bbox = robust_bbox(content_mask(im))
        if bbox:
            im = im.crop(bbox)
        cards.append(to_square(im))
    for p in (left, right):
        p.unlink(missing_ok=True)
    tmp_dir.rmdir()

    size = min(c[0].size[0] for c in cards)
    size = min(size, int(CANVAS_W * (1 - GAP_RATIO) / 2))
    gap = int(CANVAS_W * GAP_RATIO)
    y = (CANVAS_H - size) // 2
    x0 = (CANVAS_W - size * 2 - gap) // 2
    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), (255, 255, 255))
    for i, (card, _, _) in enumerate(cards):
        canvas.paste(card.resize((size, size), Image.LANCZOS), (x0 + i * (size + gap), y))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG")
    print(
        f"{dst.name}: 卡片 {size}x{size} | A 裁掉 上{cards[0][1]} 左{cards[0][2]} | "
        f"B 裁掉 上{cards[1][1]} 左{cards[1][2]}"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="把 A/B 对比图的两张卡片裁成等大正方形并重新拼回 16:9 画布")
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    for src in args.images:
        normalize(src, args.out_dir / f"{src.stem}.png")


if __name__ == "__main__":
    main()
