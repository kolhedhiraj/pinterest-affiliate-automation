#!/usr/bin/env python3

"""Create branded 1000x1500 Pinterest affiliate creatives."""

import argparse
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1000, 1500
NAVY = "#243B53"
DARK = "#102A43"
GOLD = "#D9A441"
CREAM = "#F4EFE7"
MUTED = "#486581"


def get_font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica Neue.ttc",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def draw_centered(draw, text, y, font, fill, max_width=780, spacing=16):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        x = (W - (bbox[2] - bbox[0])) // 2
        draw.text((x, y), line, font=font, fill=fill)
        y += bbox[3] - bbox[1] + spacing

    return y


def add_product_image(canvas, image_path):
    product = Image.open(image_path).convert("RGB")
    product.thumbnail((760, 650), Image.Resampling.LANCZOS)

    x = (W - product.width) // 2
    y = 330 + (650 - product.height) // 2

    canvas.paste(product, (x, y))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--benefit", required=True)
    parser.add_argument("--category", default="Product idea")
    parser.add_argument("--image", help="Path to an authorized product photo")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        (45, 45, 955, 1455),
        radius=42,
        fill="#FFFFFF",
        outline="#D8CFC2",
        width=4,
    )

    draw.rounded_rectangle(
        (95, 85, 905, 255),
        radius=30,
        fill=NAVY,
    )

    draw_centered(
        draw,
        "DHIRAJ KOLHE & FAMILY VLOGS",
        125,
        get_font(37, True),
        "#FFFFFF",
        max_width=760,
    )

    draw_centered(
        draw,
        args.category.upper(),
        195,
        get_font(25, True),
        GOLD,
        max_width=740,
    )

    if args.image:
        add_product_image(img, args.image)
    else:
        draw.ellipse((280, 350, 720, 790), fill="#E7EEF3")
        draw.rounded_rectangle(
            (440, 420, 560, 700),
            radius=24,
            fill=MUTED,
        )
        draw.rounded_rectangle(
            (370, 665, 630, 710),
            radius=16,
            fill=NAVY,
        )
        draw_centered(
            draw,
            "PRODUCT PHOTO",
            735,
            get_font(24, True),
            MUTED,
        )

    draw_centered(
        draw,
        args.title,
        1020,
        get_font(57, True),
        DARK,
        max_width=790,
        spacing=14,
    )

    draw_centered(
        draw,
        args.benefit,
        1190,
        get_font(32),
        MUTED,
        max_width=760,
        spacing=12,
    )

    draw.rounded_rectangle(
        (205, 1340, 795, 1410),
        radius=28,
        fill=GOLD,
    )

    draw_centered(
        draw,
        "VIEW PRODUCT DETAILS",
        1358,
        get_font(27, True),
        DARK,
        max_width=540,
    )

    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output, "PNG", optimize=True)

    print(f"Created: {output.resolve()}")
    print(f"Dimensions: {W}x{H}")
    print(f"Brand: Dhiraj Kolhe & Family Vlogs")
    print(f"Product photo: {'Yes' if args.image else 'Placeholder'}")


if __name__ == "__main__":
    main()
