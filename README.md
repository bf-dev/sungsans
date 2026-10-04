# SungSans

A hybrid typeface combining **LINE Seed KR** (Korean/CJK) and **Lexend** (Latin) into a single, harmonious font family.

Designed by [Insung Cho](https://insu.ng).

---

## Design

SungSans pairs the two fonts with carefully chosen weight mappings so that Korean and Latin text appear visually balanced side by side:

| SungSans | CJK / Slash | Latin |
|----------|-------------|-------|
| **Thin** (100) | LINE Seed KR Thin | Lexend 130 |
| **Regular** (400) | LINE Seed KR Regular | Lexend Light (300) |
| **Bold** (700) | LINE Seed KR Bold | Lexend Medium (500) |

The slash character (`/`) always follows the Seed weight to preserve Korean typographic consistency.

---

## Files

```
fonts/
  ttf/          Source TTF — for desktop / app use
  woff2/        Full WOFF2 — for web use (single file per weight)

webfonts/
  sungsans.css          @font-face using full WOFF2
  sungsans-dynamic.css  @font-face with unicode-range subsets (recommended for web)
  sungsans-tc.css       SungSans TC (traditional Chinese) unicode-range subsets
  subset/       Per-range WOFF2 subsets — browsers download only what's visible
```

---

## Usage

### Option 1 — Full web font (simple)

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/bf-dev/sungsans/webfonts/sungsans.css">
```

```css
body {
  font-family: 'SungSans', sans-serif;
  font-weight: 400;
}
```

### Option 2 — Dynamic subsetting (recommended)

Browsers only download the unicode subsets actually rendered on screen — significantly faster for pages that mix Latin and Korean.

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/bf-dev/sungsans/webfonts/sungsans-dynamic.css">
```

```css
body {
  font-family: 'SungSans', sans-serif;
}

h1 { font-weight: 700; }
p  { font-weight: 400; }
```

### Traditional Chinese — SungSans TC

SungSans has no han glyphs. **SungSans TC** is a companion family cut from **LINE Seed TW** (Thin / Regular / Bold) that covers CJK only. Put it in front of SungSans so Chinese text uses it while Latin and Hangul stay on SungSans:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/bf-dev/sungsans/webfonts/sungsans-dynamic.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/bf-dev/sungsans/webfonts/sungsans-tc.css">
```

```css
body {
  font-family: 'SungSans TC', 'SungSans', sans-serif;
}
```

13,504 code points split into 107 `unicode-range` slices per weight. The slices are ordered by how often each character is used, following Google Fonts' traditional Chinese slicing, so a typical page loads a few hundred KB instead of the full ~6 MB font.

### Self-hosted

1. Copy the `fonts/` and `webfonts/` directories to your project.
2. Adjust the `src` URLs in the CSS files to match your directory layout.

---

## Building from source

Requires Python 3.10+ with `fonttools` and `brotli`:

```sh
pip install fonttools brotli
```

Place the source font directories alongside this repo:

```
LINE_SeedKR_2023.09.06/TTF/
Lexend/static/
Lexend/Lexend-VariableFont_wght.ttf
sungsans/   ← this repo
```

Then run:

```sh
python3 build.py
```

For SungSans TC, also place `LINE_Seed_TW/TTF/` (from [seed.line.me](https://seed.line.me)) alongside the repo and run:

```sh
python3 build_tc.py
```

The slice order comes from `data/traditional-chinese_default.txt`, taken from [googlefonts/nam-files](https://github.com/googlefonts/nam-files) (Apache-2.0).

---

## License

SungSans is released under the [SIL Open Font License 1.1](https://scripts.sil.org/OFL).

This font incorporates:
- **LINE Seed KR** — © LY Corporation
- **LINE Seed TW** (SungSans TC) — © LY Corporation. "LINE Seed TW" is a Reserved Font Name, so the subsets ship as SungSans TC. Full license in `LICENSE-LINE-Seed-TW.txt`.
- **Lexend** — © Bonnie Shaver-Troup & Thomas Jockin ([github.com/googlefonts/lexend](https://github.com/googlefonts/lexend))

Both source fonts are also licensed under OFL 1.1.
