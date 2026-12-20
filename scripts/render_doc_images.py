"""Render the documentation example cards from the Markdown source."""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from boceto import load_spec, render_card
from decksmith.deck_builder import DeckBuilder

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MARKDOWN_SOURCE = PROJECT_ROOT / "docs" / "DOCS.md"
ASSET_DIRECTORIES = (
    PROJECT_ROOT / "docs" / "assets",
    PROJECT_ROOT / "website" / "assets",
)

BASIC_EXAMPLE_PATTERN = re.compile(
    r"## Basic example with.*?(?=## Practical example)", re.DOTALL
)
PRACTICAL_EXAMPLE_PATTERN = re.compile(
    r"## Practical example: event badge.*?(?=## Troubleshooting)", re.DOTALL
)
CODE_BLOCK_PATTERN = r"```{language}\n(.*?)\n```"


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


def render_basic_example(source: str) -> None:
    """Render the CSV example cards from the documented CSV and YAML."""
    section = extract_section(source, BASIC_EXAMPLE_PATTERN)
    csv_source = extract_code_block(section, "csv")
    yaml_source = extract_code_block(section, "yaml")
    with tempfile.TemporaryDirectory() as temporary_directory:
        work_directory = Path(temporary_directory)
        csv_path = work_directory / "deck.csv"
        yaml_path = work_directory / "deck.yaml"
        output_directory = work_directory / "output"
        csv_path.write_text(csv_source + "\n", encoding="utf-8")
        yaml_path.write_text(yaml_source + "\n", encoding="utf-8")
        output_directory.mkdir()
        DeckBuilder(yaml_path, csv_path).build_deck(output_directory)
        publish_asset(output_directory / "card_1.png", "card_1.png")
        publish_asset(output_directory / "card_2.png", "card_2.png")


def render_practical_example(source: str) -> None:
    """Render the event badge example card from the documented YAML."""
    section = extract_section(source, PRACTICAL_EXAMPLE_PATTERN)
    yaml_source = extract_code_block(section, "yaml")
    placeholder_photo = (
        PROJECT_ROOT / "docs" / "assets" / "event_badge_photo.jpg"
    )
    if not placeholder_photo.exists():
        raise FileNotFoundError(
            f"Missing placeholder portrait: {placeholder_photo}"
        )
    with tempfile.TemporaryDirectory() as temporary_directory:
        work_directory = Path(temporary_directory)
        yaml_path = work_directory / "card.yaml"
        yaml_path.write_text(yaml_source + "\n", encoding="utf-8")
        shutil.copyfile(placeholder_photo, work_directory / "photo.jpg")
        spec, base_path = load_spec(yaml_path)
        image = render_card(spec, base_path=base_path, scale=2)
        rendered_path = work_directory / "event_badge.png"
        image.save(rendered_path)
        publish_asset(rendered_path, "event_badge.png")


def main() -> None:
    """Render all documentation example images."""
    source = MARKDOWN_SOURCE.read_text(encoding="utf-8")
    render_basic_example(source)
    render_practical_example(source)


if __name__ == "__main__":
    main()
