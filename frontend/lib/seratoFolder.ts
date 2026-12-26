// Follow a DJ's Serato from the web page. Serato rewrites a history file as they
// play, so with permission to read the `_Serato_` folder the page can watch that
// file and send each new version to the backend. Read-only: it never asks to write.

interface PickerWindow {
  showDirectoryPicker?: (options: {
    id?: string;
    mode?: "read";
    startIn?: "music";
  }) => Promise<FileSystemDirectoryHandle>;
}
// The async iterators are missing from TypeScript 5.5's DOM types.
type IterableDirectory = FileSystemDirectoryHandle & {
  keys(): AsyncIterableIterator<string>;
};

export interface SeratoFolder {
  dir: FileSystemDirectoryHandle;
  /** Null for a folder on an external drive: Serato keeps history on the main one. */
  sessions: FileSystemDirectoryHandle | null;
  libraryName: string;
}

export class SeratoFolderError extends Error {}

const CHECK_MS = 2000;

/** Chrome, Edge and other Chromium browsers on a computer. */
export function canReadFolders(): boolean {
  return typeof window !== "undefined" && "showDirectoryPicker" in window;
}

/** Ask for the folder. Resolves to null if the DJ closes the picker. */
export async function pickSeratoFolder(): Promise<SeratoFolder | null> {
  let picked: FileSystemDirectoryHandle;
  try {
    picked = await (window as PickerWindow).showDirectoryPicker!({
      id: "serato",
      mode: "read",
      startIn: "music",
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") return null;
    throw e;
  }
  return openSeratoFolder(picked);
}

export async function openSeratoFolder(
  picked: FileSystemDirectoryHandle
): Promise<SeratoFolder> {
  const dir = picked.name === "_Serato_" ? picked : await child(picked, "_Serato_");
  if (!dir) {
    throw new SeratoFolderError(
      `There's no _Serato_ folder in “${picked.name}”. It's usually inside your Music folder.`
    );
  }
  const history = await child(dir, "History");
  const sessions = history && (await child(history, "Sessions"));
  return {
    dir,
    sessions,
    libraryName: sessions
      ? "Serato"
      : `Serato (${picked === dir ? "external drive" : picked.name})`,
  };
}

async function child(
  dir: FileSystemDirectoryHandle,
  name: string
): Promise<FileSystemDirectoryHandle | null> {
  try {
    return await dir.getDirectoryHandle(name);
  } catch (e) {
    if (isGone(e)) return null;
    throw e;
  }
}

function isGone(e: unknown): boolean {
  return (
    e instanceof DOMException &&
    (e.name === "NotFoundError" || e.name === "TypeMismatchError")
  );
}

export async function readDatabase(folder: SeratoFolder): Promise<File> {
  try {
    const handle = await folder.dir.getFileHandle("database V2");
    return await handle.getFile();
  } catch (e) {
    if (isGone(e)) {
      throw new SeratoFolderError("That _Serato_ folder has no library in it yet.");
    }
    throw e;
  }
}

/** Finds the history file Serato is writing to, without re-reading old ones. */
export class SessionWatcher {
  private seen = new Set<string>();
  private newest: { name: string; modified: number } | null = null;
  private sent = "";

  constructor(private sessions: FileSystemDirectoryHandle) {}

  /** The current history file if it changed since the last call, else null. */
  async next(): Promise<ArrayBuffer | null> {
    for await (const name of (this.sessions as IterableDirectory).keys()) {
      if (!name.endsWith(".session") || this.seen.has(name)) continue;
      const file = await this.read(name);
      if (!file) continue;
      this.seen.add(name);
      if (!this.newest || file.lastModified >= this.newest.modified) {
        this.newest = { name, modified: file.lastModified };
      }
    }
    if (!this.newest) return null;
    const file = await this.read(this.newest.name);
    if (!file) return null;
    this.newest.modified = file.lastModified;
    const stamp = `${this.newest.name}:${file.lastModified}:${file.size}`;
    if (stamp === this.sent || file.size === 0) return null;
    try {
      const bytes = await file.arrayBuffer();
      this.sent = stamp;
      return bytes;
    } catch {
      return null; // Serato wrote to it mid-read; the next check gets it
    }
  }

  /** Send the same version again on the next check (after a failed upload). */
  retry() {
    this.sent = "";
  }

  private async read(name: string): Promise<File | null> {
    try {
      return await (await this.sessions.getFileHandle(name)).getFile();
    } catch (e) {
      if (isGone(e)) return null;
      throw e;
    }
  }
}

/** Calls `onChange` with each new version of the history. Returns a stop function. */
export function watchSessions(
  sessions: FileSystemDirectoryHandle,
  onChange: (bytes: ArrayBuffer) => Promise<void>,
  onError: (e: unknown) => void
): () => void {
  const watcher = new SessionWatcher(sessions);
  let busy = false;
  const check = async () => {
    if (busy) return;
    busy = true;
    try {
      const bytes = await watcher.next();
      if (bytes) await onChange(bytes);
    } catch (e) {
      watcher.retry();
      onError(e);
    } finally {
      busy = false;
    }
  };
  check();
  return steadyInterval(check, CHECK_MS);
}

/** Serato usually covers the browser, and Chrome slows a hidden page's timers to
 *  one a minute. A worker's timers keep their pace. */
function steadyInterval(fn: () => void, ms: number): () => void {
  const code = `setInterval(() => postMessage(0), ${ms})`;
  const url = URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
  const worker = new Worker(url);
  worker.onmessage = fn;
  return () => {
    worker.terminate();
    URL.revokeObjectURL(url);
  };
}
