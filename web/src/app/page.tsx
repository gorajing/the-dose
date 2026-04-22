import {
  getAllPackets,
  toSlug,
  getVerdictTier,
  getVerdictLabel,
} from "@/lib/packets";

export default function Home() {
  const packets = getAllPackets();

  return (
    <div>
      <div className="mb-10">
        <h1 className="text-2xl font-semibold tracking-tight mb-2">
          Ingredient Directory
        </h1>
        <p className="text-sm text-foreground-muted leading-relaxed max-w-lg">
          Evidence-based safety assessments for cosmetic ingredients. Every
          claim traced to its regulatory source. No scores. No sponsors.
        </p>
      </div>

      <div className="mb-6 text-xs text-foreground-muted">
        {packets.length} ingredients assessed
      </div>

      <ul className="divide-y divide-border">
        {packets.map((packet) => {
          const entry = packet.regulatory_entries[0];
          const tier = entry ? getVerdictTier(entry) : "insufficient";
          const label = entry ? getVerdictLabel(entry) : "Not assessed";
          const slug = toSlug(packet.ingredient.inci_name);

          const dotColor = {
            safe: "bg-safe",
            conditions: "bg-conditions",
            insufficient: "bg-insufficient",
          }[tier];

          return (
            <li key={slug}>
              <a
                href={`/ingredients/${slug}`}
                className="flex items-center justify-between py-3 group no-underline text-foreground"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span
                    className={`w-2 h-2 rounded-full shrink-0 ${dotColor}`}
                  />
                  <span className="text-sm font-medium truncate group-hover:text-accent transition-colors">
                    {titleCase(packet.ingredient.inci_name)}
                  </span>
                </div>
                <span className="text-xs text-foreground-muted shrink-0 ml-4">
                  {label}
                </span>
              </a>
            </li>
          );
        })}
      </ul>
    </div>
  );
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
