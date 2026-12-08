// src/components/LineChart.jsx

// ------------------------------------------------------------
// LINE CHART COMPONENT
// Renders a smooth SVG line chart with hover tooltip.
// Accepts optional valueFormatter for custom value display.
// ------------------------------------------------------------

import React, { useState } from "react";

const W = 640; // Total chart width
const H = 260; // Total chart height

// Padding around the chart area
const PAD = { l: 60, r: 10, t: 20, b: 40 };

export function LineChart({
  data,
  valueKey,
  labelKey,
  color = "#22c55e",
  valueFormatter,
  valueLabel,
}) {
  // ------------------------------------------------------------
  // TOOLTIP STATE
  // ------------------------------------------------------------
  const [hover, setHover] = useState(null);

  // ------------------------------------------------------------
  // SAFETY CHECKS
  // ------------------------------------------------------------
  if (!data || data.length < 2) {
    console.warn("LineChart: data must contain at least 2 points");
    return <svg width={W} height={H}></svg>;
  }

  const missing = data.find((d) => d[valueKey] === undefined);
  if (missing) {
    console.warn(
      "LineChart: valueKey missing in at least one data entry",
      missing,
    );
    return <svg width={W} height={H}></svg>;
  }

  // ------------------------------------------------------------
  // EXTRACT VALUES AND LABELS
  // ------------------------------------------------------------
  // null = no data that day: no point is drawn and the line breaks there
  const vals = data.map((d) => (d[valueKey] == null ? null : Number(d[valueKey])));
  const labels = data.map((d) => d[labelKey] ?? "(no label)");

  const innerW = W - PAD.l - PAD.r;
  const innerH = H - PAD.t - PAD.b;

  // ------------------------------------------------------------
  // MAP DATA POINTS TO SVG COORDINATES
  // Fixed scale 0..1 so the points match the 0-100 % axis labels
  // ------------------------------------------------------------
  const pts = vals.map((v, i) => ({
    x: PAD.l + (i / (vals.length - 1)) * innerW,
    y: v == null ? null : PAD.t + innerH - Math.min(1, Math.max(0, v)) * innerH,
    label: labels[i],
    value: v,
  }));
  const drawn = pts.filter((p) => p.value != null);

  // ------------------------------------------------------------
  // SMOOTH CURVE GENERATION
  // ------------------------------------------------------------
  const curve = (pts) => {
    if (pts.length < 2) return "";
    let d = `M ${pts[0].x} ${pts[0].y}`;

    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i === 0 ? i : i - 1];
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p3 = pts[i + 2] || p2;

      const cp1x = p1.x + (p2.x - p0.x) / 6;
      const cp1y = p1.y + (p2.y - p0.y) / 6;

      const cp2x = p2.x - (p3.x - p1.x) / 6;
      const cp2y = p2.y - (p3.y - p1.y) / 6;

      d += ` C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${p2.x} ${p2.y}`;
    }

    return d;
  };

  // One curve per run of days that have data
  const runs = [];
  let run = [];
  for (const p of pts) {
    if (p.value == null) {
      if (run.length) runs.push(run);
      run = [];
    } else run.push(p);
  }
  if (run.length) runs.push(run);
  const path = runs.map((r) => curve(r)).join(" ");

  // ------------------------------------------------------------
  // FORMAT VALUE FOR DISPLAY — use valueFormatter if provided
  // ------------------------------------------------------------
  const formatValue = (v) =>
    v == null
      ? "ingen data"
      : valueFormatter
        ? valueFormatter(v)
        : `${(v * 100).toFixed(2)}%`;

  // ------------------------------------------------------------
  // RENDER SVG
  // ------------------------------------------------------------
  return (
    <div style={{ position: "relative", width: "100%", height: H }}>
      <svg
        width="100%"
        height={H}
        viewBox={`0 0 ${W} ${H}`}
        style={{ overflow: "visible" }}
        onMouseLeave={() => setHover(null)} // tooltip disappears ONLY when leaving chart
      >
        {/* Gradient for the line fill (optional aesthetic) */}
        <defs>
          <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.6" />
            <stop offset="100%" stopColor={color} stopOpacity="0.1" />
          </linearGradient>
        </defs>

        {/* -------------------------------------------------------- */}
        {/* GRID + Y-AXIS LABELS */}
        {/* -------------------------------------------------------- */}
        {[1, 0.75, 0.5, 0.25, 0].map((v) => {
          const y = PAD.t + innerH - v * innerH;
          return (
            <g key={v}>
              <line
                x1={PAD.l}
                x2={W - PAD.r}
                y1={y}
                y2={y}
                stroke="#1f2937"
                strokeDasharray="4 4"
              />
              <text
                x={PAD.l - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#cbd5e1"
              >
                {(v * 100).toFixed(0)}%
              </text>
            </g>
          );
        })}

        {/* -------------------------------------------------------- */}
        {/* VERTICAL GRID LINES (NEW – Figma-style) */}
        {/* -------------------------------------------------------- */}
        {pts.map((p, i) => (
          <line
            key={"v" + i}
            x1={p.x}
            x2={p.x}
            y1={PAD.t}
            y2={H - PAD.b}
            stroke="#1f2937"
            strokeDasharray="4 4"
          />
        ))}

        {/* -------------------------------------------------------- */}
        {/* AXES */}
        {/* -------------------------------------------------------- */}
        <line
          x1={PAD.l}
          y1={PAD.t}
          x2={PAD.l}
          y2={H - PAD.b}
          stroke="#cbd5e1"
        />
        <line
          x1={PAD.l}
          y1={H - PAD.b}
          x2={W - PAD.r}
          y2={H - PAD.b}
          stroke="#cbd5e1"
        />

        {/* -------------------------------------------------------- */}
        {/* HOVER HIGHLIGHT (VERTICAL LINE FULL HEIGHT) */}
        {/* -------------------------------------------------------- */}
        {hover && (
          <line
            x1={hover.x}
            x2={hover.x}
            y1={PAD.t}
            y2={H - PAD.b}
            stroke="rgba(255,255,255,0.8)"
            strokeWidth={2}
          />
        )}

        {/* -------------------------------------------------------- */}
        {/* SMOOTH LINE PATH */}
        {/* -------------------------------------------------------- */}
        <path d={path} fill="none" stroke={color} strokeWidth={2.5} />

        {/* -------------------------------------------------------- */}
        {/* INVISIBLE HOVER ZONES (unchanged) */}
        {/* -------------------------------------------------------- */}
        {pts.map((p, i) => (
          <rect
            key={"hz" + i}
            x={p.x - innerW / (pts.length - 1) / 2}
            y={PAD.t}
            width={innerW / (pts.length - 1)}
            height={innerH}
            fill="transparent"
            onMouseMove={() => {
              // AUTO-SHIFT TOOLTIP
              const tooltipWidth = 180;
              let left = p.x - tooltipWidth / 2;

              if (left + tooltipWidth > W) left = W - tooltipWidth - 10;
              if (left < 0) left = 10;
              const y = p.y ?? PAD.t + innerH;

              setHover({
                left,
                top: y - 70,
                x: p.x,
                y,
                label: p.label,
                value: p.value,
              });
            }}
          />
        ))}

        {/* -------------------------------------------------------- */}
        {/* DATA POINTS (unchanged) */}
        {/* -------------------------------------------------------- */}
        {drawn.map((p, i) => (
          <circle key={i} cx={p.x} cy={p.y} r={4} fill={color} />
        ))}

        {/* -------------------------------------------------------- */}
        {/* X-AXIS LABELS + TICKS */}
        {/* -------------------------------------------------------- */}
        {pts.map((p, i) => (
          <g key={i}>
            <line
              x1={p.x}
              x2={p.x}
              y1={H - PAD.b}
              y2={H - PAD.b + 6}
              stroke="#cbd5e1"
            />
            <text
              x={p.x}
              y={H - 10}
              textAnchor="middle"
              fontSize="11"
              fill="#cbd5e1"
            >
              {p.label}
            </text>
          </g>
        ))}
      </svg>

      {/* -------------------------------------------------------- */}
      {/* TOOLTIP (unchanged) */}
      {/* -------------------------------------------------------- */}
      {hover && (
        <div
          style={{
            position: "absolute",
            left: hover.left,
            top: hover.top,
            background: "#111827",
            border: "1px solid #374151",
            borderRadius: 6,
            padding: "8px 12px",
            fontSize: 12,
            color: "#e5e7eb",
            fontFamily: "'Roboto Mono', monospace",
            transition: "left 120ms ease-out, top 120ms ease-out",
            pointerEvents: "none",
          }}
        >
          <div>{hover.label}</div>
          <div style={{ color: color }}>
            {valueLabel || valueKey} : {formatValue(hover.value)}
          </div>
        </div>
      )}
    </div>
  );
}
