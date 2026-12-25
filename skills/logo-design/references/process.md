# The Design Process in Detail

The stages from brief to final artwork, adapted for an AI designer that works in SVG code as well as for a
human designer with a sketchbook. SKILL.md gives the short version; read this for the details of each stage.

## Contents
1. Stage map
2. Concepting
3. Mood boards and reference gathering
4. Exploration ("sketching") — three stages
5. Development in vector
6. Refinement and gridding
7. Final artwork checklist
8. Working habits

---

## 1. Stage map

| Stage | Output | Gate |
|---|---|---|
| Collaboration / discovery | Brief, criteria, schedule, decision-maker | Brief agreed |
| Concepting | Approved noun list + kill list, noun × noun combos, 20–40 rough ideas | Concepts combine 2+ nouns, zero clichés |
| Exploration | Many rough forms per concept (anti-fixation) | 3 (fast), 6–9 (std) or 12–15 (deep) distinct marks |
| Development | Clean pure B&W vector symbols (no type/colour yet) | Ready to judge on idea & silhouette alone |
| Presentation 1 (checkpoint) | Pure B&W + W&B contact sheet, noun tags, no mockups | User picks 1 (or Top 3 finalists) — no revisions yet |
| Refinement / Round 2 | Optional Top-3 light worlds; optical fixes, shaving, DNA, colour, type, lockups | Approved final mark |
| System & applications | Palette, typefaces, variants, patterns, key applications | System approved |
| Production | Final files, specifications, guidelines | Delivered; audit plan |

Integrate existing equity (colours, shapes, heritage details) during exploration if it's a redesign.

## 2. Concepting

- Begin with the name and a detailed brief — from the brand's big idea down to how it operates.
- The most useful clues are **adjectives** describing the brand; they give abstract visual cues that can become
  symbols. Also mine: the name's letters and meaning, the promise, the audience's world, the product's process
  and materials, place and origin.
- If the name contains a visual (a letter + number with strong shapes, a word that is an object), the concept may be
  hiding in plain sight.
- **Noun × noun combinatorial engine (anti-block & anti-fixation).** Keep the approved concrete Brand Noun List beside
  you. Whenever ideas stall or look too similar, force-combine **two different approved nouns** using negative space,
  shared geometry or overlap — and optionally add one clean focal accent where the silhouette comes alive. No two
  selected concepts may share the exact same noun pair or base silhouette.
- **Rare 1-concept rule.** Only present a single concept for pro-bono / ultra-low-budget work with upfront
  take-it-or-leave-it agreement, or when an undeniable instant breakthrough solves the brief cleanly on the first pass.
- Write each concept as **one sentence** ("A 'T' whose crossbar is a shield's top edge, for a logistics firm whose
  promise is protection"). If it can't be said in a sentence, it won't be understood in a glance.
- Aim for concepts that are clever *and* visually pleasing — marks with a clever idea and sound visual appeal make the
  strongest first impression — while filtering out one-laugh visual gags that won't age well.
- Consider the audience's demographics and culture (colourful/rounded for children; bold for some audiences;
  cultural symbols where relevant) — but the brand strategy decides; a children's product can have an adult identity.

## 3. Mood boards and reference gathering

- Not just logos: include nature, architecture, painting, materials, typography, photography, product details.
- **Look beyond current internet echo chambers.** Contemporary feeds flatten style. Study historical, pre-digital
  print craft (1940s–1960s regional packaging, badges, signage, crests and industrial marks), where 1–3 colour limits
  and ink registration forced bold silhouettes, inventive letter joins and durable geometry.
- **Extract techniques, never templates.** Never take an old badge and swap the name. Isolate *one* craft move — an
  inline stroke, a letter ligature, a negative-space cut, a counter rhythm — and innovate a new form around the
  current brief's nouns.
- Compartmentalise by direction — classic, futuristic/high-tech, colourful, monochrome — and by mark type
  (pictorial, letterform, monogram), each with relevant imagery. Clear boundaries make choices easier.
- Use the library for logo references by technique and subject (`scripts/search_library.py --technique
  negative-space --exemplary`). References are for learning construction and tone — never to be traced.
- Mood boards can be shared with the client to align on style, or kept private; clients can't always foresee how a
  direction will develop, so don't let an early mood preference lock the outcome.

## 4. Exploration — three stages

A human designer does this with pencil and tracing paper; as an AI, do the equivalent with quick descriptions and
rough SVG thumbnails. The logic is the same.

### Stage A — Initial (quantity over quality)
- Pour out ideas with no judgement about clarity, spacing, form or silhouette. Rough strokes, imperfect shapes,
  careless curves. The page should look like a battlefield of half-formed ideas.
- Quantity matters because it lets unexpected accidents happen. For an AI: list **20–40 rough micro-variations**
  across distinct noun pairings (different silhouettes, crops, negative-space merges, angles) before writing final
  SVG paths. **Do not jump straight into vector polishing with idea #1** — iterating endlessly on one geometry only
  yields 50 minor variations of one concept, not real range.
- Rough SVG thumbnails at 64–128 px are ideal: small size forces silhouette thinking. Vectorise every concept you
  present in Round 1 (never present unbuilt sketches as options — ideas that charm in prose or rough lines can collapse
  once translated into strict geometry).

### Stage B — Refinement (from ~30 % to ~60 %)
- Pick the most promising concept by gut feel; it may be only ~30 % of the final. The goal is to reach 50–60 %.
- Redraw it as a reference, then make many similar versions, each trying one new improvement: how elements
  interact, balanced flow, outline, proportion. Compare each version with the previous; keep what works, cut what
  doesn't.

### Stage C — Fine-tuning (clean and precise)
- Trace over the best version repeatedly with small improvements until the form is clean and precise. At the end,
  few formal changes should remain for the vector stage.

Designers who stop at the first acceptable result leave quality on the table. Keep adding and stripping.

## 5. Development in vector

- **Copy, then change.** Before every significant change, duplicate the current version and place it next to the
  previous. When something goes wrong, you can see exactly where. (In SVG work: save `concept-a-v1.svg`, `-v2.svg`
  … and compare them in `scripts/preview_sheet.py --compare`.)
- **Few anchor points.** Anchors have great power; too many make curves lumpy and jagged. Periodically delete
  unnecessary ones. Clean curves come from few, well-placed anchors with handles aligned to the curve's tangent
  (horizontal/vertical handles at extrema).
- **Build with shapes.** Use circles, rectangles and consistent radii to construct and to check curves and corners.
- **Black first.** Develop in solid black on white. Colour comes after the concept is chosen.
- Present at about **80 % finish** — refined enough to judge the idea, not so polished that effort is wasted on a
  direction that gets dropped.

## 6. Refinement and gridding

After a direction is approved:
1. **Alignment**: check that all horizontals and verticals are true (not 1–2° off). Snap near-standard angles to
   standard ones (43° → 45°).
2. **Primitives**: circles perfectly circular, squares square, consistent radii where intended.
3. **Consistency**: stroke weights, gap widths, corner radii, terminal angles.
4. **Optical corrections & shaving**: overshoot, bone effect, irradiation (reversed version), horizontal-stroke
   thinning, optical centre (see `visual-techniques.md`). Run the **slightly-scary shaving pass** and **5-year
   simplification audit** (`principles.md` §4).
5. **Geometric purity**: lock exact proportions — never non-uniformly stretch, condense or skew a pure geometric mark,
   and construct curved badge lettering optically rather than using software warp effects.
6. **Colour**: build palette; test on backgrounds (see `color.md`).
7. **Type & lockups**: finalise wordmark matched to the mark's geometry, spacing and all lockups (see `typography.md`).
8. **Scale & wearable tests**: verify 72 × 72 px avatar, 16 px favicon, sponsor wall and hat test (`testing-checklist.md`).

Don't grid organic curves that don't decompose into circles; leave them.

## 7. Final artwork checklist

- [ ] No duplicate, stray or unnecessary anchor points; no open paths in filled shapes.
- [ ] Angles accurate, especially on the outer silhouette; zero non-uniform `scale(sx, sy)`, `skew` or `preserveAspectRatio="none"` distortion.
- [ ] All text converted to outlines; no live fonts, no `<textPath>`-warped badge lettering, no raster images, no filters or effects in the master.
- [ ] Strokes expanded to fills (unless a deliberately stroke-based variant).
- [ ] Survives 16 px favicon, 72 × 72 px avatar, 1-colour dark sponsor wall and the wearable hat test.
- [ ] Shapes merged/compounded where they should be one shape (no hairline gaps or overlaps that show as seams).
- [ ] Artboard/viewBox tight to the mark with consistent padding; mark centred optically.
- [ ] Colours are exact brand values; one-colour and reversed versions provided.
- [ ] File set matches the agreed deliverables (see `presentation-delivery.md`).
- [ ] Working files archived; versions named clearly.

## 8. Working habits

- Carry a sketchbook (or a notes file): ideas arrive at odd moments and slip away quickly. Photograph interesting
  shapes, architecture, and the negative spaces in signage.
- Experiment outside the brief: work in the opposite of your usual style (colour if you work in black and white,
  lines if you work in solids, messy if you work clean). Accidents — a slipped stroke, a mis-set layer — can be
  exactly what a project was missing.
- Treat client feedback as valuable information, not an attack; clients usually know their business better than
  you. Don't fall in love with your creations, and don't demonise clients.
- Keep your process, not your mood, in charge: rested eyes, side-by-side comparisons, and returning to the brief.
