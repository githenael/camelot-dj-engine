"use client";

import { useState } from "react";
import { API_URL } from "@/lib/api";
import { workspaceId } from "@/lib/workspace";

const HELPER =
  "https://raw.githubusercontent.com/githenael/camelot-dj-engine/main/bridge/rekordbox_helper.py";

/** Rekordbox encrypts its library, so a web page can't read it. This shows the
 *  one command that connects it instead. */
export function RekordboxHelp() {
  const [copied, setCopied] = useState(false);
  const command = `uv run ${HELPER} --server ${API_URL} --workspace ${workspaceId()}`;

  async function copy() {
    await navigator.clipboard.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <section className="panel help">
      <h2>Connect Rekordbox</h2>
      <p>
        Rekordbox locks its library, so a small helper on your computer reads it and
        sends Camelot your track details and what you play. It never changes anything
        in Rekordbox. It works with Rekordbox 6 and 7.
      </p>
      <ol>
        <li>
          Install{" "}
          <a href="https://docs.astral.sh/uv/getting-started/installation/" target="_blank" rel="noreferrer">
            uv
          </a>
          , a free tool that runs the helper.
        </li>
        <li>
          Run this in Terminal and leave it open while you play:
          <div className="command">
            <code>{command}</code>
            <button type="button" className="plain" onClick={copy}>
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </li>
        <li>
          In Rekordbox, open Preferences, Advanced, Browse and lower the playback time
          setting. Rekordbox only reports a track once it has played that long, and it
          starts at 60 seconds.
        </li>
      </ol>
      <p className="soft">The command contains your private workspace key, so don&apos;t share it.</p>
    </section>
  );
}
