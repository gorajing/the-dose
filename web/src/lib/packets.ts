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

export function getVerdictLabel(entry: {
  status: string;
  conditions: string | null;
}): string {
  if (entry.status === "approved" && !entry.conditions) {
    return "Safe as used in cosmetics";
  }
  if (entry.status === "approved" && entry.conditions) {
    return "Safe with conditions";
  }
  if (entry.status === "restricted") {
    return "Restricted";
  }
  if (entry.status === "banned") {
    return "Banned";
  }
  return "Not assessed";
}

export function getVerdictTier(entry: {
  status: string;
  conditions: string | null;
}): "safe" | "conditions" | "insufficient" {
  if (entry.status === "approved" && !entry.conditions) return "safe";
  if (entry.status === "approved" && entry.conditions) return "conditions";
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
  if (!fs.existsSync(VERIFICATION_PATH)) return null;
  return JSON.parse(
    fs.readFileSync(VERIFICATION_PATH, "utf-8")
  ) as VerificationReport;
}

export function getPacketVerification(
  slug: string
): PacketVerification | null {
  const report = getVerificationReport();
  if (!report) return null;
  return report.packets[slug] ?? null;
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
