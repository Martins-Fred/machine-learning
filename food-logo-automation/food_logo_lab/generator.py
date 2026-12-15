"""Procedural logo drawing and small, local image-processing helpers."""

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .tokens import encode_tokens, tokenize

STYLES = {
    "garden": {"ink": "#264C3B", "accent": "#638C52", "pale": "#E8F0DF"},
    "sunrise": {"ink": "#573A2D", "accent": "#D66B3D", "pale": "#F8E8CF"},
    "berry": {"ink": "#422D43", "accent": "#A94F69", "pale": "#F1DDE4"},
}

_FOOD_ALIASES = {
    "bakery": "bread",
    "bread": "bread",
    "coffee": "coffee",
    "cafe": "coffee",
    "pizza": "pizza",
    "tomato": "tomato",
    "produce": "tomato",
    "food": "tomato",
}


def _font(size, bold=False):
    candidates = (
        ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf")
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _fit_font(draw, text, max_width, starting_size, bold=False):
    size = starting_size
    while size > 12:
        font = _font(size, bold=bold)
        if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
            return font
        size -= 2
    return _font(size, bold=bold)


def _draw_tomato(draw, center, radius, colors):
    x, y = center
    draw.ellipse(
        (x - radius * 0.72, y - radius * 0.58, x + radius * 0.72, y + radius * 0.72),
        fill="#D85B4A",
    )
    draw.polygon(
        [
            (x, y - radius * 0.28),
            (x - radius * 0.52, y - radius * 0.65),
            (x - radius * 0.16, y - radius * 0.20),
            (x - radius * 0.72, y - radius * 0.22),
            (x - radius * 0.10, y + radius * 0.02),
            (x, y - radius * 0.48),
            (x + radius * 0.10, y + radius * 0.02),
            (x + radius * 0.72, y - radius * 0.22),
            (x + radius * 0.16, y - radius * 0.20),
            (x + radius * 0.52, y - radius * 0.65),
        ],
        fill=colors["ink"],
    )


def _draw_coffee(draw, center, radius, colors):
    x, y = center
    width = radius * 1.15
    draw.rounded_rectangle(
        (x - width / 2, y - radius * 0.45, x + width / 2, y + radius * 0.48),
        radius=radius * 0.12,
        fill=colors["accent"],
    )
    draw.arc(
        (x + width * 0.32, y - radius * 0.25, x + width * 0.88, y + radius * 0.35),
        start=270,
        end=90,
        fill=colors["ink"],
        width=max(3, int(radius * 0.12)),
    )
    draw.line(
        (x - width * 0.72, y + radius * 0.60, x + width * 0.72, y + radius * 0.60),
        fill=colors["ink"],
        width=max(3, int(radius * 0.10)),
    )
    for offset in (-0.25, 0, 0.25):
        draw.arc(
            (x + radius * offset - radius * 0.10, y - radius, x + radius * offset + radius * 0.10, y - radius * 0.48),
            start=90,
            end=270,
            fill=colors["ink"],
            width=max(2, int(radius * 0.06)),
        )


def _draw_bread(draw, center, radius, colors):
    x, y = center
    draw.rounded_rectangle(
        (x - radius * 0.72, y - radius * 0.30, x + radius * 0.72, y + radius * 0.56),
        radius=radius * 0.36,
        fill=colors["accent"],
    )
    for offset in (-0.32, 0, 0.32):
        draw.arc(
            (x + radius * offset - radius * 0.18, y - radius * 0.22, x + radius * offset + radius * 0.18, y + radius * 0.30),
            start=205,
            end=335,
            fill=colors["pale"],
            width=max(3, int(radius * 0.08)),
        )


def _draw_pizza(draw, center, radius, colors):
    x, y = center
    box = (x - radius * 0.70, y - radius * 0.70, x + radius * 0.70, y + radius * 0.70)
    draw.ellipse(box, fill=colors["accent"])
    draw.pieslice(box, start=218, end=322, fill=colors["pale"])
    draw.arc(box, start=218, end=322, fill=colors["ink"], width=max(3, int(radius * 0.08)))
    for dx, dy in ((-0.18, -0.10), (0.18, -0.10), (0, 0.19)):
        dot = radius * 0.12
        draw.ellipse((x + radius * dx - dot, y + radius * dy - dot, x + radius * dx + dot, y + radius * dy + dot), fill=colors["ink"])


def _slug(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "food-logo"


def _draw_logo(name, food, style, size):
    colors = STYLES[style]
    image = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    center_x = size // 2
    emblem_y = int(size * 0.35)
    radius = int(size * 0.22)
    draw.ellipse(
        (center_x - radius, emblem_y - radius, center_x + radius, emblem_y + radius),
        fill=colors["pale"],
        outline=colors["ink"],
        width=max(2, size // 100),
    )
    icon_center = (center_x, emblem_y + int(radius * 0.08))
    icon_radius = radius * 0.68
    icon = _FOOD_ALIASES.get(food.lower(), "tomato")
    if icon == "coffee":
        _draw_coffee(draw, icon_center, icon_radius, colors)
    elif icon == "bread":
        _draw_bread(draw, icon_center, icon_radius, colors)
    elif icon == "pizza":
        _draw_pizza(draw, icon_center, icon_radius, colors)
    else:
        _draw_tomato(draw, icon_center, icon_radius, colors)

    max_width = int(size * 0.88)
    title_font = _fit_font(draw, name, max_width, int(size * 0.095), bold=True)
    title_box = draw.textbbox((0, 0), name, font=title_font)
    draw.text(
        (center_x - (title_box[2] - title_box[0]) / 2, int(size * 0.68)),
        name,
        font=title_font,
        fill=colors["ink"],
    )
    subtitle = food.strip().upper()
    subtitle_font = _fit_font(draw, subtitle, max_width, int(size * 0.038))
    subtitle_box = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    draw.text(
        (center_x - (subtitle_box[2] - subtitle_box[0]) / 2, int(size * 0.81)),
        subtitle,
        font=subtitle_font,
        fill=colors["accent"],
    )
    return image


def process_logo(image, size=320):
    """Resize a logo to a smaller transparent PNG-ready preview."""
    if size < 32:
        raise ValueError("Preview size must be at least 32 pixels.")
    resampling = getattr(Image, "Resampling", Image)
    return image.resize((size, size), resampling.LANCZOS)


def create_logo(name, food, output, style="garden", size=800):
    """Draw a local logo and save its PNG, thumbnail, and tokenization manifest."""
    name = name.strip()
    food = food.strip()
    if not name:
        raise ValueError("Brand name cannot be empty.")
    if not food:
        raise ValueError("Food type cannot be empty.")
    if style not in STYLES:
        raise ValueError("Unknown style {!r}. Choose from: {}.".format(style, ", ".join(STYLES)))
    if size < 128 or size > 4096:
        raise ValueError("Logo size must be between 128 and 4096 pixels.")

    output = Path(output)
    if output.suffix.lower() != ".png":
        raise ValueError("Output filename must end in .png.")
    output.parent.mkdir(parents=True, exist_ok=True)
    image = _draw_logo(name, food, style, size)
    image.save(output, format="PNG")

    thumbnail_path = output.with_name(output.stem + "-thumbnail.png")
    process_logo(image).save(thumbnail_path, format="PNG")

    tokens = tokenize("{} {}".format(name, food))
    vocabulary, token_ids = encode_tokens(tokens)
    manifest_path = output.with_suffix(".json")
    manifest = {
        "brand_name": name,
        "food": food,
        "style": style,
        "image_size": [size, size],
        "files": {
            "logo": output.name,
            "thumbnail": thumbnail_path.name,
        },
        "text_token_demo": {
            "tokens": tokens,
            "token_ids": token_ids,
            "vocabulary": vocabulary,
            "note": "Toy word/punctuation IDs for learning; these are not learned visual tokens or an image model.",
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {
        "logo": output,
        "thumbnail": thumbnail_path,
        "manifest": manifest_path,
        "tokens": tokens,
        "token_ids": token_ids,
    }
