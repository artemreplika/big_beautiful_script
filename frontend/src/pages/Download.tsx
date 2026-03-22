import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { fetchJobStatus, subscribeToJob } from "../api";
import type { JobStatus, WorkflowStatus } from "../types";
import StepIndicator from "../components/StepIndicator";
import ProgressOverlay from "../components/ProgressOverlay";

export default function Download() {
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
      if (ws.phase_status === "completed") loadStatus();
    });
    return unsub;
  }, [jobId, loadStatus]);

  if (!status) return <ProgressOverlay message="Loading..." />;

  if (status.phase_status === "running" && status.current_phase <= 6) {
    return (
      <ProgressOverlay
        message={status.current_step || "Preparing archive..."}
        progress={status.progress}
        subMessage="Creating portraits + organizing files"
      />
    );
  }

  return (
    <div>
      <StepIndicator currentPhase={6} phaseStatus="completed" />

      <div style={{ maxWidth: 540, margin: "0 auto", textAlign: "center" }}>
        <div className="card" style={{ padding: "48px 32px" }}>
          <div
            style={{
              width: 56,
              height: 56,
              borderRadius: "50%",
              background: "var(--accent)",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 24,
              margin: "0 auto 20px",
            }}
          >
            {"\u2713"}
          </div>

          <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em", marginBottom: 8 }}>
            Avatar Complete
          </h1>

          <div style={{ fontSize: 14, color: "var(--text-secondary)", marginBottom: 8 }}>
            <span style={{ textTransform: "capitalize" }}>{status.avatar_name}</span>
            {status.outfit_name && ` \u2014 ${status.outfit_name.replace(/_/g, " ")}`}
          </div>

          <div style={{ fontSize: 13, color: "var(--text-tertiary)", marginBottom: 32 }}>
            All videos, images, and portraits are ready for download.
          </div>

          <a
            href={`/api/files/${jobId}/archive`}
            className="btn btn-primary"
            style={{ display: "inline-flex", padding: "12px 32px", fontSize: 14 }}
          >
            Download Archive
          </a>
        </div>

        <div style={{ display: "flex", gap: 10, justifyContent: "center", marginTop: 24 }}>
          <button className="btn btn-secondary" onClick={() => navigate(`/job/${jobId}/videos`)}>
            Back to Videos
          </button>
          <button className="btn btn-secondary" onClick={() => navigate("/")}>
            All Jobs
          </button>
          <button className="btn btn-primary" onClick={() => navigate("/new")}>
            New Avatar
          </button>
        </div>
      </div>
    </div>
  );
}
