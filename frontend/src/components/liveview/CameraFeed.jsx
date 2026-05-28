// frontend/src/components/liveview/CameraFeed.jsx

// ------------------------------------------------------------
// CAMERA FEED COMPONENT
// Handles webcam access, video rendering and frame extraction.
// ------------------------------------------------------------

import React, { useRef, useEffect, useState } from "react";

export default function CameraFeed({ frame }) {
  // Video element reference (hidden)
  // (NOT USED ANYMORE — backend provides the frame)
  const videoRef = useRef(null);

  // Canvas reference (visible output)
  const canvasRef = useRef(null);

  // Indicates when the frame is ready
  const [isReady, setIsReady] = useState(false);

  // START CAMERA STREAM (DISABLED)
  // We no longer use the local webcam — backend provides frames.
  useEffect(() => {
    setIsReady(true);
  }, []);

  // RENDER BACKEND FRAME TO CANVAS
  // Draws each base64 frame from backend onto <canvas>.
  useEffect(() => {
    if (!isReady) return;
    if (!frame) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");

    // Create image object for decoding base64
    const img = new Image();
    img.src = `data:image/jpeg;base64,${frame}`;

    img.onload = () => {
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    };
  }, [isReady, frame]);

  // COMPONENT OUTPUT
  // Hidden <video> (unused) + visible <canvas>.
  return (
    <div style={{ position: "relative", width: "100%" }}>
      <video ref={videoRef} style={{ display: "none" }} playsInline muted />

      <canvas
        ref={canvasRef}
        width={640}
        height={380}
        style={{
          width: "100%",
          height: "auto",
          display: "block",
          borderRadius: 6,
        }}
      />
    </div>
  );
}
