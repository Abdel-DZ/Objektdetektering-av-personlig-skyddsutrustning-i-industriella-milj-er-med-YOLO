// src/components/liveview/BackupSettings.jsx

// ------------------------------------------------------------
// DATABASE BACKUPS PANEL (admin only)
// The server copies the database once a day by itself; here the admin
// sees the copies and can make one right now.
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "../Styles";
import { API_URL } from "../../../api/config";

async function call(token, method = "GET") {
  const res = await fetch(`${API_URL}/system/backups`, {
    method,
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 403) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || "Fel vid säkerhetskopiering");
  return body;
}

export function BackupSettings({ token }) {
  const [info, setInfo] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    call(token).then(setInfo).catch((e) => setMsg({ ok: false, text: e.message }));
  }, [token]);

  if (!info) return null; // only admins see this panel

  async function backupNow() {
    setBusy(true);
    setMsg(null);
    try {
      setInfo(await call(token, "POST"));
      setMsg({ ok: true, text: "Kopia sparad" });
      setTimeout(() => setMsg(null), 2500);
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    }
    setBusy(false);
  }

  const latest = info.backups[0];
  const hint = { fontSize: 11, color: "#6B7280" };

  return (
    <div style={S.panel}>
      <div style={{ ...S.panelTitle, display: "flex", justifyContent: "space-between" }}>
        <span>Säkerhetskopior</span>
        {msg && <span style={{ color: msg.ok ? "#22C55E" : "#EF4444", maxWidth: 260, textAlign: "right" }}>{msg.text}</span>}
      </div>
      {!info.supported ? (
        <div style={hint}>Databasen är inte SQLite: använd databasens egna verktyg för kopior.</div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 12, color: "#D1D5DB" }}>
          <div>
            Senaste kopia:{" "}
            <b>{latest ? latest.created.replace("T", " ") : "ingen än"}</b>
            {latest && <span style={{ color: "#6B7280" }}> ({latest.size_mb} MB)</span>}
          </div>
          <div style={hint}>
            En kopia görs automatiskt varje dag. De {info.keep} senaste sparas i {info.folder}. Antal nu:{" "}
            {info.backups.length}.
          </div>
          {info.last_error && <div style={{ ...hint, color: "#EF4444" }}>Senaste fel: {info.last_error}</div>}
          <div>
            <button style={S.btn("secondary")} onClick={backupNow} disabled={busy}>
              {busy ? "Kopierar…" : "Säkerhetskopiera nu"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
