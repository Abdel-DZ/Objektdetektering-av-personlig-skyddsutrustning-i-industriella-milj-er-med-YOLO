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
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    getDetectionSettings(token)
      .then((c) => {
        setCfg(c);
        setThreshold(c.reid_match_threshold);
      })
      .catch((e) => setMsg(e.message));
  }, [token]);

  async function save(changes) {
    try {
      const c = await saveDetectionSettings(token, changes);
      setCfg(c);
      setThreshold(c.reid_match_threshold);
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

        {disabled && <div style={{ ...hint, marginLeft: 0 }}>Endast admin/manager kan ändra.</div>}
      </div>
    </div>
  );
}
