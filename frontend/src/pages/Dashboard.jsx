// src/pages/DashboardPage.jsx

// ------------------------------------------------------------
// DASHBOARD PAGE
// Displays aggregated incident statistics and charts.
// Fetches real data from backend incidents endpoint.
// ------------------------------------------------------------

import React, { useState, useEffect } from "react";
import { S } from "../components/Styles";
import { BarChart } from "../components/BarChart";
import { LineChart } from "../components/LineChart";
import { DonutChart } from "../components/DonutChart";
import { getIncidentStats } from "../../api/stats";
import { listCameras } from "../../api/cameras";
import { TrendPanel } from "../components/TrendPanel";

export function DashboardPage() {
  // ------------------------------------------------------------
  // STATE
  // ------------------------------------------------------------
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [cameras, setCameras] = useState([]);
  const [cameraId, setCameraId] = useState("");   // "" = all cameras

  useEffect(() => {
    listCameras(localStorage.getItem("token"))
      .then((d) => setCameras(d.cameras))
      .catch(() => {});
  }, []);

  // ------------------------------------------------------------
  // FETCH REAL DATA FROM BACKEND
  // ------------------------------------------------------------
  useEffect(() => {
    const token = localStorage.getItem("token");
    getIncidentStats(token, cameraId)
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [cameraId]);

  // ------------------------------------------------------------
  // DATE FORMATTER FOR CHART LABELS
  // ------------------------------------------------------------
  const formatDate = (dateStr) => {
    if (!dateStr) return "-";
    const d = new Date(dateStr);
    return `${d.getDate()} ${d.toLocaleString("sv-SE", { month: "short" })}`;
  };

  // ------------------------------------------------------------
  // LOADING / ERROR STATES
  // ------------------------------------------------------------
  if (loading) {
    return (
      <div
        style={{ ...S.page, paddingTop: 20, color: "#6B7280", fontSize: 13 }}
      >
        Laddar statistik...
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div
        style={{ ...S.page, paddingTop: 20, color: "#EF4444", fontSize: 13 }}
      >
        Kunde inte ladda statistik: {error}
      </div>
    );
  }

  // ------------------------------------------------------------
  // DATA EXTRACTION FROM BACKEND RESPONSE
  // ------------------------------------------------------------
  const days = stats.days || [];
  const summary = stats.summary || {};
  const weekNumber = stats.week_number;

  const today = days[days.length - 1] || {};
  const yesterday = days[days.length - 2] || {};

  const alertsToday = today.total_incidents || 0;
  const alertsYesterday = yesterday.total_incidents || 0;
  const alertsDiff = alertsToday - alertsYesterday;

  // PPE compliance = share of analysed pictures where everyone wore
  // their PPE (backend safety_pct). null = no camera ran that day.
  const ppeToday = today.safety_pct ?? null;
  const ppeYesterday = yesterday.safety_pct ?? null;
  const ppeDiff =
    ppeToday != null && ppeYesterday != null
      ? Math.round((ppeToday - ppeYesterday) * 10) / 10
      : null;

  const avg7 = summary.avg_per_day || 0;

  // ------------------------------------------------------------
  // CHART DATA
  // ------------------------------------------------------------
  const chartData = days.map((d) => ({
    ...d,
    shortLabel: d.date,
    ppe_compliance: d.safety_pct != null ? d.safety_pct / 100 : null,
  }));

  // ------------------------------------------------------------
  // DONUT CHART DATA — 3 rows, Safety removed
  // ------------------------------------------------------------
  const totalPpe = days.reduce((s, d) => s + d.ppe_violations, 0);
  const totalDangers = days.reduce((s, d) => s + d.dangers, 0);
  const totalCriticals = days.reduce((s, d) => s + d.criticals, 0);
  const grandTotal = summary.total || 1;

  const typeBreakdown = [
    {
      label: "Skyddsutrustning saknas",
      value: Math.round((totalPpe / grandTotal) * 100),
      color: "#FACC15",
    },
    {
      label: "Fara",
      value: Math.round((totalDangers / grandTotal) * 100),
      color: "#F97316",
    },
    {
      label: "Kritisk",
      value: Math.round((totalCriticals / grandTotal) * 100),
      color: "#EF4444",
    },
  ];

  // ------------------------------------------------------------
  // LAYOUT CONSTANTS — 4 rows aligned with summary panel 5 rows
  // Summary has 5 rows, donut/legend has 4 rows
  // Total height must match: 5 * ROW_H + 4 * SUMMARY_GAP
  // ------------------------------------------------------------
  const ROW_H = 46;
  const SUMMARY_GAP = 14;
  const LIST_MT = 6;
  const SUMMARY_ROWS = 5;
  const TOTAL_H = SUMMARY_ROWS * ROW_H + (SUMMARY_ROWS - 1) * SUMMARY_GAP;
  const ROW_PAD_H = 16;

  // ------------------------------------------------------------
  // KPI CARD COMPONENT
  // ------------------------------------------------------------
  const KpiCard = ({ icon, value, diff, label, color }) => (
    <div
      style={{
        ...S.kpiCard(color),
        padding: "20px 22px",
        display: "flex",
        flexDirection: "column",
        gap: 6,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 4,
        }}
      >
        <div
          style={{
            ...S.kpiValue,
            color,
            fontSize: 26,
            fontWeight: 600,
            lineHeight: "1",
          }}
        >
          {value}
        </div>
        <span
          className="material-icons-round"
          style={{ fontSize: 30, color, marginTop: 2 }}
        >
          {icon}
        </span>
      </div>
      <div
        style={{
          ...S.kpiLabel,
          marginBottom: 2,
          fontSize: 12,
          color: "#94A3B8",
          letterSpacing: 0.3,
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontSize: 12,
          marginTop: 2,
          color: diff == null ? "#6B7280" : diff >= 0 ? "#22C55E" : "#EF4444",
        }}
      >
        {diff == null ? "ingen jämförelse" : `${diff >= 0 ? `+${diff}` : diff} från igår`}
      </div>
    </div>
  );

  // ------------------------------------------------------------
  // PAGE RENDER
  // ------------------------------------------------------------
  return (
    <div style={{ ...S.page, paddingTop: 20 }}>
      {/* PAGE HEADER WITH WEEK NUMBER */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 28,
        }}
      >
        <div
          style={{
            fontSize: 11,
            letterSpacing: 3,
            textTransform: "uppercase",
            color: "#94A3B8",
          }}
        >
          Analys & statistik
          {cameras.length > 1 && (
            <select
              value={cameraId}
              onChange={(e) => setCameraId(e.target.value)}
              style={{ ...S.input, marginLeft: 16, padding: "4px 8px", fontSize: 11, width: "auto" }}
            >
              <option value="">Alla kameror</option>
              {cameras.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          )}
        </div>
        <div
          style={{
            fontSize: 11,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: "#4B5563",
            fontFamily: "'Roboto Mono', monospace",
          }}
        >
          Vecka {weekNumber}
        </div>
      </div>

      {/* KPI ROW */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 28,
          marginBottom: 36,
        }}
      >
        <KpiCard
          icon="warning"
          value={alertsToday}
          diff={alertsDiff}
          label="Händelser i dag"
          color="#EF4444"
        />
        <KpiCard
          icon="check_circle"
          value={ppeToday != null ? `${ppeToday}%` : "–"}
          diff={ppeDiff}
          label="Följde reglerna i dag"
          color="#22C55E"
        />
        <KpiCard
          icon="shield"
          value={totalCriticals}
          diff={0}
          label="Kritiska denna vecka"
          color="#FACC15"
        />
        <KpiCard
          icon="calendar_today"
          value={avg7}
          diff={0}
          label="Snitt per dag (7 dagar)"
          color="#3B82F6"
        />
      </div>

      {/* MAIN CHARTS */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 28,
          marginBottom: 36,
        }}
      >
        <div style={{ ...S.panel, padding: 22, minHeight: 340 }}>
          <div style={{ ...S.panelTitle, marginBottom: 16 }}>
            Händelser per dag (senaste 7 dagarna)
          </div>
          <BarChart
            data={chartData}
            valueKey="total_incidents"
            valueLabel="Händelser"
            labelKey="shortLabel"
            color="#EF4444"
            height={240}
          />
        </div>
        <div style={{ ...S.panel, padding: 22, minHeight: 340 }}>
          <div style={{ ...S.panelTitle, marginBottom: 16 }}>
            Följde reglerna per dag (%)
          </div>
          <LineChart
            data={chartData}
            valueKey="ppe_compliance"
            valueLabel="Följde reglerna"
            labelKey="shortLabel"
            color="#22C55E"
            height={240}
            valueFormatter={(v) => `${(v * 100).toFixed(1)}%`}
          />
        </div>
      </div>

      {/* LONG-TERM TREND (months) */}
      <TrendPanel cameraId={cameraId} />

      {/* BOTTOM ROW */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28 }}>
        {/* DONUT PANEL */}
        <div style={{ ...S.panel, padding: 22, minHeight: 340 }}>
          <div style={{ ...S.panelTitle, marginBottom: 16 }}>
            Fördelning per typ
          </div>

          <div
            style={{ display: "flex", gap: SUMMARY_GAP, marginTop: LIST_MT }}
          >
            {/* DONUT BOX */}
            <div
              style={{
                flex: "0 0 calc(50% - 7px)",
                height: TOTAL_H,
                background: "#0B1120",
                borderRadius: 8,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                padding: ROW_PAD_H,
              }}
            >
              <DonutChart
                segments={
                  typeBreakdown.filter((s) => s.value > 0).length > 0
                    ? typeBreakdown.filter((s) => s.value > 0)
                    : [{ label: "Ingen data", value: 100, color: "#1F2937" }]
                }
                size={TOTAL_H - ROW_PAD_H * 2}
              />
            </div>

            {/* LEGEND ROWS — 3 rows (removed Safety), total height = TOTAL_H */}
            <div
              style={{
                flex: "0 0 calc(50% - 7px)",
                height: TOTAL_H,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              {typeBreakdown.map((seg) => (
                <div
                  key={seg.label}
                  style={{
                    height: ROW_H,
                    background: "#0B1120",
                    borderRadius: 8,
                    padding: `0 ${ROW_PAD_H}px`,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    flexShrink: 0,
                  }}
                >
                  <div
                    style={{ display: "flex", alignItems: "center", gap: 8 }}
                  >
                    <div
                      style={{
                        width: 8,
                        height: 8,
                        borderRadius: 999,
                        background: seg.color,
                        flexShrink: 0,
                      }}
                    />
                    <span style={{ fontSize: 12, color: "#94A3B8" }}>
                      {seg.label}
                    </span>
                  </div>
                  <span
                    style={{
                      fontSize: 18,
                      fontWeight: 600,
                      color: seg.color,
                      fontFamily: "'Roboto Mono', monospace",
                    }}
                  >
                    {seg.value}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* SUMMARY PANEL */}
        <div style={{ ...S.panel, padding: 22, minHeight: 340 }}>
          <div style={{ ...S.panelTitle, marginBottom: 20 }}>
            Sammanfattning — vecka {weekNumber}
          </div>

          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: SUMMARY_GAP,
              marginTop: LIST_MT,
            }}
          >
            {[
              {
                label: "Händelser totalt",
                value: summary.total || 0,
                color: "#EF4444",
              },
              { label: "Saknad skyddsutrustning", value: totalPpe, color: "#FACC15" },
              {
                label: "Kritiska händelser",
                value: totalCriticals,
                color: "#EF4444",
              },
              {
                label: "Sämsta dag",
                value: formatDate(summary.worst_day),
                color: "#F97316",
              },
              {
                label: "Bästa dag",
                value: formatDate(summary.best_day),
                color: "#22C55E",
              },
            ].map(({ label, value, color }) => (
              <div
                key={label}
                style={{
                  height: ROW_H,
                  background: "#0B1120",
                  padding: `0 ${ROW_PAD_H}px`,
                  borderRadius: 8,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <div style={{ color: "#94A3B8", fontSize: 12 }}>{label}</div>
                <div style={{ color, fontSize: 18, fontWeight: 600 }}>
                  {value}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
