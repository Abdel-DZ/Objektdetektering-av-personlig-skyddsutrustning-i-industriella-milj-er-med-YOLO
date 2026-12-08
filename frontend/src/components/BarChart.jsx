// src/components/BarChart.jsx
import React, { useState } from "react";

const W = 640; // Total chart width
const H = 260; // Total chart height

// Padding around the chart drawing area
const PAD = { l: 60, r: 10, t: 20, b: 40 };

export function BarChart({ data, valueKey, labelKey, color = "#ef4444", valueLabel }) {
  // ------------------------------------------------------------
  // TOOLTIP STATE
  // ------------------------------------------------------------
  const [hover, setHover] = useState(null);

  // ------------------------------------------------------------
  // DYNAMIC Y-AXIS CALCULATION
  // Computes clean round step size based on max value in data
  // ------------------------------------------------------------
  const maxVal = Math.max(...data.map((d) => d[valueKey]), 1);

  const getStep = (max) => {
    const rough = max / 5;
    const magnitude = Math.pow(10, Math.floor(Math.log10(rough)));
    const steps = [1, 2, 2.5, 5, 10];
    const normalized = steps.find((s) => s * magnitude >= rough) || 10;
    return normalized * magnitude;
  };

  const step = getStep(maxVal);
  const max = step * Math.ceil((maxVal * 1.1) / step); // round up with 10% headroom
  const yTicks = [];
  for (let v = 0; v <= max; v += step) yTicks.push(v);

  // ------------------------------------------------------------
  // CHART DIMENSIONS
  // ------------------------------------------------------------
  const innerW = W - PAD.l - PAD.r; // Width inside padding
  const innerH = H - PAD.t - PAD.b; // Height inside padding
  const bw = innerW / data.length; // Width of each bar slot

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
        onMouseLeave={() => setHover(null)}
      >
        {/* -------------------------------------------------------- */}
        {/* GRID + DYNAMIC Y-AXIS LABELS */}
        {/* -------------------------------------------------------- */}
        {yTicks.map((v) => {
          const y = PAD.t + innerH - (v / max) * innerH;

          return (
            <g key={v}>
              {/* Horizontal grid line */}
              <line
                x1={PAD.l}
                x2={W - PAD.r}
                y1={y}
                y2={y}
                stroke="#1f2937"
                strokeDasharray="4 4"
              />

              {/* Y-axis label */}
              <text
                x={PAD.l - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#cbd5e1"
              >
                {v}
              </text>
            </g>
          );
        })}

        {/* -------------------------------------------------------- */}
        {/* VERTICAL GRID LINES */}
        {/* -------------------------------------------------------- */}
        {data.map((_, i) => {
          const x = PAD.l + i * bw;

          return (
            <line
              key={"v" + i}
              x1={x}
              x2={x}
              y1={PAD.t}
              y2={H - PAD.b}
              stroke="#1f2937"
              strokeDasharray="4 4"
            />
          );
        })}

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
        {/* HOVER HIGHLIGHT (FULL HEIGHT) */}
        {/* -------------------------------------------------------- */}
        {hover && (
          <rect
            x={hover.slotX}
            y={PAD.t}
            width={bw}
            height={innerH}
            fill="rgba(255, 255, 255, 0.08)"
          />
        )}

        {/* -------------------------------------------------------- */}
        {/* BARS + HOVER EVENTS */}
        {/* -------------------------------------------------------- */}
        {data.map((d, i) => {
          const h = (d[valueKey] / max) * innerH;
          const slotX = PAD.l + i * bw;

          return (
            <rect
              key={i}
              x={slotX + (bw - bw * 0.8) / 2}
              y={PAD.t + innerH - h}
              width={bw * 0.8}
              height={h}
              rx={0}
              fill={color}
              onMouseMove={() => {
                const tooltipWidth = 180;
                let left = slotX + bw * 0.5 - tooltipWidth / 2;
                if (left + tooltipWidth > W) left = W - tooltipWidth - 10;
                if (left < 0) left = 10;

                setHover({
                  left,
                  top: PAD.t + innerH - h - 70,
                  slotX,
                  label: d[labelKey],
                  value: d[valueKey],
                });
              }}
            />
          );
        })}

        {/* -------------------------------------------------------- */}
        {/* X-AXIS LABELS + TICKS */}
        {/* -------------------------------------------------------- */}
        {data.map((d, i) => {
          const cx = PAD.l + i * bw + bw / 2;

          return (
            <g key={i}>
              <line
                x1={cx}
                x2={cx}
                y1={H - PAD.b}
                y2={H - PAD.b + 6}
                stroke="#cbd5e1"
              />
              <text
                x={cx}
                y={H - 10}
                textAnchor="middle"
                fontSize="11"
                fill="#cbd5e1"
              >
                {d[labelKey]}
              </text>
            </g>
          );
        })}
      </svg>

      {/* -------------------------------------------------------- */}
      {/* TOOLTIP */}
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
            {valueLabel || valueKey} : {hover.value}
          </div>
        </div>
      )}
    </div>
  );
}
