import type { AvatarInfo, JobInfo, JobStatus, WorkflowStatus } from "./types";

const API = "/api";

export async function fetchAvatars(): Promise<AvatarInfo[]> {
  const res = await fetch(`${API}/avatars`);
  const data = await res.json();
  return data.avatars;
}

export async function createJobFromText(
  avatarName: string,
  outfitDescription: string,
  extractionMode: string = "outfit_only"
): Promise<{ job_id: string; workflow_id: string }> {
  const res = await fetch(`${API}/jobs/from-text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      avatar_name: avatarName,
      outfit_description: outfitDescription,
      extraction_mode: extractionMode,
    }),
  });
  return res.json();
}

export async function createJobFromRef(
  avatarName: string,
  file: File,
  extractionMode: string = "outfit_only",
  includeAccessories: boolean = false
): Promise<{ job_id: string; workflow_id: string }> {
  const form = new FormData();
  form.append("avatar_name", avatarName);
  form.append("file", file);
  form.append("extraction_mode", extractionMode);
  form.append("include_accessories", String(includeAccessories));
  const res = await fetch(`${API}/jobs/from-ref`, {
    method: "POST",
    body: form,
  });
  return res.json();
}

export async function fetchJobs(): Promise<JobInfo[]> {
  const res = await fetch(`${API}/jobs`);
  const data = await res.json();
  return data.jobs;
}

export async function fetchJobStatus(jobId: string): Promise<JobStatus> {
  const res = await fetch(`${API}/jobs/${jobId}`);
  return res.json();
}

export async function approvePhase(
  jobId: string,
  phase: number
): Promise<void> {
  await fetch(`${API}/jobs/${jobId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phase }),
  });
}

export async function rerunPhase(
  jobId: string,
  phase: number
): Promise<void> {
  await fetch(`${API}/jobs/${jobId}/rerun`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phase }),
  });
}

export async function updatePrompt(
  jobId: string,
  promptJson: Record<string, unknown>
): Promise<void> {
  await fetch(`${API}/jobs/${jobId}/prompt`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt_json: promptJson }),
  });
}

export function subscribeToJob(
  jobId: string,
  onUpdate: (status: WorkflowStatus) => void
): () => void {
  const source = new EventSource(`${API}/jobs/${jobId}/stream`);

  source.addEventListener("update", (event) => {
    const data = JSON.parse((event as MessageEvent).data);
    onUpdate(data);
  });

  source.addEventListener("error", () => {
    source.close();
  });

  return () => source.close();
}
