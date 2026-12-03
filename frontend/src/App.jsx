// frontend/src/App.jsx

// ------------------------------------------------------------
// APP ROOT
// Handles authentication, routing and global styles.
// ------------------------------------------------------------

import React, { useState, useEffect } from "react";
import { S } from "./components/Styles";
import { LoginPage } from "./pages/Login";
import { LiveViewPage } from "./pages/LiveView";
import { DashboardPage } from "./pages/Dashboard";
import { LogsPage } from "./pages/Logs";
import { getMe } from "../api/auth";

export default function App() {
  const [auth, setAuth] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [currentPage, setCurrentPage] = useState("live");

  // Restore a saved session on page reload (token is validated by backend)
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      setCheckingSession(false);
      return;
    }
    getMe(token)
      .then((user) => setAuth({ token, user }))
      .catch(() => localStorage.removeItem("token"))
      .finally(() => setCheckingSession(false));
  }, []);

  // Handle login — store token and user info
  function handleLogin({ token, user }) {
    setAuth({ token, user });
    setCurrentPage("live");
  }

  // Handle logout — clear auth state
  function handleLogout() {
    localStorage.removeItem("token");
    setAuth(null);
  }

  // Load Google Fonts
  useEffect(() => {
    const link = document.createElement("link");
    link.href =
      "https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Mono:wght@300;400;500&display=swap";
    link.rel = "stylesheet";
    document.head.appendChild(link);
  }, []);

  if (checkingSession) return null;
  if (!auth) return <LoginPage onLogin={handleLogin} />;

  // Page labels for nav
  const PAGES = { live: "Live View", dashboard: "Analytics", logs: "Logs" };

  // Role-based page access control
  const ROLE_ACCESS = {
    admin: ["live", "dashboard", "logs"],
    operator: ["live", "logs"],
    manager: ["live", "dashboard", "logs"],
  };
  const accessiblePages = ROLE_ACCESS[(auth.user.role || "").toLowerCase()] || ["live"];

  return (
    <div style={S.app}>
      <style>{`
        * { box-sizing: border-box; }
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: #1A1D23; }
        ::-webkit-scrollbar-thumb { background: #2A2E36; }
        button:hover { opacity: 0.85; }
        input[type=date]::-webkit-calendar-picker-indicator { filter: invert(0.4); }
      `}</style>

      <nav style={S.nav}>
        {/* Logo */}
        <div style={S.logo}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path
              d="M12 2L3 7v5c0 5.25 3.75 10.15 9 11.35C17.25 22.15 21 17.25 21 12V7L12 2z"
              fill="#EF4444"
              opacity="0.9"
            />
            <path
              d="M9 12l2 2 4-4"
              stroke="#fff"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          SAFETY
        </div>

        {/* Nav links — filtered by role access */}
        {Object.entries(PAGES).map(
          ([key, label]) =>
            accessiblePages.includes(key) && (
              <div
                key={key}
                style={S.navLink(currentPage === key)}
                onClick={() => setCurrentPage(key)}
              >
                {label}
              </div>
            ),
        )}

        <div style={{ flex: 1 }} />

        {/* User info — role badge color matches PPE tags blue */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 16,
            fontSize: 12,
          }}
        >
          <span style={{ color: "#4B5563" }}>{auth.user.full_name || auth.user.email}</span>
          <span
            style={{
              ...S.tag("info"),
              color: "#3B82F6",
              background: "rgba(59,130,246,0.12)",
              border: "1px solid rgba(59,130,246,0.27)",
            }}
          >
            {auth.user.role}
          </span>
          <button
            style={{
              ...S.btn("secondary"),
              padding: "6px 14px",
              fontSize: 10,
              letterSpacing: 1.5,
            }}
            onClick={handleLogout}
          >
            LOGOUT
          </button>
        </div>
      </nav>

      {/* Page router */}
      {currentPage === "live" && (
        <LiveViewPage token={auth.token} onUnauthorized={handleLogout} />
      )}
      {currentPage === "dashboard" && <DashboardPage />}
      {currentPage === "logs" && <LogsPage />}
    </div>
  );
}
