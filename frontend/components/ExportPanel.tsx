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
    <div className="row" style={{ gap: 10, marginTop: 8, flexWrap: "wrap" }}>
      <span className="muted">Export this set as</span>
      <select
        className="select"
        style={{ maxWidth: 200 }}
        value={format}
        onChange={(e) => setFormat(e.target.value as ExportFormat)}
      >
        <option value="rekordbox">Rekordbox XML</option>
        <option value="serato">Serato crate</option>
      </select>
      <button className="btn" onClick={handleExport} disabled={busy || trackIds.length === 0}>
        {busy ? "Exporting…" : "Download"}
      </button>
      {error && <span className="error">{error}</span>}
    </div>
  );
}
