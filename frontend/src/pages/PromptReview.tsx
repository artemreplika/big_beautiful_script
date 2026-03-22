import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { fetchJobStatus, approvePhase, updatePrompt, subscribeToJob } from "../api";
import type { JobStatus, WorkflowStatus } from "../types";
import StepIndicator from "../components/StepIndicator";
import ProgressOverlay from "../components/ProgressOverlay";

export default function PromptReview() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [promptText, setPromptText] = useState("");
  const [editing, setEditing] = useState(false);

  const loadStatus = useCallback(async () => {
    if (!jobId) return;
    const s = await fetchJobStatus(jobId);
    setStatus(s);
    if (s.artifacts.prompt_json) {
      setPromptText(JSON.stringify(s.artifacts.prompt_json, null, 2));
    }
  }, [jobId]);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    if (!jobId) return;
    const unsub = subscribeToJob(jobId, (ws: WorkflowStatus) => {
      if (ws.phase_status === "paused" && ws.current_phase === 1) {
        loadStatus();
      }
    });
    return unsub;
  }, [jobId, loadStatus]);

  async function handleApprove() {
    if (!jobId || !status) return;

    if (editing) {
      try {
        const parsed = JSON.parse(promptText);
        await updatePrompt(jobId, parsed);
      } catch {
        return;
      }
    }

    await approvePhase(jobId, 1);
    navigate(`/job/${jobId}/generated`);
  }

  if (!status) {
    return <ProgressOverlay message="Loading..." />;
  }

  if (status.phase_status === "running" && status.current_phase <= 1) {
    return (
      <ProgressOverlay
        message={status.current_step || "Processing..."}
        progress={status.progress}
      />
    );
  }

  return (
    <div>
      <StepIndicator currentPhase={status.current_phase} phaseStatus={status.phase_status} />

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em" }}>
          Review Prompt
        </h1>
        {status.artifacts.outfit_name && (
          <span
            style={{
              fontSize: 12,
              fontWeight: 500,
              color: "var(--text-secondary)",
              background: "var(--bg)",
              border: "1px solid var(--border)",
              padding: "4px 12px",
              borderRadius: 100,
            }}
          >
            {status.artifacts.outfit_name}
          </span>
        )}
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: status.artifacts.extracted_outfit_url ? "1fr 1fr" : "1fr",
          gap: 20,
          maxWidth: status.artifacts.extracted_outfit_url ? undefined : 700,
        }}
      >
        {/* Images (if from ref) */}
        {status.artifacts.extracted_outfit_url && (
          <div className="card">
            <div
              style={{
                fontSize: 12,
                fontWeight: 500,
                color: "var(--text-secondary)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: 12,
              }}
            >
              Extracted Outfit
            </div>
            <img
              src={status.artifacts.extracted_outfit_url}
              alt="Extracted outfit"
              style={{
                maxHeight: 280,
                maxWidth: "100%",
                borderRadius: "var(--radius-sm)",
                display: "block",
                margin: "0 auto",
              }}
            />
          </div>
        )}

        {/* Prompt editor */}
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <div
              style={{
                fontSize: 12,
                fontWeight: 500,
                color: "var(--text-secondary)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              Generated Prompt
            </div>
            <button
              className="btn-text"
              style={{
                background: "none",
                border: "none",
                fontSize: 12,
                color: "var(--text-tertiary)",
                cursor: "pointer",
              }}
              onClick={() => setEditing(!editing)}
            >
              {editing ? "Cancel Edit" : "Edit"}
            </button>
          </div>
          <textarea
            value={promptText}
            onChange={(e) => setPromptText(e.target.value)}
            readOnly={!editing}
            style={{
              width: "100%",
              minHeight: 320,
              padding: 12,
              fontSize: 12.5,
              fontFamily: "var(--mono)",
              border: `1px solid ${editing ? "var(--accent)" : "var(--border-light)"}`,
              borderRadius: "var(--radius-sm)",
              resize: "vertical",
              outline: "none",
              background: editing ? "#fff" : "var(--bg)",
              lineHeight: 1.6,
            }}
          />
        </div>
      </div>

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end", marginTop: 24 }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/job/${jobId}/mode`)}>
          Back
        </button>
        <button className="btn btn-primary" onClick={handleApprove}>
          Generate Avatar
        </button>
      </div>
    </div>
  );
}
