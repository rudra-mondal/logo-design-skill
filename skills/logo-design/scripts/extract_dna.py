#!/usr/bin/env python3
"""Extract measurable Visual DNA from an approved logo SVG (zero dependencies).

Translates a locked black-and-white mark into concrete geometric rules so typography, icon sets,
border radii, photo crops and patterns grow coherently out of the logo instead of clashing with it.

Usage:
  python3 scripts/extract_dna.py final-symbol.svg
  python3 scripts/extract_dna.py final-symbol.svg --json
  python3 scripts/extract_dna.py final-symbol.svg -o visual-dna.md
"""
import argparse
import json
import math
import os
import sys
from collections import Counter

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svg_audit  # noqa: E402
import svglib  # noqa: E402


def _bitmap_metrics(root, box, grid=36):
    """Return (ink_ratio, centroid_dx, centroid_dy, mirror_x, mirror_y, rot180) inside `box`."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if bw <= 0 or bh <= 0:
        return None
    parents = {c: p for p in root.iter() for c in p}
    shapes = []
    total_segs = 0
    for el, m in svglib.iter_shapes(root):
        fill = svglib.resolve_paint(el, parents, "fill")
        if not fill:
            continue
        is_white = fill != "url" and svglib.lightness(fill) > 0.97
        rule = "nonzero"
        node = el
        while node is not None:
            props = svglib.style_props(node)
            fr = props.get("fill-rule", node.get("fill-rule"))
            if fr and fr.strip().lower() in ("evenodd", "nonzero"):
                rule = fr.strip().lower()
                break
            node = parents.get(node)
        rings = []
        for sp in svglib.shape_to_subpaths(el):
            pts = []
            for seg in sp:
                spts = [svglib.apply(m, p) for p in svglib.segment_points(seg, steps=8)]
                pts.extend(spts[:-1] if len(spts) > 1 else spts)
            if len(pts) >= 3:
                total_segs += len(pts)
                if total_segs > 3000:
                    return None
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                rings.append((pts, (min(xs), min(ys), max(xs), max(ys))))
        if rings:
            shapes.append((is_white, rule, rings))
    if not shapes:
        return None

    cells = [[0] * grid for _ in range(grid)]
    ink = 0
    sx = sy = 0.0
    for gy in range(grid):
        py = y0 + (gy + 0.5) * bh / grid
        for gx in range(grid):
            px = x0 + (gx + 0.5) * bw / grid
            val = 0
            for is_white, rule, rings in shapes:
                hit = False
                if rule == "evenodd":
                    parity = False
                    for pts, rbb in rings:
                        if rbb[0] <= px <= rbb[2] and rbb[1] <= py <= rbb[3] and svg_audit._point_in_ring(px, py, pts):
                            parity = not parity
                    hit = parity
                else:
                    wn = 0
                    for pts, rbb in rings:
                        if rbb[0] <= px <= rbb[2] and rbb[1] <= py <= rbb[3]:
                            wn += svg_audit._winding_number(px, py, pts)
                    hit = wn != 0
                if hit:
                    val = 0 if is_white else 1
            cells[gy][gx] = val
            if val:
                ink += 1
                sx += (gx + 0.5) / grid
                sy += (gy + 0.5) / grid
    if ink == 0:
        return None

    def iou(fn):
        inter = union = 0
        for y in range(grid):
            for x in range(grid):
                a = cells[y][x]
                b = fn(x, y)
                if a and b:
                    inter += 1
                if a or b:
                    union += 1
        return round(inter / union, 3) if union else 0.0

    cx, cy = sx / ink, sy / ink
    return {
        "ink_ratio": round(ink / (grid * grid), 3),
        "centroid_offset_x": round(cx - 0.5, 3),
        "centroid_offset_y": round(cy - 0.5, 3),
        "symmetry_mirror_x": iou(lambda x, y: cells[y][grid - 1 - x]),
        "symmetry_mirror_y": iou(lambda x, y: cells[grid - 1 - y][x]),
        "symmetry_rot180": iou(lambda x, y: cells[grid - 1 - y][grid - 1 - x]),
    }


def _segment_length(seg, m):
    kind = seg[0]
    if kind == "L":
        a, b = svglib.apply(m, seg[1]), svglib.apply(m, seg[2])
        return math.hypot(b[0] - a[0], b[1] - a[1])
    pts = [svglib.apply(m, p) for p in svglib.segment_points(seg, steps=12)]
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _recommend_type(shape_family, weight_feel, edge_char, axis_feel):
    if shape_family == "circular":
        return {
            "primary_class": "Geometric sans (circular skeleton) or circular slab serif",
            "details": "Echo round bowls and circular dots subtly (avoid forcing every letter into a raw circle).",
            "pairing_rule": "Pair with one neutral text sans; avoid mixing two slightly different geometric sans faces.",
        }
    if shape_family == "rounded-geometric":
        return {
            "primary_class": "Rounded sans or warm humanist sans",
            "details": "Match terminal softness and open apertures to the mark's corner radius.",
            "pairing_rule": "Contrast a friendly headline face with a clean, neutral body sans.",
        }
    if shape_family == "orthogonal-square":
        return {
            "primary_class": "Neo-grotesque / grotesque sans or clean monospace",
            "details": "Align vertical stem weights and crisp horizontal cuts with the mark's grid rhythm.",
            "pairing_rule": "Keep weights disciplined; avoid decorative scripts that break structural clarity.",
        }
    if shape_family == "diagonal-angular":
        return {
            "primary_class": "Crisp geometric sans or sharp transitional serif",
            "details": f"Subtly mirror the mark's diagonal cut angle on selected terminals ({weight_feel} weight).",
            "pairing_rule": "Keep the wordmark calm and upright if the symbol already carries strong kinetic diagonals.",
        }
    if shape_family == "organic-curved":
        return {
            "primary_class": "Humanist sans, old-style serif, or restrained custom display",
            "details": f"Complement {edge_char} curves with optical warmth and modest stroke contrast.",
            "pairing_rule": "Avoid rigid monospaced or ultra-mechanical faces that fight the organic silhouette.",
        }
    return {
        "primary_class": "Clean humanist or neo-grotesque sans",
        "details": f"Balance {axis_feel} structure with matched stroke weight ({weight_feel}).",
        "pairing_rule": "Limit the identity to two families max; contrast scale and weight rather than clashes.",
    }


def _recommend_pattern(shape_family, angles, sym):
    has_60 = any(abs(a - 60) <= 5 or abs(a - 120) <= 5 for a in angles)
    has_45 = any(abs(a - 45) <= 5 or abs(a - 135) <= 5 for a in angles)
    if shape_family == "circular":
        return {"grid": "concentric / radial", "motif": "cropped rings, quarter-circles or dot cadence echoing the mark"}
    if has_60:
        return {"grid": "triangular / isometric", "motif": "repeating 60-degree facets or hexagonal modules"}
    if has_45:
        return {"grid": "rotated square (diamond)", "motif": "diagonal slices, chevrons or bevelled corners at 45 degrees"}
    if sym and sym.get("symmetry_rot180", 0) >= 0.85:
        return {"grid": "modular rotation", "motif": "rotated repeat of one reduced core fragment"}
    return {"grid": "square / architectural offset", "motif": "cropped counter rhythm, hairline rule or rounded framing corner"}


def extract(path):
    _, root = svglib.load_svg(path)
    vb = svglib.view_box(root)
    geo = svglib.document_geometry(root)
    bb = geo["bbox"] or (vb if vb else (0, 0, 256, 256))
    if bb and vb and len(bb) == 4:
        x0, y0, x1, y1 = bb
    else:
        x0, y0, x1, y1 = 0.0, 0.0, 256.0, 256.0
    bw, bh = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
    size = max(bw, bh)
    aspect = round(bw / bh, 3)

    # Length-weighted curve vs straight + arc/cubic breakdown + radii + strokes
    parents = {c: p for p in root.iter() for c in p}
    straight_len = arc_len = bezier_len = 0.0
    n_straight = n_arc = n_bezier = 0
    radii_norm = []
    stroke_widths = []
    rect_rx_ratios = []
    angle_weights = Counter()

    for el, m in svglib.iter_shapes(root):
        tag = svglib.local(el.tag)
        props = svglib.style_props(el)
        scale_est = math.hypot(m[0], m[1]) or 1.0
        sw_raw = props.get("stroke-width", el.get("stroke-width"))
        stroke_paint = svglib.resolve_paint(el, parents, "stroke")
        if sw_raw and stroke_paint:
            try:
                sw = float(str(sw_raw).replace("px", "").strip()) * scale_est
                if sw > 0:
                    stroke_widths.append(round(sw / size, 4))
            except ValueError:
                pass
        if tag == "rect":
            rw = float(el.get("width", 0) or 0) * scale_est
            rh = float(el.get("height", 0) or 0) * scale_est
            rx = float(el.get("rx", 0) or el.get("ry", 0) or 0) * scale_est
            if rx > 0 and min(rw, rh) > 0:
                rect_rx_ratios.append(round(min(rx, min(rw, rh) / 2) / size, 3))
        if tag == "circle":
            r = float(el.get("r", 0) or 0) * scale_est
            if r > 0:
                radii_norm.append(round(r / size, 3))
        for sp in svglib.shape_to_subpaths(el):
            for seg in sp:
                kind = seg[0]
                length = _segment_length(seg, m)
                if length <= 0:
                    continue
                if kind == "L":
                    n_straight += 1
                    straight_len += length
                    a, b = svglib.apply(m, seg[1]), svglib.apply(m, seg[2])
                    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180
                    bin_ang = int(round(ang / 5.0) * 5) % 180
                    angle_weights[bin_ang] += length
                elif kind == "A":
                    n_arc += 1
                    arc_len += length
                    rx, ry = seg[3][0] * scale_est, seg[3][1] * scale_est
                    if rx > 0:
                        radii_norm.append(round((rx + ry) / 2 / size, 3))
                elif kind in ("C", "Q"):
                    n_bezier += 1
                    bezier_len += length

    total_len = straight_len + arc_len + bezier_len or 1.0
    curve_share = round((arc_len + bezier_len) / total_len, 3)
    arc_share = round(arc_len / total_len, 3)
    bezier_share = round(bezier_len / total_len, 3)
    ortho_len = sum(w for ang, w in angle_weights.items() if ang in (0, 90))
    ortho_share = round(ortho_len / straight_len, 3) if straight_len > 0 else 0.0
    diag_len = sum(w for ang, w in angle_weights.items() if ang not in (0, 90))
    diag_share = round(diag_len / straight_len, 3) if straight_len > 0 else 0.0

    # Top dominant angles snapped nicely (prefer clean 15-degree steps when within 3 degrees)
    top_angles = [ang for ang, _ in angle_weights.most_common(4)]
    if curve_share < 0.2:
        edge_char = "sharp / angular"
    elif curve_share <= 0.6:
        edge_char = "balanced (straight + curved)"
    else:
        edge_char = "curved / fluid"

    if ortho_share >= 0.75:
        axis_feel = "orthogonal (horizontal/vertical dominant)"
    elif diag_share >= 0.25:
        axis_feel = "dynamic diagonal"
    else:
        axis_feel = "mixed-axis"

    bm = _bitmap_metrics(root, (x0, y0, x1, y1))
    ink = bm["ink_ratio"] if bm else None
    if ink is None:
        weight_feel = "stroke/outline-led" if stroke_widths else "unknown"
    elif ink < 0.28:
        weight_feel = "light / airy"
    elif ink <= 0.58:
        weight_feel = "balanced"
    else:
        weight_feel = "bold / heavy"

    # Shape family classification (handles circles encoded as cubic Béziers as well as <circle>/A arcs)
    sym_round = (
        bm is not None
        and 0.85 <= aspect <= 1.18
        and max(bm["symmetry_mirror_x"], bm["symmetry_mirror_y"]) >= 0.88
        and min(bm["symmetry_mirror_x"], bm["symmetry_mirror_y"]) >= 0.72
        and curve_share >= 0.70
    )
    if arc_share >= 0.65 or sym_round:
        shape_family = "circular"
    elif bezier_share >= 0.45 and straight_len / total_len < 0.45:
        shape_family = "organic-curved"
    elif rect_rx_ratios or (curve_share >= 0.22 and ortho_share >= 0.6):
        shape_family = "rounded-geometric"
    elif straight_len / total_len >= 0.75 and ortho_share >= 0.75:
        shape_family = "orthogonal-square"
    elif diag_share >= 0.30:
        shape_family = "diagonal-angular"
    else:
        shape_family = "hybrid"

    unique_radii = sorted(set(round(r, 2) for r in radii_norm + rect_rx_ratios))
    median_rx = round(sorted(rect_rx_ratios)[len(rect_rx_ratios) // 2], 3) if rect_rx_ratios else None
    if median_rx is not None:
        ui_radius_pct = round(min(28.0, max(4.0, median_rx * 100)), 1)
    elif shape_family == "circular":
        ui_radius_pct = 50.0
    elif shape_family == "rounded-geometric":
        ui_radius_pct = 16.0
    elif shape_family in ("orthogonal-square", "diagonal-angular"):
        ui_radius_pct = 4.0
    else:
        ui_radius_pct = 10.0

    median_sw = round(sorted(stroke_widths)[len(stroke_widths) // 2], 4) if stroke_widths else None
    clear_space_unit = round(size * 0.125, 1)  # 1/8 of mark max dimension fallback
    if median_sw and median_sw >= 0.04:
        clear_space_unit = round(median_sw * size * 2, 1)
    nudge_y = round(-bm["centroid_offset_y"] * 0.4, 3) if bm else 0.0
    if abs(nudge_y) < 0.0005:
        nudge_y = 0.0

    return {
        "file": os.path.basename(path),
        "viewBox": list(vb) if vb else None,
        "content_bbox": [round(v, 2) for v in (x0, y0, x1, y1)],
        "aspect": aspect,
        "aspect_class": svglib.aspect_class(aspect),
        "shape_family": shape_family,
        "edge_character": edge_char,
        "axis_feel": axis_feel,
        "weight_feel": weight_feel,
        "circular_bezier_inferred": bool(sym_round and arc_share < 0.65),
        "curve_share": curve_share,
        "arc_share": arc_share,
        "bezier_share": bezier_share,
        "straight_segments": n_straight,
        "arc_segments": n_arc,
        "bezier_segments": n_bezier,
        "dominant_angles_deg": top_angles,
        "ortho_share": ortho_share,
        "diag_share": diag_share,
        "radii_ratios": unique_radii[:8],
        "stroke_width_ratios": sorted(set(round(s, 3) for s in stroke_widths))[:6],
        "colors": svglib.collect_colors(root),
        "anchors": geo["anchors"],
        "bitmap": bm,
        "system_rules": {
            "clear_space_unit_px": clear_space_unit,
            "recommended_ui_radius_pct": ui_radius_pct,
            "recommended_icon_stroke_pct": round((median_sw * 100) if median_sw else (7.0 if weight_feel == "bold / heavy" else 5.5), 1),
            "optical_nudge_y_fraction": nudge_y,
            "typography": _recommend_type(shape_family, weight_feel, edge_char, axis_feel),
            "pattern": _recommend_pattern(shape_family, top_angles, bm),
            "layout_breadcrumb": "Echo the mark's dominant angles, radius ratio and positive/negative rhythm across borders, photo crops and dividers so layouts stay unmistakable without enlarging the logo.",
        },
    }


def format_markdown(dna):
    bm = dna.get("bitmap") or {}
    sr = dna["system_rules"]
    tp = sr["typography"]
    pt = sr["pattern"]
    lines = [
        f"# Visual DNA — {dna['file']}",
        "",
        "## Core geometry",
        f"- **Shape family:** {dna['shape_family']}",
        f"- **Edge character:** {dna['edge_character']} (curves {dna['curve_share']:.0%}: arcs {dna['arc_share']:.0%}, Béziers {dna['bezier_share']:.0%})",
        f"- **Axis feel:** {dna['axis_feel']} (top angles: {', '.join(f'{a}°' for a in dna['dominant_angles_deg']) or 'none'})",
        f"- **Weight feel:** {dna['weight_feel']}" + (f" (filled ink {bm['ink_ratio']:.0%} of content box)" if "ink_ratio" in bm else ""),
        f"- **Footprint:** aspect {dna['aspect']} ({dna['aspect_class']}) · anchors {dna['anchors']}",
    ]
    if dna["radii_ratios"]:
        lines.append(f"- **Radii ratios (vs. mark size):** {', '.join(str(r) for r in dna['radii_ratios'])}")
    if dna["stroke_width_ratios"]:
        lines.append(f"- **Stroke ratios (vs. mark size):** {', '.join(str(s) for s in dna['stroke_width_ratios'])}")
    if bm:
        lines.extend([
            "",
            "## Balance & symmetry",
            f"- **Horizontal mirror IoU:** {bm['symmetry_mirror_x']:.2f} · **Vertical mirror IoU:** {bm['symmetry_mirror_y']:.2f} · **180° rotation IoU:** {bm['symmetry_rot180']:.2f}",
            f"- **Visual centroid offset:** x {bm['centroid_offset_x']:+.3f}, y {bm['centroid_offset_y']:+.3f} (suggested optical vertical nudge: `{sr['optical_nudge_y_fraction']:+.3f}`)",
        ])
    lines.extend([
        "",
        "## Derived identity rules",
        f"- **Matching typography:** {tp['primary_class']}",
        f"  - {tp['details']}",
        f"  - *Pairing rule:* {tp['pairing_rule']}",
        f"- **Pattern seed:** {pt['grid']} — {pt['motif']}",
        f"- **Card / button corner radius:** ~{sr['recommended_ui_radius_pct']}% of element height",
        f"- **Companion icon stroke weight:** ~{sr['recommended_icon_stroke_pct']}% of icon box",
        f"- **Clear-space starting unit:** {sr['clear_space_unit_px']} canvas units",
        f"- **Layout DNA rule:** {sr['layout_breadcrumb']}",
    ])
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg", help="path to the approved logo SVG")
    ap.add_argument("--json", action="store_true", help="output machine-readable JSON")
    ap.add_argument("-o", "--out", help="write output to a file instead of stdout")
    a = ap.parse_args()

    dna = extract(a.svg)
    text = json.dumps(dna, indent=2, ensure_ascii=False) + "\n" if a.json else format_markdown(dna)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote", a.out)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
