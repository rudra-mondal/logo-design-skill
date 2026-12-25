# Presentation, Feedback & Delivery

How to present concepts so they are judged on the right criteria, how to handle feedback and committees, and what
to deliver at the end. Also covers the working relationship (fees, spec work, rights) for users who are designers.

## Contents
1. Presentation rounds
2. Structure of a concept presentation
3. Talking about concepts
4. Feedback, committees and decision-makers
5. Final deliverables
6. The working relationship (for designer users)

---

## 1. Presentation rounds

A typical project has three presentations:
1. **Round 1 — Pure symbol concepts (the checkpoint)** — **3** (fast track), **6–9** (standard) or **12–15**
   (deep/multi-stakeholder) distinct **symbol-only marks in pure black-and-white + reversed white-on-black**
   (`scripts/concept_sheet.py --strict-bw --reversed-grid`). **No colour, no typography, no mockups ("smoke and
   mirrors") and no full systems.** Label the exact approved brand nouns on each card (`--noun-tags`) so clever
   geometry survives internal forwarding. Goal: pick 1 direction (or Top 3 finalists). *(Exception: present **1 concept**
   only for pro-bono / ultra-low-budget work with upfront take-it-or-leave-it agreement, or an instant breakthrough.)*
2. **Round 2 — Refinement / optional Top-3 brand worlds** — expand the chosen mark (or the Top 3 finalists when teams
   want to compare options in context) with colour options researched against competitors, matching-geometry
   typography, patterns and mockups including the **hat test** (`scripts/presentation_board.py --hat-test`).
3. **Final kit** — the approved mark with the full system (palette, typography, variants), key applications, export
   files and usage guidelines.

In a chat with an AI designer, rounds 2 and 3 are often merged once the user picks a single direction and asks for the
kit. Never merge round 1 into the others unless the user explicitly asked you not to check in.

**Why strip colour, type and mockups from Round 1?**
- **Colour** triggers personal vetoes ("I hate orange") that kill strong marks prematurely.
- **Typography & full systems** trigger *Frankensteining* — clients asking to bolt Font A onto Symbol B — and drag
  reviews into long tangents. Showing pure B&W symbols alone keeps mashup requests rare.
- **Mockups** act as smoke and mirrors: glossy polish cannot save a weak core idea.

**Why offer higher volume (6–15) on high-stakes or committee projects?**
Clients naturally want to leave a "fingerprint" on the project. Involving them early on the Brand Noun List and a wide
set of raw B&W vectors satisfies that ownership early — dramatically cutting destructive late-stage revisions and
preventing *"did you try X?"* backtracking. Keep each slide dead simple (**5–10 words + 1 mark** — easy to grasp at a
glance, even if forwarded without you). Make the options genuinely distinct rather than variations of one idea.

## 2. Structure of a concept presentation

For the checkpoint, the concept overview image plus a short chat message is enough (see SKILL.md). For a fuller
client presentation (round 2, or when the user asks for one), use `scripts/presentation_board.py` to generate an HTML board — set `"industry"` (coffee, food, retail, fashion, software, saas, finance, consumer-app, services, event, education, health) or an explicit `"mockups"` list so every context fits the business (`--list-mockups` shows all) — or follow this outline in chat/slides:

1. **Title** — client, project, date, designer(s).
2. **What we heard** — the brief in a few lines: audience, adjectives, the problem, success criteria. This reminds
   everyone of the agreed criteria before they see anything.
3. **Per concept** (one at a time, not all at once):
   - Name the concept and give the **one-sentence idea**.
   - Show the mark large, alone, in black on white.
   - Explain *how it answers the brief* (2–4 bullets). Mention the craft decisions briefly (geometry, custom letters).
   - Show it small (favicon/app icon) and reversed.
   - Show 5–6 **mockups relevant to the business**, in a consistent style (a coffee brand on cups and a storefront,
     a SaaS on an app icon, website header and a conference badge).
4. **Comparison** — all three side by side at the same size.
5. **Recommendation** — which one you recommend and why (the designer is the expert; have a point of view).
6. **Next steps** — what happens after a choice; what feedback you need.

Keep the logo's role in perspective: a logo cannot carry deep brand stories. The aim is to communicate something about
the brand quickly and simply; the rest is the job of the identity system and the brand's actions.

## 3. Talking about concepts

- Lead with the idea and the brief, not with how long it took or which tool was used.
- Tie every choice to criteria: "Rounded terminals because 'approachable' was your first adjective."
- Show the system potential: patterns, icons, motion a concept could generate. A minimal mark often looks too simple
  alone — shown in use, its simplicity becomes an asset that gives the wider identity room to breathe.
- Anticipate objections (resemblance to X, legibility at small size) and address them before they're raised.
- If a client asks for something that conflicts with the brief, return to the brief; explain trade-offs without
  condescension.

## 4. Feedback, committees and decision-makers

- **Never dump a bare PDF.** Always walk the decision-maker through every mark live (or record a short walkthrough
  video if live isn't possible). Dropping unguided options triggers decision anxiety, and letting someone else relay
  your rationale risks killing the strongest mark.
- **Know who decides** and involve them directly in presentations. Feedback relayed through intermediaries loses
  context; decisions made without the decision-maker get reversed.
- **Multi-stakeholder Round 1 voting protocol ("senior voice last"):**
  1. Show each mark briskly in pure B&W (and W&B) with **no comments until the end**.
  2. Close on the labeled comparison grid (`concept_sheet.py --grid-mode --reversed-grid --blind --numeric`).
  3. Enforce **positive-only framing**: *"Only talk about the ones you like — ignore the rest for now."*
  4. Have everyone write their **Top 3 gut picks privately** first (nobody sees anyone else's paper — in the wild,
     nobody stands next to a logo to explain it).
  5. Go around the room sharing favourites, and have the **top decision-maker speak last** so their opinion doesn't
     anchor or poison subordinates into echoing it.
  6. Allow **1–2 days** to sit with the sheet before locking Top 3 finalists — and enforce **no revisions yet** on
     Round 1 picks. Move straight to developing finalists in colour, type and mockups.
- **Evaluate mashup requests honestly.** If a stakeholder asks to combine pieces of two concepts, test it objectively:
  if it genuinely improves the mark, keep it; if it breaks the geometry or looks awful, say so plainly and show why.
- **Committees**: many voices tend toward consensus on the least objectionable (weakest) option, and people conform to
  the loudest opinion. Present to the smallest group that includes the decision-maker; keep focus groups for
  comprehension checks, not taste votes.
- **Value all feedback** — even irritating feedback contains information. Clients usually know their business better
  than the designer. Don't fall in love with your own work, and never demonise the client.
- **Translate feedback into problems**: "Make it bigger" may mean "it lacks presence"; "I don't like the colour" may mean
  "it feels cold". Ask *why* before changing anything.
- **Underpromise and overdeliver**; meet deadlines — reliability builds the trust that lets bolder ideas through.
- **Be strong, not stubborn**: hold the strategic line, concede on details, and remember the designer is the catalyst
  for change — some discomfort is normal. The job is an effective logo, not making everyone feel good.

## 5. Final deliverables

**Master artwork (vector)** — SVG (web/dev), PDF (print), and, when the user has the tools, AI/EPS for printers and
agencies. **Raster** — PNG with transparency (e.g. 512, 1024, 2048 px) and JPG on white for office use.

**Variants** (generate with `scripts/export_variants.py`):
- Full colour, one-colour black, one-colour white (reversed), one-colour brand colour.
- Lockups: horizontal, stacked, symbol-only, wordmark-only (+ with tagline if any).
- Favicon (SVG + 32/48 PNG; ICO if requested), app icon (1024 px square, platform tile), social avatar (circle-safe).

**File naming**: `brand-logo-horizontal-color.svg`, `brand-logo-stacked-white.png`, `brand-symbol-black.svg` …
Organise folders by use: `print/`, `digital/`, `social/`, `source/`.

**Mini guidelines** (at minimum one page, see `templates/brand-guidelines-template.md`): clear space, minimum sizes,
colour codes, approved backgrounds, typefaces, misuse examples, which file to use where (many clients send the digital
RGB file to their printer — spell it out).

**Handover notes**: design rationale (one paragraph per key decision), test results, open items (trademark search,
Pantone proofing, outlines for any remaining type or strokes), and licence notes for fonts used.

Final checklist before sending: see `process.md` §7 and `testing-checklist.md`.

## 6. The working relationship (for designer users)

- **Talk money early**; fees depend on scope (number of concepts, rounds, deliverables, usage/rights, timeline, the
  client's size). Hourly rates suit beginners; experienced designers usually price per project (quick insight is
  the result of years). Raise rates as demand and experience grow.
- **Get paid upfront** (e.g. a deposit before work starts), set revision limits and timelines in writing, and handle
  print costs separately.
- **Avoid spec work** (free pitching/crowdsourcing): it devalues expertise and skips the discovery that makes logos
  good. Pro bono work for causes you believe in is different — choose it deliberately.
- **Rights and ownership**: clarify when rights transfer (usually on full payment), and whether the designer may show
  the work in a portfolio. Unused concepts usually remain the designer's.
- **Originality**: never pass off a light modification of existing work as original. If an unintentional similarity is
  discovered, be honest, fix it, and make it right with the original creator if needed.
- **Stay involved** after launch: offer periodic audits and art direction; it protects the work and brings repeat
  business.
