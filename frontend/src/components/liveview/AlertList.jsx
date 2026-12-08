// frontend/src/components/liveview/AlertList.jsx

// ------------------------------------------------------------
// ALERT LIST PANEL
// Displays active alerts with severity, timestamp and description.
// ------------------------------------------------------------

import React from "react";
import { describeSv, severitySv } from "../../utils/sv";
import { SEV_COLOR } from "../../components/Styles";

// Claude's verdict on a PPE alarm (backend/engine/ai_review.py)
export const AI_BADGE = {
  pending: { label: "AI granskar…", color: "#9CA3AF" },
  confirmed: { label: "✓ Bekräftat av AI", color: "#F59E0B" },
  rejected: { label: "✗ Avfärdat av AI", color: "#22C55E" },
  unsure: { label: "? AI osäker", color: "#9CA3AF" },
  error: { label: "AI-fel", color: "#EF4444" },
};

// E-mail / Teams notification of a PPE alarm (backend/engine/notify.py)
export const NOTIFY_BADGE = {
  pending: { label: "✉ Aviserar…", color: "#9CA3AF" },
  sent: { label: "✉ Aviserad", color: "#60A5FA" },
  failed: { label: "✉ Avisering misslyckades", color: "#EF4444" },
};

export default function AlertList({ alerts }) {
  // Count critical alerts
  const criticalCount = alerts.filter((a) => a.severity === "critical").length;

  return (
    <div
      style={{
        background: "#1A1D23",
        borderRadius: 6,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        border: "1px solid #2A2E36",
        height: "calc(100vh - 120px)", // Fixed height — scrolls inside, never grows beyond viewport
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "14px 16px",
          borderBottom: "1px solid #2A2E36",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
        }}
      >
        <span
          style={{
            fontSize: 10,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: "#6B7280",
          }}
        >
          Aktiva larm
        </span>

        <span
          style={{
            background: "#EF4444",
            color: "#fff",
            padding: "2px 6px",
            borderRadius: 4,
            fontSize: 10,
            fontWeight: 600,
          }}
        >
          {criticalCount} KRITISKA
        </span>
      </div>

      {/* Scrollable alert list */}
      <div
        style={{
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: 0,
          flex: 1,
          minHeight: 0,
        }}
      >
        {alerts.map((alert) => (
          <div
            key={alert.id + alert.timestamp}
            style={{
              padding: "10px 16px",
              borderBottom: "1px solid #1F2329",
              borderLeft: `3px solid ${SEV_COLOR[alert.severity] || "#6B7280"}`,
              background:
                alert.severity === "critical" ? "#EF444408" : "transparent",
            }}
          >
            {/* Severity + timestamp */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                marginBottom: 4,
              }}
            >
              <span
                style={{
                  background: SEV_COLOR[alert.severity] || "#6B7280",
                  color: "#000",
                  padding: "2px 6px",
                  borderRadius: 4,
                  fontSize: 10,
                  fontWeight: 600,
                  textTransform: "uppercase",
                }}
              >
                {severitySv(alert.severity)}
              </span>

              <span
                style={{
                  fontSize: 10,
                  color: "#4B5563",
                  fontFamily: "'Roboto Mono', monospace",
                }}
              >
                {new Date(alert.timestamp).toLocaleTimeString("sv-SE")}
              </span>
            </div>

            {/* Description */}
            <div style={{ fontSize: 12, color: "#D1D5DB", lineHeight: 1.4 }}>
              {describeSv(alert.description)}
            </div>

            {/* AI review (Claude) */}
            {alert.ai_verdict && AI_BADGE[alert.ai_verdict] && (
              <div
                title={alert.ai_reason || ""}
                style={{
                  marginTop: 4,
                  fontSize: 11,
                  color: AI_BADGE[alert.ai_verdict].color,
                }}
              >
                {AI_BADGE[alert.ai_verdict].label}
                {alert.ai_reason ? ` — ${alert.ai_reason}` : ""}
              </div>
            )}

            {/* E-mail / Teams notification */}
            {alert.notify_status && NOTIFY_BADGE[alert.notify_status] && (
              <div
                title={alert.notify_detail || ""}
                style={{ marginTop: 3, fontSize: 11, color: NOTIFY_BADGE[alert.notify_status].color }}
              >
                {NOTIFY_BADGE[alert.notify_status].label}
                {alert.notify_detail ? ` (${alert.notify_detail})` : ""}
              </div>
            )}

            {/* Frame + person */}
            <div style={{ fontSize: 10, color: "#4B5563", marginTop: 3 }}>
              {alert.camera_name ? `${alert.camera_name} · ` : ""}FRM:{alert.frame_id} · P#{alert.person_id}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
