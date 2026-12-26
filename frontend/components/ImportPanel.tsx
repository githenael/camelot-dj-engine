"use client";

import { useState } from "react";
import { importLibrary } from "@/lib/api";
import { canReadFolders, pickSeratoFolder, readDatabase } from "@/lib/seratoFolder";
import type { ImportSummary, ServerMeta } from "@/lib/types";

export function ImportPanel({
  meta,
  onImported,
}: {
  meta: ServerMeta | null;
  onImported: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<string | null>(null);

  function handleImport() {
    if (file) run(() => importLibrary(file, source || undefined));
  }

  function handleSeratoFolder() {
    run(async () => {
      const folder = await pickSeratoFolder();
      if (!folder) return null;
      return importLibrary(await readDatabase(folder), "serato", folder.libraryName);
    });
  }

  async function run(load: () => Promise<ImportSummary | null>) {
    setBusy(true);
    setError(null);
    setSummary(null);
    try {
      const result = await load();
      if (!result) return;
      setSummary(
        `Imported ${result.tracks_imported} tracks from "${result.library.name}".`
      );
      onImported();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <h2>1 · Import library</h2>

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <input
          className="input"
          type="file"
          accept=".xml,.csv"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <select
          className="select"
          value={source}
          onChange={(e) => setSource(e.target.value)}
        >
          <option value="">Auto-detect format</option>
          <option value="rekordbox">Rekordbox (XML)</option>
          <option value="serato">Serato / MIK (CSV)</option>
        </select>
        <button className="btn" onClick={handleImport} disabled={!file || busy}>
          {busy ? "Importing…" : "Import"}
        </button>
      </div>

      {/* Checked after `meta` loads, so it never differs from the server's HTML. */}
      {meta && canReadFolders() && (
        <button
          className="linkbtn"
          style={{ marginTop: 14 }}
          onClick={handleSeratoFolder}
          disabled={busy}
        >
          Import straight from your Serato folder
        </button>
      )}

      {meta?.hosted && (
        <p className="muted">
          Track details and file paths are uploaded, never your music. Only this
          browser can open them, and they&apos;re deleted after {meta.retention_days} days.
        </p>
      )}

      {summary && <p className="muted" style={{ color: "var(--good)" }}>{summary}</p>}
      {error && <p className="error">{error}</p>}
    </div>
  );
}
