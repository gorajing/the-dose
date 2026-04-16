import fs from "fs";
import path from "path";
import type { Packet } from "./types";

const RESEARCH_DIR = path.join(process.cwd(), "data");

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
