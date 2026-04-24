import Link from "next/link";
import {
  getAllPackets,
  toSlug,
  getVerdictTier,
  getJurisdictionLabel,
} from "@/lib/packets";
import type { Packet } from "@/lib/types";
import { MastheadNav, TierDot, type Tier } from "@/components/site";

export default function Home() {
  const packets = getAllPackets();
  const groups = groupByClass(packets);

  // Tier counts across the whole corpus.
  const tierCounts: Record<Tier, number> = { safe: 0, conditions: 0, insufficient: 0, concerns: 0 };
  for (const p of packets) {
    const t = packetTier(p);
    tierCounts[t] = (tierCounts[t] ?? 0) + 1;
  }

  // Rough source count: total sources across all packets.
  const sourceCount = packets.reduce((n, p) => n + p.sources.length, 0);

  return (
    <div>
      <div className="site">
        <MastheadNav current="home" />
      </div>

      {/* ————— Masthead ————— */}
      <section className="site" style={{ padding: "2rem 2rem 0" }}>
        <div
          style={{
            textAlign: "center",
            borderBottom: "2px solid var(--foreground)",
            paddingBottom: "2rem",
            marginBottom: "0.75rem",
          }}
        >
          <div className="smallcaps" style={{ marginBottom: "0.8rem" }}>
            Volume I · Phase One · April 2026
          </div>
          <h1
            style={{
              fontSize: "4.5rem",
              fontWeight: 500,
              letterSpacing: "-0.028em",
              lineHeight: 1,
              marginBottom: "0.85rem",
            }}
          >
            <span style={{ color: "var(--foreground-muted)", fontWeight: 400 }}>The</span>Dose
          </h1>
          <p
            style={{
              fontFamily: "var(--serif)",
              fontStyle: "italic",
              fontSize: "1.15rem",
              color: "var(--foreground-muted)",
              margin: 0,
            }}
          >
            A science-based directory of skincare ingredient safety — dose first, hazard second.
          </p>
        </div>

        {/* Running foot counter */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "0.85rem 0",
            borderBottom: "1px solid var(--border)",
            fontSize: "0.8rem",
            color: "var(--foreground-muted)",
            fontFamily: "var(--mono)",
            letterSpacing: "0.01em",
            flexWrap: "wrap",
            gap: "0.5rem",
          }}
        >
          <span>{packets.length} ingredients indexed</span>
          <span>{sourceCount} primary sources</span>
          <span>CIR · EU CosIng · SCCS · PubMed · FDA</span>
        </div>
      </section>

      {/* ————— Thesis ————— */}
      <section className="site" style={{ padding: "4rem 2rem 3rem" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">The thesis</div>
          </aside>
          <div className="col-main">
            <p
              style={{
                fontFamily: "var(--serif)",
                fontSize: "1.9rem",
                lineHeight: 1.3,
                letterSpacing: "-0.012em",
                margin: 0,
              }}
            >
              Most ingredient-safety tools rate hazard in isolation. We rate <em>safety in context</em> —
              the concentration, the product type, the authorities that have actually reviewed it,
              and the manufacturing byproducts they checked for. Then we show you exactly
              where every sentence came from.
            </p>
            <hr className="rule-short" style={{ marginTop: "2rem" }} />
            <p style={{ fontSize: "1rem", color: "var(--foreground-muted)", maxWidth: "60ch" }}>
              Every claim on this site is tied to a dated primary source — a CIR monograph,
              a CosIng entry, a peer-reviewed paper with a page reference. No 1-to-10 scores.
              No verified-seal partnerships. No hand-waving about &ldquo;chemicals.&rdquo;
            </p>
            <p style={{ fontSize: "1rem", color: "var(--foreground-muted)", maxWidth: "60ch" }}>
              If the underlying literature doesn&apos;t support a verdict, the page says so — and
              names what would change the answer.
            </p>
          </div>
        </div>
      </section>

      {/* ————— Directory ————— */}
      <section className="site" style={{ padding: "0 2rem 6rem" }}>
        <div className="doc" style={{ marginBottom: "0.5rem" }}>
          <aside className="col-byline">
            <div className="smallcaps">Directory</div>
          </aside>
          <div className="col-main">
            <h2 style={{ marginBottom: "0.6rem" }}>
              Browse the {packets.length} ingredients we&apos;ve sourced so far.
            </h2>
            <p style={{ color: "var(--foreground-muted)", maxWidth: "56ch", marginBottom: "1.25rem" }}>
              Grouped by function. Each entry links to a full packet — verdict,
              regulatory status, known concerns and benefits, and the sources we
              used to write them up.
            </p>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "1rem",
                fontSize: "0.82rem",
                color: "var(--foreground-muted)",
                padding: "0.5rem 0",
              }}
            >
              {(["safe", "conditions", "insufficient"] as Tier[]).map((t) => (
                <span key={t} style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                  <TierDot tier={t} />
                  <span>
                    <strong style={{ color: "var(--foreground)", fontWeight: 500 }}>
                      {tierCounts[t]}
                    </strong>{" "}
                    {t === "safe" && "safe"}
                    {t === "conditions" && "safe with conditions"}
                    {t === "insufficient" && "insufficient data"}
                  </span>
                </span>
              ))}
            </div>
          </div>
        </div>

        <div style={{ marginTop: "2rem" }}>
          {groups.map((g) => (
            <div key={g.label} className="doc" style={{ marginBottom: "3rem" }}>
              <aside className="col-byline">
                <div
                  className="smallcaps"
                  style={{ color: "var(--foreground)", fontWeight: 500 }}
                >
                  {g.label}
                </div>
                <div
                  style={{
                    fontFamily: "var(--mono)",
                    fontSize: "0.78rem",
                    color: "var(--foreground-muted)",
                    marginTop: "0.25rem",
                  }}
                >
                  {g.packets.length} {g.packets.length === 1 ? "ingredient" : "ingredients"}
                </div>
              </aside>
              <div className="col-main" style={{ borderTop: "1px solid var(--foreground)" }}>
                {g.packets.map((p) => {
                  const slug = toSlug(p.ingredient.inci_name);
                  const tier = packetTier(p);
                  const display = titleCase(p.ingredient.common_names[0] ?? p.ingredient.inci_name);
                  const inci = p.ingredient.inci_name;
                  const showInci =
                    inci.toUpperCase() !== display.toUpperCase();
                  const hasByproduct = p.byproducts.length > 0;

                  return (
                    <Link key={slug} href={`/ingredients/${slug}`} className="dir-row">
                      <TierDot tier={tier} />
                      <span className="name">
                        {display}
                        {hasByproduct && (
                          <span
                            title="Manufacturing byproduct tracked"
                            style={{
                              marginLeft: "0.5rem",
                              fontFamily: "var(--mono)",
                              fontSize: "0.68rem",
                              color: "var(--conditions)",
                              border: "1px solid var(--conditions-border)",
                              padding: "0.05rem 0.35rem",
                              borderRadius: 2,
                              letterSpacing: "0.04em",
                              verticalAlign: "middle",
                            }}
                          >
                            byproduct
                          </span>
                        )}
                      </span>
                      <span className="inci">
                        {showInci ? inci : ""}
                      </span>
                      <span className="tier-label">
                        {tier === "safe" && "Safe"}
                        {tier === "conditions" && "With conditions"}
                        {tier === "insufficient" && "Insufficient data"}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        <div
          style={{
            borderTop: "1px solid var(--border)",
            paddingTop: "2rem",
            textAlign: "center",
            color: "var(--foreground-muted)",
            fontSize: "0.88rem",
          }}
        >
          New packets publish weekly.
        </div>
      </section>
    </div>
  );
}

/* ————— Helpers ————— */

interface Group {
  label: string;
  key: string; // for sorting / stability
  packets: Packet[];
}

function groupByClass(packets: Packet[]): Group[] {
  const buckets: Record<string, Packet[]> = {};
  for (const p of packets) {
    const c = p.ingredient.ingredient_class ?? "uncategorized";
    (buckets[c] ??= []).push(p);
  }
  // Order classes by canonical importance (most-recognizable first), then alpha.
  const PRIORITY = [
    "active",
    "humectant",
    "emollient",
    "preservative",
    "surfactant",
    "uv_filter",
    "fragrance",
    "colorant",
    "ph_buffer",
    "thickener_polymer",
    "solvent",
    "mineral_pigment",
    "uncategorized",
  ];
  const groups: Group[] = Object.entries(buckets)
    .map(([key, pkts]) => ({
      key,
      label: classLabel(key),
      packets: pkts.sort((a, b) =>
        a.ingredient.inci_name.localeCompare(b.ingredient.inci_name)
      ),
    }))
    .sort((a, b) => {
      const ai = PRIORITY.indexOf(a.key);
      const bi = PRIORITY.indexOf(b.key);
      if (ai !== -1 && bi !== -1) return ai - bi;
      if (ai !== -1) return -1;
      if (bi !== -1) return 1;
      return a.label.localeCompare(b.label);
    });
  return groups;
}

function classLabel(c: string): string {
  const labels: Record<string, string> = {
    active: "Actives",
    humectant: "Humectants",
    emollient: "Emollients",
    preservative: "Preservatives",
    surfactant: "Surfactants",
    uv_filter: "UV filters",
    fragrance: "Fragrance ingredients",
    colorant: "Colorants",
    ph_buffer: "pH buffers",
    thickener_polymer: "Thickeners & polymers",
    solvent: "Solvents",
    mineral_pigment: "Mineral pigments",
    uncategorized: "Other",
  };
  return labels[c] ?? c.replace(/_/g, " ");
}

function packetTier(p: Packet): Tier {
  if (p.regulatory_entries.length === 0) return "insufficient";
  // Most-restrictive across all entries (matches the schema-fix aggregation).
  let best: Tier = "insufficient";
  const rank: Record<Tier, number> = { safe: 1, conditions: 2, concerns: 3, insufficient: 0 };
  for (const e of p.regulatory_entries) {
    const t = getVerdictTier(e);
    if (rank[t] > rank[best]) best = t;
  }
  return best;
}

function titleCase(s: string): string {
  return s
    .toLowerCase()
    .split(/[\s/]+/)
    .map((w) => {
      if (w.length <= 2 && !w.match(/^[0-9]/)) return w;
      return w.charAt(0).toUpperCase() + w.slice(1);
    })
    .join(" ");
}

// Suppress unused-import warning until we render jurisdiction labels here.
void getJurisdictionLabel;
