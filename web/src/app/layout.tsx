import type { Metadata } from "next";
import { Fraunces, Inter, JetBrains_Mono, Newsreader } from "next/font/google";
import "./globals.css";

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-display",
  display: "swap",
  axes: ["opsz"],
});

const newsreader = Newsreader({
  subsets: ["latin"],
  variable: "--font-serif",
  display: "swap",
  style: ["normal", "italic"],
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "The H2 Chemistry Archive — Singapore JC Prelims & GCE A-Level Analytics",
  description:
    "Topic distributions, difficulty calibration, per-paper closeness analytics, and answering strategies across all 17 Singapore Junior Colleges and GCE A-Level H2 Chemistry (9729 / 9476) Paper 1, Paper 2, and Paper 3.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${fraunces.variable} ${newsreader.variable} ${inter.variable} ${jetbrainsMono.variable} scroll-smooth`}
    >
      <body className="min-h-screen antialiased selection:bg-[#8c1d2f]/15 selection:text-[#67101f]">
        {children}
      </body>
    </html>
  );
}
