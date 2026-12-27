import { isMajor, keyColor } from "@/lib/camelot";

/** A track's key, like the sign for a train line. Minor keys are solid, major keys are a ring. */
export function KeyBullet({
  camelot,
  title,
}: {
  camelot: string | null | undefined;
  title?: string;
}) {
  const { color, text } = keyColor(camelot);
  return (
    <span
      className={`key ${isMajor(camelot) ? "major" : ""}`}
      style={{ "--c": color, "--t": text } as React.CSSProperties}
      title={title}
    >
      {camelot ?? "?"}
    </span>
  );
}
