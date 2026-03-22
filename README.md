# Big Beautiful Script

Unified web app for automated avatar customization. Combines 4 pipelines into a single interactive application with Temporal.io workflow orchestration.

## Architecture

- **Frontend**: React 19 + TypeScript + Tailwind CSS
- **Backend**: FastAPI (Python)
- **Workflow**: Temporal.io (Docker)
- **Database**: SQLite (job persistence)
- **AI Models**: fal.ai (Nano Banana 2, BiRefNet, SeedVR, Kling, FILM, ByteDance) + Google Gemini

## Quick Start

### 1. Set environment variables

```bash
cp .env.example .env
# Edit .env with your API keys:
# FAL_KEY=your-fal-ai-key
# GEMINI_API_KEY=your-gemini-key
```

### 2. Start with Docker Compose

```bash
docker compose up
```

This starts:
- Temporal server (port 7233)
- Temporal UI (port 8233)
- Backend + Worker (port 8000)

### 3. Or run locally (development)

```bash
# Terminal 1: Temporal
docker compose up temporal temporal-db temporal-ui

# Terminal 2: Backend
cd backend && pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000

# Terminal 3: Worker
python -m backend.temporal.worker

# Terminal 4: Frontend
cd frontend && npm install && npm run dev
```

Open http://localhost:5173

## User Flow

1. **Choose Avatar** - Select from 10 avatars
2. **Generation Mode** - Upload reference image or describe outfit in text
3. **Review Prompt** - Edit AI-generated prompt + see outfit name
4. **Generated Avatar** - View customized day image
5. **Upscaled Day/Night** - View high-res day and night versions
6. **Animations** - View 8 looped animations (4 poses x 2 lightings)
7. **Final Videos** - View compressed H.265 videos
8. **Download** - Download sorted archive with all assets

## Pipeline Steps

| Step | Model | Description |
|------|-------|-------------|
| 0 | Nano Banana 2 | Outfit extraction from reference |
| 1 | Gemini | Prompt + outfit name generation |
| 2 | Nano Banana 2 | Avatar image generation |
| 3 | Nano Banana 2 | Day-to-night conversion |
| 4 | BiRefNet v2 | Background removal + composite |
| 5 | SeedVR | Image upscale to 2352x3504 |
| 6 | Kling v2.6 | Video generation (4 poses x 2 lightings) |
| 7 | FILM + Kling v2.5 | Seamless loop creation |
| 8 | ByteDance | Video upscale to 4K |
| 9 | FFmpeg | Video composite on backgrounds |
| 10 | FFmpeg | Default frame extraction |
| 11 | FFmpeg | H.265 two-pass compression |
| 12 | OpenCV | Portrait crop |
| 13 | Pillow | Sort + archive |

## Features

- **Memory**: Resume unfinished generations
- **Re-run**: Redo any step without starting over
- **Back navigation**: View previous results without losing progress
- **Outfit naming**: AI-generated descriptive names for all outputs
