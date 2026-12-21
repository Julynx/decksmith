"""Render the documentation example cards and illustrations from Markdown."""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from boceto import load_spec, render_card
from boceto.card_builder import CardBuilder
from decksmith.deck_builder import DeckBuilder
from PIL import Image, ImageChops, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MARKDOWN_SOURCE = PROJECT_ROOT / "docs" / "DOCS.md"
ASSET_DIRECTORIES = (
    PROJECT_ROOT / "docs" / "assets",
    PROJECT_ROOT / "website" / "assets",
)
CANVAS_SIZE = (1280, 720)
WARM_BACKGROUND = (246, 241, 232)
DARK_BACKGROUND = (15, 20, 29)

INTRODUCTION_PATTERN = re.compile(
    r"### Introduction\n.*?(?=\n### Installation)", re.DOTALL
)
BASIC_EXAMPLE_PATTERN = re.compile(
    r"### Basic example\n.*?(?=\n### Advanced example)", re.DOTALL
)
ADVANCED_EXAMPLE_PATTERN = re.compile(
    r"### Advanced example\n.*?(?=\n## Troubleshooting)", re.DOTALL
)
ADVANCED_EXAMPLE_THEATER_PHOTO = (
    PROJECT_ROOT / "docs" / "assets" / "advanced_example_theater.jpg"
)
ADVANCED_EXAMPLE_FONT = (
    PROJECT_ROOT / "tests" / "resources" / "noto_sans_jp.ttf"
)
ADVANCED_TICKET_FILENAMES = (
    "ticket_jazz_night.png",
    "ticket_soul_revue.png",
    "ticket_latin_lounge.png",
)
SHAPES_SECTION_PATTERN = re.compile(
    r"### Shapes\n.*?(?=\n## Building and exporting)", re.DOTALL
)
SHAPE_SLIDE_PATTERN = re.compile(
    r"^#### ([^\n]+)\n(.*?)(?=^#### |\Z)", re.MULTILINE | re.DOTALL
)
CODE_BLOCK_PATTERN = r"```{language}\n(.*?)\n```"

POSITIONING_DEBUG_SPEC: dict[str, Any] = {
    "width": 640,
    "height": 360,
    "background_color": "#f6f1e8",
    "elements": [
        {
            "type": "rectangle",
            "id": "header",
            "size": [640, 64],
            "color": "#1c3554",
        },
        {
            "type": "text",
            "id": "title",
            "text": "Positioning",
            "font_size": 24,
            "color": "#ffffff",
            "position": [320, 32],
            "anchor": "center",
        },
        {
            "type": "circle",
            "id": "badge",
            "radius": 36,
            "color": "#e86a58",
            "position": [92, 156],
            "anchor": "center",
        },
        {
            "type": "text",
            "id": "name",
            "text": "Ada Lovelace",
            "font_size": 24,
            "color": "#16233a",
            "position": [150, 132],
        },
        {
            "type": "text",
            "id": "role",
            "text": "Analyst - London",
            "font_size": 14,
            "color": "#64758e",
            "position": [0, 12],
            "relative_to": ["name", "bottom-left"],
            "anchor": "top-left",
        },
        {
            "type": "rectangle",
            "id": "divider",
            "size": [520, 2],
            "color": "#d8cfc0",
            "position": [320, 270],
            "anchor": "center",
        },
        {
            "type": "text",
            "id": "footer",
            "text": "Bounding boxes and ids",
            "font_size": 14,
            "color": "#64758e",
            "position": [320, 305],
            "anchor": "center",
        },
    ],
}

COLORS_GRADIENTS_SPEC: dict[str, Any] = {
    "width": 640,
    "height": 360,
    "background_color": "#0f141d",
    "elements": [
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#1c3554",
            "position": [40, 28],
        },
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#3f5f86",
            "position": [136, 28],
        },
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#6f8f7b",
            "position": [232, 28],
        },
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#c2aa6b",
            "position": [328, 28],
        },
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#c58f72",
            "position": [424, 28],
        },
        {
            "type": "rectangle",
            "size": [80, 80],
            "corner_radius": 16,
            "color": "#9a5549",
            "position": [520, 28],
        },
        {
            "type": "text",
            "text": "PLAIN COLORS",
            "font_size": 11,
            "letter_spacing": 2,
            "color": "#8fa0b8",
            "position": [40, 126],
        },
        {
            "type": "rectangle",
            "size": [268, 150],
            "corner_radius": 16,
            "color": {
                "gradient": "linear",
                "from": "#3f5f86",
                "to": "#6f8f7b",
                "angle": 0,
            },
            "position": [40, 154],
        },
        {
            "type": "rectangle",
            "size": [268, 150],
            "corner_radius": 16,
            "color": {
                "gradient": "radial",
                "from": "#e8d6b8",
                "to": "#8a7598",
            },
            "position": [332, 154],
        },
        {
            "type": "text",
            "text": "LINEAR",
            "font_size": 11,
            "letter_spacing": 2,
            "color": "#8fa0b8",
            "position": [174, 320],
            "anchor": "top-center",
        },
        {
            "type": "text",
            "text": "RADIAL",
            "font_size": 11,
            "letter_spacing": 2,
            "color": "#8fa0b8",
            "position": [466, 320],
            "anchor": "top-center",
        },
    ],
}

TEXT_PREVIEW_SPEC: dict[str, Any] = {
    "width": 640,
    "height": 360,
    "background_color": "#f6f1e8",
    "elements": [
        {
            "type": "text",
            "text": "Typography",
            "font_size": 30,
            "color": "#16233a",
            "position": [36, 28],
        },
        {
            "type": "text",
            "text": "Size, spacing, alignment, wrapping, and outlines.",
            "font_size": 12,
            "color": "#64758e",
            "position": [36, 70],
        },
        {
            "type": "rectangle",
            "size": [568, 1],
            "color": "#d8cfc0",
            "position": [36, 98],
        },
        {
            "type": "text",
            "text": "Aa",
            "font_size": 82,
            "color": "#1c3554",
            "position": [600, 116],
            "anchor": "top-right",
        },
        {
            "type": "text",
            "text": "Text can wrap across multiple lines inside a fixed width and stay aligned.",
            "font_size": 15,
            "color": "#2f435c",
            "width": 320,
            "line_spacing": 7,
            "position": [36, 124],
        },
        {
            "type": "text",
            "text": "OUTLINED",
            "font_size": 22,
            "color": "#f6f1e8",
            "stroke_width": 2,
            "stroke_color": "#1c3554",
            "position": [36, 260],
        },
        {
            "type": "text",
            "text": "SPACED",
            "font_size": 12,
            "letter_spacing": 5,
            "color": "#a13c3c",
            "position": [36, 306],
        },
    ],
}

IMAGES_PREVIEW_FILTERS: list[tuple[str, dict[str, Any]]] = [
    ("ORIGINAL", {"resize": [100, 100]}),
    ("GREYSCALE", {"resize": [100, 100], "greyscale": True}),
    ("ROTATE", {"rotate": 15, "resize": [100, 100]}),
    ("FLIP", {"resize": [100, 100], "flip": "horizontal"}),
    ("BLUR", {"resize": [100, 100], "blur": 2.5}),
    ("BRIGHTNESS", {"resize": [100, 100], "brightness": 1.45}),
    ("CROP", {"crop_box": [120, 40, 220, 220], "resize": [100, 100]}),
    ("OPACITY", {"resize": [100, 100], "opacity": 55}),
]
IMAGES_PREVIEW_SOURCE = (
    PROJECT_ROOT / "docs" / "assets" / "images_preview_source.jpg"
)


def build_images_preview_spec() -> dict[str, Any]:
    """Build the specification for the image filter showcase."""
    elements: list[dict[str, Any]] = [
        {
            "type": "text",
            "text": "Image filters",
            "font_size": 24,
            "color": "#f4f7fb",
            "position": [72, 24],
        }
    ]
    centers = [122, 254, 386, 518]
    for index, (label, filters) in enumerate(IMAGES_PREVIEW_FILTERS):
        column = index % 4
        row = index // 4
        center = centers[column]
        label_y = 72 if row == 0 else 222
        image_y = 94 if row == 0 else 244
        elements.append(
            {
                "type": "text",
                "text": label,
                "font_size": 11,
                "letter_spacing": 1,
                "color": "#a9b8cc",
                "position": [center, label_y],
                "anchor": "top-center",
            }
        )
        elements.append(
            {
                "type": "image",
                "path": "source.png",
                "position": [center, image_y],
                "anchor": "top-center",
                "filters": filters,
            }
        )
    return {
        "width": 640,
        "height": 360,
        "background_color": "#0f141d",
        "elements": elements,
    }


def render_images_preview() -> None:
    """Render an asymmetric photo with a variety of image filters."""
    with tempfile.TemporaryDirectory() as temporary_directory:
        work_directory = Path(temporary_directory)
        source = Image.open(IMAGES_PREVIEW_SOURCE).convert("RGBA")
        side = min(source.width, source.height)
        left = (source.width - side) // 2
        top = (source.height - side) // 2
        source = source.crop((left, top, left + side, top + side))
        source = source.resize((400, 400), Image.Resampling.LANCZOS)
        source.save(work_directory / "source.png")
        spec = build_images_preview_spec()
        image = render_card(spec, base_path=work_directory, scale=2)
        publish_image(image.convert("RGBA"), "images_preview.png")


def extract_section(source: str, pattern: re.Pattern[str]) -> str:
    """Return the Markdown section matching a pattern."""
    match = pattern.search(source)
    if match is None:
        raise ValueError("Could not find documentation example section.")
    return match.group(0)


def extract_code_block(section: str, language: str) -> str:
    """Extract the first fenced code block in the given language."""
    match = re.search(
        CODE_BLOCK_PATTERN.format(language=language), section, re.DOTALL
    )
    if match is None:
        raise ValueError(f"Could not find a {language} code block in example.")
    return match.group(1)


def publish_asset(rendered_path: Path, filename: str) -> None:
    """Copy a rendered example image into each documentation asset folder."""
    for directory in ASSET_DIRECTORIES:
        destination = directory / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(rendered_path, destination)
        print(f"Wrote {destination.relative_to(PROJECT_ROOT)}")


def publish_image(image: Image.Image, filename: str) -> None:
    """Save a rendered image and copy it into each documentation asset folder."""
    with tempfile.TemporaryDirectory() as temporary_directory:
        rendered_path = Path(temporary_directory) / filename
        image.save(rendered_path)
        publish_asset(rendered_path, filename)


def resize_to_fit(image: Image.Image, max_width: int, max_height: int) -> Image.Image:
    """Resize an image to fit within a bounding box while keeping its aspect."""
    scale = min(max_width / image.width, max_height / image.height)
    size = (
        max(1, round(image.width * scale)),
        max(1, round(image.height * scale)),
    )
    return image.convert("RGBA").resize(size, Image.Resampling.LANCZOS)


def render_to_canvas(
    image: Image.Image,
    background: tuple[int, int, int] = DARK_BACKGROUND,
    padding: int = 0,
) -> Image.Image:
    """Center an image inside a 16:9 documentation canvas."""
    canvas = Image.new("RGBA", CANVAS_SIZE, (*background, 255))
    fitted = resize_to_fit(
        image,
        CANVAS_SIZE[0] - 2 * padding,
        CANVAS_SIZE[1] - 2 * padding,
    )
    offset = (
        (CANVAS_SIZE[0] - fitted.width) // 2,
        (CANVAS_SIZE[1] - fitted.height) // 2,
    )
    canvas.alpha_composite(fitted, dest=offset)
    return canvas


def render_cards_canvas(
    cards: list[Image.Image],
    background: tuple[int, int, int] = DARK_BACKGROUND,
    target_height: int = 560,
    gap: int = 48,
) -> Image.Image:
    """Lay out one or more cards in a centered row on a 16:9 canvas."""
    scaled_cards = [
        resize_to_fit(card, card.width * target_height, target_height)
        for card in cards
    ]
    total_width = sum(card.width for card in scaled_cards) + gap * (
        len(scaled_cards) - 1
    )
    if total_width > CANVAS_SIZE[0] - 100:
        factor = (CANVAS_SIZE[0] - 100) / total_width
        scaled_cards = [
            resize_to_fit(
                card,
                round(card.width * factor),
                round(card.height * factor),
            )
            for card in scaled_cards
        ]
        total_width = sum(card.width for card in scaled_cards) + gap * (
            len(scaled_cards) - 1
        )
    canvas = Image.new("RGBA", CANVAS_SIZE, (*background, 255))
    horizontal = (CANVAS_SIZE[0] - total_width) // 2
    for card in scaled_cards:
        vertical = (CANVAS_SIZE[1] - card.height) // 2
        canvas.alpha_composite(card, dest=(horizontal, vertical))
        horizontal += card.width + gap
    return canvas


def build_csv_cards(
    section: str,
    resources: dict[str, Path] | None = None,
) -> list[Image.Image]:
    """Render one card image per CSV row from a documented CSV and YAML block."""
    csv_source = extract_code_block(section, "csv")
    yaml_source = extract_code_block(section, "yaml")
    with tempfile.TemporaryDirectory() as temporary_directory:
        work_directory = Path(temporary_directory)
        csv_path = work_directory / "deck.csv"
        yaml_path = work_directory / "deck.yaml"
        output_directory = work_directory / "output"
        csv_path.write_text(csv_source + "\n", encoding="utf-8")
        yaml_path.write_text(yaml_source + "\n", encoding="utf-8")
        for destination_name, source_path in (resources or {}).items():
            if not source_path.exists():
                raise FileNotFoundError(f"Missing example resource: {source_path}")
            shutil.copyfile(source_path, work_directory / destination_name)
        output_directory.mkdir()
        DeckBuilder(yaml_path, csv_path).build_deck(output_directory)
        card_paths = sorted(output_directory.glob("card_*.png"))
        return [Image.open(path).convert("RGBA").copy() for path in card_paths]


def render_introduction_cards(source: str) -> None:
    """Render the business card previews from the Introduction section."""
    section = extract_section(source, INTRODUCTION_PATTERN)
    cards = build_csv_cards(section)
    filenames = [
        "business_card_bob.png",
        "business_card_alice.png",
        "business_card_eve.png",
    ]
    if len(cards) != len(filenames):
        raise ValueError("Introduction business cards did not render correctly.")
    for card, filename in zip(cards, filenames, strict=True):
        publish_image(card, filename)


def render_basic_example(source: str) -> None:
    """Render the basic example cards and their 16:9 summary images."""
    section = extract_section(source, BASIC_EXAMPLE_PATTERN)
    cards = build_csv_cards(section)
    if len(cards) < 2:
        raise ValueError("Basic example should render at least two cards.")
    for index, card in enumerate(cards, start=1):
        publish_image(card, f"card_{index}.png")
    publish_image(
        render_cards_canvas(cards[:2]),
        "basic_example_cards.png",
    )
    publish_image(
        render_to_canvas(cards[0], DARK_BACKGROUND, padding=40),
        "build_card_output.png",
    )


def crop_shape_square(
    image: Image.Image, background: tuple[int, int, int]
) -> Image.Image:
    """Crop a rendered shape preview to a centered square around its content."""
    background_image = Image.new("RGB", image.size, background)
    content_bbox = ImageChops.difference(
        image.convert("RGB"), background_image
    ).getbbox()
    if content_bbox is None:
        raise ValueError("Rendered shape preview is empty.")
    padding = 40
    left = max(0, content_bbox[0] - padding)
    top = max(0, content_bbox[1] - padding)
    right = min(image.width, content_bbox[2] + padding)
    bottom = min(image.height, content_bbox[3] + padding)
    cropped = image.crop((left, top, right, bottom))
    side = max(cropped.width, cropped.height)
    square = Image.new("RGBA", (side, side), (*background, 255))
    offset = ((side - cropped.width) // 2, (side - cropped.height) // 2)
    square.alpha_composite(cropped, dest=offset)
    return square


def render_shape_previews(source: str) -> None:
    """Render individual shape previews and an overview of all shapes."""
    section = extract_section(source, SHAPES_SECTION_PATTERN)
    slides = SHAPE_SLIDE_PATTERN.findall(section)
    if not slides:
        raise ValueError("Could not find shape slides in the Shapes section.")
    shapes: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as temporary_directory:
        work_directory = Path(temporary_directory)
        for title, body in slides:
            yaml_source = extract_code_block(body, "yaml")
            indented = "\n".join(
                f"  {line}" if line.strip() else line
                for line in yaml_source.splitlines()
            )
            spec_text = (
                "width: 250\n"
                "height: 350\n"
                'background_color: "#f6f1e8"\n'
                "elements:\n"
                f"{indented}\n"
            )
            yaml_path = work_directory / "card.yaml"
            yaml_path.write_text(spec_text, encoding="utf-8")
            spec, base_path = load_spec(yaml_path)
            image = render_card(spec, base_path=base_path, scale=2)
            square = crop_shape_square(image, WARM_BACKGROUND)
            shapes.append(square)
            filename = (
                "shape_" + title.strip().lower().replace(" ", "_") + ".png"
            )
            publish_image(
                render_to_canvas(square, WARM_BACKGROUND, padding=36),
                filename,
            )
    overview = Image.new("RGBA", CANVAS_SIZE, (*WARM_BACKGROUND, 255))
    margin = 44
    gap = 24
    columns = 3
    rows = 2
    cell_width = (CANVAS_SIZE[0] - 2 * margin - gap * (columns - 1)) // columns
    cell_height = (CANVAS_SIZE[1] - 2 * margin - gap * (rows - 1)) // rows
    for index, shape in enumerate(shapes):
        column = index % columns
        row = index // columns
        if row >= rows:
            break
        fitted = resize_to_fit(
            shape,
            int(cell_width * 0.8),
            int(cell_height * 0.8),
        )
        left = margin + column * (cell_width + gap)
        top = margin + row * (cell_height + gap)
        offset = (
            left + (cell_width - fitted.width) // 2,
            top + (cell_height - fitted.height) // 2,
        )
        overview.alpha_composite(fitted, dest=offset)
    publish_image(overview, "shapes_all.png")


def render_advanced_example(source: str) -> None:
    """Render the show tickets from the Advanced example section."""
    section = extract_section(source, ADVANCED_EXAMPLE_PATTERN)
    cards = build_csv_cards(
        section,
        resources={
            "theater.jpg": ADVANCED_EXAMPLE_THEATER_PHOTO,
            "noto_sans_jp.ttf": ADVANCED_EXAMPLE_FONT,
        },
    )
    if len(cards) != len(ADVANCED_TICKET_FILENAMES):
        raise ValueError("Advanced example did not render three tickets.")
    for card, filename in zip(cards, ADVANCED_TICKET_FILENAMES, strict=True):
        publish_image(card, filename)


def render_positioning_debug() -> None:
    """Render a card with element bounding boxes and ids drawn over it."""
    builder = CardBuilder(POSITIONING_DEBUG_SPEC, scale=2)
    card = builder.render().convert("RGBA")
    draw = ImageDraw.Draw(card)
    try:
        font = ImageFont.load_default(size=18)
    except TypeError:
        font = ImageFont.load_default()
    for identifier, bbox in builder.element_positions.items():
        draw.rectangle(bbox, outline=(210, 35, 35, 255), width=2)
        draw.text(
            (bbox[0] + 5, bbox[1] + 4),
            identifier,
            fill=(190, 25, 25, 255),
            font=font,
            stroke_width=3,
            stroke_fill=(255, 255, 255, 230),
        )
    publish_image(card, "positioning_debug.png")


def render_spec_image(
    spec: dict[str, Any],
    filename: str,
    base_path: Path | None = None,
) -> None:
    """Render a specification dictionary to a 16:9 documentation image."""
    image = render_card(spec, base_path=base_path, scale=2)
    publish_image(image.convert("RGBA"), filename)


def main() -> None:
    """Render all documentation example images."""
    source = MARKDOWN_SOURCE.read_text(encoding="utf-8")
    render_introduction_cards(source)
    render_shape_previews(source)
    render_basic_example(source)
    render_advanced_example(source)
    render_positioning_debug()
    render_spec_image(COLORS_GRADIENTS_SPEC, "colors_gradients.png")
    render_spec_image(TEXT_PREVIEW_SPEC, "text_preview.png")
    render_images_preview()


if __name__ == "__main__":
    main()
