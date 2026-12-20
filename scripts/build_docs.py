"""Build the DeckSmith documentation page and downloadable Markdown file."""

from __future__ import annotations

import argparse
import html
import re
from dataclasses import dataclass, field
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString, Tag

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MARKDOWN_SOURCE = PROJECT_ROOT / "docs" / "DOCS.md"
PAGE_TEMPLATE = PROJECT_ROOT / "scripts" / "docs_page.template.html"
HTML_OUTPUT = PROJECT_ROOT / "website" / "docs.html"
MARKDOWN_OUTPUT = PROJECT_ROOT / "website" / "docs.md"

MARKDOWN_EXTENSIONS = ["tables", "fenced_code", "toc"]

HEADING_ID_OVERRIDES = {
    "syntax-guide-deckyaml": "deck-yaml-syntax",
    "common-element-properties": "common-attributes",
    "colors-and-gradients": "colors",
    "basic-example-with-deckcsv": "basic-example",
    "practical-example-event-badge": "practical-example",
}

OMITTED_HEADING_SLUGS = {"structure"}
SUB_SECTION_HEADING_SLUGS = {"example-with-deckcsv"}

WINDOWS_DOWNLOAD_SUFFIX = "DeckSmith_Setup.exe"
CLI_TOKEN_PATTERN = re.compile(r"^@@CLI_BLOCK_(\d+)@@$")
DETAILS_PATTERN = re.compile(
    r"<details>\s*<summary>(?P<summary>.*?)</summary>\s*(?P<body>.*?)\s*</details>",
    re.DOTALL,
)

TABLE_CAPTIONS = {
    "deck-yaml-syntax": ["Canvas keys"],
    "common-attributes": ["Common element properties"],
    "text": ["Text properties"],
    "images": ["Image filters"],
    "shapes": ["Filled shape properties", "Shape types"],
}

SIDEBAR_GROUPS = [
    (
        "Getting Started",
        [
            ("getting-started", "Introduction"),
            ("installation", None),
            ("creating-a-project", None),
        ],
    ),
    (
        "Syntax Guide",
        [
            ("deck-yaml-syntax", "Structure"),
            ("common-attributes", None),
            ("positioning", None),
            ("colors", "Colors and gradients"),
            ("text", None),
            ("images", None),
            ("shapes", None),
        ],
    ),
    (
        "Examples",
        [
            ("basic-example", "Basic example with CSV"),
        ],
    ),
    (
        "Building a Deck",
        [
            ("building-the-deck", None),
            ("exporting-to-pdf", None),
        ],
    ),
    (
        "Going Further",
        [
            ("practical-example", "Event badge example"),
        ],
    ),
    (
        "Troubleshooting",
        [
            ("troubleshooting", "Common errors"),
        ],
    ),
]


@dataclass
class Section:
    """A documentation section rendered as an HTML section element."""

    identifier: str
    title_text: str
    heading: Tag
    nodes: list[Tag] = field(default_factory=list)
    is_page_start: bool = False


def convert_markdown(source: str) -> str:
    """Convert Markdown source to HTML using the configured extensions."""
    return markdown.markdown(source, extensions=MARKDOWN_EXTENSIONS)


def extract_cli_blocks(source: str) -> tuple[str, list[tuple[str, str]]]:
    """Replace Markdown details blocks with tokens for later CLI rendering."""
    cli_blocks: list[tuple[str, str]] = []

    def replace_details(match: re.Match[str]) -> str:
        summary = match.group("summary").strip()
        body = match.group("body").strip()
        cli_blocks.append((summary, body))
        return f"\n\n@@CLI_BLOCK_{len(cli_blocks) - 1}@@\n\n"

    processed_source = DETAILS_PATTERN.sub(replace_details, source)
    return processed_source, cli_blocks


def make_element(fragment: str) -> Tag:
    """Parse one HTML fragment and return its first element."""
    parsed = BeautifulSoup(fragment, "html.parser")
    element = parsed.find()
    if element is None:
        raise ValueError(f"Expected an HTML element in fragment: {fragment!r}")
    return element


def build_cli_block(summary: str, body_source: str) -> Tag:
    """Build the collapsible CLI instructions component from Markdown."""
    body_html = convert_markdown(body_source)
    return make_element(
        '<div class="cli-section">'
        f'<button class="cli-toggle">{html.escape(summary)} '
        '<i class="fas fa-chevron-down"></i></button>'
        f'<div class="cli-content">{body_html}</div>'
        "</div>"
    )


def strip_heading_identifier(heading: Tag, level: int) -> Tag:
    """Normalize a Markdown heading tag to its target HTML heading level."""
    heading.name = f"h{level}"
    if heading.has_attr("id"):
        del heading["id"]
    return heading


def transform_download_link(link: Tag) -> None:
    """Style the Windows installer Markdown link as the download button."""
    link["class"] = ["btn", "btn-primary", "btn-windows"]
    link.clear()
    icon = make_element('<i class="fab fa-windows"></i>')
    link.append(icon)
    link.append(NavigableString(" Download for Windows"))


def transform_anchor_links(node: Tag) -> None:
    """Apply site-specific transformations to links inside a node."""
    for link in node.find_all("a"):
        href = link.get("href", "")
        if href.endswith(WINDOWS_DOWNLOAD_SUFFIX):
            transform_download_link(link)


def transform_note(node: Tag) -> Tag:
    """Convert a Markdown blockquote note into the documentation callout."""
    note = make_element('<div class="note"></div>')
    for child in list(node.contents):
        note.append(child.extract())
    first_paragraph = note.find("p")
    if first_paragraph is not None:
        strong = first_paragraph.find("strong")
        if strong is not None and strong.get_text(strip=True).rstrip(":") == "Note":
            strong.extract()
            if first_paragraph.contents and isinstance(
                first_paragraph.contents[0], NavigableString
            ):
                first_paragraph.contents[0].replace_with(
                    first_paragraph.contents[0].lstrip()
                )
    return note


def transform_card_preview(node: Tag) -> Tag:
    """Convert the Markdown image paragraph into the responsive card preview."""
    preview = make_element('<div class="card-preview"></div>')
    for image in node.find_all("img"):
        image.attrs.pop("width", None)
        preview.append(image.extract())
    return preview


def transform_anchor_chips(node: Tag) -> Tag:
    """Convert a 'Jump to:' link paragraph into compact anchor chips."""
    navigation = make_element(
        '<nav class="anchor-chips" aria-label="Jump to section"></nav>'
    )
    for link in node.find_all("a"):
        navigation.append(link.extract())
    return navigation


def transform_table(table: Tag, caption: str) -> Tag:
    """Wrap a Markdown table and add captions, row headers, and mobile labels."""
    header_cells = table.select("thead th")
    headers = [cell.get_text(" ", strip=True) for cell in header_cells]
    if len(headers) == 3:
        table["class"] = ["three-column"]
    caption_tag = make_element(
        f'<caption class="sr-only">{html.escape(caption)}</caption>'
    )
    table.insert(0, caption_tag)
    body = table.find("tbody")
    if body is not None:
        for row in body.find_all("tr", recursive=False):
            cells = row.find_all(["td", "th"], recursive=False)
            if not cells:
                continue
            first_cell = cells[0]
            if first_cell.name == "td":
                row_header = make_element('<th scope="row"></th>')
                for child in list(first_cell.contents):
                    row_header.append(child.extract())
                first_cell.replace_with(row_header)
            for column_index, cell in enumerate(cells[1:], start=1):
                cell["data-label"] = headers[column_index]
    wrapper = make_element('<div class="table-wrapper"></div>')
    wrapper.append(table)
    return wrapper


def process_content_node(
    node: Tag,
    section: Section,
    cli_blocks: list[tuple[str, str]],
    table_counts: dict[str, int],
) -> Tag:
    """Normalize one Markdown output node for the documentation page."""
    if node.name == "p":
        token_match = CLI_TOKEN_PATTERN.match(node.get_text(strip=True))
        if token_match:
            summary, body_source = cli_blocks[int(token_match.group(1))]
            return build_cli_block(summary, body_source)
        if node.find("img") is not None and not node.get_text(strip=True):
            return transform_card_preview(node)
        if node.get_text(strip=True).startswith("Jump to:"):
            return transform_anchor_chips(node)
    if node.name == "blockquote":
        return transform_note(node)
    if node.name == "table":
        table_index = table_counts.get(section.identifier, 0)
        captions = TABLE_CAPTIONS.get(section.identifier, [])
        caption = (
            captions[table_index]
            if table_index < len(captions)
            else f"{section.title_text} table {table_index + 1}"
        )
        table_counts[section.identifier] = table_index + 1
        node = transform_table(node, caption)
    transform_anchor_links(node)
    return node


def build_page_content(source: str) -> tuple[list[list[Section]], list[tuple[str, str]]]:
    """Parse Markdown source into cards and sections."""
    source_without_cli, cli_blocks = extract_cli_blocks(source)
    body_html = convert_markdown(source_without_cli)
    body = BeautifulSoup(body_html, "html.parser")

    cards: list[list[Section]] = []
    current_section: Section | None = None
    current_subsection: Tag | None = None
    table_counts: dict[str, int] = {}
    skip_contents = False
    started = False

    for raw_node in list(body.contents):
        if not isinstance(raw_node, Tag):
            continue
        node = raw_node.extract()
        if skip_contents:
            if node.name == "ul":
                skip_contents = False
            continue
        if node.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(node.name[1])
            slug = node.get("id", "")
            if not started and level == 1:
                continue
            if level == 2 and slug == "contents":
                skip_contents = True
                continue
            started = True
            identifier = HEADING_ID_OVERRIDES.get(slug, slug)
            title_text = node.get_text(" ", strip=True)
            if level == 2:
                is_first_card = len(cards) == 0
                heading_level = 1 if is_first_card else 2
                heading = strip_heading_identifier(node, heading_level)
                section = Section(
                    identifier=identifier,
                    title_text=title_text,
                    heading=heading,
                    is_page_start=is_first_card,
                )
                cards.append([section])
                current_section = section
                current_subsection = None
                continue
            if level == 3 and slug in OMITTED_HEADING_SLUGS:
                continue
            if current_section is None or not cards:
                continue
            is_first_card = len(cards) == 1
            heading_shift = 1 if is_first_card else 0
            if level == 3 and slug in SUB_SECTION_HEADING_SLUGS:
                subsection = make_element(
                    f'<div class="sub-section" id="{identifier}"></div>'
                )
                heading = strip_heading_identifier(node, 3)
                subsection.append(heading)
                current_section.nodes.append(subsection)
                current_subsection = subsection
                continue
            if level == 3:
                section = Section(
                    identifier=identifier,
                    title_text=title_text,
                    heading=strip_heading_identifier(node, 3 - heading_shift),
                )
                cards[-1].append(section)
                current_section = section
                current_subsection = None
                continue
            if level == 4:
                subsection = make_element(
                    f'<div class="sub-section" id="{identifier}"></div>'
                )
                heading = strip_heading_identifier(node, 4 - heading_shift)
                subsection.append(heading)
                current_section.nodes.append(subsection)
                current_subsection = subsection
                continue
            continue

        if current_section is None:
            continue
        processed = process_content_node(node, current_section, cli_blocks, table_counts)
        if processed.get("class") and "card-preview" in processed["class"]:
            current_section.nodes.append(processed)
        elif current_subsection is not None:
            current_subsection.append(processed)
        else:
            current_section.nodes.append(processed)

    return cards, cli_blocks


def build_sidebar(cards: list[list[Section]]) -> list[tuple[str, list[tuple[str, str]]]]:
    """Build sidebar groups from parsed sections and navigation configuration."""
    sections_by_id = {section.identifier: section for card in cards for section in card}
    configured_ids = [
        identifier
        for _, entries in SIDEBAR_GROUPS
        for identifier, _ in entries
    ]
    parsed_ids = list(sections_by_id)
    if len(configured_ids) != len(set(configured_ids)):
        raise ValueError("Sidebar configuration contains duplicate section ids.")
    missing_in_config = [identifier for identifier in parsed_ids if identifier not in configured_ids]
    missing_in_page = [identifier for identifier in configured_ids if identifier not in sections_by_id]
    if missing_in_config or missing_in_page:
        raise ValueError(
            "Sidebar configuration does not match parsed sections. "
            f"Missing in config: {missing_in_config}. "
            f"Missing in page: {missing_in_page}."
        )
    rendered_groups: list[tuple[str, list[tuple[str, str]]]] = []
    for group_title, entries in SIDEBAR_GROUPS:
        links = []
        for identifier, label in entries:
            section = sections_by_id[identifier]
            links.append((identifier, label or section.title_text))
        rendered_groups.append((group_title, links))
    return rendered_groups


def render_sidebar(groups: list[tuple[str, list[tuple[str, str]]]]) -> str:
    """Render sidebar navigation HTML."""
    parts: list[str] = []
    is_first_link = True
    for group_title, links in groups:
        parts.append(f"        <h3>{html.escape(group_title)}</h3>")
        parts.append("        <ul>")
        for identifier, label in links:
            anchor_class = ' class="active"' if is_first_link else ""
            is_first_link = False
            parts.append(
                f'          <li><a href="#{html.escape(identifier)}"{anchor_class}>'
                f"{html.escape(label)}</a></li>"
            )
        parts.append("        </ul>")
    return "\n".join(parts)


def render_download_button() -> str:
    """Render the Markdown download button shown beside the page title."""
    return (
        '<a class="btn btn-secondary docs-download" href="docs.md" '
        'download="decksmith-docs.md" aria-label="Download Markdown">'
        '<i class="fas fa-download"></i> Markdown'
        "</a>"
    )


def render_section(section: Section) -> str:
    """Render one section element and its content."""
    parts = [f'          <section id="{html.escape(section.identifier)}">']
    heading_html = str(section.heading)
    if section.is_page_start:
        parts.append('            <div class="docs-header">')
        parts.append(f"              {heading_html}")
        parts.append(f"              {render_download_button()}")
        parts.append("            </div>")
    else:
        parts.append(f"            {heading_html}")
    for node in section.nodes:
        parts.append(f"            {str(node).strip()}")
    parts.append("          </section>")
    return "\n".join(parts)


def render_content(cards: list[list[Section]]) -> str:
    """Render all documentation cards into HTML."""
    cards_html: list[str] = []
    for card in cards:
        parts = ['        <div class="docs-card">']
        for index, section in enumerate(card):
            if index > 0:
                parts.append("")
            parts.append(render_section(section))
        parts.append("        </div>")
        cards_html.append("\n".join(parts))
    return "\n\n".join(cards_html)


def create_outputs() -> tuple[str, str]:
    """Build the generated HTML and Markdown contents from the source."""
    source = MARKDOWN_SOURCE.read_text(encoding="utf-8")
    cards, _ = build_page_content(source)
    groups = build_sidebar(cards)
    template = PAGE_TEMPLATE.read_text(encoding="utf-8")
    output = template.replace("{{SIDEBAR}}", render_sidebar(groups)).replace(
        "{{CONTENT}}", render_content(cards)
    )
    return output, source


def build_docs(check: bool = False) -> None:
    """Generate or verify the documentation HTML page and Markdown download."""
    html_output, markdown_output = create_outputs()
    outputs = (
        (HTML_OUTPUT, html_output),
        (MARKDOWN_OUTPUT, markdown_output),
    )
    if check:
        stale_paths = [
            path
            for path, expected in outputs
            if not path.exists()
            or path.read_text(encoding="utf-8") != expected
        ]
        if stale_paths:
            formatted = ", ".join(
                str(path.relative_to(PROJECT_ROOT)) for path in stale_paths
            )
            raise SystemExit(
                "Generated documentation is out of date. "
                f"Run scripts/build_docs.py to update: {formatted}"
            )
        print("Generated documentation is up to date.")
        return
    for path, content in outputs:
        path.write_text(content, encoding="utf-8", newline="\n")
        action = "Built" if path == HTML_OUTPUT else "Copied"
        print(f"{action} {path.relative_to(PROJECT_ROOT)}")


def main() -> None:
    """Parse command-line options and build or check the documentation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that generated documentation files are current.",
    )
    arguments = parser.parse_args()
    build_docs(check=arguments.check)


if __name__ == "__main__":
    main()
