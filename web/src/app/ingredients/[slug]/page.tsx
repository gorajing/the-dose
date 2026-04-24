import { notFound } from "next/navigation";
import type { Metadata } from "next";
import {
  getAllPackets,
  getPacketBySlug,
  getPacketVerification,
  getEffectiveVerificationLabel,
  getVerificationReport,
  toSlug,
  getVerdictLabel,
  getVerdictTier,
  getJurisdictionLabel,
  formatDate,
  formatDateShort,
} from "@/lib/packets";
import type { Packet, RegulatoryEntry, Source } from "@/lib/types";
import type { PacketVerification } from "@/lib/packets";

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
  const name = packet.ingredient.inci_name;
  return {
    title: `${titleCase(name)} — The Dose`,
    description: `Safety assessment for ${titleCase(name)}. Every claim traced to its source.`,
  };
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

  // Group regulatory entries by jurisdiction so each jurisdiction renders
  // its own verdict card. This is essential after the 2026-04-23 schema
  // fix that allows multiple entries per (ingredient, jurisdiction) — a
  // single packet can have 4+ entries (e.g., benzoic acid: 1 CIR + 3 EU
  // per-product-type caps; petrolatum: CIR + FDA + EU). Showing only the
  // first entry would hide the most informative regulations on exactly
  // the most architecturally interesting packets.
  const entriesByJurisdiction = groupByJurisdiction(packet.regulatory_entries);
  const orderedJurisdictions = orderJurisdictionsByInformativeness(
    entriesByJurisdiction,
  );
  const hasAnyEntry = packet.regulatory_entries.length > 0;

  // For the page-level "tier" passed to EvidenceProfile, use the most
  // informative entry across all jurisdictions (not just first).
  const tier = hasAnyEntry
    ? getMostInformativeTier(packet.regulatory_entries)
    : "insufficient";

  return (
    <article>
      <IngredientHeader packet={packet} />
      {hasAnyEntry ? (
        <div className="mb-10 space-y-3">
          {orderedJurisdictions.map((j) => (
            <JurisdictionVerdict
              key={j}
              jurisdiction={j}
              entries={entriesByJurisdiction[j]}
              packet={packet}
            />
          ))}
        </div>
      ) : (
        <InsufficientBlock />
      )}
      <WhatToKnow packet={packet} />
      <Concerns packet={packet} />
      {packet.byproducts.length > 0 && <Byproducts packet={packet} />}
      <SourcesReceipts packet={packet} verification={verification} />
      <EvidenceProfile packet={packet} tier={tier} />
      <FreshnessFooter packet={packet} verification={verification} />
    </article>
  );
}

/* ── Jurisdiction grouping helpers ──────────────────── */

// Status restrictiveness rank: higher = more informative/binding.
// banned > restricted > approved-with-cap > approved > not_assessed
function statusRank(entry: RegulatoryEntry): number {
  if (entry.status === "banned") return 4;
  if (entry.status === "restricted") return 3;
  if (entry.status === "approved" && entry.max_concentration != null) return 2;
  if (entry.status === "approved") return 1;
  return 0; // not_assessed
}

function groupByJurisdiction(
  entries: RegulatoryEntry[],
): Record<string, RegulatoryEntry[]> {
  const grouped: Record<string, RegulatoryEntry[]> = {};
  for (const e of entries) {
    if (!grouped[e.jurisdiction]) grouped[e.jurisdiction] = [];
    grouped[e.jurisdiction].push(e);
  }
  return grouped;
}

function orderJurisdictionsByInformativeness(
  grouped: Record<string, RegulatoryEntry[]>,
): string[] {
  // Order: jurisdictions with the most informative (highest-rank) entries
  // first. So Petrolatum shows FDA approved + EU restricted before CIR
  // not_assessed. Within ties, alphabetical.
  return Object.keys(grouped).sort((a, b) => {
    const aMaxRank = Math.max(...grouped[a].map(statusRank));
    const bMaxRank = Math.max(...grouped[b].map(statusRank));
    if (aMaxRank !== bMaxRank) return bMaxRank - aMaxRank;
    return a.localeCompare(b);
  });
}

function getMostInformativeTier(
  entries: RegulatoryEntry[],
): "safe" | "conditions" | "insufficient" {
  // Page-level tier is the most-restrictive across all entries.
  let best: RegulatoryEntry | undefined;
  let bestRank = -1;
  for (const e of entries) {
    const r = statusRank(e);
    if (r > bestRank) {
      bestRank = r;
      best = e;
    }
  }
  return best ? getVerdictTier(best) : "insufficient";
}

/* ── Header ─────────────────────────────────────────── */

function IngredientHeader({ packet }: { packet: Packet }) {
  const { inci_name, cas_number, common_names, ingredient_class } =
    packet.ingredient;
  const subtitle = [
    common_names[0],
    cas_number ? `CAS ${cas_number}` : null,
    ingredient_class ? formatClass(ingredient_class) : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <header className="mb-8">
      <h1 className="text-2xl font-semibold tracking-tight mb-1">
        {titleCase(inci_name)}
      </h1>
      {subtitle && (
        <p className="text-foreground-muted text-sm">{subtitle}</p>
      )}
    </header>
  );
}

/* ── Verdict (per-jurisdiction) ─────────────────────── */

const TIER_STYLES = {
  safe: "bg-safe-bg border-safe-border text-safe",
  conditions: "bg-conditions-bg border-conditions-border text-conditions",
  insufficient:
    "bg-insufficient-bg border-insufficient-border text-insufficient",
} as const;

function JurisdictionVerdict({
  jurisdiction,
  entries,
  packet,
}: {
  jurisdiction: string;
  entries: RegulatoryEntry[];
  packet: Packet;
}) {
  // Pick the headline entry for this jurisdiction: most-restrictive wins.
  // For the typical 1-entry case, this is just that single entry.
  const headline = [...entries].sort((a, b) => statusRank(b) - statusRank(a))[0];
  const tier = getVerdictTier(headline);
  const jurisdictionLabel = getJurisdictionLabel(jurisdiction);

  // Multiple entries within one jurisdiction (benzoic acid: 3 EU per-product
  // caps; benzyl alcohol: 2 EU regimes — preservative + allergen) → render
  // as a structured list rather than overwriting one with another.
  const isMulti = entries.length > 1;
  const headlineLabel = isMulti
    ? multiEntryHeadline(entries)
    : getVerdictLabel(headline);

  return (
    <section className={`border rounded-md p-5 ${TIER_STYLES[tier]}`}>
      <p className="text-xs font-medium uppercase tracking-wide mb-2 opacity-70">
        {jurisdictionLabel} says
      </p>
      <p className="text-base font-semibold leading-snug">{headlineLabel}</p>

      {/* Single-entry detail: original layout (Use limit + Use note) */}
      {!isMulti && (headline.max_concentration != null || headline.conditions) && (
        <div className="mt-3 pt-3 border-t border-current/15 text-sm leading-relaxed">
          {headline.max_concentration != null && (
            <p className="font-medium">
              Use limit: {headline.max_concentration}%
            </p>
          )}
          {headline.conditions && (
            <>
              <p className="font-medium mt-1">Use note</p>
              <p>{headline.conditions}</p>
            </>
          )}
        </div>
      )}

      {/* Multi-entry detail: list each entry with its cap + condition. */}
      {isMulti && (
        <div className="mt-3 pt-3 border-t border-current/15 text-sm leading-relaxed">
          <p className="font-medium mb-1">Use limits by context:</p>
          <ul className="space-y-1.5">
            {entries.map((e, i) => (
              <li key={i} className="flex gap-2">
                <span className="opacity-60 shrink-0">·</span>
                <span>
                  {e.max_concentration != null && (
                    <span className="font-medium">{e.max_concentration}% — </span>
                  )}
                  {e.conditions ?? "(no condition specified)"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Foot metadata: only show on the FIRST verdict card to avoid
          repetition across multiple jurisdiction cards. */}
      {jurisdiction === packet.regulatory_entries[0]?.jurisdiction && (
        <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs opacity-60">
          <span>{packet.sources.length} sources</span>
          <span>{packet.evidence.evidence_quality} evidence</span>
          <span>
            Verified {formatDateShort(packet.research_metadata.last_researched_at)}
          </span>
        </div>
      )}
    </section>
  );
}

// For multi-entry-per-jurisdiction cases, the headline label conveys that
// the regulator's verdict varies by context rather than a single label.
function multiEntryHeadline(entries: RegulatoryEntry[]): string {
  const statuses = new Set(entries.map((e) => e.status));
  if (statuses.has("banned")) return "Banned in some uses";
  if (statuses.has("restricted")) return "Restricted — limits vary by context";
  if (statuses.size === 1 && statuses.has("approved")) {
    return "Safe — multiple cited assessments";
  }
  return "Multiple regulatory views";
}

function InsufficientBlock() {
  return (
    <section className="border border-insufficient-border bg-insufficient-bg rounded-md p-5 mb-10 text-insufficient">
      <p className="text-xs font-medium uppercase tracking-wide mb-2 opacity-70">
        Evidence status
      </p>
      <p className="text-base font-semibold">Insufficient data</p>
      <p className="text-sm mt-2 opacity-80">
        No regulatory assessment found for this ingredient.
      </p>
    </section>
  );
}

/* ── What to know ───────────────────────────────────── */

function WhatToKnow({ packet }: { packet: Packet }) {
  const benefits = packet.evidence.known_benefits;
  if (benefits.length === 0) return null;

  return (
    <section className="mb-10">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-foreground-muted mb-3">
        What to know
      </h2>
      <ul className="space-y-2">
        {benefits.map((b, i) => (
          <li key={i} className="text-sm leading-relaxed pl-4 relative">
            <span className="absolute left-0 text-foreground-muted">·</span>
            {truncateBenefit(b)}
          </li>
        ))}
      </ul>
    </section>
  );
}

/* ── Concerns ───────────────────────────────────────── */

function Concerns({ packet }: { packet: Packet }) {
  const concerns = packet.evidence.known_concerns;
  if (concerns.length === 0) return null;

  return (
    <section className="mb-10">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-foreground-muted mb-3">
        Concerns
      </h2>
      <ul className="space-y-2">
        {concerns.map((c, i) => (
          <li key={i} className="text-sm leading-relaxed pl-4 relative">
            <span className="absolute left-0 text-foreground-muted">·</span>
            {truncateBenefit(c)}
          </li>
        ))}
      </ul>
    </section>
  );
}

/* ── Byproducts ─────────────────────────────────────── */

function Byproducts({ packet }: { packet: Packet }) {
  return (
    <section className="mb-10">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-foreground-muted mb-3">
        Known byproducts
      </h2>
      {packet.byproducts.map((bp, i) => (
        <div key={i} className="text-sm leading-relaxed mb-3">
          <p className="font-medium">
            {bp.byproduct_name}
            {bp.byproduct_cas && (
              <span className="text-foreground-muted font-normal">
                {" "}
                · CAS {bp.byproduct_cas}
              </span>
            )}
          </p>
          <p className="mt-1 text-foreground-muted">{bp.formation_process}</p>
          {bp.typical_contamination_level && (
            <p className="mt-1 text-foreground-muted">
              Typical level: {bp.typical_contamination_level}
            </p>
          )}
        </div>
      ))}
    </section>
  );
}

/* ── Sources & Receipts ─────────────────────────────── */

function SourcesReceipts({
  packet,
  verification,
}: {
  packet: Packet;
  verification: PacketVerification | null;
}) {
  if (packet.sources.length === 0) return null;

  const vLabel = verification
    ? getEffectiveVerificationLabel(verification.status, packet)
    : null;

  return (
    <section className="mb-10 bg-receipts-bg rounded-md p-5 -mx-1">
      <div className="flex items-baseline justify-between mb-4">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-foreground-muted">
          Our sources
        </h2>
        {vLabel && (
          <span className={`text-xs ${vLabel.color}`}>{vLabel.text}</span>
        )}
      </div>
      <ol className="space-y-5">
        {packet.sources.map((source, i) => (
          <SourceCard
            key={source.id}
            source={source}
            index={i}
            packet={packet}
            verification={verification}
          />
        ))}
      </ol>
    </section>
  );
}

function SourceCard({
  source,
  index,
  packet,
  verification,
}: {
  source: Source;
  index: number;
  packet: Packet;
  verification: PacketVerification | null;
}) {
  const excerpt = packet.regulatory_entries.find(
    (e) => e.source_id === source.id
  )?.support_excerpt;

  // Per-source verification state
  const sourceV = verification?.sources?.[source.id];
  const sourceHash = sourceV?.sha256;
  const sourceProvenance = sourceV?.provenance;

  return (
    <li className="text-sm">
      <div className="flex items-baseline gap-2">
        <span className="text-foreground-muted font-mono text-xs shrink-0">
          {index + 1}.
        </span>
        <div className="min-w-0">
          <p className="font-medium leading-snug">{shortTitle(source.title)}</p>
          <p className="text-foreground-muted text-xs mt-0.5">
            {[
              source.publication_date
                ? formatDateShort(source.publication_date)
                : null,
              source.verification_method
                ? `verified via ${source.verification_method}`
                : null,
              sourceHash
                ? `sha256:${sourceHash.slice(0, 12)}…`
                : null,
            ]
              .filter(Boolean)
              .join(" · ")}
          </p>

          {excerpt && (
            <blockquote className="mt-2 border-l-2 border-foreground-muted/30 pl-3 text-xs leading-relaxed text-foreground-muted font-mono">
              &ldquo;{excerpt.excerpt_text}&rdquo;
              {excerpt.page_reference && (
                <span className="block mt-0.5 not-italic">
                  — {excerpt.page_reference}
                </span>
              )}
            </blockquote>
          )}

          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-block mt-2 text-xs text-accent hover:text-accent-hover underline underline-offset-2"
          >
            {source.source_type === "pubmed_study"
              ? "View on PubMed ↗"
              : "View source ↗"}
          </a>
        </div>
      </div>
    </li>
  );
}

/* ── Evidence Profile ───────────────────────────────── */

function EvidenceProfile({
  packet,
  tier,
}: {
  packet: Packet;
  tier: "safe" | "conditions" | "insufficient";
}) {
  const entry = packet.regulatory_entries[0];
  return (
    <section className="mb-10">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-foreground-muted mb-3">
        Evidence profile
      </h2>
      <div className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
        <div>
          <span className="text-foreground-muted">Sources</span>
          <span className="block font-medium">{packet.sources.length}</span>
        </div>
        <div>
          <span className="text-foreground-muted">Evidence quality</span>
          <span className="block font-medium capitalize">
            {packet.evidence.evidence_quality}
          </span>
        </div>
        <div>
          <span className="text-foreground-muted">Regulatory basis</span>
          <span className="block font-medium">
            {entry ? getJurisdictionLabel(entry.jurisdiction) : "None"}
          </span>
        </div>
        <div>
          <span className="text-foreground-muted">PubMed citations</span>
          <span className="block font-medium">
            {packet.evidence.pubmed_pmids.length}
          </span>
        </div>
      </div>
    </section>
  );
}

/* ── Freshness Footer ───────────────────────────────── */

function FreshnessFooter({
  packet,
  verification,
}: {
  packet: Packet;
  verification: PacketVerification | null;
}) {
  const researched = formatDate(packet.research_metadata.last_researched_at);
  const vStatus = verification?.status;
  const vLabel = vStatus
    ? getEffectiveVerificationLabel(vStatus, packet)
    : null;

  return (
    <footer className="pt-6 mt-10 border-t border-border text-xs text-foreground-muted">
      <p>
        Last researched: {researched}
      </p>
      {vLabel && (
        <p className={`mt-1 ${vLabel.color}`}>
          {vStatus?.startsWith("verified") ? "✓ " : ""}
          {vLabel.text}
        </p>
      )}
    </footer>
  );
}

/* ── Helpers ────────────────────────────────────────── */

function titleCase(s: string): string {
  return s
    .toLowerCase()
    .split(/[\s/]+/)
    .map((w) => {
      if (w.length <= 2 && !w.match(/^[0-9]/)) return w;
      return w.charAt(0).toUpperCase() + w.slice(1);
    })
    .join(" ")
    .replace(/ C10-30 /, " C10-30 ")
    .replace(/^acrylates/i, "Acrylates");
}

function formatClass(c: string): string {
  return c.replace(/_/g, " ");
}

function shortTitle(title: string): string {
  // Strip the long parenthetical descriptions from source titles
  const dash = title.indexOf(" - ");
  if (dash > 0 && dash < 120) return title.slice(0, dash);
  if (title.length > 120) return title.slice(0, 117) + "…";
  return title;
}

function truncateBenefit(text: string): string {
  // Strip CIR citation noise for consumer readability
  return text
    .replace(/\s*\(PMID \d+\)/g, "")
    .replace(/\s*\(JACT [^)]+\)/g, "")
    .replace(/\s*\(IJT [^)]+\)/g, "");
}
