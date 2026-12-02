# PixelMind AI

An autonomous, deterministic pixel art creation, evaluation, and studio platform.

![PixelMind AI Studio](docs/images/studio-screenshot.png)

## Features
- **Deterministic Pixel Engine (`packages/pixel-engine`)**: Integer-coordinate RGBA buffer (`64x64` default, any resolution supported), 7-layer preset, Undo/Redo, and pure TypeScript PNG / Sprite Sheet / Animated GIF89a exporters.
- **AI Orchestrator (`services/ai-orchestrator`)**:
  - **P1–P2**: Prompt Understanding, Shape-first Planning, Autonomous Drawing, Pixel Critic & Non-target-preserving Refinement.
  - **P3–P4**: Pixel Grammar analyzer, Resolution strategies, **Pixel Quality Score (PQS)**, SQLite strategy history, and **Bradley–Terry** head-to-head ranking.
  - **P6–P7**: Benchmark Runner, HTTP API server, ASCII grid preview, Palette Swap, MCP tool schemas, Procedural sprite generator, Image-to-Pixel converter, and 100 curated **Lospec** palettes.
- **Web Studio (`apps/web`)**: React + Canvas 2D editor with Draw, Line, Rect, Fill, Pick, Erase, Mirror X, Grid toggle, Lospec 100 palettes + custom color picker, **Multi-frame Animation Timeline (Play/Stop, Speed control, Onion Skin, Multi-frame JSON)**, **Image-to-Pixel Import (with 24-color quantization toggle)**, Keyboard shortcuts, and PNG/GIF/Sprite Sheet/JSON export.
- **Agent Skill (`.agents/skills/pixelmind-artist/SKILL.md`)**: Ready-to-use skill instructions for AI coding agents.

## Quick Start

### 1. Pixel Engine (TypeScript)
```powershell
cd packages/pixel-engine
npm install
npm run build
npm test
```

### 2. Web Studio (React + Vite)
```powershell
cd apps/web
npm install
npm run dev
```

### 3. AI Orchestrator & Local CLI (Python)
```powershell
cd services/ai-orchestrator
python -m unittest discover -s tests -v
python -m app.cli --commands out/king64_commands.json --width 64 --height 64 --out-dir out/king64
```

## License
MIT — see [LICENSE](LICENSE).
