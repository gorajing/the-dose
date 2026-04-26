import fs from "fs";
import path from "path";
import type { Packet } from "./types";

const RESEARCH_DIR = path.join(process.cwd(), "data");
const VERIFICATION_PATH = path.join(process.cwd(), "verification.json");

export function getAllPackets(): Packet[] {
  if (!fs.existsSync(RESEARCH_DIR)) return [];
  return fs
    .readdirSync(RESEARCH_DIR)
    .filter((f) => f.endsWith(".json"))
    .map((f) => {
      const raw = fs.readFileSync(path.join(RESEARCH_DIR, f), "utf-8");
      return JSON.parse(raw) as Packet;
    })
    // sync-packets copies everything in research/, including non-packet
    // artifacts like slug_aliases.json. Filter to real packets to keep
    // the build robust to whatever lands in research/.
    .filter((p): p is Packet => Boolean(p?.ingredient?.inci_name))
    .sort((a, b) =>
      a.ingredient.inci_name.localeCompare(b.ingredient.inci_name)
    );
}

export function getPacketBySlug(slug: string): Packet | undefined {
  const packets = getAllPackets();
  return packets.find((p) => toSlug(p.ingredient.inci_name) === slug);
}

export function toSlug(inciName: string): string {
  return inciName
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

// F5E3 (2026-04-20): Verdict tier is driven by STRUCTURED signals only --
// `status` and `max_concentration`. Free-text `conditions` is descriptive
// prose and never elevates tier on its own. Reasoning: regulator copy like
// "Safe as used in cosmetics" or "safe when formulated to be non-irritating"
// is fluff, not a use restriction; if it elevated tier, it would lie to
// users about what's actually constrained. A real cap or non-approved
// status is the only honest tier-elevator at the ingredient level.
export function getVerdictLabel(entry: {
  status: string;
  max_concentration: number | null;
}): string {
  if (entry.status === "banned") return "Banned";
  if (entry.status === "restricted") return "Restricted";
  if (entry.status === "approved" && entry.max_concentration != null) {
    return "Safe within use limit";
  }
  if (entry.status === "approved") return "Safe as used in cosmetics";
  return "Not assessed";
}

export function getVerdictTier(entry: {
  status: string;
  max_concentration: number | null;
}): "safe" | "conditions" | "insufficient" {
  if (entry.status === "banned" || entry.status === "restricted") {
    return "conditions";
  }
  if (entry.status === "approved" && entry.max_concentration != null) {
    return "conditions";
  }
  if (entry.status === "approved") return "safe";
  return "insufficient";
}

export function getJurisdictionLabel(jurisdiction: string): string {
  const labels: Record<string, string> = {
    cir: "CIR Expert Panel",
    cosing: "EU CosIng",
    sccs: "EU SCCS",
    fda: "US FDA",
    prop65: "California Prop 65",
  };
  return labels[jurisdiction] ?? jurisdiction.toUpperCase();
}

export function formatDate(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatDateShort(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString("en-US", { year: "numeric", month: "short" });
}

// Verification report data
export interface VerificationReport {
  verified_at: string;
  packets: Record<string, PacketVerification>;
}

export interface PacketVerification {
  ingredient?: string; // canonical INCI name (used to bridge file-stem keys → canonical slugs)
  file?: string;
  status: string;
  sources: Record<
    string,
    {
      sha256: string | null;
      provenance: string;
      fetch_status: string;
    }
  >;
  excerpt_checks: {
    source_id: string;
    content_hash: string;
    verification: { status: string };
  }[];
}

export function getVerificationReport(): VerificationReport | null {
  // Routed through the cache (with mtime invalidation) so getVerificationReport
  // and getPacketVerification stay consistent. See loadCache() below.
  const cache = loadCache();
  return cache?.report ?? null;
}

// Codex P2 (PR #5): the verification report is keyed by file stem
// (e.g., `persea-gratissima-oil`), but ingredient routes are derived from
// `toSlug(packet.ingredient.inci_name)` (e.g., `persea-gratissima-avocado-oil`
// because the INCI is "PERSEA GRATISSIMA (AVOCADO) OIL"). Direct lookup
// would miss for any packet whose file stem differs from its canonical slug
// (typical for INCIs with parenthetical common names). We bridge by walking
// the report's entries and matching on the embedded `ingredient` field.
//
// Codex P2 (PR #6, follow-up): the cache must be invalidated when the
// underlying verification.json changes, otherwise long-lived Next.js
// processes (e.g., `next dev` regenerating the report mid-session) serve
// stale lookups until process restart. Track the file's mtime alongside
// the cached index/report and rebuild when the file has changed on disk.
// Production static builds read the file once at build time so the cache
// is effectively pre-warmed; only dev workflows benefit from the
// invalidation logic, but the cost is a single fs.statSync per call.
interface VerificationCache {
  mtimeMs: number;
  report: VerificationReport;
  index: Map<string, PacketVerification>;
}
let _verificationCache: VerificationCache | null = null;

function buildSlugIndex(
  report: VerificationReport
): Map<string, PacketVerification> {
  const index = new Map<string, PacketVerification>();
  for (const [stemKey, entry] of Object.entries(report.packets)) {
    // Always index by the original file-stem key (preserves backward compat).
    index.set(stemKey, entry);
    // Additionally index by canonical slug derived from the embedded INCI
    // name, when present. Last-write-wins; identity (stem === toSlug(inci))
    // is the common case and produces the same key.
    if (entry.ingredient) {
      const canonicalSlug = toSlug(entry.ingredient);
      if (canonicalSlug !== stemKey) {
        index.set(canonicalSlug, entry);
      }
    }
  }
  return index;
}

function loadCache(): VerificationCache | null {
  if (!fs.existsSync(VERIFICATION_PATH)) {
    _verificationCache = null;
    return null;
  }
  const stat = fs.statSync(VERIFICATION_PATH);
  if (
    _verificationCache !== null &&
    _verificationCache.mtimeMs === stat.mtimeMs
  ) {
    return _verificationCache;
  }
  const report = JSON.parse(
    fs.readFileSync(VERIFICATION_PATH, "utf-8")
  ) as VerificationReport;
  _verificationCache = {
    mtimeMs: stat.mtimeMs,
    report,
    index: buildSlugIndex(report),
  };
  return _verificationCache;
}

export function getPacketVerification(
  slug: string
): PacketVerification | null {
  const cache = loadCache();
  if (!cache) return null;
  return cache.index.get(slug) ?? null;
}

export function getVerificationLabel(status: string): {
  text: string;
  color: string;
} {
  switch (status) {
    case "verified_archived":
      return { text: "Verified against archived source", color: "text-safe" };
    case "verified_live":
      return { text: "Verified against live source", color: "text-safe" };
    case "verified_document":
      return {
        text: "Verified (document match, page not specified)",
        color: "text-safe",
      };
    case "page_drift_flagged":
      return {
        text: "Page reference needs correction",
        color: "text-conditions",
      };
    case "partial":
      return {
        text: "Partially verified — one or more sources unreachable",
        color: "text-conditions",
      };
    case "live_unavailable":
      return { text: "Source unavailable", color: "text-conditions" };
    case "unverifiable_legacy":
      return { text: "Legacy — not yet verifiable", color: "text-foreground-muted" };
    case "mismatch":
      return { text: "Excerpt mismatch", color: "text-red-600" };
    default:
      return { text: "Unverified", color: "text-foreground-muted" };
  }
}

// Combines packet data + verification state to surface a more accurate
// label when the gate's category doesn't fully reflect reality. Specifically:
// the gate marks packets as `unverifiable_legacy` when there are no
// support_excerpt entries to match — but for an admissible `not_assessed`
// CIR claim (e.g., Dicaprylyl Carbonate, where the agent VERIFIED absence
// from the QRT by direct alphabetical scan), the absence IS the verified
// finding. Calling that "legacy / not yet verifiable" misleads — it
// suggests the work hasn't been done, when the work IS done.
//
// Surfaced 2026-04-23 by Dicaprylyl Carbonate (Tranche 2 sub-batch 1).
export function getEffectiveVerificationLabel(
  status: string | undefined,
  packet: Packet,
): { text: string; color: string } | null {
  if (!status) return null;

  if (status === "unverifiable_legacy") {
    // Check whether this is actually a verified-absence case.
    const allEntriesAreNotAssessed =
      packet.regulatory_entries.length > 0 &&
      packet.regulatory_entries.every((e) => e.status === "not_assessed");

    if (allEntriesAreNotAssessed) {
      return {
        text: "Verified absence — confirmed not assessed by source",
        color: "text-safe",
      };
    }
  }

  return getVerificationLabel(status);
}
