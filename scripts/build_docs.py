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

WINDOWS_DOWNLOAD_SUFFIX = "DeckSmith_Setup.exe"
CLI_TOKEN_PATTERN = re.compile(r"^@@CLI_BLOCK_(\d+)@@$")
DETAILS_PATTERN = re.compile(
    r"<details>\s*<summary>(?P<summary>.*?)</summary>\s*(?P<body>.*?)\s*</details>",
    re.DOTALL,
)

TABLE_CAPTIONS = {
    "writing-a-deckyaml-spec": ["Canvas keys", "Common element properties"],
    "text": ["Text properties"],
    "images": ["Image properties", "Image filters"],
    "shapes": [
        "Filled shape properties",
        "Line properties",
        "Rectangle properties",
        "Circle properties",
        "Ellipse properties",
        "Polygon properties",
        "Regular polygon properties",
    ],
}


@dataclass
class ShapeSlide:
    """One slide in the Shapes carousel."""

    identifier: str
    title_text: str
    heading: Tag
    nodes: list[Tag] = field(default_factory=list)


@dataclass
class Lesson:
    """One lesson card in the documentation deck."""

    identifier: str
    title_text: str
    heading: Tag
    category_identifier: str
    category_title: str
    nodes: list[Tag] = field(default_factory=list)
    shape_slides: list[ShapeSlide] = field(default_factory=list)


@dataclass
class Category:
    """A sidebar group containing one or more lessons."""

    identifier: str
    title_text: str
    lessons: list[Lesson] = field(default_factory=list)
    direct_content: list[Tag] = field(default_factory=list)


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
        f'<button type="button" class="cli-toggle" aria-expanded="false">'
        f"{html.escape(summary)} "
        '<i class="fas fa-chevron-down" aria-hidden="true"></i></button>'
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
    icon = make_element('<i class="fab fa-windows" aria-hidden="true"></i>')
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
    """Convert the Markdown image paragraph into a consistent 16:9 figure."""
    container = make_element('<figure class="doc-figure"></figure>')
    for image in node.find_all("img"):
        image.attrs.pop("width", None)
        container.append(image.extract())
    return container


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
    context_identifier: str,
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
    if node.name == "blockquote":
        return transform_note(node)
    if node.name == "table":
        table_index = table_counts.get(context_identifier, 0)
        captions = TABLE_CAPTIONS.get(context_identifier, [])
        caption = (
            captions[table_index]
            if table_index < len(captions)
            else f"{context_identifier} table {table_index + 1}"
        )
        table_counts[context_identifier] = table_index + 1
        node = transform_table(node, caption)
    transform_anchor_links(node)
    return node


def build_document(source: str) -> list[Category]:
    """Parse Markdown source into sidebar categories and lesson cards."""
    source_without_cli, cli_blocks = extract_cli_blocks(source)
    body_html = convert_markdown(source_without_cli)
    body = BeautifulSoup(body_html, "html.parser")

    categories: list[Category] = []
    current_category: Category | None = None
    current_lesson: Lesson | None = None
    current_slide: ShapeSlide | None = None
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
            title_text = node.get_text(" ", strip=True)
            if level == 2:
                current_category = Category(identifier=slug, title_text=title_text)
                categories.append(current_category)
                current_lesson = None
                current_slide = None
                current_subsection = None
                continue
            if current_category is None:
                continue
            if level == 3:
                heading = strip_heading_identifier(node, 2)
                current_lesson = Lesson(
                    identifier=slug,
                    title_text=title_text,
                    heading=heading,
                    category_identifier=current_category.identifier,
                    category_title=current_category.title_text,
                )
                current_category.lessons.append(current_lesson)
                current_slide = None
                current_subsection = None
                continue
            if current_lesson is None:
                continue
            if level == 4 and current_lesson.identifier == "shapes":
                current_lesson.shape_slides.append(
                    ShapeSlide(
                        identifier=slug,
                        title_text=title_text,
                        heading=strip_heading_identifier(node, 3),
                    )
                )
                current_slide = current_lesson.shape_slides[-1]
                current_subsection = None
                continue
            if level == 4:
                subsection = make_element(
                    f'<div class="sub-section" id="{slug}"></div>'
                )
                heading = strip_heading_identifier(node, 3)
                subsection.append(heading)
                current_lesson.nodes.append(subsection)
                current_subsection = subsection
                current_slide = None
                continue
            continue

        if current_category is None:
            continue
        if current_lesson is None:
            processed = process_content_node(
                node, current_category.identifier, cli_blocks, table_counts
            )
            current_category.direct_content.append(processed)
            continue
        processed = process_content_node(
            node, current_lesson.identifier, cli_blocks, table_counts
        )
        if current_slide is not None:
            current_slide.nodes.append(processed)
        elif current_subsection is not None:
            current_subsection.append(processed)
        else:
            current_lesson.nodes.append(processed)

    for category in categories:
        if not category.lessons and category.direct_content:
            heading = make_element(
                f"<h2>{html.escape(category.title_text)}</h2>"
            )
            category.lessons.append(
                Lesson(
                    identifier=category.identifier,
                    title_text=category.title_text,
                    heading=heading,
                    category_identifier=category.identifier,
                    category_title=category.title_text,
                    nodes=category.direct_content,
                )
            )
        elif category.lessons and category.direct_content:
            first_lesson = category.lessons[0]
            first_lesson.nodes = category.direct_content + first_lesson.nodes
        if not category.lessons:
            raise ValueError(f"Category {category.identifier} has no lessons.")
    return categories


def render_shape_carousel(lesson: Lesson) -> str:
    """Render the Shapes carousel with tabs, slides, and prev/next controls."""
    slides = lesson.shape_slides
    parts = [
        '<div class="shape-carousel" data-shape-carousel>',
        '<div class="shape-tabs" role="tablist" aria-label="Shape types">',
    ]
    for index, slide in enumerate(slides):
        selected = "true" if index == 0 else "false"
        tab_index = "0" if index == 0 else "-1"
        parts.append(
            f'<button type="button" class="shape-tab" role="tab" '
            f'id="shape-tab-{slide.identifier}" '
            f'aria-controls="shape-panel-{slide.identifier}" '
            f'aria-selected="{selected}" tabindex="{tab_index}" '
            f'data-shape-target="{slide.identifier}">'
            f"{html.escape(slide.title_text)}</button>"
        )
    parts.append("</div>")
    parts.append('<div class="shape-slides">')
    for index, slide in enumerate(slides):
        hidden = "" if index == 0 else " hidden"
        parts.append(
            f'<section class="shape-slide" id="{slide.identifier}" '
            f'role="tabpanel" aria-labelledby="shape-tab-{slide.identifier}" '
            f'data-shape-panel="{slide.identifier}"{hidden}>'
        )
        parts.append(str(slide.heading))
        for node in slide.nodes:
            parts.append(str(node))
        parts.append("</section>")
    parts.append("</div>")
    parts.append(
        '<div class="shape-carousel-controls">'
        '<button type="button" class="carousel-btn shape-prev" '
        'aria-label="Previous shape">Previous</button>'
        f'<span class="shape-counter" aria-live="polite">1 / {len(slides)}</span>'
        '<button type="button" class="carousel-btn shape-next" '
        'aria-label="Next shape">Next</button>'
        "</div>"
    )
    parts.append("</div>")
    return "".join(parts)


def render_introduction_content(lesson: Lesson) -> str:
    """Render the Introduction lesson with its three-column quick demo."""
    intro_html: list[str] = []
    yaml_pre: Tag | None = None
    csv_pre: Tag | None = None
    card_images: list[Tag] = []
    for node in lesson.nodes:
        if node.name == "pre":
            code = node.find("code")
            classes = code.get("class", []) if code is not None else []
            if "language-yaml" in classes and yaml_pre is None:
                yaml_pre = node
                continue
            if "language-csv" in classes and csv_pre is None:
                csv_pre = node
                continue
        if node.name == "figure" and "doc-figure" in (node.get("class") or []):
            card_images = node.find_all("img")
            continue
        intro_html.append(str(node))
    if yaml_pre is None or csv_pre is None or not card_images:
        raise ValueError(
            "Introduction must contain yaml, csv, and image blocks for the demo."
        )
    cards_html = "".join(str(image) for image in card_images)
    return (
        "".join(intro_html)
        + '<div class="intro-demo">'
        '<section class="intro-panel">'
        '<div class="intro-panel-header">deck.yaml</div>'
        f'<div class="intro-panel-body">{yaml_pre}</div>'
        "</section>"
        '<section class="intro-panel">'
        '<div class="intro-panel-header">deck.csv</div>'
        f'<div class="intro-panel-body">{csv_pre}</div>'
        "</section>"
        '<section class="intro-panel">'
        '<div class="intro-panel-header">cards</div>'
        f'<div class="intro-panel-body"><div class="intro-cards">{cards_html}'
        "</div></div>"
        "</section>"
        "</div>"
    )


def lesson_link_label(lesson: Lesson) -> str:
    """Build the category-qualified label for lesson jump links."""
    if lesson.category_title == lesson.title_text:
        return lesson.title_text
    return f"{lesson.category_title} - {lesson.title_text}"


def render_lesson(
    lesson: Lesson,
    previous_lesson: Lesson | None,
    next_lesson: Lesson | None,
) -> str:
    """Render one lesson card article with centered previous and next links."""
    parts = [
        f'<article class="lesson" id="{lesson.identifier}" '
        f'data-lesson="{lesson.identifier}" '
        f'data-category="{lesson.category_identifier}">'
    ]
    if previous_lesson is not None:
        parts.append(
            f'<a class="lesson-jump lesson-jump-prev" '
            f'href="#{previous_lesson.identifier}" '
            f'data-lesson-jump="{previous_lesson.identifier}">'
            f'<i class="fas fa-arrow-up" aria-hidden="true"></i> '
            f"Previous: {html.escape(lesson_link_label(previous_lesson))}</a>"
        )
    parts.append('<header class="lesson-header">')
    if lesson.category_title != lesson.title_text:
        parts.append(
            f'<span class="lesson-category">'
            f"{html.escape(lesson.category_title)}</span>"
        )
    parts.append(str(lesson.heading))
    parts.append("</header>")
    if lesson.identifier == "introduction":
        parts.append(render_introduction_content(lesson))
    else:
        for node in lesson.nodes:
            parts.append(str(node))
    if lesson.shape_slides:
        parts.append(render_shape_carousel(lesson))
    if next_lesson is not None:
        parts.append(
            f'<a class="lesson-jump lesson-jump-next" '
            f'href="#{next_lesson.identifier}" '
            f'data-lesson-jump="{next_lesson.identifier}">'
            '<i class="fas fa-arrow-down" aria-hidden="true"></i> '
            f"Next: {html.escape(lesson_link_label(next_lesson))}</a>"
        )
    parts.append("</article>")
    return "".join(parts)


def render_sidebar(categories: list[Category]) -> str:
    """Render the compact accordion table of contents."""
    parts = [
        '<div class="toc-header">',
        '<p class="toc-title">Contents</p>',
        '<a class="toc-download" href="docs.md" '
        'download="decksmith-docs.md" aria-label="Download Markdown">'
        '<i class="fas fa-download" aria-hidden="true"></i> Markdown</a>',
        "</div>",
    ]
    first_lesson = categories[0].lessons[0].identifier
    for category_index, category in enumerate(categories):
        is_single = len(category.lessons) == 1 and (
            category.lessons[0].identifier == category.identifier
        )
        if is_single:
            lesson = category.lessons[0]
            active_class = ' class="active"' if lesson.identifier == first_lesson else ""
            current = ' aria-current="page"' if lesson.identifier == first_lesson else ""
            parts.append(
                f'<a class="toc-single-link" href="#{lesson.identifier}" '
                f'data-lesson-link="{lesson.identifier}"{active_class}{current}>'
                f"{html.escape(category.title_text)}</a>"
            )
            continue
        expanded = category_index == 0
        list_id = f"toc-list-{category.identifier}"
        parts.append(
            f'<div class="toc-group" data-category="{category.identifier}">'
        )
        parts.append(
            f'<button type="button" class="toc-category" '
            f'aria-expanded="{str(expanded).lower()}" aria-controls="{list_id}" '
            f'data-category-toggle="{category.identifier}">'
            f'<span>{html.escape(category.title_text)}</span>'
            f'<i class="fas fa-chevron-down" aria-hidden="true"></i></button>'
        )
        hidden = "" if expanded else " hidden"
        parts.append(f'<ul class="toc-lessons" id="{list_id}"{hidden}>')
        for lesson in category.lessons:
            active_class = (
                ' class="active"' if lesson.identifier == first_lesson else ""
            )
            current = (
                ' aria-current="page"' if lesson.identifier == first_lesson else ""
            )
            parts.append("<li>")
            parts.append(
                f'<a href="#{lesson.identifier}" '
                f'data-lesson-link="{lesson.identifier}"'
                f"{active_class}{current}>{html.escape(lesson.title_text)}</a>"
            )
            if lesson.shape_slides:
                parts.append(
                    '<ul class="toc-shapes" data-shape-links hidden>'
                )
                for slide in lesson.shape_slides:
                    parts.append(
                        f'<li><a href="#{slide.identifier}" '
                        f'data-shape-link="{slide.identifier}">'
                        f"{html.escape(slide.title_text)}</a></li>"
                    )
                parts.append("</ul>")
            parts.append("</li>")
        parts.append("</ul></div>")
    return "".join(parts)


def render_content(categories: list[Category]) -> str:
    """Render the scroll-snap lesson deck with one full-height slide per lesson."""
    lessons = [lesson for category in categories for lesson in category.lessons]
    slides: list[str] = []
    for index, lesson in enumerate(lessons):
        article = render_lesson(
            lesson,
            lessons[index - 1] if index > 0 else None,
            lessons[index + 1] if index < len(lessons) - 1 else None,
        )
        hidden = "" if index == 0 else " hidden"
        slides.append(
            f'<div class="lesson-slide" '
            f'data-lesson-slide="{lesson.identifier}"{hidden}>'
            f'<div class="lesson-scroll" tabindex="0">{article}</div>'
            "</div>"
        )
    return (
        '<div class="lesson-deck" id="lesson-deck">'
        + "".join(slides)
        + "</div>"
    )


def create_outputs() -> tuple[str, str]:
    """Build the generated HTML and Markdown contents from the source."""
    source = MARKDOWN_SOURCE.read_text(encoding="utf-8")
    categories = build_document(source)
    template = PAGE_TEMPLATE.read_text(encoding="utf-8")
    output = template.replace("{{SIDEBAR}}", render_sidebar(categories)).replace(
        "{{CONTENT}}", render_content(categories)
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
