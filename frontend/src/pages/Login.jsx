// frontend/src/pages/Login.jsx

// ------------------------------------------------------------
// LOGIN PAGE
// Logs in against the backend (/auth/login) and loads the user (/auth/me).
// ------------------------------------------------------------

import React, { useState } from "react";
import { login, getMe } from "../../api/auth";
import { S } from "../components/Styles";

export function LoginPage({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Send credentials to backend, store JWT and fetch user info
  async function handleSubmit() {
    if (!username || !password) {
      setError("Fyll i e-post och lösenord");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const { access_token } = await login(username.trim(), password);
      const user = await getMe(access_token);
      localStorage.setItem("token", access_token);
      onLogin({ token: access_token, user });
    } catch (err) {
      setError("Ogiltiga inloggningsuppgifter");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#0F1115",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: "'DM Mono', 'Roboto Mono', monospace",
      }}
    >
      {/* Background grid */}
      <div
        style={{
          position: "fixed",
          inset: 0,
          pointerEvents: "none",
          backgroundImage:
            "linear-gradient(#2A2E3611 1px, transparent 1px), linear-gradient(90deg, #2A2E3611 1px, transparent 1px)",
          backgroundSize: "40px 40px",
        }}
      />

      <div style={{ width: 380, position: "relative", zIndex: 1 }}>
        {/* Logo */}
        <div style={{ marginBottom: 40, textAlign: "center" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 10,
              marginBottom: 12,
            }}
          >
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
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
            <span
              style={{
                fontFamily: "'Space Mono', monospace",
                fontSize: 18,
                letterSpacing: 4,
                textTransform: "uppercase",
                color: "#E5E7EB",
              }}
            >
              SAFETY
            </span>
          </div>
          <div
            style={{
              fontSize: 10,
              letterSpacing: 3,
              color: "#4B5563",
              textTransform: "uppercase",
            }}
          >
            Övervakning av skyddsutrustning
          </div>
        </div>

        <div
          style={{
            background: "#1A1D23",
            border: "1px solid #2A2E36",
            padding: 32,
          }}
        >
          <div
            style={{
              fontSize: 10,
              letterSpacing: 3,
              color: "#4B5563",
              textTransform: "uppercase",
              marginBottom: 24,
            }}
          >
            Autentisering krävs
          </div>

          {/* Username input */}
          <div style={{ marginBottom: 16 }}>
            <label
              style={{
                display: "block",
                fontSize: 10,
                letterSpacing: 2,
                color: "#6B7280",
                textTransform: "uppercase",
                marginBottom: 6,
              }}
            >
              E-post
            </label>
            <input
              style={S.input}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              autoFocus
              type="email"
              placeholder="namn@foretag.se"
            />
          </div>

          {/* Password input */}
          <div style={{ marginBottom: 24 }}>
            <label
              style={{
                display: "block",
                fontSize: 10,
                letterSpacing: 2,
                color: "#6B7280",
                textTransform: "uppercase",
                marginBottom: 6,
              }}
            >
              Lösenord
            </label>
            <input
              style={S.input}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              placeholder="••••••••"
            />
          </div>

          {/* Error message */}
          {error && (
            <div
              style={{
                background: "#EF444422",
                border: "1px solid #EF444444",
                color: "#EF4444",
                padding: "10px 14px",
                fontSize: 12,
                marginBottom: 16,
                letterSpacing: 0.5,
              }}
            >
              ⚠ {error}
            </div>
          )}

          {/* Submit button */}
          <button
            style={{
              ...S.btn("primary"),
              width: "100%",
              padding: "12px",
              fontSize: 11,
              letterSpacing: 3,
            }}
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading ? "AUTENTISERAR..." : "LOGGA IN"}
          </button>

        </div>
      </div>
    </div>
  );
}
