// src/components/liveview/DetectionSettings.jsx

// ------------------------------------------------------------
// DETECTION SETTINGS PANEL
// - SAHI: also scans the image in 4 parts, finds small / far-away
//   people. About 3x slower: meant for a GPU / Jetson.
// - Re-identification: a person who leaves and comes back the same day
//   keeps their number, so the alarm is not repeated.
// Only admin/manager can change; others see the current state.
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "../Styles";
import { getDetectionSettings, saveDetectionSettings } from "../../../api/settings";

export function DetectionSettings({ token, onUnauthorized }) {
  const [cfg, setCfg] = useState(null);
  const [threshold, setThreshold] = useState(0.95);
  const [maxPerHour, setMaxPerHour] = useState(200);
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    const load = () =>
      getDetectionSettings(token)
        .then((c) => {
          setCfg(c);
          setThreshold(c.reid_match_threshold);
          setMaxPerHour(c.ai_max_per_hour);
        })
        .catch((e) => setMsg(e.message));
    load();
    // AI usage, errors and the device in use change while the camera runs
    const timer = setInterval(() => {
      getDetectionSettings(token)
        .then((c) => setCfg((old) => ({ ...old, ai_used_last_hour: c.ai_used_last_hour,
                                         ai_last_error: c.ai_last_error, ai_key_present: c.ai_key_present,
                                         device_active: c.device_active })))
        .catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
  }, [token]);

  async function save(changes) {
    try {
      const c = await saveDetectionSettings(token, changes);
      setCfg(c);
      setThreshold(c.reid_match_threshold);
      setMaxPerHour(c.ai_max_per_hour);
      setMsg("Sparat");
      setTimeout(() => setMsg(null), 2000);
    } catch (e) {
      if (String(e.message).includes("401")) onUnauthorized?.();
      setMsg(e.message);
    }
  }

  if (!cfg) return null;
  const disabled = !cfg.can_edit;

  const row = { display: "flex", alignItems: "center", gap: 10, fontSize: 12, color: "#D1D5DB" };
  const hint = { fontSize: 11, color: "#6B7280", marginLeft: 26, marginTop: 2 };

  return (
    <div style={S.panel}>
      <div style={{ ...S.panelTitle, display: "flex", justifyContent: "space-between" }}>
        <span>Detektering</span>
        {msg && <span style={{ color: msg === "Sparat" ? "#22C55E" : "#EF4444" }}>{msg}</span>}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div>
          <div style={row}>
            <span style={{ width: 120 }}>Beräkning</span>
            <select
              value={cfg.device}
              disabled={disabled}
              onChange={(e) => save({ device: e.target.value })}
              style={{ ...S.input, width: "auto", padding: "4px 8px" }}
            >
              <option value="auto">Auto (GPU om den finns)</option>
              <option value="gpu" disabled={!cfg.gpu_available}>GPU</option>
              <option value="cpu">CPU</option>
            </select>
          </div>
          <div style={{ ...hint, marginLeft: 0 }}>
            {cfg.device_active ? `Används nu: ${cfg.device_active}` : "Kameran är inte igång."}
            {!cfg.gpu_available && " Ingen GPU hittades på datorn."}
          </div>
        </div>

        <div>
          <div style={row}>
            <span style={{ width: 120 }}>Max bilder/s</span>
            <select
              value={cfg.max_fps}
              disabled={disabled}
              onChange={(e) => save({ max_fps: Number(e.target.value) })}
              style={{ ...S.input, width: "auto", padding: "4px 8px" }}
            >
              {[5, 10, 15, 20, 30].map((n) => (
                <option key={n} value={n}>{n} per kamera</option>
              ))}
              <option value={0}>Obegränsat</option>
            </select>
          </div>
          <div style={{ ...hint, marginLeft: 0 }}>
            Datorns kraft delas mellan alla kameror. Lägre = plats för fler kameror. 10 räcker för skyddsutrustning.
          </div>
        </div>

        <div>
          <label style={row}>
            <input
              type="checkbox"
              checked={cfg.sahi_enabled}
              disabled={disabled}
              onChange={(e) => save({ sahi_enabled: e.target.checked })}
            />
            SAHI — hitta små personer långt bort
          </label>
          <div style={hint}>Färre missar, men ca 3× långsammare. Kräver GPU för realtid.</div>
        </div>

        <div>
          <label style={row}>
            <input
              type="checkbox"
              checked={cfg.reid_enabled}
              disabled={disabled}
              onChange={(e) => save({ reid_enabled: e.target.checked })}
            />
            Känn igen personer under dagen
          </label>
          <div style={hint}>Samma person behåller sitt nummer när hen kommer tillbaka. Nollställs varje ny dag.</div>
        </div>

        <div style={{ ...row, opacity: cfg.reid_enabled ? 1 : 0.4 }}>
          <span style={{ width: 120 }}>Matchningskrav</span>
          <input
            type="range"
            min="0.8"
            max="0.99"
            step="0.01"
            value={threshold}
            disabled={disabled || !cfg.reid_enabled}
            onChange={(e) => setThreshold(Number(e.target.value))}
            onMouseUp={() => save({ reid_match_threshold: threshold })}
            onKeyUp={() => save({ reid_match_threshold: threshold })}
            style={{ flex: 1 }}
          />
          <span style={{ width: 36, textAlign: "right" }}>{threshold.toFixed(2)}</span>
        </div>
        <div style={{ ...hint, marginLeft: 0, marginTop: -8 }}>
          Högre = striktare (färre ihopblandningar, men en återvändande person får oftare nytt nummer).
        </div>

        <div style={{ borderTop: "1px solid #2A2E36", paddingTop: 12 }}>
          <label style={row}>
            <input
              type="checkbox"
              checked={cfg.ai_enabled}
              disabled={disabled}
              onChange={(e) => save({ ai_enabled: e.target.checked })}
            />
            AI-kontroll av larm (Claude)
          </label>
          <div style={hint}>
            Skickar en bild av personen per nytt larm. Claude bekräftar eller avfärdar (t.ex. keps ≠ hjälm).
          </div>
        </div>

        <div style={{ ...row, opacity: cfg.ai_enabled ? 1 : 0.4 }}>
          <span style={{ width: 120 }}>Max per timme</span>
          <input
            type="number"
            min="1"
            max="5000"
            value={maxPerHour}
            disabled={disabled || !cfg.ai_enabled}
            onChange={(e) => setMaxPerHour(e.target.value)}
            onBlur={() => {
              const n = Math.min(5000, Math.max(1, parseInt(maxPerHour, 10) || 1));
              setMaxPerHour(n);
              if (n !== cfg.ai_max_per_hour) save({ ai_max_per_hour: n });
            }}
            style={{ ...S.input, width: 80, padding: "4px 8px" }}
          />
          <span style={{ color: "#6B7280" }}>använt senaste timmen: {cfg.ai_used_last_hour}</span>
        </div>

        {cfg.ai_enabled && !cfg.ai_key_present && (
          <div style={{ ...hint, marginLeft: 0, color: "#F59E0B" }}>
            Ingen API-nyckel: lägg ANTHROPIC_API_KEY i backend/.env och starta om backend. Larmen fungerar som vanligt utan AI.
          </div>
        )}
        {cfg.ai_enabled && cfg.ai_last_error && (
          <div style={{ ...hint, marginLeft: 0, color: "#EF4444" }}>Senaste fel: {cfg.ai_last_error}</div>
        )}

        {disabled && <div style={{ ...hint, marginLeft: 0 }}>Endast admin/manager kan ändra.</div>}
      </div>
    </div>
  );
}
