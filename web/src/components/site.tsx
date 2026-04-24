// Shared editorial components for TheDose.
// Ports the Claude Design system (`thedose/project/components.jsx`) to React/Next.js.

import Link from "next/link";

/* ————— MastheadNav ————— */

export function MastheadNav({ current }: { current: "home" | "methodology" | "about" }) {
  const items: { key: "home" | "methodology" | "about"; label: string; href: string }[] = [
    { key: "home", label: "Directory", href: "/" },
    { key: "methodology", label: "Methodology", href: "/methodology" },
    { key: "about", label: "About", href: "/about" },
  ];
  return (
    <header className="masthead-nav">
      <Link href="/" className="wordmark">
        <span className="the">The</span>Dose
      </Link>
      <nav>
        {items.map((it) => (
          <Link
            key={it.key}
            href={it.href}
            className={current === it.key ? "active" : ""}
          >
            {it.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}

/* ————— Tier chip + dot ————— */

export type Tier = "safe" | "conditions" | "insufficient" | "concerns";

const TIER_LABELS: Record<Tier, string> = {
  safe: "Safe",
  conditions: "Safe with conditions",
  insufficient: "Insufficient data",
  concerns: "Concerns identified",
};

export function TierChip({ tier, label }: { tier: Tier; label?: string }) {
  return (
    <span className={`tier-chip tier-${tier}`}>
      <span className="dot" aria-hidden="true" />
      {label ?? TIER_LABELS[tier]}
    </span>
  );
}

export function TierDot({ tier }: { tier: Tier }) {
  const colors: Record<Tier, string> = {
    safe: "var(--safe)",
    conditions: "var(--conditions)",
    insufficient: "var(--insufficient)",
    concerns: "var(--concerns)",
  };
  return (
    <span
      aria-hidden="true"
      style={{
        width: 9,
        height: 9,
        borderRadius: "50%",
        background: colors[tier] ?? "var(--insufficient)",
        display: "inline-block",
        flexShrink: 0,
      }}
    />
  );
}

/* ————— Freshness stamp ————— */

export function FreshnessStamp({ date }: { date: string }) {
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.5rem",
        padding: "0.5rem 0.85rem",
        border: "1px solid var(--border)",
        background: "var(--surface)",
        fontSize: "0.82rem",
        color: "var(--foreground-muted)",
      }}
    >
      <svg width="12" height="12" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <path
          d="M3 8.5L6.5 12L13 5"
          stroke="var(--accent)"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span>
        Last verified <time>{date}</time>
      </span>
    </div>
  );
}

/* ————— Coverage scope pills ————— */

const SCOPE_LABELS: Record<string, string> = {
  cir: "CIR",
  cosing: "EU CosIng",
  pubmed: "PubMed",
  sccs: "SCCS",
  fda: "FDA",
  prop65: "Prop 65",
};

export function CoverageScope({ scope }: { scope: string[] }) {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
      {scope.map((s) => (
        <span
          key={s}
          className="mono"
          style={{
            padding: "0.2rem 0.55rem",
            border: "1px solid var(--border)",
            fontSize: "0.74rem",
            color: "var(--foreground-muted)",
            letterSpacing: "0.02em",
          }}
        >
          {SCOPE_LABELS[s] ?? s}
        </span>
      ))}
    </div>
  );
}

/* ————— Evidence profile block ————— */

export function EvidenceProfile({
  sourceCount,
  pubmedCount,
  quality,
  qualityNote,
}: {
  sourceCount: number;
  pubmedCount: number;
  quality: string;
  qualityNote?: string;
}) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
        gap: "2rem",
        padding: "1.75rem 0",
        borderTop: "1px solid var(--border)",
        borderBottom: "1px solid var(--border)",
      }}
    >
      <div>
        <div className="eyebrow" style={{ marginBottom: "0.4rem" }}>Sources</div>
        <div style={{ fontSize: "1.75rem", fontWeight: 500, letterSpacing: "-0.01em" }}>
          {sourceCount}
        </div>
      </div>
      <div>
        <div className="eyebrow" style={{ marginBottom: "0.4rem" }}>PubMed citations</div>
        <div style={{ fontSize: "1.75rem", fontWeight: 500, letterSpacing: "-0.01em" }}>
          {pubmedCount}
        </div>
      </div>
      <div>
        <div className="eyebrow" style={{ marginBottom: "0.4rem" }}>Evidence quality</div>
        <div style={{ fontSize: "1.1rem", fontWeight: 500, textTransform: "capitalize" }}>
          {quality}
        </div>
        {qualityNote && (
          <div
            style={{
              fontSize: "0.85rem",
              color: "var(--foreground-muted)",
              marginTop: "0.3rem",
              lineHeight: 1.4,
            }}
          >
            {qualityNote}
          </div>
        )}
      </div>
    </div>
  );
}

/* ————— Source card (used in receipts band) ————— */

export interface ReceiptSource {
  n: number;
  authority: string;
  date: string | null;
  title: string;
  excerpt: string;
  pageRef: string | null;
  verification: string;
  url: string;
  isPubmed: boolean;
}

export function SourceCard({ source }: { source: ReceiptSource }) {
  return (
    <article
      id={`source-${source.n}`}
      style={{
        background: "var(--surface)",
        border: "1px solid var(--border)",
        padding: "1.5rem 1.5rem 1.25rem",
        display: "grid",
        gridTemplateColumns: "auto 1fr",
        gap: "0 1.5rem",
      }}
    >
      <div
        style={{
          fontFamily: "var(--mono)",
          fontSize: "0.78rem",
          color: "var(--foreground-muted)",
          letterSpacing: "0.02em",
          paddingTop: "0.1rem",
        }}
      >
        [{source.n}]
      </div>
      <div style={{ minWidth: 0 }}>
        <div className="smallcaps" style={{ marginBottom: "0.3rem" }}>
          {source.authority}
          {source.date && <> · {source.date}</>}
        </div>
        <h3 style={{ fontSize: "1.02rem", fontWeight: 600, marginBottom: "0.75rem" }}>
          {source.title}
        </h3>
        {source.excerpt && (
          <blockquote
            style={{
              margin: "0 0 0.9rem",
              padding: "0 0 0 0.9rem",
              borderLeft: "2px solid var(--border-strong)",
              fontFamily: "var(--serif)",
              fontSize: "0.98rem",
              lineHeight: 1.5,
              color: "var(--foreground)",
              fontStyle: "italic",
            }}
          >
            &ldquo;{source.excerpt}&rdquo;
            {source.pageRef && (
              <span
                style={{
                  display: "block",
                  marginTop: "0.35rem",
                  fontStyle: "normal",
                  fontSize: "0.78rem",
                  color: "var(--foreground-muted)",
                  fontFamily: "var(--mono)",
                }}
              >
                — {source.pageRef}
              </span>
            )}
          </blockquote>
        )}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "0 1.5rem",
            fontSize: "0.8rem",
            color: "var(--foreground-muted)",
            alignItems: "center",
          }}
        >
          <span>
            <span className="smallcaps" style={{ fontSize: "0.64rem" }}>Verification</span>
            <span style={{ marginLeft: "0.4rem" }}>{source.verification}</span>
          </span>
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="link-out"
          >
            {source.isPubmed ? "View on PubMed" : "View source"}
          </a>
        </div>
      </div>
    </article>
  );
}

/* ————— Footer nav row ————— */

export function FooterNav({
  left,
  right,
}: {
  left?: { href: string; label: string };
  right?: { href: string; label: string };
}) {
  return (
    <footer
      className="site"
      style={{ padding: "2rem", borderTop: "1px solid var(--border)" }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: "0.85rem",
          color: "var(--foreground-muted)",
          gap: "1rem",
          flexWrap: "wrap",
        }}
      >
        {left ? (
          <Link href={left.href} className="link-internal">
            {left.label}
          </Link>
        ) : (
          <span />
        )}
        {right && (
          <Link href={right.href} className="link-internal">
            {right.label}
          </Link>
        )}
      </div>
    </footer>
  );
}
