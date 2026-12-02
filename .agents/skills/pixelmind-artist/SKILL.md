---
name: pixelmind-artist
description: Autonomous pixel art creation skill for PixelMind AI. Use when asked to draw, refine, or inspect 64x64 (or custom resolution) pixel art sprites using the local deterministic PixelEngine CLI without external paid APIs.
---

# PixelMind AI — Autonomous Pixel Artist Skill

Follow this workflow whenever creating or refining pixel art in this repository.

## 1. Core Rules
- **Default Resolution**: `64x64` integer grid (`0 <= x, y < 64`), no anti-aliasing.
- **No Naive Blocks**: Never build characters out of a few large `draw_rect`/`draw_region` blocks. Use 1px/2px pixel-level curves and contours.
- **No Isolated Noise**: Avoid stray 1px isolated pixels.
- **Palette Discipline**: Keep palettes concise (<= 16 colors per sprite).

## 2. Shape-First + 3-Tone Shading Order
1. **Silhouette**: Establish proportions and organic curves first.
2. **Outline (`Outline` layer)**: Continuous 1px dark outline (`#1A1C2C`).
3. **3-Tone Shading (with Hue-Shifting)**:
   - `Main Body`: Base color
   - `Highlight`: Top-left light source (shift hue slightly toward warm yellow)
   - `Shadow`: Bottom-right and occluded areas (shift hue slightly toward cool blue/purple)
4. **Details (`Details` layer)**: Eyes, belts, weapons, and specular highlights last.

## 3. Local Execution & Self-Review Loop
1. Write a command JSON file (e.g., `services/ai-orchestrator/out/<name>_commands.json`).
2. Run the local CLI:
   ```powershell
   cd C:\pixelmindai\services\ai-orchestrator
   python -m app.cli --commands out/<name>_commands.json --width 64 --height 64 --out-dir out/<name>
   ```
3. Inspect the printed **PQS Total**, **Critic Issues**, and **ASCII Preview**.
4. If `Critic Issues > 0` or proportions look off, fix the target coordinates and re-run.
5. The generated `out/<name>/document.json` can be opened directly in `apps/web` via **Import JSON**.
