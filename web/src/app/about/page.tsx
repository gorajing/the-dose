import type { Metadata } from "next";
import { MastheadNav, FreshnessStamp, FooterNav } from "@/components/site";

export const metadata: Metadata = {
  title: "About — TheDose",
  description:
    "TheDose is a one-person operation, written like a reference work. Built and edited by one person.",
};

export default function AboutPage() {
  return (
    <div>
      <div className="site">
        <MastheadNav current="about" />
      </div>

      <section className="site" style={{ padding: "4rem 2rem 0" }}>
        <div className="doc">
          <aside className="col-byline">
            <div className="smallcaps">About</div>
          </aside>
          <div className="col-main">
            <h1 style={{ marginBottom: "1rem" }}>
              A one-person operation, written like a reference work.
            </h1>
            <p
              style={{
                fontSize: "1.1rem",
                lineHeight: 1.65,
                color: "var(--foreground)",
                maxWidth: "60ch",
              }}
            >
              TheDose is built and written by one person. The ingredient packets, the scoring
              engine, the source extraction, the site itself. That&apos;s a deliberate constraint,
              not an apology — one editor means one consistent voice and no appetite for
              shipping a verdict that can&apos;t be defended.
            </p>
            <p
              style={{
                fontSize: "1.05rem",
                lineHeight: 1.65,
                color: "var(--foreground-muted)",
                maxWidth: "60ch",
              }}
            >
              The goal is a reference that reads like a well-sourced long-form article, not a
              score card. If you&apos;re a dermatologist, a formulator, or a reporter and something
              on this site is wrong, email — the errata queue is public.
            </p>
            <div style={{ marginTop: "2.5rem" }}>
              <FreshnessStamp date="April 23, 2026" />
            </div>
          </div>
        </div>
      </section>

      <div style={{ marginTop: "4rem" }}>
        <FooterNav
          left={{ href: "/methodology", label: "← Methodology" }}
          right={{ href: "/", label: "Directory →" }}
        />
      </div>
    </div>
  );
}
