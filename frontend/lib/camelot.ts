// Camelot wheel -> color. Key hue = (number-1)*30deg around a 12-hue wheel.
// A (minor) reads deeper, B (major) brighter — matches the DESIGN.md spec.

export function camelotColor(camelot: string | null | undefined): string {
  const parsed = parseCamelot(camelot);
  if (!parsed) return "hsl(232 12% 46%)";
  const { number, isMajor } = parsed;
  const hue = ((number - 1) * 30) % 360;
  return `hsl(${hue} 78% ${isMajor ? 58 : 48}%)`;
}

export function camelotGlow(camelot: string | null | undefined): string {
  const parsed = parseCamelot(camelot);
  if (!parsed) return "hsl(232 12% 46% / 0.5)";
  const hue = ((parsed.number - 1) * 30) % 360;
  return `hsl(${hue} 85% 60% / 0.55)`;
}

function parseCamelot(
  camelot: string | null | undefined
): { number: number; isMajor: boolean } | null {
  if (!camelot) return null;
  const m = camelot.trim().match(/^(\d{1,2})\s*([ABab])?/);
  if (!m) return null;
  const number = parseInt(m[1], 10);
  if (number < 1 || number > 12) return null;
  return { number, isMajor: (m[2] || "A").toUpperCase() === "B" };
}
