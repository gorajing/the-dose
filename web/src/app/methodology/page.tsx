import type { Metadata } from "next";
import { MastheadNav, FooterNav } from "@/components/site";

export const metadata: Metadata = {
  title: "Methodology — TheDose",
  description:
    "How we score, what we refuse to score, and where we're wrong. The principles behind every verdict on TheDose.",
};

const DIFFERENTIATORS = [
  {
    n: "01",
    title: "Rate products, not just ingredients.",
    body: "An ingredient's safety depends on the concentration and the product type it shows up in. Salicylic acid at 0.5% in a leave-on moisturizer and 2% in a rinse-off cleanser are not the same thing — and a tool that rates them identically is lying to you. Our ingredient packets carry the dose math; Phase 2 will apply it to finished formulas.",
  },
  {
    n: "02",
    title: "Expose conflicts of interest.",
    body: "We publish the parent company behind every brand we rate. We don't accept paid verification, seals, or tiered listings. When an authority we cite has a disclosed industry relationship (a CIR panelist consults for a supplier), we say so next to the citation.",
  },
  {
    n: "03",
    title: "Track manufacturing byproducts.",
    body: "1,4-dioxane, NDELA, heavy-metal residues and similar process byproducts are not the ingredient itself, but they're what the ingredient can ship with. We list them separately, labeled as manufacturing notes — not alarmist, but not hidden.",
  },
  {
    n: "04",
    title: "Don't penalize effective preservation.",
    body: "A product that grows mold is not a safe product. We rate preservatives on whether they work at the pH and concentration they're used at, and we don't dock points for the mere presence of a preservative — only for unresolved toxicology.",
  },
  {
    n: "05",
    title: "Keep data fresh.",
    body: "Every page carries the date it was last verified and a re-review cadence. When a new CIR opinion, SCCS reassessment, or peer-reviewed paper changes the picture, we rewrite the packet — and we keep the previous version's hash visible.",
  },
];

const SCORING_STEPS: [string, string][] = [
  [
    "Coverage check",
    "Has the ingredient been reviewed by at least one of: CIR, SCCS, CosIng, FDA, or a peer-reviewed safety assessment? If not, tier is Insufficient data.",
  ],
  [
    "Highest-authority verdict",
    "Take the most authoritative explicit verdict available. Regulatory opinions outrank individual papers. CIR outranks a single PubMed entry.",
  ],
  [
    "Concentration sanity check",
    "If the verdict carries a concentration ceiling, compare to typical in-use concentrations for the product classes where it appears. If typical usage is under the ceiling, Safe; if it routinely exceeds, Safe with conditions.",
  ],
  [
    "Byproduct screen",
    "Flag any documented manufacturing byproducts (1,4-dioxane, NDELA, etc.) and list separately. Does not change the tier — changes what the consumer should check on the product.",
  ],
  [
    "Freshness gate",
    "Packet is stamped with today's date. Re-review when a new CIR / SCCS opinion publishes or on trigger events.",
  ],
];

export default function MethodologyPage() {
  return (
    <div>
      <div className="site">
        <MastheadNav current="methodology" />
      </div>

      <section className="site" style={{ padding: "3rem 2rem 0" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">Methodology</div>
            <div
              style={{
                marginTop: "0.4rem",
                fontSize: "0.78rem",
                color: "var(--foreground-muted)",
                lineHeight: 1.45,
              }}
            >
              How we score, what we refuse to score, and where we&apos;re wrong.
            </div>
          </aside>
          <div className="col-main">
            <h1 style={{ marginBottom: "1rem" }}>The dose makes the poison.</h1>
            <p
              style={{
                fontSize: "1.15rem",
                color: "var(--foreground-muted)",
                lineHeight: 1.6,
                maxWidth: "58ch",
              }}
            >
              Five principles sit under every verdict on this site. They are
              load-bearing: change one and the whole directory has to be
              re-examined.
            </p>
          </div>
        </div>
      </section>

      <hr className="rule" style={{ maxWidth: 1240, margin: "3rem auto 2rem" }} />

      <section className="site" style={{ padding: "0 2rem 4rem" }}>
        {DIFFERENTIATORS.map((d) => (
          <div key={d.n} className="doc" style={{ marginBottom: "3rem" }}>
            <aside className="col-byline">
              <div
                style={{
                  fontFamily: "var(--serif)",
                  fontSize: "2rem",
                  color: "var(--foreground-muted)",
                  lineHeight: 1,
                  fontStyle: "italic",
                }}
              >
                {d.n}
              </div>
            </aside>
            <div className="col-main">
              <h2 style={{ marginBottom: "0.6rem" }}>{d.title}</h2>
              <p
                style={{
                  fontSize: "1.05rem",
                  lineHeight: 1.65,
                  color: "var(--foreground)",
                  margin: 0,
                }}
              >
                {d.body}
              </p>
            </div>
          </div>
        ))}
      </section>

      {/* Pullquote */}
      <section className="site" style={{ padding: "0 2rem 4rem" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">The moat</div>
          </aside>
          <div className="col-main">
            <blockquote className="pullquote">
              If we make a claim and can&apos;t produce the excerpt, the page doesn&apos;t publish.
              If a source gets retracted, the packet gets a public errata note, not a
              silent edit.
            </blockquote>
          </div>
        </div>
      </section>

      {/* Scoring engine */}
      <section className="site" style={{ padding: "0 2rem 4rem" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">Scoring engine</div>
            <div
              style={{
                marginTop: "0.4rem",
                fontSize: "0.82rem",
                color: "var(--foreground-muted)",
                lineHeight: 1.45,
              }}
            >
              The decision tree every packet passes through.
            </div>
          </aside>
          <div className="col-main">
            <ol style={{ listStyle: "none", padding: 0, margin: 0 }}>
              {SCORING_STEPS.map(([label, body], i) => (
                <li
                  key={i}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "56px 1fr",
                    gap: "1.25rem",
                    paddingBottom: "1.5rem",
                    marginBottom: "1.5rem",
                    borderBottom:
                      i < SCORING_STEPS.length - 1
                        ? "1px solid var(--border)"
                        : "none",
                  }}
                >
                  <div
                    style={{
                      fontFamily: "var(--mono)",
                      fontSize: "0.82rem",
                      color: "var(--foreground-muted)",
                      paddingTop: "0.25rem",
                    }}
                  >
                    0{i + 1}
                  </div>
                  <div>
                    <h3 style={{ marginBottom: "0.3rem" }}>{label}</h3>
                    <p
                      style={{
                        margin: 0,
                        color: "var(--foreground-muted)",
                        lineHeight: 1.6,
                      }}
                    >
                      {body}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>

      <FooterNav
        left={{ href: "/", label: "← Directory" }}
        right={{ href: "/about", label: "About →" }}
      />
    </div>
  );
}
