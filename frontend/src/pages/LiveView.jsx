// frontend/src/pages/LiveView.jsx

// ------------------------------------------------------------
// LIVE VIEW PAGE
// Main page combining camera feed, bounding boxes, alerts and stats.
// Receives real data from backend (no mock logic in frontend).
// ------------------------------------------------------------

import React, { useState, useEffect, useCallback, useRef } from "react";
import { itemTitle } from "../utils/sv";
import { S } from "../components/Styles";
import { CameraFeed, AlertList, LiveStats } from "../components/liveview";
import { DetectionSettings } from "../components/liveview/DetectionSettings";
import { NotificationSettings } from "../components/liveview/NotificationSettings";
import { CameraSettings, STATUS } from "../components/liveview/CameraSettings";
import { CameraOverview } from "../components/liveview/CameraOverview";
import { BackupSettings } from "../components/liveview/BackupSettings";
import { PrivacySettings } from "../components/liveview/PrivacySettings";
import { WS_URL } from "../../api/config";
import { listCameras, updateCamera } from "../../api/cameras";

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
  const [cameras, setCameras] = useState([]);
  const [canEdit, setCanEdit] = useState(false);
  const [cameraId, setCameraId] = useState(
    () => Number(localStorage.getItem("ppe_camera_id")) || null
  );
  const [camStatus, setCamStatus] = useState(null);
  const [overview, setOverview] = useState(
    () => localStorage.getItem("ppe_overview") === "1"
  );
  useEffect(() => {
    localStorage.setItem("ppe_overview", overview ? "1" : "0");
  }, [overview]);
  const openCamera = (id) => {
    setCameraId(id);
    setOverview(false);
  };

  // Camera list (status refreshes every 5 s)
  const loadCameras = useCallback(() => {
    listCameras(token)
      .then((d) => {
        setCameras(d.cameras);
        setCanEdit(d.can_edit);
        setCameraId((cur) =>
          d.cameras.some((c) => c.id === cur) ? cur : d.cameras[0]?.id ?? null
        );
      })
      .catch((e) => console.error(e));
  }, [token]);
  useEffect(() => {
    loadCameras();
    const t = setInterval(loadCameras, 5000);
    return () => clearInterval(t);
  }, [loadCameras]);

  useEffect(() => {
    if (cameraId != null) localStorage.setItem("ppe_camera_id", String(cameraId));
  }, [cameraId]);

  useEffect(() => {
    if (cameraId == null) return undefined;
    // New camera: clear its picture, keep the alarms of all cameras
    setFrame(null);
    setPersons([]);
    setCamStatus(null);

    // Browsers can't send headers on a WebSocket, so the JWT goes in the URL
    const ws = new WebSocket(
      `${WS_URL}/realtime/ws?token=${encodeURIComponent(token)}&camera_id=${cameraId}`,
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

      if (data.camera) setCamStatus(data.camera);

      // Alarms of every camera; recent ones are re-sent on reconnect,
      // so skip ids we already have. Cap at 100.
      if (data.alerts?.length)
        setAlerts((prev) => {
          const seen = new Set(prev.map((a) => a.id));
          const fresh = data.alerts.filter((a) => !seen.has(a.id)).reverse();
          return fresh.length ? [...fresh, ...prev].slice(0, 100) : prev;
        });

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
  }, [token, cameraId]);

  // ------------------------------------------------------------
  // HANDLE PROFILE CHANGE FROM DROPDOWN
  // Sends selected profile to backend via REST API
  // ------------------------------------------------------------
  // The dropdown sets the PPE requirements of the camera being watched
  const handleProfileChange = useCallback(async (profileKey) => {
    if (cameraId == null) return;
    try {
      await updateCamera(token, cameraId, { ppe_profile: profileKey });
      loadCameras();
    } catch (err) {
      console.warn("Could not change the PPE profile:", err.message);
    }
  }, [token, cameraId, loadCameras]);

  const ppeErrors = persons.filter((p) => !p.ppe).length;
  const requiredPpe = ppeProfile?.required_ppe || [];

  // ------------------------------------------------------------
  // FORMAT PPE COLUMN LABEL — capitalize and replace underscores
  // ------------------------------------------------------------
  const formatPpeLabel = (item) =>
    itemTitle(item);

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
        cameraName={overview ? null : cameras.find((c) => c.id === cameraId)?.name}
        cameraStatus={camStatus?.status}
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
              { label: "SAKNAR SKYDD", value: ppeErrors, color: "#EF4444" },
              {
                label: "AKTIVA LARM",
                value: alerts.filter((a) => a.severity !== "info").length,
                color: "#FACC15",
              },
              {
                label: "FÖLJER REGLERNA",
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

          {/* CAMERA TABS */}
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            {cameras.length > 1 && (
              <button
                onClick={() => setOverview(true)}
                style={S.btn(overview ? "primary" : "secondary")}
              >
                ▦ Alla kameror
              </button>
            )}
            {cameras.map((c) => {
              const st = STATUS[c.status] || STATUS.stopped;
              const active = !overview && c.id === cameraId;
              return (
                <button
                  key={c.id}
                  onClick={() => openCamera(c.id)}
                  title={c.error || st.label}
                  style={{
                    ...S.btn(active ? "primary" : "secondary"),
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                  }}
                >
                  <span style={{ width: 8, height: 8, borderRadius: 4, background: st.color }} />
                  {c.name}
                </button>
              );
            })}
            {!overview && camStatus && camStatus.status !== "running" && (
              <span style={{ fontSize: 12, color: (STATUS[camStatus.status] || STATUS.stopped).color }}>
                {camStatus.status === "error"
                  ? `Fel: ${camStatus.error || "okänt"} — försöker igen…`
                  : camStatus.status === "starting"
                  ? "Startar kameran…"
                  : "Kameran är avstängd"}
              </span>
            )}
          </div>

          {overview && <CameraOverview token={token} onOpen={openCamera} />}

          {/* CAMERA FEED */}
          {!overview && (<>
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
              Skyddsutrustning per person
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
                            {Number(p.id) > 0 ? `Person ${p.id}` : "Ny person"}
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

          </>)}

          {/* DETECTION SETTINGS — SAHI and re-identification */}
          <DetectionSettings
            token={token}
            onUnauthorized={() => onUnauthorizedRef.current?.()}
          />
          <CameraSettings token={token} cameras={cameras} canEdit={canEdit} onChanged={loadCameras} />
          <NotificationSettings token={token} aiActive={aiStatus === "on"} />
          <BackupSettings token={token} />
          <PrivacySettings token={token} />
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
