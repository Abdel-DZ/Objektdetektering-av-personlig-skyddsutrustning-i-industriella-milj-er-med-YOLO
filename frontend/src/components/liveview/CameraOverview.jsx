// src/components/liveview/CameraOverview.jsx

// ------------------------------------------------------------
// ALL CAMERAS AT ONCE
// A grid with the latest picture of every camera (refreshed every
// second), its status and how many people miss PPE right now.
// Click a camera to open it.
// ------------------------------------------------------------

import React, { useEffect, useState } from "react";
import { S } from "../Styles";
import { getOverview } from "../../../api/cameras";
import { STATUS } from "./CameraSettings";

export function CameraOverview({ token, onOpen }) {
  const [cams, setCams] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    let timer;
    const load = async () => {
      try {
        const d = await getOverview(token);
        if (alive) {
          setCams(d.cameras);
          setError(null);
        }
      } catch (e) {
        if (alive) setError(e.message);
      }
      if (alive) timer = setTimeout(load, 1000);
    };
    load();
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [token]);

  if (error) return <div style={{ color: "#EF4444", fontSize: 13 }}>{error}</div>;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: 12 }}>
      {cams.map((c) => {
        const st = STATUS[c.status] || STATUS.stopped;
        return (
          <div
            key={c.id}
            onClick={() => onOpen(c.id)}
            style={{ ...S.panel, padding: 0, overflow: "hidden", cursor: "pointer" }}
            title="Öppna kameran"
          >
            <div style={{ aspectRatio: "16 / 9", background: "#0B1120", display: "flex", alignItems: "center", justifyContent: "center" }}>
              {c.frame ? (
                <img
                  alt={c.name}
                  src={`data:image/jpeg;base64,${c.frame}`}
                  style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                />
              ) : (
                <span style={{ fontSize: 12, color: st.color }}>
                  {c.status === "error" ? c.error || "Fel" : st.label}
                </span>
              )}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "8px 12px", fontSize: 12 }}>
              <span style={{ width: 8, height: 8, borderRadius: 4, background: st.color }} />
              <span style={{ color: "#E5E7EB", fontWeight: 600 }}>{c.name}</span>
              <div style={{ flex: 1 }} />
              <span style={{ color: "#94A3B8" }}>{c.persons} pers.</span>
              <span style={{ color: c.violations ? "#EF4444" : "#22C55E", fontWeight: 600 }}>
                {c.violations ? `${c.violations} utan skydd` : "OK"}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
