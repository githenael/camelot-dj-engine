import type { Metadata, Viewport } from "next";
import "@fontsource-variable/overpass";
import "./globals.css";

export const metadata: Metadata = {
  title: "Camelot: figure out what to play next",
  description:
    "Finds the tracks in your DJ library that mix best with the one playing, by key, tempo, energy and genre.",
};

export const viewport: Viewport = { themeColor: "#0f5a3c" };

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
