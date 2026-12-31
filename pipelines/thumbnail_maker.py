#!/usr/bin/env python3
"""Compose high-CTR 1280x720 Bangla YouTube thumbnails with crisp Noto Sans Bengali typography."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf"


def build_thumbnail(
    base_image: Path,
    output_path: Path,
    top_line_bn: str,
    bottom_line_bn: str,
    badge_bn: str = "পাইলট পর্ব",
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(base_image).convert("RGBA").resize((1280, 720), Image.Resampling.LANCZOS)

    # Full-height smooth left-side dark gradient (zero horizontal seam)
    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for x in range(520):
        alpha = int(175 * (1 - x / 520) ** 1.5)
        odraw.line([(x, 0), (x, 720)], fill=(10, 8, 12, alpha))
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    font_top = ImageFont.truetype(FONT_BOLD, 42)
    font_bottom = ImageFont.truetype(FONT_BOLD, 48)
    font_badge = ImageFont.truetype(FONT_BOLD, 26)

    # Top-left pill badge
    badge_box = [40, 34, 212, 82]
    draw.rounded_rectangle(badge_box, radius=10, fill=(176, 36, 46, 240), outline=(255, 224, 150, 220), width=2)
    draw.text((62, 41), badge_bn, font=font_badge, fill=(255, 250, 240, 255))

    def draw_outlined(pos: tuple[int, int], text: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        x, y = pos
        draw.text((x + 3, y + 4), text, font=font, fill=(0, 0, 0, 220))
        draw.text((x, y), text, font=font, fill=fill, stroke_width=4, stroke_fill=(18, 12, 10, 255))

    # Stacked cleanly in the upper-left wall space so faces stay 100% unobstructed
    draw_outlined((40, 104), top_line_bn, font_top, (255, 214, 102, 255))
    draw_outlined((40, 164), bottom_line_bn, font_bottom, (255, 255, 255, 255))

    img.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path
