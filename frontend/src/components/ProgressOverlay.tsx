interface Props {
  message: string;
  subMessage?: string;
  progress?: number;
}

export default function ProgressOverlay({ message, subMessage, progress }: Props) {
  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(245, 245, 245, 0.85)",
        backdropFilter: "blur(4px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 50,
      }}
    >
      <div
        className="card"
        style={{
          textAlign: "center",
          maxWidth: 320,
          boxShadow: "0 4px 24px rgba(0,0,0,0.06)",
          padding: 40,
        }}
      >
        <div className="loader" />
        <div style={{ fontSize: 14, fontWeight: 500, marginBottom: 4 }}>
          {message}
        </div>
        {subMessage && (
          <div style={{ fontSize: 13, color: "var(--text-tertiary)" }}>
            {subMessage}
          </div>
        )}
        {progress !== undefined && progress > 0 && (
          <div
            style={{
              marginTop: 16,
              height: 4,
              borderRadius: 2,
              background: "var(--border)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                width: `${Math.round(progress * 100)}%`,
                background: "var(--accent)",
                borderRadius: 2,
                transition: "width 0.3s ease",
              }}
            />
          </div>
        )}
      </div>
    </div>
  );
}
