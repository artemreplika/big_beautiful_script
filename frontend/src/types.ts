export interface AvatarInfo {
  name: string;
  display_name: string;
  gender: string;
  poses: string[];
  day_image_url: string;
  night_image_url: string;
}

export interface JobInfo {
  job_id: string;
  avatar_name: string;
  generation_type: "from_ref" | "from_text";
  outfit_name: string | null;
  outfit_description: string | null;
  current_phase: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PhaseArtifacts {
  extracted_outfit_url: string | null;
  prompt_json: Record<string, unknown> | null;
  outfit_name: string | null;
  generated_image_url: string | null;
  upscaled_day_url: string | null;
  upscaled_night_url: string | null;
  animation_urls: Record<string, string> | null;
  final_video_urls: Record<string, string> | null;
  archive_url: string | null;
}

export interface JobStatus {
  job_id: string;
  avatar_name: string;
  generation_type: string;
  outfit_name: string | null;
  outfit_description: string | null;
  current_phase: number;
  phase_status: string;
  progress: number;
  current_step: string | null;
  error: string | null;
  artifacts: PhaseArtifacts;
}

export interface WorkflowStatus {
  current_phase: number;
  phase_status: string;
  progress: number;
  current_step: string | null;
  outfit_name: string | null;
  prompt_json: Record<string, unknown> | null;
  artifacts: Record<string, unknown>;
  video_progress: Record<string, string>;
  error: string | null;
}

export const STEP_LABELS: Record<number, string> = {
  1: "Prompt",
  2: "Generate",
  3: "Upscale",
  4: "Animate",
  5: "Finalize",
  6: "Download",
};

export const PHASE_TO_SCREEN: Record<number, string> = {
  1: "review",
  2: "generated",
  3: "upscaled",
  4: "animations",
  5: "videos",
  6: "download",
};
