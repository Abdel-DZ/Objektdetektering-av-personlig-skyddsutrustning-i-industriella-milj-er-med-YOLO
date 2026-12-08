// src/components/liveview/NotificationSettings.jsx

// ------------------------------------------------------------
// ALARM NOTIFICATIONS PANEL (admin / manager only)
// One e-mail / Teams message per PPE period. By default only alarms
// Claude confirmed are sent, so false alarms never reach anyone.
// The e-mail server itself is set in backend/.env (SMTP_*).
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "../Styles";
import {
  getNotificationSettings,
  saveNotificationSettings,
  sendTestNotification,
} from "../../../api/notifications";

export function NotificationSettings({ token, aiActive }) {
  const [cfg, setCfg] = useState(null);
  const [emails, setEmails] = useState("");
  const [webhook, setWebhook] = useState("");
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  function apply(c) {
    setCfg(c);
    if (c) {
      setEmails(c.email_to.join(", "));
      setWebhook(c.teams_webhook_url || "");
    }
  }

  useEffect(() => {
    getNotificationSettings(token).then(apply).catch((e) => setMsg({ ok: false, text: e.message }));
  }, [token]);

  async function save(changes) {
    try {
      apply(await saveNotificationSettings(token, changes));
      setMsg({ ok: true, text: "Sparat" });
      setTimeout(() => setMsg(null), 2000);
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    }
  }

  async function test() {
    setBusy(true);
    setMsg(null);
    try {
      const { result } = await sendTestNotification(token);
      const failed = Object.entries(result).filter(([, v]) => v !== "ok");
      setMsg(
        failed.length
          ? { ok: false, text: failed.map(([k, v]) => `${k === "email" ? "E-post" : "Teams"}: ${v}`).join("; ") }
          : { ok: true, text: "Testmeddelande skickat" },
      );
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    }
    setBusy(false);
  }

  if (!cfg) return null; // operators do not see this panel

  const row = { display: "flex", alignItems: "center", gap: 10, fontSize: 12, color: "#D1D5DB" };
  const hint = { fontSize: 11, color: "#6B7280", marginTop: 2 };
  const off = { opacity: cfg.enabled ? 1 : 0.4 };

  return (
    <div style={S.panel}>
      <div style={{ ...S.panelTitle, display: "flex", justifyContent: "space-between" }}>
        <span>Aviseringar</span>
        {msg && <span style={{ color: msg.ok ? "#22C55E" : "#EF4444", maxWidth: 260, textAlign: "right" }}>{msg.text}</span>}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <label style={row}>
          <input type="checkbox" checked={cfg.enabled} onChange={(e) => save({ enabled: e.target.checked })} />
          Skicka avisering vid larm om skyddsutrustning
        </label>
        <div style={{ ...hint, marginTop: -8, marginLeft: 26 }}>
          Ett meddelande per person och period — inte per bildruta. Ingen bild skickas.
        </div>

        <label style={{ ...row, ...off }}>
          <input
            type="checkbox"
            checked={cfg.only_confirmed}
            disabled={!cfg.enabled}
            onChange={(e) => save({ only_confirmed: e.target.checked })}
          />
          Bara larm som AI har bekräftat
        </label>
        {cfg.enabled && cfg.only_confirmed && !aiActive && (
          <div style={{ ...hint, color: "#F59E0B", marginTop: -6 }}>
            AI-kontrollen är inte aktiv: inga aviseringar skickas förrän den är på (eller slå av detta val).
          </div>
        )}

        {/* E-mail */}
        <div style={off}>
          <label style={row}>
            <input
              type="checkbox"
              checked={cfg.email_enabled}
              disabled={!cfg.enabled}
              onChange={(e) => save({ email_enabled: e.target.checked })}
            />
            E-post
          </label>
          <input
            style={{ ...S.input, width: "100%", padding: "6px 10px", marginTop: 6, boxSizing: "border-box" }}
            placeholder="arbetsledare@foretag.se, skydd@foretag.se"
            value={emails}
            disabled={!cfg.enabled || !cfg.email_enabled}
            onChange={(e) => setEmails(e.target.value)}
            onBlur={() => {
              const list = emails.split(",").map((s) => s.trim()).filter(Boolean);
              if (list.join(",") !== cfg.email_to.join(",")) save({ email_to: list });
            }}
          />
          {cfg.email_enabled && !cfg.smtp_configured && (
            <div style={{ ...hint, color: "#F59E0B" }}>
              Ingen e-postserver: fyll i SMTP_HOST m.fl. i backend/.env och starta om backend.
            </div>
          )}
        </div>

        {/* Teams */}
        <div style={off}>
          <label style={row}>
            <input
              type="checkbox"
              checked={cfg.teams_enabled}
              disabled={!cfg.enabled}
              onChange={(e) => save({ teams_enabled: e.target.checked })}
            />
            Microsoft Teams
          </label>
          <input
            style={{ ...S.input, width: "100%", padding: "6px 10px", marginTop: 6, boxSizing: "border-box" }}
            placeholder="https://... (Teams → kanal → Arbetsflöden → webhook)"
            value={webhook}
            disabled={!cfg.enabled || !cfg.teams_enabled}
            onChange={(e) => setWebhook(e.target.value)}
            onBlur={() => webhook.trim() !== (cfg.teams_webhook_url || "") && save({ teams_webhook_url: webhook.trim() })}
          />
        </div>

        <div style={{ ...row, ...off }}>
          <span style={{ width: 120 }}>Max per timme</span>
          <input
            type="number"
            min="1"
            max="1000"
            defaultValue={cfg.max_per_hour}
            key={cfg.max_per_hour}
            disabled={!cfg.enabled}
            onBlur={(e) => {
              const n = Math.min(1000, Math.max(1, parseInt(e.target.value, 10) || 1));
              if (n !== cfg.max_per_hour) save({ max_per_hour: n });
            }}
            style={{ ...S.input, width: 80, padding: "4px 8px" }}
          />
          <span style={{ color: "#6B7280" }}>skickat senaste timmen: {cfg.sent_last_hour}</span>
        </div>

        {cfg.last_error && <div style={{ ...hint, color: "#EF4444" }}>Senaste fel: {cfg.last_error}</div>}

        <div>
          <button
            style={S.btn("secondary")}
            onClick={test}
            disabled={busy || !cfg.channels_active.length}
            title={cfg.channels_active.length ? "" : "Slå på och fyll i en kanal först"}
          >
            {busy ? "Skickar…" : "Skicka testmeddelande"}
          </button>
        </div>
      </div>
    </div>
  );
}
