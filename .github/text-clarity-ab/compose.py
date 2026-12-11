#!/usr/bin/env python3
"""Stitch 1:1 and 4x nearest-neighbor comparison sheets from clarity A/B PNGs."""

from pathlib import Path
import sys
from PIL import Image, ImageDraw

VARIANTS = [
    ("01_main_symmetric_gray", "01 main: NATURAL_SYMMETRIC + Grayscale + no snap_x"),
    ("02_symmetric_gray_snapx", "02: NATURAL_SYMMETRIC + Grayscale + snap_x"),
    ("03_default_gray_snapx", "03: DEFAULT + Grayscale + snap_x"),
    ("04_natural_gray_snapx", "04: NATURAL + Grayscale + snap_x"),
    ("05_default_cleartype_snapx", "05 ref: DEFAULT + ClearType RGB + snap_x"),
]


def make_sheet(out_dir: Path, pct: int) -> None:
    scale = pct / 100.0
    imgs = []
    for key, label in VARIANTS:
        p = out_dir / f"clarity_{pct}_{key}.png"
        if not p.exists():
            print(f"missing {p}", file=sys.stderr)
            return
        imgs.append((key, label, Image.open(p).convert("RGB")))

    # 1) Side-by-side / stacked 1:1 comparison (two columns: Light left, Dark right? Keep vertical stack with header)
    header_h = 22
    w, h = imgs[0][2].size
    stack = Image.new("RGB", (w, len(imgs) * (h + header_h)), (220, 224, 230))
    draw = ImageDraw.Draw(stack)
    for idx, (_key, label, im) in enumerate(imgs):
        y = idx * (h + header_h)
        draw.rectangle([0, y, w, y + header_h - 1], fill=(32, 36, 44))
        draw.text((8, y + 4), f"[{pct}%] {label}", fill=(255, 255, 255))
        stack.paste(im, (0, y + header_h))
    stack.save(out_dir / f"compare_{pct}_1x.png")

    # 2) 4x nearest-neighbor zoom crops of 12px & 14px Chinese lines (x=16.0 and x=16.5)
    # In clarity_scene():
    #   Light panel starts at y=12; Dark panel starts at y=246.
    #   Inside panel:
    #     12px x=16.0 at y=10..26, 12px x=16.5 at y=30..46
    #     14px x=16.0 at y=96..114, 14px x=16.5 at y=118..136
    #   Chinese text starts roughly around x=125..470 DIP.
    for theme, panel_y in [("light", 12), ("dark", 246)]:
        for size_tag, rel_y0, rel_y1, rel_x0, rel_x1 in [
            ("12px", 8, 48, 12 + 120, 12 + 430),
            ("14px", 94, 138, 12 + 130, 12 + 485),
        ]:
            x0 = int(round(rel_x0 * scale))
            x1 = min(w, int(round(rel_x1 * scale)))
            y0 = int(round((panel_y + rel_y0) * scale))
            y1 = min(h, int(round((panel_y + rel_y1) * scale)))
            cw = max(1, x1 - x0)
            ch = max(1, y1 - y0)
            zoom = 4
            zw, zh = cw * zoom, ch * zoom
            sheet = Image.new("RGB", (zw, len(imgs) * (zh + header_h)), (200, 204, 210))
            sdraw = ImageDraw.Draw(sheet)
            for idx, (_key, label, im) in enumerate(imgs):
                crop = im.crop((x0, y0, x1, y1)).resize(
                    (zw, zh), resample=Image.Resampling.NEAREST
                )
                sy = idx * (zh + header_h)
                sdraw.rectangle([0, sy, zw, sy + header_h - 1], fill=(32, 36, 44))
                sdraw.text(
                    (8, sy + 4),
                    f"[{pct}% {theme} {size_tag} 4x] {label}",
                    fill=(255, 255, 255),
                )
                sheet.paste(crop, (0, sy + header_h))
            sheet.save(out_dir / f"compare_{pct}_zoom4x_{theme}_{size_tag}.png")


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("out/text-clarity-ab")
    for pct in (100, 125, 150):
        make_sheet(out_dir, pct)
    print(f"Composed comparison sheets in {out_dir}")


if __name__ == "__main__":
    main()
