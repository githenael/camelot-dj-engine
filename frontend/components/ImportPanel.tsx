"use client";

import { useState } from "react";
import { importLibrary } from "@/lib/api";

export function ImportPanel({ onImported }: { onImported: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<string | null>(null);

  async function handleImport() {
    if (!file) return;
    setBusy(true);
    setError(null);
    setSummary(null);
    try {
      const result = await importLibrary(file, source || undefined);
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
      <p className="muted" style={{ marginTop: 0 }}>
        Upload a Rekordbox XML or Serato/MIK CSV export.
      </p>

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

      {summary && <p className="muted" style={{ color: "var(--good)" }}>{summary}</p>}
      {error && <p className="error">{error}</p>}
    </div>
  );
}
