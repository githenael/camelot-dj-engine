import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DJ Transition Intelligence Engine",
  description:
    "Discover high-quality song transitions from your DJ library using harmonic mixing, BPM, energy, and genre analysis.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
