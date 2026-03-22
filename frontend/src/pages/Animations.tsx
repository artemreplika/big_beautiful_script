import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { fetchJobStatus, approvePhase, rerunPhase, subscribeToJob } from "../api";
import type { JobStatus, WorkflowStatus } from "../types";
import StepIndicator from "../components/StepIndicator";
import ProgressOverlay from "../components/ProgressOverlay";
import VideoPlayer from "../components/VideoPlayer";

const POSES = ["default", "scratch", "smile", "wave"];
const LIGHTINGS = ["day", "night"];

export default function Animations() {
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
      if (ws.phase_status === "paused" && ws.current_phase >= 4) loadStatus();
    });
    return unsub;
  }, [jobId, loadStatus]);

  if (!status) return <ProgressOverlay message="Loading..." />;

  if (status.phase_status === "running" && status.current_phase <= 4) {
    return (
      <ProgressOverlay
        message={status.current_step || "Generating animations..."}
        progress={status.progress}
        subMessage="Generating 8 video variants + seamless loops"
      />
    );
  }

  const urls = status.artifacts.animation_urls || {};

  return (
    <div>
      <StepIndicator currentPhase={status.current_phase} phaseStatus={status.phase_status} />

      <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em", marginBottom: 24 }}>
        Animations
      </h1>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 24 }}>
        {POSES.map((pose) =>
          LIGHTINGS.map((lighting) => {
            const key = `${lighting}_${pose}`;
            const url = urls[key];
            return url ? (
              <VideoPlayer key={key} src={url} label={`${pose} / ${lighting}`} />
            ) : (
              <div key={key} className="card" style={{ textAlign: "center", padding: "40px 12px", color: "var(--text-tertiary)", fontSize: 12 }}>
                {pose} / {lighting}
              </div>
            );
          })
        )}
      </div>

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/job/${jobId}/upscaled`)}>Back</button>
        <button className="btn btn-secondary" onClick={async () => { if (jobId) await rerunPhase(jobId, 4); }}>Re-run</button>
        <button className="btn btn-primary" onClick={async () => { if (jobId) { await approvePhase(jobId, 4); navigate(`/job/${jobId}/videos`); } }}>Continue</button>
      </div>
    </div>
  );
}
