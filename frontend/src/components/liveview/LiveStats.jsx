// frontend/src/components/liveview/LiveStats.jsx

// ------------------------------------------------------------
// LIVE VIEW STATS PANEL
// Displays FPS, frame number, risk level and basic detection stats.
// ------------------------------------------------------------

import React from "react";
import { itemTitle, profileSv } from "../../utils/sv";
import { RiskBadge } from "../../components/RiskBadge";

const CAM_COLOR = { running: "#22C55E", starting: "#FACC15", error: "#EF4444", stopped: "#6B7280" };
const CAM_TEXT = { running: "IGÅNG", starting: "STARTAR", error: "FEL", stopped: "AV" };

export default function LiveStats({
  fps,
  frame,
  persons,
  ppeErrors,
  alerts,
  ppeProfile,
  onProfileChange,
  cameraName,
  cameraStatus,
}) {
  // Count critical alerts
  const criticalCount = alerts.filter((a) => a.severity === "critical").length;

  // Determine risk level based on critical alerts
  const riskLevel = criticalCount >= 3 ? 3 : criticalCount >= 1 ? 2 : 1;

  // Available PPE profiles
  const profiles = ["default", "factory", "construction", "laboratory"];

  // Render stats row
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 16,
        marginBottom: 16,
        flexWrap: "wrap",
      }}
    >
      <div
        style={{
          fontSize: 10,
          letterSpacing: 3,
          textTransform: "uppercase",
          color: "#4B5563",
        }}
      >
        Live
      </div>

      <div style={{ flex: 1 }} />

      <div
        style={{
          display: "flex",
          gap: 12,
          fontSize: 11,
          fontFamily: "'Roboto Mono', monospace",
          alignItems: "center",
        }}
      >
        {/* Camera status */}
        {cameraName && (
          <span style={{ color: CAM_COLOR[cameraStatus] || "#6B7280" }}>
            ● {cameraName.toUpperCase()} {CAM_TEXT[cameraStatus] || ""}
          </span>
        )}

        {/* FPS */}
        <span style={{ color: "#6B7280" }}>
          BILDER/S: <span style={{ color: "#E5E7EB" }}>{fps}</span>
        </span>

        {/* Frame number */}
        <span style={{ color: "#6B7280" }}>
          BILDRUTA: <span style={{ color: "#E5E7EB" }}>{frame}</span>
        </span>

        {/* ------------------------------------------------------------
            PPE PROFILE DROPDOWN
            Allows switching active PPE profile in real-time
        ------------------------------------------------------------ */}
        <select
          value={ppeProfile?.active_profile || "default"}
          onChange={(e) => onProfileChange && onProfileChange(e.target.value)}
          style={{
            background: "#1A1D23",
            color: "#E5E7EB",
            border: "1px solid #2A2E36",
            borderRadius: 4,
            padding: "2px 8px",
            fontSize: 11,
            fontFamily: "'Roboto Mono', monospace",
            cursor: "pointer",
            textTransform: "uppercase",
            letterSpacing: 1,
          }}
        >
          {profiles.map((p) => (
            <option key={p} value={p}>
              {profileSv(p).toUpperCase()}
            </option>
          ))}
        </select>

        {/* Risk badge */}
        <RiskBadge level={riskLevel} />
      </div>

      {/* ------------------------------------------------------------
          ACTIVE PPE REQUIREMENTS BADGES
          Displays required PPE items for the active profile
      ------------------------------------------------------------ */}
      {ppeProfile?.required_ppe?.length > 0 && (
        <div
          style={{
            width: "100%",
            display: "flex",
            alignItems: "center",
            gap: 8,
            marginTop: 4,
          }}
        >
          <span
            style={{
              fontSize: 10,
              color: "#4B5563",
              letterSpacing: 2,
              textTransform: "uppercase",
            }}
          >
            Aktiva krav:
          </span>
          {ppeProfile.required_ppe.map((item) => (
            <span
              key={item}
              style={{
                background: "#1A1D23",
                border: "1px solid #3B82F6",
                color: "#3B82F6",
                borderRadius: 4,
                padding: "2px 8px",
                fontSize: 10,
                fontFamily: "'Roboto Mono', monospace",
                textTransform: "uppercase",
                letterSpacing: 1,
              }}
            >
              {itemTitle(item)}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
