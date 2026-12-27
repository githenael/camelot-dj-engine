"use client";

import { useState } from "react";
import { exportPlaylist } from "@/lib/api";
import type { ExportFormat } from "@/lib/types";

export function ExportPanel({
  trackIds,
  defaultName,
}: {
  trackIds: number[];
  defaultName: string;
}) {
  const [format, setFormat] = useState<ExportFormat>("rekordbox");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleExport() {
    setBusy(true);
    setError(null);
    try {
      await exportPlaylist(trackIds, format, defaultName);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="inline export">
      <label htmlFor="export-format">Save these as a</label>
      <select
        id="export-format"
        className="input"
        value={format}
        onChange={(e) => setFormat(e.target.value as ExportFormat)}
      >
        <option value="rekordbox">Rekordbox playlist (XML)</option>
        <option value="serato">Serato crate</option>
      </select>
      <button className="plain" onClick={handleExport} disabled={busy || trackIds.length === 0}>
        {busy ? "Saving…" : "Download"}
      </button>
      {error && <span className="error">{error}</span>}
    </div>
  );
}
