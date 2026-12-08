// src/components/liveview/CameraSettings.jsx

// ------------------------------------------------------------
// CAMERAS PANEL (admin / manager only)
// Add, rename, turn on/off and remove cameras. Every camera runs in
// the background on the server, also when nobody watches it.
// ------------------------------------------------------------

import React, { useState } from "react";
import { profileSv } from "../../utils/sv";
import { S } from "../Styles";
import { addCamera, deleteCamera, updateCamera } from "../../../api/cameras";

export const STATUS = {
  running: { label: "Igång", color: "#22C55E" },
  starting: { label: "Startar", color: "#FACC15" },
  error: { label: "Fel", color: "#EF4444" },
  stopped: { label: "Av", color: "#6B7280" },
};

const PROFILES = ["global", "default", "factory", "construction", "laboratory"];

export function CameraSettings({ token, cameras, canEdit, onChanged }) {
  const [name, setName] = useState("");
  const [source, setSource] = useState("");
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  if (!canEdit) return null;

  async function run(fn, okText) {
    setBusy(true);
    setMsg(null);
    try {
      await fn();
      setMsg({ ok: true, text: okText });
      setTimeout(() => setMsg(null), 2000);
      onChanged();
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    }
    setBusy(false);
  }

  const input = { ...S.input, padding: "6px 10px", boxSizing: "border-box" };

  return (
    <div style={S.panel}>
      <div style={{ ...S.panelTitle, display: "flex", justifyContent: "space-between" }}>
        <span>Kameror</span>
        {msg && <span style={{ color: msg.ok ? "#22C55E" : "#EF4444", maxWidth: 260, textAlign: "right" }}>{msg.text}</span>}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {cameras.map((c) => {
          const st = STATUS[c.status] || STATUS.stopped;
          return (
            <div key={c.id} style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 12, color: "#D1D5DB" }}>
              <input
                type="checkbox"
                title="På / av"
                checked={c.enabled}
                disabled={busy}
                onChange={(e) => run(() => updateCamera(token, c.id, { enabled: e.target.checked }), "Sparat")}
              />
              <input
                style={{ ...input, width: 140 }}
                defaultValue={c.name}
                key={c.name}
                onBlur={(e) => {
                  const v = e.target.value.trim();
                  if (v && v !== c.name) run(() => updateCamera(token, c.id, { name: v }), "Sparat");
                }}
              />
              <input
                style={{ ...input, flex: 1, minWidth: 0 }}
                defaultValue={c.source}
                key={c.source}
                onBlur={(e) => {
                  const v = e.target.value.trim();
                  if (v && v !== c.source) run(() => updateCamera(token, c.id, { source: v }), "Sparat");
                }}
              />
              <select
                title="Krav på skyddsutrustning för den här kameran"
                style={{ ...input, width: 120 }}
                value={c.ppe_profile}
                disabled={busy}
                onChange={(e) => run(() => updateCamera(token, c.id, { ppe_profile: e.target.value }), "Sparat")}
              >
                {PROFILES.map((p) => (
                  <option key={p} value={p}>
                    {`Profil: ${profileSv(p)}`}
                  </option>
                ))}
              </select>
              <select
                title="SAHI (små personer långt bort) för den här kameran"
                style={{ ...input, width: 125 }}
                value={c.sahi}
                disabled={busy}
                onChange={(e) => run(() => updateCamera(token, c.id, { sahi: e.target.value }), "Sparat")}
              >
                <option value="default">SAHI: globalt</option>
                <option value="on">SAHI: på</option>
                <option value="off">SAHI: av</option>
              </select>
              <span style={{ color: st.color, width: 50 }} title={c.error || ""}>{st.label}</span>
              <button
                style={S.btn("secondary")}
                disabled={busy}
                onClick={() =>
                  window.confirm(`Ta bort ${c.name}? Loggarna sparas.`) &&
                  run(() => deleteCamera(token, c.id), "Borttagen")
                }
              >
                Ta bort
              </button>
            </div>
          );
        })}

        <div style={{ display: "flex", gap: 10, marginTop: 6 }}>
          <input style={{ ...input, width: 140 }} placeholder="Namn, t.ex. Lager" value={name} onChange={(e) => setName(e.target.value)} />
          <input
            style={{ ...input, flex: 1, minWidth: 0 }}
            placeholder="0 (USB-kamera), rtsp://..., eller sökväg till videofil"
            value={source}
            onChange={(e) => setSource(e.target.value)}
          />
          <button
            style={S.btn("primary")}
            disabled={busy || !name.trim() || !source.trim()}
            onClick={() =>
              run(async () => {
                await addCamera(token, { name: name.trim(), source: source.trim() });
                setName("");
                setSource("");
              }, "Kamera tillagd")
            }
          >
            Lägg till
          </button>
        </div>
      </div>
    </div>
  );
}
