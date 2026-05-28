import React from "react";

export function RiskBadge({ level }) {
  const color = level >= 2.5 ? "#EF4444" : level >= 1.5 ? "#FACC15" : "#22C55E";
  const label = level >= 2.5 ? "HÖG RISK" : level >= 1.5 ? "MEDEL RISK" : "LÅGRISK";
  return (
    <span style={{
      background: `${color}22`,
      color,
      border: `1px solid ${color}55`,
      padding: "2px 10px",
      fontSize: 11,
      fontFamily: "'Roboto Mono', monospace",
      letterSpacing: 1,
    }}>{label}</span>
  );
}
