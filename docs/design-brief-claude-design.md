# TheDose — Design Brief for Claude Design

> Paste everything below into Claude Design (or any design-capable chat).
> Decisions on scope, mood, home-page shape, and inspiration references
> are already filled in below — revise them if Claude Design pushes back
> with a stronger argument, but treat them as the starting point.

---

## 1. What I'm building

**TheDose** is a science-based consumer product safety directory for skincare.
It rates products and ingredients by *dose-contextualized safety* — "the dose
makes the poison" — not by hazard in isolation.

I'm the solo founder. I've shipped the data layer (42 ingredient research
packets, scoring engine, source provenance), and I have a working Next.js 16
prototype of the ingredient detail page. I want you to elevate the design
to feel genuinely editorial and trustworthy — not AI-default, not generic
SaaS dashboard, not EWG alarm-bell red/green.

## 2. Why this exists (the positioning you must encode visually)

Every competitor rates hazard, not safety:

- **EWG** — panics consumers with a 1–10 score, undisclosed methodology,
  brand-paid "Verified" seals. 79% of toxicologists say EWG overstates risk.
- **Yuka / Think Dirty** — opaque scoring, sensationalized.
- **Hwahae (Korea)** — closest spiritual cousin; ingredient-forward,
  but limited to Korean market and doesn't expose its reasoning.

TheDose differentiates on five axes — the design must communicate these
without saying them:

1. **Rate products, not just ingredients** (dose + formulation context).
2. **Expose conflict of interest** (parent companies, paid partnerships).
3. **Track manufacturing byproducts** (1,4-dioxane, NDELA, etc.).
4. **Don't penalize effective preservation** (unlike EWG).
5. **Keep data fresh** — every claim dated and traceable.

The moat is "**Show Your Work**": every claim has a receipt (source, page
reference, excerpt, retrieval date). The design must make this *feel* like
reading a well-sourced New York Times article, not a scored app.

## 3. The audience

Primary: skincare-curious consumer, 25–45, already distrusts EWG but can't
read toxicology papers. Wants a verdict, then wants to see *why*.

Secondary: beauty journalists, formulators, and dermatologists who will
verify claims before linking.

Implication: the design needs two reading modes — **verdict-first skim**
(the tier + one sentence), and **drill-down to primary sources** (receipts,
excerpts, page refs). Both must feel like the same document.

## 4. Existing design system — keep and refine, don't replace

These decisions are load-bearing. Don't throw them out:

**Typography**
- Inter (sans) for everything. Generous letter-spacing on small caps labels.
- Geist Mono for CAS numbers and source identifiers.

**Color tokens (already in `web/src/app/globals.css`)**
```
--background:           #FAFAF8   /* warm white, never pure white */
--foreground:           #1A1A1A
--foreground-muted:     #6B6B6B
--border:               #E5E2DE
--receipts-bg:          #F3F1EE   /* subtle warm gray for "Our Sources" */
--accent:               #2B7A78   /* muted teal — ONE accent color only */
--accent-hover:         #1F5F5D

/* Semantic verdict tiers — never used as decoration */
--safe:           #2D6A4F   --safe-bg:         #F0F7F4   --safe-border:         #B7DBCB
--conditions:     #92400E   --conditions-bg:   #FFFBEB   --conditions-border:   #FCD34D
--insufficient:   #6B7280   --insufficient-bg: #F3F4F6   --insufficient-border: #D1D5DB
```

**Voice rules**
- **No numeric scores anywhere.** Tier labels only: *Safe*, *Safe with
  conditions*, *Insufficient data*, *Concerns identified*.
- **Fixed verdict sentence structure:** "CIR Expert Panel says: Safe as used
  in cosmetics." Authority + verb + verdict. Never Claude's own voice as
  the verdict.
- **Receipts over summaries.** When in doubt, show the source excerpt, not
  a paraphrase.

**Anti-patterns — explicitly reject**
- Gamified scores, progress bars, "Rated 9.2/10"
- Emoji safety icons (🛡️, ✅) or traffic-light circles as the main verdict
- Generic shadcn default (rounded-2xl cards with Inter everywhere, no opinion)
- EWG-style red/green alarm-bell palette
- Glassmorphism, gradients, hero images of serum droppers

## 5. What the data looks like

The frontend reads JSON packets like this (one per ingredient, 42 today,
hundreds soon). A Packet contains:

```ts
ingredient: {
  inci_name, cas_number, common_names[], chemical_formula, ingredient_class
}
coverage_scope: ["cosing", "cir", "pubmed"]       // which sources were checked
sources[]: { title, url, publication_date, authority_level, retrieval_method }
regulatory_entries[]: {
  jurisdiction: "cir" | "cosing" | "sccs" | "fda" | "prop65",
  status: "approved" | "restricted" | "banned" | "not_assessed",
  max_concentration, conditions,
  support_excerpt: { excerpt_text, page_reference, extraction_method }
}
safety_thresholds[]: { product_type, safe_concentration, threshold_source }
byproducts[]: { byproduct_name, formation_process, typical_contamination_level }
evidence: {
  evidence_summary,  // 1–3 paragraphs, consumer-readable
  evidence_quality: "extensive" | "moderate" | "limited" | "none",
  known_concerns[],  // dose-contextualized
  known_benefits[],
  pubmed_pmids[]
}
```

Design for four representative packets (all on branch `phase1-foundation`):

- **Rich:** `niacinamide` — 5 sources, 4 PMIDs, extensive evidence, clean "Safe"
- **Thin:** `sodium-benzoate` — 3 sources, moderate, still Safe
- **Qualified:** `propylene-glycol` — amber "Safe with conditions", 50% use limit
- **Byproducts:** `polysorbate-20` — Safe verdict BUT 1,4-dioxane section present

The design has to degrade gracefully across all four.

## 6. Screens to design

### A. Ingredient detail page — **polish the existing prototype**
Current sections (in order):
1. Header — INCI name, common name, CAS, class
2. Verdict block — "{Authority} says: {verdict}" in tier-colored card
3. What to Know — bulleted `known_benefits`, consumer-readable
4. Concerns — `known_concerns`, shown at same level as benefits (never collapsed)
5. Byproducts — only when `byproducts.length > 0`
6. **Our Sources** (receipts) — gray `#F3F1EE` band, card per source with
   title, date, verification method, excerpt with page ref, outbound link
7. Evidence Profile — source count, evidence quality, PubMed citation count
8. Freshness footer — "Last verified {date}" with a checkmark

What I want from you:
- A sharper visual hierarchy between verdict → body → receipts so the page
  reads like an article, not a dashboard.
- Better typography rhythm — current h1→body jumps are fine but the
  receipts section feels cramped.
- A clearer byproduct treatment — today it's just another section; it
  should feel like a footnote-worthy callout without being alarmist.
- Mobile layout — today it's basically unstyled single-column.

### B. Home page — methodology-forward hero + directory index, stacked

The home page has two jobs. Most traffic will arrive from Google landing
directly on an ingredient page, so the home page is where *referrals,
press, and newsletter visitors* learn why TheDose exists. But going
pure-manifesto kills the "browse" instinct.

Structure:
- **Hero** — single strong proposition, not a wall of text. Must
  front-load the receipts moat with a live counter: "42 ingredients ·
  200+ primary sources · CIR, EU CosIng, PubMed". That one line does
  more positioning work than a paragraph of "our methodology is rigorous."
- **Directory index below the hero** — currently 42 ingredients with
  verdict-colored dots. Grouped by class (humectants, preservatives, UV
  filters, etc.) with per-group counts.

The transition between hero and index must feel like one continuous
document, not two pages welded together. Language bridge matters: the
index heading reads "Browse the 42 ingredients we've sourced so far," not
"Ingredients." This is a real design problem — the seam between pitch
and data is where cheap landing pages reveal themselves.

### C. Methodology / About page
A static page explaining the five differentiators and the scoring engine.
Must feel like a methods section, not marketing copy.

### D. Scope — three pages: ingredient page + home + methodology

Deliberately excluding the future product detail page. The underlying
data model for products isn't live yet (Phase 2), so designing it now
is speculative and will drift from reality by the time it ships. These
three pages are also the right pre-launch teaser to put live at the
packet-800 trigger — enough to explain the thesis, demonstrate the
receipts moat, and let visitors browse real data.

What Phase 2 product pages *will* need from you shows up in §9 as a
rough frame only, not a full mockup.

## 7. Design direction — reference-grade editorial

NYT Magazine long-form meets a methods section. Serifs only for pull
quotes, otherwise all Inter. Heavy whitespace. Typography-driven. It's
the only mood that serves both audiences at once — consumers get
narrative clarity, journalists and formulators get credibility markers.

Considered and rejected:
- *Lab-clinical* — intimidating for the consumer primary audience.
- *Hwahae-modern-Korean* — least differentiated from Yuka / Think Dirty,
  who already occupy that aesthetic with worse data.

**One borrow from Hwahae:** crisp mobile-first card density for the
ingredient directory index on the home page. Editorial everywhere else.
That compartmentalization is deliberate — the index is a browsing surface,
not a reading surface, and it can afford to be denser.

## 8. Inspiration references — five anchors, each solving one problem

- **[Works in Progress](https://worksinprogress.co)** — long-form
  gravity; sans body + serif emphasis; generous whitespace without
  feeling empty.
- **[Asterisk Magazine](https://asteriskmag.com)** — research-journalism
  aesthetic. Their sidebar footnotes map almost directly onto the
  "Our Sources" receipts pattern — study this one carefully.
- **[Stripe Docs](https://docs.stripe.com)** — gold standard for "dense
  but readable" with receipt-like code blocks and restrained color.
- **[Pudding.cool](https://pudding.cool)** — makes research data feel
  narrative, not dashboard. Relevant for how the methodology page
  should read.
- **NYT Interactive methods sections** (e.g. their "How We Analyzed..."
  callouts inside investigations) — "show your work" for readers who
  skim first, then drill.

**Anti-references — explicitly avoid these aesthetics:**
- EWG (alarm-bell red/green, gamified 1–10 score, brand-paid "Verified")
- Yuka / Think Dirty (friendly-mobile-first but sensationalized)
- Any Apple-style gradient-hero product marketing site
- Generic shadcn-default SaaS (rounded-2xl cards, Inter everywhere, no
  opinion — the design equivalent of beige)

## 9. Deliverables I want back

Please produce, in this order:

1. **A mood board paragraph** — 150 words on the direction you're taking
   and why, calling out one specific decision I might disagree with.
2. **Ingredient page** — full mockup for `niacinamide` (rich case) and
   `propylene-glycol` (amber conditions). Desktop + mobile.
3. **Home page** — per scope chosen above.
4. **Component inventory** — the 6–10 reusable pieces (verdict card,
   source card, freshness stamp, tier chip, etc.) with tokens.
5. **One "safer alternative" sketch** — how would a product page
   eventually link outward to alternative products? Just a rough frame
   so I can plan the data model.

Code output is welcome (Next.js 16 App Router + Tailwind v4) but not
required — tight Figma-style mockups with token-accurate colors are fine
for v1. If you output code, match the existing file structure in
`web/src/app/` on branch `phase1-foundation`.

## 10. Hard constraints

- **Static-first.** Site is exported to Cloudflare R2; no client-side
  search infra, no personalization. Any interactivity must degrade
  gracefully to plain HTML.
- **No analytics cookies, no tracking pixels** in the design.
- **Every outbound source link must be visually distinct** from internal
  links (small arrow icon + hover excerpt is the current pattern).
- **Accessibility:** WCAG 2.1 AA minimum. Semantic color must never be
  the sole carrier of meaning — always pair tier color with a label.
- **Trust architecture before public deploy** — the design must not
  overpromise (e.g., don't imply "Verified Safe" when Phase 1 scoring
  can only reach "Generally Safe" due to limited jurisdiction coverage).

---

**End of brief.** If you need anything clarified before starting, ask
questions grouped — don't interview me one field at a time.
