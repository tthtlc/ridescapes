import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet.markercluster/dist/MarkerCluster.Default.css";
import { Providers } from "./providers";

const archivo = localFont({
  src: [{ path: "../public/fonts/Archivo-Latin-Variable.woff2", weight: "100 900", style: "normal" }],
  variable: "--font-archivo",
  display: "swap",
  fallback: ["ui-sans-serif", "system-ui", "sans-serif"],
});

export const metadata: Metadata = {
  title: {
    default: "RideScapes — Singapore cycling, with evidence",
    template: "%s · RideScapes",
  },
  description:
    "Heritage, nature, photography and social rides on Singapore's mapped cycling network — with every line's evidence shown before you leave.",
  applicationName: "RideScapes",
  robots: { index: false, follow: false },
  openGraph: {
    title: "RideScapes — Singapore cycling, with evidence",
    description:
      "Heritage, nature, photography and social rides on Singapore's mapped cycling network — with every line's evidence shown before you leave.",
    type: "website",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#edf1ec" },
    { media: "(prefers-color-scheme: dark)", color: "#0e1614" },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-SG" className={archivo.variable}>
      <body>
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-sm focus:bg-ink focus:px-4 focus:py-3 focus:text-surface"
        >
          Skip to main content
        </a>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
