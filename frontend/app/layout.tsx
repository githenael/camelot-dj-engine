import type { Metadata } from "next";
import "./globals.css";
import { Backdrop } from "@/components/Backdrop";

export const metadata: Metadata = {
  title: "Camelot · DJ Transition Engine",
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
      <body>
        <Backdrop />
        {children}
      </body>
    </html>
  );
}
