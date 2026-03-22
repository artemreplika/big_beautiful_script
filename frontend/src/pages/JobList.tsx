import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchJobs } from "../api";
import type { JobInfo } from "../types";
import { PHASE_TO_SCREEN } from "../types";

export default function JobList() {
  const [jobs, setJobs] = useState<JobInfo[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    fetchJobs().then(setJobs);
  }, []);

  function resumeJob(job: JobInfo) {
    const screen = PHASE_TO_SCREEN[job.current_phase] || "review";
    navigate(`/job/${job.job_id}/${screen}`);
  }

  return (
    <div>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 24,
        }}
      >
        <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em" }}>
          Your Avatars
        </h1>
        <button className="btn btn-primary" onClick={() => navigate("/new")}>
          New Avatar
        </button>
      </div>

      {jobs.length === 0 ? (
        <div
          className="card"
          style={{ textAlign: "center", padding: "80px 20px", color: "var(--text-tertiary)" }}
        >
          No generations yet. Click "New Avatar" to start.
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {jobs.map((job) => (
            <div
              key={job.job_id}
              className="card"
              style={{ cursor: "pointer", display: "flex", alignItems: "center", gap: 16 }}
              onClick={() => resumeJob(job)}
            >
              <img
                src={`/api/avatars/${job.avatar_name}/day`}
                alt={job.avatar_name}
                style={{
                  width: 48,
                  height: 72,
                  objectFit: "cover",
                  borderRadius: 6,
                }}
              />
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 500, textTransform: "capitalize" }}>
                  {job.avatar_name}
                </div>
                <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  {job.outfit_name || job.outfit_description || job.generation_type}
                </div>
              </div>
              <div style={{ textAlign: "right" }}>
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
                  {job.status === "completed"
                    ? "Done"
                    : `Phase ${job.current_phase}/6`}
                </span>
                <div style={{ fontSize: 11, color: "var(--text-tertiary)", marginTop: 4 }}>
                  {new Date(job.created_at).toLocaleDateString()}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
