import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchAvatars } from "../api";
import type { AvatarInfo } from "../types";

export default function AvatarSelect() {
  const [avatars, setAvatars] = useState<AvatarInfo[]>([]);
  // Restore previous selection from sessionStorage
  const [selected, setSelected] = useState<string | null>(
    sessionStorage.getItem("selectedAvatar")
  );
  const navigate = useNavigate();

  useEffect(() => {
    fetchAvatars().then(setAvatars);
  }, []);

  function handleContinue() {
    if (selected) {
      sessionStorage.setItem("selectedAvatar", selected);
      navigate("/job/new/mode");
    }
  }

  return (
    <div>
      <h1
        style={{
          fontSize: 20,
          fontWeight: 600,
          letterSpacing: "-0.02em",
          marginBottom: 24,
        }}
      >
        Choose Avatar
      </h1>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(5, 1fr)",
          gap: 16,
          marginBottom: 24,
        }}
      >
        {avatars.map((avatar) => (
          <div
            key={avatar.name}
            onClick={() => setSelected(avatar.name)}
            style={{
              background: "var(--bg-card)",
              border: `1.5px solid ${
                selected === avatar.name
                  ? "var(--accent)"
                  : "var(--border-light)"
              }`,
              borderRadius: "var(--radius)",
              padding: 10,
              cursor: "pointer",
              transition: "all 0.15s",
              textAlign: "center",
              boxShadow:
                selected === avatar.name ? "0 0 0 1px var(--accent)" : "none",
            }}
          >
            <img
              src={avatar.day_image_url}
              alt={avatar.display_name}
              style={{
                width: "100%",
                aspectRatio: "2/3",
                objectFit: "cover",
                borderRadius: "calc(var(--radius-sm) - 2px)",
                marginBottom: 8,
              }}
            />
            <div
              style={{
                fontSize: 13,
                fontWeight: 500,
                textTransform: "capitalize",
              }}
            >
              {avatar.display_name}
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={() => navigate("/")}>
          Back
        </button>
        <button
          className="btn btn-primary"
          disabled={!selected}
          onClick={handleContinue}
        >
          Continue
        </button>
      </div>
    </div>
  );
}
