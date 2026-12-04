// src/components/TrendPanel.jsx

// ------------------------------------------------------------
// LONG-TERM TREND (per month)
// Are fewer people working without PPE than before? Built from
// anonymous totals, so it still works after the detailed per-person
// log has been deleted (GDPR, see backend/engine/retention.py).
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "./Styles";
import { BarChart } from "./BarChart";
import { getTrend } from "../../api/stats";

const PPE_SV = { helmet: "Hjälm", vest: "Väst", gloves: "Handskar", safety_shoes: "Skyddsskor",
                 goggles: "Skyddsglasögon", mask: "Mask" };
const MONTHS = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"];

function label(month) {
  const [y, m] = month.split("-");
  return `${MONTHS[Number(m) - 1]} ${y.slice(2)}`;
}

export function TrendPanel({ cameraId }) {
  const [months, setMonths] = useState(12);
  const [rows, setRows] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getTrend(localStorage.getItem("token"), months, cameraId)
      .then((d) => {
        setRows(d.months);
        setError(null);
      })
      .catch((e) => setError(e.message));
  }, [months, cameraId]);

  if (error) return <div style={{ color: "#EF4444", fontSize: 13 }}>Trend: {error}</div>;
  if (!rows) return null;

  const data = rows.map((r) => ({ ...r, label: label(r.month) }));
  const items = [...new Set(rows.flatMap((r) => Object.keys(r.by_item)))];

  // Change: last month with data vs the first one
  const withData = rows.filter((r) => r.frames > 0 || r.periods > 0);
  const first = withData[0];
  const last = withData[withData.length - 1];
  const change =
    first && last && first !== last && first.persons_without_ppe > 0
      ? Math.round(((last.persons_without_ppe - first.persons_without_ppe) / first.persons_without_ppe) * 100)
      : null;

  const cell = { ...S.td, textAlign: "center", padding: "6px 8px" };

  return (
    <div style={{ ...S.panel, padding: 22, marginBottom: 36 }}>
      <div style={{ ...S.panelTitle, marginBottom: 16, display: "flex", alignItems: "center", gap: 12 }}>
        <span>Trend per månad — personer utan skyddsutrustning</span>
        <select
          value={months}
          onChange={(e) => setMonths(Number(e.target.value))}
          style={{ ...S.input, width: "auto", padding: "4px 8px", fontSize: 11 }}
        >
          <option value={6}>6 månader</option>
          <option value={12}>12 månader</option>
          <option value={24}>24 månader</option>
          <option value={36}>36 månader</option>
        </select>
        <div style={{ flex: 1 }} />
        {change !== null && (
          <span style={{ fontSize: 12, color: change <= 0 ? "#22C55E" : "#EF4444" }}>
            {change <= 0 ? "▼" : "▲"} {Math.abs(change)} % sedan {label(first.month)}
          </span>
        )}
      </div>

      <BarChart data={data} valueKey="persons_without_ppe" labelKey="label" color="#F97316" height={240} />

      <div style={{ overflowX: "auto", marginTop: 12 }}>
        <table style={{ ...S.table, fontSize: 11 }}>
          <thead>
            <tr>
              <th style={{ ...S.th, textAlign: "left" }}>Månad</th>
              {data.map((r) => (
                <th key={r.month} style={{ ...S.th, textAlign: "center" }}>{r.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item}>
                <td style={S.td}>Utan {(PPE_SV[item] || item).toLowerCase()}</td>
                {data.map((r) => (
                  <td key={r.month} style={cell}>{r.by_item[item] || "–"}</td>
                ))}
              </tr>
            ))}
            <tr>
              <td style={S.td}>Följde reglerna (bilder)</td>
              {data.map((r) => (
                <td key={r.month} style={cell}>
                  {r.compliance_pct == null ? "–" : `${r.compliance_pct} %`}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <div style={{ fontSize: 11, color: "#6B7280", marginTop: 8 }}>
        Antal personer per dag, summerat per månad. Bara anonyma siffror: inga personnummer sparas
        efter att detaljloggen raderats. "–" = ingen kamera var igång.
      </div>
    </div>
  );
}
