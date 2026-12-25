#!/usr/bin/env python3
"""Screen logo SVGs for visual silhouette lookalikes (zero dependencies).

Rasterises SVG geometry to normalised 24×24 binary silhouettes via scanline fill + stroke distance,
then compares intersection-over-union (IoU) and edge-contour cosine similarity against:
  - the bundled 1,400+ logo reference library (cached in your OS temp folder; library stays untouched),
  - custom reference SVGs (--refs), and/or
  - other candidates in the same Round-1 batch (--self-only).

Note: this is a fast shape-similarity screen, NOT a legal trademark clearance search.

Usage:
  python3 scripts/similarity_check.py concept-a.svg
  python3 scripts/similarity_check.py concept-a.svg --include-mirror --top 8
  python3 scripts/similarity_check.py c1.svg c2.svg c3.svg --self-only
  python3 scripts/similarity_check.py concept-a.svg --refs comp1.svg comp2.svg --json
"""
import argparse
import base64
import json
import math
import os
import sys
import tempfile

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svglib  # noqa: E402

GRID = 24
PAD = 1


def _dist_to_seg_sq(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return (px - x1) ** 2 + (py - y1) ** 2
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    cx, cy = x1 + t * dx, y1 + t * dy
    return (px - cx) ** 2 + (py - cy) ** 2


def _rasterize_svg(path, grid=GRID):
    """Return packed bytes (length grid*grid//8) representing the aspect-fit binary silhouette."""
    _, root = svglib.load_svg(path)
    parents = {c: p for p in root.iter() for c in p}
    fills = []
    strokes = []
    bbox = None
    total_pts = 0

    for el, m in svglib.iter_shapes(root):
        fill = svglib.resolve_paint(el, parents, "fill")
        stroke = svglib.resolve_paint(el, parents, "stroke")
        if not fill and not stroke:
            continue
        is_white_fill = bool(fill and fill != "url" and svglib.lightness(fill) > 0.97)
        sw = 0.0
        if stroke:
            props = svglib.style_props(el)
            node = el
            sw_raw = None
            while node is not None:
                p_ = svglib.style_props(node)
                sw_raw = p_.get("stroke-width", node.get("stroke-width"))
                if sw_raw is not None:
                    break
                node = parents.get(node)
            try:
                sw = float(str(sw_raw if sw_raw is not None else 1.0).replace("px", "").strip()) * (math.hypot(m[0], m[1]) or 1.0)
            except ValueError:
                sw = 1.0
            _ = props
        rule = "nonzero"
        node = el
        while node is not None:
            p_ = svglib.style_props(node)
            fr = p_.get("fill-rule", node.get("fill-rule"))
            if fr and fr.strip().lower() in ("evenodd", "nonzero"):
                rule = fr.strip().lower()
                break
            node = parents.get(node)

        rings = []
        for sp in svglib.shape_to_subpaths(el):
            pts = []
            for seg in sp:
                spts = [svglib.apply(m, p) for p in svglib.segment_points(seg, steps=6)]
                pts.extend(spts[:-1] if len(spts) > 1 else spts)
            if not pts:
                continue
            total_pts += len(pts)
            if total_pts > 4000:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            rbb = (min(xs), min(ys), max(xs), max(ys))
            bbox = svglib.union_bbox(bbox, rbb)
            if len(pts) >= 2:
                rings.append((pts, rbb))
        if rings and fill:
            fills.append((is_white_fill, rule, rings))
        if rings and stroke and sw > 0:
            is_white_st = stroke != "url" and svglib.lightness(stroke) > 0.97
            strokes.append((is_white_st, sw * 0.5, rings))

    if not bbox:
        return None
    x0, y0, x1, y1 = bbox
    bw, bh = x1 - x0, y1 - y0
    side = max(bw, bh)
    if side <= 0:
        return None

    inner = grid - 2 * PAD
    scale = inner / side
    ox = (grid - bw * scale) / 2.0 - x0 * scale
    oy = (grid - bh * scale) / 2.0 - y0 * scale

    # Transform to grid space once so scanline tests are fast.
    g_fills = []
    for is_w, rule, rings in fills:
        tr = []
        for pts, _ in rings:
            gp = [(p[0] * scale + ox, p[1] * scale + oy) for p in pts]
            xs = [p[0] for p in gp]
            ys = [p[1] for p in gp]
            tr.append((gp, min(ys), max(ys), min(xs), max(xs)))
        g_fills.append((is_w, rule, tr))

    g_strokes = []
    for is_w, half_w, rings in strokes:
        hw_g = max(0.45, half_w * scale)
        hw_sq = hw_g * hw_g
        segs = []
        for pts, _ in rings:
            gp = [(p[0] * scale + ox, p[1] * scale + oy) for p in pts]
            for i in range(len(gp)):
                a, b = gp[i], gp[(i + 1) % len(gp)]
                if a == b:
                    continue
                segs.append((a[0], a[1], b[0], b[1], min(a[1], b[1]) - hw_g, max(a[1], b[1]) + hw_g))
        if segs:
            g_strokes.append((is_w, hw_sq, segs))

    buf = [0] * (grid * grid)
    # Scanline fill using even-odd or nonzero winding transitions per shape.
    for is_w, rule, tr in g_fills:
        val = 0 if is_w else 1
        y_min = max(0, int(math.floor(min(r[1] for r in tr))))
        y_max = min(grid - 1, int(math.ceil(max(r[2] for r in tr))))
        for gy in range(y_min, y_max + 1):
            py = gy + 0.5
            events = []
            for gp, rymin, rymax, _, _ in tr:
                if py < rymin or py > rymax or len(gp) < 3:
                    continue
                n = len(gp)
                for i in range(n):
                    ax, ay = gp[i]
                    bx, by = gp[(i + 1) % n]
                    if (ay <= py < by) or (by <= py < ay):
                        ix = ax + (py - ay) * (bx - ax) / (by - ay)
                        dir_ = 1 if by > ay else -1
                        events.append((ix, dir_))
            if not events:
                continue
            events.sort(key=lambda e: e[0])
            row_off = gy * grid
            if rule == "evenodd":
                for k in range(0, len(events) - 1, 2):
                    xa = max(0, int(math.floor(events[k][0])))
                    xb = min(grid - 1, int(math.ceil(events[k + 1][0])))
                    for gx in range(xa, xb + 1):
                        if events[k][0] <= gx + 0.5 < events[k + 1][0]:
                            buf[row_off + gx] = val
            else:
                wn = 0
                for k in range(len(events) - 1):
                    wn += events[k][1]
                    if wn != 0:
                        xa = max(0, int(math.floor(events[k][0])))
                        xb = min(grid - 1, int(math.ceil(events[k + 1][0])))
                        for gx in range(xa, xb + 1):
                            if events[k][0] <= gx + 0.5 < events[k + 1][0]:
                                buf[row_off + gx] = val

    for is_w, hw_sq, segs in g_strokes:
        val = 0 if is_w else 1
        for x1, y1, x2, y2, ymin, ymax in segs:
            ya = max(0, int(math.floor(ymin)))
            yb = min(grid - 1, int(math.ceil(ymax)))
            xa = max(0, int(math.floor(min(x1, x2) - math.sqrt(hw_sq))))
            xb = min(grid - 1, int(math.ceil(max(x1, x2) + math.sqrt(hw_sq))))
            for gy in range(ya, yb + 1):
                py = gy + 0.5
                row_off = gy * grid
                for gx in range(xa, xb + 1):
                    if _dist_to_seg_sq(gx + 0.5, py, x1, y1, x2, y2) <= hw_sq:
                        buf[row_off + gx] = val

    if not any(buf):
        return None
    out = bytearray((grid * grid + 7) // 8)
    for i, bit in enumerate(buf):
        if bit:
            out[i >> 3] |= 1 << (i & 7)
    return bytes(out)


def _unpack(packed, grid=GRID):
    total = grid * grid
    return [(packed[i >> 3] >> (i & 7)) & 1 for i in range(total)]


def _mirror(bits, grid=GRID):
    out = [0] * (grid * grid)
    for y in range(grid):
        off = y * grid
        for x in range(grid):
            out[off + grid - 1 - x] = bits[off + x]
    return out


def _rotate90(bits, grid=GRID):
    out = [0] * (grid * grid)
    for y in range(grid):
        for x in range(grid):
            out[x * grid + (grid - 1 - y)] = bits[y * grid + x]
    return out


def _edge_vec(bits, grid=GRID):
    """Binary 4-neighbour contour map for outline cosine similarity."""
    e = [0] * (grid * grid)
    cnt = 0
    for y in range(grid):
        off = y * grid
        for x in range(grid):
            v = bits[off + x]
            if not v:
                continue
            if x == 0 or y == 0 or x == grid - 1 or y == grid - 1 or not (
                bits[off + x - 1] and bits[off + x + 1] and bits[off - grid + x] and bits[off + grid + x]
            ):
                e[off + x] = 1
                cnt += 1
    return e, math.sqrt(cnt) if cnt else 0.0


def _compare_pair(a_bits, a_edge, a_norm, b_bits, b_edge, b_norm):
    inter = union = 0
    for av, bv in zip(a_bits, b_bits):
        if av and bv:
            inter += 1
        if av or bv:
            union += 1
    iou = inter / union if union else 0.0
    edot = sum(1 for av, bv in zip(a_edge, b_edge) if av and bv)
    ecos = edot / (a_norm * b_norm) if (a_norm and b_norm) else 0.0
    score = 0.55 * iou + 0.45 * ecos
    return score, iou, ecos


def _fill_density(bits, grid=GRID):
    inner = (grid - 2 * PAD) ** 2
    return sum(bits) / inner if inner else 0.0


def _cache_path():
    return os.path.join(tempfile.gettempdir(), f"logo-design-simcache-v2-{GRID}.json")


def _library_signature():
    st = os.stat(svglib.CATALOG_PATH)
    return f"{st.st_size}:{int(st.st_mtime)}"


def load_library_index(rebuild=False):
    cpath = _cache_path()
    sig = _library_signature()
    if not rebuild and os.path.exists(cpath):
        try:
            with open(cpath, encoding="utf-8") as fh:
                data = json.load(fh)
            if data.get("sig") == sig and data.get("items"):
                return data["items"]
        except Exception:
            pass

    with open(svglib.CATALOG_PATH, encoding="utf-8") as fh:
        cat = json.load(fh)
    items = {}
    for rec in cat:
        fname = rec["file"]
        full = os.path.join(svglib.LIBRARY_SVG_DIR, fname)
        try:
            packed = _rasterize_svg(full)
        except Exception:
            continue
        if packed:
            bits = _unpack(packed)
            items[fname] = {
                "b64": base64.b64encode(packed).decode("ascii"),
                "density": round(_fill_density(bits), 3),
                "variant": rec.get("variant"),
                "mark_type": rec.get("mark_type"),
                "subject": rec.get("subject") or "",
            }
    try:
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump({"sig": sig, "items": items}, fh, separators=(",", ":"))
    except OSError:
        pass
    return items


def _variants_for(bits, include_mirror, include_rotations):
    out = [("0°", bits)]
    if include_mirror:
        out.append(("mirror", _mirror(bits)))
    if include_rotations:
        r = bits
        for deg in ("90°", "180°", "270°"):
            r = _rotate90(r)
            out.append((deg, r))
    return [(label, b, *_edge_vec(b)) for label, b in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="candidate SVG file(s)")
    ap.add_argument("--refs", nargs="*", default=[], help="custom reference SVG file(s)")
    ap.add_argument("--self-only", action="store_true", help="compare candidate files only against each other")
    ap.add_argument("--variant", choices=("all", "icon", "main"), default="all")
    ap.add_argument("--include-mirror", action="store_true", help="also test horizontally mirrored silhouettes")
    ap.add_argument("--rotations", action="store_true", help="also test 90/180/270-degree rotations")
    ap.add_argument("--include-tiles", action="store_true", help="include solid full-square tile logos in library matches")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--min-score", type=float, default=0.0)
    ap.add_argument("--build-cache", action="store_true", help="prebuild/refresh the temp-folder library silhouette cache")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.build_cache:
        idx = load_library_index(rebuild=True)
        print(f"cached {len(idx)} library silhouettes -> {_cache_path()}")
        if not a.files:
            return 0
    if not a.files:
        ap.error("provide at least one candidate SVG (or --build-cache)")

    cands = []
    for p in a.files:
        packed = _rasterize_svg(p)
        if not packed:
            print(f"skip unreadable/empty SVG: {p}", file=sys.stderr)
            continue
        bits = _unpack(packed)
        cands.append((p, os.path.basename(p), bits, _variants_for(bits, a.include_mirror, a.rotations)))

    # Build reference pool
    pool = []
    skipped_tiles = 0
    cand_is_tile = any(_fill_density(b) >= 0.92 for _, _, b, _ in cands)
    if not a.self_only and not a.refs:
        idx = load_library_index()
        for fname, meta in idx.items():
            if a.variant != "all" and meta.get("variant") != a.variant:
                continue
            if not a.include_tiles and not cand_is_tile and meta.get("density", 0.0) >= 0.92:
                skipped_tiles += 1
                continue
            bits = _unpack(base64.b64decode(meta["b64"]))
            edge, norm = _edge_vec(bits)
            pool.append((fname, bits, edge, norm, meta.get("mark_type") or "", meta.get("subject") or ""))
    for rp in a.refs:
        packed = _rasterize_svg(rp)
        if packed:
            bits = _unpack(packed)
            edge, norm = _edge_vec(bits)
            pool.append((os.path.basename(rp), bits, edge, norm, "custom", ""))

    reports = []
    if a.self_only:
        pairs = []
        for i in range(len(cands)):
            _, name_i, bits_i, _ = cands[i]
            ei, ni = _edge_vec(bits_i)
            for j in range(i + 1, len(cands)):
                _, name_j, _, vars_j = cands[j]
                best = (-1.0, 0.0, 0.0, "0°")
                for lbl, bj, ej, nj in vars_j:
                    sc, iou, ecos = _compare_pair(bits_i, ei, ni, bj, ej, nj)
                    if sc > best[0]:
                        best = (sc, iou, ecos, lbl)
                if best[0] >= a.min_score:
                    pairs.append({
                        "a": name_i, "b": name_j, "score": round(best[0], 3),
                        "iou": round(best[1], 3), "edge_cosine": round(best[2], 3), "orientation": best[3],
                    })
        pairs.sort(key=lambda x: -x["score"])
        if a.json:
            print(json.dumps({"mode": "self-only", "pairs": pairs}, indent=2))
        else:
            print(f"=== Self-similarity check ({len(cands)} concepts)")
            if not pairs:
                print("no pairs above threshold")
            for p in pairs[: a.top]:
                flag = "  [CLOSE — check distinction]" if p["score"] >= 0.72 else ""
                print(f"  {p['score'] * 100:5.1f}%  (IoU {p['iou']:.2f} · edge {p['edge_cosine']:.2f} · {p['orientation']:6s})  "
                      f"{p['a']}  ↔  {p['b']}{flag}")
        return 0

    for full, name, _, variants in cands:
        hits = []
        for rname, rb, re_, rn, mtype, subj in pool:
            if rname == name and os.path.dirname(os.path.abspath(full)) == os.path.abspath(svglib.LIBRARY_SVG_DIR):
                continue
            best = (-1.0, 0.0, 0.0, "0°")
            for lbl, cb, ce, cn in variants:
                sc, iou, ecos = _compare_pair(cb, ce, cn, rb, re_, rn)
                if sc > best[0]:
                    best = (sc, iou, ecos, lbl)
            if best[0] >= a.min_score:
                hits.append({
                    "file": rname, "score": round(best[0], 3), "iou": round(best[1], 3),
                    "edge_cosine": round(best[2], 3), "orientation": best[3],
                    "mark_type": mtype, "subject": subj[:48],
                })
        hits.sort(key=lambda h: -h["score"])
        reports.append({"candidate": name, "pool_size": len(pool), "matches": hits[: a.top]})

    if a.json:
        print(json.dumps({"note": "Shape-similarity screen only — not a trademark clearance search.", "results": reports},
                         indent=2, ensure_ascii=False))
    else:
        for rep in reports:
            extra = f" · {skipped_tiles} solid-square tile(s) skipped" if skipped_tiles else ""
            print(f"\n=== {rep['candidate']}  (screened against {rep['pool_size']} logo(s){extra})")
            for h in rep["matches"]:
                flag = "  ▲ CHECK LOOKALIKE" if h["score"] >= 0.72 else ""
                print(f"  {h['score'] * 100:5.1f}%  IoU {h['iou']:.2f} · edge {h['edge_cosine']:.2f} · "
                      f"{h['orientation']:6s}  {h['file']:30s} {h['subject']}{flag}")
        print("\nNote: silhouette screening against a tech-skewed library is NOT trademark clearance; "
              "run formal trademark + reverse-image searches before launch.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
