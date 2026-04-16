import type { Metadata } from "next";
import { Inter, Geist_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  display: "swap",
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "The Dose — Ingredient Safety Directory",
  description:
    "Evidence-based cosmetic ingredient safety. Every claim traced to its source.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${geistMono.variable}`}>
      <body className="min-h-dvh bg-background text-foreground font-sans antialiased">
        <header className="border-b border-border">
          <div className="max-w-2xl mx-auto px-5 py-4">
            <a href="/" className="text-foreground no-underline">
              <span className="font-semibold tracking-tight text-lg">
                The Dose
              </span>
            </a>
          </div>
        </header>
        <main className="max-w-2xl mx-auto px-5 py-8 flex-1">{children}</main>
        <footer className="border-t border-border mt-16">
          <div className="max-w-2xl mx-auto px-5 py-6 text-sm text-foreground-muted">
            Every claim traced to its source. No scores. No sponsors.
          </div>
        </footer>
      </body>
    </html>
  );
}
