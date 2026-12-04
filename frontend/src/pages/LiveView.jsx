// frontend/src/pages/LiveView.jsx

// ------------------------------------------------------------
// LIVE VIEW PAGE
// Main page combining camera feed, bounding boxes, alerts and stats.
// Receives real data from backend (no mock logic in frontend).
// ------------------------------------------------------------

import React, { useState, useEffect, useCallback, useRef } from "react";
import { S } from "../components/Styles";
import { CameraFeed, AlertList, LiveStats } from "../components/liveview";
import { DetectionSettings } from "../components/liveview/DetectionSettings";
import { NotificationSettings } from "../components/liveview/NotificationSettings";
import { API_URL, WS_URL } from "../../api/config";

export function LiveViewPage({ token, onUnauthorized }) {
  // Keep latest logout callback in a ref so the WebSocket isn't reopened
  // every time the parent re-renders with a new function instance
  const onUnauthorizedRef = useRef(onUnauthorized);
  onUnauthorizedRef.current = onUnauthorized;

  const [frame, setFrame] = useState(null);
  const [frameNum, setFrameNum] = useState(0);
  const [fps, setFps] = useState(0);
  const [persons, setPersons] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [ppeProfile, setPpeProfile] = useState(null);
  const [aiStatus, setAiStatus] = useState("off");

  useEffect(() => {
    // Browsers can't send headers on a WebSocket, so the JWT goes in the URL
    const ws = new WebSocket(
      `${WS_URL}/realtime/ws?token=${encodeURIComponent(token)}`,
    );

    ws.onopen = () => {
      console.log("WebSocket OPEN");
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.frame) setFrame(data.frame);
      if (data.persons) setPersons(data.persons);
      if (data.frame_id !== undefined) setFrameNum(data.frame_id);
      if (data.fps !== undefined) setFps(data.fps);

      // Cap alert list to 100 to prevent memory leak
      if (data.alerts)
        setAlerts((prev) => [...data.alerts, ...prev].slice(0, 100));

      // Claude's answer arrives later: put it on the alarm of that period
      if (data.ai_reviews?.length)
        setAlerts((prev) =>
          prev.map((a) => {
            const r = data.ai_reviews.find(
              (x) => a.period_key != null && x.period_key === a.period_key
            );
            return r ? { ...a, ai_verdict: r.verdict, ai_reason: r.reason } : a;
          })
        );

      // E-mail / Teams result arrives later too
      if (data.notifications?.length)
        setAlerts((prev) =>
          prev.map((a) => {
            const n = data.notifications.find(
              (x) => a.period_key != null && x.period_key === a.period_key
            );
            return n ? { ...a, notify_status: n.status, notify_detail: n.detail } : a;
          })
        );
      if (data.ai_status) setAiStatus(data.ai_status);

      // ------------------------------------------------------------
      // RECEIVE ACTIVE PPE PROFILE FROM BACKEND
      // ------------------------------------------------------------
      if (data.ppe_profile) setPpeProfile(data.ppe_profile);
    };

    ws.onerror = (err) => {
      console.error("WebSocket ERROR:", err);
    };

    ws.onclose = (event) => {
      console.log("WebSocket CLOSED");
      // 1008 = backend rejected the token (expired or invalid)
      if (event.code === 1008) onUnauthorizedRef.current?.();
    };

    return () => {
      try {
        ws.close();
      } catch (_) {}
    };
  }, [token]);

  // ------------------------------------------------------------
  // HANDLE PROFILE CHANGE FROM DROPDOWN
  // Sends selected profile to backend via REST API
  // ------------------------------------------------------------
  const handleProfileChange = useCallback(async (profileKey) => {
    try {
      const res = await fetch(`${API_URL}/realtime/ppe-profile`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ profile: profileKey }),
      });
      if (res.status === 401) onUnauthorizedRef.current?.();
      else if (res.status === 403)
        console.warn("Only admin/manager can change the PPE profile");
    } catch (err) {
      console.error("Failed to update PPE profile:", err);
    }
  }, [token]);

  const ppeErrors = persons.filter((p) => !p.ppe).length;
  const requiredPpe = ppeProfile?.required_ppe || [];

  // ------------------------------------------------------------
  // FORMAT PPE COLUMN LABEL — capitalize and replace underscores
  // ------------------------------------------------------------
  const formatPpeLabel = (item) =>
    item.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  return (
    <div style={S.page}>
      {/* LIVE STATS HEADER — unchanged */}
      <LiveStats
        fps={fps}
        frame={frameNum}
        persons={persons}
        ppeErrors={ppeErrors}
        alerts={alerts}
        ppeProfile={ppeProfile}
        onProfileChange={handleProfileChange}
      />

      {/* MAIN GRID — left column + right alert list */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 360px",
          gap: 16,
          alignItems: "start",
        }}
      >
        {/* LEFT COLUMN — KPI + camera + PPE table */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {/* KPI ROW — full width, compact height */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(4, 1fr)",
              gap: 16,
            }}
          >
            {[
              {
                label: "PERSONER I BILD",
                value: persons.length,
                color: "#3B82F6",
              },
              { label: "PPE-FEL", value: ppeErrors, color: "#EF4444" },
              {
                label: "AKTIVA ALERTS",
                value: alerts.filter((a) => a.severity !== "info").length,
                color: "#FACC15",
              },
              {
                label: "COMPLIANCE",
                value:
                  persons.length > 0
                    ? `${Math.round((persons.filter((p) => p.ppe).length / persons.length) * 100)}%`
                    : "100%",
                color: "#22C55E",
              },
            ].map(({ label, value, color }) => (
              <div
                key={label}
                style={{
                  ...S.kpiCard(color),
                  padding: "12px 18px",
                  display: "flex",
                  flexDirection: "row",
                  alignItems: "center",
                  justifyContent: "space-between",
                  minHeight: "unset",
                }}
              >
                <div style={{ ...S.kpiLabel, marginTop: 0 }}>{label}</div>
                <div style={{ ...S.kpiValue, fontSize: 24, color }}>
                  {value}
                </div>
              </div>
            ))}
          </div>

          {/* CAMERA FEED */}
          <div
            style={{
              ...S.panel,
              padding: 0,
              overflow: "hidden",
              position: "relative",
            }}
          >
            <CameraFeed frame={frame} />
          </div>

          {/* PPE TABLE SECTION — title outside box, table inside S.panel */}
          <div>
            {/* TITLE — outside panel box, same style as other page titles */}
            <div style={{ ...S.panelTitle, marginBottom: 12 }}>
              PPE Status by Person
            </div>

            {/* TABLE BOX */}
            <div style={{ ...S.panel, padding: 0, overflow: "hidden" }}>
              <div style={{ overflowX: "auto" }}>
                <table style={{ ...S.table }}>
                  <thead>
                    <tr style={{ background: "#0B1120" }}>
                      <th style={{ ...S.th, textAlign: "left" }}>ID</th>
                      {requiredPpe.map((item) => (
                        <th key={item} style={{ ...S.th, textAlign: "center" }}>
                          {formatPpeLabel(item)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {persons.length === 0 ? (
                      <tr>
                        <td
                          colSpan={requiredPpe.length + 1}
                          style={{
                            ...S.td,
                            textAlign: "center",
                            color: "#374151",
                            padding: "24px",
                          }}
                        >
                          Inga personer detekterade
                        </td>
                      </tr>
                    ) : (
                      persons.map((p, i) => (
                        <tr key={i}>
                          <td style={{ ...S.td, color: "#94A3B8" }}>
                            {p.label}
                          </td>
                          {requiredPpe.map((item) => {
                            const has = p.ppe_status?.[item] ?? false;
                            return (
                              <td
                                key={item}
                                style={{ ...S.td, textAlign: "center" }}
                              >
                                <span
                                  style={{
                                    color: has ? "#22C55E" : "#EF4444",
                                    fontSize: 16,
                                  }}
                                >
                                  {has ? "✓" : "✗"}
                                </span>
                              </td>
                            );
                          })}
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* DETECTION SETTINGS — SAHI and re-identification */}
          <DetectionSettings
            token={token}
            onUnauthorized={() => onUnauthorizedRef.current?.()}
          />
          <NotificationSettings token={token} aiActive={aiStatus === "on"} />
        </div>

        {/* RIGHT COLUMN — alert list fixed to viewport height, scrolls inside */}
        <div
          style={{
            position: "sticky",
            top: 16,
            maxHeight: "calc(100vh - 120px)",
          }}
        >
          <AlertList alerts={alerts} />
        </div>
      </div>
    </div>
  );
}
