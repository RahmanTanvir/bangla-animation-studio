#!/usr/bin/env python3
"""Clean chroma-key extraction with green despill for painterly character sprites."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
TOOL_GEN = ROOT.parent / "user_uploaded_files" / "ttl=63d" / "tool_generated"
PUBLIC_DIR = ROOT / "renderer" / "public"


def chroma_key_green(src_path: Path, dst_path: Path) -> tuple[int, int]:
    """Remove pure #00FF00 green background cleanly with edge despill and tight bottom-aligned crop."""
    img = Image.open(src_path).convert("RGBA")
    arr = np.array(img, dtype=np.float32)
    r, g, b, _ = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]

    # Green dominance metric: high when pixel is green-screen
    rb_max = np.maximum(r, b)
    green_excess = g - rb_max

    # Soft alpha matte: fully transparent when green_excess > 60 & g > 140, opaque below 22
    alpha = np.clip(1.0 - (green_excess - 22.0) / 38.0, 0.0, 1.0)
    # Protect darker/non-green pixels
    alpha = np.where((g < 110) & (green_excess < 45), 1.0, alpha)

    # Despill green fringe on semi-transparent / edge pixels
    spill_mask = green_excess > 12.0
    g_despilled = np.where(spill_mask, np.minimum(g, rb_max * 1.02 + 4.0), g)

    out = np.zeros_like(arr, dtype=np.uint8)
    out[:, :, 0] = np.clip(r, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(g_despilled, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(b, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    rgba = Image.fromarray(out, mode="RGBA")
    # Slight alpha edge smoothing to eliminate jaggedness
    a_chan = rgba.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.6))
    rgba.putalpha(a_chan)

    # Crop tightly around non-transparent pixels while preserving bottom edge
    bbox = rgba.getbbox()
    if bbox:
        left, top, right, bottom = bbox
        pad_x = 12
        pad_top = 12
        crop_box = (
            max(0, left - pad_x),
            max(0, top - pad_top),
            min(rgba.width, right + pad_x),
            bottom,
        )
        rgba = rgba.crop(crop_box)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(dst_path, "PNG")
    return rgba.size


def main() -> None:
    jobs = [
        ("watermarked_img_17598313723326054527.jpg", "char_dokandar_neutral.png"),
        ("watermarked_img_13119916087410779165.jpg", "char_dokandar_serious.png"),
        ("watermarked_img_3149384227862486548.jpg", "char_rafi_shocked.png"),
        ("watermarked_img_15965563130677451022.jpg", "char_amma_pleading.png"),
    ]
    for src_name, dst_name in jobs:
        w, h = chroma_key_green(TOOL_GEN / src_name, PUBLIC_DIR / dst_name)
        print(f"Keyed {dst_name}: {w}x{h}")

    # Copy new backgrounds
    for src_name, dst_name in [
        ("watermarked_img_5027689154102650689.jpg", "env_village_path_rain.jpg"),
        ("watermarked_img_7688530387150447270.jpg", "env_locked_door_night.jpg"),
    ]:
        src = TOOL_GEN / src_name
        dst = PUBLIC_DIR / dst_name
        dst.write_bytes(src.read_bytes())
        print(f"Copied {dst_name}")

    # Print sizes of existing character sprites too
    for existing in ["char_amma_painterly.png", "char_rafi_painterly.png"]:
        im = Image.open(PUBLIC_DIR / existing)
        print(f"Existing {existing}: {im.size}")


if __name__ == "__main__":
    main()
