#!/usr/bin/env python3
"""Generate diverse, anti-fixation 2-noun concept pairings from an approved Brand Noun List.

Prioritises cross-category collisions, rotates combination techniques and mark types, keeps nouns
balanced so one idea does not hog the batch, warns on abstract buzzwords that fail the closed-eyes
test, and optionally emits a starter nouns.json compatible with `svg_audit.py --noun-spec`.

Usage:
  python3 scripts/noun_matrix.py --nouns arch kiln flame bridge compass cup --banned star bean --count 9
  python3 scripts/noun_matrix.py --spec brief-nouns.json --count 15 --emit-noun-spec round1-nouns.json
  python3 scripts/noun_matrix.py --spec brief-nouns.json --count 12 --json
"""
import argparse
import itertools
import json
import os
import random
import sys
from collections import Counter

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svglib  # noqa: E402,F401  (UTF-8 console setup)

TECHNIQUES = [
    "negative-space cutout",
    "shared outer silhouette",
    "interlocking overlap",
    "letterform fusion",
    "minimal monoline join",
    "focal counter accent",
    "modular rotation / repeat",
]
MARK_TYPES = [
    "pictorial",
    "letterform",
    "negative-space",
    "abstract",
    "emblem",
    "mascot",
]
ABSTRACT_WARNINGS = {
    "trust", "trustworthy", "innovative", "innovation", "modern", "clean", "bold", "premium", "reliable",
    "friendly", "fast", "smart", "synergy", "quality", "awesome", "cool", "trendy", "secure", "security",
    "professional", "growth", "future", "dynamic", "elegant", "simple", "fresh", "creative", "authentic",
    "happy", "calm", "warm", "safe", "strong", "honest", "luxury", "minimal", "playful", "fun", "sleek",
    "connect", "connected", "vision", "success", "excellence", "speed", "power", "harmony", "balance",
}


def load_input(a):
    categories = {}
    approved = []
    banned = set(x.strip().lower() for x in (a.banned or []) if x.strip())
    brand = a.brand or "Brand"
    if a.spec:
        with open(a.spec, encoding="utf-8") as fh:
            data = json.load(fh)
        brand = data.get("brand", brand)
        banned.update(str(x).strip().lower() for x in (data.get("banned") or data.get("kill_list") or []) if str(x).strip())
        if isinstance(data.get("categories"), dict):
            for cat, items in data["categories"].items():
                clean = [str(x).strip().lower() for x in items if str(x).strip()]
                categories[cat] = clean
                approved.extend(clean)
        for x in data.get("approved", []):
            nx = str(x).strip().lower()
            if nx and nx not in approved:
                approved.append(nx)
                categories.setdefault("General", []).append(nx)
    for x in (a.nouns or []):
        nx = x.strip().lower()
        if nx and nx not in approved:
            approved.append(nx)
            categories.setdefault("General", []).append(nx)

    # Deduplicate while keeping first category seen
    noun_cat = {}
    for cat, items in categories.items():
        for n in items:
            if n not in noun_cat:
                noun_cat[n] = cat
    uniq = [n for n in noun_cat if n not in banned]
    return brand, uniq, noun_cat, sorted(banned)


def build_matrix(nouns, noun_cat, count, seed, max_per_noun=None):
    rng = random.Random(seed)
    all_pairs = list(itertools.combinations(nouns, 2))
    rng.shuffle(all_pairs)
    # Cross-category pairs first; tie-break with rng order
    all_pairs.sort(key=lambda p: 0 if noun_cat.get(p[0]) != noun_cat.get(p[1]) else 1)

    if max_per_noun is None:
        max_per_noun = max(2, (count * 2 + max(1, len(nouns)) - 1) // max(1, len(nouns)) + 1)

    chosen = []
    usage = Counter()
    # Greedy diversity pass: minimise combined usage count of both nouns while preferring cross-category
    remaining = list(all_pairs)
    while remaining and len(chosen) < count:
        best_idx = None
        best_key = None
        for idx, (n1, n2) in enumerate(remaining):
            if usage[n1] >= max_per_noun or usage[n2] >= max_per_noun:
                continue
            cross = 0 if noun_cat.get(n1) != noun_cat.get(n2) else 1
            key = (cross, usage[n1] + usage[n2], max(usage[n1], usage[n2]), idx)
            if best_key is None or key < best_key:
                best_key = key
                best_idx = idx
        if best_idx is None:
            # Relax cap only if caller asked for more pairs than cap permits
            max_per_noun += 1
            continue
        pair = remaining.pop(best_idx)
        usage[pair[0]] += 1
        usage[pair[1]] += 1
        chosen.append(pair)

    results = []
    for i, (n1, n2) in enumerate(chosen, 1):
        results.append({
            "id": i,
            "file": f"c{i:02d}.svg",
            "nouns": [n1, n2],
            "categories": [noun_cat.get(n1, "General"), noun_cat.get(n2, "General")],
            "cross_category": noun_cat.get(n1) != noun_cat.get(n2),
            "technique": TECHNIQUES[(i - 1) % len(TECHNIQUES)],
            "mark_type": MARK_TYPES[(i - 1) % len(MARK_TYPES)],
            "prompt": f"Combine '{n1}' + '{n2}' via {TECHNIQUES[(i - 1) % len(TECHNIQUES)]} ({MARK_TYPES[(i - 1) % len(MARK_TYPES)]}).",
        })
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", help="JSON with 'approved' and/or 'categories' and optional 'banned'/'kill_list'")
    ap.add_argument("--nouns", nargs="*", help="inline concrete brand nouns")
    ap.add_argument("--banned", nargs="*", default=[], help="kill-list nouns to exclude")
    ap.add_argument("--brand", help="brand name for headings")
    ap.add_argument("--count", type=int, default=15, help="number of distinct 2-noun concepts to generate (e.g. 3, 9, 15)")
    ap.add_argument("--max-per-noun", type=int, help="override max appearances of any single noun")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--emit-noun-spec", help="write starter JSON compatible with svg_audit.py --noun-spec")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not a.spec and not a.nouns:
        ap.error("provide --spec brief-nouns.json or --nouns ...")

    brand, nouns, noun_cat, banned = load_input(a)
    warnings = [n for n in nouns if n in ABSTRACT_WARNINGS]
    if len(nouns) < 2:
        sys.exit("need at least 2 approved non-banned nouns to build combinations.")

    combos = build_matrix(nouns, noun_cat, a.count, a.seed, a.max_per_noun)

    if a.emit_noun_spec:
        out_spec = {
            "brand": brand,
            "approved": nouns,
            "banned": banned,
            "concepts": {c["file"]: c["nouns"] for c in combos},
        }
        with open(a.emit_noun_spec, "w", encoding="utf-8") as fh:
            json.dump(out_spec, fh, indent=2, ensure_ascii=False)
        print(f"wrote {a.emit_noun_spec} (pass to: svg_audit.py ... --noun-spec {a.emit_noun_spec})", file=sys.stderr)

    if a.json:
        print(json.dumps({
            "brand": brand,
            "approved": nouns,
            "banned": banned,
            "closed_eyes_warnings": warnings,
            "concepts": combos,
        }, indent=2, ensure_ascii=False))
        return 0

    print(f"# Brand Noun Matrix — {brand}  ({len(combos)} distinct combinations from {len(nouns)} approved nouns)")
    if banned:
        print(f"Kill list excluded: {', '.join(banned)}")
    if warnings:
        print(f"▲ Closed-eyes warning — these read as adjectives/abstract words, not picturable objects: {', '.join(warnings)}")
    print()
    for c in combos:
        star = "×" if c["cross_category"] else "·"
        print(f"{c['id']:2d}. [{c['file']}]  {c['nouns'][0]} {star} {c['nouns'][1]:20s}  "
              f"{c['mark_type']:14s}  {c['technique']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
