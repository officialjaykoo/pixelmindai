# PixelMind AI — AI Agent Pixel Art Guide

This guide defines the mandatory workflow for any AI agent (Antigravity, Claude, Cursor, etc.) creating pixel art in **PixelMind AI**.

## 1. Prohibited Practices
- Do NOT build characters out of a few large `draw_rect` / `draw_region` blocks.
- Do NOT leave stray 1px isolated noise pixels.
- Do NOT exceed 16 colors for standard 64×64 sprites.

## 2. Required Workflow (Shape-First + 3-Tone Shading)
1. **Silhouette**: Design overall proportions and curved silhouettes on the 64×64 integer grid.
2. **Outline (`Outline` layer)**: Draw a continuous 1px dark outline (`#1A1C2C`).
3. **3-Tone Shading**:
   - `Main Body`: Base color
   - `Highlight`: Top-left light direction
   - `Shadow`: Bottom-right and occluded regions
4. **Details (`Details` layer)**: Add eyes, accessories, and highlights last.

## 3. Local Execution & Verification (Zero API Cost)
```powershell
cd C:\pixelmindai\services\ai-orchestrator
python -m app.cli --commands out/<name>_commands.json --width 64 --height 64 --out-dir out/<name>
```
Check `PQS Total`, `Critic Issues`, and `ASCII Preview`, then open `out/<name>/document.json` in `apps/web` (**Import JSON**).
