import { notFound } from "next/navigation";
import Link from "next/link";
import type { Metadata } from "next";
import {
  getAllPackets,
  getPacketBySlug,
  getPacketVerification,
  getEffectiveVerificationLabel,
  toSlug,
  getVerdictLabel,
  getVerdictTier,
  getJurisdictionLabel,
  formatDate,
} from "@/lib/packets";
import type { PacketVerification } from "@/lib/packets";
import type { Packet, RegulatoryEntry } from "@/lib/types";
import {
  MastheadNav,
  TierChip,
  CoverageScope,
  EvidenceProfile,
  FreshnessStamp,
  SourceCard,
  FooterNav,
  type Tier,
  type ReceiptSource,
} from "@/components/site";

export async function generateStaticParams() {
  return getAllPackets().map((p) => ({ slug: toSlug(p.ingredient.inci_name) }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const packet = getPacketBySlug(slug);
  if (!packet) return { title: "Not Found" };
  const name = titleCase(packet.ingredient.inci_name);
  return {
    title: `${name} — TheDose`,
    description: `Safety assessment for ${name}. Every claim traced to its source.`,
  };
}

const STATUS_RANK: Record<string, number> = {
  banned: 4,
  restricted: 3,
  approved: 2,
  not_assessed: 1,
};

const VERIFIED_SOURCE_STATUSES = new Set([
  "verified_archived",
  "verified_live",
  "verified_document",
]);

function aggregateSourceVerificationStatus(
  excerptChecks: PacketVerification["excerpt_checks"] | undefined,
  sourceId: string,
): string | null {
  const statuses = (excerptChecks ?? [])
    .filter((c) => c.source_id === sourceId)
    .map((c) => c.verification?.status)
    .filter((status): status is string => Boolean(status));

  if (statuses.length === 0) return null;
  if (statuses.includes("mismatch")) return "mismatch";
  if (statuses.includes("page_drift_flagged")) return "page_drift_flagged";

  const allVerified = statuses.every((status) =>
    VERIFIED_SOURCE_STATUSES.has(status),
  );
  if (allVerified) {
    if (statuses.includes("verified_document")) return "verified_document";
    if (statuses.includes("verified_live")) return "verified_live";
    return "verified_archived";
  }

  const allSameStatus = statuses.every((status) => status === statuses[0]);
  return allSameStatus ? statuses[0] : "partial";
}

export default async function IngredientPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const packet = getPacketBySlug(slug);
  if (!packet) notFound();

  const verification = getPacketVerification(slug);
  const tier = packetTier(packet);
  const headlineEntry = mostInformativeEntry(packet.regulatory_entries);
  const groupedRegulatory = groupRegulatoryByJurisdiction(packet.regulatory_entries);

  // Build the receipts band: number sources in order of appearance.
  const receipts: ReceiptSource[] = packet.sources.map((s, i) => {
    // Find the regulatory entry (if any) that cites this source for an excerpt.
    const matching = packet.regulatory_entries.find((e) => e.source_id === s.id);
    const excerpt = matching?.support_excerpt;
    // Per-source verification status from the verification report. The packet-
    // level vLabel is shown above; this surfaces which specific source was
    // verified and how, so users don't have to take the aggregate on faith.
    //
    // Codex P2 (PR #9): verify_sources.py can write ERROR records with no
    // excerpt_checks array, so this lookup must tolerate missing checks. Also
    // aggregate all checks for this source rather than using the first one:
    // one green excerpt should not hide a later mismatch or page drift.
    const verificationStatus = aggregateSourceVerificationStatus(
      verification?.excerpt_checks,
      s.id,
    );
    return {
      n: i + 1,
      authority: authorityFromSource(s.source_type),
      date: s.publication_date ? formatDate(s.publication_date) : null,
      title: shortTitle(s.title),
      excerpt: excerpt?.excerpt_text ?? "",
      pageRef: excerpt?.page_reference ?? null,
      verification: s.verification_method ?? "—",
      verificationStatus,
      url: s.url,
      isPubmed: s.source_type === "pubmed_study",
    };
  });

  const vLabel = verification
    ? getEffectiveVerificationLabel(verification.status, packet)
    : null;

  return (
    <article>
      <div className="site">
        <MastheadNav current="home" />
      </div>

      {/* ————— Header ————— */}
      <section className="site" style={{ padding: "3rem 2rem 0" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps" style={{ marginBottom: "0.35rem" }}>
              Ingredient
            </div>
            {packet.ingredient.cas_number && (
              <div style={{ fontFamily: "var(--mono)", fontSize: "0.78rem" }}>
                CAS {packet.ingredient.cas_number}
              </div>
            )}
            {packet.ingredient.chemical_formula && (
              <div
                style={{
                  fontFamily: "var(--mono)",
                  fontSize: "0.78rem",
                  marginTop: "0.3rem",
                }}
              >
                {packet.ingredient.chemical_formula}
              </div>
            )}
          </aside>
          <div className="col-main">
            <nav
              style={{
                marginBottom: "1.25rem",
                fontSize: "0.85rem",
                color: "var(--foreground-muted)",
              }}
            >
              <Link href="/" className="link-internal">Directory</Link>
              {packet.ingredient.ingredient_class && (
                <>
                  <span style={{ margin: "0 0.5rem" }}>/</span>
                  <span>{formatClass(packet.ingredient.ingredient_class)}</span>
                </>
              )}
            </nav>
            <h1 style={{ marginBottom: "0.6rem" }}>
              {titleCase(packet.ingredient.inci_name)}
            </h1>
            {packet.ingredient.common_names.length > 0 && (
              <p
                style={{
                  color: "var(--foreground-muted)",
                  fontSize: "1.05rem",
                  marginBottom: "1.5rem",
                }}
              >
                Also known as {packet.ingredient.common_names.join(", ")}
              </p>
            )}
            {packet.coverage_scope.length > 0 && (
              <CoverageScope scope={packet.coverage_scope} />
            )}
          </div>
        </div>
      </section>

      <hr className="rule" style={{ maxWidth: 1240, margin: "2.5rem auto" }} />

      {/* ————— Verdict (typographic, left-rule) ————— */}
      <section className="site" style={{ padding: "0 2rem" }}>
        {headlineEntry ? (
          <div className="doc">
            <aside className="col-byline">
              <div className="smallcaps">Verdict by</div>
              <div
                style={{
                  marginTop: "0.35rem",
                  color: "var(--foreground)",
                  fontWeight: 500,
                  fontSize: "0.92rem",
                }}
              >
                {getJurisdictionLabel(headlineEntry.jurisdiction)}
              </div>
              {packet.coverage_scope.length > 1 && (
                <div
                  style={{
                    marginTop: "0.25rem",
                    fontSize: "0.78rem",
                    color: "var(--foreground-muted)",
                    lineHeight: 1.4,
                  }}
                >
                  Synthesized across {packet.coverage_scope.length} regulatory + scientific sources
                </div>
              )}
            </aside>
            <div className="col-main">
              <div
                style={{
                  borderLeft: `2px solid var(--${tier})`,
                  paddingLeft: "1.5rem",
                }}
              >
                <TierChip tier={tier} />
                <p
                  style={{
                    fontFamily: "var(--serif)",
                    fontSize: "2rem",
                    lineHeight: 1.2,
                    letterSpacing: "-0.012em",
                    margin: "1rem 0 0",
                    color: "var(--foreground)",
                    fontWeight: 400,
                  }}
                >
                  &ldquo;{getJurisdictionLabel(headlineEntry.jurisdiction)} says: {getVerdictLabel(headlineEntry).toLowerCase()}.&rdquo;
                </p>
              </div>
              {packet.evidence.evidence_summary && (
                <p
                  style={{
                    marginTop: "2rem",
                    fontSize: "1.08rem",
                    lineHeight: 1.65,
                    maxWidth: "60ch",
                  }}
                >
                  {packet.evidence.evidence_summary}
                </p>
              )}
            </div>
          </div>
        ) : (
          <InsufficientHeadline packet={packet} />
        )}
      </section>

      <hr className="rule" style={{ maxWidth: 1240, margin: "3rem auto" }} />

      {/* ————— What to know + Concerns ————— */}
      {(packet.evidence.known_benefits.length > 0 ||
        packet.evidence.known_concerns.length > 0 ||
        packet.byproducts.length > 0) && (
        <section className="site" style={{ padding: "0 2rem" }}>
          <div className="doc">
            <aside className="col-byline">
              <div className="smallcaps">What to know</div>
            </aside>
            <div className="col-main">
              {packet.evidence.known_benefits.length > 0 && (
                <div style={{ display: "grid", gap: "1.25rem" }}>
                  {packet.evidence.known_benefits.map((b, i) => (
                    <p
                      key={i}
                      style={{
                        fontSize: "1.02rem",
                        lineHeight: 1.65,
                        margin: 0,
                      }}
                    >
                      {cleanCitations(b)}
                    </p>
                  ))}
                </div>
              )}

              {packet.evidence.known_concerns.length > 0 && (
                <>
                  <hr className="rule-short" style={{ marginTop: "2.75rem" }} />
                  <div className="eyebrow">Concerns</div>
                  <ConcernsList concerns={packet.evidence.known_concerns} />
                </>
              )}

              {/* Byproducts — marginalia style */}
              {packet.byproducts.map((bp, i) => (
                <aside key={i} className="marginalia" style={{ marginTop: "2.5rem" }}>
                  <div className="label">Manufacturing note — not the ingredient itself</div>
                  <h3 style={{ fontSize: "1.05rem", marginBottom: "0.5rem" }}>
                    {bp.byproduct_name}
                    {bp.byproduct_cas && (
                      <span
                        style={{
                          color: "var(--foreground-muted)",
                          fontWeight: 400,
                          fontSize: "0.9rem",
                          marginLeft: "0.5rem",
                        }}
                      >
                        · CAS {bp.byproduct_cas}
                      </span>
                    )}
                  </h3>
                  <p style={{ marginBottom: "0.5rem", fontSize: "0.95rem" }}>
                    {bp.formation_process}
                  </p>
                  {bp.typical_contamination_level && (
                    <p
                      style={{
                        marginBottom: 0,
                        fontSize: "0.9rem",
                        color: "var(--foreground-muted)",
                      }}
                    >
                      Typical level: {bp.typical_contamination_level}
                    </p>
                  )}
                </aside>
              ))}
            </div>
          </div>
        </section>
      )}

      {packet.regulatory_entries.length > 0 && (
        <>
          <hr className="rule" style={{ maxWidth: 1240, margin: "3rem auto" }} />

          {/* ————— Regulatory table ————— */}
          <section className="site" style={{ padding: "0 2rem" }}>
            <div className="doc">
              <aside className="col-byline">
                <div className="smallcaps">Regulatory</div>
                <div
                  style={{
                    marginTop: "0.4rem",
                    fontSize: "0.82rem",
                    color: "var(--foreground-muted)",
                    lineHeight: 1.45,
                  }}
                >
                  Status across jurisdictions we track.
                </div>
              </aside>
              <div className="col-main">
                <div style={{ borderTop: "1px solid var(--border)" }}>
                  {Object.entries(groupedRegulatory).map(([jur, entries]) => (
                    <RegulatoryRow key={jur} jurisdiction={jur} entries={entries} />
                  ))}
                </div>
              </div>
            </div>
          </section>
        </>
      )}

      {/* ————— Receipts band ————— */}
      {receipts.length > 0 && (
        <section className="site" style={{ padding: "0 2rem" }}>
          <div className="receipts-band">
            <div className="doc">
              <aside className="col-byline">
                <div className="smallcaps">Our sources</div>
                <div
                  style={{
                    marginTop: "0.45rem",
                    fontSize: "0.82rem",
                    color: "var(--foreground-muted)",
                    lineHeight: 1.45,
                  }}
                >
                  Every claim above is tied to a specific source here. Excerpts are quoted verbatim.
                </div>
                {vLabel && (
                  <div
                    style={{
                      marginTop: "0.6rem",
                      fontSize: "0.78rem",
                    }}
                    className={vLabel.color}
                  >
                    {vLabel.text}
                  </div>
                )}
              </aside>
              <div className="col-main">
                <div style={{ display: "grid", gap: "1rem" }}>
                  {receipts.map((s) => (
                    <SourceCard key={s.n} source={s} />
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* ————— Evidence profile + freshness ————— */}
      <section className="site" style={{ padding: "3rem 2rem 5rem" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">Evidence profile</div>
          </aside>
          <div className="col-main">
            <EvidenceProfile
              sourceCount={packet.sources.length}
              pubmedCount={packet.evidence.pubmed_pmids.length}
              quality={packet.evidence.evidence_quality}
            />
            <div
              style={{
                marginTop: "2rem",
                display: "flex",
                gap: "1rem",
                flexWrap: "wrap",
                alignItems: "center",
              }}
            >
              <FreshnessStamp
                date={formatDate(packet.research_metadata.last_researched_at)}
              />
              <span style={{ fontSize: "0.85rem", color: "var(--foreground-muted)" }}>
                Re-reviewed when a new CIR / SCCS opinion publishes.
              </span>
            </div>
          </div>
        </div>
      </section>

      <FooterNav
        left={{ href: "/", label: "← Back to directory" }}
        right={{ href: "/methodology", label: "How we score →" }}
      />
    </article>
  );
}

/* ————— Subcomponents ————— */

// Length-based variant: short soft-signal entries render as compact bullets,
// long claim-check / editorial entries render as paragraph blocks with more
// breathing room. The substantive marketing-vs-evidence content shouldn't
// look like a generic warning. Threshold: 200 chars (covers the divide
// between one-liner soft signals and full editorial commentary).
const CONCERN_LONG_THRESHOLD = 200;

function ConcernsList({ concerns }: { concerns: string[] }) {
  const cleaned = concerns.map((c) => cleanCitations(c));
  const shortEntries: string[] = [];
  const longEntries: string[] = [];
  for (const c of cleaned) {
    (c.length >= CONCERN_LONG_THRESHOLD ? longEntries : shortEntries).push(c);
  }

  return (
    <div style={{ marginTop: "0.5rem" }}>
      {shortEntries.length > 0 && (
        <ul
          style={{
            margin: 0,
            padding: 0,
            listStyle: "none",
            display: "grid",
            gap: "0.55rem",
          }}
        >
          {shortEntries.map((c, i) => (
            <li
              key={`s-${i}`}
              style={{
                fontSize: "0.95rem",
                lineHeight: 1.55,
                color: "var(--foreground)",
                paddingLeft: "1rem",
                textIndent: "-1rem",
              }}
            >
              · {c}
            </li>
          ))}
        </ul>
      )}
      {longEntries.length > 0 && (
        <div
          style={{
            display: "grid",
            gap: "1.5rem",
            marginTop: shortEntries.length > 0 ? "1.5rem" : 0,
          }}
        >
          {longEntries.map((c, i) => (
            <p
              key={`l-${i}`}
              style={{
                fontSize: "1.05rem",
                lineHeight: 1.7,
                margin: 0,
                paddingLeft: "1rem",
                borderLeft: "2px solid var(--border-strong)",
              }}
            >
              {c}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}

function InsufficientHeadline({ packet }: { packet: Packet }) {
  return (
    <div className="doc">
      <aside className="col-byline">
        <div className="smallcaps">Evidence status</div>
      </aside>
      <div className="col-main">
        <div
          style={{
            borderLeft: "2px solid var(--insufficient)",
            paddingLeft: "1.5rem",
          }}
        >
          <TierChip tier="insufficient" />
          <p
            style={{
              fontFamily: "var(--serif)",
              fontSize: "2rem",
              lineHeight: 1.2,
              letterSpacing: "-0.012em",
              margin: "1rem 0 0",
              color: "var(--foreground)",
              fontWeight: 400,
            }}
          >
            &ldquo;No regulator has issued a verdict on this ingredient.&rdquo;
          </p>
        </div>
        {packet.evidence.evidence_summary && (
          <p
            style={{
              marginTop: "2rem",
              fontSize: "1.08rem",
              lineHeight: 1.65,
              maxWidth: "60ch",
            }}
          >
            {packet.evidence.evidence_summary}
          </p>
        )}
      </div>
    </div>
  );
}

function RegulatoryRow({
  jurisdiction,
  entries,
}: {
  jurisdiction: string;
  entries: RegulatoryEntry[];
}) {
  const isMulti = entries.length > 1;
  const headline = entries.reduce((best, e) =>
    (STATUS_RANK[e.status] ?? 0) > (STATUS_RANK[best.status] ?? 0) ? e : best,
    entries[0],
  );

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "140px 1fr",
        gap: "1.25rem",
        padding: "1rem 0",
        borderBottom: "1px solid var(--border)",
        alignItems: "baseline",
      }}
    >
      <div
        style={{
          fontFamily: "var(--mono)",
          fontSize: "0.82rem",
          color: "var(--foreground-muted)",
          letterSpacing: "0.02em",
        }}
      >
        {getJurisdictionLabel(jurisdiction)}
      </div>
      <div>
        <div style={{ fontWeight: 500, marginBottom: "0.15rem" }}>
          {isMulti ? "Restricted — limits vary by context" : statusLabel(headline)}
        </div>
        {isMulti ? (
          <ul
            style={{
              margin: "0.4rem 0 0",
              padding: 0,
              listStyle: "none",
              fontSize: "0.9rem",
              color: "var(--foreground-muted)",
              lineHeight: 1.55,
            }}
          >
            {entries.map((e, i) => (
              <li key={i} style={{ paddingLeft: "1rem", textIndent: "-1rem" }}>
                · {e.max_concentration != null && (
                  <span style={{ fontFamily: "var(--mono)", color: "var(--foreground)" }}>
                    {e.max_concentration}%
                  </span>
                )}{" "}
                {e.conditions ?? "(no condition specified)"}
              </li>
            ))}
          </ul>
        ) : (
          <>
            {headline.max_concentration != null && (
              <div
                style={{
                  fontSize: "0.9rem",
                  color: "var(--foreground-muted)",
                  marginBottom: "0.2rem",
                }}
              >
                Use limit:{" "}
                <span style={{ fontFamily: "var(--mono)", color: "var(--foreground)" }}>
                  {headline.max_concentration}%
                </span>
              </div>
            )}
            {headline.conditions && (
              <div
                style={{
                  fontSize: "0.9rem",
                  color: "var(--foreground-muted)",
                  lineHeight: 1.45,
                }}
              >
                {headline.conditions}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

/* ————— Helpers ————— */

function packetTier(packet: Packet): Tier {
  if (packet.regulatory_entries.length === 0) return "insufficient";
  let bestTier: Tier = "insufficient";
  const rank: Record<Tier, number> = { safe: 1, conditions: 2, concerns: 3, insufficient: 0 };
  for (const e of packet.regulatory_entries) {
    const t = getVerdictTier(e);
    if (rank[t] > rank[bestTier]) bestTier = t;
  }
  return bestTier;
}

function mostInformativeEntry(
  entries: RegulatoryEntry[],
): RegulatoryEntry | undefined {
  let best: RegulatoryEntry | undefined;
  let bestRank = -1;
  for (const e of entries) {
    const r = STATUS_RANK[e.status] ?? 0;
    if (r > bestRank) {
      bestRank = r;
      best = e;
    }
  }
  return best;
}

function groupRegulatoryByJurisdiction(
  entries: RegulatoryEntry[],
): Record<string, RegulatoryEntry[]> {
  const out: Record<string, RegulatoryEntry[]> = {};
  for (const e of entries) {
    (out[e.jurisdiction] ??= []).push(e);
  }
  // Sort jurisdictions: most-informative first.
  const ordered = Object.keys(out).sort((a, b) => {
    const aMax = Math.max(...out[a].map((e) => STATUS_RANK[e.status] ?? 0));
    const bMax = Math.max(...out[b].map((e) => STATUS_RANK[e.status] ?? 0));
    if (aMax !== bMax) return bMax - aMax;
    return a.localeCompare(b);
  });
  const result: Record<string, RegulatoryEntry[]> = {};
  for (const k of ordered) result[k] = out[k];
  return result;
}

function statusLabel(e: RegulatoryEntry): string {
  if (e.status === "banned") return "Banned";
  if (e.status === "restricted") {
    return e.max_concentration != null
      ? `Restricted (max ${e.max_concentration}%)`
      : "Restricted";
  }
  if (e.status === "approved" && e.max_concentration != null) {
    return `Approved up to ${e.max_concentration}%`;
  }
  if (e.status === "approved") return "Approved";
  return "Not assessed";
}

function authorityFromSource(sourceType: string): string {
  const labels: Record<string, string> = {
    cir_report: "CIR Expert Panel",
    sccs_opinion: "EU SCCS",
    pubmed_study: "Peer-reviewed (PubMed)",
    cosing_entry: "EU CosIng",
    fda_listing: "US FDA",
    fda_caers: "FDA CAERS",
    prop65_listing: "California Prop 65",
    ewg_page: "EWG",
    brand_website: "Brand site",
    retailer_page: "Retailer",
    lab_report: "Independent lab",
  };
  return labels[sourceType] ?? sourceType;
}

function shortTitle(title: string): string {
  if (title.length > 140) return title.slice(0, 137) + "…";
  return title;
}

function cleanCitations(text: string): string {
  return text
    .replace(/\s*\(PMID\s+\d+\)/g, "")
    .replace(/\s*\(JACT\s+[^)]+\)/g, "")
    .replace(/\s*\(IJT\s+[^)]+\)/g, "");
}

function titleCase(s: string): string {
  return s
    .toLowerCase()
    .split(/[\s/]+/)
    .map((w) => {
      if (w.length <= 2 && !w.match(/^[0-9]/)) return w;
      return w.charAt(0).toUpperCase() + w.slice(1);
    })
    .join(" ")
    .replace(/\(([a-z])/g, (_, c: string) => `(${c.toUpperCase()}`);
}

function formatClass(c: string): string {
  return c.replace(/_/g, " ");
}
