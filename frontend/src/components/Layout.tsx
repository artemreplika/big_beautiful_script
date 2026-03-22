import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export default function Layout({ children }: { children: ReactNode }) {

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header
        style={{
          background: "var(--bg)",
          borderBottom: "1px solid var(--border)",
          position: "sticky",
          top: 0,
          zIndex: 40,
        }}
      >
        <div
          style={{
            maxWidth: 1100,
            margin: "0 auto",
            padding: "0 24px",
            height: 56,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <Link
            to="/"
            style={{
              fontSize: 14,
              fontWeight: 600,
              color: "var(--text)",
              textDecoration: "none",
              letterSpacing: "-0.01em",
            }}
          >
            Big Beautiful Script
          </Link>
          <Link
            to="/new"
            className="btn btn-primary"
            style={{ padding: "6px 16px", fontSize: 12 }}
          >
            New Avatar
          </Link>
        </div>
      </header>

      {/* Main */}
      <main style={{ maxWidth: 1100, margin: "0 auto", padding: "32px 24px 48px" }}>
        {children}
      </main>
    </div>
  );
}
