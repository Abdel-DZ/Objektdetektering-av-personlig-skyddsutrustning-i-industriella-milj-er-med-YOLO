// src/components/Styles.jsx

// ------------------------------------------------------------
// Severity color map — used for tags, charts, and alerts
// Order: info → ppe_missing → warning → danger → critical
// ------------------------------------------------------------
const SEV_COLOR = {
  info: "#3B82F6",
  ppe_missing: "#06B6D4",
  warning: "#FACC15",
  danger: "#F97316",
  critical: "#EF4444",
};

const SEV_BG = {
  info: "rgba(34,197,94,0.12)",
  ppe_missing: "rgba(6,182,212,0.12)",
  warning: "rgba(250,204,21,0.12)",
  danger: "rgba(249,115,22,0.12)",
  critical: "rgba(239,68,68,0.12)",
};

export const S = {
  // ------------------------------------------------------------
  // APP BASE
  // ------------------------------------------------------------
  app: {
    minHeight: "100vh",
    background: "#0B1120",
    color: "#E5E7EB",
    fontFamily: "'Inter', 'DM Mono', monospace",
  },

  // ------------------------------------------------------------
  // NAVIGATION BAR
  // ------------------------------------------------------------
  nav: {
    background: "#0B1120",
    borderBottom: "1px solid #1E293B",
    padding: "0 24px",
    display: "flex",
    alignItems: "center",
    height: 52,
    position: "sticky",
    top: 0,
    zIndex: 100,
  },

  logo: {
    fontFamily: "'Space Mono', monospace",
    fontSize: 14,
    fontWeight: 700,
    letterSpacing: 3,
    color: "#F1F5F9",
    textTransform: "uppercase",
    marginRight: 32,
    display: "flex",
    alignItems: "center",
    gap: 8,
  },

  navLink: (active) => ({
    padding: "0 16px",
    height: 52,
    display: "flex",
    alignItems: "center",
    fontSize: 12,
    letterSpacing: 1.5,
    textTransform: "uppercase",
    color: active ? "#F8FAFC" : "#64748B",
    borderBottom: active ? "2px solid #3B82F6" : "2px solid transparent",
    cursor: "pointer",
    userSelect: "none",
    transition: "color 0.15s, border-color 0.15s",
  }),

  // ------------------------------------------------------------
  // PAGE WRAPPER
  // ------------------------------------------------------------
  page: {
    padding: "32px",
    maxWidth: 1500,
    margin: "0 auto",
  },

  // ------------------------------------------------------------
  // PANEL (Figma-style)
  // ------------------------------------------------------------
  panel: {
    background: "#111827",
    border: "1px solid #1F2937",
    padding: "24px 28px",
    borderRadius: 14,
    boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
  },

  panelTitle: {
    fontSize: 11,
    letterSpacing: 2,
    textTransform: "uppercase",
    color: "#94A3B8",
    marginBottom: 20,
  },

  // ------------------------------------------------------------
  // KPI CARD (Figma-style)
  // ------------------------------------------------------------
  kpiCard: (accent) => ({
    background: "#111827",
    border: `1px solid ${accent}33`,
    padding: "20px 22px",
    borderRadius: 14,
    minHeight: 130,
    display: "flex",
    flexDirection: "column",
    justifyContent: "flex-start",
    gap: 6,
    boxShadow: "0 10px 28px rgba(0,0,0,0.25)",
  }),

  kpiValue: {
    fontSize: 34,
    fontWeight: 700,
    fontFamily: "'Space Mono', monospace",
    lineHeight: 1.1,
    color: "#F8FAFC",
  },

  kpiDiff: {
    fontSize: 13,
    marginTop: 2,
  },

  kpiLabel: {
    fontSize: 12,
    letterSpacing: 1.5,
    textTransform: "uppercase",
    color: "#94A3B8",
    marginTop: 6,
  },

  // ------------------------------------------------------------
  // SUMMARY TEXT
  // ------------------------------------------------------------
  summaryLabel: {
    fontSize: 10,
    letterSpacing: 1.5,
    textTransform: "uppercase",
    color: "#94A3B8",
    marginBottom: 2,
  },

  summaryValue: {
    fontSize: 14,
    fontFamily: "'Space Mono', monospace",
    color: "#F8FAFC",
  },

  // ------------------------------------------------------------
  // TABLE
  // ------------------------------------------------------------
  table: {
    width: "100%",
    borderCollapse: "collapse",
    fontSize: 13,
  },

  th: {
    textAlign: "left",
    padding: "10px 12px",
    fontSize: 10,
    letterSpacing: 2,
    textTransform: "uppercase",
    color: "#64748B",
    borderBottom: "1px solid #1E293B",
    fontWeight: 400,
  },

  td: {
    padding: "10px 12px",
    borderBottom: "1px solid #1E293B",
    fontFamily: "'DM Mono', monospace",
    fontSize: 12,
    verticalAlign: "middle",
    color: "#E2E8F0",
  },

  // ------------------------------------------------------------
  // INPUTS
  // ------------------------------------------------------------
  input: {
    background: "#0F172A",
    border: "1px solid #1E293B",
    color: "#E2E8F0",
    padding: "10px 14px",
    fontSize: 13,
    fontFamily: "'DM Mono', monospace",
    outline: "none",
    width: "100%",
    boxSizing: "border-box",
  },

  // ------------------------------------------------------------
  // BUTTONS
  // ------------------------------------------------------------
  btn: (variant = "primary") => ({
    background:
      variant === "primary"
        ? "#3B82F6"
        : variant === "danger"
        ? "#EF4444"
        : "#1E293B",
    color: "#fff",
    border: "none",
    padding: "10px 20px",
    fontSize: 12,
    letterSpacing: 1.5,
    textTransform: "uppercase",
    cursor: "pointer",
    fontFamily: "'DM Mono', monospace",
    transition: "opacity 0.15s",
  }),

  // ------------------------------------------------------------
  // TAGS — severity badge styling
  // ------------------------------------------------------------
  tag: (sev) => ({
    display: "inline-block",
    padding: "2px 8px",
    fontSize: 10,
    letterSpacing: 1.5,
    textTransform: "uppercase",
    color: SEV_COLOR[sev] || "#6B7280",
    background: SEV_BG[sev] || "rgba(107,114,128,0.12)",
    border: `1px solid ${SEV_COLOR[sev] || "#6B7280"}44`,
  }),

  // ------------------------------------------------------------
  // CHART STYLES
  // ------------------------------------------------------------
  chartGrid: {
    stroke: "#1E293B",
    strokeWidth: 1,
    opacity: 0.35,
  },

  axisLabel: {
    fontSize: 10,
    fill: "#94A3B8",
    fontFamily: "'DM Mono', monospace",
  },

  axisLine: {
    stroke: "#334155",
    strokeWidth: 1,
  },

  // ------------------------------------------------------------
  // SCROLL CONTAINER (added for AlertList)
  // ------------------------------------------------------------
  scrollContainer: {
    overflowY: "auto",
    maxHeight: "100%",
  },
};

export { SEV_COLOR, SEV_BG };