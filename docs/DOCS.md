# Documentation for DeckSmith

## Contents

- [Getting started](#getting-started)
  - [Introduction](#introduction)
  - [Installation](#installation)
  - [Creating a project](#creating-a-project)
- [Basic syntax](#basic-syntax)
  - [Writing a deck.yaml spec](#writing-a-deckyaml-spec)
  - [Positioning elements](#positioning-elements)
  - [Colors and gradients](#colors-and-gradients)
- [Elements](#elements)
  - [Text](#text)
  - [Images](#images)
  - [Shapes](#shapes)
    - [Line](#line)
    - [Rectangle](#rectangle)
    - [Circle](#circle)
    - [Ellipse](#ellipse)
    - [Polygon](#polygon)
    - [Regular polygon](#regular-polygon)
- [Building and exporting](#building-and-exporting)
  - [Build card images](#build-card-images)
  - [Export as PDF](#export-as-pdf)
- [Examples](#examples)
  - [Basic example](#basic-example)
  - [Advanced example](#advanced-example)
- [Troubleshooting](#troubleshooting)

## Getting started

### Introduction

DeckSmith generates a deck of card images from two files: `deck.yaml` defines the layout of one card, and `deck.csv` supplies the data for each card.

```yaml
width: 352
height: 198
background_color: "#f6f1e8"
elements:
  - type: rectangle
    size: [8, 198]
    color: "%accent%"
  - id: name
    type: text
    text: "%name%"
    font_size: 22
    color: "#16233a"
    position: [34, 30]
  - id: role
    type: text
    text: "%role%"
    font_size: 11
    letter_spacing: 1
    color: "#64758e"
    position: [0, 10]
    relative_to: ["name", "bottom-left"]
  - id: divider
    type: rectangle
    size: [282, 1]
    color: "#d8cfc0"
    position: [0, 13]
    relative_to: ["role", "bottom-left"]
  - id: email
    type: text
    text: "%email%"
    font_size: 12
    color: "#2f435c"
    position: [0, 23]
    relative_to: ["divider", "bottom-left"]
  - id: phone
    type: text
    text: "%phone%"
    font_size: 12
    color: "#60738a"
    position: [0, 9]
    relative_to: ["email", "bottom-left"]
  - type: circle
    radius: 9
    color: "%accent%"
    position: [316, 38]
    anchor: center
```

```csv
name;role;email;phone;accent
Bob;Designer;bob@example.com;+1 555 0100;#4f7a62
Alice;Developer;alice@example.com;+1 555 0101;#3f5f86
Eve;Manager;eve@example.com;+1 555 0102;#9a5549
```

![Bob business card](assets/business_card_bob.png)
![Alice business card](assets/business_card_alice.png)
![Eve business card](assets/business_card_eve.png)

### Installation

#### Windows

Download and run the installer.

[Download for Windows](https://github.com/julynx/decksmith/releases/latest/download/DeckSmith_Setup.exe)

Once installed, launch DeckSmith from the Start Menu.

#### PyPI (Linux/Universal)

Install DeckSmith with pip (requires Python 3.11 or newer):

```bash
pip install decksmith
```

Launch the graphical interface with:

```bash
decksmith --gui
```

### Creating a project

![New project dialog](assets/ui_welcome.png)

In the GUI, click **New Project** on the welcome screen or **New** in the top header. Choose a destination folder and enter a project name. DeckSmith creates `deck.yaml` and `deck.csv` there.

<details>
<summary>Show CLI Instructions</summary>

Create a folder and run `decksmith init` inside it. This creates two files:

- `deck.yaml` defines the card layout: its canvas, elements, styles, and positions.
- `deck.csv` holds the data for the deck. It is a semicolon-separated table with a header row and one row per card. Columns can be referenced in `deck.yaml` as `%column_name%`.

</details>

Image and font paths in `deck.yaml` are resolved relative to the folder that contains `deck.yaml`.

## Basic syntax

### Writing a deck.yaml spec

A `deck.yaml` file describes one card. DeckSmith renders the same layout once per row of `deck.csv`, replacing macros with each row's values.

```yaml
width: 250
height: 350
background_color: "#ffffff"
elements:
  - type: text
    text: "Hello, world!"
    position: [125, 25]
    anchor: top-center
```

#### Canvas

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `width`, `height` | Yes | - | Canvas size in pixels. |
| `background_color` | No | transparent | Canvas background. Accepts any plain color. |
| `id` | No | - | Name for the canvas, so elements can position relative to it, for example `relative_to: [canvas, top-center]`. Its bounding box is the whole card. |
| `elements` | Yes | - | List of elements. Elements are drawn in list order, so later elements appear on top of earlier ones. |

#### Common element properties

Every element accepts these properties, whatever its type.

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `type` | Yes | - | One of `text`, `image`, `rectangle`, `circle`, `ellipse`, `line`, `polygon`, `regular-polygon`. |
| `id` | No | - | Name that later elements can reference in `relative_to`. |
| `position` | No | `[0, 0]` | `[x, y]` placement in pixels. Lines use `[x1, y1, x2, y2]`. See [Positioning](#positioning-elements). |
| `relative_to` | No | canvas top-left | `[id, anchor]`: reference element and the point on it that `position` is measured from. The referenced element must appear earlier in `elements`, or be the canvas `id`. |
| `anchor` | No | top-left | Point of this element placed at the resolved position: `top-left`, `top-center`, `top-right`, `middle-left`, `center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right`. |
| `opacity` | No | `100` | Opacity percentage for the whole element, from `0` to `100`. |
| `rotation` | No | `0` | Rotation around the element center, in degrees, counter-clockwise. Supported by every element type. |
| `blur` | No | `0` | Gaussian blur radius applied to the whole element. |
| `shadow` | No | - | Drop shadow object: `offset: [x, y]` (default `[0, 0]`), `blur` (default `0`), and `color` (default black, plain color only). Positive offsets move the shadow right and down. The shadow is visible when `offset` or `blur` is nonzero. |

### Positioning elements

![Positioning debug view](assets/positioning_debug.png)

Positioning uses a triad of properties: `position`, `anchor`, and `relative_to`. By default, `anchor` is `top-left`, and `relative_to` is the top-left corner of the canvas. What this means: `position` is a vector from the top-left corner of the card to the top-left corner of the element (the x axis points right and the y axis points down). `anchor` specifies which part of the element this vector is attached to, while `relative_to` selects the reference element and its anchor point.

For example:

```yaml
- type: text
  text: "Subtitle"
  position: [0, 20]
  relative_to: ["title", "bottom-center"]
  anchor: "top-center"
```

This places the subtitle's top-center 20 pixels below the bottom-center of the element with `id: title`. With no `relative_to`, `position: [50, 50]` and `anchor: center` places the element's center at `[50, 50]`.

The nine anchors are:

```text
-------------+---------------+-------------
 top-left    | top-center    | top-right
-------------+---------------+-------------
 middle-left | center        | middle-right
-------------+---------------+-------------
 bottom-left | bottom-center | bottom-right
-------------+---------------+-------------
```

Geometry values also accept percentage strings. Horizontal values resolve against the canvas width and vertical values against the canvas height. Percentages always refer to the canvas, not to the `relative_to` element. Quote them in YAML, for example `position: ["50%", 0]`. Percentages work for `position`, `size`, text `width`, polygon `points`, and `shadow.offset`. Fractional coordinates are rounded to the nearest whole pixel.

### Colors and gradients

![Colors and gradients](assets/colors_gradients.png)

A plain color can be written in three ways:

- A component list `[r, g, b]` or `[r, g, b, a]`, with values from `0` to `255`. Omitted alpha is `255` (opaque).
- A hexadecimal string: `#rgb`, `#rgba`, `#rrggbb`, or `#rrggbbaa`.
- A named color: `black`, `white`, `red`, `green`, `lime`, `blue`, `yellow`, `cyan`, `magenta`, `orange`, `purple`, `pink`, `brown`, `gray`/`grey`, `lightgray`/`lightgrey`, `darkgray`/`darkgrey`, `transparent`.

The fill `color` of text, lines, and shapes can also be a gradient object:

```yaml
color:
  gradient: linear   # or radial
  from: "#ff0000"    # start color
  to: "#0000ff"      # end color
  angle: 45          # optional, linear only
```

- `gradient` must be `linear` or `radial`. `from` and `to` are required plain colors.
- Linear gradients run from `from` to `to`. `angle` is in degrees and defaults to `0` (top to bottom). Positive angles rotate the direction counter-clockwise, so `90` runs left to right.
- Radial gradients run from `from` at the element center outwards to `to` at the edges. They ignore `angle`.

`stroke_color`, `outline_color`, `shadow.color`, and `background_color` accept plain colors only.

## Elements

### Text

![Text styling](assets/text_preview.png)

`type: text`

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `text` | Yes | - | Text to draw. Numbers are converted to strings. |
| `font_path` | No | built-in font | Path to a TTF or OTF font file, or a list of candidate paths tried in order. Relative paths resolve from the project folder. |
| `font_size` | No | `10` | Font size in pixels. |
| `font_variant` | No | - | Named variation of a variable font, such as `Bold`. |
| `width` | No | - | Width limit in pixels for each line. Accepts percentages. |
| `overflow` | No | `wrap` | What happens when text exceeds `width`: `wrap`, `fit`, `crop`, or `overflow`. |
| `align` | No | `left` | Horizontal alignment of lines: `left`, `center`, `right`, or `justify`. `justify` stretches spaces between words on all but the last line and is ignored when `letter_spacing` is set. |
| `line_spacing` | No | `4` | Extra vertical space between lines, in pixels. |
| `letter_spacing` | No | `0` | Extra horizontal space between characters, in pixels. Line wrapping accounts for it. |
| `color` | No | black | Text color. Plain color or gradient. |
| `stroke_width` | No | `0` | Outline width around glyphs, in pixels. |
| `stroke_color` | No | text color | Glyph outline color. Plain color only. |

Set `font_path` for consistent typography across machines.

`overflow` modes:

- `wrap` breaks text into lines that fit within `width`. Without `width` it draws the text unchanged.
- `fit` scales the font down until the text fits within `width`. Requires `width`.
- `crop` cuts off text beyond `width`. Requires `width`.
- `overflow` draws text past `width` unchanged.

The aliases `true`, `1`, and `yes` mean `overflow`; `false`, `0`, and `no` mean `crop`.

```yaml
- type: text
  text: "A short paragraph that wraps."
  font_size: 18
  color: [40, 40, 40]
  width: 200
  overflow: wrap
  align: center
  position: [125, 40]
  anchor: top-center
```

### Images

![Image filters](assets/images_preview.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `path` | Yes | - | Path to an image file, resolved from the project folder. |
| `filters` | No | - | Image filters applied in the order written. |

The `filters` object accepts these filters:

| Filter | Value | Description |
| --- | --- | --- |
| `crop_top`, `crop_bottom`, `crop_left`, `crop_right` | pixels | Trim that many pixels from that edge. Negative values pad that edge with transparent pixels instead. |
| `crop_box` | `[x, y, w, h]` | Keeps that rectangle of the source image. Areas outside the source image are transparent. |
| `resize` | `[w, h]` | Resizes the image. Use `null` for one axis to preserve the aspect ratio, for example `[null, 200]`. |
| `rotate` | degrees (integer) | Rotates counter-clockwise and expands the image box to fit. |
| `flip` | `horizontal` or `vertical` | Flips the image. |
| `opacity` | `0` to `100` | Image opacity percentage. |
| `saturate` | multiplier | Color saturation. `1` leaves it unchanged. |
| `contrast` | multiplier | Contrast. `1` leaves it unchanged. |
| `brightness` | multiplier | Brightness. `1` leaves it unchanged. |
| `greyscale` | `true` or `false` | Converts the image to greyscale when `true`. |
| `blur` | radius in pixels | Gaussian blur. |
| `rounded_corners` | radius in pixels | Rounds the image corners, clearing the area outside the rounded mask to transparency. |

The image's size comes from the file after filters, so use `resize` or `crop_box` to control its dimensions. `anchor` and `relative_to` use the processed image's bounding box.

```yaml
- type: image
  id: portrait
  path: images/portrait.png
  filters:
    crop_box: [0, 0, 400, 400]
    resize: [200, 200]
  position: [125, 100]
  anchor: top-center
  shadow: {offset: [3, 3], blur: 4, color: "#00000080"}
```

### Shapes

![All shapes](assets/shapes_all.png)

Filled shapes accept these properties, in addition to the common element properties:

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `color` | No | no fill | Fill color. Plain color or gradient. |
| `outline_color` | No | no outline | Outline color. Plain color only. |
| `outline_width` | No | `1` | Outline width in pixels. |

Shapes are placed by their bounding box. By default `anchor` is `top-left`, so `position` is the top-left corner of that box. To place a circle or regular polygon by its center, set `anchor: center`.

#### Line

![Line shape](assets/shape_line.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `thickness` | No | `1` | Line width in pixels. |
| `color` | Yes | - | Line color. Plain color or gradient. |

A line connects the two opposite corners given by `position`: `[x1, y1, x2, y2]`. Lines use `color` instead of `outline_color`.

```yaml
- type: line
  position: [50, 100, 200, 100]
  thickness: 3
  color: "#1c3554"
```

`anchor` and `relative_to` use the line's bounding box. With `relative_to`, both endpoints are translated by the referenced anchor point. When `anchor` is set, the line is shifted so the chosen anchor point of its bounding box lands on its first endpoint.

#### Rectangle

![Rectangle shape](assets/shape_rectangle.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `size` | Yes | - | Width and height, `[w, h]`. |
| `corner_radius` | No | `0` | Corner radius in pixels. |
| `corners` | No | - | Four booleans in the order top-left, top-right, bottom-right, bottom-left. `true` rounds that corner and `false` leaves it square. When omitted, all four corners use `corner_radius`. |

```yaml
- type: rectangle
  size: [200, 300]
  color: "#d9c7a7"
  outline_color: "#1c3554"
  outline_width: 3
  position: [25, 25]
```

#### Circle

![Circle shape](assets/shape_circle.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `radius` | Yes | - | Radius in pixels. Its bounding box is a square of side `2 * radius`. |

```yaml
- type: circle
  radius: 50
  color: "#6f8f7b"
  outline_color: "#1c3554"
  outline_width: 3
  position: [125, 175]
  anchor: center
```

#### Ellipse

![Ellipse shape](assets/shape_ellipse.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `size` | Yes | - | Width and height, `[w, h]`. The ellipse is drawn inside that box, tangent to its four sides. |

```yaml
- type: ellipse
  size: [200, 100]
  color: "#c58f72"
  outline_color: "#1c3554"
  outline_width: 3
  position: [25, 40]
```

#### Polygon

![Polygon shape](assets/shape_polygon.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `points` | Yes | - | Vertex list, `[[x, y], ...]`. Points are relative to each other; `position` and `anchor` place the bounding box around them. |

```yaml
- type: polygon
  points: [[0, -100], [30, -30], [100, -30], [40, 20],
           [60, 100], [0, 50], [-60, 100], [-40, 20],
           [-100, -30], [-30, -30]]
  color: "#c2aa6b"
  outline_color: "#1c3554"
  outline_width: 3
  position: [125, 150]
  anchor: center
```

#### Regular polygon

![Regular polygon shape](assets/shape_regular_polygon.png)

| Key | Required | Default | Description |
| --- | --- | --- | --- |
| `radius` | Yes | - | Radius in pixels. Its bounding box is a square of side `2 * radius`. |
| `sides` | Yes | - | Number of sides. |

```yaml
- type: regular-polygon
  radius: 50
  sides: 6
  rotation: 45
  color: "#8a7598"
  outline_color: "#1c3554"
  outline_width: 3
  position: [100, 100]
  anchor: center
```

## Building and exporting

### Build card images

![Build Deck and Export PDF buttons](assets/ui_workbench.png)
![Rendered card output](assets/build_card_output.png)

In the GUI, click **Build Deck** in the right panel. DeckSmith creates the `output` folder with one PNG per CSV row, named `card_1.png`, `card_2.png`, and so on.

<details>
<summary>Show CLI Instructions</summary>

Run `decksmith build`. It reads:

- `deck.yaml` (change with `--spec`)
- `deck.csv` (change with `--data`)

It writes card images to the `output` folder (change with `--output`). If `deck.csv` is missing, it renders a single card from `deck.yaml`.

</details>

### Export as PDF

![Export PDF dialog](assets/ui_export_pdf.png)

In the GUI, click **Export PDF**. The dialog lets you set the filename, card width and height in millimeters, gap, and margins. DeckSmith builds the deck and writes the PDF to the project folder.

<details>
<summary>Show CLI Instructions</summary>

Export a folder of card images to PDF with:

```bash
decksmith export --width 63.5 --height 88.9 --gap 0.2 output
```

- `output` is the folder containing the card images.
- `--width` and `--height` are each card's width and height in millimeters (default `63.5` and `88.9`).
- `--gap` adds a gap in millimeters between cards (default `0`). A small gap makes cutting easier, especially for cards with similar background colors or no border.
- `--margins` sets the horizontal and vertical page margins in millimeters (default `2 2`).
- `--output` sets the PDF path (default `output.pdf`). Cards are laid out on A4 pages.

</details>

## Examples

### Basic example

![Basic example cards](assets/basic_example_cards.png)

`deck.csv` is a UTF-8 semicolon-separated file. The first row holds column names; each following row produces one card. Reference a column anywhere in `deck.yaml` as `%column_name%`. Quote macros in YAML so `%` is not parsed as a directive, for example `text: "%greeting%"`.

An exact macro as a whole value keeps the CSV value's type; a macro inside a longer string is replaced as text. Macros are replaced in all strings, including lists and objects.

```csv
name;greeting;r;g;b
John;Nice to see you again;120;255;140
Alice;Have a great day;255;150;150
```

This `deck.yaml` uses the CSV columns for the text and color of each card:

```yaml
width: 250
height: 350
background_color: [100, 100, 100]
elements:
  - id: name
    type: text
    text: "Hello, %name%"
    font_size: 24
    color: ["%r%", "%g%", "%b%"]
    align: center
    position: [125, 25]
    anchor: top-center
  - id: greeting
    type: text
    text: "%greeting%"
    font_size: 16
    color: ["%r%", "%g%", "%b%"]
    align: center
    width: 200
    position: [0, 25]
    relative_to: ["name", "bottom-center"]
    anchor: top-center
```

### Advanced example

![Jazz Night ticket](assets/ticket_jazz_night.png)

![Soul Revue ticket](assets/ticket_soul_revue.png)

![Latin Lounge ticket](assets/ticket_latin_lounge.png)

A theater ticket with a cropped photo, a colored overlay, perforation notches, rotated text, and a variable font. One CSV row per show sets the text and the ticket color.

```yaml
# Canvas
width: 640
height: 360
background_color: "#151222"

elements:
  # Theater photo
  - id: photo
    type: image
    path: theater.jpg
    position: [40, 50]
    filters:
      crop_box: [0, 120, 960, 446]
      resize: [560, 260]
      rounded_corners: 22

  # Ticket body with a colored gradient overlay
  - id: ticket
    type: rectangle
    size: [560, 260]
    position: [0, 0]
    relative_to: [photo, top-left]
    corner_radius: 22
    color:
      gradient: linear
      from: "%ticket_from%"
      to: "%ticket_to%"
      angle: 90

  # Perforation line and notches
  - type: line
    position: [175, 28, 175, 232]
    relative_to: [ticket, top-left]
    thickness: 2
    color: "#15122266"

  - type: circle
    radius: 16
    position: [175, 0]
    relative_to: [ticket, top-left]
    anchor: center
    color: "#151222"

  - type: circle
    radius: 16
    position: [175, 260]
    relative_to: [ticket, top-left]
    anchor: center
    color: "#151222"

  # Schedule
  - type: text
    text: "%schedule%"
    font_path: noto_sans_jp.ttf
    font_size: 11
    font_variant: Bold
    letter_spacing: 2
    color: "#151222"
    position: [202, 26]
    relative_to: [ticket, top-left]

  # Show title
  - type: text
    text: "%headline%\n%subheadline%"
    font_path: noto_sans_jp.ttf
    font_size: 54
    font_variant: Black
    color: "#151222"
    position: [198, 44]
    relative_to: [ticket, top-left]

  # Show details
  - type: text
    text: "%details%"
    font_path: noto_sans_jp.ttf
    font_size: 13
    font_variant: Medium
    color: "#151222"
    position: [204, 192]
    relative_to: [ticket, top-left]

  # Rotated stub label
  - type: text
    text: "ADMIT ONE"
    font_path: noto_sans_jp.ttf
    font_size: 13
    font_variant: Bold
    letter_spacing: 3
    color: "#151222"
    position: [88, 130]
    relative_to: [ticket, top-left]
    anchor: center
    rotation: 90
```

```csv
headline;subheadline;schedule;details;ticket_from;ticket_to
JAZZ;NIGHT;FRIDAY / 21:00 / ROOM 4;Live quartet · Doors 20:30;#f6c344;#f6c34499
SOUL;REVUE;SATURDAY / 20:30 / MAIN HALL;House band · Doors 20:00;#ef7b5b;#ef7b5b99
LATIN;LOUNGE;SUNDAY / 19:00 / STUDIO B;Trio · Doors 18:30;#4fc3b5;#4fc3b599
```

Save this as `deck.yaml` and replace `theater.jpg` and `noto_sans_jp.ttf` with your own image and font paths, relative to the project folder. Run `decksmith build` to render the three tickets.

Theater photo: Rennes Opéra salle by Pymouss, CC BY-SA 3.0, via Wikimedia Commons.

## Troubleshooting

- **`Element with id '...' not found for relative positioning.`** The referenced `id` is missing or defined later. Define the referenced element earlier in `elements`, or use the canvas `id`.
- **A shape is invisible.** Shapes need `color` or `outline_color`.
- **`Validation error at 'color': missing value for key 'color'` on a line.** Add `color` to the line element.
- **`overflow: fit requires width` or `overflow: crop requires width`.** Set `width` on the text element.
- **`Could not load any font`.** Check `font_path` relative to the folder containing `deck.yaml`.
- **`Unknown image filter`.** Check the filter name spelling.
- **`Image not found`.** Check the image `path` relative to the folder containing `deck.yaml`.
- **A CSV macro appears literally as `%name%`.** Column names are case-sensitive and must match the CSV header exactly.
- **Wrong number of cards or stale data.** Rebuild the deck.
