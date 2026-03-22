import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { fetchJobStatus, approvePhase, rerunPhase, subscribeToJob } from "../api";
import type { JobStatus, WorkflowStatus } from "../types";
import StepIndicator from "../components/StepIndicator";
import ProgressOverlay from "../components/ProgressOverlay";

export default function GeneratedAvatar() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [status, setStatus] = useState<JobStatus | null>(null);

  const loadStatus = useCallback(async () => {
    if (!jobId) return;
    const s = await fetchJobStatus(jobId);
    setStatus(s);
  }, [jobId]);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    if (!jobId) return;
    const unsub = subscribeToJob(jobId, (ws: WorkflowStatus) => {
      if (ws.phase_status === "paused" && ws.current_phase >= 2) {
        loadStatus();
      }
    });
    return unsub;
  }, [jobId, loadStatus]);

  if (!status) return <ProgressOverlay message="Loading..." />;

  if (status.phase_status === "running" && status.current_phase <= 2) {
    return (
      <ProgressOverlay
        message={status.current_step || "Generating avatar..."}
        progress={status.progress}
      />
    );
  }

  return (
    <div>
      <StepIndicator currentPhase={status.current_phase} phaseStatus={status.phase_status} />

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em" }}>
          Generated Avatar
        </h1>
        {status.outfit_name && (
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
            {status.outfit_name}
          </span>
        )}
      </div>

      <div className="card" style={{ textAlign: "center", marginBottom: 24 }}>
        {status.artifacts.generated_image_url ? (
          <img
            src={status.artifacts.generated_image_url}
            alt="Generated avatar"
            style={{
              maxHeight: 480,
              maxWidth: "100%",
              borderRadius: "var(--radius-sm)",
              display: "block",
              margin: "0 auto",
            }}
          />
        ) : (
          <div style={{ color: "var(--text-tertiary)", padding: "80px 0" }}>
            Image not yet available
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/job/${jobId}/review`)}>
          Back
        </button>
        <button
          className="btn btn-secondary"
          onClick={async () => {
            if (jobId) await rerunPhase(jobId, 2);
          }}
        >
          Re-run
        </button>
        <button
          className="btn btn-primary"
          onClick={async () => {
            if (jobId) {
              await approvePhase(jobId, 2);
              navigate(`/job/${jobId}/upscaled`);
            }
          }}
        >
          Continue
        </button>
      </div>
    </div>
  );
}
