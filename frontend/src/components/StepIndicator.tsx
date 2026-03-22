import { STEP_LABELS } from "../types";

interface Props {
  currentPhase: number;
  phaseStatus: string;
}

export default function StepIndicator({ currentPhase, phaseStatus }: Props) {
  const phases = [1, 2, 3, 4, 5, 6];

  return (
    <nav style={{ marginBottom: 24 }}>
      <ol style={{ listStyle: "none", display: "flex", alignItems: "center", gap: 6 }}>
        {phases.map((phase, i) => {
          const isDone = phase < currentPhase || (phase === currentPhase && phaseStatus === "completed");
          const isActive = phase === currentPhase && phaseStatus !== "completed";

          return (
            <li key={phase} style={{ display: "flex", alignItems: "center", gap: 6 }}>
              {i > 0 && (
                <span
                  style={{
                    display: "inline-block",
                    width: 20,
                    height: 1,
                    background: "var(--border)",
                    margin: "0 4px",
                  }}
                />
              )}
              <span
                style={{
                  width: 24,
                  height: 24,
                  borderRadius: "50%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 11,
                  fontWeight: 600,
                  background: isDone || isActive ? "var(--accent)" : "var(--bg)",
                  border: `1px solid ${isDone || isActive ? "var(--accent)" : "var(--border)"}`,
                  color: isDone || isActive ? "#fff" : "var(--text-tertiary)",
                }}
              >
                {isDone ? "\u2713" : phase}
              </span>
              <span
                style={{
                  fontSize: 13,
                  fontWeight: 500,
                  color: isActive
                    ? "var(--text)"
                    : isDone
                    ? "var(--text-secondary)"
                    : "var(--text-tertiary)",
                }}
              >
                {STEP_LABELS[phase]}
              </span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
