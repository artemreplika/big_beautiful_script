interface Props {
  src: string;
  label?: string;
}

export default function VideoPlayer({ src, label }: Props) {
  return (
    <div className="card" style={{ padding: 12 }}>
      {label && (
        <div
          style={{
            fontSize: 12,
            fontWeight: 500,
            color: "var(--text-secondary)",
            textTransform: "uppercase",
            letterSpacing: "0.04em",
            marginBottom: 8,
          }}
        >
          {label}
        </div>
      )}
      <video
        src={src}
        autoPlay
        loop
        muted
        playsInline
        style={{
          width: "100%",
          borderRadius: "var(--radius-sm)",
          display: "block",
        }}
      />
    </div>
  );
}
