#!/usr/bin/env python3
"""Build a one-page concept overview (SVG + PNG) to show the user BEFORE any kit is produced.

Each concept gets a card: the artwork large, the same mark at 64 / 32 / 16 px (so scale is judged honestly),
a letter + name, and a one-line idea. Optionally a secondary file per concept (e.g. the lockup) under the symbol.
The PNG is rendered with render_png.py's backends (cairosvg, rsvg-convert, Inkscape, Chrome, Quick Look);
the SVG is always written.

Usage:
  python3 scripts/concept_sheet.py a.svg b.svg c.svg --names "Next Block" "Ranked F" "Forward f" \\
      --notes "One block steps forward: the next move." "An F of ranked priority bars." "The i-dot steps ahead." \\
      --title "Fabbit — logo concepts" --recommend 1 -o concepts.png
  python3 scripts/concept_sheet.py a.svg b.svg c.svg --lockups a-h.svg b-h.svg c-h.svg --greyscale -o round1.png
  python3 scripts/concept_sheet.py *.svg --noun-tags "tree + shield" "book + E" ... \\
      --grid-mode --reversed-grid --strict-bw --blind --numeric -o voting-sheet.png

Show the resulting PNG to the user (view it yourself first), then stop and ask how to proceed.
"""
import argparse
import html
import os
import re
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_variants  # noqa: E402
import render_png  # noqa: E402
import svglib  # noqa: E402


def embed(path, key, x, y, w, h, mono_color=None):
    """Nested <svg> that fits the file into the box; ids are prefixed so several files can coexist."""
    raw = open(path, encoding="utf-8", errors="ignore").read()
    raw = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>", "", raw, flags=re.I)
    if mono_color:
        raw = export_variants.recolor(raw, mono_color)
    raw = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{key}-{m.group(1)}"', raw)
    raw = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{key}-{m.group(1)})", raw)
    raw = re.sub(r'(xlink:href|href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{key}-{m.group(2)}"', raw)
    m = re.search(r"<svg\b[^>]*>", raw)
    tag = m.group(0)
    root_vb = svglib.view_box(svglib.load_svg(path)[1])
    vb = f' viewBox="{root_vb[0]:g} {root_vb[1]:g} {root_vb[2]:g} {root_vb[3]:g}"' if root_vb else ""
    new_tag = re.sub(r'\s(width|height|x|y|viewBox|preserveAspectRatio)\s*=\s*"[^"]*"', "", tag)
    new_tag = new_tag[:-1].rstrip("/") + f'{vb} x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" preserveAspectRatio="xMidYMid meet">'
    return raw.replace(tag, new_tag, 1)


def tag_pill(text, x, y, font, max_w):
    """Render a compact noun-tag pill SVG snippet, truncated gracefully to fit max_w."""
    clean = text.strip()
    if not clean:
        return ""
    est_char = 6.8
    max_chars = max(8, int((max_w - 20) / est_char))
    if len(clean) > max_chars:
        clean = clean[: max_chars - 1].rstrip() + "…"
    pw = min(max_w, max(44, round(len(clean) * est_char + 18)))
    return (f'<rect x="{x:g}" y="{y:g}" width="{pw:g}" height="22" rx="11" fill="#efefea" stroke="#e0e0da" stroke-width="1"/>'
            f'<text x="{x + pw / 2:g}" y="{y + 15:g}" {font} font-size="11" font-weight="600" fill="#4a4a46" '
            f'text-anchor="middle">{html.escape(clean)}</text>')


def wrap(text, limit):
    words, lines, line = text.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > limit and line:
            lines.append(line)
            line = ""
        line += (" " if line else "") + w
    if line:
        lines.append(line)
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="one SVG per concept (usually the symbol)")
    ap.add_argument("--lockups", nargs="*", default=[], help="optional second file per concept (lockup/wordmark)")
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--noun-tags", nargs="*", default=[], help="approved brand-noun label per concept (e.g. 'tree + shield')")
    ap.add_argument("--notes", nargs="*", default=[], help="one-sentence idea per concept (keep to 5-10 words in Round 1)")
    ap.add_argument("--title", default="Logo concepts")
    ap.add_argument("--subtitle", default="Concepts for review — pick a direction (or tell me what you like in each).")
    ap.add_argument("--recommend", type=int, help="1-based index of the recommended concept")
    ap.add_argument("--greyscale", action="store_true", help="show everything in greyscale (first-round rule)")
    ap.add_argument("--strict-bw", action="store_true", help="force pure 1-colour black-on-white artwork (pure Round 1 hygiene)")
    ap.add_argument("--reversed-grid", action="store_true", help="append compact black-on-white & white-on-black comparison grids")
    ap.add_argument("--grid-mode", action="store_true", help="compact contact-sheet layout for 6-15+ symbol concepts")
    ap.add_argument("--blind", action="store_true", help="hide recommendation badge/highlight for unbiased stakeholder voting")
    ap.add_argument("--numeric", action="store_true", help="label concepts 1, 2, 3... instead of A, B, C...")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("-o", "--out", default="concepts.png", help="output .png (an .svg is written next to it)")
    a = ap.parse_args()

    if a.strict_bw and a.lockups:
        print("note: --strict-bw with --lockups — for Round 1 symbol-only review, omit --lockups to avoid type/icon mashups.",
              file=sys.stderr)

    n = len(a.files)
    show_rec = a.recommend if (a.recommend and not a.blind) else None
    mono_fg = "#000000" if a.strict_bw else None
    has_tags = any(t.strip() for t in a.noun_tags)
    label_of = lambda idx: str(idx + 1) if a.numeric else chr(65 + idx)

    W, pad = a.width, 60
    if a.grid_mode:
        cols = min(n, 5) if n >= 5 else min(n, 4 if n == 4 else 3)
        gap = 18
        card_w = (W - 2 * pad - (cols - 1) * gap) / cols
        art_h = max(130, min(200, int(card_w * 0.62)))
        has_lock = False
        lock_h = 0
        card_h = 28 + art_h + 52 + (28 if has_tags else 0) + 74 + (20 if show_rec else 0)
    else:
        cols = min(n, 3)
        gap = 28
        card_w = (W - 2 * pad - (cols - 1) * gap) / cols
        has_lock = bool(a.lockups)
        art_h = 300
        lock_h = 0
        if has_lock:
            ratios = []
            for lp in a.lockups:
                if lp:
                    vb = svglib.view_box(svglib.load_svg(lp)[1])
                    if vb and vb[3]:
                        ratios.append(vb[2] / vb[3])
            # wide lockups fit a short slot; squarish ones (emblems, stacked lockups) need more height
            lock_h = 120 if not ratios or min(ratios) >= 2.2 else (170 if min(ratios) >= 1.4 else 210)
        card_h = 40 + art_h + (lock_h + 24 if has_lock else 0) + 90 + (30 if has_tags else 0) + 150 + (30 if show_rec else 0) + 20

    rows = (n + cols - 1) // cols
    header = 150
    main_H = header + rows * card_h + (rows - 1) * gap + pad

    # Optional dual comparison grid (black on white + white on black) for quick voting and irradiation checks
    rev_H = 0
    if a.reversed_grid:
        gcols = min(n, 5) if n >= 5 else max(1, n)
        grows = (n + gcols - 1) // gcols
        ggap = 12
        cell_w = (W - 2 * pad - (gcols - 1) * ggap) / gcols
        cell_h = max(92, min(140, int(cell_w * 0.56)))
        rev_H = 56 + 2 * (34 + grows * cell_h + (grows - 1) * ggap + 20) + 24
    H = main_H + rev_H

    parts = []
    use_grey_filt = a.greyscale and not a.strict_bw
    filt = ('<defs><filter id="grey"><feColorMatrix type="saturate" values="0"/></filter></defs>' if use_grey_filt else "")
    gattr = ' filter="url(#grey)"' if use_grey_filt else ""
    font = "font-family=\"system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
    parts.append(f'<rect width="{W}" height="{H:g}" fill="#f7f7f4"/>')
    parts.append(f'<text x="{pad}" y="78" {font} font-size="40" font-weight="700" fill="#161616">{html.escape(a.title)}</text>')
    sub = a.subtitle
    if a.blind and sub == "Concepts for review — pick a direction (or tell me what you like in each).":
        sub = "Blind comparison — pick your top 3 favourites silently before discussing."
    parts.append(f'<text x="{pad}" y="116" {font} font-size="20" fill="#6b6b6b">{html.escape(sub)}</text>')

    for i, f in enumerate(a.files):
        r, c = divmod(i, cols)
        x = pad + c * (card_w + gap)
        y = header + r * (card_h + gap)
        rec = show_rec == i + 1
        code = label_of(i)
        name = a.names[i] if i < len(a.names) else os.path.splitext(os.path.basename(f))[0]
        noun_tag = a.noun_tags[i] if i < len(a.noun_tags) else ""
        note = a.notes[i] if i < len(a.notes) else ""

        parts.append(f'<rect x="{x:g}" y="{y:g}" width="{card_w:g}" height="{card_h:g}" rx="{14 if a.grid_mode else 18}" fill="#fff" '
                     f'stroke="{"#161616" if rec else "#e4e4e0"}" stroke-width="{2 if rec else 1}"/>')
        if a.grid_mode:
            inner_x, inner_w = x + 18, card_w - 36
            parts.append(f"<g{gattr}>" + embed(f, f"c{i}", inner_x, y + 20, inner_w, art_h, mono_fg) + "</g>")
            yy = y + 20 + art_h + 10
            # Compact 32 / 16 px scale check
            sx = inner_x
            for s in (32, 16):
                parts.append(f"<g{gattr}>" + embed(f, f"s{i}{s}", sx, yy + (32 - s), s, s, mono_fg) + "</g>")
                parts.append(f'<text x="{sx + s / 2:g}" y="{yy + 44}" {font} font-size="10" fill="#8a8a8a" text-anchor="middle">{s}</text>')
                sx += s + 12
            parts.append(f'<text x="{inner_x + inner_w:g}" y="{yy + 24}" {font} font-size="18" font-weight="700" '
                         f'fill="#161616" text-anchor="end">{html.escape(code)}</text>')
            yy += 58
            if has_tags and noun_tag:
                parts.append(tag_pill(noun_tag, inner_x, yy - 4, font, inner_w))
                yy += 26
            max_chars = max(12, int(inner_w / 7.8))
            tlabel = f"{code} · {name}"
            if len(tlabel) > max_chars:
                tlabel = tlabel[: max_chars - 1].rstrip() + "…"
            parts.append(f'<text x="{inner_x}" y="{yy + 12}" {font} font-size="15" font-weight="700" fill="#161616">{html.escape(tlabel)}</text>')
            if rec:
                parts.append(f'<text x="{inner_x}" y="{yy + 30}" {font} font-size="11" font-weight="700" fill="#161616" '
                             f'letter-spacing="1.2">RECOMMENDED</text>')
                yy += 18
            for k, line in enumerate(wrap(note, max(14, int(inner_w / 7.0)))[:2]):
                parts.append(f'<text x="{inner_x}" y="{yy + 32 + k * 17}" {font} font-size="12" fill="#555">{html.escape(line)}</text>')
        else:
            inner_x, inner_w = x + 30, card_w - 60
            parts.append(f"<g{gattr}>" + embed(f, f"c{i}", inner_x, y + 40, inner_w, art_h, mono_fg) + "</g>")
            yy = y + 40 + art_h
            if has_lock and i < len(a.lockups) and a.lockups[i]:
                yy += 24
                parts.append(f"<g{gattr}>" + embed(a.lockups[i], f"l{i}", inner_x, yy, inner_w, lock_h, mono_fg) + "</g>")
                yy += lock_h
            # small sizes: 64 / 32 / 16 px, as they would appear
            sx = inner_x
            yy += 26
            for s in (64, 32, 16):
                parts.append(f"<g{gattr}>" + embed(f, f"s{i}{s}", sx, yy + (64 - s), s, s, mono_fg) + "</g>")
                parts.append(f'<text x="{sx + s / 2:g}" y="{yy + 84}" {font} font-size="12" fill="#8a8a8a" text-anchor="middle">{s}px</text>')
                sx += s + 26
            yy += 120
            label = f"{code} · {name}"
            parts.append(f'<text x="{inner_x}" y="{yy}" {font} font-size="26" font-weight="700" '
                         f'fill="#161616">{html.escape(label)}</text>')
            if has_tags and noun_tag:
                parts.append(tag_pill(noun_tag, inner_x, yy + 10, font, inner_w))
                yy += 30
            if rec:
                parts.append(f'<text x="{inner_x}" y="{yy + 28}" {font} font-size="15" font-weight="700" fill="#161616" '
                             f'letter-spacing="1.5">RECOMMENDED</text>')
                yy += 28
            for k, line in enumerate(wrap(note, int(inner_w / 9.6))[:3]):
                parts.append(f'<text x="{inner_x}" y="{yy + 34 + k * 26}" {font} font-size="19" fill="#555">{html.escape(line)}</text>')

    if a.reversed_grid:
        gcols = min(n, 5) if n >= 5 else max(1, n)
        grows = (n + gcols - 1) // gcols
        ggap = 12
        cell_w = (W - 2 * pad - (gcols - 1) * ggap) / gcols
        cell_h = max(92, min(140, int(cell_w * 0.56)))
        gy = main_H + 10
        parts.append(f'<line x1="{pad}" y1="{gy:g}" x2="{W - pad}" y2="{gy:g}" stroke="#dcdcd6" stroke-width="1"/>')
        gy += 36
        parts.append(f'<text x="{pad}" y="{gy:g}" {font} font-size="16" font-weight="700" fill="#161616" letter-spacing="0.8">'
                     f'COMPARISON GRID — PICK YOUR TOP 3</text>')
        gy += 14
        for mode_label, bg, fg, stroke, badge_fg in (
            ("BLACK ON WHITE", "#ffffff", "#000000", "#e4e4e0", "#6b6b6b"),
            ("WHITE ON BLACK (REVERSED)", "#111111", "#ffffff", "#262626", "#a8a8a8"),
        ):
            parts.append(f'<text x="{pad}" y="{gy + 16:g}" {font} font-size="11" font-weight="700" fill="#6b6b6b" letter-spacing="1.2">{mode_label}</text>')
            gy += 28
            for i, f in enumerate(a.files):
                r, c = divmod(i, gcols)
                cx = pad + c * (cell_w + ggap)
                cy = gy + r * (cell_h + ggap)
                code = label_of(i)
                parts.append(f'<rect x="{cx:g}" y="{cy:g}" width="{cell_w:g}" height="{cell_h:g}" rx="10" fill="{bg}" stroke="{stroke}" stroke-width="1"/>')
                parts.append(embed(f, f"g{fg[1:]}{i}", cx + 18, cy + 16, cell_w - 36, cell_h - 36, fg))
                parts.append(f'<text x="{cx + 12:g}" y="{cy + cell_h - 9:g}" {font} font-size="12" font-weight="700" fill="{badge_fg}">{html.escape(code)}</text>')
            gy += grows * cell_h + (grows - 1) * ggap + 24

    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{W}" height="{H:g}" viewBox="0 0 {W} {H:g}">{filt}{"".join(parts)}</svg>\n')
    base = os.path.splitext(a.out)[0]
    svg_path = base + ".svg"
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print("wrote", svg_path)
    png_path = base + ".png"
    used = render_png.render(svg_path, png_path, W, int(round(H)))
    if used:
        print(f"wrote {png_path} via {used} — view it, show it to the user, then stop and ask")
    else:
        print("PNG skipped (no renderer; see render_png.py --which) — show the SVG instead")


if __name__ == "__main__":
    main()
