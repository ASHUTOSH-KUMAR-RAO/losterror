import type { Metadata, Viewport } from "next";
import { Martian_Mono, Schibsted_Grotesk, Yellowtail } from "next/font/google";
import type { ReactNode } from "react";
import { Nav } from "@/components/Nav";
import { DESCRIPTION, TITLE } from "@/lib/site";
import "./globals.css";

const sans = Schibsted_Grotesk({ subsets: ["latin"], variable: "--f-sans" });
const mono = Martian_Mono({ subsets: ["latin"], variable: "--f-mono", axes: ["wdth"] });
const hand = Yellowtail({ subsets: ["latin"], weight: "400", variable: "--f-hand" });

const site = process.env.SITE_URL ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL && `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`);

export const metadata: Metadata = {
  // Where the social image is served from. Set SITE_URL when the site has a domain.
  metadataBase: new URL(site || "http://localhost:3000"),
  title: TITLE,
  description: DESCRIPTION,
  applicationName: "LostError",
  openGraph: { title: TITLE, description: DESCRIPTION, siteName: "LostError", type: "website" },
  twitter: { card: "summary_large_image", title: TITLE, description: DESCRIPTION },
};

export const viewport: Viewport = { themeColor: "#1A1718", colorScheme: "dark" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable} ${hand.variable}`}>
      <body>
        <a className="skip" href="#main">Skip to content</a>
        <Nav />
        {children}
      </body>
    </html>
  );
}
