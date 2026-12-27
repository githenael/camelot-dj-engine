// Every position on the Camelot wheel has a color, in order around the rainbow,
// so keys that mix well look alike.
const COLORS = [
  "#d93a27", "#e8761a", "#f0a202", "#a3b81d", "#3f9a3a", "#14804a",
  "#0b8481", "#1579b8", "#2c58c4", "#5a45b4", "#983aa8", "#cc2f72",
];
const DARK_TEXT = [2, 3, 4]; // orange, amber and lime are too light for white

export type KeyColor = { color: string; text: string };

export function keyColor(camelot: string | null | undefined): KeyColor {
  const n = Number(camelot?.trim().match(/^(\d{1,2})/)?.[1]);
  if (!(n >= 1 && n <= 12)) return { color: "#8b978f", text: "#ffffff" };
  return { color: COLORS[n - 1], text: DARK_TEXT.includes(n) ? "var(--ink)" : "#ffffff" };
}

/** B keys are major, A keys are minor. */
export const isMajor = (camelot: string | null | undefined) =>
  /b\s*$/i.test(camelot ?? "");
