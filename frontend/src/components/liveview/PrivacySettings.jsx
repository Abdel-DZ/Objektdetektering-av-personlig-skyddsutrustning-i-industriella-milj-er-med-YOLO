// src/components/liveview/PrivacySettings.jsx

// ------------------------------------------------------------
// DATA PROTECTION PANEL (admin only, GDPR)
// How long the detailed per-person log is kept. Older days are turned
// into anonymous totals every night (the yearly trend keeps working)
// and then deleted.
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "../Styles";
import { API_URL } from "../../../api/config";

async function call(token, body) {
  const res = await fetch(`${API_URL}/system/privacy`, {
    method: body ? "POST" : "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 403) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Fel");
  return data;
}

const CHOICES = [30, 90, 180, 365, 730];

export function PrivacySettings({ token }) {
  const [info, setInfo] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    call(token).then(setInfo).catch((e) => setMsg({ ok: false, text: e.message }));
  }, [token]);

  if (!info) return null; // only admins

  async function save(body, okText) {
    setBusy(true);
    setMsg(null);
    try {
      setInfo(await call(token, body));
      setMsg({ ok: true, text: okText });
      setTimeout(() => setMsg(null), 3000);
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    }
    setBusy(false);
  }

  const days = info.retention_days;
  const choices = CHOICES.includes(days) ? CHOICES : [...CHOICES, days].sort((a, b) => a - b);
  const hint = { fontSize: 11, color: "#6B7280" };
  const run = info.last_run;

  return (
    <div style={S.panel}>
      <div style={{ ...S.panelTitle, display: "flex", justifyContent: "space-between" }}>
        <span>Dataskydd (GDPR)</span>
        {msg && <span style={{ color: msg.ok ? "#22C55E" : "#EF4444", maxWidth: 260, textAlign: "right" }}>{msg.text}</span>}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 12, color: "#D1D5DB" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span>Spara detaljloggen i</span>
          <select
            value={days}
            disabled={busy}
            onChange={(e) => save({ retention_days: Number(e.target.value) }, "Sparat")}
            style={{ ...S.input, width: "auto", padding: "4px 8px" }}
          >
            {choices.map((d) => (
              <option key={d} value={d}>
                {d} dagar
              </option>
            ))}
          </select>
        </div>
        <div style={hint}>
          Detaljloggen ("Person 7 utan hjälm 07:42–09:15") kan peka ut en anställd och raderas därför efter
          vald tid. Innan dess räknas den om till anonyma siffror per dag, så års­statistiken finns kvar.
          Säkerhetskopior sparas {info.backup_keep_days} dagar.
        </div>
        <div style={hint}>
          Äldsta detaljrad: {info.oldest_detail_day || "–"} · Statistik sedan: {info.oldest_summary_day || info.oldest_detail_day || "–"}
          {run && ` · Senaste rensning: ${run.at.replace("T", " ")} (${run.days} dagar, ${run.periods + run.incidents} rader)`}
        </div>
        {info.last_error && <div style={{ ...hint, color: "#EF4444" }}>Senaste fel: {info.last_error}</div>}
        <div>
          <button
            style={S.btn("secondary")}
            disabled={busy}
            onClick={() => save({ run_now: true }, "Rensning klar")}
            title="Görs annars automatiskt varje natt"
          >
            {busy ? "Arbetar…" : "Rensa gamla rader nu"}
          </button>
        </div>
      </div>
    </div>
  );
}
