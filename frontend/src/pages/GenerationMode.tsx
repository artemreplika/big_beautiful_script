import { useState, useRef, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { createJobFromText, createJobFromRef, fetchJobStatus } from "../api";
import ProgressOverlay from "../components/ProgressOverlay";

type SourceMode = "from_text" | "from_ref";
type ExtractionMode = "outfit_only" | "hair_only" | "hair_and_outfit";

const EXTRACTION_MODES: {
  value: ExtractionMode;
  title: string;
  desc: string;
}[] = [
  {
    value: "outfit_only",
    title: "Outfit only",
    desc: "Extract clothing and generate outfit prompt",
  },
  {
    value: "hair_only",
    title: "Hairstyle only",
    desc: "Generate hairstyle prompt (no extraction needed)",
  },
  {
    value: "hair_and_outfit",
    title: "Outfit + Hairstyle",
    desc: "Extract outfit and generate both prompts",
  },
];

export default function GenerationMode() {
  const { jobId } = useParams<{ jobId: string }>();
  const isNew = !jobId || jobId === "new";

  const [sourceMode, setSourceMode] = useState<SourceMode>("from_text");
  const [extractionMode, setExtractionMode] =
    useState<ExtractionMode>("outfit_only");
  const [includeAccessories, setIncludeAccessories] = useState(false);
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [avatarName, setAvatarName] = useState(
    sessionStorage.getItem("selectedAvatar") || ""
  );
  const fileRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  // If revisiting with a real jobId, load saved data from DB
  useEffect(() => {
    if (isNew || !jobId) return;
    fetchJobStatus(jobId).then((s) => {
      setAvatarName(s.avatar_name);
      setSourceMode(s.generation_type as SourceMode);
      if (s.outfit_description) {
        setDescription(s.outfit_description);
      }
    });
  }, [jobId, isNew]);

  function handleFile(f: File) {
    setFile(f);
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target?.result as string);
    reader.readAsDataURL(f);
  }

  async function handleSubmit() {
    if (!avatarName) return;
    setLoading(true);
    try {
      let result;
      if (sourceMode === "from_text") {
        result = await createJobFromText(
          avatarName,
          description,
          extractionMode
        );
      } else {
        if (!file) return;
        result = await createJobFromRef(
          avatarName,
          file,
          extractionMode,
          includeAccessories
        );
      }
      navigate(`/job/${result.job_id}/review`, { replace: true });
    } catch {
      setLoading(false);
    }
  }

  function handleContinueExisting() {
    if (jobId && !isNew) {
      navigate(`/job/${jobId}/review`);
    }
  }

  const canSubmit =
    sourceMode === "from_text" ? description.trim().length > 0 : file !== null;

  return (
    <div style={{ maxWidth: 540, margin: "0 auto" }}>
      {loading && (
        <ProgressOverlay
          message="Starting generation..."
          subMessage="Creating prompt with AI"
        />
      )}

      <h1
        style={{
          fontSize: 20,
          fontWeight: 600,
          letterSpacing: "-0.02em",
          marginBottom: 24,
        }}
      >
        Generation Mode
      </h1>

      {avatarName && (
        <div
          style={{
            fontSize: 13,
            color: "var(--text-secondary)",
            marginBottom: 16,
          }}
        >
          Avatar:{" "}
          <span
            style={{
              fontWeight: 500,
              color: "var(--text-primary)",
              textTransform: "capitalize",
            }}
          >
            {avatarName}
          </span>
        </div>
      )}

      {/* Source mode selector */}
      <div
        style={{
          fontSize: 13,
          fontWeight: 500,
          color: "var(--text-secondary)",
          marginBottom: 8,
        }}
      >
        Source
      </div>
      <fieldset style={{ border: "none", marginBottom: 20 }}>
        {[
          {
            value: "from_text" as const,
            title: "From Text",
            desc: "Describe the outfit in words",
          },
          {
            value: "from_ref" as const,
            title: "From Reference",
            desc: "Upload an outfit photo",
          },
        ].map((opt) => (
          <label
            key={opt.value}
            onClick={() => setSourceMode(opt.value)}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "12px 16px",
              border: `1px solid ${sourceMode === opt.value ? "var(--accent)" : "var(--border-light)"}`,
              borderRadius: "var(--radius-sm)",
              cursor: "pointer",
              transition: "all 0.15s",
              background: "var(--bg-card)",
              marginBottom: 6,
              boxShadow:
                sourceMode === opt.value
                  ? "0 0 0 1px var(--accent)"
                  : "none",
            }}
          >
            <input
              type="radio"
              name="source"
              checked={sourceMode === opt.value}
              onChange={() => setSourceMode(opt.value)}
              style={{ accentColor: "var(--accent)", width: 16, height: 16 }}
            />
            <div>
              <div style={{ fontSize: 14, fontWeight: 500 }}>{opt.title}</div>
              <div
                style={{
                  fontSize: 12,
                  color: "var(--text-secondary)",
                  marginTop: 2,
                }}
              >
                {opt.desc}
              </div>
            </div>
          </label>
        ))}
      </fieldset>

      {/* Extraction mode selector — only for From Reference */}
      {sourceMode === "from_ref" && (<>
      <div
        style={{
          fontSize: 13,
          fontWeight: 500,
          color: "var(--text-secondary)",
          marginBottom: 8,
        }}
      >
        What do you want to extract?
      </div>
      <fieldset style={{ border: "none", marginBottom: 20 }}>
        {EXTRACTION_MODES.map((opt) => (
          <label
            key={opt.value}
            onClick={() => setExtractionMode(opt.value)}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "12px 16px",
              border: `1px solid ${extractionMode === opt.value ? "var(--accent)" : "var(--border-light)"}`,
              borderRadius: "var(--radius-sm)",
              cursor: "pointer",
              transition: "all 0.15s",
              background: "var(--bg-card)",
              marginBottom: 6,
              boxShadow:
                extractionMode === opt.value
                  ? "0 0 0 1px var(--accent)"
                  : "none",
            }}
          >
            <input
              type="radio"
              name="extraction"
              checked={extractionMode === opt.value}
              onChange={() => setExtractionMode(opt.value)}
              style={{ accentColor: "var(--accent)", width: 16, height: 16 }}
            />
            <div>
              <div style={{ fontSize: 14, fontWeight: 500 }}>{opt.title}</div>
              <div
                style={{
                  fontSize: 12,
                  color: "var(--text-secondary)",
                  marginTop: 2,
                }}
              >
                {opt.desc}
              </div>
            </div>
          </label>
        ))}
      </fieldset>

      {/* Include accessories checkbox — only when extraction happens */}
      {extractionMode !== "hair_only" && (
        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: 12,
            padding: "12px 16px",
            border: `1px solid ${includeAccessories ? "var(--accent)" : "var(--border-light)"}`,
            borderRadius: "var(--radius-sm)",
            cursor: "pointer",
            transition: "all 0.15s",
            background: "var(--bg-card)",
            marginBottom: 20,
          }}
        >
          <input
            type="checkbox"
            checked={includeAccessories}
            onChange={(e) => setIncludeAccessories(e.target.checked)}
            style={{ accentColor: "var(--accent)", width: 16, height: 16 }}
          />
          <div>
            <div style={{ fontSize: 14, fontWeight: 500 }}>
              Include accessories
            </div>
            <div
              style={{
                fontSize: 12,
                color: "var(--text-secondary)",
                marginTop: 2,
              }}
            >
              Also extract hats, sunglasses, jewelry, scarves, bags
            </div>
          </div>
        </label>
      )}
      </>)}

      {/* Input area */}
      {sourceMode === "from_text" ? (
        <div style={{ marginBottom: 24 }}>
          <label
            style={{
              fontSize: 13,
              fontWeight: 500,
              color: "var(--text-secondary)",
              marginBottom: 10,
              display: "block",
            }}
          >
            Description
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder={
              extractionMode === "hair_only"
                ? "Describe the hairstyle... e.g. 'shoulder-length wavy auburn hair with soft curtain bangs'"
                : "Describe the outfit... e.g. 'casual summer outfit with white linen shorts and a navy striped tank top'"
            }
            rows={4}
            style={{
              width: "100%",
              padding: "12px 14px",
              fontSize: 14,
              fontFamily: "var(--font)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
              resize: "vertical",
              outline: "none",
            }}
          />
        </div>
      ) : (
        <div
          onClick={() => fileRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            const f = e.dataTransfer.files[0];
            if (f) handleFile(f);
          }}
          style={{
            border: `1.5px dashed ${dragOver ? "var(--text-secondary)" : "var(--border)"}`,
            borderRadius: "var(--radius)",
            padding: "48px 24px",
            textAlign: "center",
            cursor: "pointer",
            transition: "all 0.15s",
            background: dragOver ? "var(--bg-hover)" : "var(--bg-card)",
            marginBottom: 24,
          }}
        >
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            onChange={(e) =>
              e.target.files?.[0] && handleFile(e.target.files[0])
            }
            style={{ display: "none" }}
          />
          {preview ? (
            <img
              src={preview}
              alt="Preview"
              style={{ maxHeight: 180, borderRadius: "var(--radius-sm)" }}
            />
          ) : (
            <>
              <div style={{ fontSize: 14, color: "var(--text-secondary)" }}>
                Drop an image here or click to browse
              </div>
              <div
                style={{
                  fontSize: 12,
                  color: "var(--text-tertiary)",
                  marginTop: 4,
                }}
              >
                JPG, PNG, WebP
              </div>
            </>
          )}
        </div>
      )}

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button
          className="btn btn-secondary"
          onClick={() => navigate("/new")}
        >
          Back
        </button>
        {!isNew && (
          <button
            className="btn btn-secondary"
            onClick={handleContinueExisting}
          >
            View Results
          </button>
        )}
        <button
          className="btn btn-primary"
          disabled={!canSubmit}
          onClick={handleSubmit}
        >
          {isNew ? "Generate Prompt" : "Re-generate"}
        </button>
      </div>
    </div>
  );
}
