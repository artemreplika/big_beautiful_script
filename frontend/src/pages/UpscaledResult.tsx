import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { fetchJobStatus, approvePhase, rerunPhase, subscribeToJob } from "../api";
import type { JobStatus, WorkflowStatus } from "../types";
import StepIndicator from "../components/StepIndicator";
import ProgressOverlay from "../components/ProgressOverlay";

export default function UpscaledResult() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [status, setStatus] = useState<JobStatus | null>(null);

  const loadStatus = useCallback(async () => {
    if (!jobId) return;
    const s = await fetchJobStatus(jobId);
    setStatus(s);
  }, [jobId]);

  useEffect(() => { loadStatus(); }, [loadStatus]);

  useEffect(() => {
    if (!jobId) return;
    const unsub = subscribeToJob(jobId, (ws: WorkflowStatus) => {
      if (ws.phase_status === "paused" && ws.current_phase >= 3) loadStatus();
    });
    return unsub;
  }, [jobId, loadStatus]);

  if (!status) return <ProgressOverlay message="Loading..." />;

  if (status.phase_status === "running" && status.current_phase <= 3) {
    return (
      <ProgressOverlay
        message={status.current_step || "Processing..."}
        progress={status.progress}
        subMessage="Nightifying + compositing + upscaling"
      />
    );
  }

  return (
    <div>
      <StepIndicator currentPhase={status.current_phase} phaseStatus={status.phase_status} />

      <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em", marginBottom: 24 }}>
        Upscaled Day & Night
      </h1>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 24 }}>
        <div className="card" style={{ textAlign: "center" }}>
          <div style={{ fontSize: 12, fontWeight: 500, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: 12 }}>
            Day
          </div>
          {status.artifacts.upscaled_day_url ? (
            <img src={status.artifacts.upscaled_day_url} alt="Day" style={{ maxHeight: 480, maxWidth: "100%", borderRadius: "var(--radius-sm)", display: "block", margin: "0 auto" }} />
          ) : (
            <div style={{ color: "var(--text-tertiary)", padding: "80px 0" }}>Not ready</div>
          )}
        </div>
        <div className="card" style={{ textAlign: "center" }}>
          <div style={{ fontSize: 12, fontWeight: 500, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: 12 }}>
            Night
          </div>
          {status.artifacts.upscaled_night_url ? (
            <img src={status.artifacts.upscaled_night_url} alt="Night" style={{ maxHeight: 480, maxWidth: "100%", borderRadius: "var(--radius-sm)", display: "block", margin: "0 auto" }} />
          ) : (
            <div style={{ color: "var(--text-tertiary)", padding: "80px 0" }}>Not ready</div>
          )}
        </div>
      </div>

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/job/${jobId}/generated`)}>Back</button>
        <button className="btn btn-secondary" onClick={async () => { if (jobId) await rerunPhase(jobId, 3); }}>Re-run</button>
        <button className="btn btn-primary" onClick={async () => { if (jobId) { await approvePhase(jobId, 3); navigate(`/job/${jobId}/animations`); } }}>Continue</button>
      </div>
    </div>
  );
}
