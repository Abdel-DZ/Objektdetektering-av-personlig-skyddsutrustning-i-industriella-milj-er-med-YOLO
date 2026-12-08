// src/components/PersonLog.jsx

// ------------------------------------------------------------
// PER-PERSON LOG
// One row per period a person was without required PPE on a day:
//   Person 7 | helmet | 07:42 → 09:15 | 1 h 33 min | Åtgärdad
// Person numbers are anonymous and restart every day.
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { itemSv, itemTitle } from "../utils/sv";
import { S } from "./Styles";
import { getPersonLog } from "../../api/incidents";
import { AI_BADGE, NOTIFY_BADGE } from "./liveview/AlertList";

const aiLabel = (v) => (v ? AI_BADGE[v]?.label || v : "");
const notifyLabel = (v) => (v ? (NOTIFY_BADGE[v]?.label || v).replace("✉ ", "") : "");

const today = () => new Date().toLocaleDateString("sv-SE"); // YYYY-MM-DD

function hhmm(iso) {
  return iso ? new Date(iso).toLocaleTimeString("sv-SE", { hour: "2-digit", minute: "2-digit" }) : "";
}

function duration(seconds) {
  if (seconds == null) return "—";
  const m = Math.round(seconds / 60);
  if (m < 1) return "< 1 min";
  return m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`;
}

const STATUS = {
  null: { label: "Pågår", color: "#EF4444" },
  compliant: { label: "Åtgärdad", color: "#22C55E" },
  day_end: { label: "Dagens slut", color: "#9CA3AF" },
  restart: { label: "Avbruten (omstart)", color: "#9CA3AF" },
};

export function PersonLog() {
  const [day, setDay] = useState(today());
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    const load = () =>
      getPersonLog(localStorage.getItem("token"), day)
        .then((d) => alive && (setData(d), setError(null)))
        .catch((e) => alive && setError(e.message));
    load();
    // Today's log keeps changing: refresh every 10 s
    const timer = day === today() ? setInterval(load, 10000) : null;
    return () => {
      alive = false;
      if (timer) clearInterval(timer);
    };
  }, [day]);

  const rows = (data?.persons || []).flatMap((p) =>
    p.periods.map((period, i) => ({
      person: p.person_id,
      camera: p.camera_name || "",
      ...period,
      key: `${p.camera_id}_${p.person_id}_${i}`,
    })),
  );
  const openNow = rows.filter((r) => r.ended_by == null).length;

  function exportCSV() {
    const header = "Dag,Kamera,Person,Saknas,Från,Till,Varaktighet (min),Status,AI-kontroll,AI-motivering,Avisering\n";
    const body = rows
      .map((r) =>
        [
          day,
          `"${r.camera}"`,
          r.person,
          `"${r.missing.map(itemSv).join(", ")}"`,
          hhmm(r.started_at),
          hhmm(r.ended_at),
          r.duration_seconds != null ? Math.round(r.duration_seconds / 60) : "",
          (STATUS[r.ended_by] || STATUS.null).label,
          aiLabel(r.ai_verdict),
          `"${(r.ai_reason || "").replace(/"/g, "'")}"`,
          `"${[notifyLabel(r.notify_status), r.notify_detail].filter(Boolean).join(" ")}"`,
        ].join(","),
      )
      .join("\n");
    const url = URL.createObjectURL(new Blob([header + body], { type: "text/csv" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `personlogg_${day}.csv`;
    link.click();
  }

  return (
    <>
      <div
        style={{
          ...S.panel,
          marginBottom: 16,
          display: "flex",
          gap: 12,
          flexWrap: "wrap",
          alignItems: "center",
          padding: "14px 16px",
        }}
      >
        <span style={{ fontSize: 10, letterSpacing: 2, textTransform: "uppercase", color: "#4B5563" }}>
          Dag:
        </span>
        <input
          style={{ ...S.input, width: 150, padding: "8px 12px" }}
          type="date"
          value={day}
          max={today()}
          onChange={(e) => setDay(e.target.value || today())}
        />
        <span style={{ fontSize: 12, color: "#6B7280" }}>
          {data?.persons?.length || 0} personer utan skyddsutrustning ·{" "}
          <span style={{ color: openNow ? "#EF4444" : "#6B7280" }}>{openNow} pågår</span>
        </span>
        <div style={{ flex: 1 }} />
        <button style={S.btn("secondary")} onClick={exportCSV} disabled={!rows.length}>
          ⬇ Exportera CSV
        </button>
      </div>

      {error && (
        <div style={{ color: "#EF4444", fontSize: 13, marginBottom: 12 }}>
          Kunde inte ladda personloggen: {error}
        </div>
      )}

      <div style={{ ...S.panel, padding: 0, overflow: "hidden" }}>
        <div style={{ overflowX: "auto" }}>
          <table style={S.table}>
            <thead>
              <tr>
                {["Kamera", "Person", "Saknas", "Från", "Till", "Varaktighet", "Status", "AI-kontroll", "Avisering"].map((h) => (
                  <th key={h} style={S.th}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const status = STATUS[r.ended_by] || STATUS.null;
                return (
                  <tr key={r.key}>
                    <td style={{ ...S.td, color: "#94A3B8" }}>{r.camera || "—"}</td>
                    <td style={{ ...S.td, color: "#D1D5DB", fontWeight: 600 }}>Person {r.person}</td>
                    <td style={S.td}>
                      {r.missing.map((m) => (
                        <span key={m} style={{ ...S.tag("warning"), marginRight: 6 }}>
                          {itemTitle(m)}
                        </span>
                      ))}
                    </td>
                    <td style={{ ...S.td, color: "#9CA3AF" }}>{hhmm(r.started_at)}</td>
                    <td style={{ ...S.td, color: "#9CA3AF" }}>
                      {r.ended_at ? hhmm(r.ended_at) : r.ended_by ? "okänt" : "nu"}
                    </td>
                    <td style={{ ...S.td, color: "#9CA3AF" }}>
                      {r.ended_by == null
                        ? duration((Date.now() - new Date(r.started_at)) / 1000)
                        : duration(r.duration_seconds)}
                    </td>
                    <td style={{ ...S.td, color: status.color }}>{status.label}</td>
                    <td style={{ ...S.td, fontSize: 12, color: AI_BADGE[r.ai_verdict]?.color || "#4B5563" }}>
                      {aiLabel(r.ai_verdict) || "—"}
                      {r.ai_reason && (
                        <div style={{ color: "#6B7280", fontSize: 11, marginTop: 2 }}>{r.ai_reason}</div>
                      )}
                    </td>
                    <td style={{ ...S.td, fontSize: 12, color: NOTIFY_BADGE[r.notify_status]?.color || "#4B5563" }}>
                      {notifyLabel(r.notify_status) || "—"}
                      {r.notify_detail && (
                        <div style={{ color: "#6B7280", fontSize: 11, marginTop: 2 }}>{r.notify_detail}</div>
                      )}
                    </td>
                  </tr>
                );
              })}
              {!rows.length && (
                <tr>
                  <td colSpan={8} style={{ ...S.td, textAlign: "center", color: "#374151", padding: 32 }}>
                    {data ? "Ingen saknade skyddsutrustning denna dag" : "Laddar..."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
