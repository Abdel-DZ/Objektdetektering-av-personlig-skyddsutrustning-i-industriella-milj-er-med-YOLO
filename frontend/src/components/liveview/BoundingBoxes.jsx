// frontend/src/components/liveview/BoundingBoxes.jsx

// ------------------------------------------------------------
// BOUNDING BOX RENDERER
// Draws YOLO detections, PPE status and labels on canvas overlay.
// ------------------------------------------------------------

import React, { useEffect, useRef } from "react";

export default function BoundingBoxes({
  boxes = [],
  width = 640,
  height = 380,
}) {
  const canvasRef = useRef(null);

  // ------------------------------------------------------------
  // CLASS NAMES (must match YOLO model)
  // ------------------------------------------------------------
  const classNames = {
    0: "helmet",
    1: "vest",
    2: "gloves",
    3: "goggles",
    4: "mask",
    5: "ear_protection",
    6: "safety_shoes",
    7: "overall",
    8: "head",
    9: "face",
    10: "ear",
    11: "hands",
    12: "foot",
    13: "person",
    14: "machine",
    15: "vehicle",
    16: "safety_cone",
  };

  // ------------------------------------------------------------
  // CLASS COLORS
  // ------------------------------------------------------------
  const classColors = {
    0: "#FFD700",
    1: "#1E90FF",
    2: "#8A2BE2",
    3: "#00FFFF",
    4: "#40E0D0",
    5: "#FF69B4",
    6: "#8B4513",
    7: "#708090",
    8: "#FF8C00",
    9: "#F5DEB3",
    10: "#FFB6C1",
    11: "#9370DB",
    12: "#CD853F",
    13: "#22C55E",
    14: "#DC2626",
    15: "#FFA500",
    16: "#FF4500",
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, width, height);

    boxes.forEach((box) => {
      const x = box.x;
      const y = box.y;
      const w = box.w;
      const h = box.h;

      const isYolo = box.class_id !== undefined;

      // ------------------------------------------------------------
      // LABEL FORMAT (EXACTLY AS YOU WANT IT):
      // "person Id:12 98.1%"
      // "helmet Id:12 92.4%"
      // "vest Id:12 88.7%"
      // ------------------------------------------------------------
      let label = "";
      let color = "";

      if (isYolo) {
        const name = classNames[box.class_id] || `cls_${box.class_id}`;
        const id = box.track_id !== undefined ? `Id:${box.track_id}` : "Id:-";
        const conf = (box.confidence * 100).toFixed(1) + "%";

        label = `${name} ${id} ${conf}`;
        color = classColors[box.class_id] || "#3B82F6";
      } else {
        // PPE PERSON BOXES
        label = box.label;
        color = box.ppe ? "#22C55E" : "#EF4444";
      }

      // Draw bounding box
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.strokeRect(x, y, w, h);

      // Label background
      ctx.fillStyle = `${color}cc`;
      ctx.fillRect(x, y - 18, w, 16);

      // Label text
      ctx.fillStyle = "#ffffff";
      ctx.font = "11px monospace";
      ctx.fillText(label, x + 4, y - 6);
    });
  }, [boxes, width, height]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{
        position: "absolute",
        top: 0,
        left: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
      }}
    />
  );
}
