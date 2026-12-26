// Which private workspace this browser uses on the hosted version. The id is
// random and unguessable, and it is the only key to the libraries behind it, so
// it is sent as a header and never put in a URL. A local install ignores it.
const KEY = "camelot-workspace";
let cached: string | null = null;

function randomId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(24));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export function workspaceId(): string {
  if (cached) return cached;
  try {
    cached = localStorage.getItem(KEY);
    if (!cached) {
      cached = randomId();
      localStorage.setItem(KEY, cached);
    }
  } catch {
    cached = randomId(); // storage blocked: lasts until the tab closes
  }
  return cached;
}
