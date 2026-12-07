// src/components/DonutChart.jsx
import React from "react";

export function DonutChart({ segments, size = 120 }) {
  // ------------------------------------------------------------
  // STATE: Track which segment is hovered
  // ------------------------------------------------------------
  const [hoverLabel, setHoverLabel] = React.useState(null);
  const [tooltip, setTooltip] = React.useState(null);

  // ------------------------------------------------------------
  // BASIC DONUT MATH
  // ------------------------------------------------------------
  const total = segments.reduce((s, seg) => s + seg.value, 0);
  let cum = 0;

  // Donut geometry
  const r = 40;
  const cx = 50;
  const cy = 50;

  // ------------------------------------------------------------
  // BUILD SVG PATHS FOR EACH SEGMENT
  // ------------------------------------------------------------
  const paths = segments.map((seg) => {
    const start = (cum / total) * 2 * Math.PI - Math.PI / 2;
    cum += seg.value;
    const end = (cum / total) * 2 * Math.PI - Math.PI / 2;

    const x1 = cx + r * Math.cos(start);
    const y1 = cy + r * Math.sin(start);
    const x2 = cx + r * Math.cos(end);
    const y2 = cy + r * Math.sin(end);

    const large = end - start > Math.PI ? 1 : 0;
    const active = hoverLabel === seg.label;

    // One segment = 100 %: an arc that starts and ends at the same point
    // draws nothing in SVG, so draw a full circle instead
    const full = seg.value >= total;
    const d = full
      ? `M ${cx} ${cy - r} A ${r} ${r} 0 1 1 ${cx} ${cy + r} A ${r} ${r} 0 1 1 ${cx} ${cy - r} Z`
      : `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z`;

    return (
      <path
        key={seg.label}
        d={d}
        fill={seg.color}
        opacity={active ? 1 : 0.75}
        style={{ cursor: "default", transition: "opacity 0.15s" }}
        onMouseEnter={() => {
          setHoverLabel(seg.label);
          setTooltip({ label: seg.label, value: seg.value, color: seg.color });
        }}
        onMouseLeave={() => {
          setHoverLabel(null);
          setTooltip(null);
        }}
      />
    );
  });

  // ------------------------------------------------------------
  // RENDER SVG
  // ------------------------------------------------------------
  return (
    <svg
      viewBox="0 0 100 100"
      width={size}
      height={size}
      style={{ overflow: "visible" }}
    >
      {paths}

      {/* Inner circle to create the donut hole */}
      <circle cx={cx} cy={cy} r={24} fill="#0B1120" />

      {/* Center label when hovering — shows value% and label */}
      {tooltip && (
        <>
          <text
            x={cx}
            y={cy - 4}
            textAnchor="middle"
            fontSize="7"
            fill={tooltip.color}
            fontWeight="bold"
          >
            {tooltip.value}%
          </text>
          <text
            x={cx}
            y={cy + 6}
            textAnchor="middle"
            fontSize="4.5"
            fill="#94A3B8"
          >
            {tooltip.label}
          </text>
        </>
      )}
    </svg>
  );
}
