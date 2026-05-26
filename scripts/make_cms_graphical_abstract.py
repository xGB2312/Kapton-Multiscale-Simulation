from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "CMS_TeXstudio_Elsevier_from_en_docx_20260525"
FIG_DIR = PROJECT / "figures"
OUT_DIR = ROOT / "CMS_graphical_abstract_final"
OUT_PNG = OUT_DIR / "Graphical_Abstract_CMS.png"
OUT_TIF = OUT_DIR / "Graphical_Abstract_CMS.tif"


def first_existing(*paths: Path) -> Path:
    for path in paths:
        if path.exists():
            return path
    raise FileNotFoundError(paths[0])

SOURCES = [
    (
        first_existing(
            FIG_DIR / "Fig2_AO_ReaxFF_mechanism.png",
            ROOT / "CMS_TeXstudio_Elsevier_Kapton_AO_UV" / "figures" / "Fig2_AO_ReaxFF_mechanism.png",
            ROOT / "Fig2_AO_ReaxFF_mechanism.png",
        ),
        "Microscopic ReaxFF AO attack",
        "Imide-ring scission and volatile-product formation",
    ),
    (
        first_existing(
            FIG_DIR / "Fig3_UV_damage_levels.png",
            ROOT / "CMS_TeXstudio_Elsevier_Kapton_AO_UV" / "figures" / "Fig4_UV_damage_levels.png",
        ),
        "AO/UV damage mapping",
        "Literature-calibrated degradation variables",
    ),
    (
        first_existing(
            FIG_DIR / "Fig7_LSDYNA_failure_cloud.png",
            ROOT / "figures_redraw" / "Fig_LSDYNA_cloud_final.png",
            ROOT / "CMS_TeXstudio_Elsevier_Kapton_AO_UV" / "figures" / "Fig9_LSPP_style_failure_cloud.png",
        ),
        "Continuum impact response",
        r"Failure-index evolution with increasing lambda",
    ),
]


def font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


F_TITLE = font(48, True)
F_STEP = font(31, True)
F_SUB = font(22, False)
F_ARROW = font(22, True)


def trim_white(img: Image.Image, pad: int = 18) -> Image.Image:
    rgb = img.convert("RGB")
    mask = Image.new("L", rgb.size, 0)
    mp = mask.load()
    pix = rgb.load()
    w, h = rgb.size
    for y in range(h):
        for x in range(w):
            r, g, b = pix[x, y]
            if r < 248 or g < 248 or b < 248:
                mp[x, y] = 255
    bbox = mask.getbbox()
    if bbox is None:
        return rgb
    left, top, right, bottom = bbox
    box = (
        max(left - pad, 0),
        max(top - pad, 0),
        min(right + pad, w),
        min(bottom + pad, h),
    )
    return rgb.crop(box)


def fit_image(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    img = img.copy()
    img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    return img


def draw_centered(draw: ImageDraw.ImageDraw, xy, text: str, fnt, fill=(30, 30, 30)):
    x, y, w = xy
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    draw.text((x + (w - tw) / 2, y), text, font=fnt, fill=fill)


def draw_arrow(draw: ImageDraw.ImageDraw, start, end, color=(28, 92, 150)):
    x0, y0 = start
    x1, y1 = end
    draw.line((x0, y0, x1, y1), fill=color, width=8)
    head = 28
    draw.polygon(
        [(x1, y1), (x1 - head, y1 - head * 0.55), (x1 - head, y1 + head * 0.55)],
        fill=color,
    )


def panel_paste(canvas, panel_box, source, title, subtitle):
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = panel_box
    draw.rounded_rectangle((x, y, x + w, y + h), radius=20, fill=(255, 255, 255), outline=(208, 214, 220), width=3)
    draw_centered(draw, (x + 28, y + 28, w - 56), title, F_STEP, fill=(20, 31, 44))
    draw_centered(draw, (x + 28, y + 70, w - 56), subtitle, F_SUB, fill=(90, 96, 103))
    img = Image.open(source).convert("RGB")
    img = trim_white(img)
    img = fit_image(img, w - 80, h - 150)
    canvas.paste(img, (x + (w - img.width) // 2, y + 122 + (h - 150 - img.height) // 2))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 3600, 1080
    canvas = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(canvas)

    title = "Multiscale AO/UV degradation of Kapton: ReaxFF to continuum impact failure"
    draw_centered(draw, (0, 38, W), title, F_TITLE, fill=(18, 25, 36))
    draw.line((150, 114, W - 150, 114), fill=(210, 216, 222), width=3)

    panels = [
        (105, 160, 1045, 760),
        (1315, 160, 900, 760),
        (2400, 160, 1095, 760),
    ]

    for box, (src, heading, sub) in zip(panels, SOURCES):
        panel_paste(canvas, box, src, heading, sub)

    y_arrow = 570
    draw_arrow(draw, (1165, y_arrow), (1280, y_arrow))
    draw.text((1132, y_arrow + 44), "damage descriptor", font=F_ARROW, fill=(28, 92, 150))
    draw_arrow(draw, (2230, y_arrow), (2370, y_arrow))
    draw.text((2195, y_arrow + 44), "material degradation", font=F_ARROW, fill=(28, 92, 150))

    footer = "AO erosion + UV embrittlement: D(AO+UV) = D(AO) + D(UV) + λ·D(AO)·D(UV)"
    draw_centered(draw, (0, 985, W), footer, font(28, False), fill=(60, 66, 74))

    canvas.save(OUT_PNG, dpi=(300, 300))
    canvas.save(OUT_TIF, compression="tiff_lzw", dpi=(300, 300))
    canvas.save(FIG_DIR / "Graphical_Abstract_CMS.png", dpi=(300, 300))
    print(OUT_PNG)
    print(OUT_TIF)


if __name__ == "__main__":
    # Import here to keep the script startup simple and explicit.
    from PIL import ImageChops

    main()
