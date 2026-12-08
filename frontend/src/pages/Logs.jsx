// src/pages/LogsPage.jsx
import { describeSv, severitySv, typeSv } from "../utils/sv";
import React, { useState, useEffect } from "react";
import { S } from "../components/Styles";
import { fmt } from "../utils/fmt";
import { getIncidents } from "../../api/incidents";
import { listCameras } from "../../api/cameras";
import { PersonLog } from "../components/PersonLog";

// ------------------------------------------------------------
// LOGS PAGE — two views: all events, or one row per person/period
// ------------------------------------------------------------
export function LogsPage() {
  const [view, setView] = useState("events");
  return (
    <div style={S.page}>
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        {[
          ["events", "Händelser"],
          ["persons", "Per person"],
        ].map(([key, label]) => (
          <button
            key={key}
            style={{ ...S.btn(view === key ? "primary" : "secondary"), padding: "8px 16px", fontSize: 11 }}
            onClick={() => setView(key)}
          >
            {label}
          </button>
        ))}
      </div>
      {view === "events" ? <EventLog /> : <PersonLog />}
    </div>
  );
}

function EventLog() {
  // ------------------------------------------------------------
  // STATE
  // ------------------------------------------------------------
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filterSev, setFilterSev] = useState("all");
  const [filterType, setFilterType] = useState("all");
  const [filterFrom, setFilterFrom] = useState("");
  const [filterTo, setFilterTo] = useState("");
  const [page, setPage] = useState(0);
  const [cameraNames, setCameraNames] = useState({});
  const PER_PAGE = 20;

  useEffect(() => {
    listCameras(localStorage.getItem("token"))
      .then((d) => setCameraNames(Object.fromEntries(d.cameras.map((c) => [c.id, c.name]))))
      .catch(() => {});
  }, []);

  // ------------------------------------------------------------
  // FETCH INCIDENTS FROM BACKEND
  // ------------------------------------------------------------
  useEffect(() => {
    const token = localStorage.getItem("token");
    getIncidents(token)
      .then((data) => {
        setIncidents(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  // ------------------------------------------------------------
  // FILTER + SORT
  // ------------------------------------------------------------
  const filtered = incidents
    .filter((a) => {
      if (filterSev !== "all" && a.severity !== filterSev) return false;
      if (filterType !== "all" && !a.type.includes(filterType)) return false;
      if (filterFrom && a.started_at < filterFrom) return false;
      if (filterTo && a.started_at > filterTo + "T23:59:59") return false;
      return true;
    })
    .sort((a, b) => b.started_at.localeCompare(a.started_at));

  const total = filtered.length;
  const paged = filtered.slice(page * PER_PAGE, (page + 1) * PER_PAGE);
  const pages = Math.ceil(total / PER_PAGE);

  // ------------------------------------------------------------
  // EXPORT CSV — removed Resolved column
  // ------------------------------------------------------------
  function exportCSV() {
    const header =
      "ID,Tid,Typ,Nivå,Beskrivning,Person,Bildruta,Varaktighet (s)\n";
    const rows = filtered
      .map(
        (a) =>
          `${a.id},${a.started_at},${typeSv(a.type)},${severitySv(a.severity)},"${describeSv(a.description)}",${a.person_id},${a.frame_id},${a.duration_seconds ?? ""}`,
      )
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "sakerhetsloggar.csv";
    link.click();
  }

  // ------------------------------------------------------------
  // LOADING / ERROR STATES
  // ------------------------------------------------------------
  if (loading) {
    return (
      <div
        style={{ paddingTop: 20, color: "#6B7280", fontSize: 13 }}
      >
        Laddar loggar...
      </div>
    );
  }

  if (error) {
    return (
      <div
        style={{ paddingTop: 20, color: "#EF4444", fontSize: 13 }}
      >
        Kunde inte ladda loggar: {error}
      </div>
    );
  }

  const selectStyle = {
    ...S.input,
    width: "auto",
    padding: "8px 12px",
    appearance: "none",
    WebkitAppearance: "none",
    cursor: "pointer",
  };

  // ------------------------------------------------------------
  // PAGE RENDER
  // ------------------------------------------------------------
  return (
    <div>
      {/* PAGE HEADER */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 16,
          flexWrap: "wrap",
          gap: 12,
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
          Loggar / historik —{" "}
          <span style={{ color: "#6B7280" }}>{total} händelser</span>
        </div>
        <button style={S.btn("secondary")} onClick={exportCSV}>
          ⬇ Exportera CSV
        </button>
      </div>

      {/* FILTER BAR */}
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
        <span
          style={{
            fontSize: 10,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: "#4B5563",
          }}
        >
          Filter:
        </span>
        <select
          style={selectStyle}
          value={filterSev}
          onChange={(e) => {
            setFilterSev(e.target.value);
            setPage(0);
          }}
        >
          <option value="all">Alla nivåer</option>
          <option value="critical">Kritisk</option>
          <option value="danger">Fara</option>
          <option value="warning">Varning</option>
          <option value="info">Info</option>
        </select>
        <select
          style={selectStyle}
          value={filterType}
          onChange={(e) => {
            setFilterType(e.target.value);
            setPage(0);
          }}
        >
          <option value="all">Alla typer</option>
          <option value="ppe">Skyddsutrustning</option>
          <option value="zone">Riskzon</option>
          <option value="machine">Maskin</option>
        </select>
        <input
          style={{ ...S.input, width: 150, padding: "8px 12px" }}
          type="date"
          value={filterFrom}
          onChange={(e) => {
            setFilterFrom(e.target.value);
            setPage(0);
          }}
        />
        <span style={{ color: "#4B5563", fontSize: 12 }}>→</span>
        <input
          style={{ ...S.input, width: 150, padding: "8px 12px" }}
          type="date"
          value={filterTo}
          onChange={(e) => {
            setFilterTo(e.target.value);
            setPage(0);
          }}
        />
        <button
          style={{ ...S.btn("secondary"), padding: "8px 14px", fontSize: 10 }}
          onClick={() => {
            setFilterSev("all");
            setFilterType("all");
            setFilterFrom("");
            setFilterTo("");
            setPage(0);
          }}
        >
          Rensa
        </button>
      </div>

      {/* INCIDENTS TABLE */}
      <div style={{ ...S.panel, padding: 0, overflow: "hidden" }}>
        <div style={{ overflowX: "auto" }}>
          <table style={S.table}>
            <thead>
              <tr>
                {[
                  "Tid",
                  "Slag",
                  "Nivå",
                  "Typ",
                  "Beskrivning",
                  "Kamera",
                  "Person",
                  "Bildruta",
                  "Varaktighet",
                ].map((h) => (
                  <th key={h} style={S.th}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {paged.map((a) => (
                <tr key={a.id} style={{ transition: "background 0.1s" }}>
                  {/* Timestamp */}
                  <td
                    style={{ ...S.td, color: "#6B7280", whiteSpace: "nowrap" }}
                  >
                    {fmt(a.started_at)}
                  </td>

                  {/* Type (ALERT/EVENT badge) */}
                  <td style={S.td}>
                    <span
                      style={{
                        display: "inline-block",
                        padding: "2px 8px",
                        fontSize: 10,
                        letterSpacing: 1,
                        fontWeight: 600,
                        textTransform: "uppercase",
                        borderRadius: 3,
                        background:
                          a.severity === "info" ? "#22C55E22" : "#EF444422",
                        color: a.severity === "info" ? "#22C55E" : "#EF4444",
                        border: `1px solid ${a.severity === "info" ? "#22C55E44" : "#EF444444"}`,
                      }}
                    >
                      {a.severity === "info" ? "HÄNDELSE" : "LARM"}
                    </span>
                  </td>

                  {/* Severity */}
                  <td style={S.td}>
                    <span style={S.tag(a.severity)}>{severitySv(a.severity)}</span>
                  </td>

                  {/* Typ (a.type) */}
                  <td style={{ ...S.td, color: "#9CA3AF" }}>{typeSv(a.type)}</td>

                  {/* Beskrivning */}
                  <td style={{ ...S.td, color: "#D1D5DB", maxWidth: 260 }}>
                    {describeSv(a.description)}
                  </td>

                  {/* Kamera */}
                  <td style={{ ...S.td, color: "#94A3B8" }}>
                    {a.camera_id ? cameraNames[a.camera_id] || "Borttagen kamera" : "—"}
                  </td>

                  {/* Person */}
                  <td style={{ ...S.td, color: "#6B7280" }}>#{a.person_id}</td>

                  {/* Frame */}
                  <td style={{ ...S.td, color: "#6B7280" }}>{a.frame_id}</td>

                  {/* Duration */}
                  <td style={{ ...S.td, color: "#6B7280" }}>
                    {a.duration_seconds != null
                      ? `${a.duration_seconds.toFixed(1)}s`
                      : "—"}
                  </td>
                </tr>
              ))}
              {paged.length === 0 && (
                <tr>
                  <td
                    colSpan={9}
                    style={{
                      ...S.td,
                      textAlign: "center",
                      color: "#374151",
                      padding: "32px",
                    }}
                  >
                    Inga loggar matchar filtren
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* PAGINATION */}
        {pages > 1 && (
          <div
            style={{
              padding: "12px 16px",
              borderTop: "1px solid #2A2E36",
              display: "flex",
              gap: 8,
              alignItems: "center",
            }}
          >
            <span style={{ fontSize: 11, color: "#4B5563", flex: 1 }}>
              Visar {page * PER_PAGE + 1}–
              {Math.min((page + 1) * PER_PAGE, total)} av {total}
            </span>
            <button
              style={{
                ...S.btn("secondary"),
                padding: "6px 14px",
                fontSize: 11,
                opacity: page === 0 ? 0.3 : 1,
              }}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
            >
              ← Föregående
            </button>
            {Array.from({ length: Math.min(pages, 7) }, (_, i) => (
              <button
                key={i}
                style={{
                  ...S.btn(page === i ? "primary" : "secondary"),
                  padding: "6px 12px",
                  fontSize: 11,
                }}
                onClick={() => setPage(i)}
              >
                {i + 1}
              </button>
            ))}
            <button
              style={{
                ...S.btn("secondary"),
                padding: "6px 14px",
                fontSize: 11,
                opacity: page >= pages - 1 ? 0.3 : 1,
              }}
              onClick={() => setPage((p) => Math.min(pages - 1, p + 1))}
              disabled={page >= pages - 1}
            >
              Nästa →
            </button>
          </div>
        )}
      </div>
    </div>
  );
}