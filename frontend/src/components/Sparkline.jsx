// src/components/Sparkline.jsx
import React from "react";

export function Sparkline({
  data,
  color = "#3B82F6",
  height = 40,
  width = 120,
}) {
  // ------------------------------------------------------------
  // SAFETY CHECK — Need at least 2 points to draw a sparkline
  // ------------------------------------------------------------
  if (!data || data.length < 2) return null;

  // ------------------------------------------------------------
  // BASIC VALUE RANGE CALCULATION
  // ------------------------------------------------------------
  const max = Math.max(...data);
  const min = Math.min(...data);
  const range = max - min || 1; // avoid division by zero

  // ------------------------------------------------------------
  // MAP DATA POINTS TO SVG COORDINATES
  // ------------------------------------------------------------
  const pts = data
    .map((v, i) => {
      // X spreads evenly across width
      const x = (i / (data.length - 1)) * width;

      // Y is inverted (SVG origin is top-left)
      const y = height - ((v - min) / range) * (height - 6) - 3;

      return `${x},${y}`;
    })
    .join(" ");

  // ------------------------------------------------------------
  // RENDER SPARKLINE
  // ------------------------------------------------------------
  return (
    <svg width={width} height={height} style={{ display: "block" }}>
      {/* Filled area under the line */}
      <polyline
        points={`0,${height} ${pts} ${width},${height}`}
        fill={`${color}22`}
        stroke="none"
      />

      {/* Main sparkline stroke */}
      <polyline points={pts} fill="none" stroke={color} strokeWidth={2} />
    </svg>
  );
}
